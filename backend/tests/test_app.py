import json
import os
import sys

import boto3
import pytest
from moto import mock_aws

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

os.environ["AWS_DEFAULT_REGION"] = "us-east-1"
os.environ["AWS_ACCESS_KEY_ID"] = "teste"
os.environ["AWS_SECRET_ACCESS_KEY"] = "teste"
os.environ["TABLE_NAME"] = "placar-teste"
os.environ["TEAM_TOKEN"] = "token-do-time"
os.environ["MAX_SCORE"] = "1000000"

import app  # noqa: E402


def make_event(method, path, body=None, token="token-do-time", qs=None):
    return {
        "requestContext": {"http": {"method": method, "path": path}},
        "headers": {"X-Team-Token": token} if token else {},
        "body": json.dumps(body) if body is not None else None,
        "queryStringParameters": qs,
    }


@pytest.fixture()
def tabela():
    with mock_aws():
        ddb = boto3.resource("dynamodb", region_name="us-east-1")
        ddb.create_table(
            TableName="placar-teste",
            BillingMode="PAY_PER_REQUEST",
            AttributeDefinitions=[
                {"AttributeName": "pk", "AttributeType": "S"},
                {"AttributeName": "sk", "AttributeType": "S"},
            ],
            KeySchema=[
                {"AttributeName": "pk", "KeyType": "HASH"},
                {"AttributeName": "sk", "KeyType": "RANGE"},
            ],
        )
        app._dynamodb = None  # forca reconexao dentro do mock
        yield


def corpo(resp):
    return json.loads(resp["body"])


def test_score_valido_entra_no_placar(tabela):
    r = app.handler(make_event("POST", "/scores", {"player": "Joao", "score": 150}), None)
    assert r["statusCode"] == 201
    r = app.handler(make_event("GET", "/scores", token=None), None)
    assert corpo(r)["top"][0] == pytest.approx({"player": "Joao", "score": 150, "ts": corpo(r)["top"][0]["ts"]})


def test_top_n_vem_ordenado_decrescente(tabela):
    for nome, pts in [("A", 10), ("B", 999), ("C", 500)]:
        app.handler(make_event("POST", "/scores", {"player": nome, "score": pts}), None)
    r = app.handler(make_event("GET", "/scores", token=None, qs={"limit": "2"}), None)
    top = corpo(r)["top"]
    assert [t["score"] for t in top] == [999, 500]


def test_escrita_sem_token_e_rejeitada(tabela):
    r = app.handler(make_event("POST", "/scores", {"player": "X", "score": 1}, token=None), None)
    assert r["statusCode"] == 401
    r = app.handler(make_event("POST", "/scores", {"player": "X", "score": 1}, token="errado"), None)
    assert r["statusCode"] == 401


def test_anti_cheat_rejeita_score_absurdo(tabela):
    casos = [
        {"player": "Hacker", "score": 99999999999},   # acima do teto
        {"player": "Hacker", "score": -5},            # negativo
        {"player": "Hacker", "score": "1e9"},         # string
        {"player": "Hacker", "score": 3.14},          # float
        {"player": "Hacker", "score": True},          # bool
    ]
    for body in casos:
        r = app.handler(make_event("POST", "/scores", body), None)
        assert r["statusCode"] == 400, body


def test_nome_invalido_e_rejeitado(tabela):
    for nome in ["", "a" * 25, "<script>alert(1)</script>"]:
        r = app.handler(make_event("POST", "/scores", {"player": nome, "score": 1}), None)
        assert r["statusCode"] == 400, nome


def test_payload_gigante_e_rejeitado(tabela):
    ev = make_event("POST", "/scores", None)
    ev["body"] = json.dumps({"player": "A", "score": 1, "lixo": "x" * 2000})
    assert app.handler(ev, None)["statusCode"] == 400


def test_sessions_incrementa_e_stats_agrega(tabela):
    for _ in range(3):
        app.handler(make_event("POST", "/sessions", {"event": "start"}), None)
    app.handler(make_event("POST", "/sessions", {"event": "death", "detail": "fase2"}), None)
    r = app.handler(make_event("GET", "/stats", token=None), None)
    stats = corpo(r)["stats"]
    assert stats["start"] == 3
    assert stats["death#fase2"] == 1


def test_evento_desconhecido_e_rejeitado(tabela):
    r = app.handler(make_event("POST", "/sessions", {"event": "hackear"}), None)
    assert r["statusCode"] == 400


def test_reset_apaga_scores_mas_preserva_stats(tabela):
    app.handler(make_event("POST", "/scores", {"player": "A", "score": 10}), None)
    app.handler(make_event("POST", "/scores", {"player": "B", "score": 20}), None)
    app.handler(make_event("POST", "/sessions", {"event": "start"}), None)

    r = app.handler(make_event("DELETE", "/scores"), None)
    assert r["statusCode"] == 200
    assert corpo(r)["apagados"] == 2
    assert corpo(r)["stats_incluido"] is False

    assert corpo(app.handler(make_event("GET", "/scores", token=None), None))["top"] == []
    assert corpo(app.handler(make_event("GET", "/stats", token=None), None))["stats"]["start"] == 1


def test_reset_com_stats_apaga_tudo(tabela):
    app.handler(make_event("POST", "/scores", {"player": "A", "score": 10}), None)
    app.handler(make_event("POST", "/sessions", {"event": "start"}), None)

    r = app.handler(make_event("DELETE", "/scores", qs={"stats": "true"}), None)
    assert corpo(r)["apagados"] == 2
    assert corpo(r)["stats_incluido"] is True
    assert corpo(app.handler(make_event("GET", "/stats", token=None), None))["stats"] == {}


def test_reset_sem_token_e_rejeitado(tabela):
    app.handler(make_event("POST", "/scores", {"player": "A", "score": 10}), None)
    r = app.handler(make_event("DELETE", "/scores", token=None), None)
    assert r["statusCode"] == 401
    assert len(corpo(app.handler(make_event("GET", "/scores", token=None), None))["top"]) == 1


def test_rota_inexistente_da_404(tabela):
    r = app.handler(make_event("GET", "/nada", token=None), None)
    assert r["statusCode"] == 404

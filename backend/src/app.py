"""
Placar Global - backend serverless para jogos de jam.

Rotas (HTTP API / API Gateway v2):
  POST /scores            -> registra um score
  GET  /scores            -> top N (padrao 10)
  POST /sessions          -> registra evento de sessao (start, death, quit...)
  GET  /stats             -> resumo de sessoes por evento/checkpoint

Decisoes de design (explicadas no workshop):
  - Tabela unica no DynamoDB, chaveada por tipo de item.
  - Validacao de sanidade no servidor: NUNCA confie no cliente.
  - Token por deploy (header X-Team-Token) para escrita; leitura e publica.
"""

import json
import os
import re
import time
import uuid

import boto3
from boto3.dynamodb.conditions import Key

TABLE_NAME = os.environ.get("TABLE_NAME", "placar")
TEAM_TOKEN = os.environ.get("TEAM_TOKEN", "")
MAX_SCORE = int(os.environ.get("MAX_SCORE", "1000000"))
MAX_BODY_BYTES = 1024
NAME_RE = re.compile(r"^[\w \-\.]{1,24}$", re.UNICODE)
ALLOWED_EVENTS = {"start", "death", "quit", "finish", "checkpoint"}

_dynamodb = None


def table():
    global _dynamodb
    if _dynamodb is None:
        _dynamodb = boto3.resource("dynamodb")
    return _dynamodb.Table(TABLE_NAME)


def _resp(status, body):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            # CORS liberado: o placar e chamado de builds web no itch.io
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type,X-Team-Token",
            "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
        },
        "body": json.dumps(body, ensure_ascii=False),
    }


def _bad(msg):
    return _resp(400, {"erro": msg})


def _parse_body(event):
    raw = event.get("body") or ""
    if len(raw.encode("utf-8")) > MAX_BODY_BYTES:
        return None, _bad("payload grande demais")
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return None, _bad("JSON invalido")
    if not isinstance(data, dict):
        return None, _bad("JSON invalido")
    return data, None


def _check_token(event):
    """Escrita exige o token do time. Leitura e publica."""
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    return TEAM_TOKEN and headers.get("x-team-token") == TEAM_TOKEN


def post_score(event):
    if not _check_token(event):
        return _resp(401, {"erro": "token invalido ou ausente"})
    data, err = _parse_body(event)
    if err:
        return err

    player = str(data.get("player", "")).strip()
    if not NAME_RE.match(player):
        return _bad("nome invalido (1-24 caracteres, letras/numeros)")

    score = data.get("score")
    # Bloco anti-cheat do checkpoint 3: tipo, faixa e inteiro estrito.
    if not isinstance(score, int) or isinstance(score, bool):
        return _bad("score deve ser inteiro")
    if score < 0 or score > MAX_SCORE:
        return _bad("score fora da faixa permitida")

    item = {
        "pk": "SCORE",
        "sk": f"{score:012d}#{uuid.uuid4().hex[:8]}",
        "player": player,
        "score": score,
        "ts": int(time.time()),
    }
    table().put_item(Item=item)
    return _resp(201, {"ok": True, "player": player, "score": score})


def get_scores(event):
    params = event.get("queryStringParameters") or {}
    try:
        limit = min(max(int(params.get("limit", 10)), 1), 50)
    except ValueError:
        limit = 10
    # sk comeca com o score zero-padded: ordem decrescente = top N direto.
    res = table().query(
        KeyConditionExpression=Key("pk").eq("SCORE"),
        ScanIndexForward=False,
        Limit=limit,
    )
    top = [
        {"player": i["player"], "score": int(i["score"]), "ts": int(i["ts"])}
        for i in res.get("Items", [])
    ]
    return _resp(200, {"top": top})


def post_session(event):
    if not _check_token(event):
        return _resp(401, {"erro": "token invalido ou ausente"})
    data, err = _parse_body(event)
    if err:
        return err

    ev = str(data.get("event", "")).strip().lower()
    if ev not in ALLOWED_EVENTS:
        return _bad(f"event deve ser um de: {sorted(ALLOWED_EVENTS)}")
    detail = str(data.get("detail", ""))[:32]

    key = f"{ev}#{detail}" if detail else ev
    table().update_item(
        Key={"pk": "STATS", "sk": key},
        UpdateExpression="ADD contagem :um",
        ExpressionAttributeValues={":um": 1},
    )
    return _resp(201, {"ok": True, "event": key})


def get_stats(event):
    res = table().query(KeyConditionExpression=Key("pk").eq("STATS"))
    stats = {i["sk"]: int(i["contagem"]) for i in res.get("Items", [])}
    return _resp(200, {"stats": stats})


def delete_scores(event):
    """Reset do leaderboard. Apaga so os itens SCORE; STATS fica intacto
    a menos que ?stats=true seja passado. Protegido por token: reset
    acidental (ou malicioso) custaria a jam inteira."""
    if not _check_token(event):
        return _resp(401, {"erro": "token invalido ou ausente"})

    params = event.get("queryStringParameters") or {}
    apagar_stats = str(params.get("stats", "")).lower() == "true"
    pks = ["SCORE", "STATS"] if apagar_stats else ["SCORE"]

    apagados = 0
    for pk in pks:
        res = table().query(
            KeyConditionExpression=Key("pk").eq(pk),
            ProjectionExpression="pk, sk",
        )
        for item in res.get("Items", []):
            table().delete_item(Key={"pk": item["pk"], "sk": item["sk"]})
            apagados += 1

    return _resp(200, {"ok": True, "apagados": apagados, "stats_incluido": apagar_stats})


ROUTES = {
    ("POST", "/scores"): post_score,
    ("GET", "/scores"): get_scores,
    ("DELETE", "/scores"): delete_scores,
    ("POST", "/sessions"): post_session,
    ("GET", "/stats"): get_stats,
}


def handler(event, context):
    ctx = event.get("requestContext", {}).get("http", {})
    method, path = ctx.get("method", ""), ctx.get("path", "")
    if method == "OPTIONS":
        return _resp(200, {"ok": True})
    fn = ROUTES.get((method, path))
    if fn is None:
        return _resp(404, {"erro": "rota nao encontrada"})
    return fn(event)

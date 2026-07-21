// Placar Global - GameMaker (GML moderno).
// GameMaker ja e assincrono por natureza: http_request dispara e a resposta
// chega no evento Async HTTP. Fila offline em variavel global.

// ---- num script (ex.: placar.gml) ----
#macro PLACAR_API "https://SEU-ID.execute-api.us-east-1.amazonaws.com"
#macro PLACAR_TOKEN "token-do-time"

function placar_enviar_score(_player, _score) {
    var _headers = ds_map_create();
    ds_map_add(_headers, "Content-Type", "application/json");
    ds_map_add(_headers, "X-Team-Token", PLACAR_TOKEN);
    var _body = json_stringify({ player: _player, score: _score });
    var _id = http_request(PLACAR_API + "/scores", "POST", _headers, _body);
    ds_map_destroy(_headers);
    // guarda pra fila offline em caso de falha
    global.placar_pendentes[? _id] = { player: _player, score: _score };
    return _id;
}

function placar_buscar_top10() {
    return http_request(PLACAR_API + "/scores?limit=10", "GET", -1, "");
}

// ---- no Create de um objeto persistente ----
global.placar_pendentes = ds_map_create();

// ---- no evento Async - HTTP do mesmo objeto ----
var _id = async_load[? "id"];
var _status = async_load[? "http_status"];

if (ds_map_exists(global.placar_pendentes, _id)) {
    if (_status >= 200 && _status < 300) {
        ds_map_delete(global.placar_pendentes, _id); // sucesso, sai da fila
    }
    // se falhou, fica na fila; reenvie com placar_reenviar_pendentes()
} else if (_status == 200) {
    var _dados = json_parse(async_load[? "result"]);
    global.placar_top = _dados.top; // array de { player, score, ts }
}

function placar_reenviar_pendentes() {
    var _chave = ds_map_find_first(global.placar_pendentes);
    while (!is_undefined(_chave)) {
        var _item = global.placar_pendentes[? _chave];
        ds_map_delete(global.placar_pendentes, _chave);
        placar_enviar_score(_item.player, _item.score);
        _chave = ds_map_find_first(global.placar_pendentes);
    }
}

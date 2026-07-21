# Placar Global - Godot 4.x (GDScript puro)
# Autoload sugerido: Placar. Regras de ouro do workshop:
#   1) a requisicao NUNCA bloqueia o jogo (HTTPRequest e assincrono)
#   2) se a rede falhar, o score guarda local e reenvia depois
extends Node

const API := "https://SEU-ID.execute-api.us-east-1.amazonaws.com"
const TOKEN := "token-do-time"

var _fila_offline: Array = []

func enviar_score(player: String, score: int) -> void:
	var http := HTTPRequest.new()
	add_child(http)
	http.request_completed.connect(_ao_responder.bind(http, player, score))
	var corpo := JSON.stringify({"player": player, "score": score})
	var headers := ["Content-Type: application/json", "X-Team-Token: %s" % TOKEN]
	var err := http.request(API + "/scores", headers, HTTPClient.METHOD_POST, corpo)
	if err != OK:
		_fila_offline.append({"player": player, "score": score})

func _ao_responder(_r, code: int, _h, _b, http: HTTPRequest, player: String, score: int) -> void:
	http.queue_free()
	if code < 200 or code >= 300:
		_fila_offline.append({"player": player, "score": score})

func reenviar_pendentes() -> void:
	# chame no comeco da fase ou num timer
	var pendentes := _fila_offline.duplicate()
	_fila_offline.clear()
	for item in pendentes:
		enviar_score(item.player, item.score)

func buscar_top10(callback: Callable) -> void:
	var http := HTTPRequest.new()
	add_child(http)
	http.request_completed.connect(func(_r, code, _h, body):
		http.queue_free()
		if code == 200:
			var dados = JSON.parse_string(body.get_string_from_utf8())
			callback.call(dados.top)
	)
	http.request(API + "/scores?limit=10")

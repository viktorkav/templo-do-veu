extends RefCounted

const Data := preload("res://tools/confronto/dados.gd")
const Route := preload("res://tools/route.gd")

var events: Array[Dictionary] = []
var positions: Array[Dictionary] = []
var shots: Dictionary = {}

func event(step: int, name: StringName, details: Dictionary = {}) -> void:
	var entry := {"tipo": String(name), "tick": step, "tempo_s": float(step) / Data.RATE}
	entry.merge(details)
	events.append(entry)

func sample(step: int, game: Node, camera: RefCounted, bars: float, scale: float) -> void:
	var framing: Dictionary = camera.framing(bars)
	var shot: String = camera.list[camera.index].id
	positions.append({
		"tick": step, "tempo_s": float(step) / Data.RATE, "plano": shot, "escala_tempo": scale,
		"heroi": Route.as_array(game.hero.global_position), "chefe": Route.as_array(game.guardian.global_position),
		"estado_heroi": game.hero.state, "estado_chefe": game.guardian.state,
		"clipe_heroi": game.hero.visual.clip, "clipe_chefe": game.guardian.visual.clip,
		"vida_heroi": game.hero.hp, "vida_chefe": game.guardian.hp, "postura": game.guardian.poise,
		"enquadramento": framing,
	})
	if not shots.has(shot):
		shots[shot] = {"amostras": 0, "ambos": 0, "heroi": stat(), "chefe": stat()}
	var item: Dictionary = shots[shot]
	item.amostras += 1
	if framing.heroi.no_quadro and framing.chefe.no_quadro:
		item.ambos += 1
	for actor: String in ["heroi", "chefe"]:
		var current: Dictionary = framing[actor]
		var totals: Dictionary = item[actor]
		totals.no_quadro += int(current.no_quadro)
		totals.inteiro += int(current.inteiro)
		totals.altura_min = minf(totals.altura_min, current.altura_fracao)
		totals.altura_max = maxf(totals.altura_max, current.altura_fracao)
		totals.altura_media += current.altura_fracao

func stat() -> Dictionary:
	return {"no_quadro": 0, "inteiro": 0, "altura_min": 1.0, "altura_max": 0.0, "altura_media": 0.0}

func result(game: Node, camera: RefCounted, step: int, files: Array[String]) -> Dictionary:
	var attention: Array[Dictionary] = []
	for shot: Dictionary in camera.list:
		var row: Dictionary = shots.get(shot.id, {"amostras": 0, "ambos": 0, "heroi": stat(), "chefe": stat()}).duplicate(true)
		row.id = shot.id
		row.inicio = shot.inicio
		row.fim = shot.fim
		for actor: String in ["heroi", "chefe"]:
			row[actor].altura_media /= maxi(1, row.amostras)
			if row.amostras == 0:
				row[actor].altura_min = 0.0
		attention.append(row)
	return {
		"versao": 1, "ticks": step, "passos_por_s": Data.RATE, "amostras_por_s": 10,
		"duracao_s": float(step) / Data.RATE, "resolucao": [game.resolution.x, game.resolution.y],
		"final": {"vida_heroi": game.hero.hp, "vida_chefe": game.guardian.hp, "heroi": game.hero.state, "chefe": game.guardian.state},
		"eventos": events, "posicoes": positions, "atencao": attention, "quadros": files,
	}

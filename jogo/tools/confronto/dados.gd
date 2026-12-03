extends RefCounted

const RATE := 60
const HERO_ACTIONS := ["andar", "correr", "parar", "mira", "golpe", "rolar", "beber", "parry", "guarda", "kneel", "encarar"]
const CAMERA_TYPES := ["jogo", "fixa", "travelling", "orbita", "seguir", "duelo", "salto", "impacto_heroi", "aparo"]
const CURVES := ["linear", "suave", "entrada", "saida"]
const CONTACTS := ["natural", "acerta", "esquiva"]
const Assets := preload("res://world/assets.gd")

var game: Node
var timeline: Dictionary
var error := ""

func load_timeline(runtime: Node, path: String) -> bool:
	game = runtime
	if not FileAccess.file_exists(path):
		return fail("Arquivo indisponível: " + path)
	var parser := JSON.new()
	if parser.parse(FileAccess.get_file_as_string(path)) != OK:
		return fail("%s:%d: %s" % [path, parser.get_error_line(), parser.get_error_message()])
	if not parser.data is Dictionary:
		return fail("A raiz do roteiro precisa ser um objeto.")
	timeline = parser.data
	if not number(timeline.get("versao")) or float(timeline.versao) != 1.0 or not number(timeline.get("duracao_s")) or float(timeline.duracao_s) <= 0.0:
		return fail("Informe versao 1 e duracao_s positiva.")
	var total := tick(timeline.duracao_s)
	if total < 1:
		return fail("duracao_s deve cobrir ao menos um passo de 1/60 s.")
	if not validate_options() or not validate_start():
		return false
	for track: String in ["heroi", "chefe", "tela", "tempo", "atos"]:
		var entries: Variant = timeline.get(track, [])
		if not entries is Array:
			return fail(track + " precisa ser uma lista.")
		var previous := -1
		for index: int in entries.size():
			var item: Variant = entries[index]
			var label := "%s[%d]" % [track, index]
			if not item is Dictionary or not number(item.get("em")):
				return fail(label + " precisa de um tempo em segundos no campo em.")
			var at := tick(item.em)
			if float(item.em) < 0.0 or at < previous or at >= total:
				return fail(label + " está fora de ordem ou da duração do roteiro.")
			previous = at
			if not validate_event(track, item):
				return fail(label + " contém ação, referência ou valor inválido.")
	if not validate_plans(total):
		return fail("planos precisa cobrir o roteiro sem sobreposição ou lacuna, com IDs únicos e parâmetros válidos.")
	return true

func validate_options() -> bool:
	if not numeric_fields(timeline, ["poeira_padrao", "poeira_teto_m", "fase2_intensidade", "mescla_camera_s"]) \
			or float(timeline.get("poeira_padrao", 1.0)) < 0.0 or float(timeline.get("poeira_padrao", 1.0)) > 1.0 \
			or float(timeline.get("poeira_teto_m", 1.0)) <= 0.0 or float(timeline.get("fase2_intensidade", 1.0)) < 0.0 \
			or float(timeline.get("mescla_camera_s", 0.0)) < 0.0:
		return fail("Poeira, fase 2 ou mescla_camera_s com valores inválidos.")
	var ashes: Variant = timeline.get("cinzas", {})
	if not ashes is Dictionary or not numeric_fields(ashes, ["inicio_s", "duracao_s", "borda", "particulas", "brilho_particulas"]) \
			or float(ashes.get("inicio_s", 0.0)) < 0.0 or float(ashes.get("duracao_s", 1.0)) <= 0.0 \
			or float(ashes.get("borda", 1.0)) < 0.0 or float(ashes.get("particulas", 1.0)) < 0.0 \
			or float(ashes.get("brilho_particulas", 1.0)) < 0.0:
		return fail("cinzas contém parâmetros inválidos.")
	return true

func validate_start() -> bool:
	var start: Variant = timeline.get("inicio", {})
	if not start is Dictionary:
		return fail("inicio precisa ser um objeto.")
	for actor: String in ["heroi", "chefe"]:
		var entry: Variant = start.get(actor, {})
		if not entry is Dictionary or not numeric_fields(entry, ["vida", "vida_max", "yaw_graus"]):
			return fail("inicio." + actor + " contém parâmetros inválidos.")
		if entry.has("posicao") and not marker(entry.posicao).is_finite():
			return fail("Posição inválida em inicio." + actor)
		if float(entry.get("vida", 1.0)) < 1.0 or float(entry.get("vida_max", 1.0)) < 1.0:
			return fail("Vida inicial e vida máxima precisam ser positivas.")
	return true

func validate_event(track: String, item: Dictionary) -> bool:
	match track:
		"heroi":
			var action: Variant = item.get("acao")
			if not action in HERO_ACTIONS or not item.get("contato", "natural") in CONTACTS:
				return false
			if action in ["andar", "correr"]:
				var path: Variant = item.get("caminho", [item.get("ate")])
				if not path is Array or path.is_empty():
					return false
				for point: Variant in path:
					if not marker(point).is_finite():
						return false
			if action == "rolar" and item.has("direcao"):
				return vector(item.direcao).is_finite() and not vector(item.direcao).slide(Vector3.UP).is_zero_approx()
			if action == "golpe":
				var kind: Variant = item.get("tipo", 1)
				if (kind is String and kind != "combo") or (not kind is String and (not number(kind) or float(kind) not in [1.0, 2.0])):
					return false
				for field: String in ["golpe", "encadear"]:
					if item.has(field) and (not item[field] is String or game.hero.attack_clip(item[field]).is_empty()):
						return false
				return numeric_fields(item, ["dano"]) and float(item.get("dano", 0.0)) >= 0.0 \
					and item.get("mira_osso", "") is String
			if action == "parry" and item.has("lenta"):
				var slow: Variant = item.lenta
				return slow is Dictionary and numeric_fields(slow, ["escala", "duracao_s", "entrada_s", "saida_s"]) \
					and float(slow.get("escala", 0.22)) >= 0.1 and float(slow.get("escala", 0.22)) <= 1.0 \
					and float(slow.get("duracao_s", 0.9)) > 0.0 \
					and float(slow.get("entrada_s", 0.04)) >= 0.0 and float(slow.get("saida_s", 0.28)) >= 0.0
			if action == "encarar":
				return item.get("passo", "parado") in ["parado", "recuar", "esquerda", "direita"]
			if action in ["mira", "guarda"]:
				return item.get("ligada") is bool
		"chefe":
			var move: Variant = item.get("movimento")
			if not move is String or not item.get("encadear", false) is bool \
					or not numeric_fields(item, ["velocidade", "intensidade"]) \
					or float(item.get("velocidade", 1.0)) < 0.10 or float(item.get("velocidade", 1.0)) > 4.0:
				return false
			if item.has("intensidade") and (move not in ["phase2", "fase2_visual"] or float(item.intensidade) < 0.0):
				return false
			if item.get("encadear", false) and move in ["encarar", "fase2_visual"]:
				return false
			return (game.guardian.moves.has(move) or move in ["encarar", "fase2_visual"]) \
				and item.get("virar", false) is bool and item.get("contato", "natural") in CONTACTS \
				and numeric_fields(item, ["contato_s", "virar_s", "poeira"]) and float(item.get("contato_s", 0.0)) >= 0.0 \
				and float(item.get("virar_s", 0.0)) >= 0.0 \
				and (not item.has("poeira") or (move in game.guardian.ATTACKS and float(item.poeira) >= 0.0 and float(item.poeira) <= 1.0)) \
				and (not item.has("alvo") or marker(item.alvo).is_finite()) and (move != "walk" or item.has("alvo"))
		"tela":
			if not numeric_fields(item, ["faixas", "escuro", "transicao_s", "hud_transicao_s"]) \
					or float(item.get("transicao_s", 0.0)) < 0.0 or float(item.get("hud_transicao_s", 0.0)) < 0.0 \
					or (item.has("hud") and not item.hud is bool):
				return false
			if item.has("cartela"):
				var card: Variant = item.cartela
				if not card is Dictionary or not card.get("texto") is String or not number(card.get("duracao_s")) \
						or float(card.duracao_s) <= 0.0 or not numeric_fields(card, ["entrada_s", "saida_s"]):
					return false
		"tempo":
			return number(item.get("escala")) and float(item.escala) >= 0.0 and float(item.escala) <= 1.0 \
				and numeric_fields(item, ["rampa_s"]) and float(item.get("rampa_s", 0.0)) >= 0.0 \
				and item.get("curva", "suave") in CURVES
		"atos":
			return item.get("id") is String and numeric_fields(item, ["piso_heroi", "piso_chefe", "dano_heroi", "dano_chefe"]) \
				and float(item.get("dano_heroi", 1.0)) >= 0.0 and float(item.get("dano_chefe", 1.0)) >= 0.0
	return true

func validate_plans(total: int) -> bool:
	var plans: Variant = timeline.get("planos")
	if not plans is Array or plans.is_empty():
		return false
	var previous := 0
	var names := {}
	for shot: Variant in plans:
		if not shot is Dictionary or not number(shot.get("inicio")) or not number(shot.get("fim")) \
				or not shot.get("id") is String or shot.id.is_empty() or names.has(shot.id) \
				or not shot.get("tipo") in CAMERA_TYPES or not shot.get("curva", "suave") in CURVES \
				or not numeric_fields(shot, ["fov", "fov_final", "altura", "altura_final", "mescla_s", "raio", "raio_final", "angulo", "angulo_final"]):
			return false
		var start := tick(shot.inicio)
		var finish := tick(shot.fim)
		if start != previous or finish <= start or finish > total:
			return false
		previous = finish
		names[shot.id] = true
		for key: String in ["alvo", "alvo_final", "posicao", "fim_posicao", "referencia"]:
			if shot.has(key) and not valid_reference(shot[key]):
				return false
		if shot.tipo in ["fixa", "travelling"] and not shot.has_all(["posicao", "alvo"]):
			return false
		if shot.tipo == "travelling" and not shot.has("fim_posicao"):
			return false
		if shot.tipo == "orbita" and (not shot.has("alvo") or float(shot.get("raio", 10.0)) <= 0.0):
			return false
		if shot.tipo == "seguir" and not shot.has("referencia"):
			return false
		if shot.tipo in ["duelo", "salto", "impacto_heroi", "aparo"] and not validate_hero_camera(shot):
			return false
		if shot.has("deslocamento") and not vector(shot.deslocamento).is_finite():
			return false
	return previous == total

func validate_hero_camera(shot: Dictionary) -> bool:
	return numeric_fields(shot, ["distancia", "fracao_heroi", "suavizacao_s", "abertura", "antecipacao"]) \
		and float(shot.get("distancia", 1.0)) > 0.5 \
		and float(shot.get("fracao_heroi", 0.37)) >= 0.10 and float(shot.get("fracao_heroi", 0.37)) <= 0.85 \
		and float(shot.get("suavizacao_s", 0.0)) >= 0.0 \
		and shot.get("lado", "direita") in ["direita", "esquerda"] \
		and shot.get("manter_osso", "") is String and shot.get("reacao_apenas", false) is bool \
		and shot.get("no_contato", false) is bool \
		and float(shot.get("abertura", 1.0)) >= 0.8 and float(shot.get("abertura", 1.0)) <= 2.0 \
		and float(shot.get("antecipacao", 0.85)) >= 0.0 and float(shot.get("antecipacao", 0.85)) <= 1.0 \
		and shot.get("enquadrar", "inteiro") in ["inteiro", "meio"] \
		and (not shot.has("pouso") or valid_reference(shot.pouso))

func valid_reference(value: Variant) -> bool:
	if value is Dictionary:
		return value.get("ator") in ["heroi", "chefe"] and value.get("osso", "") is String \
			and vector(value.get("deslocamento", [0, 0, 0])).is_finite()
	return marker(value).is_finite()

func marker(value: Variant) -> Vector3:
	if not value is String:
		return vector(value)
	match value:
		"spawn": return game.stage.spawn
		"soleira", "soleira_arena": return game.stage.threshold
		"centro_arena": return game.stage.arena
		"pose_inicial_chefe", "chefe_inicio": return game.stage.guardian_spawn
	if value.begins_with("percurso:"):
		var index: String = value.trim_prefix("percurso:")
		var route: Array = game.stage.markers.get("percurso_60s", [])
		if index.is_valid_int() and int(index) >= 0 and int(index) < route.size():
			return Assets.vector(route[int(index)], Vector3.INF)
	if value == "idolo":
		for piece: Dictionary in game.stage.markers.get("pecas", []):
			if piece.get("nome") == "idolo":
				return Assets.vector(piece, Vector3.INF)
	return Assets.vector(game.stage.markers.get(value), Vector3.INF)

func fail(message: String) -> bool:
	error = message
	return false

static func vector(value: Variant) -> Vector3:
	if value is Array and value.size() == 3 and number(value[0]) and number(value[1]) and number(value[2]):
		return Vector3(value[0], value[1], value[2])
	return Vector3.INF

static func numeric_fields(item: Dictionary, fields: Array) -> bool:
	for key: String in fields:
		if item.has(key) and not number(item[key]):
			return false
	return true

static func number(value: Variant) -> bool:
	return (value is float or value is int) and is_finite(float(value))

static func tick(seconds: float) -> int:
	return roundi(seconds * RATE)

static func curve(at: float, mode: String) -> float:
	match mode:
		"entrada": return at * at
		"saida": return at * (2.0 - at)
		"suave": return smoothstep(0.0, 1.0, at)
	return at

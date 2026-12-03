extends Control

var diamond_stamp: ImageTexture
var game: Node
var film_layer: Control
var title_font := SystemFont.new()
var wordmark := FontVariation.new()
var sans := SystemFont.new()
const PAPER := Color("#ded5bf")
const DUSK := Color("#918577")
const LINE := Color("#8d7c5a")

func prepare(runtime: Node) -> void:
	game = runtime
	var mask:=Image.create_empty(32,32,false,Image.FORMAT_RGBA8)
	for y in 32:
		for x in 32:
			var coverage:=clampf(16.-absf(x-15.5)-absf(y-15.5),0.,1.)
			mask.set_pixel(x,y,Color(1.,1.,1.,coverage))
	mask.generate_mipmaps()
	diamond_stamp=ImageTexture.create_from_image(mask)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	if game.directed:
		film_layer = Control.new()
		film_layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(film_layer)
		film_layer.draw.connect(draw_confrontation)
	title_font.font_names = PackedStringArray(["Baskerville", "Georgia", "Times New Roman"])
	wordmark.base_font = title_font
	wordmark.spacing_glyph = 4
	sans.font_names = PackedStringArray(["Avenir Next", "Helvetica Neue", "sans-serif"])

	# Prime the same font atlas sizes used by the victory overlay and the boss
	# introduction while loading. The first title glyph may allocate an atlas.
	var warm := RenderingServer.canvas_item_create()
	for entry in [[wordmark,"Templo do Véu VOCÊ MORREU Guardião vencido Pausa",62],
			[wordmark,"Guardião do Véu",39],[title_font,"Guardião do Véu",22],
			[sans,"Enter / A Entrar Recomeçar Jogar de novo Esc / Menu Voltar",17]]:
		var font: Font = entry[0]
		font.draw_string(warm,Vector2.ZERO,entry[1],HORIZONTAL_ALIGNMENT_LEFT,-1,entry[2])
	RenderingServer.free_rid(warm)

func _process(_delta: float) -> void:
	if film_layer != null and game.automation != null:
		self_modulate.a = game.automation.hud_alpha
		film_layer.queue_redraw()
	queue_redraw()

func _draw() -> void:
	if game == null or (game.hide_interface and not game.directed):
		return
	var scale_factor := minf(size.x / 1280.0, size.y / 720.0)
	var origin := (size - Vector2(1280.0, 720.0) * scale_factor) * 0.5
	draw_set_transform(origin, 0.0, Vector2.ONE * scale_factor)
	if (game.directed and self_modulate.a > 0.0) or (not game.directed and not game.hide_interface):
		draw_interface()

func draw_interface() -> void:
	var state: String = game.status
	if state in ["ready", "dead", "won", "paused"]:
		overlay(state)
		return
	var hero: CharacterBody3D = game.hero
	if hero.hp > 0:
		bar(Vector2(58.0, 51.0), Vector2(231.0, 8.0), float(hero.hp) / hero.max_hp, Color("#983d47"))
		bar(Vector2(58.0, 64.0), Vector2(178.0, 5.0), hero.stamina / hero.MAX_STAMINA, Color("#84966b"))
		for index in 3:
			var tone := Color("#d49a5c") if index < hero.potions else Color("#463d43")
			diamond(Vector2(64.0 + index * 17.0, 86.0), 4.3, tone)
	var boss: CharacterBody3D = game.guardian
	if boss.state != "kneel_idle":
		if boss.state == "rise" and not game.directed:
			var progress: float = boss.elapsed / float(boss.moves.rise.duration)
			var fade := smoothstep(0.02, 0.21, progress) * (1.0 - smoothstep(0.60, 0.97, progress))
			center(wordmark, "Guardião do Véu", Vector2(640.0, 465.0), 39, Color(PAPER, fade))
			draw_line(Vector2(602.0, 480.0), Vector2(678.0, 480.0), Color(LINE, fade), 1.0, true)
		center(title_font, "Guardião do Véu", Vector2(640.0, 671.0), 22, PAPER)
		bar(Vector2(346.0, 683.0), Vector2(588.0, 8.0), float(boss.hp) / boss.max_hp, Color("#9b4656") if boss.phase == 2 else Color("#793c48"))
		if boss.poise > 0.0:
			bar(Vector2(531.0, 696.0), Vector2(218.0, 3.0), boss.poise / boss.POISE_MAX, Color("#c5a465"))
	if game.locked:
		var position: Vector3 = boss.global_position + Vector3.UP * (5.3 if boss.state == "rise" else 6.6)
		if not game.camera.is_position_behind(position):
			var pixel: Vector2 = game.camera.unproject_position(position)
			diamond(pixel / Vector2(game.resolution) * Vector2(1280.0, 720.0), 3.1, Color(PAPER, 0.81))

func draw_confrontation() -> void:
	var film: RefCounted = game.automation
	var bar_height: float = size.y * film.bars
	film_layer.draw_set_transform(Vector2.ZERO)
	if bar_height > 0.0:
		film_layer.draw_rect(Rect2(Vector2.ZERO, Vector2(size.x, bar_height)), Color.BLACK)
		film_layer.draw_rect(Rect2(Vector2(0.0, size.y - bar_height), Vector2(size.x, bar_height)), Color.BLACK)
	if film.card_alpha > 0.0:
		var scale_factor := minf(size.x / 1280.0, size.y / 720.0)
		var origin := (size - Vector2(1280.0, 720.0) * scale_factor) * 0.5
		film_layer.draw_set_transform(origin, 0.0, Vector2.ONE * scale_factor)
		var title_width := wordmark.get_string_size(film.card, HORIZONTAL_ALIGNMENT_LEFT, -1, 43).x
		film_layer.draw_string(wordmark, Vector2(640.0 - title_width * 0.5, 463.0), film.card,
			HORIZONTAL_ALIGNMENT_LEFT, -1, 43, Color(PAPER, film.card_alpha))
		film_layer.draw_line(Vector2(593.0, 484.0), Vector2(687.0, 484.0), Color(LINE, film.card_alpha), 1.0, true)
		film_layer.draw_set_transform(Vector2.ZERO)
	if film.dark > 0.0:
		film_layer.draw_rect(Rect2(Vector2.ZERO, size), Color(0.0, 0.0, 0.0, film.dark))

func overlay(state: String) -> void:
	draw_rect(Rect2(Vector2.ZERO, Vector2(1280.0, 720.0)), Color(0.022, 0.018, 0.029, 0.72 if state == "dead" else 0.55))
	var title: String = {"ready": "Templo do Véu", "dead": "VOCÊ MORREU", "won": "Guardião vencido", "paused": "Pausa"}[state]
	var button: String = {"ready": "Enter / A   Entrar", "dead": "Enter / A   Recomeçar", "won": "Enter / A   Jogar de novo", "paused": "Esc / Menu   Voltar"}[state]
	var tone := Color("#be6267") if state == "dead" else PAPER
	draw_line(Vector2(592.0, 282.0), Vector2(688.0, 282.0), LINE, 1.0)
	diamond(Vector2(640.0, 282.0), 4.0, PAPER)
	center(wordmark, title, Vector2(640.0, 366.0), 62, tone)
	center(sans, button, Vector2(640.0, 449.0), 17, PAPER)
	if state == "ready":
		center(sans, "WASD mover    Shift correr    Espaço rolar    Mouse atacar    Q / roda travar mira    F aparar    G guarda    E poção", Vector2(640.0, 637.0), 15, DUSK)
		center(sans, "Analógicos mover e olhar    L3 correr    B rolar    RB/RT atacar    R3 travar mira    Y aparar    LB/LT guarda    X poção", Vector2(640.0, 660.0), 15, DUSK)

func center(font: Font, value: String, origin: Vector2, pixels: int, color: Color) -> void:
	var width := font.get_string_size(value, HORIZONTAL_ALIGNMENT_LEFT, -1, pixels).x
	draw_string(font, origin - Vector2(width * 0.5, 0.0), value, HORIZONTAL_ALIGNMENT_LEFT, -1, pixels, color)

func diamond(at: Vector2, radius: float, color: Color) -> void:
	draw_texture_rect(diamond_stamp,Rect2(at-Vector2.ONE*radius,Vector2.ONE*radius*2.),false,color)

func bar(at: Vector2, dimensions: Vector2, amount: float, fill: Color) -> void:
	draw_rect(Rect2(at - Vector2.ONE, dimensions + Vector2.ONE * 2.0), Color("#17141d"))
	draw_rect(Rect2(at, dimensions), Color("#332b34"))
	draw_rect(Rect2(at, dimensions * Vector2(clampf(amount, 0.0, 1.0), 1.0)), fill)
	draw_line(at + Vector2.LEFT * 5.0, at + Vector2.LEFT * 5.0 + Vector2.DOWN * dimensions.y, LINE, 1.0)
	draw_line(at + Vector2.RIGHT * (dimensions.x + 5.0), at + Vector2.RIGHT * (dimensions.x + 5.0) + Vector2.DOWN * dimensions.y, LINE, 1.0)

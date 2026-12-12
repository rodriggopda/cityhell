extends Control
class_name PromptBubble
# Balao de conversa para os avisos de interacao ("[E] Pegar Caixote"). Fica sobre o item e segue a camera.
# Cada linha do texto separada por "   |   " vira uma linha do balao; o "[E]" inicial vira uma tecla.

# Mesmas cores da barra de itens, para o balao parecer parte do jogo e nao chamar mais atencao que a cena.
const FONT_SIZE := 12
const PAD := Vector2(9.0, 5.0)
const ROW_GAP := 3.0
const TAIL := 6.0
const PAPER := Color(0.06, 0.07, 0.09, 0.80)
const EDGE := Color(0.30, 0.34, 0.40, 0.75)
const INK := Color(0.86, 0.89, 0.93)
const KEY_BG := Color(0.76, 0.48, 0.12, 0.92)
const KEY_INK := Color(0.07, 0.06, 0.05)

var rows: Array[Dictionary] = []
var shown_text := ""
var target := Vector2.ZERO
var alpha := 0.0
var wanted := false
var font: Font


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	font = ThemeDB.fallback_font


## screen_pos: ponta do balao (acima do item). text vazio esconde.
func show_prompt(screen_pos: Vector2, text: String) -> void:
	wanted = text != ""
	if wanted:
		if text != shown_text:
			shown_text = text
			parse(text)
		if alpha < 0.05:
			target = screen_pos
		else:
			target = target.lerp(screen_pos, 0.35)
	queue_redraw()


func _process(delta: float) -> void:
	var goal := 1.0 if wanted else 0.0
	if not is_equal_approx(alpha, goal):
		alpha = move_toward(alpha, goal, delta * 7.0)
		queue_redraw()


func parse(text: String) -> void:
	rows.clear()
	for part in text.split("   |   "):
		var key := ""
		var label := part.strip_edges()
		if label.begins_with("["):
			var close := label.find("]")
			if close > 0:
				key = label.substr(1, close - 1)
				label = label.substr(close + 1).strip_edges()
		rows.append({"key": key, "label": label})


func _draw() -> void:
	if alpha <= 0.01 or rows.is_empty() or font == null:
		return
	var row_h := float(FONT_SIZE) + 6.0
	var key_w: Array[float] = []
	var width := 0.0
	for r in rows:
		var kw := 0.0
		if r["key"] != "":
			kw = font.get_string_size(r["key"], HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE - 2).x + 10.0
		key_w.append(kw)
		var lw := font.get_string_size(r["label"], HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE).x
		width = maxf(width, kw + (5.0 if kw > 0.0 else 0.0) + lw)
	var size_box := Vector2(width + PAD.x * 2.0, rows.size() * row_h + (rows.size() - 1) * ROW_GAP + PAD.y * 2.0)
	var rise := (1.0 - alpha) * 8.0
	var tip := target + Vector2(0.0, rise)
	var box := Rect2(Vector2(tip.x - size_box.x * 0.5, tip.y - TAIL - size_box.y), size_box)
	# mantem o balao dentro da tela
	box.position.x = clampf(box.position.x, 6.0, maxf(6.0, size.x - box.size.x - 6.0))
	box.position.y = clampf(box.position.y, 6.0, maxf(6.0, size.y - box.size.y - TAIL - 6.0))
	var tail_x := clampf(tip.x, box.position.x + 16.0, box.end.x - 16.0)
	var tail_y := box.end.y
	var paper := Color(PAPER.r, PAPER.g, PAPER.b, PAPER.a * alpha)
	var edge := Color(EDGE.r, EDGE.g, EDGE.b, EDGE.a * alpha)
	var tail := PackedVector2Array([Vector2(tail_x - 5.0, tail_y - 1.0), Vector2(tail_x + 5.0, tail_y - 1.0), Vector2(tail_x, tail_y + TAIL)])
	var sb := StyleBoxFlat.new()
	sb.bg_color = paper
	sb.border_color = edge
	sb.set_border_width_all(1)
	sb.set_corner_radius_all(3)
	draw_style_box(sb, box)
	draw_colored_polygon(tail, paper)
	draw_polyline(PackedVector2Array([tail[0], tail[2], tail[1]]), edge, 1.0)
	draw_line(Vector2(tail_x - 4.0, tail_y - 0.5), Vector2(tail_x + 4.0, tail_y - 0.5), Color(PAPER.r, PAPER.g, PAPER.b, 1.0 * alpha), 2.0)
	var y := box.position.y + PAD.y
	for i in rows.size():
		var r: Dictionary = rows[i]
		var x := box.position.x + PAD.x
		if key_w[i] > 0.0:
			var kb := StyleBoxFlat.new()
			kb.bg_color = Color(KEY_BG.r, KEY_BG.g, KEY_BG.b, KEY_BG.a * alpha)
			kb.set_corner_radius_all(2)
			draw_style_box(kb, Rect2(Vector2(x, y), Vector2(key_w[i], row_h)))
			draw_string(font, Vector2(x, y + row_h * 0.5 + 3.5), r["key"], HORIZONTAL_ALIGNMENT_CENTER, key_w[i], FONT_SIZE - 2, Color(KEY_INK.r, KEY_INK.g, KEY_INK.b, alpha))
			x += key_w[i] + 5.0
		draw_string(font, Vector2(x, y + row_h * 0.5 + 4.5), r["label"], HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE, Color(INK.r, INK.g, INK.b, alpha))
		y += row_h + ROW_GAP

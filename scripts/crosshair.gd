class_name Crosshair
extends Control
# Mira no centro da tela (3a pessoa). Ponto central e quatro tracos com contorno escuro.

const GAP := 5.0
const LENGTH := 7.0
const THICK := 2.0
const COLOR := Color(0.96, 0.97, 0.99, 0.9)
const COLOR_THROW := Color(1.0, 0.55, 0.3, 0.95)
const OUTLINE := Color(0.02, 0.03, 0.05, 0.75)

var throwing := false


func _init() -> void:
	set_anchors_preset(PRESET_CENTER)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func set_throwing(value: bool) -> void:
	if value != throwing:
		throwing = value
		queue_redraw()


func _draw() -> void:
	var col := COLOR_THROW if throwing else COLOR
	var bars: Array[Rect2] = [Rect2(-THICK * 0.5, -GAP - LENGTH, THICK, LENGTH), Rect2(-THICK * 0.5, GAP, THICK, LENGTH), Rect2(-GAP - LENGTH, -THICK * 0.5, LENGTH, THICK), Rect2(GAP, -THICK * 0.5, LENGTH, THICK), Rect2(-THICK * 0.5, -THICK * 0.5, THICK, THICK)]
	for r in bars:
		draw_rect(r.grow(1.0), OUTLINE)
	for r in bars:
		draw_rect(r, col)

class_name InventoryHUD
extends Control

signal drop_requested(item: Dictionary)

const HOTBAR_COUNT := 4
const GRID_COLS := 4
const GRID_ROWS := 3
const TABS := [
	{"id": "all", "label": "TUDO"},
	{"id": "weapon", "label": "ARMAS"},
	{"id": "consumable", "label": "MÉDICO"},
	{"id": "gear", "label": "ITENS"},
	{"id": "ammo", "label": "MUNIÇÃO"},
]

const COL_BG := Color(0.05, 0.06, 0.075, 0.88)
const COL_CARD := Color(0.09, 0.10, 0.12, 0.94)
const COL_CARD_EMPTY := Color(0.06, 0.07, 0.085, 0.62)
const COL_BORDER := Color(0.24, 0.27, 0.32, 0.85)
const COL_BORDER_SEL := Color(0.95, 0.96, 0.98, 1.0)
const COL_AMBER := Color(0.76, 0.48, 0.12, 0.96)
const COL_AMBER_BRIGHT := Color(0.95, 0.64, 0.18, 1.0)
const COL_TEXT := Color(0.92, 0.94, 0.96, 0.96)
const COL_MUTED := Color(0.56, 0.60, 0.66, 0.90)

var inv: InventorySystem
var panel_open: bool = false
var active_tab: int = 0
var selected_grid: int = 0
var filtered_indices: Array[int] = []

var hotbar_root: HBoxContainer
var toast_label: Label
var toast_timer: float = 0.0

var overlay: Control
var tab_bar: HBoxContainer
var top_stats_lbl: Label
var grid_box: GridContainer
var detail_title: Label
var detail_meta: Label
var detail_desc: Label
var equip_summary: Label
var weight_val_lbl: Label
var weight_tag_lbl: Label
var weight_bar_fill: ColorRect
var btn_use: Button
var btn_drop: Button


class BackpackSketch extends Control:
	var has_pack: bool = true
	var weapon_name: String = ""

	func _draw() -> void:
		var w := size.x
		var h := size.y
		var cx := w * 0.5
		var top_y := 26.0
		# Silhueta discreta do Roderick ao fundo
		draw_circle(Vector2(cx, top_y + 24), 19.0, Color(0.16, 0.18, 0.22, 0.85))
		draw_rect(Rect2(cx - 38, top_y + 48, 76, 108), Color(0.14, 0.16, 0.20, 0.85), true)
		draw_rect(Rect2(cx - 56, top_y + 54, 16, 86), Color(0.13, 0.15, 0.19, 0.82), true)
		draw_rect(Rect2(cx + 40, top_y + 54, 16, 86), Color(0.13, 0.15, 0.19, 0.82), true)
		# Contorno da mochila tática no centro (referência visual)
		var pack_rect := Rect2(cx - 46, top_y + 56, 92, 104)
		var stroke := Color(0.48, 0.54, 0.62, 0.65) if has_pack else Color(0.45, 0.20, 0.20, 0.65)
		draw_rect(pack_rect, Color(0.08, 0.10, 0.12, 0.45), true)
		draw_rect(pack_rect, stroke, false, 1.5)
		draw_rect(Rect2(cx - 26, top_y + 38, 52, 18), stroke, false, 1.5)
		draw_rect(Rect2(cx - 34, top_y + 114, 68, 34), stroke, false, 1.2)
		# Cantoneiras minimalistas do visor
		var m := 10.0
		var tk := 10.0
		var c := Color(0.32, 0.36, 0.42, 0.7)
		draw_line(Vector2(m, m), Vector2(m + tk, m), c, 1.2)
		draw_line(Vector2(m, m), Vector2(m, m + tk), c, 1.2)
		draw_line(Vector2(w - m, m), Vector2(w - m - tk, m), c, 1.2)
		draw_line(Vector2(w - m, m), Vector2(w - m, m + tk), c, 1.2)
		draw_line(Vector2(m, h - m), Vector2(m + tk, h - m), c, 1.2)
		draw_line(Vector2(m, h - m), Vector2(m, h - m - tk), c, 1.2)
		draw_line(Vector2(w - m, h - m), Vector2(w - m - tk, h - m), c, 1.2)
		draw_line(Vector2(w - m, h - m), Vector2(w - m, h - m - tk), c, 1.2)


class EmptySlotFrame extends Control:
	func _draw() -> void:
		draw_rect(Rect2(Vector2.ZERO, size), COL_CARD_EMPTY, true)
		var c := Color(0.24, 0.27, 0.32, 0.55)
		var l := 7.0
		draw_line(Vector2(0, 0), Vector2(l, 0), c, 1.0)
		draw_line(Vector2(0, 0), Vector2(0, l), c, 1.0)
		draw_line(Vector2(size.x, 0), Vector2(size.x - l, 0), c, 1.0)
		draw_line(Vector2(size.x, 0), Vector2(size.x, l), c, 1.0)
		draw_line(Vector2(0, size.y), Vector2(l, size.y), c, 1.0)
		draw_line(Vector2(0, size.y), Vector2(0, size.y - l), c, 1.0)
		draw_line(Vector2(size.x, size.y), Vector2(size.x - l, size.y), c, 1.0)
		draw_line(Vector2(size.x, size.y), Vector2(size.x, size.y - l), c, 1.0)


func make_item_icon(item_id: String, minimum_size: Vector2) -> TextureRect:
	var icon := TextureRect.new()
	var path := "res://assets/textures/ui/inventory/%s.svg" % item_id
	if not ResourceLoader.exists(path):
		path = "res://assets/textures/ui/inventory/unknown.svg"
	icon.texture = load(path) as Texture2D
	icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	icon.custom_minimum_size = minimum_size
	icon.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	return icon


func make_panel_style(bg: Color, border: Color, bw: int = 1) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.border_width_left = bw
	sb.border_width_right = bw
	sb.border_width_top = bw
	sb.border_width_bottom = bw
	return sb


func setup(inventory_ref: InventorySystem) -> void:
	inv = inventory_ref
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	build_hotbar()
	build_overlay()
	inv.inventory_changed.connect(refresh)
	inv.equipped_changed.connect(func(_it: Dictionary) -> void: refresh())
	inv.status_message.connect(show_toast)
	refresh()


func build_hotbar() -> void:
	hotbar_root = HBoxContainer.new()
	hotbar_root.set_anchors_preset(PRESET_BOTTOM_LEFT)
	hotbar_root.offset_left = 18
	hotbar_root.offset_top = -56
	hotbar_root.offset_right = 560
	hotbar_root.offset_bottom = -14
	hotbar_root.add_theme_constant_override("separation", 6)
	hotbar_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(hotbar_root)

	toast_label = Label.new()
	toast_label.set_anchors_preset(PRESET_BOTTOM_LEFT)
	toast_label.offset_left = 20
	toast_label.offset_top = -72
	toast_label.offset_right = 460
	toast_label.offset_bottom = -48
	toast_label.add_theme_font_size_override("font_size", 13)
	toast_label.add_theme_color_override("font_color", COL_AMBER_BRIGHT)
	toast_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(toast_label)


func build_overlay() -> void:
	overlay = Control.new()
	overlay.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	overlay.visible = false
	overlay.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(overlay)

	var bg := ColorRect.new()
	bg.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	bg.color = COL_BG
	overlay.add_child(bg)

	# Barra superior minimalista com abas e resumo de carga
	var top_bar := PanelContainer.new()
	top_bar.set_anchors_preset(PRESET_TOP_WIDE)
	top_bar.offset_left = 28
	top_bar.offset_top = 18
	top_bar.offset_right = -28
	top_bar.offset_bottom = 62
	top_bar.add_theme_stylebox_override("panel", make_panel_style(Color(0.07, 0.08, 0.10, 0.92), Color(0.20, 0.22, 0.26, 0.8), 1))
	overlay.add_child(top_bar)

	var top_row := HBoxContainer.new()
	top_row.add_theme_constant_override("separation", 20)
	top_bar.add_child(top_row)

	var title_lbl := Label.new()
	title_lbl.text = "  <  INVENTÁRIO"
	title_lbl.custom_minimum_size = Vector2(180, 40)
	title_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	title_lbl.add_theme_font_size_override("font_size", 15)
	title_lbl.add_theme_color_override("font_color", COL_TEXT)
	top_row.add_child(title_lbl)

	tab_bar = HBoxContainer.new()
	tab_bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	tab_bar.add_theme_constant_override("separation", 8)
	top_row.add_child(tab_bar)

	top_stats_lbl = Label.new()
	top_stats_lbl.custom_minimum_size = Vector2(190, 40)
	top_stats_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	top_stats_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	top_stats_lbl.add_theme_font_size_override("font_size", 13)
	top_stats_lbl.add_theme_color_override("font_color", COL_TEXT)
	top_row.add_child(top_stats_lbl)

	# Corpo principal: grade de itens a esquerda + painel da mochila/peso a direita
	var body := HBoxContainer.new()
	body.set_anchors_preset(PRESET_FULL_RECT)
	body.offset_left = 36
	body.offset_top = 82
	body.offset_right = -36
	body.offset_bottom = -28
	body.add_theme_constant_override("separation", 26)
	overlay.add_child(body)

	var left_col := VBoxContainer.new()
	left_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	left_col.size_flags_stretch_ratio = 1.8
	left_col.add_theme_constant_override("separation", 10)
	body.add_child(left_col)

	var grid_panel := PanelContainer.new()
	grid_panel.size_flags_vertical = Control.SIZE_EXPAND_FILL
	grid_panel.add_theme_stylebox_override("panel", make_panel_style(Color(0.055, 0.065, 0.08, 0.72), Color(0.18, 0.20, 0.25, 0.7), 1))
	left_col.add_child(grid_panel)

	var grid_pad := MarginContainer.new()
	grid_pad.add_theme_constant_override("margin_left", 14)
	grid_pad.add_theme_constant_override("margin_right", 14)
	grid_pad.add_theme_constant_override("margin_top", 14)
	grid_pad.add_theme_constant_override("margin_bottom", 14)
	grid_panel.add_child(grid_pad)

	grid_box = GridContainer.new()
	grid_box.columns = GRID_COLS
	grid_box.add_theme_constant_override("h_separation", 10)
	grid_box.add_theme_constant_override("v_separation", 10)
	grid_pad.add_child(grid_box)

	var footer_hint := Label.new()
	footer_hint.text = "Q / E Abas   |   WASD / Mouse Selecionar   |   ENTER Equipar / Usar   |   X Soltar   |   I / ESC Fechar"
	footer_hint.add_theme_font_size_override("font_size", 11)
	footer_hint.add_theme_color_override("font_color", COL_MUTED)
	left_col.add_child(footer_hint)

	# Painel direito: MOCHILA + Silhueta Roderick + Detalhes + Peso + Acoes
	var right_col := VBoxContainer.new()
	right_col.custom_minimum_size = Vector2(290, 0)
	right_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right_col.size_flags_stretch_ratio = 0.85
	right_col.add_theme_constant_override("separation", 10)
	body.add_child(right_col)

	var pack_head := ColorRect.new()
	pack_head.color = Color(0.28, 0.30, 0.34, 0.72)
	pack_head.custom_minimum_size = Vector2(0, 28)
	right_col.add_child(pack_head)
	var pack_lbl := Label.new()
	pack_lbl.text = "  MOCHILA  //  RODERICK"
	pack_lbl.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	pack_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	pack_lbl.add_theme_font_size_override("font_size", 13)
	pack_lbl.add_theme_color_override("font_color", COL_TEXT)
	pack_head.add_child(pack_lbl)

	var sketch_panel := PanelContainer.new()
	sketch_panel.size_flags_vertical = Control.SIZE_EXPAND_FILL
	sketch_panel.add_theme_stylebox_override("panel", make_panel_style(Color(0.06, 0.07, 0.09, 0.78), Color(0.20, 0.22, 0.26, 0.8), 1))
	right_col.add_child(sketch_panel)

	var sketch_box := VBoxContainer.new()
	sketch_panel.add_child(sketch_box)

	var sketch := BackpackSketch.new()
	sketch.size_flags_vertical = Control.SIZE_EXPAND_FILL
	sketch.custom_minimum_size = Vector2(0, 200)
	sketch_box.add_child(sketch)

	equip_summary = Label.new()
	equip_summary.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	equip_summary.add_theme_font_size_override("font_size", 12)
	equip_summary.add_theme_color_override("font_color", COL_AMBER_BRIGHT)
	sketch_box.add_child(equip_summary)

	var info_panel := PanelContainer.new()
	info_panel.custom_minimum_size = Vector2(0, 96)
	info_panel.add_theme_stylebox_override("panel", make_panel_style(Color(0.08, 0.09, 0.11, 0.90), Color(0.22, 0.25, 0.30, 0.8), 1))
	right_col.add_child(info_panel)

	var info_pad := MarginContainer.new()
	info_pad.add_theme_constant_override("margin_left", 10)
	info_pad.add_theme_constant_override("margin_right", 10)
	info_pad.add_theme_constant_override("margin_top", 8)
	info_pad.add_theme_constant_override("margin_bottom", 8)
	info_panel.add_child(info_pad)

	var info_v := VBoxContainer.new()
	info_v.add_theme_constant_override("separation", 3)
	info_pad.add_child(info_v)

	detail_title = Label.new()
	detail_title.add_theme_font_size_override("font_size", 14)
	detail_title.add_theme_color_override("font_color", COL_TEXT)
	info_v.add_child(detail_title)

	detail_meta = Label.new()
	detail_meta.add_theme_font_size_override("font_size", 11)
	detail_meta.add_theme_color_override("font_color", COL_AMBER_BRIGHT)
	info_v.add_child(detail_meta)

	detail_desc = Label.new()
	detail_desc.autowrap_mode = TextServer.AUTOWRAP_WORD
	detail_desc.add_theme_font_size_override("font_size", 12)
	detail_desc.add_theme_color_override("font_color", COL_MUTED)
	info_v.add_child(detail_desc)

	# Bloco PESO (identico ao rodape WEIGHT da referencia)
	var weight_box := VBoxContainer.new()
	weight_box.add_theme_constant_override("separation", 4)
	right_col.add_child(weight_box)

	var w_head := ColorRect.new()
	w_head.color = Color(0.26, 0.28, 0.32, 0.78)
	w_head.custom_minimum_size = Vector2(0, 20)
	weight_box.add_child(w_head)
	var w_lbl := Label.new()
	w_lbl.text = "  PESO"
	w_lbl.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	w_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	w_lbl.add_theme_font_size_override("font_size", 11)
	w_lbl.add_theme_color_override("font_color", COL_TEXT)
	w_head.add_child(w_lbl)

	var w_row := HBoxContainer.new()
	weight_box.add_child(w_row)
	weight_val_lbl = Label.new()
	weight_val_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	weight_val_lbl.add_theme_font_size_override("font_size", 14)
	weight_val_lbl.add_theme_color_override("font_color", COL_TEXT)
	w_row.add_child(weight_val_lbl)
	weight_tag_lbl = Label.new()
	weight_tag_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	weight_tag_lbl.add_theme_font_size_override("font_size", 12)
	weight_tag_lbl.add_theme_color_override("font_color", COL_MUTED)
	w_row.add_child(weight_tag_lbl)

	var w_track := ColorRect.new()
	w_track.color = Color(0.14, 0.16, 0.19, 0.95)
	w_track.custom_minimum_size = Vector2(0, 5)
	weight_box.add_child(w_track)
	weight_bar_fill = ColorRect.new()
	weight_bar_fill.color = COL_AMBER_BRIGHT
	weight_bar_fill.size = Vector2(40, 5)
	w_track.add_child(weight_bar_fill)

	# Botoes de acao no rodape direito
	var act_row := HBoxContainer.new()
	act_row.add_theme_constant_override("separation", 8)
	right_col.add_child(act_row)

	btn_use = make_action_btn("EQUIPAR", true)
	btn_use.pressed.connect(activate_selected)
	act_row.add_child(btn_use)

	btn_drop = make_action_btn("SOLTAR", false)
	btn_drop.pressed.connect(drop_selected)
	act_row.add_child(btn_drop)

	var btn_back := make_action_btn("VOLTAR", false)
	btn_back.pressed.connect(func() -> void:
		if get_parent() != null and get_parent().has_method("toggle_inventory_panel"):
			get_parent().call("toggle_inventory_panel")
		else:
			set_open(false)
	)
	act_row.add_child(btn_back)


func make_action_btn(label: String, accent: bool) -> Button:
	var b := Button.new()
	b.text = label
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.custom_minimum_size = Vector2(0, 34)
	b.add_theme_font_size_override("font_size", 12)
	b.add_theme_color_override("font_color", COL_TEXT)
	var bg := COL_AMBER if accent else Color(0.14, 0.16, 0.20, 0.95)
	var border := COL_AMBER_BRIGHT if accent else Color(0.32, 0.36, 0.42, 0.9)
	b.add_theme_stylebox_override("normal", make_panel_style(bg, border, 1))
	b.add_theme_stylebox_override("hover", make_panel_style(bg.lightened(0.12), COL_BORDER_SEL, 1))
	b.add_theme_stylebox_override("pressed", make_panel_style(bg.darkened(0.12), COL_BORDER_SEL, 1))
	b.add_theme_stylebox_override("focus", make_panel_style(bg, COL_BORDER_SEL, 1))
	return b


func is_open() -> bool:
	return panel_open


func set_open(open_state: bool) -> void:
	panel_open = open_state
	if overlay != null:
		overlay.visible = panel_open
	if panel_open and inv != null:
		rebuild_filtered()
		selected_grid = 0
		for i in range(filtered_indices.size()):
			if filtered_indices[i] == inv.equipped_index:
				selected_grid = i
				break
	refresh()


func show_toast(msg: String) -> void:
	if toast_label == null:
		return
	toast_label.text = msg
	toast_label.modulate.a = 1.0
	toast_timer = 2.6


func _process(delta: float) -> void:
	if toast_timer > 0.0:
		toast_timer -= delta
		if toast_timer < 0.6 and toast_label != null:
			toast_label.modulate.a = clampf(toast_timer / 0.6, 0.0, 1.0)
	elif toast_label != null and toast_label.text != "":
		toast_label.text = ""


func rebuild_filtered() -> void:
	filtered_indices.clear()
	if inv == null:
		return
	var tab_id := str(TABS[active_tab]["id"])
	for i in range(inv.slots.size()):
		var cat := str(inv.slots[i].get("category", "gear"))
		if tab_id == "all" or cat == tab_id:
			filtered_indices.append(i)
	if filtered_indices.is_empty():
		selected_grid = 0
	else:
		selected_grid = clampi(selected_grid, 0, filtered_indices.size() - 1)


func get_selected_slot_index() -> int:
	if selected_grid >= 0 and selected_grid < filtered_indices.size():
		return filtered_indices[selected_grid]
	return -1


func activate_selected() -> void:
	var idx := get_selected_slot_index()
	if idx >= 0 and inv != null:
		inv.equip_slot(idx)
		refresh()


func drop_selected() -> void:
	var idx := get_selected_slot_index()
	if idx >= 0 and inv != null:
		var dropped := inv.drop_slot(idx)
		if not dropped.is_empty():
			drop_requested.emit(dropped)
		refresh()


func refresh() -> void:
	if inv == null or hotbar_root == null:
		return
	# Hotbar minimalista in-game com linha ambar no equipado
	for ch in hotbar_root.get_children():
		ch.queue_free()
	var shown := mini(HOTBAR_COUNT, inv.slots.size())
	for i in range(shown):
		var item := inv.slots[i]
		var active := i == inv.equipped_index
		var slot := PanelContainer.new()
		slot.custom_minimum_size = Vector2(124, 38)
		slot.mouse_filter = Control.MOUSE_FILTER_IGNORE
		slot.add_theme_stylebox_override("panel", make_panel_style(Color(0.08, 0.09, 0.11, 0.84), COL_AMBER_BRIGHT if active else Color(0.24, 0.27, 0.32, 0.65), 1))
		var v := VBoxContainer.new()
		v.add_theme_constant_override("separation", 0)
		v.mouse_filter = Control.MOUSE_FILTER_IGNORE
		slot.add_child(v)
		var row := HBoxContainer.new()
		row.size_flags_vertical = Control.SIZE_EXPAND_FILL
		row.add_theme_constant_override("separation", 2)
		row.mouse_filter = Control.MOUSE_FILTER_IGNORE
		v.add_child(row)
		var icon := make_item_icon(str(item.get("id", "")), Vector2(34, 30))
		icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
		icon.modulate = Color(1, 1, 1, 1.0 if active else 0.72)
		row.add_child(icon)
		var lbl := Label.new()
		lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		lbl.size_flags_vertical = Control.SIZE_EXPAND_FILL
		lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
		lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		var cnt := int(item.get("count", 1))
		var suffix := (" x%d" % cnt) if cnt > 1 else ""
		lbl.text = "%d  %s%s" % [i + 1, str(item.get("short", "ITEM")), suffix]
		lbl.add_theme_font_size_override("font_size", 10)
		lbl.add_theme_color_override("font_color", COL_TEXT if active else Color(0.76, 0.80, 0.86, 0.82))
		row.add_child(lbl)
		var bar := ColorRect.new()
		bar.custom_minimum_size = Vector2(0, 3)
		bar.color = COL_AMBER_BRIGHT if active else Color(0.0, 0.0, 0.0, 0.0)
		v.add_child(bar)
		hotbar_root.add_child(slot)

	var bag_hint := Label.new()
	bag_hint.text = "  [I] MOCHILA %d/%d" % [inv.slots.size(), InventorySystem.MAX_SLOTS]
	bag_hint.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	bag_hint.add_theme_font_size_override("font_size", 11)
	bag_hint.add_theme_color_override("font_color", COL_MUTED)
	hotbar_root.add_child(bag_hint)

	if not panel_open:
		return
	rebuild_filtered()

	# Abas superiores
	for ch in tab_bar.get_children():
		ch.queue_free()
	for ti in range(TABS.size()):
		var is_act := ti == active_tab
		var tb := Button.new()
		tb.text = str(TABS[ti]["label"])
		tb.custom_minimum_size = Vector2(88, 36)
		tb.add_theme_font_size_override("font_size", 12)
		tb.add_theme_color_override("font_color", COL_AMBER_BRIGHT if is_act else COL_MUTED)
		var sb := make_panel_style(Color(0.14, 0.16, 0.19, 0.85) if is_act else Color(0, 0, 0, 0), COL_AMBER_BRIGHT if is_act else Color(0, 0, 0, 0), 0)
		sb.border_width_bottom = 2 if is_act else 0
		tb.add_theme_stylebox_override("normal", sb)
		tb.add_theme_stylebox_override("hover", sb)
		tb.add_theme_stylebox_override("pressed", sb)
		tb.add_theme_stylebox_override("focus", sb)
		var cap_ti := ti
		tb.pressed.connect(func() -> void:
			active_tab = cap_ti
			selected_grid = 0
			refresh()
		)
		tab_bar.add_child(tb)

	var total_w := inv.get_total_weight()
	top_stats_lbl.text = "%.1f KG   |   %d/%d SLOTS  " % [total_w, inv.slots.size(), InventorySystem.MAX_SLOTS]

	# Grade de cards taticos (4x3)
	for ch in grid_box.get_children():
		ch.queue_free()
	var total_cells := GRID_COLS * GRID_ROWS
	for gi in range(total_cells):
		if gi < filtered_indices.size():
			var real_idx := filtered_indices[gi]
			var item := inv.slots[real_idx]
			var is_sel := gi == selected_grid
			var is_eq := real_idx == inv.equipped_index
			var card := PanelContainer.new()
			card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			card.size_flags_vertical = Control.SIZE_EXPAND_FILL
			card.custom_minimum_size = Vector2(126, 132)
			card.add_theme_stylebox_override("panel", make_panel_style(COL_CARD, COL_BORDER_SEL if is_sel else COL_BORDER, 2 if is_sel else 1))
			var cap_gi := gi
			card.gui_input.connect(func(ev: InputEvent) -> void:
				if ev is InputEventMouseButton and ev.pressed:
					selected_grid = cap_gi
					if ev.button_index == MOUSE_BUTTON_LEFT and ev.double_click:
						activate_selected()
					elif ev.button_index == MOUSE_BUTTON_RIGHT:
						drop_selected()
					else:
						refresh()
			)

			var cv := VBoxContainer.new()
			cv.add_theme_constant_override("separation", 0)
			card.add_child(cv)

			var top_tag := Label.new()
			top_tag.text = " %s" % str(item.get("short", "ITEM"))
			top_tag.add_theme_font_size_override("font_size", 10)
			top_tag.add_theme_color_override("font_color", COL_MUTED)
			cv.add_child(top_tag)

			var glyph := make_item_icon(str(item.get("id", "")), Vector2(92, 88))
			glyph.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			glyph.size_flags_vertical = Control.SIZE_EXPAND_FILL
			glyph.mouse_filter = Control.MOUSE_FILTER_IGNORE
			cv.add_child(glyph)

			var strip := ColorRect.new()
			strip.custom_minimum_size = Vector2(0, 22)
			strip.color = COL_AMBER if is_eq else Color(0.14, 0.16, 0.19, 0.96)
			strip.mouse_filter = Control.MOUSE_FILTER_IGNORE
			cv.add_child(strip)

			var s_lbl := Label.new()
			s_lbl.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
			s_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
			s_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
			var cnt := int(item.get("count", 1))
			var wt := float(item.get("weight", 0.5)) * float(cnt)
			if is_eq:
				s_lbl.text = "EQUIP  "
			elif cnt > 1:
				s_lbl.text = "x%d  " % cnt
			else:
				s_lbl.text = "%.1fkg  " % wt
			s_lbl.add_theme_font_size_override("font_size", 11)
			s_lbl.add_theme_color_override("font_color", Color(0.06, 0.06, 0.08) if is_eq else COL_TEXT)
			strip.add_child(s_lbl)
			grid_box.add_child(card)
		else:
			var empty := EmptySlotFrame.new()
			empty.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			empty.size_flags_vertical = Control.SIZE_EXPAND_FILL
			empty.custom_minimum_size = Vector2(126, 132)
			grid_box.add_child(empty)

	# Painel direito (detalhes + peso + equipado)
	var eq := inv.get_equipped()
	equip_summary.text = "MÃO: %s" % str(eq.get("name", "Mãos Livres")).to_upper()
	var sel_idx := get_selected_slot_index()
	if sel_idx >= 0:
		var it := inv.slots[sel_idx]
		detail_title.text = str(it.get("name", "Item")).to_upper()
		var cnt := int(it.get("count", 1))
		var wt := float(it.get("weight", 0.5)) * float(cnt)
		var cat := str(it.get("category", "gear"))
		detail_meta.text = "%.1f KG   |   QTD %d" % [wt, cnt]
		detail_desc.text = str(it.get("desc", ""))
		btn_use.text = "USAR" if cat == "consumable" else "EQUIPAR"
		btn_use.disabled = false
		btn_drop.disabled = bool(it.get("locked", false))
	else:
		detail_title.text = "NENHUM ITEM"
		detail_meta.text = "ABA VAZIA"
		detail_desc.text = "Colete suprimentos na rua ou dentro dos prédios usando [B]."
		btn_use.disabled = true
		btn_drop.disabled = true

	weight_val_lbl.text = "%.1f KG" % total_w
	weight_tag_lbl.text = inv.get_weight_label()
	var fill_ratio := clampf(total_w / InventorySystem.MAX_WEIGHT, 0.02, 1.0)
	weight_bar_fill.anchor_right = fill_ratio
	weight_bar_fill.offset_right = 0.0


func handle_input(event: InputEvent) -> bool:
	if not panel_open or inv == null:
		return false
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_I or event.keycode == KEY_TAB or event.keycode == KEY_ESCAPE:
			set_open(false)
			return true
		if event.keycode == KEY_Q:
			active_tab = (active_tab - 1 + TABS.size()) % TABS.size()
			selected_grid = 0
			refresh()
			return true
		if event.keycode == KEY_E:
			active_tab = (active_tab + 1) % TABS.size()
			selected_grid = 0
			refresh()
			return true
		if not filtered_indices.is_empty():
			if event.keycode == KEY_D or event.keycode == KEY_RIGHT:
				selected_grid = (selected_grid + 1) % filtered_indices.size()
				refresh()
				return true
			if event.keycode == KEY_A or event.keycode == KEY_LEFT:
				selected_grid = (selected_grid - 1 + filtered_indices.size()) % filtered_indices.size()
				refresh()
				return true
			if event.keycode == KEY_S or event.keycode == KEY_DOWN:
				selected_grid = mini(filtered_indices.size() - 1, selected_grid + GRID_COLS)
				refresh()
				return true
			if event.keycode == KEY_W or event.keycode == KEY_UP:
				selected_grid = maxi(0, selected_grid - GRID_COLS)
				refresh()
				return true
		if event.keycode == KEY_ENTER or event.keycode == KEY_KP_ENTER:
			activate_selected()
			return true
		if event.keycode == KEY_X:
			drop_selected()
			return true
	elif event is InputEventJoypadButton and event.pressed:
		if event.button_index == JOY_BUTTON_B:
			set_open(false)
			return true
		if event.button_index == JOY_BUTTON_LEFT_SHOULDER:
			active_tab = (active_tab - 1 + TABS.size()) % TABS.size()
			selected_grid = 0
			refresh()
			return true
		if event.button_index == JOY_BUTTON_RIGHT_SHOULDER:
			active_tab = (active_tab + 1) % TABS.size()
			selected_grid = 0
			refresh()
			return true
		if not filtered_indices.is_empty():
			if event.button_index == JOY_BUTTON_DPAD_RIGHT:
				selected_grid = (selected_grid + 1) % filtered_indices.size()
				refresh()
				return true
			if event.button_index == JOY_BUTTON_DPAD_LEFT:
				selected_grid = (selected_grid - 1 + filtered_indices.size()) % filtered_indices.size()
				refresh()
				return true
			if event.button_index == JOY_BUTTON_DPAD_DOWN:
				selected_grid = mini(filtered_indices.size() - 1, selected_grid + GRID_COLS)
				refresh()
				return true
			if event.button_index == JOY_BUTTON_DPAD_UP:
				selected_grid = maxi(0, selected_grid - GRID_COLS)
				refresh()
				return true
		if event.button_index == JOY_BUTTON_A:
			activate_selected()
			return true
		if event.button_index == JOY_BUTTON_X:
			drop_selected()
			return true
	return false

extends Control
class_name GameMenu

signal play_requested
signal resume_requested
signal settings_changed(cfg: Dictionary)

const SETTINGS_PATH := "user://settings.cfg"

const RES_LABELS := {
	2: "426x240",
	3: "640x360",
	4: "960x540",
	5: "NATIVA (CHEIA)",
}

enum Screen { CLOSED, TITLE, PAUSE, OPTIONS, CONTROLS }

var screen: Screen = Screen.TITLE
var return_screen: Screen = Screen.TITLE
var selected_idx: int = 0
var stick_cooldown: float = 0.0

var cfg := {
	"res_level": 5,
	"pixel_fx": true,
	"joy_sens": 2.4,
	"mouse_sens": 1.0,
	"invert_y": false,
	"fullscreen": false,
	"show_hud": true,
	"volume": 0.8,
}

var ui_player: AudioStreamPlayer
var ui_sounds := {}

var backdrop: ColorRect
var side_veil: TextureRect
var title_label: Label
var body_box: VBoxContainer
var footer_label: Label

var menu_entries: Array[Dictionary] = []
var row_buttons: Array[Button] = []
var row_left_labels: Array[Label] = []
var row_right_labels: Array[Label] = []


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	load_settings()
	ui_player = AudioStreamPlayer.new()
	ui_player.volume_db = -6.0
	add_child(ui_player)
	build_ui()
	open_screen(Screen.TITLE)


func is_open() -> bool:
	return screen != Screen.CLOSED


func load_settings() -> void:
	var cf := ConfigFile.new()
	if cf.load(SETTINGS_PATH) != OK:
		return
	cfg["res_level"] = clampi(int(cf.get_value("video", "res_level", 5)), 2, 5)
	cfg["pixel_fx"] = bool(cf.get_value("video", "pixel_fx", true))
	cfg["fullscreen"] = bool(cf.get_value("video", "fullscreen", false))
	cfg["show_hud"] = bool(cf.get_value("video", "show_hud", true))
	cfg["joy_sens"] = clampf(float(cf.get_value("controls", "joy_sens", 2.4)), 1.0, 3.5)
	cfg["mouse_sens"] = clampf(float(cf.get_value("controls", "mouse_sens", 1.0)), 0.5, 2.0)
	cfg["invert_y"] = bool(cf.get_value("controls", "invert_y", false))
	cfg["volume"] = clampf(float(cf.get_value("audio", "volume", 0.8)), 0.0, 1.0)


func save_settings() -> void:
	var cf := ConfigFile.new()
	cf.set_value("video", "res_level", cfg["res_level"])
	cf.set_value("video", "pixel_fx", cfg["pixel_fx"])
	cf.set_value("video", "fullscreen", cfg["fullscreen"])
	cf.set_value("video", "show_hud", cfg["show_hud"])
	cf.set_value("controls", "joy_sens", cfg["joy_sens"])
	cf.set_value("controls", "mouse_sens", cfg["mouse_sens"])
	cf.set_value("controls", "invert_y", cfg["invert_y"])
	cf.set_value("audio", "volume", cfg["volume"])
	cf.save(SETTINGS_PATH)


func reset_defaults() -> void:
	cfg = {
		"res_level": 5,
		"pixel_fx": true,
		"joy_sens": 2.4,
		"mouse_sens": 1.0,
		"invert_y": false,
		"fullscreen": false,
		"show_hud": true,
		"volume": 0.8,
	}
	save_settings()
	settings_changed.emit(cfg.duplicate())
	rebuild_entries()


func sync_from_runtime(res_level: int, pixel_fx: bool) -> void:
	var changed := false
	if int(cfg["res_level"]) != res_level:
		cfg["res_level"] = clampi(res_level, 2, 5)
		changed = true
	if bool(cfg["pixel_fx"]) != pixel_fx:
		cfg["pixel_fx"] = pixel_fx
		changed = true
	if changed:
		save_settings()
		if screen == Screen.OPTIONS:
			update_selection_visuals()


func build_ui() -> void:
	backdrop = ColorRect.new()
	backdrop.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	backdrop.color = Color(0.02, 0.03, 0.05, 0.08)
	add_child(backdrop)

	# Escurecimento sutil so na lateral esquerda, mantendo o fundo 3D aberto
	var grad := Gradient.new()
	grad.colors = PackedColorArray([Color(0.02, 0.03, 0.05, 0.78), Color(0.02, 0.03, 0.05, 0.36), Color(0.02, 0.03, 0.05, 0.0)])
	grad.offsets = PackedFloat32Array([0.0, 0.38, 0.72])
	var gtex := GradientTexture2D.new()
	gtex.gradient = grad
	gtex.fill_from = Vector2(0.0, 0.5)
	gtex.fill_to = Vector2(1.0, 0.5)

	side_veil = TextureRect.new()
	side_veil.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	side_veil.texture = gtex
	side_veil.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	side_veil.stretch_mode = TextureRect.STRETCH_SCALE
	side_veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(side_veil)

	title_label = Label.new()
	title_label.position = Vector2(148, 74)
	title_label.add_theme_font_size_override("font_size", 52)
	title_label.add_theme_color_override("font_color", Color(0.84, 0.87, 0.90, 0.94))
	title_label.add_theme_color_override("font_shadow_color", Color(0.0, 0.0, 0.0, 0.45))
	title_label.add_theme_constant_override("shadow_offset_x", 0)
	title_label.add_theme_constant_override("shadow_offset_y", 2)
	add_child(title_label)

	body_box = VBoxContainer.new()
	body_box.position = Vector2(134, 376)
	body_box.custom_minimum_size = Vector2(360, 0)
	body_box.add_theme_constant_override("separation", 6)
	add_child(body_box)

	footer_label = Label.new()
	footer_label.position = Vector2(148, 662)
	footer_label.add_theme_font_size_override("font_size", 13)
	footer_label.add_theme_color_override("font_color", Color(0.74, 0.78, 0.82, 0.56))
	add_child(footer_label)


func make_row_button(idx: int, width: float) -> Button:
	var btn := Button.new()
	btn.focus_mode = Control.FOCUS_NONE
	btn.custom_minimum_size = Vector2(width, 36)
	btn.mouse_entered.connect(func() -> void:
		if selected_idx != idx:
			play_ui("ui_move")
		selected_idx = idx
		update_selection_visuals()
	)
	btn.pressed.connect(func() -> void:
		selected_idx = idx
		activate_selected(1)
	)

	var hbox := HBoxContainer.new()
	hbox.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	hbox.offset_left = 14
	hbox.offset_right = -14
	hbox.mouse_filter = Control.MOUSE_FILTER_IGNORE
	btn.add_child(hbox)

	var left := Label.new()
	left.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	left.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	left.add_theme_font_size_override("font_size", 20)
	left.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hbox.add_child(left)

	var right := Label.new()
	right.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	right.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	right.add_theme_font_size_override("font_size", 18)
	right.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hbox.add_child(right)

	row_left_labels.append(left)
	row_right_labels.append(right)
	return btn


func style_row(idx: int, active: bool) -> void:
	var btn := row_buttons[idx]
	var st: StyleBox
	if active:
		var flat := StyleBoxFlat.new()
		flat.bg_color = Color(0.76, 0.79, 0.83, 0.34)
		st = flat
	else:
		st = StyleBoxEmpty.new()
	btn.add_theme_stylebox_override("normal", st)
	btn.add_theme_stylebox_override("hover", st)
	btn.add_theme_stylebox_override("pressed", st)
	btn.add_theme_stylebox_override("focus", st)

	var col := Color(0.98, 0.99, 1.0, 1.0) if active else Color(0.76, 0.79, 0.83, 0.70)
	row_left_labels[idx].add_theme_color_override("font_color", col)
	row_right_labels[idx].add_theme_color_override("font_color", col)


func open_screen(next_screen: Screen) -> void:
	screen = next_screen
	visible = (screen != Screen.CLOSED)
	selected_idx = 0
	if screen == Screen.CLOSED:
		return
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	rebuild_entries()


func open_pause() -> void:
	return_screen = Screen.PAUSE
	open_screen(Screen.PAUSE)


func close_menu() -> void:
	open_screen(Screen.CLOSED)


func clear_body() -> void:
	for child in body_box.get_children():
		child.queue_free()
	menu_entries.clear()
	row_buttons.clear()
	row_left_labels.clear()
	row_right_labels.clear()


func rebuild_entries() -> void:
	clear_body()
	var row_width := 340.0
	if screen == Screen.TITLE:
		title_label.text = "CITY HELL"
		body_box.position = Vector2(134, 376)
		backdrop.color = Color(0.02, 0.03, 0.05, 0.08)
		footer_label.text = ""
		menu_entries = [
			{"id": "play", "label": "JOGAR"},
			{"id": "options", "label": "OPÇÕES"},
			{"id": "controls", "label": "CONTROLES"},
			{"id": "quit", "label": "SAIR"},
		]
	elif screen == Screen.PAUSE:
		title_label.text = "CITY HELL"
		body_box.position = Vector2(134, 344)
		backdrop.color = Color(0.02, 0.03, 0.05, 0.36)
		footer_label.text = "ESC / B  CONTINUAR"
		menu_entries = [
			{"id": "resume", "label": "CONTINUAR"},
			{"id": "options", "label": "OPÇÕES"},
			{"id": "controls", "label": "CONTROLES"},
			{"id": "to_title", "label": "MENU PRINCIPAL"},
			{"id": "quit", "label": "SAIR"},
		]
	elif screen == Screen.OPTIONS:
		row_width = 480.0
		title_label.text = "OPÇÕES"
		body_box.position = Vector2(134, 178)
		backdrop.color = Color(0.02, 0.03, 0.05, 0.28)
		footer_label.text = "A / D ou D-PAD AJUSTAR    |    ESC / B VOLTAR"
		menu_entries = [
			{"id": "opt_res"},
			{"id": "opt_fx"},
			{"id": "opt_joy_sens"},
			{"id": "opt_mouse_sens"},
			{"id": "opt_invert_y"},
			{"id": "opt_fullscreen"},
			{"id": "opt_hud"},
			{"id": "opt_volume"},
			{"id": "opt_reset", "label": "RESTAURAR PADRÕES"},
			{"id": "back", "label": "VOLTAR"},
		]
	elif screen == Screen.CONTROLS:
		row_width = 340.0
		title_label.text = "CONTROLES"
		body_box.position = Vector2(134, 186)
		backdrop.color = Color(0.02, 0.03, 0.05, 0.48)
		footer_label.text = "ESC / B VOLTAR"
		var info := Label.new()
		info.add_theme_font_size_override("font_size", 16)
		info.add_theme_color_override("font_color", Color(0.84, 0.87, 0.91, 0.88))
		info.text = (
			"TECLADO E MOUSE\n"
			+ "WASD mover   |   Shift correr   |   Espaço pular   |   Mouse dir. / Q / R girar câmera livremente\n"
			+ "Clique / V atacar (3 golpes)   |   1 mãos   |   2 pé de cabra   |   Scroll zoom\n"
			+ "E porta / pegar / carregar / soltar   |   I mochila   |   B guardar   |   P contorno/cor   |   C câmera   |   F lanterna   |   T dia/noite   |   Ctrl+2 a 5 res.\n"
			+ "R desmontar veículo na Oficina Marcos (precisa de chave)\n\n"
			+ "CONTROLE DE XBOX\n"
			+ "LS mover   |   A / L3 correr   |   Y pular   |   LB / C agachar (correndo + agachar = deslizar)   |   RS girar câmera livremente   |   X interagir / pegar / carregar / soltar\n"
			+ "RT / B atacar   |   D-Pad cima pé de cabra   |   D-Pad baixo mãos   |   D-Pad E lanterna (slot 3) / D slot 4\n"
			+ "LT + D-Pad cima/baixo zoom   |   RB lanterna   |   X desmontar veículo (com alvo)   |   View shader   |   Start pausa\n"
		)
		body_box.add_child(info)
		menu_entries = [{"id": "back", "label": "VOLTAR"}]

	body_box.custom_minimum_size = Vector2(row_width, 0)
	for i in range(menu_entries.size()):
		var btn := make_row_button(i, row_width)
		body_box.add_child(btn)
		row_buttons.append(btn)

	selected_idx = clampi(selected_idx, 0, max(0, row_buttons.size() - 1))
	update_selection_visuals()


func entry_texts(entry: Dictionary) -> Array[String]:
	var id: String = entry["id"]
	match id:
		"opt_res":
			return ["RESOLUÇÃO", "N%d  %s" % [int(cfg["res_level"]), RES_LABELS[int(cfg["res_level"])]]]
		"opt_fx":
			return ["CONTORNO E COR", "LIGADO" if bool(cfg["pixel_fx"]) else "DESLIGADO"]
		"opt_joy_sens":
			return ["SENSIB. XBOX", "%.2fx" % float(cfg["joy_sens"])]
		"opt_mouse_sens":
			return ["SENSIB. MOUSE", "%.2fx" % float(cfg["mouse_sens"])]
		"opt_invert_y":
			return ["INVERTER Y", "SIM" if bool(cfg["invert_y"]) else "NÃO"]
		"opt_fullscreen":
			return ["TELA", "TELA CHEIA" if bool(cfg["fullscreen"]) else "JANELA"]
		"opt_hud":
			return ["HUD", "LIGADO" if bool(cfg["show_hud"]) else "DESLIGADO"]
		"opt_volume":
			return ["VOLUME", "%d%%" % roundi(float(cfg["volume"]) * 100.0)]
		_:
			return [str(entry.get("label", id)), ""]


func update_selection_visuals() -> void:
	for i in range(row_buttons.size()):
		var texts := entry_texts(menu_entries[i])
		row_left_labels[i].text = texts[0]
		row_right_labels[i].text = texts[1]
		style_row(i, i == selected_idx)


func play_ui(sound: String) -> void:
	if not ui_sounds.has(sound):
		ui_sounds[sound] = load("res://assets/audio/%s.wav" % sound)
	ui_player.stream = ui_sounds[sound]
	ui_player.play()


func move_selection(delta: int) -> void:
	if row_buttons.is_empty():
		return
	play_ui("ui_move")
	selected_idx = posmod(selected_idx + delta, row_buttons.size())
	update_selection_visuals()


func activate_selected(step: int) -> void:
	if selected_idx < 0 or selected_idx >= menu_entries.size():
		return
	var id: String = menu_entries[selected_idx]["id"]
	play_ui("ui_back" if id == "back" else "ui_confirm")
	match id:
		"play":
			close_menu()
			play_requested.emit()
		"resume":
			close_menu()
			resume_requested.emit()
		"options":
			return_screen = screen
			open_screen(Screen.OPTIONS)
		"controls":
			return_screen = screen
			open_screen(Screen.CONTROLS)
		"to_title":
			open_screen(Screen.TITLE)
		"back":
			open_screen(return_screen)
		"quit":
			get_tree().quit()
		"opt_reset":
			reset_defaults()
		"opt_res":
			var cur := int(cfg["res_level"]) + step
			if cur > 5:
				cur = 2
			elif cur < 2:
				cur = 5
			cfg["res_level"] = cur
			apply_and_save_options()
		"opt_fx":
			cfg["pixel_fx"] = not bool(cfg["pixel_fx"])
			apply_and_save_options()
		"opt_joy_sens":
			cfg["joy_sens"] = snappedf(clampf(float(cfg["joy_sens"]) + float(step) * 0.25, 1.0, 3.5), 0.05)
			apply_and_save_options()
		"opt_mouse_sens":
			cfg["mouse_sens"] = snappedf(clampf(float(cfg["mouse_sens"]) + float(step) * 0.25, 0.5, 2.0), 0.05)
			apply_and_save_options()
		"opt_invert_y":
			cfg["invert_y"] = not bool(cfg["invert_y"])
			apply_and_save_options()
		"opt_fullscreen":
			cfg["fullscreen"] = not bool(cfg["fullscreen"])
			apply_and_save_options()
		"opt_hud":
			cfg["show_hud"] = not bool(cfg["show_hud"])
			apply_and_save_options()
		"opt_volume":
			var vol := roundi(float(cfg["volume"]) * 10.0) + step
			cfg["volume"] = float(posmod(vol, 11)) / 10.0
			apply_and_save_options()


func apply_and_save_options() -> void:
	save_settings()
	update_selection_visuals()
	settings_changed.emit(cfg.duplicate())


func handle_back_action() -> void:
	if screen == Screen.OPTIONS or screen == Screen.CONTROLS:
		play_ui("ui_back")
		open_screen(return_screen)
	elif screen == Screen.PAUSE:
		play_ui("ui_back")
		close_menu()
		resume_requested.emit()


func _process(delta: float) -> void:
	if not is_open():
		return
	if stick_cooldown > 0.0:
		stick_cooldown -= delta
		return
	var pads := Input.get_connected_joypads()
	if pads.is_empty():
		return
	var pad := pads[0]
	var lx := Input.get_joy_axis(pad, JOY_AXIS_LEFT_X)
	var ly := Input.get_joy_axis(pad, JOY_AXIS_LEFT_Y)
	if absf(ly) > 0.55:
		move_selection(1 if ly > 0.0 else -1)
		stick_cooldown = 0.20
	elif absf(lx) > 0.55 and screen == Screen.OPTIONS:
		activate_selected(1 if lx > 0.0 else -1)
		stick_cooldown = 0.20


func handle_menu_input(event: InputEvent) -> bool:
	if not is_open():
		return false
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_UP, KEY_W:
				move_selection(-1)
				return true
			KEY_DOWN, KEY_S:
				move_selection(1)
				return true
			KEY_LEFT, KEY_A:
				if screen == Screen.OPTIONS:
					activate_selected(-1)
					return true
			KEY_RIGHT, KEY_D:
				if screen == Screen.OPTIONS:
					activate_selected(1)
					return true
			KEY_ENTER, KEY_KP_ENTER, KEY_SPACE:
				activate_selected(1)
				return true
			KEY_ESCAPE:
				handle_back_action()
				return true
	elif event is InputEventJoypadButton and event.pressed:
		match event.button_index:
			JOY_BUTTON_DPAD_UP:
				move_selection(-1)
				return true
			JOY_BUTTON_DPAD_DOWN:
				move_selection(1)
				return true
			JOY_BUTTON_DPAD_LEFT:
				if screen == Screen.OPTIONS:
					activate_selected(-1)
					return true
			JOY_BUTTON_DPAD_RIGHT:
				if screen == Screen.OPTIONS:
					activate_selected(1)
					return true
			JOY_BUTTON_A:
				activate_selected(1)
				return true
			JOY_BUTTON_B:
				handle_back_action()
				return true
			JOY_BUTTON_START:
				if screen == Screen.PAUSE:
					close_menu()
					resume_requested.emit()
					return true
				elif screen == Screen.TITLE:
					close_menu()
					play_requested.emit()
					return true
	return false

extends CanvasLayer
class_name DebugPanel
## Painel de depuracao (so PC e builds de debug). F1 abre e fecha.
## Abas: Personagem, Mundo, Inimigos, Itens, Animacao.

var player: Player3D
var alley: Node
var panel: PanelContainer
var status: Label
var anim_pick: OptionButton
var kind_pick: OptionButton
var item_pick: OptionButton
var spawn_count: SpinBox
var item_count: SpinBox
var god_box: CheckBox
var fly_box: CheckBox
var fly_active: bool = false
var fly_cam: Camera3D
var fly_yaw: float = 0.0
var fly_pitch: float = -0.62
var fly_speed: float = 24.0
var fly_drag: bool = false
var char_pick: OptionButton
var char_paths: Array = []
var anim_built: bool = false
var sliders: Array = [] # [slider, valor padrao]
var kind_ids: Array = []
var item_ids: Array = []
var enemy_hp_mult: float = 1.0
var enemy_speed_mult: float = 1.0


func setup(p_player: Player3D, p_alley: Node) -> void:
	player = p_player
	alley = p_alley
	layer = 100

	panel = PanelContainer.new()
	panel.position = Vector2(16, 16)
	panel.visible = false
	add_child(panel)

	var box := VBoxContainer.new()
	panel.add_child(box)

	var title := Label.new()
	title.text = "DEBUG (F1 fecha)"
	box.add_child(title)

	var tabs := TabContainer.new()
	box.add_child(tabs)
	_build_player_tab(tabs)
	_build_world_tab(tabs)
	_build_enemy_tab(tabs)
	_build_item_tab(tabs)
	_build_anim_tab(tabs)

	status = Label.new()
	status.text = ""
	box.add_child(status)

	var reset := Button.new()
	reset.text = "Voltar tudo ao padrao"
	reset.pressed.connect(_reset)
	box.add_child(reset)


func _page(tabs: TabContainer, title_text: String) -> VBoxContainer:
	var scroll := ScrollContainer.new()
	scroll.name = title_text
	scroll.custom_minimum_size = Vector2(380, 380)
	tabs.add_child(scroll)
	var box := VBoxContainer.new()
	box.custom_minimum_size = Vector2(360, 0)
	box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(box)
	return box


func _build_player_tab(tabs: TabContainer) -> void:
	var box := _page(tabs, "Personagem")
	_add_slider(box, "Andar", 0.5, 6.0, 0.1, player.WALK_SPEED, func(v: float): player.WALK_SPEED = v)
	_add_slider(box, "Correr", 1.0, 14.0, 0.1, player.SPRINT_SPEED, func(v: float): player.SPRINT_SPEED = v)
	_add_slider(box, "Pulo", 1.0, 12.0, 0.1, player.JUMP_VELOCITY, func(v: float): player.JUMP_VELOCITY = v)
	_add_slider(box, "Arremesso", 2.0, 20.0, 0.1, player.THROW_SPEED, func(v: float): player.THROW_SPEED = v)
	_add_slider(box, "Vida maxima", 20.0, 500.0, 5.0, player.max_hp, _set_max_hp)
	_add_slider(box, "Vida atual", 0.0, 500.0, 1.0, player.hp, _set_hp)

	god_box = CheckBox.new()
	god_box.text = "Modo invencivel"
	god_box.button_pressed = player.god_mode
	god_box.toggled.connect(func(on: bool): player.god_mode = on)
	box.add_child(god_box)

	var heal := Button.new()
	heal.text = "Curar tudo"
	heal.pressed.connect(func(): _set_hp(player.max_hp))
	box.add_child(heal)

	var char_lbl := Label.new()
	char_lbl.text = "Trocar personagem (so modelos com esqueleto e animacoes):"
	char_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD
	box.add_child(char_lbl)
	char_pick = OptionButton.new()
	char_paths = _rigged_models()
	for path in char_paths:
		char_pick.add_item(String(path).get_file().get_basename())
		if path == Player3D.CHAR_MODEL:
			char_pick.select(char_pick.item_count - 1)
	char_pick.item_selected.connect(_on_char_picked)
	box.add_child(char_pick)


# Lista os .glb de personagem que tem esqueleto e AnimationPlayer (so eles servem para o jogo)
func _rigged_models() -> Array:
	var out: Array = []
	var dir := DirAccess.open("res://assets/models")
	if dir == null:
		return out
	for f in dir.get_files():
		if not f.begins_with("roderick") or not f.ends_with(".glb"):
			continue
		var path := "res://assets/models/" + f
		var scene := load(path) as PackedScene
		if scene == null:
			continue
		var inst := scene.instantiate()
		var ok := inst.find_child("Skeleton3D", true, false) != null and inst.find_child("AnimationPlayer", true, false) != null
		inst.free()
		if ok:
			out.append(path)
	return out


func _on_char_picked(i: int) -> void:
	if player == null or i < 0 or i >= char_paths.size():
		return
	if not player.swap_rig_model(char_paths[i]):
		status.text = "Nao foi possivel trocar o personagem."
		return
	# Refaz a lista de animacoes do novo modelo
	anim_pick.clear()
	anim_built = false
	_build_anims()
	status.text = "Personagem: %s" % String(char_paths[i]).get_file().get_basename()


func _build_world_tab(tabs: TabContainer) -> void:
	var box := _page(tabs, "Mundo")
	fly_box = CheckBox.new()
	fly_box.text = "Voar / Camera livre (V)"
	fly_box.button_pressed = fly_active
	fly_box.toggled.connect(set_fly_mode)
	box.add_child(fly_box)

	var fly_hint := Label.new()
	fly_hint.text = "Voando: WASD mover, botao direito olhar, E/Espaco subir, Q/Ctrl descer, Shift acelerar, Scroll velocidade."
	fly_hint.autowrap_mode = TextServer.AUTOWRAP_WORD
	box.add_child(fly_hint)

	_add_slider(box, "Velocidade de voo", 6.0, 120.0, 2.0, fly_speed, func(v: float): fly_speed = v)

	if alley != null and "res_level" in alley and alley.has_method("set_resolution_level"):
		_add_slider(box, "Resolucao (2 a 5)", 2, 5, 1, alley.res_level, func(v: float): alley.set_resolution_level(int(v)))

	if alley != null and alley.has_method("toggle_pixel_fx"):
		var pix := Button.new()
		pix.text = "Pixel FX liga/desliga"
		pix.pressed.connect(func(): alley.toggle_pixel_fx())
		box.add_child(pix)

	if alley != null and "day_cycle" in alley and alley.day_cycle != null:
		var skip := Button.new()
		skip.text = "Pular fase do dia"
		skip.pressed.connect(func(): alley.day_cycle.skip_to_next_phase())
		box.add_child(skip)

	if alley != null and "world_builder" in alley and alley.world_builder != null:
		var wb_btn := Button.new()
		wb_btn.text = "Construtor de Mundo (B)"
		wb_btn.pressed.connect(func():
			panel.visible = false
			alley.world_builder.toggle()
		)
		box.add_child(wb_btn)


func _build_enemy_tab(tabs: TabContainer) -> void:
	var box := _page(tabs, "Inimigos")
	_add_slider(box, "Vida dos inimigos (x)", 0.25, 5.0, 0.25, enemy_hp_mult, func(v: float): enemy_hp_mult = v)
	_add_slider(box, "Velocidade dos inimigos (x)", 0.25, 3.0, 0.05, enemy_speed_mult, func(v: float): enemy_speed_mult = v)

	var apply := Button.new()
	apply.text = "Aplicar vida e velocidade aos vivos"
	apply.pressed.connect(_apply_all)
	box.add_child(apply)

	kind_ids = EnemyAI.STATS.keys()
	kind_pick = OptionButton.new()
	for id in kind_ids:
		kind_pick.add_item(String(EnemyAI.STATS[id]["label"]))
	box.add_child(kind_pick)

	spawn_count = SpinBox.new()
	spawn_count.min_value = 1
	spawn_count.max_value = 20
	spawn_count.value = 1
	box.add_child(spawn_count)

	var spawn := Button.new()
	spawn.text = "Criar inimigo(s) perto de mim"
	spawn.pressed.connect(_spawn_enemies)
	box.add_child(spawn)

	var clear := Button.new()
	clear.text = "Remover todos os inimigos"
	clear.pressed.connect(_clear_enemies)
	box.add_child(clear)


func _build_item_tab(tabs: TabContainer) -> void:
	var box := _page(tabs, "Itens")
	item_ids = InventorySystem.CATALOG.keys()
	item_pick = OptionButton.new()
	for id in item_ids:
		item_pick.add_item(String(InventorySystem.CATALOG[id][0]))
	box.add_child(item_pick)

	item_count = SpinBox.new()
	item_count.min_value = 1
	item_count.max_value = 20
	item_count.value = 1
	box.add_child(item_count)

	var give := Button.new()
	give.text = "Dar item ao personagem"
	give.pressed.connect(_give_item)
	box.add_child(give)


func _build_anim_tab(tabs: TabContainer) -> void:
	var box := _page(tabs, "Animacao")
	var note := Label.new()
	note.text = "Tocar pausa a arvore de animacao (locomocao automatica)."
	note.autowrap_mode = TextServer.AUTOWRAP_WORD
	box.add_child(note)

	anim_pick = OptionButton.new()
	box.add_child(anim_pick)

	var play := Button.new()
	play.text = "Tocar animacao"
	play.pressed.connect(_play_anim)
	box.add_child(play)

	var auto := Button.new()
	auto.text = "Voltar ao automatico"
	auto.pressed.connect(_auto_anim)
	box.add_child(auto)


func set_fly_mode(on: bool) -> void:
	if player == null:
		return
	fly_active = on
	if fly_box != null and fly_box.button_pressed != on:
		fly_box.set_pressed_no_signal(on)
	if on:
		var world_parent := player.get_parent() as Node3D
		if world_parent == null:
			fly_active = false
			return
		if fly_cam == null or not is_instance_valid(fly_cam):
			fly_cam = Camera3D.new()
			fly_cam.name = "DebugFlyCamera"
			fly_cam.fov = 58.0
			fly_cam.far = 900.0
			world_parent.add_child(fly_cam)
		var start_pos := player.global_position + Vector3(0.0, 14.0, 16.0)
		fly_cam.global_position = start_pos
		fly_yaw = 0.0
		fly_pitch = -0.62
		fly_cam.rotation = Vector3(fly_pitch, fly_yaw, 0.0)
		fly_cam.current = true
		player.set_controls_enabled(false)
		if status != null:
			status.text = "Modo voar ativo (V para voltar ao personagem)."
	else:
		fly_drag = false
		if fly_cam != null and is_instance_valid(fly_cam):
			fly_cam.current = false
		if player.camera != null:
			player.camera.current = true
		player.set_controls_enabled(true)
		if status != null:
			status.text = "Voltou para a camera do personagem."


func get_focus_position() -> Vector3:
	if fly_active and fly_cam != null and is_instance_valid(fly_cam):
		return fly_cam.global_position
	if player != null:
		return player.global_position
	return Vector3.ZERO


func get_active_camera() -> Camera3D:
	if fly_active and fly_cam != null and is_instance_valid(fly_cam):
		return fly_cam
	if player != null:
		return player.camera
	return null


func _process(delta: float) -> void:
	if not fly_active or fly_cam == null or not is_instance_valid(fly_cam):
		return
	if get_viewport().gui_get_focus_owner() is LineEdit:
		return
	var ctrl_combo := Input.is_key_pressed(KEY_CTRL) and (Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_Z) or Input.is_key_pressed(KEY_D))
	if ctrl_combo:
		return
	var dir := Vector3.ZERO
	var fwd := -fly_cam.global_transform.basis.z
	var right := fly_cam.global_transform.basis.x
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP):
		dir += fwd
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):
		dir -= fwd
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
		dir += right
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
		dir -= right
	if Input.is_key_pressed(KEY_E) or Input.is_key_pressed(KEY_SPACE):
		dir += Vector3.UP
	if Input.is_key_pressed(KEY_Q) or Input.is_key_pressed(KEY_CTRL):
		dir -= Vector3.UP
	if dir.length_squared() > 0.001:
		var mult := 2.6 if Input.is_key_pressed(KEY_SHIFT) else 1.0
		fly_cam.global_position += dir.normalized() * fly_speed * mult * delta
		fly_cam.global_position.y = maxf(fly_cam.global_position.y, 1.2)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_F1:
			if panel != null:
				panel.visible = not panel.visible
				if panel.visible:
					_build_anims()
			get_viewport().set_input_as_handled()
			return
		if event.keycode == KEY_V:
			if get_viewport().gui_get_focus_owner() is LineEdit:
				return
			set_fly_mode(not fly_active)
			get_viewport().set_input_as_handled()
			return
	if not fly_active or fly_cam == null or not is_instance_valid(fly_cam):
		return
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_RIGHT or mb.button_index == MOUSE_BUTTON_MIDDLE:
			fly_drag = mb.pressed
			get_viewport().set_input_as_handled()
		elif mb.pressed and mb.button_index == MOUSE_BUTTON_WHEEL_UP:
			fly_speed = clampf(fly_speed * 1.2, 6.0, 120.0)
			get_viewport().set_input_as_handled()
		elif mb.pressed and mb.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			fly_speed = clampf(fly_speed / 1.2, 6.0, 120.0)
			get_viewport().set_input_as_handled()
	elif event is InputEventMouseMotion and fly_drag:
		var mm := event as InputEventMouseMotion
		fly_yaw -= mm.relative.x * 0.0045
		fly_pitch = clampf(fly_pitch - mm.relative.y * 0.0045, -1.48, 1.35)
		fly_cam.rotation = Vector3(fly_pitch, fly_yaw, 0.0)
		get_viewport().set_input_as_handled()


func _add_slider(box: VBoxContainer, label_text: String, mn: float, mx: float, step: float, value: float, setter: Callable) -> void:
	var label := Label.new()
	label.text = "%s: %.2f" % [label_text, value]
	box.add_child(label)

	var slider := HSlider.new()
	slider.min_value = mn
	slider.max_value = mx
	slider.step = step
	slider.custom_minimum_size = Vector2(300, 20)
	slider.value = value
	slider.value_changed.connect(func(v: float):
		setter.call(v)
		label.text = "%s: %.2f" % [label_text, v]
	)
	box.add_child(slider)
	sliders.append([slider, value])


func _set_hp(v: float) -> void:
	if player == null:
		return
	player.hp = clampf(v, 0.0, player.max_hp)
	player.health_changed.emit(player.hp, player.max_hp)


func _set_max_hp(v: float) -> void:
	if player == null:
		return
	player.max_hp = v
	player.hp = minf(player.hp, v)
	player.health_changed.emit(player.hp, player.max_hp)


func _apply_enemy(e: Node) -> void:
	# cfg e uma referencia ao dicionario STATS: copia antes de mudar, senao muda todos os inimigos do tipo.
	if not (e is EnemyAI):
		return
	var base: Dictionary = EnemyAI.STATS.get(e.kind, {})
	if base.is_empty():
		return
	if not e.has_meta("dbg_cfg"):
		e.cfg = e.cfg.duplicate()
		e.set_meta("dbg_cfg", true)
	e.cfg["patrol_speed"] = float(base["patrol_speed"]) * enemy_speed_mult
	e.cfg["chase_speed"] = float(base["chase_speed"]) * enemy_speed_mult
	e.max_hp = float(base["hp"]) * enemy_hp_mult
	e.hp = e.max_hp


func _apply_all() -> void:
	var n := 0
	for e in get_tree().get_nodes_in_group("enemy"):
		_apply_enemy(e)
		n += 1
	status.text = "Aplicado a %d inimigo(s)." % n


func _spawn_enemies() -> void:
	if player == null:
		return
	var kind: String = kind_ids[kind_pick.selected]
	var parent := player.get_parent() as Node3D
	var n := int(spawn_count.value)
	for i in n:
		var ang := randf() * TAU
		var pos := player.global_position + Vector3(cos(ang), 0.0, sin(ang)) * 4.0
		var e := EnemyAI.spawn(parent, kind, pos, ang, player, alley.day_cycle)
		_apply_enemy(e)
	status.text = "%d inimigo(s) criado(s)." % n


func _clear_enemies() -> void:
	var n := 0
	for e in get_tree().get_nodes_in_group("enemy"):
		e.queue_free()
		n += 1
	status.text = "%d inimigo(s) removido(s)." % n


func _give_item() -> void:
	if player == null or player.inventory == null:
		status.text = "Sem inventario."
		return
	var id: String = item_ids[item_pick.selected]
	var count := int(item_count.value)
	var ok: bool = player.inventory.add_item(InventorySystem.make_item(id, count))
	status.text = ("Item dado: %s x%d." % [id, count]) if ok else ("Inventario cheio: %s." % id)


func _build_anims() -> void:
	# Lista so na primeira vez que o painel abre, quando o personagem ja existe.
	if anim_built or player == null or player.anim == null:
		return
	anim_built = true
	for n in player.anim.get_animation_list():
		anim_pick.add_item(n)


func _play_anim() -> void:
	if player == null or player.anim == null or anim_pick.item_count == 0:
		return
	var anim_name := anim_pick.get_item_text(anim_pick.selected)
	if player.anim_tree != null:
		player.anim_tree.active = false
	player.anim.play(anim_name)
	status.text = "Tocando: %s" % anim_name


func _auto_anim() -> void:
	if player == null or player.anim_tree == null:
		return
	player.anim_tree.active = true
	if player.anim_sm != null:
		player.anim_sm.start("locomotion")
	status.text = "Animacao automatica."


func _reset() -> void:
	for pair in sliders:
		pair[0].value = pair[1]
	_set_hp(player.max_hp)
	player.god_mode = false
	god_box.button_pressed = false
	if fly_active:
		set_fly_mode(false)
	_auto_anim()
	status.text = "Valores padrao restaurados."

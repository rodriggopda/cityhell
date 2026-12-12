class_name WorldBuilder
extends CanvasLayer
# Construtor de Mundo: edicao visual ao vivo dentro do jogo (tecla B).
# Modos: [1] Selecionar / Mover, [2] Construir (colocar assets), [3] Pintar textura e cor.
# Edicoes ficam em JSON (placed, modified, materials) e sao reaplicadas por apply_edits_to_subtree().
# Os objetos do mapa sao filhos diretos dos nos "C_x_y" (pedacos da Cidade X); os colocados ficam em "BuilderPlaced".

const HIBIT_SHADER := preload("res://shaders/hibit_toon.gdshader")
const PALETTE_PATH := "res://assets/textures/materials/palette.json"
const DEFAULT_EDITS := "res://assets/data/cidade_x_edits.json"
const USER_EDITS := "user://cidade_x_edits.json"
const UNDO_LIMIT := 40
const RAY_LEN := 800.0
const EXCLUDED := ["roderick", "loren", "zombie", "brute", "acid_suit", "interior_"]
const EXTRA_TEXTURES := ["asphalt_wet.png", "calcada_macro.png", "sidewalk.png", "brick_wall.png", "plaster_wall.png", "metal_grime.png", "metal_dumpster.png", "foliage_pixel.png", "grate.png"]
const CATEGORY_ORDER := ["Hero", "Comercial", "Residencial", "Modular", "Veiculos", "Rua e Praca", "Itens"]
const SNAP_VALUES := [0.0, 0.5, 1.0, 2.0]
const SNAP_NAMES := ["Livre", "0.5 m", "1.0 m", "2.0 m"]

var _world: Node3D
var _vp: SubViewport
var _player: Player3D
var _panel: DebugPanel
var _edits_path: String = DEFAULT_EDITS
var _ready_ui := false
var _active := false
var _mode := 1

# dados do mapa
var placed: Array = []
var modified: Dictionary = {}
var materials: Dictionary = {}
var _counter := 0
var _placed_root: Node3D
var _catalog: Dictionary = {}
var _textures: Array = []
var _palette: Array = []
var _scene_cache: Dictionary = {}
var _tex_cache: Dictionary = {}
var _mat_cache: Dictionary = {}
var _undo: Array = []

# selecao, construcao e pintura
var _sel: Node3D
var _highlight: MeshInstance3D
var _ghost: Node3D
var _ghost_path := ""
var _ghost_rot := 0.0
var _ghost_scale := 1.0
var _ghost_y := 0.0
var _snap := 0.0
var _move_follow := false
var _move_start: Dictionary = {}
var _pick_tex := ""
var _pick_hex := "#ffffff"
var _uv := 0.5
var _rough := 0.88
var _tri := true
var _scope_mesh := false

# camera livre sem painel de debug
var _fly_cam: Camera3D
var _fly_yaw := 0.0
var _fly_pitch := -0.62
var _rdrag := false

# interface
var _top: HBoxContainer
var _side: PanelContainer
var _sections: Dictionary = {}
var _status: Label
var _search: LineEdit
var _tabs: TabContainer
var _snap_pick: OptionButton
var _scope_pick: OptionButton
var _uv_slider: HSlider
var _uv_label: Label
var _rough_slider: HSlider
var _rough_label: Label
var _tri_box: CheckBox
var _sel_info: Label
var _catalog_buttons: Array = []
var _tex_box: VBoxContainer
var _color_grid: GridContainer
var _paint_info: Label


func _init() -> void:
	layer = 90
	visible = false


func setup(p_world_root: Node3D, p_vp: SubViewport, p_player: Player3D, p_debug_panel: DebugPanel = null, p_edits_path: String = DEFAULT_EDITS) -> void:
	_world = p_world_root
	_vp = p_vp
	_player = p_player
	_panel = p_debug_panel
	_edits_path = p_edits_path
	if not _ready_ui:
		_ready_ui = true
		_scan_catalog()
		_load_palette()
		_scan_textures()
		_build_ui()
	_placed_root = _world.get_node_or_null("BuilderPlaced") as Node3D
	if _placed_root == null:
		_placed_root = Node3D.new()
		_placed_root.name = "BuilderPlaced"
		_world.add_child(_placed_root)
	_highlight = MeshInstance3D.new()
	_highlight.name = "WB_Highlight"
	var box := BoxMesh.new()
	box.size = Vector3.ONE
	_highlight.mesh = box
	var hm := StandardMaterial3D.new()
	hm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	hm.albedo_color = Color(1.0, 0.85, 0.2, 0.30)
	hm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	hm.no_depth_test = true
	_highlight.material_override = hm
	_highlight.visible = false
	_world.add_child(_highlight)
	_load_edits()
	apply_edits_to_subtree(_world)
	_say("Construtor pronto. Aperte B para abrir.")


func toggle() -> void:
	set_active(not _active)


func set_active(on: bool) -> void:
	if _world == null:
		return
	_active = on
	visible = on
	if on:
		_enter_camera()
		_player.set_controls_enabled(false)
		set_mode(_mode)
		_say("Modo construtor ligado. 1 seleciona, 2 constroi, 3 pinta. B fecha.")
	else:
		_exit_camera()
		_move_follow = false
		_clear_ghost()
		select_node(null)
		_player.set_controls_enabled(true)


func set_mode(m: int) -> void:
	_mode = m
	if m != 2:
		_clear_ghost()
	if m != 1:
		_move_follow = false
	for k in _sections:
		(_sections[k] as Control).visible = (k == m)
	_search.visible = (m == 2)
	_say(_mode_hint())


func apply_edits_to_subtree(root: Node3D) -> void:
	if root == null:
		return
	var nodes: Array = []
	_collect(root, nodes, 0)
	for n in nodes:
		var node := n as Node3D
		var key := _key_of(node)
		if modified.has(key):
			_apply_state(node, modified[key])
		if materials.has(key):
			var per_mesh: Dictionary = materials[key]
			for mk in per_mesh:
				_apply_entry(node, String(mk), per_mesh[mk])


func save_edits() -> String:
	var data := {"version": 1, "placed": placed, "modified": modified, "materials": materials}
	var text := JSON.stringify(data, "\t")
	for path in [_edits_path, USER_EDITS]:
		var f := FileAccess.open(path, FileAccess.WRITE)
		if f != null:
			f.store_string(text)
			f.close()
			_say("Mapa salvo (%d colocados, %d alterados)." % [placed.size(), modified.size() + materials.size()])
			return path
	_say("Nao foi possivel gravar o mapa.")
	return ""


func catalog_counts() -> Dictionary:
	var out := {}
	for c in CATEGORY_ORDER:
		out[c] = (_catalog.get(c, []) as Array).size()
	return out


func catalog_paths() -> Dictionary:
	return _catalog


func texture_count() -> int:
	return _textures.size()


func palette_count() -> int:
	return _palette.size()


func stats() -> Dictionary:
	return {"placed": placed.size(), "modified": modified.size(), "materials": materials.size(), "undo": _undo.size()}


func place_asset(path: String, pos: Vector3, rot_y: float = 0.0, scl: float = 1.0) -> Node3D:
	var id := "p%d" % _counter
	_counter += 1
	var entry := {"id": id, "scene": path, "pos": [pos.x, pos.y, pos.z], "rot_y": rot_y, "scale": scl, "materials": {}}
	var node := _add_placed(entry)
	if node == null:
		return null
	_push({"t": "place", "id": id})
	select_node(node)
	return node


func select_node(n) -> void:
	if n == null or not is_instance_valid(n):
		_sel = null
		_highlight.visible = false
		_sel_info.text = "Nenhum objeto selecionado."
		return
	_sel = n as Node3D
	_key_of(_sel)
	_sel_info.text = "Selecionado: %s" % _readable(_sel.name)
	_say("Selecionado: %s. Use R, [ ], PgUp/PgDn, G, Del." % _readable(_sel.name))


func rotate_selected(deg: float) -> void:
	_change_selected(func(st: Dictionary) -> void: st["rot"] = float(st["rot"]) + deg_to_rad(deg))


func scale_selected(factor: float) -> void:
	_change_selected(func(st: Dictionary) -> void: st["scale"] = clampf(float(st["scale"]) * factor, 0.2, 5.0))


func height_selected(dy: float) -> void:
	_change_selected(func(st: Dictionary) -> void: st["pos"][1] = float(st["pos"][1]) + dy)


func move_selected_to(p: Vector3) -> void:
	_change_selected(func(st: Dictionary) -> void:
		st["pos"][0] = p.x
		st["pos"][2] = p.z)


func hide_or_delete_selected() -> void:
	if not _alive(_sel):
		return
	if _sel.has_meta("wb_id"):
		var id := String(_sel.get_meta("wb_id"))
		var entry := _placed_entry(id).duplicate(true)
		_remove_placed(id)
		_push({"t": "remove", "entry": entry})
		_say("Objeto colocado apagado.")
		select_node(null)
		return
	var before := _state_of(_sel)
	var after := before.duplicate(true)
	after["hidden"] = true
	_apply_state(_sel, after)
	_store_state(_sel, after)
	_push({"t": "xform", "node": _sel, "before": before, "after": after})
	_say("Objeto escondido.")
	select_node(null)


func duplicate_selected() -> void:
	if not _alive(_sel) or not _sel.has_meta("wb_id"):
		_say("Duplicar funciona nos objetos colocados por voce.")
		return
	var e := _placed_entry(String(_sel.get_meta("wb_id"))).duplicate(true)
	var p := _v(e["pos"]) + Vector3(1.5, 0.0, 0.0)
	place_asset(String(e["scene"]), p, float(e["rot_y"]), float(e["scale"]))
	var node := _sel
	if _alive(node):
		var entry := _placed_entry(String(node.get_meta("wb_id")))
		entry["materials"] = (e["materials"] as Dictionary).duplicate(true)
		_apply_all_materials(_sel, entry["materials"])


func paint_node(n: Node3D, mesh_key: String) -> void:
	var before = _mat_entry(n, mesh_key)
	var entry := {"tex": _pick_tex, "color": _pick_hex, "uv": _uv, "rough": _rough, "tri": _tri}
	_set_mat_entry(n, _key_of(n), mesh_key, entry)
	_push({"t": "mat", "node": n, "key": _key_of(n), "mesh": mesh_key, "before": before, "after": entry})
	_say("Material aplicado em %s." % _readable(n.name))


func clear_material_node(n: Node3D, mesh_key: String) -> void:
	var before = _mat_entry(n, mesh_key)
	_set_mat_entry(n, _key_of(n), mesh_key, null)
	_push({"t": "mat", "node": n, "key": _key_of(n), "mesh": mesh_key, "before": before, "after": null})
	_say("Material original restaurado.")


func set_paint(tex_path: String, hex: String, uv: float, rough: float, tri: bool) -> void:
	_pick_tex = tex_path
	_pick_hex = hex
	_uv = uv
	_rough = rough
	_tri = tri
	_sync_paint_ui()


func undo() -> void:
	if _undo.is_empty():
		_say("Nada para desfazer.")
		return
	var a: Dictionary = _undo.pop_back()
	match a["t"]:
		"xform":
			if _alive(a["node"]):
				_apply_state(a["node"], a["before"])
				_store_state(a["node"], a["before"])
		"mat":
			if _alive(a["node"]):
				_set_mat_entry(a["node"], String(a["key"]), String(a["mesh"]), a["before"])
		"place":
			_remove_placed(String(a["id"]))
		"remove":
			_add_placed(a["entry"])
	_say("Desfeito.")


# ------------------------------------------------------------------ camera
func _camera() -> Camera3D:
	if _panel != null:
		return _panel.get_active_camera()
	if _fly_cam != null and is_instance_valid(_fly_cam):
		return _fly_cam
	return _player.camera if _player != null else null


func _enter_camera() -> void:
	if _panel != null:
		_panel.set_fly_mode(true)
		return
	if _fly_cam == null or not is_instance_valid(_fly_cam):
		_fly_cam = Camera3D.new()
		_fly_cam.name = "WB_FlyCamera"
		_fly_cam.fov = 58.0
		_fly_cam.far = 900.0
		_world.add_child(_fly_cam)
		_fly_cam.global_position = _player.global_position + Vector3(0.0, 14.0, 16.0)
	_fly_cam.current = true


func _exit_camera() -> void:
	if _panel != null:
		_panel.set_fly_mode(false)
		return
	if _fly_cam != null and is_instance_valid(_fly_cam):
		_fly_cam.current = false
	if _player.camera != null:
		_player.camera.current = true


func _fly_step(delta: float) -> void:
	if _panel != null or _fly_cam == null or not is_instance_valid(_fly_cam) or not _active:
		return
	_fly_cam.rotation = Vector3(_fly_pitch, _fly_yaw, 0.0)
	var dir := Vector3.ZERO
	var fwd := -_fly_cam.global_transform.basis.z
	var right := _fly_cam.global_transform.basis.x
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
		_fly_cam.global_position += dir.normalized() * 24.0 * mult * delta


# ------------------------------------------------------------------ entrada
func _input(event: InputEvent) -> void:
	if event is InputEventKey:
		var k := event as InputEventKey
		if not k.pressed or k.echo or _text_focused():
			return
		if k.keycode == KEY_B:
			toggle()
			get_viewport().set_input_as_handled()
			return
		if _active and _handle_key(k):
			get_viewport().set_input_as_handled()
	elif event is InputEventMouseButton and _active:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_LEFT and mb.pressed and not _over_ui(mb.position):
			_world_click(mb.position, mb.alt_pressed)
			get_viewport().set_input_as_handled()
		elif mb.button_index == MOUSE_BUTTON_RIGHT and not _over_ui(mb.position):
			_rdrag = mb.pressed
	elif event is InputEventMouseMotion and _active and _rdrag and _panel == null:
		var mm := event as InputEventMouseMotion
		_fly_yaw -= mm.relative.x * 0.005
		_fly_pitch = clampf(_fly_pitch - mm.relative.y * 0.005, -1.4, 0.3)


func _handle_key(k: InputEventKey) -> bool:
	var big := k.shift_pressed
	var ctrl := k.ctrl_pressed or k.meta_pressed
	match k.keycode:
		KEY_1:
			set_mode(1)
		KEY_2:
			set_mode(2)
		KEY_3:
			set_mode(3)
		KEY_ESCAPE:
			if _move_follow:
				_cancel_move()
			else:
				select_node(null)
		KEY_G:
			if _mode == 1 and _alive(_sel):
				_toggle_move_follow()
		KEY_R:
			if _mode == 2:
				_ghost_rot += deg_to_rad(90.0 if big else 15.0)
			elif _alive(_sel):
				rotate_selected(90.0 if big else 15.0)
		KEY_BRACKETLEFT, KEY_BRACKETRIGHT:
			var f := 1.1 if k.keycode == KEY_BRACKETRIGHT else 1.0 / 1.1
			if _mode == 2:
				_ghost_scale = clampf(_ghost_scale * f, 0.2, 5.0)
			elif _alive(_sel):
				scale_selected(f)
		KEY_PAGEUP, KEY_PAGEDOWN:
			var dy := 0.25 if k.keycode == KEY_PAGEUP else -0.25
			if _mode == 2:
				_ghost_y += dy
			elif _alive(_sel):
				height_selected(dy)
		KEY_DELETE:
			if _mode == 1:
				hide_or_delete_selected()
		KEY_D:
			if ctrl and _mode == 1:
				duplicate_selected()
			else:
				return false
		KEY_Z:
			if ctrl:
				undo()
			else:
				return false
		KEY_S:
			if ctrl:
				save_edits()
			else:
				return false
		_:
			return false
	return true


func _world_click(mp: Vector2, alt: bool) -> void:
	var r := _ray(mp)
	if r.is_empty():
		return
	var from: Vector3 = r[0]
	var dir: Vector3 = r[1]
	match _mode:
		1:
			if _move_follow:
				_confirm_move()
				return
			var c := _candidate_at(from, dir)
			if c != null:
				select_node(c)
			elif _alive(_sel):
				var g = _ground_at(from, dir)
				if g != null:
					move_selected_to(_snap_v(g))
		2:
			if _ghost == null:
				_say("Escolha um item no catalogo primeiro.")
				return
			var g = _ground_at(from, dir)
			if g != null:
				var p: Vector3 = _snap_v(g) + Vector3(0.0, _ghost_y, 0.0)
				place_asset(_ghost_path, p, _ghost_rot, _ghost_scale)
		3:
			var c := _candidate_at(from, dir)
			if c == null:
				_say("Nada para pintar aqui.")
				return
			var mi := _pick_mesh(c, from, dir)
			if alt:
				_eyedrop(mi)
				return
			select_node(c)
			var mk := ""
			if _scope_mesh and mi != null:
				mk = String(c.get_path_to(mi))
			paint_node(c, mk)


func _process(delta: float) -> void:
	if not _active:
		return
	_fly_step(delta)
	if _move_follow and _alive(_sel):
		var r := _ray(get_viewport().get_mouse_position())
		if not r.is_empty():
			var g = _ground_at(r[0], r[1])
			if g != null:
				var st := _state_of(_sel)
				var p := _snap_v(g)
				st["pos"][0] = p.x
				st["pos"][2] = p.z
				_apply_state(_sel, st)
	if _mode == 2 and _ghost != null:
		var mp := get_viewport().get_mouse_position()
		if not _over_ui(mp):
			var r2 := _ray(mp)
			if not r2.is_empty():
				var g2 = _ground_at(r2[0], r2[1])
				if g2 != null:
					_ghost.position = _snap_v(g2) + Vector3(0.0, _ghost_y, 0.0)
					_ghost.rotation = Vector3(0.0, _ghost_rot, 0.0)
					_ghost.scale = Vector3.ONE * _ghost_scale
	_update_highlight()
	if _sel_info != null and _alive(_sel):
		_sel_info.text = "%s  |  x %.1f  y %.1f  z %.1f  |  giro %d  |  escala %.2f" % [_readable(_sel.name), _sel.position.x, _sel.position.y, _sel.position.z, roundi(rad_to_deg(_state_of(_sel)["rot"])), float(_state_of(_sel)["scale"])]


# ------------------------------------------------------------------ mundo, selecao e raio
func _ray(mp: Vector2) -> Array:
	var cam := _camera()
	if cam == null or _vp == null:
		return []
	var vp_pos := mp * Vector2(_vp.size) / get_viewport().get_visible_rect().size
	return [cam.project_ray_origin(vp_pos), cam.project_ray_normal(vp_pos)]


func _space_state() -> PhysicsDirectSpaceState3D:
	var w3d: World3D = null
	if _world != null and _world.is_inside_tree():
		w3d = _world.get_world_3d()
	if w3d == null and _vp != null:
		w3d = _vp.find_world_3d()
	return w3d.direct_space_state if w3d != null else null


func _ground_at(from: Vector3, dir: Vector3):
	var space := _space_state()
	if space != null:
		var q := PhysicsRayQueryParameters3D.create(from, from + dir * RAY_LEN)
		var hit := space.intersect_ray(q)
		if not hit.is_empty():
			return hit["position"]
	var plane := Plane(Vector3.UP, 0.0)
	return plane.intersects_ray(from, dir)


func _candidate_at(from: Vector3, dir: Vector3) -> Node3D:
	var space := _space_state()
	if space != null:
		var q := PhysicsRayQueryParameters3D.create(from, from + dir * RAY_LEN)
		var hit := space.intersect_ray(q)
		if not hit.is_empty() and hit["collider"] is Node:
			var n := hit["collider"] as Node
			while n != null and n != _world:
				if n is Node3D and _is_candidate(n as Node3D):
					return n as Node3D
				n = n.get_parent()
	var best: Node3D = null
	var best_d := INF
	var nodes: Array = []
	_collect(_world, nodes, 0)
	for c in nodes:
		var box := _world_aabb(c as Node3D)
		if box.size == Vector3.ZERO:
			continue
		var hit_v = box.intersects_ray(from, dir)
		if hit_v != null:
			var d := from.distance_to(hit_v)
			if d < best_d:
				best_d = d
				best = c as Node3D
	return best


func _pick_mesh(c: Node3D, from: Vector3, dir: Vector3) -> MeshInstance3D:
	var best: MeshInstance3D = null
	var best_d := INF
	for mi in _meshes_under(c):
		var box: AABB = mi.global_transform * mi.get_aabb()
		var hit_v = box.intersects_ray(from, dir)
		if hit_v != null:
			var d := from.distance_to(hit_v)
			if d < best_d:
				best_d = d
				best = mi
	if best == null:
		var all := _meshes_under(c)
		best = all[0] if not all.is_empty() else null
	return best


func _is_candidate(n: Node3D) -> bool:
	if n.has_meta("wb_id"):
		return true
	var p := n.get_parent()
	return p != null and _is_container(String(p.name)) and _is_map_editable(n)


func _is_container(name_text: String) -> bool:
	return name_text.begins_with("C_") or name_text == "BuilderPlaced"


func _is_map_editable(n: Node) -> bool:
	if n is StaticBody3D or n is CollisionObject3D:
		return false
	var nm := String(n.name)
	return not nm.begins_with("Colisao") and not nm.begins_with("WB_")


func _collect(node: Node, out: Array, depth: int) -> void:
	if depth > 3:
		return
	if _is_container(String(node.name)):
		for c in node.get_children():
			if c is Node3D and _is_map_editable(c) and not c.has_meta("wb_id") and not String(node.name).begins_with("BuilderPlaced"):
				out.append(c)
			elif c is Node3D and c.has_meta("wb_id"):
				out.append(c)
		return
	for c in node.get_children():
		_collect(c, out, depth + 1)


func _world_aabb(n: Node3D) -> AABB:
	var box := AABB()
	var first := true
	for mi in _meshes_under(n):
		if mi.mesh == null:
			continue
		var a: AABB = mi.global_transform * mi.get_aabb()
		box = a if first else box.merge(a)
		first = false
	return box


func _meshes_under(n: Node) -> Array:
	var out: Array = []
	if n is MeshInstance3D and (n as MeshInstance3D).mesh != null:
		out.append(n)
	for c in n.get_children():
		out.append_array(_meshes_under(c))
	return out


func _update_highlight() -> void:
	if not _alive(_sel):
		_highlight.visible = false
		return
	var box := _world_aabb(_sel)
	if box.size == Vector3.ZERO:
		_highlight.visible = false
		return
	_highlight.visible = _active
	_highlight.global_position = box.get_center()
	(_highlight.mesh as BoxMesh).size = box.size * 1.04


func _snap_v(p: Vector3) -> Vector3:
	if _snap <= 0.0:
		return p
	return Vector3(roundf(p.x / _snap) * _snap, p.y, roundf(p.z / _snap) * _snap)


func _alive(n) -> bool:
	return n != null and is_instance_valid(n) and (n as Node).is_inside_tree()


func _over_ui(mp: Vector2) -> bool:
	if not _active or _side == null:
		return false
	return _side.get_global_rect().has_point(mp) or _top.get_global_rect().has_point(mp)


func _text_focused() -> bool:
	var f := get_viewport().gui_get_focus_owner()
	return f is LineEdit or f is TextEdit


# ------------------------------------------------------------------ estado, chave e transformacoes
func _key_of(n: Node3D) -> String:
	if n.has_meta("wb_key"):
		return String(n.get_meta("wb_key"))
	var p := n.position
	var key := "%s|%s|%.1f,%.1f,%.1f" % [String(n.get_parent().name), String(n.name), p.x, p.y, p.z]
	n.set_meta("wb_key", key)
	return key


func _state_of(n: Node3D) -> Dictionary:
	return {"pos": [n.position.x, n.position.y, n.position.z], "rot": n.rotation.y, "scale": n.scale.x, "hidden": not n.visible}


func _apply_state(n: Node3D, st: Dictionary) -> void:
	n.position = _v(st["pos"])
	n.rotation = Vector3(0.0, float(st["rot"]), 0.0)
	n.scale = Vector3.ONE * float(st["scale"])
	n.visible = not bool(st["hidden"])


func _store_state(n: Node3D, st: Dictionary) -> void:
	if n.has_meta("wb_id"):
		var e := _placed_entry(String(n.get_meta("wb_id")))
		if not e.is_empty():
			e["pos"] = (st["pos"] as Array).duplicate()
			e["rot_y"] = float(st["rot"])
			e["scale"] = float(st["scale"])
		return
	modified[_key_of(n)] = st.duplicate(true)


func _change_selected(edit: Callable) -> void:
	if not _alive(_sel):
		return
	var before := _state_of(_sel)
	var after := before.duplicate(true)
	edit.call(after)
	_apply_state(_sel, after)
	_store_state(_sel, after)
	_push({"t": "xform", "node": _sel, "before": before, "after": after})


func _toggle_move_follow() -> void:
	if _move_follow:
		_confirm_move()
		return
	_move_follow = true
	_move_start = _state_of(_sel)
	_say("Mova o mouse e clique para soltar. Esc cancela.")


func _move_button() -> void:
	if _alive(_sel):
		_toggle_move_follow()
	else:
		_say("Selecione um objeto.")


func _confirm_move() -> void:
	_move_follow = false
	if not _alive(_sel):
		return
	var after := _state_of(_sel)
	_store_state(_sel, after)
	_push({"t": "xform", "node": _sel, "before": _move_start, "after": after})
	_say("Objeto movido.")


func _cancel_move() -> void:
	_move_follow = false
	if _alive(_sel):
		_apply_state(_sel, _move_start)
	_say("Movimento cancelado.")


func _push(action: Dictionary) -> void:
	_undo.append(action)
	if _undo.size() > UNDO_LIMIT:
		_undo.pop_front()


func _v(a) -> Vector3:
	return Vector3(float(a[0]), float(a[1]), float(a[2]))


# ------------------------------------------------------------------ objetos colocados
func _add_placed(entry: Dictionary) -> Node3D:
	var sc := _load_scene(String(entry["scene"]))
	if sc == null:
		_say("Asset nao encontrado: %s" % String(entry["scene"]))
		return null
	if not placed.has(entry):
		placed.append(entry)
	var n_id := String(entry["id"])
	var root := Node3D.new()
	root.name = n_id
	root.set_meta("wb_id", n_id)
	_placed_root.add_child(root)
	var inst := sc.instantiate() as Node3D
	inst.name = "Modelo"
	root.add_child(inst)
	root.position = _v(entry["pos"])
	root.rotation = Vector3(0.0, float(entry["rot_y"]), 0.0)
	root.scale = Vector3.ONE * float(entry["scale"])
	_convert_all(root)
	_add_collider(root)
	var mats: Dictionary = entry.get("materials", {})
	_apply_all_materials(root, mats)
	return root


func _remove_placed(id: String) -> void:
	for i in range(placed.size()):
		if String(placed[i]["id"]) == id:
			placed.remove_at(i)
			break
	for c in _placed_root.get_children():
		if String(c.get_meta("wb_id", "")) == id:
			c.queue_free()
			c.name = "removido_%s" % id
			c.remove_meta("wb_id")


func _placed_entry(id: String) -> Dictionary:
	for e in placed:
		if String(e["id"]) == id:
			return e
	return {}


func _apply_all_materials(root: Node3D, mats: Dictionary) -> void:
	for mk in mats:
		_apply_entry(root, String(mk), mats[mk])


func _add_collider(root: Node3D) -> void:
	var box := AABB()
	var first := true
	for mi in _meshes_under(root):
		var local: AABB = root.global_transform.affine_inverse() * (mi.global_transform * mi.get_aabb())
		box = local if first else box.merge(local)
		first = false
	if first or box.size == Vector3.ZERO:
		return
	var body := StaticBody3D.new()
	body.name = "Colisao_wb"
	var cs := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = box.size
	cs.shape = shape
	cs.position = box.get_center()
	body.add_child(cs)
	root.add_child(body)


# ------------------------------------------------------------------ materiais hi-bit
func _convert_all(root: Node3D) -> void:
	for mi in _meshes_under(root):
		_store_orig(mi)
		var m := mi as MeshInstance3D
		for s in range(m.mesh.get_surface_count()):
			m.set_surface_override_material(s, _hibit_from(_base_mat(m, s)))


func _store_orig(mi: MeshInstance3D) -> void:
	if mi.has_meta("wb_orig"):
		return
	var arr: Array = []
	for s in range(mi.mesh.get_surface_count()):
		arr.append(mi.get_surface_override_material(s))
	mi.set_meta("wb_orig", arr)


func _base_mat(mi: MeshInstance3D, s: int) -> Material:
	var orig: Array = mi.get_meta("wb_orig", [])
	if s < orig.size() and orig[s] != null:
		return orig[s]
	return mi.mesh.surface_get_material(s)


func _hibit_from(base: Material) -> ShaderMaterial:
	var tex: Texture2D = null
	var col := Color.WHITE
	var rough := 0.88
	if base is StandardMaterial3D:
		var sm := base as StandardMaterial3D
		tex = sm.albedo_texture
		col = sm.albedo_color
		rough = sm.roughness
	elif base is ShaderMaterial:
		tex = base.get_shader_parameter("albedo_tex") as Texture2D
		var c = base.get_shader_parameter("albedo_color")
		if c is Color:
			col = c
	return _hibit(tex, col, false, 1.0, rough)


func _hibit(tex: Texture2D, col: Color, tri: bool, uv: float, rough: float) -> ShaderMaterial:
	var key := "%d|%s|%s|%.2f|%.2f" % [tex.get_instance_id() if tex != null else 0, col.to_html(), str(tri), uv, rough]
	if _mat_cache.has(key):
		return _mat_cache[key]
	var m := ShaderMaterial.new()
	m.shader = HIBIT_SHADER
	m.set_shader_parameter("has_albedo_tex", tex != null)
	if tex != null:
		m.set_shader_parameter("albedo_tex", tex)
	m.set_shader_parameter("albedo_color", col)
	m.set_shader_parameter("use_triplanar", tri)
	m.set_shader_parameter("uv_scale", Vector3(uv, uv, uv))
	m.set_shader_parameter("roughness_val", rough)
	m.set_shader_parameter("color_posterize", 12.0)
	_mat_cache[key] = m
	return m


func _targets(n: Node3D, mesh_key: String) -> Array:
	if mesh_key == "":
		return _meshes_under(n)
	var t := n.get_node_or_null(NodePath(mesh_key))
	if t is MeshInstance3D and (t as MeshInstance3D).mesh != null:
		return [t]
	return []


func _apply_entry(n: Node3D, mesh_key: String, entry) -> void:
	if not (entry is Dictionary):
		return
	var tex: Texture2D = _tex_for(String(entry.get("tex", "")))
	var col := Color(String(entry.get("color", "#ffffff")))
	var uv := float(entry.get("uv", 0.5))
	var rough := float(entry.get("rough", 0.88))
	var tri := bool(entry.get("tri", true))
	for mi in _targets(n, mesh_key):
		var m := mi as MeshInstance3D
		_store_orig(m)
		for s in range(m.mesh.get_surface_count()):
			var base := _base_mat(m, s)
			var t: Texture2D = tex if tex != null else _base_tex(base)
			m.set_surface_override_material(s, _hibit(t, col, tri, uv, rough))


func _base_tex(base: Material) -> Texture2D:
	if base is StandardMaterial3D:
		return (base as StandardMaterial3D).albedo_texture
	if base is ShaderMaterial:
		return base.get_shader_parameter("albedo_tex") as Texture2D
	return null


func _clear_entry(n: Node3D, mesh_key: String) -> void:
	for mi in _targets(n, mesh_key):
		var m := mi as MeshInstance3D
		if n.has_meta("wb_id"):
			_convert_all(m)
			continue
		if m.has_meta("wb_orig"):
			var arr: Array = m.get_meta("wb_orig")
			for s in range(arr.size()):
				m.set_surface_override_material(s, arr[s])


func _mat_entry(n: Node3D, mesh_key: String):
	var key := _key_of(n)
	if n.has_meta("wb_id"):
		var e := _placed_entry(String(n.get_meta("wb_id")))
		var mats: Dictionary = e.get("materials", {})
		return mats[mesh_key].duplicate(true) if mats.has(mesh_key) else null
	if materials.has(key) and (materials[key] as Dictionary).has(mesh_key):
		return (materials[key][mesh_key] as Dictionary).duplicate(true)
	return null


func _set_mat_entry(n: Node3D, key: String, mesh_key: String, entry) -> void:
	if n.has_meta("wb_id"):
		var e := _placed_entry(String(n.get_meta("wb_id")))
		if not e.is_empty():
			if not e.has("materials"):
				e["materials"] = {}
			if entry == null:
				(e["materials"] as Dictionary).erase(mesh_key)
			else:
				e["materials"][mesh_key] = (entry as Dictionary).duplicate(true)
	else:
		if entry == null:
			if materials.has(key):
				(materials[key] as Dictionary).erase(mesh_key)
				if (materials[key] as Dictionary).is_empty():
					materials.erase(key)
		else:
			if not materials.has(key):
				materials[key] = {}
			materials[key][mesh_key] = (entry as Dictionary).duplicate(true)
	if entry == null:
		_clear_entry(n, mesh_key)
	else:
		_apply_entry(n, mesh_key, entry)


func _eyedrop(mi: MeshInstance3D) -> void:
	if mi == null or mi.mesh == null:
		return
	var m: Material = mi.get_surface_override_material(0)
	if m == null:
		m = mi.mesh.surface_get_material(0)
	if m is ShaderMaterial:
		var t := m.get_shader_parameter("albedo_tex") as Texture2D
		_pick_tex = t.resource_path if t != null else ""
		var c = m.get_shader_parameter("albedo_color")
		if c is Color:
			_pick_hex = "#" + (c as Color).to_html(false)
		var uvs = m.get_shader_parameter("uv_scale")
		if uvs is Vector3:
			_uv = clampf((uvs as Vector3).x, 0.2, 4.0)
		var r = m.get_shader_parameter("roughness_val")
		if r is float:
			_rough = clampf(r, 0.1, 1.0)
	_sync_paint_ui()
	_say("Textura e cor copiadas.")


# ------------------------------------------------------------------ carga, catalogo e texturas
func _scan_catalog() -> void:
	_catalog = {}
	_catalog["Hero"] = _scan_dir("res://assets/models", func(n: String) -> bool: return n.begins_with("building_"))
	_catalog["Comercial"] = _scan_dir("res://assets/models/catalog_commercial", null)
	_catalog["Residencial"] = _scan_dir("res://assets/models/catalog_residential", null)
	_catalog["Modular"] = _scan_dir("res://assets/models/modular", null)
	var veh: Array = _scan_dir("res://assets/models/vehicles", null)
	veh.append_array(_scan_dir("res://assets/models", func(n: String) -> bool: return n in ["car_corsa.glb", "car_uno.glb", "motorcycle.glb"]))
	_catalog["Veiculos"] = veh
	var rua: Array = _scan_dir("res://assets/models", func(n: String) -> bool:
		return n.begins_with("tree_sibipiruna") or n.begins_with("plaza_") or n in ["street_lamp.glb", "street_sign_bent.glb", "park_bench.glb", "dumpster.glb", "trash_bags.glb", "weed_tuft.glb", "ac_unit.glb"])
	_catalog["Rua e Praca"] = rua
	var itens: Array = _scan_dir("res://assets/models/items", null)
	itens.append_array(_scan_dir("res://assets/models", func(n: String) -> bool: return n.begins_with("item_")))
	_catalog["Itens"] = itens


func _scan_dir(folder: String, accept) -> Array:
	var out: Array = []
	var seen := {}
	var d := DirAccess.open(folder)
	if d == null:
		return out
	for f in d.get_files():
		var n := f.trim_suffix(".remap")
		if not n.ends_with(".glb") or n.ends_with("_lod1.glb"):
			continue
		var skip := false
		for p in EXCLUDED:
			if n.begins_with(p):
				skip = true
		if skip or (accept != null and not accept.call(n)) or seen.has(n):
			continue
		seen[n] = true
		out.append(folder + "/" + n)
	out.sort()
	return out


func _scan_textures() -> void:
	_textures = [{"path": "", "name": "Sem textura (original)"}]
	var d := DirAccess.open("res://assets/textures/materials")
	if d != null:
		for f in d.get_files():
			var n := f.trim_suffix(".remap")
			if n.ends_with(".png"):
				_textures.append({"path": "res://assets/textures/materials/" + n, "name": _readable(n.get_basename())})
	for n in EXTRA_TEXTURES:
		var p: String = "res://assets/textures/" + String(n)
		if ResourceLoader.exists(p):
			_textures.append({"path": p, "name": _readable(n.get_basename())})


func _load_palette() -> void:
	_palette = []
	var f := FileAccess.open(PALETTE_PATH, FileAccess.READ)
	if f == null:
		return
	var data = JSON.parse_string(f.get_as_text())
	if typeof(data) != TYPE_DICTIONARY:
		return
	var colors: Dictionary = data.get("colors", {})
	for k in colors:
		_palette.append({"name": _readable(String(k)), "hex": "#" + String(colors[k]).trim_prefix("#")})


func _load_edits() -> void:
	var data := {}
	for path in [_edits_path, USER_EDITS]:
		if FileAccess.file_exists(path):
			var f := FileAccess.open(path, FileAccess.READ)
			if f != null:
				var parsed = JSON.parse_string(f.get_as_text())
				if typeof(parsed) == TYPE_DICTIONARY:
					data = parsed
					break
	placed = data.get("placed", [])
	modified = data.get("modified", {})
	materials = data.get("materials", {})
	for e in placed:
		var num := String(e["id"]).trim_prefix("p").to_int()
		_counter = maxi(_counter, num + 1)
	var keep: Array = placed.duplicate()
	placed = []
	for e in keep:
		_add_placed(e)


func _load_scene(path: String) -> PackedScene:
	if _scene_cache.has(path):
		return _scene_cache[path]
	var sc := load(path) as PackedScene
	_scene_cache[path] = sc
	return sc


func _tex_for(path: String) -> Texture2D:
	if path == "":
		return null
	if _tex_cache.has(path):
		return _tex_cache[path]
	var t := load(path) as Texture2D
	_tex_cache[path] = t
	return t


func _readable(raw: String) -> String:
	var s := raw.replace("_", " ").strip_edges()
	return s.substr(0, 1).to_upper() + s.substr(1)


func _say(msg: String) -> void:
	if _status != null:
		_status.text = msg


func _mode_hint() -> String:
	match _mode:
		1:
			return "Selecione um objeto com clique esquerdo. G move, R gira, [ ] escala, PgUp/PgDn sobe e desce, Del apaga."
		2:
			return "Escolha um item do catalogo. Clique para colocar. R gira, [ ] escala, PgUp/PgDn ajusta a altura."
		_:
			return "Escolha textura e cor. Clique aplica. Alt + clique copia a textura e a cor de uma superficie."


func clear_ghost_public() -> void:
	_clear_ghost()


func _clear_ghost() -> void:
	if _ghost != null and is_instance_valid(_ghost):
		_ghost.queue_free()
	_ghost = null
	_ghost_path = ""


func _set_ghost(path: String) -> void:
	_clear_ghost()
	var sc := _load_scene(path)
	if sc == null:
		return
	_ghost_path = path
	_ghost = Node3D.new()
	_ghost.name = "WB_Ghost"
	var inst := sc.instantiate() as Node3D
	_ghost.add_child(inst)
	var gm := StandardMaterial3D.new()
	gm.albedo_color = Color(0.45, 0.95, 1.0, 0.45)
	gm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	gm.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for mi in _meshes_under(inst):
		(mi as MeshInstance3D).material_override = gm
	_world.add_child(_ghost)
	_ghost_rot = 0.0
	_ghost_scale = 1.0
	_ghost_y = 0.0
	_say("Colocar: %s. Clique para soltar." % _readable(path.get_file().get_basename()))


func _sync_paint_ui() -> void:
	if _uv_slider == null:
		return
	_uv_slider.set_value_no_signal(_uv)
	_uv_label.text = "Escala UV: %.2f" % _uv
	_rough_slider.set_value_no_signal(_rough)
	_rough_label.text = "Rugosidade: %.2f" % _rough
	_tri_box.set_pressed_no_signal(_tri)


# ------------------------------------------------------------------ interface
func _build_ui() -> void:
	var root := Control.new()
	root.name = "WB_Root"
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)

	_top = HBoxContainer.new()
	_top.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	_top.offset_right = -320.0
	_top.offset_bottom = 40.0
	root.add_child(_top)
	var bar_bg := PanelContainer.new()
	bar_bg.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	bar_bg.offset_right = -320.0
	bar_bg.offset_bottom = 40.0
	bar_bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(bar_bg)
	root.move_child(bar_bg, 0)
	_top.add_theme_constant_override("separation", 6)
	_add_button(_top, "[1] Selecionar / Mover", func() -> void: set_mode(1))
	_add_button(_top, "[2] Construir", func() -> void: set_mode(2))
	_add_button(_top, "[3] Pintar", func() -> void: set_mode(3))
	_add_button(_top, "Desfazer (Ctrl+Z)", func() -> void: undo())
	_add_button(_top, "Salvar Mapa (Ctrl+S)", func() -> void: save_edits())
	_add_button(_top, "Fechar (B)", func() -> void: toggle())

	_side = PanelContainer.new()
	_side.set_anchors_and_offsets_preset(Control.PRESET_RIGHT_WIDE)
	_side.offset_left = -310.0
	_side.custom_minimum_size = Vector2(310, 0)
	root.add_child(_side)
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_side.add_child(scroll)
	var col := VBoxContainer.new()
	col.custom_minimum_size = Vector2(290, 0)
	col.add_theme_constant_override("separation", 6)
	scroll.add_child(col)
	var title := Label.new()
	title.text = "Construtor de Mundo"
	col.add_child(title)

	_search = LineEdit.new()
	_search.placeholder_text = "Buscar asset..."
	_search.text_changed.connect(_filter_catalog)
	col.add_child(_search)

	_sections[1] = _section_select(col)
	_sections[2] = _section_build(col)
	_sections[3] = _section_paint(col)
	_status = Label.new()
	_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_status.custom_minimum_size = Vector2(290, 60)
	col.add_child(_status)
	_fill_palette()
	_fill_textures()
	set_mode(1)


func _section_select(col: VBoxContainer) -> VBoxContainer:
	var box := VBoxContainer.new()
	col.add_child(box)
	_sel_info = Label.new()
	_sel_info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_sel_info.text = "Nenhum objeto selecionado."
	box.add_child(_sel_info)
	var grid := GridContainer.new()
	grid.columns = 2
	box.add_child(grid)
	_add_button(grid, "Girar 15 graus (R)", func() -> void: rotate_selected(15.0))
	_add_button(grid, "Girar 90 graus (Shift+R)", func() -> void: rotate_selected(90.0))
	_add_button(grid, "Subir (PgUp)", func() -> void: height_selected(0.25))
	_add_button(grid, "Descer (PgDn)", func() -> void: height_selected(-0.25))
	_add_button(grid, "Maior ( ] )", func() -> void: scale_selected(1.1))
	_add_button(grid, "Menor ( [ )", func() -> void: scale_selected(1.0 / 1.1))
	_add_button(grid, "Mover (G)", func() -> void: _move_button())
	_add_button(grid, "Duplicar (Ctrl+D)", func() -> void: duplicate_selected())
	_add_button(grid, "Apagar / Esconder (Del)", func() -> void: hide_or_delete_selected())
	return box


func _section_build(col: VBoxContainer) -> VBoxContainer:
	var box := VBoxContainer.new()
	col.add_child(box)
	var row := HBoxContainer.new()
	box.add_child(row)
	var lbl := Label.new()
	lbl.text = "Encaixe:"
	row.add_child(lbl)
	_snap_pick = OptionButton.new()
	for i in range(SNAP_NAMES.size()):
		_snap_pick.add_item(SNAP_NAMES[i], i)
	_snap_pick.item_selected.connect(func(i: int) -> void: _snap = SNAP_VALUES[i])
	row.add_child(_snap_pick)
	_tabs = TabContainer.new()
	_tabs.custom_minimum_size = Vector2(290, 300)
	box.add_child(_tabs)
	for cat in CATEGORY_ORDER:
		var sc := ScrollContainer.new()
		sc.name = cat
		sc.size_flags_vertical = Control.SIZE_EXPAND_FILL
		_tabs.add_child(sc)
		var grid := GridContainer.new()
		grid.columns = 2
		grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		sc.add_child(grid)
		for path in _catalog.get(cat, []):
			var b := Button.new()
			b.text = _readable(String(path).get_file().get_basename())
			b.tooltip_text = String(path)
			b.clip_text = true
			b.custom_minimum_size = Vector2(140, 28)
			b.set_meta("name_lower", b.text.to_lower())
			b.pressed.connect(func() -> void: _set_ghost(String(path)))
			grid.add_child(b)
			_catalog_buttons.append(b)
	return box


func _section_paint(col: VBoxContainer) -> VBoxContainer:
	var box := VBoxContainer.new()
	col.add_child(box)
	_paint_info = Label.new()
	_paint_info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_paint_info.text = "Textura e cor escolhidas aparecem aqui."
	box.add_child(_paint_info)
	var t_lbl := Label.new()
	t_lbl.text = "Texturas"
	box.add_child(t_lbl)
	var sc := ScrollContainer.new()
	sc.custom_minimum_size = Vector2(290, 180)
	box.add_child(sc)
	_tex_box = VBoxContainer.new()
	_tex_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sc.add_child(_tex_box)
	var c_lbl := Label.new()
	c_lbl.text = "Cores da paleta"
	box.add_child(c_lbl)
	_color_grid = GridContainer.new()
	_color_grid.columns = 8
	box.add_child(_color_grid)
	var row := HBoxContainer.new()
	box.add_child(row)
	_add_button(row, "Branco", func() -> void: _pick_hex = "#ffffff"; _sync_paint_ui(); _say("Cor: branco."))
	_add_button(row, "Original", func() -> void: _pick_tex = ""; _pick_hex = "#ffffff"; _sync_paint_ui(); _say("Original: aplique a peca para voltar ao material do mapa."))
	_uv_label = Label.new()
	box.add_child(_uv_label)
	_uv_slider = HSlider.new()
	_uv_slider.min_value = 0.2
	_uv_slider.max_value = 4.0
	_uv_slider.step = 0.1
	_uv_slider.value_changed.connect(func(v: float) -> void: _uv = v; _uv_label.text = "Escala UV: %.2f" % v)
	box.add_child(_uv_slider)
	_rough_label = Label.new()
	box.add_child(_rough_label)
	_rough_slider = HSlider.new()
	_rough_slider.min_value = 0.1
	_rough_slider.max_value = 1.0
	_rough_slider.step = 0.01
	_rough_slider.value_changed.connect(func(v: float) -> void: _rough = v; _rough_label.text = "Rugosidade: %.2f" % v)
	box.add_child(_rough_slider)
	_tri_box = CheckBox.new()
	_tri_box.text = "Triplanar (superficies genericas)"
	_tri_box.toggled.connect(func(on: bool) -> void: _tri = on)
	box.add_child(_tri_box)
	_scope_pick = OptionButton.new()
	_scope_pick.add_item("Objeto inteiro", 0)
	_scope_pick.add_item("So esta peca", 1)
	_scope_pick.item_selected.connect(func(i: int) -> void: _scope_mesh = (i == 1))
	box.add_child(_scope_pick)
	_sync_paint_ui()
	return box


func _fill_palette() -> void:
	for c in _palette:
		var b := Button.new()
		b.custom_minimum_size = Vector2(30, 22)
		b.tooltip_text = String(c["name"])
		var sb := StyleBoxFlat.new()
		sb.bg_color = Color(String(c["hex"]))
		for st in ["normal", "hover", "pressed", "focus"]:
			b.add_theme_stylebox_override(st, sb)
		b.pressed.connect(func() -> void:
			_pick_hex = String(c["hex"])
			_say("Cor: %s." % String(c["name"])))
		_color_grid.add_child(b)


func _fill_textures() -> void:
	for t in _textures:
		var b := Button.new()
		b.text = String(t["name"])
		b.custom_minimum_size = Vector2(280, 40)
		b.expand_icon = true
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		var path := String(t["path"])
		if path != "":
			b.icon = _tex_for(path)
		b.pressed.connect(func() -> void:
			_pick_tex = path
			_sync_paint_ui()
			_say("Textura: %s." % String(t["name"])))
		_tex_box.add_child(b)


func _filter_catalog(text: String) -> void:
	var q := text.strip_edges().to_lower()
	for b in _catalog_buttons:
		(b as Button).visible = q == "" or String((b as Button).get_meta("name_lower")).contains(q)


func _add_button(parent: Node, label: String, action: Callable) -> Button:
	var b := Button.new()
	b.text = label
	b.pressed.connect(action)
	parent.add_child(b)
	return b

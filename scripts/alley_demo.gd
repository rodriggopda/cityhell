extends Control

const RES_LEVELS := {
	2: Vector2i(426, 240),
	3: Vector2i(640, 360),
	4: Vector2i(960, 540),
	5: Vector2i(1280, 720),
}
const HIBIT_SHADER := preload("res://shaders/hibit_toon.gdshader")
const HIBIT_CUTOUT_SHADER := preload("res://shaders/hibit_toon_cutout.gdshader")
# Sibipiruna: copa 28% menor e tom dessaturado para combinar com a paleta noturna
const CITY_SCENE := "res://scenes/world/city_static.tscn"
const TREE_SCALE := 0.72
const TREE_TINT := Color(0.70, 0.78, 0.72)

var display_rect: TextureRect
var hd_overlay: ColorRect
var hd_mat: ShaderMaterial
var hd_rain_alpha: float = 1.0
var vp: SubViewport
var post_mat: ShaderMaterial
var res_level: int = 5
var pixel_fx_on: bool = true
var show_hud: bool = true
var hud_bg: ColorRect
var info_label: Label
var hp_bg: ColorRect
var hp_fill: ColorRect
var hp_label: Label
var damage_flash: ColorRect
var damage_flash_alpha: float = 0.0
var prompt_bubble: PromptBubble
var enemy_bars: EnemyHpBars
var crosshair: Crosshair
var menu: GameMenu
var world_root: Node3D
var player: Player3D
var inventory: InventorySystem
var inv_hud: InventoryHUD
var day_cycle: DayNightCycle
var interiors: BuildingInteriors
var base_build: BaseBuilding
var neighborhood: NeighborhoodBuilder
var current_area_name: String = "Av. Central"
var rain_drops: Array[MeshInstance3D] = []
var rain_rng := RandomNumberGenerator.new()
var rain_player: AudioStreamPlayer
var wind_player: AudioStreamPlayer
var thunder_player: AudioStreamPlayer
var thunder_timer := 6.0


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	rain_rng.seed = 42

	# O SubViewport e o mundo vem da main.tscn (editavel no editor); cria so se nao existirem
	vp = get_node_or_null("Viewport") as SubViewport
	if vp == null:
		vp = SubViewport.new()
		vp.name = "Viewport"
	vp.size = RES_LEVELS[res_level]
	vp.handle_input_locally = true
	vp.audio_listener_enable_3d = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	if vp.get_parent() == null:
		add_child(vp)

	display_rect = TextureRect.new()
	display_rect.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	display_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	display_rect.stretch_mode = TextureRect.STRETCH_SCALE
	display_rect.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	display_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	display_rect.texture = vp.get_texture()
	post_mat = ShaderMaterial.new()
	post_mat.shader = load("res://shaders/pixel_post.gdshader")
	post_mat.set_shader_parameter("pixel_fx_enabled", pixel_fx_on)
	display_rect.material = post_mat
	add_child(display_rect)

	# Camada 2 (resolucao nativa): chuva fina em diagonal, halos dos postes e cone volumetrico da lanterna
	hd_overlay = ColorRect.new()
	hd_overlay.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	hd_overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hd_overlay.color = Color(0.0, 0.0, 0.0, 0.0)
	hd_mat = ShaderMaterial.new()
	hd_mat.shader = load("res://shaders/hd_atmosphere.gdshader")
	hd_mat.set_shader_parameter("rain_intensity", 1.0)
	hd_mat.set_shader_parameter("glow_intensity", 1.0 if pixel_fx_on else 0.4)
	hd_overlay.material = hd_mat
	add_child(hd_overlay)

	var world := vp.get_node_or_null("World") as Node3D
	if world == null:
		world = Node3D.new()
		world.name = "World"
		vp.add_child(world)
	world_root = world
	day_cycle = DayNightCycle.new()
	day_cycle.post_mat = post_mat
	day_cycle.paused = true
	day_cycle.cycle_pos = 7.0 # comeca no Anoitecer, o horario da arte conceitual
	day_cycle.phase_changed.connect(func(_p: String) -> void: update_hud())
	world.add_child(day_cycle)
	interiors = BuildingInteriors.new()
	interiors.location_changed.connect(func(_loc: String) -> void: update_hud())
	world.add_child(interiors)
	build_environment(world)
	build_street_scene(world)
	build_rain(world)
	build_ambient_audio()
	day_cycle.apply_state()

	inventory = InventorySystem.new()
	add_child(inventory)

	player = Player3D.new()
	player.position = Vector3(0.0, 0.1, 2.2)
	player.interiors = interiors
	player.inventory = inventory
	world.add_child(player)
	inventory.equipped_changed.connect(on_inventory_equipped)
	inventory.item_used.connect(on_inventory_item_used)
	player.health_changed.connect(on_player_health_changed)
	player.damage_taken.connect(on_player_damage_taken)
	spawn_street_enemies(world)

	build_hud()
	inv_hud = InventoryHUD.new()
	add_child(inv_hud)
	inv_hud.setup(inventory)
	inv_hud.drop_requested.connect(on_inventory_drop)

	menu = GameMenu.new()
	menu.play_requested.connect(on_menu_play)
	menu.resume_requested.connect(on_menu_resume)
	menu.settings_changed.connect(apply_menu_settings)
	add_child(menu)

	apply_menu_settings(menu.cfg)
	base_build = BaseBuilding.new()
	add_child(base_build)
	base_build.setup(self, player)
	player.build_hook = base_build.try_interact
	if OS.is_debug_build():
		var dbg := DebugPanel.new()
		add_child(dbg)
		dbg.setup(player, self)
	player.set_controls_enabled(false)
	update_hud_visibility()


func build_environment(world: Node3D) -> void:
	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.032, 0.062, 0.118)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.16, 0.28, 0.44)
	env.ambient_light_energy = 0.54
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.96
	env.ssao_enabled = true
	env.ssao_radius = 1.1
	env.ssao_intensity = 1.75
	env.ssr_enabled = true
	env.ssr_max_steps = 48
	env.ssr_fade_in = 0.15
	env.ssr_fade_out = 2.0
	env.ssr_depth_tolerance = 0.25
	env.fog_enabled = true
	env.fog_light_color = Color(0.052, 0.102, 0.178)
	env.fog_density = 0.0020
	env.volumetric_fog_enabled = true
	env.volumetric_fog_density = 0.0075
	env.volumetric_fog_albedo = Color(0.56, 0.72, 0.92)
	env.volumetric_fog_emission = Color(0.022, 0.048, 0.090)
	env.volumetric_fog_emission_energy = 0.14
	env.volumetric_fog_anisotropy = 0.42
	env.volumetric_fog_length = 42.0
	env.volumetric_fog_sky_affect = 0.25
	env.glow_enabled = true
	env.glow_intensity = 0.52
	env.glow_bloom = 0.16
	env.glow_hdr_threshold = 0.96
	we.environment = env
	world.add_child(we)

	# Luar frio moderado para sombras azuis legiveis sem lavar a noite
	var sky_light := DirectionalLight3D.new()
	sky_light.light_color = Color(0.46, 0.68, 0.96)
	sky_light.light_energy = 0.68
	sky_light.rotation_degrees = Vector3(-48, 34, 0)
	sky_light.shadow_enabled = true
	sky_light.shadow_blur = 0.35
	sky_light.directional_shadow_max_distance = 120.0
	world.add_child(sky_light)
	if day_cycle != null:
		day_cycle.world_env = env
		day_cycle.sky_light = sky_light


func mat_tex(new_path: String, fallback_path: String) -> String:
	return new_path if ResourceLoader.exists(new_path) else fallback_path


func make_hibit_mat(tex: Texture2D, tint: Color, triplanar: bool, uv_scale: Vector3, emit_col: Color = Color.BLACK, emit_energy: float = 0.0, rough: float = 0.85, posterize: float = 12.0, use_cutout: bool = false) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = HIBIT_CUTOUT_SHADER if use_cutout else HIBIT_SHADER
	m.set_shader_parameter("has_albedo_tex", tex != null)
	if tex != null:
		m.set_shader_parameter("albedo_tex", tex)
	m.set_shader_parameter("albedo_color", tint)
	m.set_shader_parameter("use_triplanar", triplanar)
	m.set_shader_parameter("uv_scale", uv_scale)
	m.set_shader_parameter("emission_color", emit_col)
	m.set_shader_parameter("emission_energy", emit_energy)
	m.set_shader_parameter("roughness_val", rough)
	m.set_shader_parameter("color_posterize", posterize)
	return m


func pixel_mat(tex_path: String, uv_scale: Vector3, rough: float = 0.88, _metal: float = 0.0, tint: Color = Color.WHITE) -> ShaderMaterial:
	var tex: Texture2D = load(tex_path) if (tex_path != "" and ResourceLoader.exists(tex_path)) else null
	return make_hibit_mat(tex, tint, true, uv_scale, Color.BLACK, 0.0, rough)


func unlit_flat_mat(col: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = col
	return m


func emissive_mat(col: Color, energy: float = 2.4) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = col
	m.emission_enabled = true
	m.emission = col
	m.emission_energy_multiplier = energy
	return m


func add_static_box(parent: Node3D, size: Vector3, pos: Vector3, mat: Material, with_col: bool = true) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = size
	mi.mesh = box
	mi.material_override = mat
	if with_col:
		var body := StaticBody3D.new()
		body.position = pos
		var col := CollisionShape3D.new()
		var shape := BoxShape3D.new()
		shape.size = size
		col.shape = shape
		body.add_child(col)
		body.add_child(mi)
		parent.add_child(body)
	else:
		mi.position = pos
		parent.add_child(mi)
	return mi


func add_curb_ramp(parent: Node3D, pos: Vector3, length_x: float, depth_z: float, tilt_x: float) -> void:
	var body := StaticBody3D.new()
	body.position = pos
	body.rotation.x = tilt_x
	var col := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(length_x, 0.16, depth_z)
	col.shape = shape
	body.add_child(col)
	parent.add_child(body)


func dress_glb_materials(node: Node, tex_path: String, uv_scale: Vector3, tint: Color = Color.WHITE) -> void:
	var fallback_tex: Texture2D = load(tex_path) if (tex_path != "" and ResourceLoader.exists(tex_path)) else null
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		var mesh := mi.mesh
		if mesh != null:
			for s in range(mesh.get_surface_count()):
				var src_mat := mi.get_active_material(s)
				if src_mat is StandardMaterial3D:
					var sm := src_mat as StandardMaterial3D
					var tex := sm.albedo_texture
					var use_tri := false
					var col := sm.albedo_color
					var uv_s := Vector3.ONE
					var emit_col := Color.BLACK
					var emit_e := 0.0
					if sm.emission_enabled:
						emit_col = sm.emission
						emit_e = minf(sm.emission_energy_multiplier, 0.65)
					elif tex == null and fallback_tex != null and sm.roughness > 0.18:
						tex = fallback_tex
						col = col * tint
						use_tri = true
						uv_s = uv_scale
					# Recorte de copa so em folhagem: paredes com alpha (vidro, toldo) nao somem mais
					var is_cutout := sm.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED and is_foliage_node(mi)
					var hmat := make_hibit_mat(tex, col, use_tri, uv_s, emit_col, emit_e, sm.roughness, 12.0, is_cutout)
					mi.set_surface_override_material(s, hmat)
	for child in node.get_children():
		dress_glb_materials(child, tex_path, uv_scale, tint)


func set_nearest_recursive(node: Node) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh != null:
			for s in range(mi.mesh.get_surface_count()):
				var src_mat := mi.get_active_material(s)
				if src_mat is StandardMaterial3D:
					var sm := src_mat as StandardMaterial3D
					var emit_col := sm.emission if sm.emission_enabled else Color.BLACK
					var has_em_tex := sm.emission_enabled and sm.emission_texture != null
					var emit_e := (minf(sm.emission_energy_multiplier, 2.6) if has_em_tex else minf(sm.emission_energy_multiplier, 0.85)) if sm.emission_enabled else 0.0
					var hmat := make_hibit_mat(sm.albedo_texture, sm.albedo_color, false, Vector3.ONE, emit_col, emit_e, sm.roughness, 14.0)
					if has_em_tex:
						hmat.set_shader_parameter("emission_tex", sm.emission_texture)
						hmat.set_shader_parameter("has_emission_tex", true)
					mi.set_surface_override_material(s, hmat)
	for child in node.get_children():
		set_nearest_recursive(child)


func place_character_glb(parent: Node3D, path: String, pos: Vector3, rot_y: float = 0.0, anim_name: String = "idle") -> Node3D:
	if not ResourceLoader.exists(path):
		return null
	var scene: PackedScene = load(path)
	if scene == null:
		return null
	var inst := scene.instantiate() as Node3D
	inst.position = pos
	inst.rotation.y = rot_y
	set_nearest_recursive(inst)
	parent.add_child(inst)
	var ap := inst.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if ap != null and ap.has_animation(anim_name):
		ap.play(anim_name)
	var body := StaticBody3D.new()
	body.position = pos + Vector3(0.0, 0.88, 0.0)
	var col := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.30
	cap.height = 1.75
	col.shape = cap
	body.add_child(col)
	parent.add_child(body)
	return inst


## Pessoa que o jogador pode carregar (grupo carryable_npc). mode: "corpse" deitado (animacao death parada no fim) ou "injured" de pe.
func place_carryable_npc(parent: Node3D, path: String, pos: Vector3, rot_y: float, label: String, mode: String, tint: Color = Color.WHITE) -> StaticBody3D:
	if not ResourceLoader.exists(path):
		return null
	var npc := StaticBody3D.new()
	npc.position = pos
	npc.rotation.y = rot_y
	npc.set_meta("npc_label", label)
	npc.set_meta("carry_mode", mode)
	npc.add_to_group("carryable_npc")
	var inst := (load(path) as PackedScene).instantiate() as Node3D
	inst.rotation.y = PI # o glb olha para +Z e o jogo usa -Z como frente
	set_nearest_recursive(inst)
	tint_materials(inst, tint)
	npc.add_child(inst)
	var col := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	var ap := inst.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if mode == "corpse":
		shape.size = Vector3(0.7, 0.3, 1.9)
		col.position = Vector3(0.0, 0.15, 0.55)
		if ap != null:
			ap.play("death")
			ap.seek(ap.get_animation("death").length, true)
			ap.pause()
	else:
		shape.size = Vector3(0.6, 1.75, 0.6)
		col.position = Vector3(0.0, 0.88, 0.0)
		if ap != null:
			ap.play("idle")
	col.shape = shape
	npc.add_child(col)
	parent.add_child(npc)
	return npc


func tint_materials(node: Node, tint: Color) -> void:
	if tint != Color.WHITE and node is MeshInstance3D:
		var mi := node as MeshInstance3D
		for s in range(mi.mesh.get_surface_count() if mi.mesh != null else 0):
			var sm := mi.get_surface_override_material(s) as ShaderMaterial
			if sm != null:
				sm.set_shader_parameter("albedo_color", (sm.get_shader_parameter("albedo_color") as Color) * tint)
	for c in node.get_children():
		tint_materials(c, tint)


func place_glb_node(parent: Node3D, path: String, pos: Vector3, rot_y: float = 0.0, tex_path: String = "", uv_scale: Vector3 = Vector3(0.6, 0.6, 0.6), tint: Color = Color.WHITE) -> Node3D:
	if not ResourceLoader.exists(path):
		return null
	var scene: PackedScene = load(path)
	if scene == null:
		return null
	var inst := scene.instantiate() as Node3D
	inst.position = pos
	inst.rotation.y = rot_y
	if path.contains("tree_sibipiruna"):
		inst.scale = Vector3.ONE * TREE_SCALE
		tint = tint * TREE_TINT
	dress_glb_materials(inst, tex_path, uv_scale, tint)
	parent.add_child(inst)
	return inst


func place_glb(parent: Node3D, path: String, pos: Vector3, rot_y: float = 0.0, col_size: Vector3 = Vector3.ZERO, tex_path: String = "", uv_scale: Vector3 = Vector3(0.6, 0.6, 0.6), tint: Color = Color.WHITE) -> bool:
	var inst := place_glb_node(parent, path, pos, rot_y, tex_path, uv_scale, tint)
	if inst == null:
		return false
	if col_size != Vector3.ZERO:
		var body := StaticBody3D.new()
		body.position = pos + Vector3(0.0, col_size.y * 0.5, 0.0)
		var col := CollisionShape3D.new()
		var shape := BoxShape3D.new()
		shape.size = col_size
		col.shape = shape
		body.add_child(col)
		parent.add_child(body)
	return true


func place_pack_vehicle(parent: Node3D, id: String, pos: Vector3, rot_y: float, color: String, state: String, powered: bool = false, seed_val: int = 0, hp: float = 12.0) -> StaticBody3D:
	var body := VehicleSpawner.spawn(parent, id, pos, rot_y, color, state, powered, seed_val)
	if body == null:
		return null
	var labels := {"gol": "Gol", "uno": "Uno", "kombi": "Kombi", "moto": "Moto"}
	var debris := {
		"branco": Color(0.54, 0.54, 0.52),
		"prata": Color(0.48, 0.50, 0.54),
		"azul": Color(0.24, 0.34, 0.48),
		"vermelho": Color(0.52, 0.22, 0.20),
	}
	var box: Vector3 = VehicleSpawner.BOXES.get(id, VehicleSpawner.BOXES["gol"])
	body.set_meta("prop_label", String(labels.get(id, "Veículo")))
	PropDamage.setup(body, hp, "metal", debris.get(color, Color(0.46, 0.48, 0.50)), 8, "vehicle")
	body.set_meta("smoke_local", Vector3(box.x * 0.3, box.y * 0.55, 0.0) if id != "moto" else Vector3(0.0, 0.55, 0.0))
	return body


func place_vehicle(parent: Node3D, path: String, pos: Vector3, rot_y: float, col_size: Vector3, hp: float, debris_col: Color) -> bool:
	var body := StaticBody3D.new()
	body.position = pos + Vector3(0.0, col_size.y * 0.5, 0.0)
	body.rotation.y = rot_y
	parent.add_child(body)
	var inst := place_glb_node(body, path, Vector3(0.0, -col_size.y * 0.5, 0.0))
	if inst == null:
		body.queue_free()
		return false
	clamp_vehicle_materials(inst)
	var col := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = col_size
	col.shape = shape
	body.add_child(col)
	PropDamage.setup(body, hp, "metal", debris_col, 8, "vehicle")
	body.set_meta("smoke_local", Vector3(col_size.x * 0.3, 0.2, 0.0)) # capo: o farol fica em +X no modelo
	return true


# Carros claros com albedo ~70% e rugosidade alta para nao estourar sob os postes
func clamp_vehicle_materials(node: Node) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh != null:
			for s in range(mi.mesh.get_surface_count()):
				var mat := mi.get_active_material(s)
				if mat is ShaderMaterial:
					var sm := mat as ShaderMaterial
					var em := float(sm.get_shader_parameter("emission_energy"))
					if em > 0.01:
						continue
					var col := sm.get_shader_parameter("albedo_color") as Color
					var peak := maxf(col.r, maxf(col.g, col.b))
					if peak > 0.68:
						col = Color(col.r * (0.68 / peak), col.g * (0.68 / peak), col.b * (0.68 / peak), col.a)
						sm.set_shader_parameter("albedo_color", col)
					var r := float(sm.get_shader_parameter("roughness_val"))
					if r > 0.22:
						sm.set_shader_parameter("roughness_val", maxf(r, 0.78))
	for child in node.get_children():
		clamp_vehicle_materials(child)


func place_movable_glb(parent: Node3D, path: String, pos: Vector3, rot_y: float, col_size: Vector3, mass_val: float, grabbable: bool, prop_label: String, tex_path: String = "", uv_scale: Vector3 = Vector3(0.8, 0.8, 0.8), tint: Color = Color.WHITE, break_hp: int = 0, debris_col: Color = Color(0.35, 0.36, 0.40)) -> RigidBody3D:
	if not ResourceLoader.exists(path):
		return null
	var scene: PackedScene = load(path)
	if scene == null:
		return null
	var rb := RigidBody3D.new()
	rb.position = pos + Vector3(0.0, col_size.y * 0.5 + 0.02, 0.0)
	rb.rotation.y = rot_y
	rb.mass = mass_val
	rb.linear_damp = 0.45
	rb.angular_damp = 0.7
	rb.set_meta("prop_label", prop_label)
	rb.add_to_group("movable_prop")
	if grabbable:
		rb.add_to_group("grabbable")
	if break_hp > 0:
		PropDamage.setup(rb, break_hp, PropDamage.guess_surface(prop_label, tex_path), debris_col)
	var col := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = col_size
	col.shape = shape
	rb.add_child(col)
	var inst := scene.instantiate() as Node3D
	inst.position = Vector3(0.0, -col_size.y * 0.5, 0.0)
	dress_glb_materials(inst, tex_path, uv_scale, tint)
	rb.add_child(inst)
	parent.add_child(rb)
	return rb


func add_movable_box_prop(parent: Node3D, pos: Vector3, size: Vector3, mass_val: float, prop_label: String, col_tint: Color, tex_path: String = "", break_hp: int = 2) -> RigidBody3D:
	var rb := RigidBody3D.new()
	rb.position = pos + Vector3(0.0, size.y * 0.5 + 0.02, 0.0)
	rb.mass = mass_val
	rb.linear_damp = 0.4
	rb.angular_damp = 0.65
	rb.set_meta("prop_label", prop_label)
	rb.add_to_group("movable_prop")
	rb.add_to_group("grabbable")
	if break_hp > 0:
		PropDamage.setup(rb, break_hp, PropDamage.guess_surface(prop_label, tex_path), col_tint)
	var col := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	col.shape = shape
	rb.add_child(col)
	var mi := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	mi.mesh = mesh
	mi.material_override = pixel_mat(tex_path, Vector3(1.2, 1.2, 1.2), 0.78, 0.0, col_tint)
	rb.add_child(mi)
	parent.add_child(rb)
	return rb


func add_sign(parent: Node3D, tex_path: String, size: Vector2, pos: Vector3, emit_col: Color, energy: float = 1.4) -> MeshInstance3D:
	if not ResourceLoader.exists(tex_path):
		return null
	add_hum(parent, pos + Vector3(0.0, 0.0, 0.4))
	var tex: Texture2D = load(tex_path)
	var m := StandardMaterial3D.new()
	m.albedo_texture = tex
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	m.emission_enabled = true
	m.emission_texture = tex
	m.emission = emit_col
	m.emission_energy_multiplier = energy
	m.roughness = 0.45
	var mi := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = size
	mi.mesh = quad
	mi.material_override = m
	mi.position = pos
	parent.add_child(mi)
	return mi


func build_ambient_audio() -> void:
	rain_player = AudioStreamPlayer.new()
	rain_player.stream = load("res://assets/audio/rain_loop.wav")
	rain_player.volume_db = -15.0
	add_child(rain_player)
	rain_player.play()

	wind_player = AudioStreamPlayer.new()
	wind_player.stream = load("res://assets/audio/wind_loop.wav")
	wind_player.volume_db = -24.0
	add_child(wind_player)
	wind_player.play()

	thunder_player = AudioStreamPlayer.new()
	thunder_player.stream = load("res://assets/audio/thunder_distant.wav")
	add_child(thunder_player)


func add_hum(parent: Node3D, pos: Vector3) -> void:
	var hum := AudioStreamPlayer3D.new()
	hum.stream = load("res://assets/audio/lamp_hum.wav")
	hum.position = pos
	hum.volume_db = -24.0
	hum.unit_size = 2.5
	hum.max_distance = 16.0
	parent.add_child(hum)
	hum.play(rain_rng.randf() * 1.5)


func update_thunder(delta: float) -> void:
	thunder_timer -= delta
	if thunder_timer > 0.0:
		return
	thunder_timer = rain_rng.randf_range(26.0, 60.0)
	thunder_player.pitch_scale = rain_rng.randf_range(0.7, 1.2)
	thunder_player.volume_db = rain_rng.randf_range(-16.0, -8.0)
	thunder_player.play()


func build_street_scene(world: Node3D) -> void:
	# O cenario (predios, ruas, postes, arvores, caixas, veiculos, props e luzes) vem de scenes/world/city_static.tscn.
	# Aqui fica so a ligacao com a logica: ciclo dia/noite, interiores, sons, NPCs e itens.
	var city := world.get_node_or_null("City") as Node3D
	if city == null:
		city = (load(CITY_SCENE) as PackedScene).instantiate() as Node3D
		city.name = "City"
		world.add_child(city)

	# Area do bairro (so consulta de nome de rua; a geometria ja esta na cena)
	neighborhood = NeighborhoodBuilder.new()
	neighborhood.name = "Neighborhood"
	world.add_child(neighborhood)

	# Luzes marcadas no cenario entram no ciclo dia/noite
	if day_cycle != null:
		for n in _collect_group(city, "day_lamp"):
			day_cycle.register_lamp_light(n as Light3D, (n as Light3D).light_energy)
		for n in _collect_group(city, "day_shop"):
			day_cycle.register_shop_light(n as OmniLight3D, (n as OmniLight3D).light_energy)
		# Skyline: materiais compartilhados marcados no cenario
		day_cycle.skyline_mid_mat = unlit_flat_mat(Color(0.08, 0.15, 0.28)) # mantido como antes (nao aparece em nenhuma malha)
		day_cycle.skyline_far_mat = _group_material(city, "sky_far") as StandardMaterial3D
		day_cycle.skyline_win_mat = _group_material(city, "sky_win") as StandardMaterial3D

	# Interiores: fachadas do cenario + letreiros que ficaram no cenario
	var del_ext: Array[Node3D] = [city.get_node("building_delegacia") as Node3D]
	interiors.register_building("delegacia", "Delegacia (1º DP)", Vector3(-19.0, 0.22, -9.4), Vector3(9.4, 5.0, 6.4), -19.0, 1.9, "hinge", del_ext)

	var far_ext: Array[Node3D] = [city.get_node("building_farmacia") as Node3D]
	interiors.register_building("farmacia", "Farmácia Central", Vector3(-8.8, 0.22, -9.2), Vector3(8.0, 4.2, 6.0), -7.5, 1.8, "shutter", far_ext)

	var mer_ext: Array[Node3D] = [city.get_node("building_mercado") as Node3D]
	var mer_sign := _find_mesh_near(city, Vector3(0.8, 3.85, -5.92))
	if mer_sign != null:
		mer_ext.append(mer_sign)
	add_hum(world, Vector3(0.8, 3.85, -5.92) + Vector3(0.0, 0.0, 0.4))
	interiors.register_building("mercado", "Mini Mercado", Vector3(0.8, 0.22, -9.4), Vector3(9.0, 4.6, 6.2), 0.8, 1.9, "hinge", mer_ext)

	var ofi_ext: Array[Node3D] = [city.get_node("building_oficina") as Node3D]
	var ofi_sign := _find_mesh_near(city, Vector3(10.6, 4.10, -6.18))
	if ofi_sign != null:
		ofi_ext.append(ofi_sign)
	add_hum(world, Vector3(10.6, 4.10, -6.18) + Vector3(0.0, 0.0, 0.4))
	interiors.register_building("oficina", "Oficina Marcos", Vector3(10.6, 0.22, -9.4), Vector3(8.5, 4.6, 6.2), 10.6, 3.0, "shutter", ofi_ext)

	# Sons dos postes (o hum e audio, nao fica na cena)
	for lx in [-13.0, -3.2, 8.2]:
		add_hum(world, Vector3(lx, 4.6, -1.8))

	# Loren e o civil: pessoas com meta carry_mode na cena; so tocam a animacao aqui
	for npc in _collect_group(city, "carryable_npc"):
		var ap := (npc as Node).find_child("AnimationPlayer", true, false) as AnimationPlayer
		if ap == null:
			continue
		if String(npc.get_meta("carry_mode", "injured")) == "corpse":
			if ap.has_animation("death"):
				ap.play("death")
				ap.seek(ap.get_animation("death").length, true)
				ap.pause()
		elif ap.has_animation("idle"):
			ap.play("idle")

	# Traje acido junto a Delegacia (criaturas com IA sao instanciadas em spawn_street_enemies)
	var acid := city.get_node_or_null("acid_suit")
	if acid != null:
		var acid_ap := acid.find_child("AnimationPlayer", true, false) as AnimationPlayer
		if acid_ap != null and acid_ap.has_animation("idle"):
			acid_ap.play("idle")

	# Itens coletaveis da Demo Av. Parana (ItemSpawner: brilho emissivo no Inibidor + coleta com [E])
	ItemSpawner.spawn(world, "inhibitor", Vector3(-7.0, 0.22, -4.8), 0.35)
	ItemSpawner.spawn(world, "blood_bag", Vector3(-9.8, 0.22, -4.7), -0.25)
	ItemSpawner.spawn(world, "bat", Vector3(2.4, 0.22, -4.9), 0.60)
	ItemSpawner.spawn(world, "crowbar", Vector3(7.4, 0.22, -4.8), -0.40)
	ItemSpawner.spawn(world, "moto_parts", Vector3(8.5, 0.22, -3.5), 0.25)


# Coleta (recursiva) dos nos marcados com um grupo persistente dentro de uma raiz
func _collect_group(root: Node, group_name: String) -> Array:
	var found: Array = []
	if root.is_in_group(group_name):
		found.append(root)
	for c in root.get_children():
		found.append_array(_collect_group(c, group_name))
	return found


# Primeiro material encontrado em um grupo de malhas (materiais sao compartilhados no cenario)
func _group_material(root: Node, group_name: String) -> Material:
	for n in _collect_group(root, group_name):
		var mi := n as MeshInstance3D
		if mi != null and mi.mesh != null and mi.mesh.get_surface_count() > 0:
			return mi.get_active_material(0)
	return null


# Malha do cenario mais proxima de uma posicao (usado para letreiros sem nome)
func _find_mesh_near(root: Node, pos: Vector3) -> Node3D:
	var best: Node3D = null
	var best_d := 0.06
	for c in root.find_children("*", "MeshInstance3D", true, false):
		var d := (c as Node3D).position.distance_to(pos)
		if d < best_d:
			best_d = d
			best = c as Node3D
	return best


func build_skyline_backdrop(world: Node3D) -> void:
	var mat_mid := unlit_flat_mat(Color(0.08, 0.15, 0.28))
	var mat_far := unlit_flat_mat(Color(0.13, 0.26, 0.42))
	var mat_win := emissive_mat(Color(1.0, 0.78, 0.38), 1.4)
	if day_cycle != null:
		day_cycle.skyline_mid_mat = mat_mid
		day_cycle.skyline_far_mat = mat_far
		day_cycle.skyline_win_mat = mat_win
	var mid_towers := [
		Vector4(-22.0, 11.0, -24.0, 5.5),
		Vector4(-14.0, 14.5, -26.0, 6.2),
		Vector4(-5.0, 12.0, -25.0, 5.2),
		Vector4(4.5, 16.0, -27.0, 6.8),
		Vector4(14.5, 13.0, -25.0, 5.8),
		Vector4(23.0, 10.5, -24.0, 5.4),
	]
	for t in mid_towers:
		add_static_box(world, Vector3(t.w, t.y, 4.0), Vector3(t.x, t.y * 0.5 - 0.5, t.z), mat_mid, false)
		for wy in range(3, int(t.y) - 1, 3):
			for wx in [-1.2, 0.0, 1.2]:
				if int(abs(t.x) + wy * 3 + wx * 5) % 3 == 0:
					add_static_box(world, Vector3(0.45, 0.55, 0.08), Vector3(t.x + wx, float(wy), t.z + 2.04), mat_win, false)
	var far_towers := [
		Vector4(-28.0, 19.0, -40.0, 8.0),
		Vector4(-17.0, 23.0, -42.0, 7.5),
		Vector4(-6.0, 20.5, -41.0, 9.0),
		Vector4(7.0, 25.0, -43.0, 8.2),
		Vector4(19.0, 21.0, -41.0, 7.8),
		Vector4(29.0, 18.0, -40.0, 7.2),
	]
	for f in far_towers:
		add_static_box(world, Vector3(f.w, f.y, 4.5), Vector3(f.x, f.y * 0.5 - 0.5, f.z), mat_far, false)


func add_wire_span(parent: Node3D, a: Vector3, b: Vector3, sag: float, mat: Material) -> void:
	var segs := 8
	for i in range(segs):
		var t0 := float(i) / float(segs)
		var t1 := float(i + 1) / float(segs)
		var p0 := a.lerp(b, t0) - Vector3(0.0, sin(t0 * PI) * sag, 0.0)
		var p1 := a.lerp(b, t1) - Vector3(0.0, sin(t1 * PI) * sag, 0.0)
		var mid := (p0 + p1) * 0.5
		var seg := p1 - p0
		var mi := MeshInstance3D.new()
		var box := BoxMesh.new()
		box.size = Vector3(0.028, 0.028, seg.length())
		mi.mesh = box
		mi.material_override = mat
		mi.position = mid
		parent.add_child(mi)
		mi.look_at(p1, Vector3.UP)


func add_car(parent: Node3D, pos: Vector3, body_col: Color) -> void:
	var car := Node3D.new()
	car.position = pos
	parent.add_child(car)
	var m_body := pixel_mat("", Vector3.ONE, 0.55, 0.15, body_col)
	var m_glass := pixel_mat("", Vector3.ONE, 0.15, 0.3, Color(0.16, 0.22, 0.26))
	var m_wheel := pixel_mat("", Vector3.ONE, 0.9, 0.0, Color(0.10, 0.10, 0.12))
	add_static_box(car, Vector3(3.6, 0.78, 1.65), Vector3(0.0, 0.62, 0.0), m_body, true)
	add_static_box(car, Vector3(2.0, 0.62, 1.48), Vector3(0.2, 1.28, 0.0), m_body, false)
	add_static_box(car, Vector3(2.06, 0.46, 1.32), Vector3(0.2, 1.28, 0.0), m_glass, false)
	for wx in [-1.15, 1.15]:
		for wz in [-0.78, 0.78]:
			add_static_box(car, Vector3(0.55, 0.55, 0.26), Vector3(wx, 0.28, wz), m_wheel, false)


# Folhagem: nome do no ou de algum ancestral indica copa (usado no recorte de paredes)
func is_foliage_node(node: Node) -> bool:
	var n: Node = node
	while n != null:
		var nm := String(n.name).to_lower()
		if nm.contains("tree") or nm.contains("sibi") or nm.contains("foliage") or nm.contains("leaf") or nm.contains("bush"):
			return true
		n = n.get_parent()
	return false


func add_tree_3d(parent: Node3D, pos: Vector3) -> void:
	var m_trunk := pixel_mat("", Vector3.ONE, 0.92, 0.0, Color(0.32, 0.24, 0.18))
	var m_leaf1 := pixel_mat("", Vector3.ONE, 0.88, 0.0, Color(0.22, 0.36, 0.20))
	var m_leaf2 := pixel_mat("", Vector3.ONE, 0.88, 0.0, Color(0.30, 0.44, 0.24))
	add_static_box(parent, Vector3(0.38, 2.4, 0.38), pos + Vector3(0.0, 1.2, 0.0), m_trunk, true)
	add_static_box(parent, Vector3(2.4, 1.5, 2.2), pos + Vector3(0.0, 3.0, 0.0), m_leaf1, false)
	add_static_box(parent, Vector3(1.8, 1.2, 1.8), pos + Vector3(-0.5, 3.6, -0.3), m_leaf2, false)
	add_static_box(parent, Vector3(1.6, 1.1, 1.6), pos + Vector3(0.6, 3.3, 0.4), m_leaf1, false)


func add_light(parent: Node3D, pos: Vector3, col: Color, energy: float, rng: float, kind: String = "lamp") -> void:
	var l := OmniLight3D.new()
	l.position = pos
	l.light_color = col
	l.light_energy = energy
	l.omni_range = rng
	l.omni_attenuation = 1.25
	l.distance_fade_enabled = true
	l.distance_fade_begin = 26.0
	l.distance_fade_length = 12.0
	parent.add_child(l)
	if day_cycle != null:
		if kind == "shop":
			day_cycle.register_shop_light(l, energy)
		else:
			day_cycle.register_lamp_light(l, energy)


func build_rain(_world: Node3D) -> void:
	# Chuva agora roda em resolucao nativa na camada hd_overlay (gotas finas, diagonais e transparentes)
	rain_drops.clear()


func build_hud() -> void:
	hud_bg = ColorRect.new()
	hud_bg.color = Color(0.03, 0.04, 0.07, 0.45)
	hud_bg.position = Vector2(18, 16)
	hud_bg.size = Vector2(210, 26)
	hud_bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(hud_bg)

	info_label = Label.new()
	info_label.position = Vector2(26, 20)
	info_label.add_theme_font_size_override("font_size", 12)
	info_label.add_theme_color_override("font_color", Color(0.84, 0.88, 0.94, 0.82))
	add_child(info_label)

	hp_bg = ColorRect.new()
	hp_bg.color = Color(0.04, 0.06, 0.10, 0.74)
	hp_bg.position = Vector2(18, 48)
	hp_bg.size = Vector2(184, 18)
	hp_bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(hp_bg)

	hp_fill = ColorRect.new()
	hp_fill.color = Color(0.76, 0.18, 0.20, 0.92)
	hp_fill.position = Vector2(20, 50)
	hp_fill.size = Vector2(180, 14)
	hp_fill.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(hp_fill)

	hp_label = Label.new()
	hp_label.position = Vector2(26, 48)
	hp_label.add_theme_font_size_override("font_size", 11)
	hp_label.add_theme_color_override("font_color", Color(0.96, 0.97, 0.99, 0.92))
	hp_label.text = "SAÚDE 100/100"
	add_child(hp_label)

	damage_flash = ColorRect.new()
	damage_flash.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	damage_flash.color = Color(0.75, 0.08, 0.08, 0.0)
	damage_flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(damage_flash)

	enemy_bars = EnemyHpBars.new()
	add_child(enemy_bars)
	prompt_bubble = PromptBubble.new()
	add_child(prompt_bubble)

	crosshair = Crosshair.new()
	crosshair.visible = false
	add_child(crosshair)
	update_hud()


func update_hud() -> void:
	if info_label == null:
		return
	var res_vec: Vector2i = RES_LEVELS[res_level]
	var fx := "" if pixel_fx_on else "  |  FX OFF"
	var phase := day_cycle.get_phase_name() if day_cycle != null else "Noite"
	var loc_name := interiors.current_building_name if (interiors != null and interiors.current_building_name != "") else current_area_name
	var loc := ("  |  " + loc_name) if loc_name != "" else ""
	info_label.text = "N%d %dx%d%s  |  %s%s  |  ESC Menu" % [res_level, res_vec.x, res_vec.y, loc, phase, fx]
	hud_bg.size.x = maxf(260.0, float(info_label.text.length()) * 7.6 + 24.0)


func update_hud_visibility() -> void:
	var in_game := menu == null or not menu.is_open()
	var vis := show_hud and in_game
	hud_bg.visible = vis
	info_label.visible = vis
	if hp_bg != null:
		hp_bg.visible = vis
		hp_fill.visible = vis
		hp_label.visible = vis
	if inv_hud != null:
		inv_hud.visible = in_game
	if enemy_bars != null:
		enemy_bars.visible = in_game and (inv_hud == null or not inv_hud.is_open())
	if prompt_bubble != null:
		prompt_bubble.visible = in_game and (inv_hud == null or not inv_hud.is_open())


func spawn_street_enemies(world: Node3D) -> void:
	# Distribuicao pelo mapa inteiro conforme o roteiro (ver creature_placement.gd)
	CreaturePlacement.spawn_all(world, player, day_cycle)


func on_player_health_changed(cur_hp: float, max_hp_val: float) -> void:
	if hp_fill == null or hp_label == null:
		return
	var ratio := clampf(cur_hp / maxf(max_hp_val, 1.0), 0.0, 1.0)
	hp_fill.size.x = 180.0 * ratio
	hp_fill.color = Color(0.76, 0.18, 0.20, 0.92) if ratio > 0.3 else Color(0.95, 0.22, 0.12, 0.96)
	hp_label.text = "SAÚDE %d/%d" % [int(roundf(cur_hp)), int(roundf(max_hp_val))]


func on_player_damage_taken(_amount: float) -> void:
	damage_flash_alpha = 0.38


func on_inventory_item_used(item: Dictionary) -> void:
	if player == null:
		return
	var id := str(item.get("id", ""))
	if id == "blood_bag":
		player.heal(45.0)
	elif id == "medkit":
		player.heal(35.0)
	elif id == "inhibitor":
		player.heal(25.0)
	elif id == "remedios":
		player.heal(20.0)
	elif id == "food" or id == "garrafa_agua":
		player.heal(12.0)


func on_inventory_equipped(item: Dictionary) -> void:
	if player == null:
		return
	var mode := str(item.get("equip_mode", "hands"))
	if mode == "crowbar":
		player.set_weapon("crowbar")
	else:
		player.set_weapon("hands")
	if str(item.get("id", "")) == "flashlight" and player.flashlight != null and not player.flashlight.visible:
		player.toggle_flashlight()


func on_inventory_drop(item: Dictionary) -> void:
	if player == null or world_root == null:
		return
	var fwd := -player.body_pivot.global_transform.basis.z
	fwd.y = 0.0
	fwd = fwd.normalized() if fwd.length_squared() > 0.001 else Vector3.FORWARD
	var drop_pos := player.global_position + fwd * 1.15
	drop_pos.y = maxf(0.1, player.global_position.y)
	var label := str(item.get("name", "Item"))
	var col := Color(0.88, 0.24, 0.24) if str(item.get("id", "")) == "medkit" else Color(0.46, 0.50, 0.56)
	add_movable_box_prop(world_root, drop_pos, Vector3(0.36, 0.24, 0.28), 3.5, label, col, "", 0)


func toggle_inventory_panel() -> void:
	if inv_hud == null or player == null:
		return
	var next_open := not inv_hud.is_open()
	inv_hud.set_open(next_open)
	player.set_controls_enabled(not next_open)
	update_hud_visibility()


func on_menu_play() -> void:
	player.apply_camera_mode()
	player.set_controls_enabled(true)
	if day_cycle != null:
		day_cycle.paused = false
	update_hud_visibility()


func on_menu_resume() -> void:
	player.set_controls_enabled(true)
	if day_cycle != null:
		day_cycle.paused = false
	update_hud_visibility()


func apply_menu_settings(cfg: Dictionary) -> void:
	set_resolution_level(int(cfg.get("res_level", 5)), false)
	var want_fx := bool(cfg.get("pixel_fx", true))
	if want_fx != pixel_fx_on:
		toggle_pixel_fx(false)
	show_hud = bool(cfg.get("show_hud", true))
	var volume := clampf(float(cfg.get("volume", 0.8)), 0.0, 1.0)
	AudioServer.set_bus_mute(0, volume <= 0.001)
	AudioServer.set_bus_volume_db(0, linear_to_db(maxf(volume, 0.001)))
	if player != null:
		player.apply_settings(cfg)
	var want_fs := bool(cfg.get("fullscreen", false))
	var target_mode := DisplayServer.WINDOW_MODE_FULLSCREEN if want_fs else DisplayServer.WINDOW_MODE_WINDOWED
	if DisplayServer.get_name() != "headless" and DisplayServer.window_get_mode() != target_mode:
		DisplayServer.window_set_mode(target_mode)
	update_hud()
	update_hud_visibility()


func set_resolution_level(level: int, sync_menu: bool = true) -> void:
	var next_level := clampi(level, 2, 5)
	var target_sz: Vector2i = RES_LEVELS[next_level]
	if next_level == 5:
		var win_sz := Vector2i(get_viewport_rect().size)
		if win_sz.x >= 640 and win_sz.y >= 360:
			target_sz = win_sz
	if next_level == res_level and vp.size == target_sz:
		return
	res_level = next_level
	vp.size = target_sz
	update_hud()
	if sync_menu and menu != null and player != null:
		menu.sync_from_runtime(res_level, pixel_fx_on)


func toggle_pixel_fx(sync_menu: bool = true) -> void:
	pixel_fx_on = not pixel_fx_on
	if post_mat != null:
		post_mat.set_shader_parameter("pixel_fx_enabled", pixel_fx_on)
	if hd_mat != null:
		hd_mat.set_shader_parameter("glow_intensity", 1.0 if pixel_fx_on else 0.35)
	if player != null and player.outline_mat != null:
		player.outline_mat.set_shader_parameter("enabled", pixel_fx_on)
	update_hud()
	if sync_menu and menu != null and player != null:
		menu.sync_from_runtime(res_level, pixel_fx_on)


func update_hd_atmosphere(delta: float, indoors: bool) -> void:
	if hd_mat == null or player == null or player.camera == null or vp == null:
		return
	var weather_rain := day_cycle.get_rain_factor() if day_cycle != null else 1.0
	var target_rain := 0.0 if indoors else weather_rain
	hd_rain_alpha = lerpf(hd_rain_alpha, target_rain, minf(1.0, delta * 4.0))
	hd_mat.set_shader_parameter("rain_intensity", hd_rain_alpha)
	hd_mat.set_shader_parameter("screen_size", get_viewport_rect().size)
	if rain_player != null:
		rain_player.volume_db = lerpf(-34.0, -14.0 if indoors else -7.0, hd_rain_alpha)
	if damage_flash != null:
		damage_flash_alpha = maxf(0.0, damage_flash_alpha - delta * 1.6)
		damage_flash.color.a = damage_flash_alpha
	var acid_target := clampf(weather_rain * (day_cycle.get_night_factor() if day_cycle != null else 0.0) * 0.16, 0.0, 0.20)
	RenderingServer.global_shader_parameter_set("acid_decay", acid_target)

	var cam := player.camera
	RenderingServer.global_shader_parameter_set("cutaway_player_pos", player.global_position)
	RenderingServer.global_shader_parameter_set("cutaway_cam_pos", cam.global_position)
	RenderingServer.global_shader_parameter_set("cutaway_enabled", 1.0 if player.iso_mode else 0.0)
	var vp_sz := Vector2(maxi(vp.size.x, 1), maxi(vp.size.y, 1))
	var cam_pos := cam.global_position

	# Projeta as ate 12 luzes mais proximas e visiveis para gerar halos suaves em resolucao nativa
	var candidates: Array[Dictionary] = []
	if day_cycle != null:
		for group_idx in range(2):
			var arr: Array[Dictionary] = day_cycle.lamp_lights if group_idx == 0 else day_cycle.shop_lights
			var is_lamp := group_idx == 0
			for entry in arr:
				var l: Light3D = entry["node"]
				if not is_instance_valid(l) or l is SpotLight3D or not l.visible or l.light_energy <= 0.15:
					continue
				var wpos := l.global_position
				if cam.is_position_behind(wpos):
					continue
				var d2 := cam_pos.distance_squared_to(wpos)
				if d2 > 2200.0:
					continue
				var sp := cam.unproject_position(wpos) / vp_sz
				if sp.x < -0.25 or sp.x > 1.25 or sp.y < -0.25 or sp.y > 1.25:
					continue
				candidates.append({
					"d2": d2,
					"uv": sp,
					"col": l.light_color,
					"energy": l.light_energy,
					"is_lamp": is_lamp,
				})
	candidates.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["d2"]) < float(b["d2"]))

	var pos_rad: Array[Vector4] = []
	var cols: Array[Vector4] = []
	var count := mini(candidates.size(), 12)
	for i in range(12):
		if i < count:
			var c: Dictionary = candidates[i]
			var uv: Vector2 = c["uv"]
			var is_lamp: bool = bool(c["is_lamp"])
			var energy: float = float(c["energy"])
			var radius := 0.24 if is_lamp else 0.18
			if cam.projection == Camera3D.PROJECTION_ORTHOGONAL:
				radius *= clampf(10.0 / maxf(cam.size, 5.0), 0.65, 1.45)
			else:
				var dist := sqrt(maxf(float(c["d2"]), 1.0))
				radius *= clampf(14.0 / dist, 0.35, 1.6)
			var strength := clampf(energy / (11.0 if is_lamp else 7.5), 0.15, 1.25) * (0.95 if is_lamp else 0.68)
			var lc: Color = c["col"]
			pos_rad.append(Vector4(uv.x, uv.y, radius, strength))
			cols.append(Vector4(lc.r, lc.g, lc.b, 1.0))
		else:
			pos_rad.append(Vector4.ZERO)
			cols.append(Vector4.ZERO)
	hd_mat.set_shader_parameter("light_count", count)
	hd_mat.set_shader_parameter("light_pos_rad", pos_rad)
	hd_mat.set_shader_parameter("light_cols", cols)

	# Projeta o cone volumetrico da lanterna do jogador em resolucao nativa
	var fl := player.flashlight
	if fl != null and fl.visible:
		var fl_orig := fl.global_position
		var fl_tip := fl_orig - fl.global_transform.basis.z * 9.5
		if not cam.is_position_behind(fl_orig):
			var uv0 := cam.unproject_position(fl_orig) / vp_sz
			var uv1 := cam.unproject_position(fl_tip) / vp_sz
			var delta_uv := uv1 - uv0
			var seg_len := clampf(delta_uv.length(), 0.08, 0.55)
			if delta_uv.length_squared() > 0.0001:
				hd_mat.set_shader_parameter("flash_active", 0.55 if not player.iso_mode else 1.0)
				hd_mat.set_shader_parameter("flash_origin", uv0)
				hd_mat.set_shader_parameter("flash_dir", delta_uv.normalized())
				hd_mat.set_shader_parameter("flash_len", seg_len)
				hd_mat.set_shader_parameter("flash_half_angle", deg_to_rad(fl.spot_angle * 0.72))
			else:
				hd_mat.set_shader_parameter("flash_active", 0.0)
		else:
			hd_mat.set_shader_parameter("flash_active", 0.0)
	else:
		hd_mat.set_shader_parameter("flash_active", 0.0)


func _process(delta: float) -> void:
	update_thunder(delta)
	var indoors := false
	if interiors != null and player != null:
		var camera_pos := player.camera.global_position if player.camera != null else player.global_position
		interiors.update_state(player.global_position, camera_pos, player.iso_mode, delta)
		indoors = interiors.current_building_id != ""
		if not indoors and neighborhood != null:
			var next_area := neighborhood.get_area_name(player.global_position)
			if next_area != current_area_name:
				current_area_name = next_area
				update_hud()
		if rain_player != null:
			rain_player.volume_db = lerpf(rain_player.volume_db, -26.0 if indoors else -15.0, minf(1.0, delta * 5.0))
		if wind_player != null:
			wind_player.volume_db = lerpf(wind_player.volume_db, -33.0 if indoors else -24.0, minf(1.0, delta * 5.0))
	update_hd_atmosphere(delta, indoors)
	if menu != null and menu.screen == GameMenu.Screen.TITLE and player != null:
		player.update_menu_camera(delta)
	if enemy_bars != null and player != null and enemy_bars.visible:
		enemy_bars.refresh(player.camera, size / Vector2(maxi(vp.size.x, 1), maxi(vp.size.y, 1)), delta)
	if prompt_bubble != null and player != null:
		var text := ""
		if menu == null or not menu.is_open():
			var door_p := interiors.get_door_prompt(player.global_position) if interiors != null and not player.is_carrying() else ""
			var build_p := base_build.get_prompt() if base_build != null else ""
			text = build_p if build_p != "" else (door_p if door_p != "" else player.get_interaction_prompt())
		var anchor := player.get_prompt_anchor()
		if text != "" and not player.camera.is_position_behind(anchor):
			var vsz := Vector2(maxi(vp.size.x, 1), maxi(vp.size.y, 1))
			prompt_bubble.show_prompt(player.camera.unproject_position(anchor) / vsz * size, text)
		else:
			prompt_bubble.show_prompt(Vector2.ZERO, "")
	if crosshair != null and player != null:
		var menu_open := menu != null and menu.is_open()
		var inv_open := inv_hud != null and inv_hud.is_open()
		crosshair.visible = not menu_open and not inv_open and not player.iso_mode and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED
		crosshair.set_throwing(player.held_prop != null)


func _input(event: InputEvent) -> void:
	if menu != null and menu.is_open():
		if menu.handle_menu_input(event):
			get_viewport().set_input_as_handled()
		return

	if inv_hud != null and inv_hud.is_open():
		if inv_hud.handle_input(event):
			if not inv_hud.is_open():
				player.set_controls_enabled(true)
				update_hud_visibility()
			get_viewport().set_input_as_handled()
		return

	if event is InputEventKey and event.pressed and not event.echo and (event.keycode == KEY_I or event.keycode == KEY_TAB):
		toggle_inventory_panel()
		get_viewport().set_input_as_handled()
		return

	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_ESCAPE:
		player.set_controls_enabled(false)
		if day_cycle != null:
			day_cycle.paused = true
		menu.sync_from_runtime(res_level, pixel_fx_on)
		menu.open_pause()
		update_hud_visibility()
		get_viewport().set_input_as_handled()
		return
	if event is InputEventJoypadButton and event.pressed and event.button_index == JOY_BUTTON_START:
		player.set_controls_enabled(false)
		if day_cycle != null:
			day_cycle.paused = true
		menu.sync_from_runtime(res_level, pixel_fx_on)
		menu.open_pause()
		update_hud_visibility()
		get_viewport().set_input_as_handled()
		return

	if vp != null:
		vp.push_input(event)
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_2 and event.ctrl_pressed:
			set_resolution_level(2)
		elif event.keycode == KEY_3 and event.ctrl_pressed:
			set_resolution_level(3)
		elif event.keycode == KEY_4 and event.ctrl_pressed:
			set_resolution_level(4)
		elif event.keycode == KEY_5 and event.ctrl_pressed:
			set_resolution_level(5)
		elif event.keycode == KEY_P:
			toggle_pixel_fx()
		elif event.keycode == KEY_T and day_cycle != null:
			day_cycle.skip_to_next_phase()
	elif event is InputEventJoypadButton and event.pressed:
		if event.button_index == JOY_BUTTON_BACK:
			toggle_pixel_fx()

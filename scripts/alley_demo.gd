extends Control

var vpc: SubViewportContainer
var vp: SubViewport
var post_mat: ShaderMaterial
var pixel_fx_on: bool = true
var info_label: Label
var player: Player3D
var rain_drops: Array[MeshInstance3D] = []
var rain_rng := RandomNumberGenerator.new()


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	rain_rng.seed = 42

	vpc = SubViewportContainer.new()
	vpc.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	vpc.stretch = true
	vpc.stretch_shrink = 2 # 640x360 nitido escalado nearest para 1280x720
	vpc.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	post_mat = ShaderMaterial.new()
	post_mat.shader = load("res://shaders/pixel_post.gdshader")
	post_mat.set_shader_parameter("pixel_fx_enabled", pixel_fx_on)
	vpc.material = post_mat
	add_child(vpc)

	vp = SubViewport.new()
	vp.handle_input_locally = false
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vpc.add_child(vp)

	var world := Node3D.new()
	vp.add_child(world)
	build_environment(world)
	build_street_scene(world)
	build_rain(world)

	player = Player3D.new()
	player.position = Vector3(0.0, 0.1, 2.2)
	world.add_child(player)

	build_hud()


func build_environment(world: Node3D) -> void:
	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.06, 0.09, 0.14)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.32, 0.42, 0.56)
	env.ambient_light_energy = 0.62
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.05
	env.ssao_enabled = true
	env.ssao_radius = 1.1
	env.ssao_intensity = 1.8
	env.fog_enabled = true
	env.fog_light_color = Color(0.11, 0.16, 0.23)
	env.fog_density = 0.014
	env.glow_enabled = true
	env.glow_intensity = 0.65
	env.glow_bloom = 0.22
	we.environment = env
	world.add_child(we)

	# Luz fria de ceu chuvoso com contraste real (deixa postes e vitrines brilharem)
	var sky_light := DirectionalLight3D.new()
	sky_light.light_color = Color(0.58, 0.72, 0.92)
	sky_light.light_energy = 0.78
	sky_light.rotation_degrees = Vector3(-50, 32, 0)
	sky_light.shadow_enabled = true
	sky_light.shadow_blur = 0.6
	world.add_child(sky_light)


func pixel_mat(tex_path: String, uv_scale: Vector3, rough: float = 0.88, metal: float = 0.0, tint: Color = Color.WHITE) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	if tex_path != "" and ResourceLoader.exists(tex_path):
		m.albedo_texture = load(tex_path)
	m.albedo_color = tint
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	m.uv1_scale = uv_scale
	m.uv1_triplanar = true
	m.roughness = rough
	m.metallic = metal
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
	var tex: Texture2D = load(tex_path) if (tex_path != "" and ResourceLoader.exists(tex_path)) else null
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		var mesh := mi.mesh
		if mesh != null:
			for s in range(mesh.get_surface_count()):
				var src_mat := mi.get_active_material(s)
				if src_mat is StandardMaterial3D:
					var sm := src_mat.duplicate() as StandardMaterial3D
					sm.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
					if sm.emission_enabled:
						sm.emission_energy_multiplier = minf(sm.emission_energy_multiplier, 0.55)
					elif sm.albedo_texture == null and tex != null and sm.roughness > 0.18:
						sm.albedo_texture = tex
						sm.albedo_color = sm.albedo_color * tint
						sm.uv1_triplanar = true
						sm.uv1_scale = uv_scale
					mi.set_surface_override_material(s, sm)
	for child in node.get_children():
		dress_glb_materials(child, tex_path, uv_scale, tint)


func place_glb(parent: Node3D, path: String, pos: Vector3, rot_y: float = 0.0, col_size: Vector3 = Vector3.ZERO, tex_path: String = "", uv_scale: Vector3 = Vector3(0.6, 0.6, 0.6), tint: Color = Color.WHITE) -> bool:
	if not ResourceLoader.exists(path):
		return false
	var scene: PackedScene = load(path)
	if scene == null:
		return false
	var inst := scene.instantiate()
	inst.position = pos
	inst.rotation.y = rot_y
	dress_glb_materials(inst, tex_path, uv_scale, tint)
	parent.add_child(inst)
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


func add_sign(parent: Node3D, tex_path: String, size: Vector2, pos: Vector3, emit_col: Color, energy: float = 1.4) -> void:
	if not ResourceLoader.exists(tex_path):
		return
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


func build_street_scene(world: Node3D) -> void:
	var mat_asphalt := ShaderMaterial.new()
	mat_asphalt.shader = load("res://shaders/wet_asphalt.gdshader")
	mat_asphalt.set_shader_parameter("albedo_tex", load("res://assets/textures/asphalt_wet.png"))
	var mat_sidewalk := pixel_mat("res://assets/textures/sidewalk.png", Vector3(0.5, 0.5, 0.5), 0.72, 0.02, Color(0.95, 0.96, 0.98))
	var mat_curb := pixel_mat("res://assets/textures/plaster_wall.png", Vector3(0.6, 0.6, 0.6), 0.80, 0.0, Color(0.72, 0.74, 0.76))
	var mat_brick := pixel_mat("res://assets/textures/brick_wall.png", Vector3(0.45, 0.45, 0.45), 0.88, 0.0, Color(1.0, 0.96, 0.94))
	var mat_roof := pixel_mat("res://assets/textures/metal_dumpster.png", Vector3(0.5, 0.5, 0.5), 0.7, 0.2, Color(0.68, 0.72, 0.76))
	var mat_dash := pixel_mat("", Vector3.ONE, 0.85, 0.0, Color(0.76, 0.72, 0.52))
	var mat_pole := pixel_mat("", Vector3.ONE, 0.6, 0.3, Color(0.36, 0.38, 0.40))
	var mat_grate := pixel_mat("res://assets/textures/grate.png", Vector3.ONE, 0.45, 0.45)
	var mat_dumpster := pixel_mat("res://assets/textures/metal_dumpster.png", Vector3(0.8, 0.8, 0.8), 0.55, 0.3)

	# Avenida aberta com shader de asfalto molhado + pocas organicas reais
	add_static_box(world, Vector3(44.0, 0.4, 24.0), Vector3(0.0, -0.2, 2.0), mat_asphalt, true)
	add_static_box(world, Vector3(44.0, 0.22, 4.2), Vector3(0.0, 0.11, -4.2), mat_sidewalk, true)
	add_static_box(world, Vector3(44.0, 0.24, 0.22), Vector3(0.0, 0.12, -2.05), mat_curb, false)
	add_static_box(world, Vector3(44.0, 0.22, 3.6), Vector3(0.0, 0.11, 7.6), mat_sidewalk, true)
	add_static_box(world, Vector3(44.0, 0.24, 0.22), Vector3(0.0, 0.12, 5.75), mat_curb, false)
	# Rampas invisiveis no meio-fio para o personagem subir e descer da calcada sem travar
	add_curb_ramp(world, Vector3(0.0, 0.08, -1.92), 44.0, 0.48, 0.36)
	add_curb_ramp(world, Vector3(0.0, 0.08, 5.62), 44.0, 0.48, -0.36)

	# Faixa central tracejada desbotada + bueiros
	for dx in range(-18, 20, 4):
		add_static_box(world, Vector3(1.8, 0.015, 0.16), Vector3(float(dx), 0.01, 1.9), mat_dash, false)
	add_static_box(world, Vector3(1.1, 0.03, 0.7), Vector3(-6.2, 0.02, -1.6), mat_grate, false)
	add_static_box(world, Vector3(1.1, 0.03, 0.7), Vector3(7.4, 0.02, -1.6), mat_grate, false)

	# 1) FARMACIA (.glb texturizado + letreiro pixel art + brilho frio na vitrine)
	if not place_glb(world, "res://assets/models/building_farmacia.glb", Vector3(-8.8, 0.22, -9.2), 0.0, Vector3(8.0, 4.2, 6.0), "res://assets/textures/plaster_wall.png", Vector3(0.45, 0.45, 0.45)):
		add_static_box(world, Vector3(8.0, 4.2, 6.0), Vector3(-8.8, 2.1, -9.2), mat_brick, true)
	add_sign(world, "res://assets/textures/sign_farmacia.png", Vector2(4.4, 0.9), Vector3(-8.8, 3.65, -5.82), Color(0.55, 0.90, 1.0), 0.55)
	add_light(world, Vector3(-8.8, 2.5, -5.2), Color(0.45, 0.86, 1.0), 3.2, 9.5)

	# 2) MINI MERCADO (.glb texturizado + letreiro pixel art + luz quente na entrada)
	if not place_glb(world, "res://assets/models/building_mercado.glb", Vector3(0.8, 0.22, -9.4), 0.0, Vector3(9.0, 4.6, 6.2), "res://assets/textures/brick_wall.png", Vector3(0.45, 0.45, 0.45)):
		add_static_box(world, Vector3(9.0, 4.6, 6.2), Vector3(0.8, 2.3, -9.4), mat_brick, true)
	add_sign(world, "res://assets/textures/sign_mercado.png", Vector2(4.8, 0.95), Vector3(0.8, 3.85, -5.92), Color(1.0, 0.82, 0.48), 0.55)
	add_light(world, Vector3(0.8, 2.6, -5.3), Color(1.0, 0.78, 0.46), 3.4, 10.0)

	# 3) OFICINA MARCOS (.glb modelado no Blender + letreiro + luz interna)
	if not place_glb(world, "res://assets/models/building_oficina.glb", Vector3(10.6, 0.22, -9.4), 0.0, Vector3(8.5, 4.6, 6.2)):
		add_static_box(world, Vector3(8.5, 4.6, 6.2), Vector3(10.6, 2.3, -9.4), mat_brick, true)
		add_static_box(world, Vector3(8.8, 0.35, 6.5), Vector3(10.6, 4.75, -9.4), mat_roof, false)
	add_sign(world, "res://assets/textures/sign_oficina.png", Vector2(4.4, 0.88), Vector3(10.6, 4.10, -6.18), Color(1.0, 0.72, 0.36), 0.52)
	add_light(world, Vector3(10.6, 2.8, -5.4), Color(1.0, 0.74, 0.38), 2.8, 9.0)

	# Dois carros estacionados virados para a esquerda (igual a referencia), preservando a pintura/ferrugem do .glb
	if not place_glb(world, "res://assets/models/car_corsa.glb", Vector3(4.2, 0.0, -1.05), PI, Vector3(3.8, 1.4, 1.7), "", Vector3.ONE):
		add_car(world, Vector3(4.2, 0.0, -1.05), Color(0.70, 0.66, 0.56))
	if not place_glb(world, "res://assets/models/car_uno.glb", Vector3(10.2, 0.0, -1.05), PI, Vector3(3.7, 1.4, 1.6), "", Vector3.ONE):
		add_car(world, Vector3(10.2, 0.0, -1.05), Color(0.68, 0.68, 0.65))

	# Arvores Sibipiruna (.glb com textura de folhagem pixel art)
	for tpos in [Vector3(-4.2, 0.22, -3.2), Vector3(6.6, 0.22, -3.2), Vector3(11.5, 0.22, 8.2)]:
		if not place_glb(world, "res://assets/models/tree_sibipiruna.glb", tpos, tpos.x * 0.4, Vector3(0.6, 3.0, 0.6), "res://assets/textures/foliage_pixel.png", Vector3(0.9, 0.9, 0.9)):
			add_tree_3d(world, tpos)

	# Postes urbanos (.glb) com luz quente de sodio (luminaria virada para a rua em +Z) + fios aereos
	var pole_xs := [-13.0, -3.2, 8.2]
	for lx in pole_xs:
		if not place_glb(world, "res://assets/models/street_lamp.glb", Vector3(lx, 0.22, -2.5), -PI * 0.5, Vector3(0.35, 4.8, 0.35), "res://assets/textures/plaster_wall.png", Vector3(0.8, 0.8, 0.8)):
			add_static_box(world, Vector3(0.18, 4.8, 0.18), Vector3(lx, 2.5, -2.5), mat_pole, true)
			add_static_box(world, Vector3(0.14, 0.14, 1.1), Vector3(lx, 4.85, -2.0), mat_pole, false)
			add_static_box(world, Vector3(0.38, 0.18, 0.55), Vector3(lx, 4.78, -1.55), emissive_mat(Color(1.0, 0.80, 0.42), 3.6), false)
		add_light(world, Vector3(lx, 4.6, -1.2), Color(1.0, 0.72, 0.36), 8.5, 16.0)
	var mat_wire := pixel_mat("", Vector3.ONE, 0.9, 0.0, Color(0.05, 0.06, 0.07))
	for i in range(pole_xs.size() - 1):
		for wz in [-2.85, -2.5, -2.15]:
			add_wire_span(world, Vector3(pole_xs[i], 4.65, wz), Vector3(pole_xs[i + 1], 4.65, wz), 0.42, mat_wire)

	# Cacamba, banco de praca e micro-props urbanos (Luna)
	if not place_glb(world, "res://assets/models/dumpster.glb", Vector3(-13.8, 0.22, -4.6), 0.0, Vector3(1.6, 1.3, 1.1), "res://assets/textures/metal_dumpster.png", Vector3(0.9, 0.9, 0.9)):
		add_static_box(world, Vector3(1.5, 1.2, 1.0), Vector3(-13.8, 0.82, -4.6), mat_dumpster, true)
	place_glb(world, "res://assets/models/park_bench.glb", Vector3(-1.8, 0.22, 7.2), PI, Vector3(1.8, 0.8, 0.7), "res://assets/textures/metal_grime.png", Vector3(1.0, 1.0, 1.0))
	place_glb(world, "res://assets/models/trash_bags.glb", Vector3(-12.2, 0.22, -5.2), 0.4, Vector3(0.8, 0.5, 0.6))
	place_glb(world, "res://assets/models/trash_bags.glb", Vector3(5.8, 0.22, -5.5), -0.8, Vector3(0.8, 0.5, 0.6))
	place_glb(world, "res://assets/models/ac_unit.glb", Vector3(-5.8, 3.1, -6.15), 0.0)
	place_glb(world, "res://assets/models/ac_unit.glb", Vector3(4.2, 3.2, -6.22), 0.0)
	place_glb(world, "res://assets/models/street_sign_bent.glb", Vector3(-10.8, 0.22, -2.3), 0.2, Vector3(0.25, 2.2, 0.25))
	for wpos in [Vector3(-6.4, 0.22, -5.8), Vector3(-2.6, 0.22, -2.3), Vector3(3.4, 0.22, -5.8), Vector3(7.2, 0.22, -2.3), Vector3(-4.8, 0.22, 6.2)]:
		place_glb(world, "res://assets/models/weed_tuft.glb", wpos, wpos.x * 1.1)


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


func add_tree_3d(parent: Node3D, pos: Vector3) -> void:
	var m_trunk := pixel_mat("", Vector3.ONE, 0.92, 0.0, Color(0.32, 0.24, 0.18))
	var m_leaf1 := pixel_mat("", Vector3.ONE, 0.88, 0.0, Color(0.22, 0.36, 0.20))
	var m_leaf2 := pixel_mat("", Vector3.ONE, 0.88, 0.0, Color(0.30, 0.44, 0.24))
	add_static_box(parent, Vector3(0.38, 2.4, 0.38), pos + Vector3(0.0, 1.2, 0.0), m_trunk, true)
	add_static_box(parent, Vector3(2.4, 1.5, 2.2), pos + Vector3(0.0, 3.0, 0.0), m_leaf1, false)
	add_static_box(parent, Vector3(1.8, 1.2, 1.8), pos + Vector3(-0.5, 3.6, -0.3), m_leaf2, false)
	add_static_box(parent, Vector3(1.6, 1.1, 1.6), pos + Vector3(0.6, 3.3, 0.4), m_leaf1, false)


func add_light(parent: Node3D, pos: Vector3, col: Color, energy: float, rng: float) -> void:
	var l := OmniLight3D.new()
	l.position = pos
	l.light_color = col
	l.light_energy = energy
	l.omni_range = rng
	l.omni_attenuation = 1.25
	parent.add_child(l)


func build_rain(world: Node3D) -> void:
	var drop_mesh := BoxMesh.new()
	drop_mesh.size = Vector3(0.015, 0.42, 0.015)
	var drop_mat := emissive_mat(Color(0.68, 0.80, 0.92), 0.55)
	for i in range(85):
		var mi := MeshInstance3D.new()
		mi.mesh = drop_mesh
		mi.material_override = drop_mat
		mi.position = Vector3(rain_rng.randf_range(-16.0, 16.0), rain_rng.randf_range(0.5, 8.0), rain_rng.randf_range(-10.0, 10.0))
		world.add_child(mi)
		rain_drops.append(mi)


func build_hud() -> void:
	var bg := ColorRect.new()
	bg.color = Color(0.04, 0.05, 0.07, 0.72)
	bg.position = Vector2(14, 14)
	bg.size = Vector2(610, 56)
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)

	info_label = Label.new()
	info_label.position = Vector2(24, 20)
	info_label.add_theme_font_size_override("font_size", 14)
	info_label.text = "CITY HELL 3D PIXEL (640x360 | Shader: ON | C alterna Isometrica / 3a Pessoa)\nWASD mover | Botao Direito + Mouse gira camera | Scroll zoom | F lanterna | 1/2/3 res | P shader"
	add_child(info_label)


func _process(delta: float) -> void:
	for d in rain_drops:
		d.position.y -= 13.0 * delta
		if d.position.y < 0.0:
			d.position.y = rain_rng.randf_range(6.5, 9.5)
			d.position.x = player.position.x + rain_rng.randf_range(-12.0, 12.0)
			d.position.z = player.position.z + rain_rng.randf_range(-10.0, 10.0)


func _unhandled_key_input(event: InputEvent) -> void:
	if not (event is InputEventKey and event.pressed and not event.echo):
		return
	var changed := false
	if event.keycode == KEY_1:
		vpc.stretch_shrink = 4
		changed = true
	elif event.keycode == KEY_2:
		vpc.stretch_shrink = 3
		changed = true
	elif event.keycode == KEY_3:
		vpc.stretch_shrink = 2
		changed = true
	elif event.keycode == KEY_P:
		pixel_fx_on = not pixel_fx_on
		post_mat.set_shader_parameter("pixel_fx_enabled", pixel_fx_on)
		if player != null and player.outline_mat != null:
			player.outline_mat.set_shader_parameter("enabled", pixel_fx_on)
		changed = true
	if changed:
		var res := "%dx%d" % [1280 / vpc.stretch_shrink, 720 / vpc.stretch_shrink]
		var fx := "ON" if pixel_fx_on else "OFF"
		info_label.text = "CITY HELL 3D PIXEL (%s | Shader: %s | C alterna Isometrica / 3a Pessoa)\nWASD mover | Q/E ou Mouse gira camera | F lanterna | 1/2/3 resolucao | P shader" % [res, fx]

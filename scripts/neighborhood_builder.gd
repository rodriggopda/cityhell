class_name NeighborhoodBuilder
extends Node3D

# Malha de 10 ruas (5 Leste-Oeste + 5 Norte-Sul) mantendo a Av. Central (Z=1.9) na posicao original
const ROAD_ZS := [-70.1, -34.1, 1.9, 37.9, 73.9]
const ROAD_XS := [-72.5, -32.5, 23.5, 63.5, 103.5]
const ROAD_W := 8.0
const ROAD_HALF := 4.0

const EW_NAMES := [
	"Av. Norte",
	"Rua das Palmeiras",
	"Av. Central",
	"Rua da Matriz",
	"Av. Sul",
]
const NS_NAMES := [
	"Av. Oeste",
	"Rua da Delegacia",
	"Rua da Oficina",
	"Rua do Comércio",
	"Av. Leste",
]

# Bloco da Praca Central (diretamente ao sul da Av. Central, cercado por predios dos 4 lados)
const PLAZA_MIN := Vector2(-28.5, 5.9)
const PLAZA_MAX := Vector2(19.5, 33.9)
const PLAZA_CENTER := Vector3(-4.5, 0.22, 19.9)

# Limites externos caminhaveis do bairro (calcada externa alem das avenidas perimetrais)
const WORLD_MIN_X := -79.5
const WORLD_MAX_X := 110.5
const WORLD_MIN_Z := -77.1
const WORLD_MAX_Z := 80.9

const HIBIT_SHADER := preload("res://shaders/hibit_toon.gdshader")
const SODIUM := Color(1.0, 0.66, 0.28)

var demo: Node
var world: Node3D
var day_cycle: DayNightCycle
var mat_cache := {}
var mesh_cache := {}
var scene_cache := {}
var rng := RandomNumberGenerator.new()

var mat_asphalt: ShaderMaterial
var mat_sidewalk: ShaderMaterial
var mat_curb: ShaderMaterial
var mat_dash: ShaderMaterial
var mat_crosswalk: ShaderMaterial
var mat_grate: ShaderMaterial
var mat_grass: ShaderMaterial
var mat_plaza_stone: ShaderMaterial
var mat_concrete_dark: ShaderMaterial
var mat_rail: ShaderMaterial
var mat_glass_lit: ShaderMaterial
var mat_glass_dark: ShaderMaterial
var mat_roof_tile: ShaderMaterial
var mat_roof_zinc: ShaderMaterial
var mat_water_tank: ShaderMaterial
var mat_sign_blue: ShaderMaterial


func build(owner_demo: Node, target_world: Node3D, cycle: DayNightCycle) -> void:
	demo = owner_demo
	world = target_world
	day_cycle = cycle
	rng.seed = 19950714

	init_shared_materials()
	build_ground_and_roads()
	build_sidewalks_and_ramps()
	build_central_plaza()
	build_neighborhood_blocks()
	build_perimeter_ring()
	build_street_lights_and_props()
	build_urban_detail()
	build_sidewalk_decay_details()
	build_skyline_360()


func get_area_name(pos: Vector3) -> String:
	if pos.x >= PLAZA_MIN.x and pos.x <= PLAZA_MAX.x and pos.z >= PLAZA_MIN.y and pos.z <= PLAZA_MAX.y:
		return "Praça da Matriz"
	var best_z_dist := 999.0
	var best_z_idx := -1
	for i in range(ROAD_ZS.size()):
		var d := absf(pos.z - ROAD_ZS[i])
		if d < best_z_dist:
			best_z_dist = d
			best_z_idx = i
	var best_x_dist := 999.0
	var best_x_idx := -1
	for i in range(ROAD_XS.size()):
		var d := absf(pos.x - ROAD_XS[i])
		if d < best_x_dist:
			best_x_dist = d
			best_x_idx = i
	if best_z_dist <= 7.5 and best_z_dist <= best_x_dist:
		return EW_NAMES[best_z_idx]
	if best_x_dist <= 7.5:
		return NS_NAMES[best_x_idx]
	return EW_NAMES[best_z_idx] if best_z_dist <= best_x_dist else NS_NAMES[best_x_idx]


func mat_tex(new_path: String, fallback_path: String) -> String:
	return new_path if ResourceLoader.exists(new_path) else fallback_path


func init_shared_materials() -> void:
	mat_asphalt = ShaderMaterial.new()
	mat_asphalt.shader = load("res://shaders/wet_asphalt.gdshader")
	mat_asphalt.set_shader_parameter("albedo_tex", load(mat_tex("res://assets/textures/materials/asfalto.png", "res://assets/textures/asphalt_wet.png")))
	mat_asphalt.set_shader_parameter("water_tex", load("res://assets/textures/puddle_water.png"))
	mat_asphalt.set_shader_parameter("macro_tex", load("res://assets/textures/asfalto_macro.png"))

	# Densidade uniforme de 64 px/m (texturas 128x128 com uv_scale 0.5, 64x64 com 1.0, 32x32 com 2.0) e filter_nearest_mipmap
	mat_sidewalk = get_mat(mat_tex("res://assets/textures/materials/calcada.png", "res://assets/textures/sidewalk.png"), Color(0.56, 0.60, 0.66), Vector3(0.5, 0.5, 0.5), 0.88).duplicate()
	mat_sidewalk.shader = load("res://shaders/dirty_sidewalk.gdshader")
	mat_sidewalk.set_shader_parameter("macro_tex", load("res://assets/textures/calcada_macro.png"))
	mat_sidewalk.set_shader_parameter("macro_scale", 0.03125)
	mat_curb = get_mat(mat_tex("res://assets/textures/materials/meio_fio.png", "res://assets/textures/plaster_wall.png"), Color(0.46, 0.50, 0.56), Vector3(0.5, 0.5, 0.5), 0.84)
	mat_dash = get_mat("", Color(0.60, 0.56, 0.42), Vector3.ONE, 0.85)
	mat_crosswalk = get_mat("", Color(0.62, 0.65, 0.68), Vector3.ONE, 0.84)
	mat_grate = get_mat("res://assets/textures/grate.png", Color.WHITE, Vector3(2.0, 2.0, 2.0), 0.52)
	mat_grass = get_mat(mat_tex("res://assets/textures/materials/vegetacao.png", "res://assets/textures/foliage_pixel.png"), Color(0.28, 0.40, 0.25), Vector3(1.0, 1.0, 1.0), 0.92)
	mat_plaza_stone = get_mat(mat_tex("res://assets/textures/materials/calcada.png", "res://assets/textures/sidewalk.png"), Color(0.52, 0.54, 0.56), Vector3(0.5, 0.5, 0.5), 0.80)
	mat_concrete_dark = get_mat(mat_tex("res://assets/textures/materials/reboco_pintado.png", "res://assets/textures/plaster_wall.png"), Color(0.40, 0.42, 0.46), Vector3(0.5, 0.5, 0.5), 0.86)
	mat_rail = get_mat("", Color(0.14, 0.16, 0.19), Vector3.ONE, 0.55)
	mat_glass_lit = get_mat("", Color(0.95, 0.82, 0.52), Vector3.ONE, 0.35, Color(1.0, 0.78, 0.42), 0.85)
	mat_glass_dark = get_mat("", Color(0.12, 0.18, 0.26), Vector3.ONE, 0.22, Color(0.12, 0.24, 0.38), 0.14)
	mat_roof_tile = get_mat(mat_tex("res://assets/textures/materials/tijolo.png", "res://assets/textures/brick_wall.png"), Color(0.52, 0.25, 0.18), Vector3(0.5, 0.5, 0.5), 0.88)
	mat_roof_zinc = get_mat(mat_tex("res://assets/textures/materials/metal_pintado.png", "res://assets/textures/metal_dumpster.png"), Color(0.50, 0.54, 0.58), Vector3(0.5, 0.5, 0.5), 0.72)
	mat_water_tank = get_mat("", Color(0.18, 0.44, 0.72), Vector3.ONE, 0.62)
	mat_sign_blue = get_mat("", Color(0.12, 0.26, 0.52), Vector3.ONE, 0.55, Color(0.15, 0.34, 0.68), 0.22)


func get_mat(tex_path: String, tint: Color, uv_scale: Vector3 = Vector3(0.5, 0.5, 0.5), rough: float = 0.85, emit_col: Color = Color.BLACK, emit_energy: float = 0.0) -> ShaderMaterial:
	var key := "%s|%.2f,%.2f,%.2f|%.2f,%.2f|%.2f|%.2f" % [tex_path, tint.r, tint.g, tint.b, uv_scale.x, uv_scale.y, rough, emit_energy]
	if mat_cache.has(key):
		return mat_cache[key]
	var tex: Texture2D = load(tex_path) if (tex_path != "" and ResourceLoader.exists(tex_path)) else null
	var m := ShaderMaterial.new()
	m.shader = HIBIT_SHADER
	m.set_shader_parameter("has_albedo_tex", tex != null)
	if tex != null:
		m.set_shader_parameter("albedo_tex", tex)
	m.set_shader_parameter("albedo_color", tint)
	m.set_shader_parameter("use_triplanar", true)
	m.set_shader_parameter("uv_scale", uv_scale)
	m.set_shader_parameter("emission_color", emit_col)
	m.set_shader_parameter("emission_energy", emit_energy)
	m.set_shader_parameter("roughness_val", rough)
	m.set_shader_parameter("color_posterize", 12.0)
	mat_cache[key] = m
	return m


func get_box_mesh(size: Vector3) -> BoxMesh:
	var key := "%.2f,%.2f,%.2f" % [size.x, size.y, size.z]
	if mesh_cache.has(key):
		return mesh_cache[key]
	var bm := BoxMesh.new()
	bm.size = size
	mesh_cache[key] = bm
	return bm


func add_box(parent: Node3D, size: Vector3, pos: Vector3, mat: Material, with_col: bool = false, rot_y: float = 0.0) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = get_box_mesh(size)
	mi.material_override = mat
	mi.position = pos
	mi.rotation.y = rot_y
	parent.add_child(mi)
	if with_col:
		add_col(parent, size, pos, rot_y)
	return mi


func add_col(parent: Node3D, size: Vector3, pos: Vector3, rot_y: float = 0.0) -> StaticBody3D:
	var body := StaticBody3D.new()
	body.position = pos
	body.rotation.y = rot_y
	var col := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	col.shape = shape
	body.add_child(col)
	parent.add_child(body)
	return body


func add_curb_ramp_z(parent: Node3D, cx: float, edge_z: float, length_x: float, outward_dir: float) -> void:
	# Rampa continua ligando asfalto (y=0 em edge_z + 0.42*dir) ao topo da calcada (y=0.22 em edge_z - 0.16*dir)
	var rise := 0.22
	var run := 0.58
	var angle := atan2(rise, run)
	var slope_len := sqrt(rise * rise + run * run)
	var half_h := 0.09
	var mid_z := edge_z + outward_dir * 0.13
	var center_y := rise * 0.5 - half_h * cos(angle)
	var center_z := mid_z - outward_dir * half_h * sin(angle)
	var body := StaticBody3D.new()
	body.position = Vector3(cx, center_y, center_z)
	body.rotation.x = angle * outward_dir
	var col := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(length_x, half_h * 2.0, slope_len)
	col.shape = shape
	body.add_child(col)
	parent.add_child(body)


func add_curb_ramp_x(parent: Node3D, edge_x: float, cz: float, length_z: float, outward_dir: float) -> void:
	# Rampa continua ligando asfalto (y=0 em edge_x + 0.42*dir) ao topo da calcada (y=0.22 em edge_x - 0.16*dir)
	var rise := 0.22
	var run := 0.58
	var angle := atan2(rise, run)
	var slope_len := sqrt(rise * rise + run * run)
	var half_h := 0.09
	var mid_x := edge_x + outward_dir * 0.13
	var center_y := rise * 0.5 - half_h * cos(angle)
	var center_x := mid_x - outward_dir * half_h * sin(angle)
	var body := StaticBody3D.new()
	body.position = Vector3(center_x, center_y, cz)
	body.rotation.z = -angle * outward_dir
	var col := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(slope_len, half_h * 2.0, length_z)
	col.shape = shape
	body.add_child(col)
	parent.add_child(body)


func add_ramp_z(parent: Node3D, pos: Vector3, length_z: float, depth_x: float, tilt_rad: float) -> void:
	var body := StaticBody3D.new()
	body.position = pos
	body.rotation.z = tilt_rad
	var col := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(depth_x, 0.14, length_z)
	col.shape = shape
	body.add_child(col)
	parent.add_child(body)


func load_cached_scene(path: String) -> PackedScene:
	if scene_cache.has(path):
		return scene_cache[path]
	if not ResourceLoader.exists(path):
		scene_cache[path] = null
		return null
	var sc: PackedScene = load(path)
	scene_cache[path] = sc
	return sc


func place_glb(parent: Node3D, path: String, pos: Vector3, rot_y: float = 0.0, col_size: Vector3 = Vector3.ZERO, tex_fallback: String = "", uv_scale: Vector3 = Vector3(0.6, 0.6, 0.6), tint: Color = Color.WHITE) -> Node3D:
	var sc := load_cached_scene(path)
	if sc == null:
		return null
	var inst := sc.instantiate() as Node3D
	inst.position = pos
	inst.rotation.y = rot_y
	if path.contains("tree_sibipiruna"):
		inst.scale = Vector3.ONE * demo.TREE_SCALE
		tint = tint * demo.TREE_TINT
	demo.dress_glb_materials(inst, tex_fallback, uv_scale, tint)
	parent.add_child(inst)
	if col_size != Vector3.ZERO:
		add_col(parent, col_size, pos + Vector3(0.0, col_size.y * 0.5, 0.0), rot_y)
	return inst


func add_faded_light(parent: Node3D, pos: Vector3, col: Color, energy: float, rng_m: float, kind: String = "lamp") -> void:
	var l := OmniLight3D.new()
	l.position = pos
	l.light_color = col
	l.light_energy = energy
	l.omni_range = rng_m
	l.omni_attenuation = 1.25
	l.distance_fade_enabled = true
	l.distance_fade_begin = 24.0
	l.distance_fade_length = 12.0
	parent.add_child(l)
	if day_cycle != null:
		if kind == "shop":
			day_cycle.register_shop_light(l, energy)
		else:
			day_cycle.register_lamp_light(l, energy)


func build_ground_and_roads() -> void:
	# Base continua de asfalto molhado cobrindo toda a malha de 10 ruas + margem externa
	var ground_size := Vector3(236.0, 0.4, 204.0)
	var ground_center := Vector3(15.5, -0.2, 1.9)
	add_box(world, ground_size, ground_center, mat_asphalt, true)

	# Faixas tracejadas nas 5 ruas Leste-Oeste (pulando cruzamentos)
	for rz in ROAD_ZS:
		for col_i in range(ROAD_XS.size() - 1):
			var x0: float = ROAD_XS[col_i] + ROAD_HALF + 2.4
			var x1: float = ROAD_XS[col_i + 1] - ROAD_HALF - 2.4
			var x := x0
			while x < x1:
				add_box(world, Vector3(1.8, 0.015, 0.16), Vector3(x, 0.01, rz), mat_dash, false)
				x += 4.2

	# Faixas tracejadas nas 5 ruas Norte-Sul (pulando cruzamentos)
	for rx in ROAD_XS:
		for row_i in range(ROAD_ZS.size() - 1):
			var z0: float = ROAD_ZS[row_i] + ROAD_HALF + 2.4
			var z1: float = ROAD_ZS[row_i + 1] - ROAD_HALF - 2.4
			var z := z0
			while z < z1:
				add_box(world, Vector3(0.16, 0.015, 1.8), Vector3(rx, 0.01, z), mat_dash, false)
				z += 4.2

	# Faixas de pedestre nos cruzamentos principais (Av. Central, Rua da Matriz e cruzamentos da praca)
	for rz in [ROAD_ZS[1], ROAD_ZS[2], ROAD_ZS[3]]:
		for rx in [ROAD_XS[1], ROAD_XS[2], ROAD_XS[3]]:
			for s in range(-2, 3):
				var off := float(s) * 1.15
				add_box(world, Vector3(0.45, 0.016, 2.2), Vector3(rx + off, 0.011, rz - 5.1), mat_crosswalk, false)
				add_box(world, Vector3(0.45, 0.016, 2.2), Vector3(rx + off, 0.011, rz + 5.1), mat_crosswalk, false)
				add_box(world, Vector3(2.2, 0.016, 0.45), Vector3(rx - 5.1, 0.011, rz + off), mat_crosswalk, false)
				add_box(world, Vector3(2.2, 0.016, 0.45), Vector3(rx + 5.1, 0.011, rz + off), mat_crosswalk, false)

	# Bueiros ao longo da Av. Central e praca
	for bx in [-46.0, -6.2, 7.4, 42.0, 82.0]:
		add_box(world, Vector3(1.1, 0.03, 0.7), Vector3(bx, 0.02, -1.6), mat_grate, false)
		add_box(world, Vector3(1.1, 0.03, 0.7), Vector3(bx, 0.02, 5.4), mat_grate, false)


func build_sidewalk_block(min_x: float, max_x: float, min_z: float, max_z: float, ramp_mask: int = 15) -> void:
	# ramp_mask bits: 1=Norte(min_z), 2=Sul(max_z), 4=Oeste(min_x), 8=Leste(max_x)
	var w := max_x - min_x
	var d := max_z - min_z
	var cx := (min_x + max_x) * 0.5
	var cz := (min_z + max_z) * 0.5
	# Malha visual cobre toda a calcada; colisor plano recua 0.16m nas bordas com rampa para a capsula subir sem degrau
	add_box(world, Vector3(w, 0.22, d), Vector3(cx, 0.11, cz), mat_sidewalk, false)
	var in_n := 0.16 if (ramp_mask & 1) != 0 else 0.0
	var in_s := 0.16 if (ramp_mask & 2) != 0 else 0.0
	var in_w := 0.16 if (ramp_mask & 4) != 0 else 0.0
	var in_e := 0.16 if (ramp_mask & 8) != 0 else 0.0
	var c_min_x := min_x + in_w
	var c_max_x := max_x - in_e
	var c_min_z := min_z + in_n
	var c_max_z := max_z - in_s
	add_col(world, Vector3(c_max_x - c_min_x, 0.22, c_max_z - c_min_z), Vector3((c_min_x + c_max_x) * 0.5, 0.11, (c_min_z + c_max_z) * 0.5))

	# Meios-fios visuais nivelados em 0.22m nas 4 bordas
	add_box(world, Vector3(w, 0.22, 0.22), Vector3(cx, 0.11, min_z + 0.11), mat_curb, false)
	add_box(world, Vector3(w, 0.22, 0.22), Vector3(cx, 0.11, max_z - 0.11), mat_curb, false)
	add_box(world, Vector3(0.22, 0.22, d), Vector3(min_x + 0.11, 0.11, cz), mat_curb, false)
	add_box(world, Vector3(0.22, 0.22, d), Vector3(max_x - 0.11, 0.11, cz), mat_curb, false)

	# Rampas sobrepostas nas esquinas (+0.76m no comprimento) para subir liso ate na diagonal
	if (ramp_mask & 2) != 0:
		add_curb_ramp_z(world, cx, max_z, w + 0.76, 1.0)
	if (ramp_mask & 1) != 0:
		add_curb_ramp_z(world, cx, min_z, w + 0.76, -1.0)
	if (ramp_mask & 8) != 0:
		add_curb_ramp_x(world, max_x, cz, d + 0.76, 1.0)
	if (ramp_mask & 4) != 0:
		add_curb_ramp_x(world, min_x, cz, d + 0.76, -1.0)


func build_sidewalks_and_ramps() -> void:
	# 16 quarteiroes internos (4x4), todos com rampas suaves nos 4 lados e esquinas
	for row_i in range(ROAD_ZS.size() - 1):
		var min_z: float = ROAD_ZS[row_i] + ROAD_HALF
		var max_z: float = ROAD_ZS[row_i + 1] - ROAD_HALF
		for col_i in range(ROAD_XS.size() - 1):
			var min_x: float = ROAD_XS[col_i] + ROAD_HALF
			var max_x: float = ROAD_XS[col_i + 1] - ROAD_HALF
			build_sidewalk_block(min_x, max_x, min_z, max_z, 15)

	# Calcadas externas perimetrais (com rampa na face voltada para cada avenida da borda)
	var span_min_x: float = ROAD_XS[0] - ROAD_HALF - 16.0
	var span_max_x: float = ROAD_XS[4] + ROAD_HALF + 16.0
	var span_min_z: float = ROAD_ZS[0] - ROAD_HALF - 16.0
	var span_max_z: float = ROAD_ZS[4] + ROAD_HALF + 16.0
	# Norte (rampa na borda Sul = bit 2)
	build_sidewalk_block(span_min_x, span_max_x, span_min_z, ROAD_ZS[0] - ROAD_HALF, 2)
	# Sul (rampa na borda Norte = bit 1)
	build_sidewalk_block(span_min_x, span_max_x, ROAD_ZS[4] + ROAD_HALF, span_max_z, 1)
	# Oeste (rampa na borda Leste = bit 8)
	build_sidewalk_block(span_min_x, ROAD_XS[0] - ROAD_HALF, ROAD_ZS[0] - ROAD_HALF, ROAD_ZS[4] + ROAD_HALF, 8)
	# Leste (rampa na borda Oeste = bit 4)
	build_sidewalk_block(ROAD_XS[4] + ROAD_HALF, span_max_x, ROAD_ZS[0] - ROAD_HALF, ROAD_ZS[4] + ROAD_HALF, 4)

	# Limites invisiveis de perimetro para o jogador nunca cair no vazio
	add_col(world, Vector3(240.0, 8.0, 1.0), Vector3(15.5, 4.0, WORLD_MIN_Z - 0.5))
	add_col(world, Vector3(240.0, 8.0, 1.0), Vector3(15.5, 4.0, WORLD_MAX_Z + 0.5))
	add_col(world, Vector3(1.0, 8.0, 200.0), Vector3(WORLD_MIN_X - 0.5, 4.0, 1.9))
	add_col(world, Vector3(1.0, 8.0, 200.0), Vector3(WORLD_MAX_X + 0.5, 4.0, 1.9))


func build_central_plaza() -> void:
	var c := PLAZA_CENTER
	var fy := c.y

	# Calcadao central de pedra portuguesa + caminhos em cruz (N-S e L-O)
	add_box(world, Vector3(14.5, 0.04, 14.5), Vector3(c.x, fy + 0.02, c.z), mat_plaza_stone, false)
	add_box(world, Vector3(5.4, 0.04, 27.6), Vector3(c.x, fy + 0.02, c.z), mat_plaza_stone, false)
	add_box(world, Vector3(47.6, 0.04, 5.2), Vector3(c.x, fy + 0.02, c.z), mat_plaza_stone, false)

	# 4 canteiros gramados nos quadrantes da praca com mureta baixa de concreto
	var quad_offsets := [
		Vector2(-13.8, -7.2),
		Vector2(13.8, -7.2),
		Vector2(-13.8, 7.2),
		Vector2(13.8, 7.2),
	]
	for q in quad_offsets:
		var qpos := Vector3(c.x + q.x, fy, c.z + q.y)
		var qw := 15.2
		var qd := 7.6
		add_box(world, Vector3(qw, 0.16, qd), qpos + Vector3(0.0, 0.08, 0.0), mat_grass, false)
		# Mureta baixa contornando o canteiro
		add_box(world, Vector3(qw + 0.24, 0.24, 0.22), qpos + Vector3(0.0, 0.12, -qd * 0.5), mat_curb, false)
		add_box(world, Vector3(qw + 0.24, 0.24, 0.22), qpos + Vector3(0.0, 0.12, qd * 0.5), mat_curb, false)
		add_box(world, Vector3(0.22, 0.24, qd), qpos + Vector3(-qw * 0.5, 0.12, 0.0), mat_curb, false)
		add_box(world, Vector3(0.22, 0.24, qd), qpos + Vector3(qw * 0.5, 0.12, 0.0), mat_curb, false)

	# Chafariz central no coracao da Praca da Matriz
	add_box(world, Vector3(4.2, 0.14, 4.2), Vector3(c.x, fy + 0.07, c.z), mat_curb, false)
	place_glb(world, "res://assets/models/plaza_fountain.glb", Vector3(c.x, fy + 0.14, c.z), 0.0, Vector3(2.3, 1.9, 2.3), mat_tex("res://assets/textures/materials/reboco_pintado.png", "res://assets/textures/plaster_wall.png"), Vector3(0.85, 0.85, 0.85))
	add_faded_light(world, Vector3(c.x, fy + 2.8, c.z), Color(0.55, 0.82, 1.0), 4.2, 14.0, "lamp")

	# Coreto brasileiro no lado leste da praca (usa plaza_coreto.glb quando Luna exportar; fallback escalavel pronto!)
	var coreto_pos := Vector3(c.x + 13.5, fy, c.z)
	if place_glb(world, "res://assets/models/plaza_coreto.glb", coreto_pos, -PI * 0.5, Vector3.ZERO) != null:
		add_col(world, Vector3(4.2, 0.85, 4.2), coreto_pos + Vector3(0.0, 0.425, 0.0))
		add_ramp_z(world, coreto_pos + Vector3(-2.85, 0.40, 0.0), 1.85, 1.95, 0.48)
	else:
		build_fallback_coreto(coreto_pos)
	add_faded_light(world, coreto_pos + Vector3(0.0, 3.2, 0.0), Color(1.0, 0.78, 0.42), 5.2, 13.0, "lamp")

	# Banca de jornal anos 90 na esquina noroeste da praca (voltada para Av. Central)
	var banca_pos := Vector3(c.x - 16.5, fy, c.z - 9.2)
	if place_glb(world, "res://assets/models/plaza_banca.glb", banca_pos, PI, Vector3(3.2, 2.5, 2.2)) == null:
		build_fallback_banca(banca_pos, PI)
	add_faded_light(world, banca_pos + Vector3(0.0, 2.2, -1.6), Color(1.0, 0.84, 0.50), 3.4, 9.0, "shop")

	# Arvores Sibipiruna (variacoes small, tall, wide) nos 4 canteiros
	var tree_specs := [
		[Vector3(c.x - 18.5, fy, c.z - 7.0), "res://assets/models/tree_sibipiruna_tall.glb"],
		[Vector3(c.x - 9.5, fy, c.z - 7.5), "res://assets/models/tree_sibipiruna_wide.glb"],
		[Vector3(c.x + 9.5, fy, c.z - 7.5), "res://assets/models/tree_sibipiruna.glb"],
		[Vector3(c.x + 18.5, fy, c.z - 6.8), "res://assets/models/tree_sibipiruna_small.glb"],
		[Vector3(c.x - 18.5, fy, c.z + 7.2), "res://assets/models/tree_sibipiruna_wide.glb"],
		[Vector3(c.x - 9.5, fy, c.z + 7.5), "res://assets/models/tree_sibipiruna_small.glb"],
		[Vector3(c.x + 9.5, fy, c.z + 7.5), "res://assets/models/tree_sibipiruna_tall.glb"],
		[Vector3(c.x + 18.5, fy, c.z + 7.0), "res://assets/models/tree_sibipiruna.glb"],
	]
	var plaza_lamps: Array = [Vector3(c.x - 7.6, 0, c.z - 7.6), Vector3(c.x + 7.6, 0, c.z - 7.6), Vector3(c.x - 7.6, 0, c.z + 7.6), Vector3(c.x + 7.6, 0, c.z + 7.6)]
	for ts in tree_specs:
		var tpos: Vector3 = clear_tree_spot(ts[0], plaza_lamps)
		var tpath: String = ts[1]
		if place_glb(world, tpath, tpos, tpos.x * 0.35 + tpos.z * 0.2, Vector3(0.6, 3.0, 0.6), mat_tex("res://assets/textures/materials/vegetacao.png", "res://assets/textures/foliage_pixel.png"), Vector3(0.9, 0.9, 0.9)) == null:
			demo.add_tree_3d(world, tpos)

	# Bancos e lixeiras interativos/quebraveis ao redor do calcadao da praca
	var bench_specs := [
		[Vector3(c.x - 5.2, fy, c.z - 4.2), 0.0],
		[Vector3(c.x + 5.2, fy, c.z - 4.2), 0.0],
		[Vector3(c.x - 5.2, fy, c.z + 4.2), PI],
		[Vector3(c.x + 5.2, fy, c.z + 4.2), PI],
		[Vector3(c.x - 12.5, fy, c.z - 2.6), 0.0],
		[Vector3(c.x - 12.5, fy, c.z + 2.6), PI],
	]
	for bs in bench_specs:
		var rb: RigidBody3D = demo.place_movable_glb(world, "res://assets/models/park_bench.glb", bs[0], bs[1], Vector3(1.75, 0.78, 0.68), 28.0, false, "Banco", mat_tex("res://assets/textures/materials/metal_pintado.png", "res://assets/textures/metal_grime.png"), Vector3(1.0, 1.0, 1.0), Color.WHITE, 6, Color(0.42, 0.30, 0.20))
		if rb != null:
			rb.sleeping = true

	var bin_positions := [
		Vector3(c.x - 3.6, fy, c.z - 12.2),
		Vector3(c.x + 3.6, fy, c.z + 12.2),
		Vector3(c.x - 15.0, fy, c.z + 2.4),
		Vector3(c.x + 7.2, fy, c.z - 2.4),
	]
	for bp in bin_positions:
		var bin_rb: RigidBody3D = demo.place_movable_glb(world, "res://assets/models/plaza_bin.glb", bp, 0.0, Vector3(0.62, 0.98, 0.58), 11.0, true, "Lixeira", mat_tex("res://assets/textures/materials/metal_pintado.png", "res://assets/textures/metal_grime.png"), Vector3(1.1, 1.1, 1.1), Color.WHITE, 3, Color(0.28, 0.32, 0.36))
		if bin_rb != null:
			bin_rb.sleeping = true

	# 4 postes quentes iluminando os cantos do calcadao da praca
	var lamp_offs := [
		Vector3(-7.6, 0.0, -7.6),
		Vector3(7.6, 0.0, -7.6),
		Vector3(-7.6, 0.0, 7.6),
		Vector3(7.6, 0.0, 7.6),
	]
	for lo in lamp_offs:
		var lp := Vector3(c.x + lo.x, fy, c.z + lo.z)
		var rot := atan2(-lo.x, -lo.z)
		place_glb(world, "res://assets/models/street_lamp.glb", lp, rot, Vector3(0.35, 4.8, 0.35), mat_tex("res://assets/textures/materials/reboco_pintado.png", "res://assets/textures/plaster_wall.png"), Vector3(0.8, 0.8, 0.8))
		add_faded_light(world, lp + Vector3(0.0, 4.5, 0.0), SODIUM, 7.4, 16.0, "lamp")


func build_fallback_coreto(pos: Vector3) -> void:
	var root := Node3D.new()
	root.position = pos
	world.add_child(root)
	# Base elevada + escadinha de acesso no lado -X (virada para o chafariz)
	add_box(root, Vector3(4.8, 0.84, 4.8), Vector3(0.0, 0.42, 0.0), mat_concrete_dark, true)
	add_box(root, Vector3(5.0, 0.10, 5.0), Vector3(0.0, 0.88, 0.0), mat_plaza_stone, false)
	for s in range(4):
		var sh := 0.21 * float(s + 1)
		add_box(root, Vector3(0.36, sh, 1.8), Vector3(-2.55 - float(3 - s) * 0.34, sh * 0.5, 0.0), mat_concrete_dark, false)
	add_ramp_z(root, Vector3(-3.05, 0.42, 0.0), 1.85, 1.55, 0.58)

	# 4 pilares + guarda-corpo deixando o vao da escada aberto
	for px in [-2.15, 2.15]:
		for pz in [-2.15, 2.15]:
			add_box(root, Vector3(0.18, 2.75, 0.18), Vector3(px, 2.25, pz), mat_rail, true)
	add_box(root, Vector3(4.4, 0.08, 0.08), Vector3(0.0, 1.72, -2.15), mat_rail, true)
	add_box(root, Vector3(4.4, 0.08, 0.08), Vector3(0.0, 1.72, 2.15), mat_rail, true)
	add_box(root, Vector3(0.08, 0.08, 4.4), Vector3(2.15, 1.72, 0.0), mat_rail, true)
	add_box(root, Vector3(0.08, 0.08, 1.3), Vector3(-2.15, 1.72, -1.55), mat_rail, true)
	add_box(root, Vector3(0.08, 0.08, 1.3), Vector3(-2.15, 1.72, 1.55), mat_rail, true)

	# Telhado piramidal em 2 degraus + lanterna central
	add_box(root, Vector3(5.4, 0.28, 5.4), Vector3(0.0, 3.68, 0.0), mat_roof_zinc, false)
	add_box(root, Vector3(3.4, 0.45, 3.4), Vector3(0.0, 4.02, 0.0), mat_roof_tile, false)
	add_box(root, Vector3(1.5, 0.38, 1.5), Vector3(0.0, 4.40, 0.0), mat_roof_tile, false)
	add_box(root, Vector3(0.32, 0.36, 0.32), Vector3(0.0, 3.35, 0.0), mat_glass_lit, false)


func build_fallback_banca(pos: Vector3, rot_y: float) -> void:
	var root := Node3D.new()
	root.position = pos
	root.rotation.y = rot_y
	world.add_child(root)
	var m_body := get_mat(mat_tex("res://assets/textures/materials/metal_pintado.png", "res://assets/textures/metal_grime.png"), Color(0.24, 0.38, 0.30), Vector3(0.8, 0.8, 0.8), 0.65)
	var m_awning := get_mat("", Color(0.74, 0.22, 0.18), Vector3.ONE, 0.80)
	add_box(root, Vector3(3.2, 2.35, 2.0), Vector3(0.0, 1.175, 0.0), m_body, true)
	add_box(root, Vector3(3.4, 0.20, 2.4), Vector3(0.0, 2.40, 0.15), mat_roof_zinc, false)
	add_box(root, Vector3(3.2, 0.16, 0.95), Vector3(0.0, 2.15, 1.32), m_awning, false)
	add_box(root, Vector3(2.6, 0.85, 0.08), Vector3(0.0, 1.42, 1.02), mat_glass_lit, false)
	# Revistas coloridas na frente
	var mag_cols := [Color(0.86, 0.24, 0.22), Color(0.22, 0.56, 0.84), Color(0.90, 0.72, 0.20), Color(0.28, 0.68, 0.38)]
	for i in range(4):
		add_box(root, Vector3(0.45, 0.52, 0.08), Vector3(-0.95 + float(i) * 0.62, 0.62, 1.04), get_mat("", mag_cols[i]), false)


func build_neighborhood_blocks() -> void:
	# Paletas realistas anos 90 (reboco gasto, tijolo, ocre, azul-desbotado, verde-hospital, creme)
	var palettes := [
		[mat_tex("res://assets/textures/materials/reboco_pintado.png", "res://assets/textures/plaster_wall.png"), Color(0.68, 0.64, 0.56), Color(0.56, 0.22, 0.18)],
		[mat_tex("res://assets/textures/materials/tijolo.png", "res://assets/textures/brick_wall.png"), Color(0.76, 0.56, 0.46), Color(0.18, 0.36, 0.56)],
		[mat_tex("res://assets/textures/materials/reboco_pintado.png", "res://assets/textures/plaster_wall.png"), Color(0.54, 0.62, 0.66), Color(0.22, 0.44, 0.36)],
		[mat_tex("res://assets/textures/materials/reboco_pintado.png", "res://assets/textures/plaster_wall.png"), Color(0.72, 0.62, 0.46), Color(0.48, 0.26, 0.18)],
		[mat_tex("res://assets/textures/materials/tijolo.png", "res://assets/textures/brick_wall.png"), Color(0.62, 0.58, 0.54), Color(0.24, 0.30, 0.44)],
		[mat_tex("res://assets/textures/materials/reboco_pintado.png", "res://assets/textures/plaster_wall.png"), Color(0.60, 0.66, 0.58), Color(0.64, 0.34, 0.18)],
	]
	var kinds := ["padaria", "sobrado_escada", "casa_terrea", "predio_escada", "bar", "galpao"]

	for row_i in range(ROAD_ZS.size() - 1):
		var min_z: float = ROAD_ZS[row_i] + ROAD_HALF
		var max_z: float = ROAD_ZS[row_i + 1] - ROAD_HALF
		for col_i in range(ROAD_XS.size() - 1):
			# Pula a Praca Central (row 2, col 1)
			if row_i == 2 and col_i == 1:
				continue
			var min_x: float = ROAD_XS[col_i] + ROAD_HALF
			var max_x: float = ROAD_XS[col_i + 1] - ROAD_HALF
			var block_w := max_x - min_x
			var lots := 4 if block_w > 40.0 else 3
			var usable_w := block_w - 4.4
			var slot_w := usable_w / float(lots)
			var start_x := min_x + 2.2 + slot_w * 0.5

			# Fileira Sul (fachada voltada para +Z). Pula a metade sul do bloco hero (row 1, col 1) onde ja estao Delegacia/Farmacia/Mercado/Oficina
			if not (row_i == 1 and col_i == 1):
				for i in range(lots):
					var lx := start_x + float(i) * slot_w
					var lz := max_z - 6.6
					var idx := (row_i * 7 + col_i * 5 + i * 3) % kinds.size()
					var pal: Array = palettes[(row_i * 3 + col_i + i * 2) % palettes.size()]
					# Garante escadarias em destaque ao redor da praca e nas avenidas
					var kind: String = kinds[idx]
					if row_i == 3 and col_i == 1 and (i == 0 or i == 3):
						kind = "predio_escada"
					elif (row_i == 2 and (col_i == 0 or col_i == 2)) and i == 1:
						kind = "sobrado_escada"
					place_neighborhood_building(kind, Vector3(lx, 0.22, lz), 0.0, minf(slot_w - 0.8, 9.2), pal)

			# Fileira Norte (fachada voltada para -Z, incluindo o lado norte do bloco da Delegacia/Oficina!)
			for i in range(lots):
				var lx := start_x + float(i) * slot_w
				var lz := min_z + 6.6
				var idx := (row_i * 5 + col_i * 7 + i * 2 + 1) % kinds.size()
				var pal: Array = palettes[(row_i * 2 + col_i * 3 + i + 2) % palettes.size()]
				var kind: String = kinds[idx]
				if row_i == 3 and col_i == 1 and (i == 1 or i == 2):
					kind = "sobrado_escada" if i == 1 else "padaria"
				place_neighborhood_building(kind, Vector3(lx, 0.22, lz), PI, minf(slot_w - 0.8, 9.2), pal)

			# Muro baixo / beco central entre as duas fileiras de predios (com abertura para cruzar a pe)
			if not (row_i == 1 and col_i == 1):
				var mid_z := (min_z + max_z) * 0.5
				add_box(world, Vector3(block_w * 0.34, 1.6, 0.24), Vector3(min_x + block_w * 0.22, 1.02, mid_z), mat_concrete_dark, true)
				add_box(world, Vector3(block_w * 0.34, 1.6, 0.24), Vector3(max_x - block_w * 0.22, 1.02, mid_z), mat_concrete_dark, true)


func build_perimeter_ring() -> void:
	# Fachadas e casas nos lados externos das 4 avenidas da borda (sem vazio em 3a pessoa!)
	var pal_a := [mat_tex("res://assets/textures/materials/reboco_pintado.png", "res://assets/textures/plaster_wall.png"), Color(0.62, 0.58, 0.52), Color(0.46, 0.22, 0.18)]
	var pal_b := [mat_tex("res://assets/textures/materials/tijolo.png", "res://assets/textures/brick_wall.png"), Color(0.66, 0.52, 0.44), Color(0.20, 0.36, 0.52)]
	var pal_c := [mat_tex("res://assets/textures/materials/reboco_pintado.png", "res://assets/textures/plaster_wall.png"), Color(0.54, 0.60, 0.62), Color(0.24, 0.42, 0.32)]
	var pals := [pal_a, pal_b, pal_c]
	var kinds := ["casa_terrea", "sobrado_escada", "padaria", "predio_escada", "bar", "galpao"]

	# Borda Norte (voltada para +Z) e Borda Sul (voltada para -Z)
	var x := ROAD_XS[0] + 4.0
	var step_idx := 0
	while x <= ROAD_XS[4] - 4.0:
		place_neighborhood_building(kinds[step_idx % kinds.size()], Vector3(x, 0.22, ROAD_ZS[0] - ROAD_HALF - 6.8), 0.0, 8.6, pals[step_idx % pals.size()])
		place_neighborhood_building(kinds[(step_idx + 2) % kinds.size()], Vector3(x, 0.22, ROAD_ZS[4] + ROAD_HALF + 6.8), PI, 8.6, pals[(step_idx + 1) % pals.size()])
		x += 12.2
		step_idx += 1

	# Borda Oeste (voltada para +X) e Borda Leste (voltada para -X)
	var z := ROAD_ZS[0] + 5.0
	while z <= ROAD_ZS[4] - 5.0:
		place_neighborhood_building(kinds[(step_idx + 1) % kinds.size()], Vector3(ROAD_XS[0] - ROAD_HALF - 6.8, 0.22, z), PI * 0.5, 8.6, pals[step_idx % pals.size()])
		place_neighborhood_building(kinds[(step_idx + 3) % kinds.size()], Vector3(ROAD_XS[4] + ROAD_HALF + 6.8, 0.22, z), -PI * 0.5, 8.6, pals[(step_idx + 2) % pals.size()])
		z += 12.2
		step_idx += 1


func place_neighborhood_building(kind: String, pos: Vector3, rot_y: float, max_w: float, pal: Array) -> void:
	# Se a Luna ja tiver exportado o .glb correspondente, usa o modelo 3D real automaticamente!
	var glb_map := {
		"padaria": ["res://assets/models/building_padaria.glb", Vector3(8.5, 4.6, 6.0)],
		"bar": ["res://assets/models/building_bar.glb", Vector3(8.0, 4.4, 6.0)],
		"casa_terrea": ["res://assets/models/building_casa_terrea.glb", Vector3(8.0, 3.8, 6.2)],
		"sobrado_escada": ["res://assets/models/building_sobrado.glb", Vector3(8.0, 6.6, 6.2)],
		"predio_escada": ["res://assets/models/building_predio_escada.glb", Vector3(9.0, 9.6, 6.4)],
	}
	if glb_map.has(kind):
		var gpath: String = glb_map[kind][0]
		var gsize: Vector3 = glb_map[kind][1]
		var inst := place_glb(world, gpath, pos, rot_y, Vector3.ZERO, pal[0], Vector3(1.0, 1.0, 1.0))
		if inst != null:
			# Colisor principal do corpo + caixa de escada INTERNA + barricadas alinhadas ao .glb
			if kind == "sobrado_escada":
				var root := Node3D.new()
				root.position = pos
				root.rotation.y = rot_y
				world.add_child(root)
				add_col(root, Vector3(6.03, gsize.y, 5.85), Vector3(-0.785, gsize.y * 0.5, 0.0))
				add_col(root, Vector3(0.22, gsize.y, 5.85), Vector3(3.71, gsize.y * 0.5, 0.0))
				add_col(root, Vector3(1.60, gsize.y, 0.24), Vector3(2.98, gsize.y * 0.5, -2.82))
				add_col(root, Vector3(1.36, 0.20, 1.50), Vector3(2.96, 3.04, -2.00))
				add_stair_flight_colliders(pos, rot_y, Vector3(2.98, 0.0, -1.25), 3.12, 3.85)
				if int(absf(pos.x * 0.3 + pos.z * 0.7)) % 2 == 1:
					build_stair_barricade(root, Vector3(2.98, 0.65, 1.55), 1.12)
			elif kind == "predio_escada":
				var root := Node3D.new()
				root.position = pos
				root.rotation.y = rot_y
				world.add_child(root)
				add_col(root, Vector3(6.76, gsize.y, 6.08), Vector3(-0.90, gsize.y * 0.5, 0.0))
				add_col(root, Vector3(0.22, gsize.y, 6.08), Vector3(4.18, gsize.y * 0.5, 0.0))
				add_col(root, Vector3(1.80, gsize.y, 0.24), Vector3(3.30, gsize.y * 0.5, -2.93))
				add_col(root, Vector3(1.50, 0.22, 1.55), Vector3(3.30, 3.00, -2.05))
				add_stair_flight_colliders(pos, rot_y, Vector3(3.30, 0.0, -1.25), 3.10, 3.90)
				build_stair_barricade(root, Vector3(3.30, 3.11, -1.35), 1.24)
			else:
				add_col(world, gsize, pos + Vector3(0.0, gsize.y * 0.5, 0.0), rot_y)
			return

	# Fallback arquitetonico brasileiro detalhado (inclui escadarias fisicas escalaveis!)
	var root := Node3D.new()
	root.position = pos
	root.rotation.y = rot_y
	world.add_child(root)

	var w := clampf(max_w, 6.8, 9.0)
	var d := 6.0
	var m_wall := get_mat(pal[0], pal[1], Vector3(0.5, 0.5, 0.5), 0.88)
	var m_accent := get_mat("", pal[2], Vector3.ONE, 0.78)
	var m_shutter := get_mat(mat_tex("res://assets/textures/materials/metal_pintado.png", "res://assets/textures/metal_grime.png"), Color(0.30, 0.34, 0.38), Vector3(0.5, 0.5, 0.5), 0.68)

	if kind == "casa_terrea":
		var h := 3.5
		add_box(root, Vector3(w - 0.6, h, d - 1.2), Vector3(0.0, h * 0.5, -0.5), m_wall, true)
		# Telhado colonial inclinado em 2 camadas + varanda coberta na frente
		add_box(root, Vector3(w, 0.32, d), Vector3(0.0, h + 0.16, -0.2), mat_roof_tile, false)
		add_box(root, Vector3(w - 1.2, 0.52, d - 2.0), Vector3(0.0, h + 0.52, -0.5), mat_roof_tile, false)
		# Pilares da varanda + muro baixo frontal com portao
		for px in [-w * 0.38, w * 0.38]:
			add_box(root, Vector3(0.20, h, 0.20), Vector3(px, h * 0.5, d * 0.42), mat_curb, true)
		add_box(root, Vector3(w * 0.58, 1.15, 0.20), Vector3(-w * 0.20, 0.575, d * 0.5), m_wall, true)
		add_box(root, Vector3(w * 0.34, 1.15, 0.12), Vector3(w * 0.28, 0.575, d * 0.5), mat_rail, true)
		# Porta e janela iluminada ou apagada
		add_box(root, Vector3(1.05, 2.15, 0.12), Vector3(w * 0.18, 1.08, d * 0.32), m_accent, false)
		var win_m := mat_glass_lit if int(absf(pos.x + pos.z)) % 3 == 0 else mat_glass_dark
		add_box(root, Vector3(1.55, 1.15, 0.12), Vector3(-w * 0.18, 1.65, d * 0.32), win_m, false)
		return

	if kind == "padaria" or kind == "bar":
		var h := 4.4 if kind == "padaria" else 4.2
		add_box(root, Vector3(w, h, d), Vector3(0.0, h * 0.5, 0.0), m_wall, true)
		add_box(root, Vector3(w + 0.2, 0.32, d + 0.2), Vector3(0.0, h + 0.16, 0.0), mat_concrete_dark, false)
		# Faixa comercial + toldo + vitrine iluminada + porta de aco
		add_box(root, Vector3(w + 0.08, 0.72, 0.14), Vector3(0.0, h - 0.55, d * 0.5 + 0.05), m_accent, false)
		add_box(root, Vector3(w - 0.4, 0.18, 1.15), Vector3(0.0, 2.85, d * 0.5 + 0.52), m_accent, false)
		add_box(root, Vector3(2.2, 2.35, 0.14), Vector3(-w * 0.22, 1.18, d * 0.5 + 0.04), m_shutter, false)
		add_box(root, Vector3(w * 0.40, 1.55, 0.14), Vector3(w * 0.20, 1.58, d * 0.5 + 0.04), mat_glass_lit, false)
		add_box(root, Vector3(w * 0.44, 0.20, 0.55), Vector3(-w * 0.22, 0.10, d * 0.5 + 0.26), mat_curb, false)
		return

	if kind == "galpao":
		var h := 4.8
		add_box(root, Vector3(w, h, d), Vector3(0.0, h * 0.5, 0.0), m_wall, true)
		add_box(root, Vector3(w + 0.3, 0.26, d + 0.4), Vector3(0.0, h + 0.14, 0.0), mat_roof_zinc, false)
		add_box(root, Vector3(3.4, 3.0, 0.16), Vector3(0.0, 1.5, d * 0.5 + 0.05), m_shutter, false)
		add_box(root, Vector3(w - 0.6, 0.55, 0.12), Vector3(0.0, 3.85, d * 0.5 + 0.05), mat_glass_dark, false)
		return

	if kind == "sobrado_escada":
		var h := 6.4
		var stair_w := 1.65
		var body_w := w - stair_w
		var body_cx := -stair_w * 0.5
		var stair_cx := w * 0.5 - stair_w * 0.5
		# Corpo principal a esquerda (toda a planta dentro de z in [-d/2, +d/2], sem invadir a calcada)
		add_box(root, Vector3(body_w, h, d), Vector3(body_cx, h * 0.5, 0.0), m_wall, true)
		# Caixa de escada INTERNA a direita (parede direita, parede de fundo, cobertura e verga frontal)
		add_box(root, Vector3(0.22, h, d), Vector3(w * 0.5 - 0.11, h * 0.5, 0.0), m_wall, true)
		add_box(root, Vector3(stair_w, h, 0.22), Vector3(stair_cx, h * 0.5, -d * 0.5 + 0.11), m_wall, true)
		add_box(root, Vector3(stair_w, h - 2.65, 0.22), Vector3(stair_cx, 2.65 + (h - 2.65) * 0.5, d * 0.5 - 0.11), m_wall, true)
		add_box(root, Vector3(w + 0.2, 0.26, d + 0.2), Vector3(0.0, h + 0.13, 0.0), mat_roof_tile, false)
		# Caixa d'agua azul no topo (assinatura Brasil anos 90)
		add_box(root, Vector3(1.15, 0.95, 1.15), Vector3(-1.4, h + 0.72, -1.2), mat_water_tank, false)
		# Terreo: garagem + porta + arco de entrada do hall da escada interna
		add_box(root, Vector3(2.4, 2.35, 0.14), Vector3(body_cx - 0.85, 1.18, d * 0.5 + 0.04), m_shutter, false)
		add_box(root, Vector3(1.05, 2.15, 0.14), Vector3(body_cx + 1.35, 1.08, d * 0.5 + 0.04), m_accent, false)
		add_box(root, Vector3(stair_w - 0.18, 0.16, 0.26), Vector3(stair_cx, 2.62, d * 0.5 - 0.04), mat_concrete_dark, false)
		# 2o andar: janelas + janelao vertical da escada + pequena sacada recuada (0.45m acima da calcada)
		add_box(root, Vector3(body_w - 0.4, 0.18, 0.48), Vector3(body_cx, 3.15, d * 0.5 + 0.22), mat_concrete_dark, false)
		add_box(root, Vector3(body_w - 0.4, 0.88, 0.06), Vector3(body_cx, 3.68, d * 0.5 + 0.44), mat_rail, false)
		add_box(root, Vector3(1.4, 1.25, 0.14), Vector3(body_cx - 1.05, 4.55, d * 0.5 + 0.04), mat_glass_lit, false)
		add_box(root, Vector3(1.05, 1.65, 0.14), Vector3(body_cx + 1.15, 4.35, d * 0.5 + 0.04), mat_glass_dark, false)
		add_box(root, Vector3(0.75, 1.55, 0.12), Vector3(stair_cx, 4.45, d * 0.5 + 0.04), mat_glass_lit, false)
		# ESCADARIA INTERNA dentro da caixa (sobe de z=+2.75 ate patamar interno em z=-1.60, Y=3.15)
		add_box(root, Vector3(stair_w - 0.20, 0.22, 1.45), Vector3(stair_cx, 3.04, -d * 0.5 + 0.82), mat_concrete_dark, true)
		build_door_planks(root, Vector3(body_cx + body_w * 0.5 + 0.06, 4.20, -d * 0.5 + 0.82), 1.15)
		build_walkable_stair(root, Vector3(stair_cx, 0.0, -d * 0.5 + 1.50), stair_w - 0.28, 3.15, 4.15, 11, false)
		# Metade dos sobrados tem barricada interna bloqueando o acesso ao 2o andar
		if int(absf(pos.x * 0.3 + pos.z * 0.7)) % 2 == 1:
			build_stair_barricade(root, Vector3(stair_cx, 0.85, 1.15), stair_w - 0.24)
		# Escada de emergencia VERTICAL rente a fachada (projecao 0.18m, comecando a 2.3m do chao)
		build_vertical_fire_ladder(root, Vector3(-w * 0.5 + 0.48, 2.30, d * 0.5 + 0.12), h - 2.20, false)
		return

	# "predio_escada": Predio de 3 andares com lojas no terreo + caixa de escada INTERNA + escada vertical de emergencia
	var h3 := 9.4
	var stair_w3 := 1.75
	var body_w3 := w - stair_w3
	var body_cx3 := -stair_w3 * 0.5
	var stair_cx3 := w * 0.5 - stair_w3 * 0.5
	add_box(root, Vector3(body_w3, h3, d), Vector3(body_cx3, h3 * 0.5, 0.0), m_wall, true)
	# Caixa de escada INTERNA (100% dentro de z in [-d/2, +d/2], sem avancar para a calcada ou rua)
	add_box(root, Vector3(0.22, h3, d), Vector3(w * 0.5 - 0.11, h3 * 0.5, 0.0), m_wall, true)
	add_box(root, Vector3(stair_w3, h3, 0.22), Vector3(stair_cx3, h3 * 0.5, -d * 0.5 + 0.11), m_wall, true)
	add_box(root, Vector3(stair_w3, h3 - 2.65, 0.22), Vector3(stair_cx3, 2.65 + (h3 - 2.65) * 0.5, d * 0.5 - 0.11), m_wall, true)
	add_box(root, Vector3(w + 0.25, 0.42, d + 0.25), Vector3(0.0, h3 + 0.21, 0.0), mat_concrete_dark, false)
	add_box(root, Vector3(1.3, 1.1, 1.3), Vector3(-1.8, h3 + 0.95, -1.3), mat_water_tank, false)
	# Marquise compacta do comercio terreo (0.65m a 3.1m de altura) + vitrine e porta
	add_box(root, Vector3(body_w3 + 0.15, 0.20, 0.65), Vector3(body_cx3, 3.10, d * 0.5 + 0.30), mat_concrete_dark, false)
	add_box(root, Vector3(2.2, 2.35, 0.14), Vector3(body_cx3 - 1.25, 1.18, d * 0.5 + 0.04), m_shutter, false)
	add_box(root, Vector3(2.2, 1.65, 0.14), Vector3(body_cx3 + 1.20, 1.60, d * 0.5 + 0.04), mat_glass_lit, false)
	add_box(root, Vector3(stair_w3 - 0.18, 0.16, 0.26), Vector3(stair_cx3, 2.62, d * 0.5 - 0.04), mat_concrete_dark, false)
	# 2o e 3o andares: janelas + janelas verticais da caixa de escada
	for floor_idx in [1, 2]:
		var fy := float(floor_idx) * 3.10
		add_box(root, Vector3(body_w3 - 0.2, 0.16, 0.38), Vector3(body_cx3, fy, d * 0.5 + 0.18), mat_concrete_dark, false)
		for wx in [-1.85, 0.0, 1.85]:
			var lit := int(absf(pos.x + pos.z) + floor_idx * 3 + wx * 2) % 3 != 0
			add_box(root, Vector3(1.10, 1.25, 0.14), Vector3(body_cx3 + wx, fy + 1.55, d * 0.5 + 0.04), mat_glass_lit if lit else mat_glass_dark, false)
		add_box(root, Vector3(0.80, 1.65, 0.12), Vector3(stair_cx3, fy + 1.45, d * 0.5 + 0.04), mat_glass_lit if floor_idx == 1 else mat_glass_dark, false)
	# Escadaria INTERNA: 1o lance sobe ate o patamar do 2o andar; acesso ao 3o andar barricado
	add_box(root, Vector3(stair_w3 - 0.20, 0.22, 1.45), Vector3(stair_cx3, 2.99, -d * 0.5 + 0.82), mat_concrete_dark, true)
	add_box(root, Vector3(stair_w3 - 0.20, 0.22, 1.45), Vector3(stair_cx3, 6.09, d * 0.5 - 0.82), mat_concrete_dark, false)
	build_walkable_stair(root, Vector3(stair_cx3, 0.0, -d * 0.5 + 1.50), stair_w3 - 0.28, 3.10, 4.15, 11, false)
	build_stair_barricade(root, Vector3(stair_cx3, 3.10, -d * 0.5 + 1.35), stair_w3 - 0.26)
	# Escada de emergencia VERTICAL com gaiola metalica rente a fachada (projecao <= 0.24m)
	build_vertical_fire_ladder(root, Vector3(-w * 0.5 + 0.50, 2.45, d * 0.5 + 0.12), h3 - 2.35, true)


func build_vertical_fire_ladder(parent: Node3D, base_pos: Vector3, height: float, with_cage: bool) -> void:
	# Escada vertical de emergencia rente a parede (estilo incendio / marinheiro, sem ocupar calcada)
	var half_w := 0.22
	add_box(parent, Vector3(0.05, height, 0.05), base_pos + Vector3(-half_w, height * 0.5, 0.0), mat_rail, false)
	add_box(parent, Vector3(0.05, height, 0.05), base_pos + Vector3(half_w, height * 0.5, 0.0), mat_rail, false)
	var y := 0.22
	while y < height - 0.10:
		add_box(parent, Vector3(half_w * 2.0, 0.04, 0.04), base_pos + Vector3(0.0, y, 0.0), mat_rail, false)
		y += 0.34
	# Suportes chumbados na parede
	var sy := 0.45
	while sy < height:
		add_box(parent, Vector3(0.04, 0.04, 0.14), base_pos + Vector3(-half_w, sy, -0.07), mat_rail, false)
		add_box(parent, Vector3(0.04, 0.04, 0.14), base_pos + Vector3(half_w, sy, -0.07), mat_rail, false)
		sy += 1.6
	if with_cage:
		var cy := 2.0
		while cy < height - 0.3:
			add_box(parent, Vector3(half_w * 2.4, 0.04, 0.04), base_pos + Vector3(0.0, cy, 0.18), mat_rail, false)
			add_box(parent, Vector3(0.04, 0.04, 0.18), base_pos + Vector3(-half_w * 1.15, cy, 0.09), mat_rail, false)
			add_box(parent, Vector3(0.04, 0.04, 0.18), base_pos + Vector3(half_w * 1.15, cy, 0.09), mat_rail, false)
			cy += 1.35


func build_walkable_stair(parent: Node3D, top_landing: Vector3, width: float, rise: float, run_z: float, steps: int, with_rail: bool) -> void:
	# Degraus visuais + rampa de colisao suave para o personagem subir correndo ou andando sem travar
	var dir_z := 1.0 if run_z >= 0.0 else -1.0
	var abs_run := absf(run_z)
	var step_h := rise / float(steps)
	var step_d := abs_run / float(steps)
	for i in range(steps):
		var frac := float(i + 1) / float(steps)
		var sy := top_landing.y + frac * rise
		var sz := top_landing.z + dir_z * (abs_run - (float(i) + 0.5) * step_d)
		add_box(parent, Vector3(width, step_h, step_d + 0.04), Vector3(top_landing.x, sy - step_h * 0.5, sz), mat_concrete_dark, false)

	# Rampa fisica continua do pe da escada ate o topo
	var mid_y := top_landing.y + rise * 0.5
	var mid_z := top_landing.z + dir_z * abs_run * 0.5
	var slope_len := sqrt(rise * rise + abs_run * abs_run)
	var angle_x := atan2(rise, abs_run) * dir_z
	var body := StaticBody3D.new()
	body.position = Vector3(top_landing.x, mid_y - 0.04, mid_z)
	body.rotation.x = angle_x
	var col := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(width, 0.14, slope_len)
	col.shape = shape
	body.add_child(col)
	parent.add_child(body)

	if with_rail:
		var rail := MeshInstance3D.new()
		rail.mesh = get_box_mesh(Vector3(0.08, 0.08, slope_len))
		rail.material_override = mat_rail
		rail.position = Vector3(top_landing.x + width * 0.46, mid_y + 0.92, mid_z)
		rail.rotation.x = angle_x
		parent.add_child(rail)
		# Montantes do corrimao
		for p_v in [0.15, 0.5, 0.85]:
			var p: float = p_v
			var py: float = top_landing.y + rise * p + 0.46
			var pz: float = top_landing.z + dir_z * abs_run * (1.0 - p)
			add_box(parent, Vector3(0.07, 0.92, 0.07), Vector3(top_landing.x + width * 0.46, py, pz), mat_rail, false)


func build_stair_barricade(parent: Node3D, pos: Vector3, width: float) -> void:
	# Barricada de madeira, grade e caixa tombada impedindo acesso a andares fechados
	var m_wood := get_mat(mat_tex("res://assets/textures/materials/reboco_pintado.png", "res://assets/textures/plaster_wall.png"), Color(0.46, 0.32, 0.20), Vector3(1.2, 1.2, 1.2), 0.88)
	var m_metal := get_mat(mat_tex("res://assets/textures/materials/metal_pintado.png", "res://assets/textures/metal_grime.png"), Color(0.28, 0.30, 0.34), Vector3(0.9, 0.9, 0.9), 0.65)
	add_col(parent, Vector3(width, 2.2, 0.65), pos + Vector3(0.0, 1.0, 0.0))
	add_box(parent, Vector3(width * 0.72, 0.64, 0.52), pos + Vector3(-0.12, 0.32, 0.0), m_metal, false, 0.18)
	add_box(parent, Vector3(width * 0.56, 0.52, 0.44), pos + Vector3(0.22, 0.84, -0.05), m_wood, false, -0.24)
	for py in [0.42, 0.98, 1.48]:
		var plank := add_box(parent, Vector3(width + 0.14, 0.15, 0.08), pos + Vector3(0.0, py, 0.26), m_wood, false)
		plank.rotation.z = 0.14 if py > 0.8 else -0.10


func build_door_planks(parent: Node3D, pos: Vector3, width: float) -> void:
	var m_wood := get_mat(mat_tex("res://assets/textures/materials/reboco_pintado.png", "res://assets/textures/plaster_wall.png"), Color(0.44, 0.30, 0.18), Vector3(1.2, 1.2, 1.2), 0.88)
	for dy in [-0.35, 0.18]:
		var p := add_box(parent, Vector3(width, 0.14, 0.06), pos + Vector3(0.0, dy, 0.0), m_wood, false)
		p.rotation.z = 0.08 if dy > 0.0 else -0.11


func add_stair_flight_colliders(bldg_pos: Vector3, rot_y: float, top_local: Vector3, rise: float, run_z: float) -> void:
	var root := Node3D.new()
	root.position = bldg_pos
	root.rotation.y = rot_y
	world.add_child(root)
	var dir_z := 1.0 if run_z >= 0.0 else -1.0
	var abs_run := absf(run_z)
	var mid_y := top_local.y + rise * 0.5
	var mid_z := top_local.z + dir_z * abs_run * 0.5
	var slope_len := sqrt(rise * rise + abs_run * abs_run)
	var body := StaticBody3D.new()
	body.position = Vector3(top_local.x, mid_y - 0.08, mid_z)
	body.rotation.x = atan2(rise, abs_run) * dir_z
	var col := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(1.3, 0.14, slope_len)
	col.shape = shape
	body.add_child(col)
	root.add_child(body)


func clear_tree_spot(p: Vector3, avoid: Array) -> Vector3:
	# Procura um ponto perto de p (a ate 3 m) sem poste nem placa a menos de 2 m, para a copa nao atravessar o poste
	for d in [0.0, 1.0, -1.0, 2.0, -2.0, 3.0, -3.0]:
		for cand in [p + Vector3(d, 0.0, 0.0), p + Vector3(0.0, 0.0, d)]:
			var ok := true
			for a in avoid:
				if Vector2(cand.x - a.x, cand.z - a.z).length() < 2.0:
					ok = false
					break
			if ok:
				return cand
	return p

func build_street_lights_and_props() -> void:
	var post_pts: Array = []
	# Postes com distance_fade nos cruzamentos e avenidas do bairro (mantendo FPS alto)
	for rz_i in range(ROAD_ZS.size()):
		var rz: float = ROAD_ZS[rz_i]
		for rx_i in range(ROAD_XS.size()):
			var rx: float = ROAD_XS[rx_i]
			# Placa azul de esquina brasileira em todos os cruzamentos principais
			if rz_i >= 1 and rz_i <= 3 and rx_i >= 1 and rx_i <= 3:
				add_street_sign_post(Vector3(rx - 4.8, 0.22, rz - 4.8))
				post_pts.append(Vector3(rx - 4.8, 0.22, rz - 4.8))
			# Poste de esquina iluminando o cruzamento
			var lp := Vector3(rx + 4.9, 0.22, rz - 4.9)
			post_pts.append(lp)
			place_glb(world, "res://assets/models/street_lamp.glb", lp, -PI * 0.75, Vector3(0.35, 4.8, 0.35), mat_tex("res://assets/textures/materials/reboco_pintado.png", "res://assets/textures/plaster_wall.png"), Vector3(0.8, 0.8, 0.8))
			add_faded_light(world, lp + Vector3(-1.2, 4.6, 1.2), SODIUM, 8.2, 18.0, "lamp")

	# Postes intermediarios ao longo das 3 avenidas centrais (fora do trecho hero ja iluminado)
	for rz in [ROAD_ZS[1], ROAD_ZS[2], ROAD_ZS[3]]:
		for lx in [-52.5, 43.5, 83.5]:
			var lp := Vector3(lx, 0.22, rz - 4.6)
			place_glb(world, "res://assets/models/street_lamp.glb", lp, -PI * 0.5, Vector3(0.35, 4.8, 0.35), mat_tex("res://assets/textures/materials/reboco_pintado.png", "res://assets/textures/plaster_wall.png"), Vector3(0.8, 0.8, 0.8))
			post_pts.append(lp)
			add_faded_light(world, lp + Vector3(0.0, 4.6, 1.4), SODIUM, 7.8, 16.0, "lamp")

	# Arvores urbanas nas calcadas das ruas vizinhas
	var tree_paths := [
		"res://assets/models/tree_sibipiruna.glb",
		"res://assets/models/tree_sibipiruna_small.glb",
		"res://assets/models/tree_sibipiruna_tall.glb",
		"res://assets/models/tree_sibipiruna_wide.glb",
	]
	var tree_spots := [
		Vector3(-56.0, 0.22, -2.9), Vector3(-42.0, 0.22, 6.7),
		Vector3(36.0, 0.22, -2.9), Vector3(52.0, 0.22, 6.7),
		Vector3(78.0, 0.22, -2.9), Vector3(90.0, 0.22, 6.7),
		Vector3(-18.0, 0.22, 42.7), Vector3(8.0, 0.22, 42.7),
		Vector3(-16.0, 0.22, -29.2), Vector3(6.0, 0.22, -29.2),
		Vector3(-37.4, 0.22, 18.0), Vector3(28.4, 0.22, 18.0),
		Vector3(-37.4, 0.22, -16.0), Vector3(28.4, 0.22, -16.0),
		Vector3(58.6, 0.22, 18.0), Vector3(68.4, 0.22, -16.0),
	]
	for i in range(tree_spots.size()):
		var tp: Vector3 = clear_tree_spot(tree_spots[i], post_pts)
		place_glb(world, tree_paths[i % tree_paths.size()], tp, float(i) * 1.1, Vector3(0.6, 3.0, 0.6), mat_tex("res://assets/textures/materials/vegetacao.png", "res://assets/textures/foliage_pixel.png"), Vector3(0.9, 0.9, 0.9))

	# Veiculos definitivos estacionados nas ruas vizinhas (Gol, Uno, Kombi e Moto com estados e farois variados)
	var car_specs := [
		["gol", Vector3(-48.0, 0.0, 4.6), 0.0, "azul", "batido", false, 21],
		["kombi", Vector3(40.0, 0.0, -1.0), PI, "branco", "enferrujado", false, 22],
		["uno", Vector3(-14.0, 0.0, 35.1), PI, "prata", "abandonado", false, 23],
		["gol", Vector3(11.0, 0.0, 40.7), 0.0, "vermelho", "inteiro", true, 24],
		["uno", Vector3(-35.3, 0.0, 17.5), PI * 0.5, "branco", "batido", false, 25],
		["kombi", Vector3(26.3, 0.0, -14.0), -PI * 0.5, "azul", "abandonado", false, 26],
		["gol", Vector3(44.0, 0.0, -31.3), 0.0, "prata", "enferrujado", false, 27],
		["uno", Vector3(-52.0, 0.0, 40.7), 0.0, "vermelho", "abandonado", false, 28],
		["kombi", Vector3(82.0, 0.0, 4.6), 0.0, "prata", "batido", true, 29],
	]
	for cs in car_specs:
		demo.place_pack_vehicle(world, cs[0], cs[1], cs[2], cs[3], cs[4], cs[5], cs[6], 12.0)

	# Cacambas, motos e sacos de lixo em esquinas estrategicas
	var dumpster_spots := [
		Vector3(-44.0, 0.22, -4.6),
		Vector3(34.5, 0.22, 8.2),
		Vector3(-22.0, 0.22, 44.2),
		Vector3(14.0, 0.22, -27.5),
		Vector3(74.0, 0.22, 8.2),
	]
	for dp in dumpster_spots:
		var rb: RigidBody3D = demo.place_movable_glb(world, "res://assets/models/dumpster.glb", dp, 0.0, Vector3(1.5, 1.2, 1.0), 65.0, false, "Caçamba", mat_tex("res://assets/textures/materials/metal_pintado.png", "res://assets/textures/metal_dumpster.png"), Vector3(0.9, 0.9, 0.9), Color.WHITE, 8, Color(0.24, 0.34, 0.28))
		if rb != null:
			rb.sleeping = true

	var moto_specs := [
		[Vector3(33.0, 0.0, 4.8), 0.4, "vermelho", "batido", 31],
		[Vector3(-29.7, 0.0, 22.0), -0.35, "azul", "abandonado", 32],
		[Vector3(5.0, 0.0, -31.2), 0.75, "prata", "enferrujado", 33],
	]
	for ms in moto_specs:
		demo.place_pack_vehicle(world, "moto", ms[0], ms[1], ms[2], ms[3], false, ms[4], 8.0)


func add_street_sign_post(pos: Vector3) -> void:
	add_box(world, Vector3(0.10, 2.85, 0.10), pos + Vector3(0.0, 1.42, 0.0), mat_rail, false)
	add_box(world, Vector3(0.76, 0.22, 0.05), pos + Vector3(0.32, 2.70, 0.0), mat_sign_blue, false)
	add_box(world, Vector3(0.05, 0.22, 0.76), pos + Vector3(0.0, 2.46, 0.32), mat_sign_blue, false)


func build_urban_detail() -> void:
	# Set dressing do miolo visivel: Av. Central, calcadas vizinhas e Praca da Matriz
	var mat_crack := get_mat(mat_tex("res://assets/textures/materials/reboco_pintado.png", "res://assets/textures/plaster_wall.png"), Color(0.10, 0.11, 0.13), Vector3(1.2, 1.2, 1.2), 0.9)
	var mat_cover := get_mat(mat_tex("res://assets/textures/materials/metal_pintado.png", "res://assets/textures/metal_grime.png"), Color(0.30, 0.32, 0.36), Vector3(1.2, 1.2, 1.2), 0.5)
	var mat_wire := get_mat("", Color(0.05, 0.06, 0.07), Vector3.ONE, 0.9)
	var c := PLAZA_CENTER

	# Sacos de lixo extras perto de postes e muros (calcada norte da Av. Central e borda da praca)
	var bag_spots := [
		Vector2(-26.6, -3.4), Vector2(-24.4, -5.4), Vector2(-14.0, -3.0), Vector2(-3.8, -3.1),
		Vector2(7.4, -3.0), Vector2(16.2, -5.4), Vector2(-14.5, 6.6), Vector2(6.2, 6.6),
		Vector2(c.x - 12.6, c.z - 11.6), Vector2(c.x + 11.8, c.z + 11.4),
	]
	for bs in bag_spots:
		demo.place_movable_glb(world, "res://assets/models/trash_bags.glb", Vector3(bs.x, 0.22, bs.y), rng.randf_range(-PI, PI), Vector3(0.75, 0.48, 0.55), 4.5, true, "Saco de Lixo", "", Vector3.ONE, Color.WHITE, 1, Color(0.14, 0.15, 0.18))

	# Caixotes e caixas com textura real (madeira suja e metal) encostados nos muros
	var crate_tex := mat_tex("res://assets/textures/materials/tijolo.png", "res://assets/textures/brick_wall.png")
	for cs in [Vector3(-23.0, 0.22, -5.5), Vector3(-22.3, 0.22, -5.6), Vector3(14.6, 0.22, -5.5)]:
		demo.add_movable_box_prop(world, cs, Vector3(0.58, 0.48, 0.46), 6.0, "Caixote", Color(0.42, 0.34, 0.26), crate_tex, 2)
	demo.add_movable_box_prop(world, Vector3(-9.8, 0.22, -5.6), Vector3(0.72, 0.52, 0.50), 6.5, "Caixa", Color(0.40, 0.44, 0.48), mat_tex("res://assets/textures/materials/metal_pintado.png", "res://assets/textures/metal_dumpster.png"), 2)
	demo.add_movable_box_prop(world, Vector3(c.x + 12.0, 0.22, 7.0), Vector3(0.66, 0.50, 0.48), 6.0, "Caixa", Color(0.38, 0.42, 0.46), mat_tex("res://assets/textures/materials/metal_pintado.png", "res://assets/textures/metal_grime.png"), 2)

	# Trepadeiras subindo as fachadas dos predios da Av. Central (folhagem texturizada)
	for vx in [-23.5, -14.1, -4.3, 5.4, 15.0]:
		for i in range(2):
			var vh := rng.randf_range(1.1, 2.6)
			add_box(world, Vector3(rng.randf_range(0.28, 0.5), vh, 0.2), Vector3(vx + float(i) * 0.34, 0.22 + vh * 0.5, -6.1), mat_grass, false)

	# Rachaduras no concreto das calcadas e da pedra da praca
	for i in range(16):
		var on_plaza := i >= 11
		var cp := Vector3(rng.randf_range(-27.0, 17.0), 0.226, rng.randf_range(-5.4, -2.9))
		if on_plaza:
			cp = Vector3(c.x + rng.randf_range(-5.0, 5.0), 0.266, c.z + rng.randf_range(-12.0, 12.0))
		add_crack(cp, rng.randf_range(0.0, TAU), mat_crack)

	# Bueiros com grade na sarjeta e tampas de ferro na pista
	for bx in [-24.0, -16.0, -1.0, 12.0, 17.5]:
		add_box(world, Vector3(1.0, 0.02, 0.38), Vector3(bx, 0.23, -2.4), mat_grate, false)
		add_box(world, Vector3(1.1, 0.016, 0.48), Vector3(bx, 0.226, -2.4), mat_curb, false)
	for mx in [-21.0, -8.0, 4.0, 15.5]:
		var cover := MeshInstance3D.new()
		var cyl := CylinderMesh.new()
		cyl.top_radius = 0.46
		cyl.bottom_radius = 0.46
		cyl.height = 0.02
		cyl.radial_segments = 14
		cover.mesh = cyl
		cover.material_override = mat_cover
		cover.position = Vector3(mx, 0.012, 3.7)
		world.add_child(cover)
	for gx in [c.x - 8.2, c.x + 8.2]:
		add_box(world, Vector3(0.9, 0.02, 0.5), Vector3(gx, 0.27, c.z - 2.2), mat_grate, false)

	# Fios aereos extras: Av. Central ate os postes das esquinas e quadrado dos postes da praca
	var top := 4.65
	var pole_nw := Vector3(-27.6, top, -3.0)
	var pole_ne := Vector3(28.4, top, -3.0)
	var central_w := Vector3(-13.0, top, -2.5)
	var central_e := Vector3(8.2, top, -2.5)
	for dz in [-0.3, 0.0, 0.3]:
		demo.add_wire_span(world, pole_nw + Vector3(0.0, 0.0, dz), central_w + Vector3(0.0, 0.0, dz), 0.45, mat_wire)
		demo.add_wire_span(world, central_e + Vector3(0.0, 0.0, dz), pole_ne + Vector3(0.0, 0.0, dz), 0.55, mat_wire)
	var plaza_poles := [
		Vector3(c.x - 7.6, top, c.z - 7.6), Vector3(c.x + 7.6, top, c.z - 7.6),
		Vector3(c.x + 7.6, top, c.z + 7.6), Vector3(c.x - 7.6, top, c.z + 7.6),
	]
	for i in range(4):
		demo.add_wire_span(world, plaza_poles[i], plaza_poles[(i + 1) % 4], 0.4, mat_wire)
	demo.add_wire_span(world, central_w, plaza_poles[0], 0.5, mat_wire)
	demo.add_wire_span(world, central_e, plaza_poles[1], 0.5, mat_wire)


func build_sidewalk_decay_details() -> void:
	# Canteiros baixos com terra e vegetacao curta em volta das sibipirunas da avenida.
	var details_root := Node3D.new()
	details_root.name = "SidewalkWearDetails"
	world.add_child(details_root)
	var soil_mat := get_mat("", Color(0.20, 0.15, 0.11), Vector3.ONE, 0.98)
	var stone_mat := get_mat(mat_tex("res://assets/textures/materials/meio_fio.png", "res://assets/textures/plaster_wall.png"), Color(0.86, 0.85, 0.80), Vector3(0.5, 0.5, 0.5), 0.82)
	var tree_beds := [Vector3(-4.2, 0.22, -3.2), Vector3(6.6, 0.22, -3.2), Vector3(11.5, 0.22, 8.2)]
	for tree_pos in tree_beds:
		var bed_x: float = tree_pos.x
		var bed_z: float = tree_pos.z
		# Aro de pedra (0.22 m de largura, 0.17 m acima da calcada) com terra escura dentro
		add_box(details_root, Vector3(1.9, 0.03, 1.9), Vector3(bed_x, 0.235, bed_z), soil_mat, false)
		add_box(details_root, Vector3(2.2, 0.2, 0.24), Vector3(bed_x, 0.32, bed_z - 1.0), stone_mat, false)
		add_box(details_root, Vector3(2.2, 0.2, 0.24), Vector3(bed_x, 0.32, bed_z + 1.0), stone_mat, false)
		add_box(details_root, Vector3(0.24, 0.2, 1.76), Vector3(bed_x - 1.0, 0.32, bed_z), stone_mat, false)
		add_box(details_root, Vector3(0.24, 0.2, 1.76), Vector3(bed_x + 1.0, 0.32, bed_z), stone_mat, false)

	# Folhas secas agrupadas junto ao meio-fio e em volta dos canteiros, sem espalhamento aleatorio.
	var leaves_rust := [
		[Vector3(-23.7, 0.224, -2.40), 0.2, 0.13, 0.052], [Vector3(-18.3, 0.224, -2.55), 1.4, 0.11, 0.046],
		[Vector3(-13.2, 0.224, -2.36), 2.4, 0.12, 0.050], [Vector3(-8.1, 0.224, -2.50), 0.8, 0.14, 0.056],
		[Vector3(-1.4, 0.224, -2.42), 1.9, 0.12, 0.050], [Vector3(3.7, 0.224, -2.50), 0.3, 0.13, 0.052],
		[Vector3(14.5, 0.224, -2.42), 2.0, 0.14, 0.056], [Vector3(18.3, 0.224, -2.50), 1.0, 0.11, 0.046],
		[Vector3(-4.95, 0.224, -4.22), 0.9, 0.13, 0.052], [Vector3(5.95, 0.224, -4.15), 1.7, 0.12, 0.048],
		[Vector3(12.22, 0.224, 7.54), 0.4, 0.12, 0.050], [Vector3(10.65, 0.224, 8.90), 2.2, 0.13, 0.052],
	]
	var leaves_wood := [
		[Vector3(-21.2, 0.224, -2.56), 1.5, 0.10, 0.042], [Vector3(-11.2, 0.224, -2.48), 0.2, 0.11, 0.046],
		[Vector3(-6.2, 0.224, -2.40), 2.7, 0.12, 0.050], [Vector3(1.1, 0.224, -2.55), 1.2, 0.12, 0.048],
		[Vector3(8.7, 0.224, -2.46), 0.5, 0.11, 0.046], [Vector3(16.6, 0.224, -2.48), 2.5, 0.13, 0.052],
		[Vector3(-3.48, 0.224, -3.88), 2.3, 0.11, 0.044], [Vector3(7.36, 0.224, -3.85), 0.6, 0.12, 0.048],
		[Vector3(11.96, 0.224, 8.82), 1.6, 0.11, 0.046],
	]
	var leaves_dark := [
		[Vector3(-19.8, 0.224, -2.43), 2.5, 0.10, 0.042], [Vector3(-9.6, 0.224, -2.54), 0.6, 0.12, 0.050],
		[Vector3(-2.8, 0.224, -2.38), 1.1, 0.11, 0.046], [Vector3(2.6, 0.224, -2.44), 2.4, 0.10, 0.042],
		[Vector3(15.6, 0.224, -2.57), 0.9, 0.12, 0.048], [Vector3(-4.55, 0.224, -4.18), 2.8, 0.10, 0.042],
		[Vector3(6.95, 0.224, -4.14), 1.3, 0.11, 0.046], [Vector3(10.88, 0.224, 7.45), 0.1, 0.12, 0.048],
	]
	add_leaf_batch(details_root, leaves_rust, get_mat("", Color(0.42, 0.22, 0.13), Vector3.ONE, 0.96))
	add_leaf_batch(details_root, leaves_wood, get_mat("", Color(0.39, 0.29, 0.20), Vector3.ONE, 0.96))
	add_leaf_batch(details_root, leaves_dark, get_mat("", Color(0.29, 0.22, 0.16), Vector3.ONE, 0.96))


func add_leaf_batch(parent: Node3D, leaf_specs: Array, material: Material) -> void:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	for spec in leaf_specs:
		var center: Vector3 = spec[0]
		var angle: float = spec[1]
		var length: float = spec[2]
		var width: float = spec[3]
		var axis := Vector3(sin(angle), 0.0, cos(angle))
		var side := Vector3(axis.z, 0.0, -axis.x) * width
		var base := vertices.size()
		vertices.append(center)
		vertices.append(center + axis * length * 0.40 + side)
		vertices.append(center + axis * length)
		vertices.append(center + axis * length * 0.40 - side)
		vertices.append(center + axis * length * 0.43)
		for _i in range(5):
			normals.append(Vector3.UP)
		indices.append_array(PackedInt32Array([base, base + 4, base + 1, base + 1, base + 4, base + 2, base + 2, base + 4, base + 3, base + 3, base + 4, base]))
	if vertices.is_empty():
		return
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var leaves := MeshInstance3D.new()
	leaves.mesh = mesh
	leaves.material_override = material
	parent.add_child(leaves)


func add_crack(pos: Vector3, ang: float, mat: Material) -> void:
	# Rachadura em zigue-zague: 3 segmentos finos quase rente ao chao
	var p := pos
	for i in range(3):
		var seg_ang := ang + rng.randf_range(-0.6, 0.6)
		var seg_len := rng.randf_range(0.35, 0.8)
		var dir := Vector3(cos(seg_ang), 0.0, sin(seg_ang))
		add_box(world, Vector3(seg_len, 0.012, 0.035), p + dir * seg_len * 0.5, mat, false, -seg_ang)
		p += dir * seg_len


func place_modular_lod(parent: Node3D, stem: String, pos: Vector3, rot_y: float, scale_v: Vector3, lod_dist: float) -> Node3D:
	var lod0_path := "res://assets/models/modular/%s.glb" % stem
	if not ResourceLoader.exists(lod0_path):
		return null
	var holder := Node3D.new()
	holder.position = pos
	holder.rotation.y = rot_y
	holder.scale = scale_v
	parent.add_child(holder)

	var lod1_path := "res://assets/models/modular/%s_lod1.glb" % stem
	var has_lod1 := ResourceLoader.exists(lod1_path)

	var s0: PackedScene = scene_cache.get(lod0_path)
	if s0 == null:
		s0 = load(lod0_path) as PackedScene
		scene_cache[lod0_path] = s0
	if s0 != null:
		var m0 := s0.instantiate() as Node3D
		demo.dress_glb_materials(m0, "", Vector3.ONE, Color(0.86, 0.88, 0.92))
		if has_lod1:
			for mi in m0.find_children("*", "MeshInstance3D", true, false):
				var gi := mi as GeometryInstance3D
				gi.visibility_range_end = lod_dist
				gi.visibility_range_end_margin = 3.0
		holder.add_child(m0)

	if has_lod1:
		var s1: PackedScene = scene_cache.get(lod1_path)
		if s1 == null:
			s1 = load(lod1_path) as PackedScene
			scene_cache[lod1_path] = s1
		if s1 != null:
			var m1 := s1.instantiate() as Node3D
			demo.dress_glb_materials(m1, "", Vector3.ONE, Color(0.82, 0.84, 0.90))
			for mi in m1.find_children("*", "MeshInstance3D", true, false):
				var gi := mi as GeometryInstance3D
				gi.visibility_range_begin = lod_dist
				gi.visibility_range_begin_margin = 3.0
			holder.add_child(m1)
	return holder


func build_skyline_360() -> void:
	var mat_mid: StandardMaterial3D = demo.unlit_flat_mat(Color(0.08, 0.15, 0.28))
	var mat_far: StandardMaterial3D = demo.unlit_flat_mat(Color(0.13, 0.26, 0.42))
	var mat_win: StandardMaterial3D = demo.emissive_mat(Color(1.0, 0.78, 0.38), 1.4)
	if day_cycle != null:
		day_cycle.skyline_mid_mat = mat_mid
		day_cycle.skyline_far_mat = mat_far
		day_cycle.skyline_win_mat = mat_win

	# Anel 360 graus: silhuetas reais do kit modular (LOD0/LOD1) na camada media + torres distantes no horizonte
	var center := Vector2(15.5, 1.9)
	for i in range(36):
		var ang := float(i) / 36.0 * TAU
		var dir := Vector2(cos(ang), sin(ang))
		var mid_r := Vector2(124.0, 108.0)
		var far_r := Vector2(152.0, 134.0)
		var p_mid := Vector3(center.x + dir.x * mid_r.x, 0.0, center.y + dir.y * mid_r.y)
		var p_far := Vector3(center.x + dir.x * far_r.x, 0.0, center.y + dir.y * far_r.y)
		var h_mid := 14.0 + float((i * 7) % 13)
		var h_far := 22.0 + float((i * 11) % 16)
		var w_far := 12.0 + float((i * 5) % 8)
		var rot := atan2(-dir.x, -dir.y)
		var bg_stem := "background_building_01" if i % 2 == 0 else "background_building_02"
		var s_xz := 1.45 + float(i % 3) * 0.25
		var s_y := clampf(h_mid / 12.0, 1.0, 2.2)
		if place_modular_lod(world, bg_stem, p_mid, rot, Vector3(s_xz, s_y, s_xz), 95.0) == null:
			var w_mid := 9.0 + float((i * 3) % 6)
			add_box(world, Vector3(w_mid, h_mid, 5.5), Vector3(p_mid.x, h_mid * 0.5 - 1.0, p_mid.z), mat_mid, false, rot)
		add_box(world, Vector3(w_far, h_far, 6.5), Vector3(p_far.x, h_far * 0.5 - 1.0, p_far.z), mat_far, false, rot)
		# Janelinhas acesas voltadas para o bairro
		for wy in range(4, int(h_mid) - 2, 4):
			if (i + wy) % 2 == 0:
				var win_off := Vector3(0.0, float(wy), 3.4).rotated(Vector3.UP, rot)
				add_box(world, Vector3(0.85, 0.75, 0.12), Vector3(p_mid.x, 0.0, p_mid.z) + win_off, mat_win, false, rot)

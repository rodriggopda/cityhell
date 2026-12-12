class_name ModularBlockBuilder
extends RefCounted
# Monta prédios e fachadas com o kit modular de assets/models/modular/.
# Peças com par <stem>_lod1.glb trocam de LOD por distância (visibility_range). Frente das peças em +Z.
# Uso: ModularBlockBuilder.build_commercial_facade(parent, Vector3(0, 0, 10), 0.0, 4)

const HIBIT_SHADER := preload("res://shaders/hibit_toon.gdshader")
const MODULAR_DIR := "res://assets/models/modular/"
const LOD_MARGIN := 2.0
const FACADE_DEPTH := 6.0
const FACADE_HEIGHT := 3.0
const FACADE_COLLISION_HEIGHT := 3.6

static var packed_cache := {}
static var material_cache := {}


static func spawn_module(parent: Node3D, stem: String, pos: Vector3, rot_y: float = 0.0, tint: Color = Color.WHITE, lod_dist: float = 28.0) -> Node3D:
	var root := Node3D.new()
	root.name = stem
	root.position = pos
	root.rotation.y = rot_y
	parent.add_child(root)
	var lod1_stem := stem + "_lod1"
	if ResourceLoader.exists(MODULAR_DIR + lod1_stem + ".glb"):
		set_range(load_instance(root, stem, tint), lod_dist, true)
		set_range(load_instance(root, lod1_stem, tint), lod_dist, false)
	else:
		load_instance(root, stem, tint)
	return root


static func build_commercial_facade(parent: Node3D, pos: Vector3, rot_y: float, width_slots: int = 4, tint: Color = Color(0.86, 0.84, 0.78)) -> Node3D:
	var block := Node3D.new()
	block.name = "CommercialFacade"
	block.position = pos
	block.rotation.y = rot_y
	parent.add_child(block)
	var w := width_slots * 2.0
	var half_d := FACADE_DEPTH * 0.5
	var x0 := -w * 0.5 + 1.0
	for i in width_slots:
		var x := x0 + 2.0 * i
		var front := "wall_storefront_2x3"
		if i == 0:
			front = "wall_wood_door_2x3"
		elif i == width_slots - 1:
			front = "roller_shutter_closed_2x3"
		elif i % 2 == 0:
			front = "awning_2m"
		spawn_module(block, front, Vector3(x, 0, half_d), 0.0, tint)
		spawn_module(block, "wall_plaster_2x3", Vector3(x, 0, -half_d), PI, tint)
		spawn_module(block, "parapet_2m", Vector3(x, FACADE_HEIGHT, half_d), 0.0, tint)
		spawn_module(block, "parapet_2m", Vector3(x, FACADE_HEIGHT, -half_d), PI, tint)
	for k in int(FACADE_DEPTH / 2.0):
		var z := -half_d + 1.0 + 2.0 * k
		for side in [-1.0, 1.0]:
			spawn_module(block, "wall_plaster_2x3", Vector3(side * w * 0.5, 0, z), side * PI * 0.5, tint)
			spawn_module(block, "parapet_2m", Vector3(side * w * 0.5, FACADE_HEIGHT, z), side * PI * 0.5, tint)
	var body := StaticBody3D.new()
	body.name = "Collision"
	var col := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(w, FACADE_COLLISION_HEIGHT, FACADE_DEPTH)
	col.shape = box
	col.position.y = FACADE_COLLISION_HEIGHT * 0.5
	body.add_child(col)
	block.add_child(body)
	return block


static func spawn_background_building(parent: Node3D, variant: int, pos: Vector3, rot_y: float = 0.0, scale_y: float = 1.0, tint: Color = Color(0.75, 0.78, 0.84)) -> Node3D:
	var stem := "background_building_02" if variant == 2 else "background_building_01"
	var root := spawn_module(parent, stem, pos, rot_y, tint, 36.0)
	root.scale.y = scale_y
	return root


static func load_instance(root: Node3D, stem: String, tint: Color) -> Node3D:
	if not packed_cache.has(stem):
		packed_cache[stem] = load(MODULAR_DIR + stem + ".glb") as PackedScene
	var node := (packed_cache[stem] as PackedScene).instantiate() as Node3D
	node.name = stem
	root.add_child(node)
	for mi in node.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		for s in m.mesh.get_surface_count():
			m.set_surface_override_material(s, material(m.mesh.surface_get_material(s), tint))
	return node


static func set_range(node: Node3D, lod_dist: float, is_lod0: bool) -> void:
	for mi in node.find_children("*", "MeshInstance3D", true, false):
		var g := mi as GeometryInstance3D
		g.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
		if is_lod0:
			g.visibility_range_end = lod_dist
			g.visibility_range_end_margin = LOD_MARGIN
		else:
			g.visibility_range_begin = lod_dist
			g.visibility_range_begin_margin = LOD_MARGIN


static func material(src: Material, tint: Color) -> ShaderMaterial:
	var std := src as StandardMaterial3D
	var tex: Texture2D = std.albedo_texture if std else null
	var col := tint * (std.albedo_color if std else Color.WHITE)
	var key := "%s|%s" % [str(tex.get_instance_id()) if tex else "none", col.to_html()]
	if not material_cache.has(key):
		var mat := ShaderMaterial.new()
		mat.shader = HIBIT_SHADER
		mat.set_shader_parameter("use_triplanar", false)
		mat.set_shader_parameter("roughness_val", 0.85)
		mat.set_shader_parameter("albedo_color", col)
		if tex:
			mat.set_shader_parameter("albedo_tex", tex)
			mat.set_shader_parameter("has_albedo_tex", true)
		material_cache[key] = mat
	return material_cache[key]

class_name VehicleSpawner
extends RefCounted
# Instancia os veiculos definitivos de assets/models/vehicles/ como StaticBody3D com colisao em caixa simples.
# Cor e estado vem de texturas em assets/textures/vehicles/<veiculo>_<cor>_<estado>.png, aplicadas por
# ShaderMaterial hibit_toon. "abandonado" afunda e entorta as rodas wheel_*, "ligado" acende
# os materiais headlights e taillights.
# Uso: VehicleSpawner.spawn(parent, "gol", Vector3(2, 0, 3), PI * 0.5, "azul", "batido", true)

const HIBIT_SHADER := preload("res://shaders/hibit_toon.gdshader")
const MODEL_DIR := "res://assets/models/vehicles/"
const TEX_DIR := "res://assets/textures/vehicles/"
const MODELS := {"gol": "car_gol", "uno": "car_uno", "kombi": "car_kombi", "moto": "moto"}
const COLORS := ["branco", "prata", "azul", "vermelho"]
const STATES := ["inteiro", "batido", "enferrujado", "abandonado"]
# Caixa de colisao: x = comprimento, y = altura, z = largura (eixos do Godot, frente em +X)
const BOXES := {
	"gol": Vector3(3.97, 1.42, 1.64),
	"uno": Vector3(3.69, 1.43, 1.55),
	"kombi": Vector3(4.5, 1.95, 1.72),
	"moto": Vector3(2.1, 1.1, 0.8),
}
const HEAD_GLOW := Color(1.0, 0.92, 0.66)
const TAIL_GLOW := Color(1.0, 0.10, 0.06)

static var shared := {}


static func spawn(parent: Node, id: String, pos: Vector3, rot_y: float = 0.0, color: String = "branco", state: String = "inteiro", powered: bool = false, seed_value: int = 0) -> StaticBody3D:
	var body := StaticBody3D.new()
	body.name = "Vehicle_%s" % id
	body.position = pos
	body.rotation.y = rot_y
	body.set_meta("vehicle_id", id)
	body.set_meta("vehicle_color", color)
	body.set_meta("vehicle_state", state)
	var box := BOXES.get(id, BOXES["gol"]) as Vector3
	var col := CollisionShape3D.new()
	col.name = "Collision"
	var shape := BoxShape3D.new()
	shape.size = box
	col.shape = shape
	col.position.y = box.y * 0.5
	body.add_child(col)
	var packed := load(MODEL_DIR + String(MODELS.get(id, "car_gol")) + ".glb") as PackedScene
	if packed:
		var model := packed.instantiate() as Node3D
		model.name = "Model"
		body.add_child(model)
		body.set_meta("lights", apply_materials(model, id, color, state))
		if state == "abandonado":
			wreck_wheels(model, seed_value)
	set_powered(body, powered)
	parent.add_child(body)
	return body


static func apply_materials(model: Node, id: String, color: String, state: String) -> Array:
	var lights := []
	for mi in model.find_children("*", "MeshInstance3D", true, false):
		var mesh := (mi as MeshInstance3D).mesh
		for s in mesh.get_surface_count():
			var src := mesh.surface_get_material(s) as StandardMaterial3D
			var kind := src.resource_name if src else "paint"
			var mat: ShaderMaterial
			if kind == "paint":
				mat = paint_material("%s_%s_%s" % [id, color, state])
			elif kind == "headlights" or kind == "taillights":
				mat = flat_material(src, false)
				lights.append(mat)
				mat.set_meta("glow", HEAD_GLOW if kind == "headlights" else TAIL_GLOW)
			else:
				mat = flat_material(src, true)
			(mi as MeshInstance3D).set_surface_override_material(s, mat)
	return lights


static func paint_material(tex_name: String) -> ShaderMaterial:
	var key := "paint_" + tex_name
	if not shared.has(key):
		var mat := ShaderMaterial.new()
		mat.shader = HIBIT_SHADER
		var path := TEX_DIR + tex_name + ".png"
		if ResourceLoader.exists(path):
			mat.set_shader_parameter("albedo_tex", load(path))
			mat.set_shader_parameter("has_albedo_tex", true)
		mat.set_shader_parameter("use_triplanar", false)
		mat.set_shader_parameter("roughness_val", 0.86)
		# Sujeira por estado: do carro inteiro (so poeira) ao abandonado (lama e ferrugem)
		var state := tex_name.get_slice("_", 2)
		var grime := {"inteiro": 0.35, "batido": 0.6, "enferrujado": 0.8, "abandonado": 1.0}
		var rust := {"inteiro": 0.0, "batido": 0.35, "enferrujado": 0.9, "abandonado": 1.0}
		mat.set_shader_parameter("grime_tex", load("res://assets/textures/asfalto_macro.png"))
		mat.set_shader_parameter("grime_strength", grime.get(state, 0.5))
		mat.set_shader_parameter("rust_strength", rust.get(state, 0.0))
		shared[key] = mat
	return shared[key]


static func flat_material(src: StandardMaterial3D, cache: bool) -> ShaderMaterial:
	var name := src.resource_name if src else "flat"
	if cache and shared.has(name):
		return shared[name]
	var mat := ShaderMaterial.new()
	mat.shader = HIBIT_SHADER
	mat.set_shader_parameter("use_triplanar", false)
	mat.set_shader_parameter("albedo_color", src.albedo_color if src else Color(0.1, 0.1, 0.1))
	mat.set_shader_parameter("roughness_val", maxf(src.roughness if src else 0.8, 0.78))
	if cache:
		shared[name] = mat
	return mat


static func set_powered(vehicle: Node, on: bool) -> void:
	vehicle.set_meta("powered", on)
	for mat in vehicle.get_meta("lights", []):
		var glow := mat.get_meta("glow") as Color
		mat.set_shader_parameter("emission_color", glow)
		mat.set_shader_parameter("emission_energy", (2.4 if glow == HEAD_GLOW else 1.5) if on else 0.0)


static func wreck_wheels(model: Node, seed_value: int) -> void:
	# Pneus murchos: achata e afunda a roda, ao menos duas por veiculo; as demais ficam tortas
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var wheels := model.find_children("wheel_*", "Node3D", true, false)
	for i in wheels.size():
		var w := wheels[i] as Node3D
		var radius := 0.3
		if w is MeshInstance3D:
			radius = (w as MeshInstance3D).get_aabb().size.y * 0.5
		var flat := i < 2 or rng.randf() < 0.5
		var squash := rng.randf_range(0.62, 0.76) if flat else 1.0
		w.scale.y = squash
		w.position.y -= radius * (1.0 - squash)
		w.rotation.x = rng.randf_range(-0.14, 0.14) if flat else rng.randf_range(-0.07, 0.07)
		w.rotation.y = rng.randf_range(-0.10, 0.10)

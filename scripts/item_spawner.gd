class_name ItemSpawner
extends RefCounted
# Instancia os itens coletaveis de assets/models/items/ como Area3D com esfera simples de coleta.
# Aplica ShaderMaterial hibit_toon com cache compartilhado e acende o emissivo + luz discreta no Inibidor.
# Uso: ItemSpawner.spawn(parent, "inhibitor", Vector3(1, 0, 2), 0.4)

const HIBIT_SHADER := preload("res://shaders/hibit_toon.gdshader")
const MODEL_DIR := "res://assets/models/items/"
const TEX_DIR := "res://assets/textures/items/"

const ITEMS := {
	"crowbar": {"file": "item_crowbar", "label": "Pé-de-cabra", "emissive": false},
	"bat": {"file": "item_bat", "label": "Porrete", "emissive": false},
	"inhibitor": {"file": "item_inhibitor", "label": "Inibidor", "emissive": true},
	"blood_bag": {"file": "item_blood_bag", "label": "Bolsa de Sangue", "emissive": false},
	"moto_parts": {"file": "item_moto_parts", "label": "Peças da Moto", "emissive": false},
}

static var shared := {}


static func spawn(parent: Node, id: String, pos: Vector3, rot_y: float = 0.0) -> Area3D:
	var cfg: Dictionary = ITEMS.get(id, ITEMS["crowbar"])
	var file_stem: String = cfg["file"]
	# Cena editavel em scenes/props/item_<id>.tscn (pode ser editada no editor); sem ela, usa o codigo abaixo.
	var prefab_path := "res://scenes/props/item_%s.tscn" % id
	if ResourceLoader.exists(prefab_path):
		var prefab := load(prefab_path) as PackedScene
		var placed := prefab.instantiate() as Area3D
		placed.position = pos
		placed.rotation.y = rot_y
		placed.add_to_group("pickup_item")
		placed.set_meta("item_id", id)
		placed.set_meta("item_label", String(cfg["label"]))
		parent.add_child(placed)
		return placed
	var area := Area3D.new()
	area.name = "Item_%s" % id
	area.position = pos
	area.rotation.y = rot_y
	area.add_to_group("pickup_item")
	area.set_meta("item_id", id)
	area.set_meta("item_label", String(cfg["label"]))

	var col := CollisionShape3D.new()
	col.name = "Collision"
	var shape := SphereShape3D.new()
	shape.radius = 0.45
	col.shape = shape
	col.position.y = 0.18
	area.add_child(col)

	var packed := load(MODEL_DIR + file_stem + ".glb") as PackedScene
	if packed:
		var model := packed.instantiate() as Node3D
		model.name = "Model"
		area.add_child(model)
		var mat := item_material(id, file_stem, bool(cfg["emissive"]))
		for mi in model.find_children("*", "MeshInstance3D", true, false):
			(mi as MeshInstance3D).material_override = mat

	if bool(cfg["emissive"]):
		var light := OmniLight3D.new()
		light.name = "GlowLight"
		light.position = Vector3(0.0, 0.14, 0.0)
		light.light_color = Color(0.25, 0.90, 0.96)
		light.light_energy = 0.55
		light.omni_range = 1.6
		area.add_child(light)

	parent.add_child(area)
	return area


static func item_material(id: String, file_stem: String, emissive: bool) -> ShaderMaterial:
	if not shared.has(id):
		var mat := ShaderMaterial.new()
		mat.shader = HIBIT_SHADER
		var tex_path := TEX_DIR + file_stem + ".png"
		if ResourceLoader.exists(tex_path):
			mat.set_shader_parameter("albedo_tex", load(tex_path))
			mat.set_shader_parameter("has_albedo_tex", true)
		mat.set_shader_parameter("use_triplanar", false)
		mat.set_shader_parameter("roughness_val", 0.78)
		if emissive:
			var em_path := TEX_DIR + file_stem + "_em.png"
			if ResourceLoader.exists(em_path):
				mat.set_shader_parameter("emission_tex", load(em_path))
				mat.set_shader_parameter("has_emission_tex", true)
			mat.set_shader_parameter("emission_color", Color(1.0, 1.0, 1.0))
			mat.set_shader_parameter("emission_energy", 2.6)
		shared[id] = mat
	return shared[id]

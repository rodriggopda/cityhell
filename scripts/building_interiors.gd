class_name BuildingInteriors
extends Node3D

signal location_changed(building_name: String)

const HIBIT_SHADER := preload("res://shaders/hibit_toon.gdshader")
const DOOR_INTERACT_RANGE := 2.3

var buildings: Array[Dictionary] = []
var current_building_id: String = ""
var current_building_name: String = ""
var door_sound: AudioStreamPlayer
var door_streams := {}
var flicker_time: float = 0.0


func _ready() -> void:
	door_sound = AudioStreamPlayer.new()
	door_sound.volume_db = -3.0
	add_child(door_sound)
	for n in ["door_open", "door_close", "shutter_open"]:
		var path := "res://assets/audio/%s.wav" % n
		if ResourceLoader.exists(path):
			door_streams[n] = load(path)


func make_mat(tex_path: String, tint: Color, uv_scale: Vector3 = Vector3(0.5, 0.5, 0.5), emit_col: Color = Color.BLACK, emit_energy: float = 0.0, rough: float = 0.86) -> ShaderMaterial:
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
	return m


func mat_tex(new_path: String, fallback_path: String) -> String:
	return new_path if ResourceLoader.exists(new_path) else fallback_path


func dress_interior_glb(node: Node, allow_emission: bool = true) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh != null:
			for s in range(mi.mesh.get_surface_count()):
				var src_mat := mi.get_active_material(s)
				if src_mat is StandardMaterial3D:
					var sm := src_mat as StandardMaterial3D
					var m := ShaderMaterial.new()
					m.shader = HIBIT_SHADER
					var tex := sm.albedo_texture
					m.set_shader_parameter("has_albedo_tex", tex != null)
					if tex != null:
						m.set_shader_parameter("albedo_tex", tex)
					m.set_shader_parameter("albedo_color", sm.albedo_color)
					m.set_shader_parameter("use_triplanar", false)
					m.set_shader_parameter("uv_scale", Vector3.ONE)
					var emissive := allow_emission and sm.emission_enabled
					m.set_shader_parameter("emission_color", sm.emission if emissive else Color.BLACK)
					m.set_shader_parameter("emission_energy", minf(sm.emission_energy_multiplier, 0.9) if emissive else 0.0)
					m.set_shader_parameter("roughness_val", sm.roughness)
					m.set_shader_parameter("color_posterize", 12.0)
					mi.set_surface_override_material(s, m)
	for child in node.get_children():
		dress_interior_glb(child, allow_emission)


func collect_cutaway_nodes(node: Node, out: Array[Node3D]) -> void:
	if node is Node3D and str(node.name).begins_with("Cutaway_"):
		out.append(node as Node3D)
		return
	for child in node.get_children():
		collect_cutaway_nodes(child, out)


func collect_camera_wall_nodes(node: Node, side: String, out: Array[Node3D]) -> void:
	if node is Node3D:
		var node_name := str(node.name)
		var match_side := false
		if side == "front":
			match_side = node_name.begins_with("Always_Front") or node_name.begins_with("Cutaway_FrontUpper_")
		elif side == "left":
			match_side = node_name.begins_with("Always_Shell_Left") or node_name.begins_with("Always_Shell_parede_esq")
		elif side == "right":
			match_side = node_name.begins_with("Always_Shell_Right") or node_name.begins_with("Always_Shell_parede_dir")
		elif side == "back":
			match_side = node_name.begins_with("Always_Shell_Back") or node_name.begins_with("Always_Shell_parede_fundo")
		if match_side:
			out.append(node as Node3D)
			return
	for child in node.get_children():
		collect_camera_wall_nodes(child, side, out)


func collect_camera_roof_nodes(node: Node, out: Array[Node3D]) -> void:
	if node is Node3D and str(node.name).begins_with("Cutaway_Roof_"):
		out.append(node as Node3D)
		return
	for child in node.get_children():
		collect_camera_roof_nodes(child, out)


func collect_merged_shell_nodes(node: Node, out: Array[Node3D]) -> void:
	if node is Node3D and str(node.name).begins_with("Always_Shell_Sides_Back_Floor"):
		out.append(node as Node3D)
		return
	for child in node.get_children():
		collect_merged_shell_nodes(child, out)


func camera_facing_sides(player_pos: Vector3, camera_pos: Vector3) -> Array[String]:
	var offset := camera_pos - player_pos
	var sides: Array[String] = []
	sides.append("right" if offset.x >= 0.0 else "left")
	sides.append("front" if offset.z >= 0.0 else "back")
	return sides


func load_interior_glb(parent: Node3D, id: String, center: Vector3, floor_y: float) -> Node3D:
	var path := "res://assets/models/interior_%s.glb" % id
	if not ResourceLoader.exists(path):
		return null
	var scene: PackedScene = load(path)
	if scene == null:
		return null
	var inst := scene.instantiate() as Node3D
	inst.position = Vector3(center.x, floor_y + 0.01, center.z)
	# Farmacia Central fica no breu: nenhum material do GLB ganha brilho artificial
	dress_interior_glb(inst, id != "farmacia")
	parent.add_child(inst)
	return inst


func add_box(parent: Node3D, size: Vector3, pos: Vector3, mat: Material, with_col: bool = false) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = size
	mi.mesh = box
	mi.position = pos
	mi.material_override = mat
	parent.add_child(mi)
	if with_col:
		add_col_box(parent, size, pos)
	return mi


func add_col_box(parent: Node3D, size: Vector3, pos: Vector3) -> StaticBody3D:
	var body := StaticBody3D.new()
	body.position = pos
	var col := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	col.shape = shape
	body.add_child(col)
	parent.add_child(body)
	return body


func add_prop(parent: Node3D, pos: Vector3, size: Vector3, mass_val: float, label: String, tint: Color, grabbable: bool = true, break_hp: int = 2, tex_path: String = "") -> RigidBody3D:
	var rb := RigidBody3D.new()
	rb.position = pos + Vector3(0.0, size.y * 0.5 + 0.02, 0.0)
	rb.mass = mass_val
	rb.linear_damp = 0.45
	rb.angular_damp = 0.7
	rb.set_meta("prop_label", label)
	rb.add_to_group("movable_prop")
	if grabbable:
		rb.add_to_group("grabbable")
	if break_hp > 0:
		PropDamage.setup(rb, break_hp, PropDamage.guess_surface(label, tex_path), tint)
	var col := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	col.shape = shape
	rb.add_child(col)
	var mi := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	mi.mesh = mesh
	mi.material_override = make_mat(tex_path, tint, Vector3(1.2, 1.2, 1.2), Color.BLACK, 0.0, 0.78)
	rb.add_child(mi)
	parent.add_child(rb)
	return rb


## Itens de sobrevivencia coletaveis por predio: [rotulo, dx, dz, tamanho, massa, cor]. Entram no inventario com B.
const SURVIVAL_SPOTS := {
	"delegacia": [
		["Pilhas", 0.2, 1.95, Vector3(0.16, 0.10, 0.10), 0.2, Color(0.86, 0.68, 0.16)],
		["Caixa de Munição .38", -0.6, 1.95, Vector3(0.32, 0.22, 0.24), 4.0, Color(0.28, 0.42, 0.22)],
	],
	"farmacia": [
		["Remédios", -1.2, 1.95, Vector3(0.22, 0.14, 0.16), 0.3, Color(0.90, 0.50, 0.22)],
		["Garrafa de Água", 0.2, 1.95, Vector3(0.12, 0.30, 0.12), 0.6, Color(0.52, 0.78, 0.92)],
		["Pilhas", 1.6, 1.85, Vector3(0.16, 0.10, 0.10), 0.2, Color(0.86, 0.68, 0.16)],
	],
	"mercado": [
		["Garrafa de Água", -1.2, 1.95, Vector3(0.12, 0.30, 0.12), 0.6, Color(0.52, 0.78, 0.92)],
		["Pilhas", 0.6, 1.95, Vector3(0.16, 0.10, 0.10), 0.2, Color(0.86, 0.68, 0.16)],
	],
	"oficina": [
		["Chave de Boca", -0.4, 1.95, Vector3(0.36, 0.05, 0.10), 0.9, Color(0.66, 0.70, 0.76)],
		["Chave de Roda", 0.4, 1.95, Vector3(0.40, 0.05, 0.40), 1.4, Color(0.56, 0.60, 0.66)],
		["Caixa de Ferramentas", 1.0, 1.85, Vector3(0.50, 0.24, 0.24), 2.8, Color(0.78, 0.24, 0.18)],
		["Gasolina", 0.0, -1.9, Vector3(0.34, 0.46, 0.26), 3.5, Color(0.84, 0.18, 0.16)],
		["Peças de Carro", -2.9, -1.8, Vector3(0.44, 0.28, 0.36), 2.4, Color(0.44, 0.46, 0.50)],
		["Peças de Moto", 2.6, -1.8, Vector3(0.40, 0.26, 0.30), 1.6, Color(0.40, 0.42, 0.48)],
	],
}


const SURVIVAL_GLB_BY_LABEL := {
	"Pilhas": "res://assets/models/item_pilhas.glb",
	"Garrafa de Água": "res://assets/models/item_garrafa_agua.glb",
	"Remédios": "res://assets/models/item_remedios.glb",
	"Gasolina": "res://assets/models/item_gasolina.glb",
	"Peças de Carro": "res://assets/models/item_pecas_carro.glb",
	"Peças de Moto": "res://assets/models/item_pecas_moto.glb",
	"Chave de Boca": "res://assets/models/item_chave_boca.glb",
	"Chave de Roda": "res://assets/models/item_chave_roda.glb",
	"Caixa de Ferramentas": "res://assets/models/item_caixa_ferramentas.glb",
}


func add_survival_props(root: Node3D, id: String, c: Vector3, fy: float) -> void:
	for spot in SURVIVAL_SPOTS.get(id, []):
		var label: String = spot[0]
		var pos := Vector3(c.x + spot[1], fy, c.z + spot[2])
		var size: Vector3 = spot[3]
		var mass_val: float = spot[4]
		var tint: Color = spot[5]
		var glb_path: String = SURVIVAL_GLB_BY_LABEL.get(label, "")
		if glb_path != "" and ResourceLoader.exists(glb_path):
			var rb := RigidBody3D.new()
			rb.position = pos + Vector3(0.0, size.y * 0.5 + 0.02, 0.0)
			rb.mass = mass_val
			rb.linear_damp = 0.45
			rb.angular_damp = 0.7
			rb.set_meta("prop_label", label)
			rb.add_to_group("movable_prop")
			rb.add_to_group("grabbable")
			var col := CollisionShape3D.new()
			var shape := BoxShape3D.new()
			shape.size = size
			col.shape = shape
			rb.add_child(col)
			var inst := (load(glb_path) as PackedScene).instantiate() as Node3D
			inst.position = Vector3(0.0, -size.y * 0.5, 0.0)
			dress_interior_glb(inst)
			rb.add_child(inst)
			root.add_child(rb)
		else:
			add_prop(root, pos, size, mass_val, label, tint, true, 0, "res://assets/textures/metal_grime.png" if id == "oficina" else "")


func add_indoor_light(parent: Node3D, pos: Vector3, col: Color, energy: float, rng: float) -> OmniLight3D:
	var l := OmniLight3D.new()
	l.position = pos
	l.light_color = col
	l.light_energy = energy
	l.omni_range = rng
	l.omni_attenuation = 1.2
	parent.add_child(l)
	return l


func register_building(
	id: String,
	display_name: String,
	center: Vector3,
	size: Vector3,
	door_x: float,
	door_w: float,
	door_style: String,
	exterior_nodes: Array[Node3D]
) -> void:
	var hw := size.x * 0.5
	var hd := size.z * 0.5
	var h := size.y
	var floor_y := center.y
	var min_x := center.x - hw
	var max_x := center.x + hw
	var min_z := center.z - hd
	var max_z := center.z + hd
	var wt := 0.28

	# Colisores permanentes (paredes ocas + piso interno, deixando o vao real da porta aberto)
	var col_root := Node3D.new()
	col_root.name = "Col_" + id
	add_child(col_root)
	add_col_box(col_root, Vector3(size.x, 0.24, size.z), Vector3(center.x, floor_y - 0.10, center.z))
	add_col_box(col_root, Vector3(size.x, h, wt), Vector3(center.x, floor_y + h * 0.5, min_z + wt * 0.5))
	add_col_box(col_root, Vector3(wt, h, size.z), Vector3(min_x + wt * 0.5, floor_y + h * 0.5, center.z))
	add_col_box(col_root, Vector3(wt, h, size.z), Vector3(max_x - wt * 0.5, floor_y + h * 0.5, center.z))

	var door_l := door_x - door_w * 0.5
	var door_r := door_x + door_w * 0.5
	var left_front_w := door_l - min_x
	var right_front_w := max_x - door_r
	if left_front_w > 0.15:
		add_col_box(col_root, Vector3(left_front_w, h, wt), Vector3(min_x + left_front_w * 0.5, floor_y + h * 0.5, max_z - wt * 0.5))
	if right_front_w > 0.15:
		add_col_box(col_root, Vector3(right_front_w, h, wt), Vector3(door_r + right_front_w * 0.5, floor_y + h * 0.5, max_z - wt * 0.5))

	# Porta interativa (colisor desabilitado quando aberta)
	var door_body := StaticBody3D.new()
	door_body.position = Vector3(door_x, floor_y + 1.25, max_z - wt * 0.5)
	var door_col := CollisionShape3D.new()
	var dshape := BoxShape3D.new()
	dshape.size = Vector3(door_w, 2.5, 0.22)
	door_col.shape = dshape
	door_body.add_child(door_col)
	col_root.add_child(door_body)

	# Detecta se o .glb externo ja possui grupos Cutaway_ (casca oca consistente)
	var cutaway_nodes: Array[Node3D] = []
	for ext in exterior_nodes:
		if ext != null and is_instance_valid(ext):
			collect_cutaway_nodes(ext, cutaway_nodes)
	var has_cutaway_shell := not cutaway_nodes.is_empty()
	var front_wall_nodes: Array[Node3D] = []
	var left_wall_nodes: Array[Node3D] = []
	var right_wall_nodes: Array[Node3D] = []
	var back_wall_nodes: Array[Node3D] = []
	var wall_nodes_by_side: Dictionary = {
		"front": front_wall_nodes,
		"left": left_wall_nodes,
		"right": right_wall_nodes,
		"back": back_wall_nodes,
	}
	var roof_nodes: Array[Node3D] = []
	var merged_shell_nodes: Array[Node3D] = []
	for ext in exterior_nodes:
		if ext == null or not is_instance_valid(ext):
			continue
		for side in wall_nodes_by_side:
			collect_camera_wall_nodes(ext, side, wall_nodes_by_side[side])
		collect_camera_roof_nodes(ext, roof_nodes)
		collect_merged_shell_nodes(ext, merged_shell_nodes)
	if has_cutaway_shell and exterior_nodes.size() > 1:
		for i in range(1, exterior_nodes.size()):
			var extra := exterior_nodes[i]
			if extra != null and is_instance_valid(extra):
				cutaway_nodes.append(extra)

	# Visual do interior (sempre visivel atraves de janelas/portas quando a casca externa e oca)
	var interior_root := Node3D.new()
	interior_root.name = "Interior_" + id
	interior_root.visible = has_cutaway_shell
	add_child(interior_root)

	# Teto + verga frontal (fallback quando o .glb externo ainda nao tem grupos Cutaway_)
	var ceiling_node := Node3D.new()
	ceiling_node.name = "Ceiling_" + id
	interior_root.add_child(ceiling_node)

	var is_farm := id == "farmacia"
	var door_tex := "res://assets/textures/metal_grime.png"
	var door_uv := Vector3(0.9, 0.9, 0.9)
	if is_farm:
		door_uv = Vector3(0.5, 0.5, 0.5)
		if door_style == "shutter":
			door_tex = mat_tex("res://assets/textures/materials/metal_ondulado.png", door_tex)
	var m_door := make_mat(door_tex, Color(0.28, 0.32, 0.36) if door_style == "shutter" else Color(0.36, 0.26, 0.18), door_uv, Color.BLACK, 0.0, 0.65)
	var m_frame := make_mat("", Color(0.12, 0.14, 0.17), Vector3.ONE, Color.BLACK, 0.0, 0.75)

	if not has_cutaway_shell:
		var floor_col := Color(0.32, 0.35, 0.40)
		var wall_col := Color(0.56, 0.58, 0.60)
		var trim_col := Color(0.16, 0.26, 0.44)
		var wall_tex := "res://assets/textures/plaster_wall.png"
		var floor_tex := "res://assets/textures/sidewalk.png"
		var floor_uv := Vector3(0.55, 0.55, 0.55)
		var wall_uv := Vector3(0.45, 0.45, 0.45)
		if is_farm:
			# Azulejo e piso ceramico neutros, sem tom ciano artificial, a 64 px/m
			floor_col = Color(0.88, 0.88, 0.86)
			wall_col = Color(0.94, 0.94, 0.92)
			trim_col = Color(0.56, 0.56, 0.54)
			floor_tex = mat_tex("res://assets/textures/materials/piso_ceramico.png", floor_tex)
			wall_tex = mat_tex("res://assets/textures/materials/azulejo.png", wall_tex)
			floor_uv = Vector3(0.5, 0.5, 0.5)
			wall_uv = Vector3(0.5, 0.5, 0.5)
		elif id == "mercado":
			floor_col = Color(0.54, 0.49, 0.42)
			wall_col = Color(0.66, 0.60, 0.50)
			trim_col = Color(0.52, 0.26, 0.16)
			wall_tex = "res://assets/textures/brick_wall.png"
		elif id == "oficina":
			floor_col = Color(0.28, 0.29, 0.31)
			wall_col = Color(0.46, 0.42, 0.38)
			trim_col = Color(0.44, 0.22, 0.12)
			wall_tex = "res://assets/textures/brick_wall.png"

		var m_floor := make_mat(floor_tex, floor_col, floor_uv, Color.BLACK, 0.0, 0.82)
		var m_wall := make_mat(wall_tex, wall_col, wall_uv, Color.BLACK, 0.0, 0.90)
		var m_trim := make_mat("", trim_col, Vector3.ONE, Color.BLACK, 0.0, 0.80)
		var m_ceil := make_mat("", Color(0.18, 0.20, 0.24), Vector3.ONE, Color.BLACK, 0.0, 0.95)

		add_box(interior_root, Vector3(size.x - 0.1, 0.05, size.z - 0.1), Vector3(center.x, floor_y + 0.025, center.z), m_floor, false)
		add_box(interior_root, Vector3(size.x, h, wt), Vector3(center.x, floor_y + h * 0.5, min_z + wt * 0.5), m_wall, false)
		add_box(interior_root, Vector3(wt, h, size.z), Vector3(min_x + wt * 0.5, floor_y + h * 0.5, center.z), m_wall, false)
		add_box(interior_root, Vector3(wt, h, size.z), Vector3(max_x - wt * 0.5, floor_y + h * 0.5, center.z), m_wall, false)
		add_box(interior_root, Vector3(size.x - 0.3, 0.95, 0.06), Vector3(center.x, floor_y + 0.50, min_z + wt + 0.03), m_trim, false)
		add_box(interior_root, Vector3(0.06, 0.95, size.z - 0.4), Vector3(min_x + wt + 0.03, floor_y + 0.50, center.z), m_trim, false)
		add_box(interior_root, Vector3(0.06, 0.95, size.z - 0.4), Vector3(max_x - wt - 0.03, floor_y + 0.50, center.z), m_trim, false)

		var cut_h := 0.65
		if left_front_w > 0.15:
			add_box(interior_root, Vector3(left_front_w, cut_h, wt), Vector3(min_x + left_front_w * 0.5, floor_y + cut_h * 0.5, max_z - wt * 0.5), m_wall, false)
			add_box(ceiling_node, Vector3(left_front_w, h - cut_h, wt), Vector3(min_x + left_front_w * 0.5, floor_y + cut_h + (h - cut_h) * 0.5, max_z - wt * 0.5), m_wall, false)
		if right_front_w > 0.15:
			add_box(interior_root, Vector3(right_front_w, cut_h, wt), Vector3(door_r + right_front_w * 0.5, floor_y + cut_h * 0.5, max_z - wt * 0.5), m_wall, false)
			add_box(ceiling_node, Vector3(right_front_w, h - cut_h, wt), Vector3(door_r + right_front_w * 0.5, floor_y + cut_h + (h - cut_h) * 0.5, max_z - wt * 0.5), m_wall, false)
		add_box(col_root, Vector3(door_w + 0.24, 0.04, 0.48), Vector3(door_x, floor_y + 0.02, max_z + 0.08), m_frame, false)
		add_box(interior_root, Vector3(0.12, 2.55, 0.34), Vector3(door_l - 0.05, floor_y + 1.28, max_z - 0.14), m_frame, false)
		add_box(interior_root, Vector3(0.12, 2.55, 0.34), Vector3(door_r + 0.05, floor_y + 1.28, max_z - 0.14), m_frame, false)
		add_box(ceiling_node, Vector3(door_w + 0.24, h - 2.55, wt), Vector3(door_x, floor_y + 2.55 + (h - 2.55) * 0.5, max_z - wt * 0.5), m_wall, false)
		add_box(ceiling_node, Vector3(size.x, 0.18, size.z), Vector3(center.x, floor_y + h - 0.09, center.z), m_ceil, false)

	# Folha da porta (sempre visivel no vao real quando a casca e oca)
	var door_pivot := Node3D.new()
	if door_style == "shutter":
		door_pivot.position = Vector3(door_x, floor_y, max_z - 0.12)
		add_box(door_pivot, Vector3(door_w - 0.08, 2.45, 0.10), Vector3(0.0, 1.225, 0.0), m_door, false)
	else:
		door_pivot.position = Vector3(door_l + 0.04, floor_y, max_z - 0.12)
		add_box(door_pivot, Vector3(door_w - 0.08, 2.42, 0.10), Vector3((door_w - 0.08) * 0.5, 1.21, 0.0), m_door, false)
		add_box(door_pivot, Vector3(0.14, 0.06, 0.18), Vector3(door_w - 0.26, 1.05, 0.0), make_mat("", Color(0.82, 0.72, 0.34)), false)
	if has_cutaway_shell:
		col_root.add_child(door_pivot)
	else:
		interior_root.add_child(door_pivot)

	# Carrega interior 3D detalhado da Luna (.glb) quando existir; senao usa mobilia provisoria
	var has_glb_interior := load_interior_glb(interior_root, id, center, floor_y) != null
	var flicker_light: OmniLight3D = null
	var flicker_base: float = 0.0
	if has_glb_interior:
		flicker_light = setup_glb_interior_gameplay(interior_root, id, center, floor_y)
		flicker_base = flicker_light.light_energy if flicker_light != null else 0.0
	elif id == "delegacia":
		flicker_light = build_delegacia_interior(interior_root, center, floor_y)
		flicker_base = flicker_light.light_energy if flicker_light != null else 0.0
	elif id == "farmacia":
		build_farmacia_interior(interior_root, center, floor_y)
	elif id == "mercado":
		build_mercado_interior(interior_root, center, floor_y)
	elif id == "oficina":
		flicker_light = build_oficina_interior(interior_root, center, floor_y)
		flicker_base = flicker_light.light_energy if flicker_light != null else 0.0

	add_survival_props(interior_root, id, center, floor_y)

	buildings.append({
		"id": id,
		"name": display_name,
		"center": center,
		"door_pos": Vector3(door_x, floor_y, max_z + 0.15),
		"door_style": door_style,
		"door_pivot": door_pivot,
		"door_collider": door_col,
		"door_open": false,
		"door_anim": 0.0,
		"exterior_nodes": exterior_nodes,
		"cutaway_nodes": cutaway_nodes,
		"wall_nodes_by_side": wall_nodes_by_side,
		"roof_nodes": roof_nodes,
		"merged_shell_nodes": merged_shell_nodes,
		"has_cutaway_shell": has_cutaway_shell,
		"interior_root": interior_root,
		"ceiling_node": ceiling_node,
		"min_x": min_x + 0.18,
		"max_x": max_x - 0.18,
		"min_z": min_z + 0.18,
		"max_z": max_z - 0.10,
		"flicker_light": flicker_light,
		"flicker_base": flicker_base,
	})


func setup_glb_interior_gameplay(root: Node3D, id: String, c: Vector3, fy: float) -> OmniLight3D:
	if id == "delegacia":
		add_indoor_light(root, Vector3(c.x - 1.8, fy + 2.9, c.z - 0.5), Color(0.68, 0.84, 1.0), 4.8, 10.5)
		var cell_light := add_indoor_light(root, Vector3(c.x + 2.4, fy + 2.9, c.z - 1.4), Color(0.55, 0.76, 1.0), 3.8, 9.0)
		add_prop(root, Vector3(c.x - 2.3, fy + 0.84, c.z - 2.2), Vector3(0.32, 0.22, 0.24), 4.0, "Caixa de Munição .38", Color(0.28, 0.42, 0.22), true, 0)
		add_prop(root, Vector3(c.x + 1.05, fy, c.z + 1.65), Vector3(0.46, 0.52, 0.46), 7.5, "Cadeira", Color(0.24, 0.30, 0.44), true, 2)
		add_prop(root, Vector3(c.x - 2.4, fy, c.z + 1.65), Vector3(0.48, 0.38, 0.42), 5.0, "Caixa de Arquivos", Color(0.58, 0.52, 0.42), true, 2, "res://assets/textures/plaster_wall.png")
		return cell_light
	if id == "farmacia":
		add_prop(root, Vector3(c.x + 1.1, fy + 1.08, c.z - 1.6), Vector3(0.36, 0.20, 0.26), 3.0, "Kit Médico", Color(0.92, 0.22, 0.22), true, 0)
		add_prop(root, Vector3(c.x - 2.9, fy, c.z + 1.65), Vector3(0.48, 0.40, 0.42), 5.0, "Caixa de Remédios", Color(0.64, 0.54, 0.42), true, 2, "res://assets/textures/plaster_wall.png")
		return null
	if id == "mercado":
		add_indoor_light(root, Vector3(c.x - 1.0, fy + 2.9, c.z + 0.2), Color(1.0, 0.84, 0.56), 4.8, 10.5)
		add_indoor_light(root, Vector3(c.x + 1.4, fy + 2.8, c.z - 1.4), Color(0.62, 0.86, 1.0), 3.6, 9.0)
		add_prop(root, Vector3(c.x + 3.2, fy, c.z + 1.6), Vector3(0.52, 0.40, 0.44), 6.0, "Engradado", Color(0.24, 0.42, 0.72), true, 2)
		add_prop(root, Vector3(c.x - 3.2, fy, c.z - 1.3), Vector3(0.54, 0.44, 0.46), 6.5, "Caixa de Mantimentos", Color(0.58, 0.42, 0.26), true, 2, "res://assets/textures/plaster_wall.png")
		return null
	if id == "oficina":
		var lamp := add_indoor_light(root, Vector3(c.x, fy + 2.85, c.z - 0.2), Color(1.0, 0.78, 0.42), 5.4, 11.5)
		add_prop(root, Vector3(c.x - 2.3, fy, c.z + 1.3), Vector3(0.58, 0.88, 0.58), 32.0, "Tambor de Óleo", Color(0.62, 0.24, 0.18), false, 4, "res://assets/textures/metal_grime.png")
		add_prop(root, Vector3(c.x + 1.95, fy, c.z + 1.35), Vector3(0.36, 0.52, 0.28), 7.0, "Galão de Gasolina", Color(0.84, 0.18, 0.16), true, 3, "res://assets/textures/metal_grime.png")
		add_prop(root, Vector3(c.x - 1.35, fy, c.z - 1.15), Vector3(0.48, 0.34, 0.38), 6.0, "Caixa de Peças", Color(0.44, 0.46, 0.50), true, 2, "res://assets/textures/metal_dumpster.png")
		return lamp
	return null


func build_delegacia_interior(root: Node3D, c: Vector3, fy: float) -> OmniLight3D:
	var m_wood := make_mat("", Color(0.36, 0.25, 0.17), Vector3.ONE, Color.BLACK, 0.0, 0.80)
	var m_steel := make_mat("res://assets/textures/metal_grime.png", Color(0.36, 0.40, 0.44), Vector3(1.0, 1.0, 1.0), Color.BLACK, 0.0, 0.55)
	var m_bar := make_mat("", Color(0.14, 0.16, 0.20), Vector3.ONE, Color.BLACK, 0.0, 0.45)
	var m_wall_part := make_mat("res://assets/textures/plaster_wall.png", Color(0.50, 0.54, 0.58))
	var m_screen := make_mat("", Color(0.14, 0.34, 0.24), Vector3.ONE, Color(0.16, 0.48, 0.32), 0.75)
	var m_tube := make_mat("", Color(0.84, 0.94, 1.0), Vector3.ONE, Color(0.75, 0.90, 1.0), 1.6)
	var m_gun_metal := make_mat("", Color(0.12, 0.13, 0.16), Vector3.ONE, Color.BLACK, 0.0, 0.40)
	var m_gun_wood := make_mat("", Color(0.34, 0.19, 0.10), Vector3.ONE, Color.BLACK, 0.0, 0.72)
	var m_ammo := make_mat("", Color(0.24, 0.36, 0.18), Vector3.ONE, Color.BLACK, 0.0, 0.78)

	# Balcao de recepcao central com monitor CRT antigo
	add_box(root, Vector3(2.8, 1.05, 0.72), Vector3(c.x - 0.1, fy + 0.525, c.z + 0.8), m_wood, true)
	add_box(root, Vector3(2.92, 0.08, 0.82), Vector3(c.x - 0.1, fy + 1.08, c.z + 0.8), m_steel, false)
	add_box(root, Vector3(0.42, 0.36, 0.36), Vector3(c.x + 0.55, fy + 1.30, c.z + 0.76), m_steel, false)
	add_box(root, Vector3(0.32, 0.24, 0.04), Vector3(c.x + 0.55, fy + 1.31, c.z + 0.95), m_screen, false)

	# Divisoria da Sala de Armas (esquerda traseira) com vao aberto
	add_box(root, Vector3(0.18, 2.8, 1.8), Vector3(c.x - 1.5, fy + 1.4, c.z - 2.0), m_wall_part, true)
	add_box(root, Vector3(1.4, 2.8, 0.18), Vector3(c.x - 3.7, fy + 1.4, c.z - 1.1), m_wall_part, true)

	# Arsenal: rack de armas na parede dos fundos + espingarda + revolver + armario + mesa de municao
	add_box(root, Vector3(1.8, 1.3, 0.12), Vector3(c.x - 3.0, fy + 1.55, c.z - 2.82), m_steel, false)
	# Espingarda calibre 12 no suporte
	add_box(root, Vector3(0.95, 0.06, 0.06), Vector3(c.x - 2.85, fy + 1.82, c.z - 2.72), m_gun_metal, false)
	add_box(root, Vector3(0.34, 0.11, 0.07), Vector3(c.x - 3.42, fy + 1.79, c.z - 2.72), m_gun_wood, false)
	# Segunda espingarda / carabina abaixo
	add_box(root, Vector3(0.86, 0.06, 0.06), Vector3(c.x - 2.88, fy + 1.48, c.z - 2.72), m_gun_metal, false)
	add_box(root, Vector3(0.30, 0.10, 0.07), Vector3(c.x - 3.40, fy + 1.45, c.z - 2.72), m_gun_wood, false)
	# Armario de aco do arsenal + mesa com municoes
	add_box(root, Vector3(0.85, 2.05, 0.58), Vector3(c.x - 4.05, fy + 1.025, c.z - 2.55), m_steel, true)
	add_box(root, Vector3(1.45, 0.82, 0.68), Vector3(c.x - 2.75, fy + 0.41, c.z - 2.35), m_wood, true)
	add_box(root, Vector3(0.34, 0.22, 0.24), Vector3(c.x - 3.10, fy + 0.93, c.z - 2.35), m_ammo, false)
	add_box(root, Vector3(0.24, 0.16, 0.18), Vector3(c.x - 2.65, fy + 0.90, c.z - 2.30), make_mat("", Color(0.76, 0.62, 0.22)), false)

	# Celas (direita traseira): parede lateral + grade de ferro com abertura + banco de concreto
	add_box(root, Vector3(0.18, 2.9, 2.2), Vector3(c.x + 1.65, fy + 1.45, c.z - 1.8), m_wall_part, true)
	add_box(root, Vector3(2.8, 0.12, 0.14), Vector3(c.x + 3.05, fy + 2.45, c.z - 0.72), m_bar, false)
	add_box(root, Vector3(2.8, 0.12, 0.14), Vector3(c.x + 3.05, fy + 0.10, c.z - 0.72), m_bar, false)
	for i in range(8):
		var bx := c.x + 1.85 + float(i) * 0.34
		if i == 1 or i == 2:
			continue
		add_box(root, Vector3(0.06, 2.42, 0.06), Vector3(bx, fy + 1.25, c.z - 0.72), m_bar, false)
	add_col_box(root, Vector3(1.65, 2.4, 0.18), Vector3(c.x + 3.55, fy + 1.2, c.z - 0.72))
	add_box(root, Vector3(1.85, 0.46, 0.62), Vector3(c.x + 3.45, fy + 0.23, c.z - 2.52), m_steel, true)

	# Luminarias fluorescentes + luzes internas
	add_box(root, Vector3(1.4, 0.08, 0.18), Vector3(c.x - 1.8, fy + 3.4, c.z - 0.6), m_tube, false)
	add_box(root, Vector3(1.4, 0.08, 0.18), Vector3(c.x + 2.4, fy + 3.4, c.z - 1.5), m_tube, false)
	add_indoor_light(root, Vector3(c.x - 1.8, fy + 2.9, c.z - 0.5), Color(0.68, 0.84, 1.0), 4.6, 10.0)
	var cell_light := add_indoor_light(root, Vector3(c.x + 2.4, fy + 2.9, c.z - 1.4), Color(0.55, 0.76, 1.0), 3.6, 8.5)

	# Props interativos (empurraveis, pegaveis e quebraveis)
	add_prop(root, Vector3(c.x - 2.25, fy + 0.84, c.z - 2.25), Vector3(0.32, 0.22, 0.24), 4.0, "Caixa de Munição .38", Color(0.28, 0.42, 0.22), true, 0)
	add_prop(root, Vector3(c.x + 1.05, fy, c.z + 1.45), Vector3(0.46, 0.52, 0.46), 7.5, "Cadeira", Color(0.24, 0.30, 0.44), true, 2)
	add_prop(root, Vector3(c.x - 2.4, fy, c.z + 1.55), Vector3(0.48, 0.38, 0.42), 5.0, "Caixa de Arquivos", Color(0.58, 0.52, 0.42), true, 2, "res://assets/textures/plaster_wall.png")
	return cell_light


func build_farmacia_interior(root: Node3D, c: Vector3, fy: float) -> void:
	var m_shelf := make_mat("", Color(0.76, 0.80, 0.78), Vector3.ONE, Color.BLACK, 0.0, 0.70)
	var m_counter := make_mat("", Color(0.20, 0.44, 0.36), Vector3.ONE, Color.BLACK, 0.0, 0.65)
	var m_glass := make_mat("", Color(0.42, 0.72, 0.76), Vector3.ONE, Color.BLACK, 0.0, 0.22)
	var box_cols := [Color(0.82, 0.24, 0.24), Color(0.24, 0.54, 0.82), Color(0.88, 0.88, 0.86), Color(0.24, 0.64, 0.40)]

	# Balcao de vidro no fundo + armario de remedios controlados
	add_box(root, Vector3(5.2, 1.02, 0.72), Vector3(c.x, fy + 0.51, c.z - 1.65), m_counter, true)
	add_box(root, Vector3(5.1, 0.36, 0.64), Vector3(c.x, fy + 1.18, c.z - 1.65), m_glass, false)
	add_box(root, Vector3(5.6, 2.2, 0.46), Vector3(c.x, fy + 1.1, c.z - 2.65), m_shelf, true)

	# 2 gondolas centrais com caixinhas de remedio
	for gx in [c.x - 1.75, c.x + 0.25]:
		add_box(root, Vector3(0.55, 1.55, 2.1), Vector3(gx, fy + 0.775, c.z + 0.55), m_shelf, true)
		for row in range(3):
			for col_i in range(4):
				var bc: Color = box_cols[(row * 3 + col_i) % box_cols.size()]
				var pz := c.z - 0.25 + float(col_i) * 0.48
				var py := fy + 0.45 + float(row) * 0.44
				add_box(root, Vector3(0.60, 0.18, 0.28), Vector3(gx, py, pz), make_mat("", bc), false)

	# Sem luminarias internas: a farmacia fica no breu, iluminada so pela lanterna e pela rua

	# Kit medico + caixas de estoque pegaveis/quebraveis
	add_prop(root, Vector3(c.x + 1.25, fy + 1.38, c.z - 1.62), Vector3(0.36, 0.20, 0.26), 3.0, "Kit Médico", Color(0.92, 0.22, 0.22), true, 0)
	add_prop(root, Vector3(c.x - 3.1, fy, c.z + 1.55), Vector3(0.48, 0.40, 0.42), 5.0, "Caixa de Remédios", Color(0.64, 0.54, 0.42), true, 2, "res://assets/textures/plaster_wall.png")
	add_prop(root, Vector3(c.x + 2.75, fy, c.z + 0.15), Vector3(0.46, 0.38, 0.40), 4.5, "Caixa de Remédios", Color(0.60, 0.50, 0.38), true, 2, "res://assets/textures/plaster_wall.png")


func build_mercado_interior(root: Node3D, c: Vector3, fy: float) -> void:
	var m_shelf := make_mat("", Color(0.64, 0.24, 0.18), Vector3.ONE, Color.BLACK, 0.0, 0.72)
	var m_counter := make_mat("", Color(0.42, 0.30, 0.20), Vector3.ONE, Color.BLACK, 0.0, 0.78)
	var m_freezer := make_mat("", Color(0.76, 0.80, 0.84), Vector3.ONE, Color.BLACK, 0.0, 0.48)
	var m_cold := make_mat("", Color(0.46, 0.80, 1.0), Vector3.ONE, Color(0.38, 0.72, 1.0), 0.95)
	var m_lamp := make_mat("", Color(1.0, 0.88, 0.62), Vector3.ONE, Color(1.0, 0.84, 0.50), 1.5)
	var prod_cols := [Color(0.86, 0.68, 0.20), Color(0.78, 0.24, 0.20), Color(0.24, 0.58, 0.30), Color(0.28, 0.46, 0.78)]

	# Balcao do caixa a esquerda da entrada + registradora
	add_box(root, Vector3(1.85, 1.0, 0.75), Vector3(c.x - 2.6, fy + 0.5, c.z + 1.5), m_counter, true)
	add_box(root, Vector3(0.42, 0.28, 0.36), Vector3(c.x - 2.5, fy + 1.14, c.z + 1.48), make_mat("", Color(0.26, 0.28, 0.30)), false)

	# 2 corredores de gondolas abastecidas
	for gx in [c.x - 1.35, c.x + 1.65]:
		add_box(root, Vector3(0.62, 1.65, 2.45), Vector3(gx, fy + 0.825, c.z - 0.15), m_shelf, true)
		for row in range(3):
			for idx in range(5):
				if (row + idx) % 4 == 1:
					continue
				var pc: Color = prod_cols[(row * 2 + idx) % prod_cols.size()]
				add_box(root, Vector3(0.68, 0.22, 0.30), Vector3(gx, fy + 0.46 + float(row) * 0.46, c.z - 1.05 + float(idx) * 0.45), make_mat("", pc), false)

	# Freezer de bebidas iluminado no fundo
	add_box(root, Vector3(3.4, 2.05, 0.75), Vector3(c.x + 0.4, fy + 1.025, c.z - 2.52), m_freezer, true)
	add_box(root, Vector3(3.1, 1.35, 0.08), Vector3(c.x + 0.4, fy + 1.20, c.z - 2.12), m_cold, false)

	# Iluminacao quente de mercado + brilho azulado do freezer
	add_box(root, Vector3(1.2, 0.08, 0.18), Vector3(c.x - 1.2, fy + 3.4, c.z), m_lamp, false)
	add_box(root, Vector3(1.2, 0.08, 0.18), Vector3(c.x + 1.8, fy + 3.4, c.z), m_lamp, false)
	add_indoor_light(root, Vector3(c.x - 1.0, fy + 2.9, c.z + 0.2), Color(1.0, 0.84, 0.56), 4.8, 10.0)
	add_indoor_light(root, Vector3(c.x + 1.4, fy + 2.8, c.z - 1.4), Color(0.62, 0.86, 1.0), 3.4, 8.5)

	# Engradados e mantimentos pegaveis/quebraveis
	add_prop(root, Vector3(c.x + 3.25, fy, c.z + 1.45), Vector3(0.52, 0.40, 0.44), 6.0, "Engradado", Color(0.24, 0.42, 0.72), true, 2)
	add_prop(root, Vector3(c.x + 3.30, fy + 0.42, c.z + 1.45), Vector3(0.50, 0.38, 0.42), 5.5, "Engradado", Color(0.76, 0.24, 0.22), true, 2)
	add_prop(root, Vector3(c.x - 3.35, fy, c.z - 1.45), Vector3(0.54, 0.44, 0.46), 6.5, "Caixa de Mantimentos", Color(0.58, 0.42, 0.26), true, 2, "res://assets/textures/plaster_wall.png")


func build_oficina_interior(root: Node3D, c: Vector3, fy: float) -> OmniLight3D:
	var m_bench := make_mat("res://assets/textures/metal_grime.png", Color(0.36, 0.34, 0.32))
	var m_red := make_mat("", Color(0.72, 0.18, 0.16), Vector3.ONE, Color.BLACK, 0.0, 0.55)
	var m_oil := make_mat("", Color(0.05, 0.05, 0.06), Vector3.ONE, Color.BLACK, 0.0, 0.22)
	var m_tire := make_mat("", Color(0.11, 0.11, 0.13), Vector3.ONE, Color.BLACK, 0.0, 0.90)
	var m_bulb := make_mat("", Color(1.0, 0.82, 0.46), Vector3.ONE, Color(1.0, 0.76, 0.36), 1.8)

	# Manchas de oleo no piso de cimento
	add_box(root, Vector3(1.8, 0.02, 1.3), Vector3(c.x - 0.3, fy + 0.055, c.z + 0.3), m_oil, false)
	add_box(root, Vector3(1.1, 0.02, 0.9), Vector3(c.x + 0.9, fy + 0.055, c.z - 0.4), m_oil, false)

	# Bancada pesada de ferramentas no fundo + carrinho vermelho de mecanico
	add_box(root, Vector3(4.2, 0.95, 0.82), Vector3(c.x - 0.4, fy + 0.475, c.z - 2.45), m_bench, true)
	add_box(root, Vector3(3.6, 0.92, 0.08), Vector3(c.x - 0.4, fy + 1.55, c.z - 2.82), make_mat("", Color(0.24, 0.24, 0.26)), false)
	add_box(root, Vector3(0.95, 1.15, 0.62), Vector3(c.x + 2.55, fy + 0.575, c.z - 2.45), m_red, true)

	# Prateleira de pecas a esquerda + pilhas de pneus a direita
	add_box(root, Vector3(0.68, 1.95, 2.4), Vector3(c.x - 3.65, fy + 0.975, c.z - 0.4), m_bench, true)
	for i in range(3):
		add_box(root, Vector3(0.68, 0.24, 0.68), Vector3(c.x + 3.45, fy + 0.14 + float(i) * 0.25, c.z + 0.45), m_tire, i == 0)
	for i in range(2):
		add_box(root, Vector3(0.68, 0.24, 0.68), Vector3(c.x + 3.45, fy + 0.14 + float(i) * 0.25, c.z - 0.45), m_tire, i == 0)

	# Lampada pendente industrial quente
	add_box(root, Vector3(0.06, 0.9, 0.06), Vector3(c.x, fy + 3.55, c.z - 0.2), m_tire, false)
	add_box(root, Vector3(0.42, 0.18, 0.42), Vector3(c.x, fy + 3.05, c.z - 0.2), m_bulb, false)
	var lamp := add_indoor_light(root, Vector3(c.x, fy + 2.85, c.z - 0.2), Color(1.0, 0.78, 0.42), 5.2, 11.0)

	# Tambores pesados (empurraveis) + galao + caixa de pecas + pneu solto
	add_prop(root, Vector3(c.x - 2.55, fy, c.z - 1.55), Vector3(0.58, 0.88, 0.58), 32.0, "Tambor de Óleo", Color(0.18, 0.36, 0.58), false, 4, "res://assets/textures/metal_grime.png")
	add_prop(root, Vector3(c.x - 2.55, fy, c.z + 1.15), Vector3(0.58, 0.88, 0.58), 32.0, "Tambor de Óleo", Color(0.62, 0.24, 0.18), false, 4, "res://assets/textures/metal_grime.png")
	add_prop(root, Vector3(c.x + 1.95, fy, c.z + 1.25), Vector3(0.36, 0.52, 0.28), 7.0, "Galão de Gasolina", Color(0.84, 0.18, 0.16), true, 3, "res://assets/textures/metal_grime.png")
	add_prop(root, Vector3(c.x - 1.35, fy, c.z - 1.25), Vector3(0.48, 0.34, 0.38), 6.0, "Caixa de Peças", Color(0.44, 0.46, 0.50), true, 2, "res://assets/textures/metal_dumpster.png")
	add_prop(root, Vector3(c.x + 2.25, fy, c.z - 0.75), Vector3(0.64, 0.24, 0.64), 9.0, "Pneu", Color(0.13, 0.13, 0.15), true, 3)
	return lamp


func find_nearby_door(player_pos: Vector3) -> Dictionary:
	var best: Dictionary = {}
	var best_dist := DOOR_INTERACT_RANGE
	for b in buildings:
		var dp: Vector3 = b["door_pos"]
		var d := Vector2(player_pos.x - dp.x, player_pos.z - dp.z).length()
		if d < best_dist:
			best_dist = d
			best = b
	return best


func get_door_prompt(player_pos: Vector3) -> String:
	var b := find_nearby_door(player_pos)
	if b.is_empty():
		return ""
	var action := "Fechar" if bool(b["door_open"]) else "Abrir"
	return "[E] %s %s" % [action, str(b["name"])]


func try_interact_door(player_pos: Vector3) -> bool:
	var b := find_nearby_door(player_pos)
	if b.is_empty():
		return false
	b["door_open"] = not bool(b["door_open"])
	var col: CollisionShape3D = b["door_collider"]
	col.disabled = bool(b["door_open"])
	var sound := "shutter_open" if str(b["door_style"]) == "shutter" else ("door_open" if bool(b["door_open"]) else "door_close")
	if door_streams.has(sound):
		door_sound.stream = door_streams[sound]
		door_sound.pitch_scale = 0.8 if sound == "shutter_open" and not bool(b["door_open"]) else 1.0
		door_sound.play()
	return true


func is_inside_any(pos: Vector3) -> bool:
	for b in buildings:
		if pos.x >= float(b["min_x"]) and pos.x <= float(b["max_x"]) and pos.z >= float(b["min_z"]) and pos.z <= float(b["max_z"]):
			return true
	return false


func update_state(player_pos: Vector3, camera_pos: Vector3, iso_mode: bool, delta: float) -> void:
	flicker_time += delta
	var inside_id := ""
	var inside_name := ""
	for b in buildings:
		var is_in := (
			player_pos.x >= float(b["min_x"])
			and player_pos.x <= float(b["max_x"])
			and player_pos.z >= float(b["min_z"])
			and player_pos.z <= float(b["max_z"])
		)
		if is_in:
			inside_id = str(b["id"])
			inside_name = str(b["name"])

		var want_open := bool(b["door_open"])
		var anim_v := move_toward(float(b["door_anim"]), 1.0 if want_open else 0.0, delta * 4.5)
		b["door_anim"] = anim_v
		var dp: Node3D = b["door_pivot"]
		if str(b["door_style"]) == "shutter":
			dp.position.y = float(b["center"].y) + anim_v * 2.25
		else:
			dp.rotation.y = -anim_v * deg_to_rad(102.0)

		# Cutaway consistente: casca oca mantem a fachada real intacta e so esconde Cutaway_* dentro em modo isometrico
		var show_interior := is_in or want_open
		var interior_root: Node3D = b["interior_root"]
		if bool(b["has_cutaway_shell"]):
			interior_root.visible = true
			var facing_sides := camera_facing_sides(player_pos, camera_pos)
			var walls_by_side: Dictionary = b["wall_nodes_by_side"]
			for side in walls_by_side:
				for wall in walls_by_side[side]:
					if wall != null and is_instance_valid(wall):
						wall.visible = not (is_in and facing_sides.has(side))
			for wall in b["merged_shell_nodes"]:
				if wall != null and is_instance_valid(wall):
					wall.visible = not is_in
			for roof in b["roof_nodes"]:
				if roof != null and is_instance_valid(roof):
					roof.visible = not is_in
		else:
			interior_root.visible = show_interior
			var ceiling_node: Node3D = b["ceiling_node"]
			ceiling_node.visible = show_interior and not iso_mode
			for ext in b["exterior_nodes"]:
				if ext != null and is_instance_valid(ext):
					ext.visible = not show_interior

		var fl: OmniLight3D = b["flicker_light"]
		if fl != null and (bool(b["has_cutaway_shell"]) or show_interior):
			var base_e := float(b["flicker_base"])
			var pulse := sin(flicker_time * 13.0) * sin(flicker_time * 4.7)
			fl.light_energy = base_e * (0.42 if pulse > 0.84 else 1.0)

	if inside_id != current_building_id:
		current_building_id = inside_id
		current_building_name = inside_name
		location_changed.emit(current_building_name)

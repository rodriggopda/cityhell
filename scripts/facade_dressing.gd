class_name FacadeDressing
extends RefCounted

# Repinta a fachada de um predio modular pela biblioteca de materiais (por nome de material)
# e acrescenta os detalhes de rua: porta de vidro e portao de grade.

const SHADER := preload("res://shaders/hibit_toon.gdshader")
const LIB := "res://assets/textures/materials/"


static func surface_mat(tex_name: String, tint: Color, scale: float, rough: float = 0.9, emit: Color = Color.BLACK, emit_energy: float = 0.0) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = SHADER
	var tex: Texture2D = load(LIB + tex_name) if tex_name != "" else null
	m.set_shader_parameter("has_albedo_tex", tex != null)
	if tex != null:
		m.set_shader_parameter("albedo_tex", tex)
	m.set_shader_parameter("albedo_color", tint)
	m.set_shader_parameter("use_triplanar", tex != null)
	m.set_shader_parameter("uv_scale", Vector3(scale, scale, scale))
	m.set_shader_parameter("emission_color", emit)
	m.set_shader_parameter("emission_energy", emit_energy)
	m.set_shader_parameter("roughness_val", rough)
	m.set_shader_parameter("color_posterize", 12.0)
	return m


# Troca cada superficie cujo material tem o nome do dicionario
static func repaint(node: Node, by_name: Dictionary) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh != null:
			for s in range(mi.mesh.get_surface_count()):
				var src := mi.mesh.surface_get_material(s)
				if src != null and by_name.has(src.resource_name):
					mi.set_surface_override_material(s, by_name[src.resource_name])
	for child in node.get_children():
		repaint(child, by_name)


static func box(parent: Node3D, size: Vector3, pos: Vector3, mat: Material, node_name: String) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	mi.name = node_name
	parent.add_child(mi)
	return mi


# Mini Mercado: reboco rosa sujo, base de tijolo, placa branca desbotada, toldo escuro
static func dress_mercado(root: Node3D) -> void:
	var wall := surface_mat("reboco_pintado.png", Color(0.96, 0.80, 0.88), 0.5, 0.95)
	var base := surface_mat("tijolo.png", Color(0.74, 0.62, 0.64), 0.5, 0.95)
	var trim := surface_mat("metal_pintado.png", Color(0.42, 0.36, 0.38), 0.5, 0.8)
	var awning := surface_mat("lataria.png", Color(0.30, 0.24, 0.26), 0.5, 0.85)
	var board := surface_mat("reboco_pintado.png", Color(1.12, 1.08, 0.98), 0.5, 0.9)
	var letters := surface_mat("", Color(0.30, 0.16, 0.14), 1.0, 0.9)
	var roof := surface_mat("calcada.png", Color(0.78, 0.80, 0.90), 0.5, 0.9, Color(0.10, 0.12, 0.18), 0.5)
	repaint(root, {
		"mk_wall": wall, "mk_base": base, "mk_trim": trim, "mk_awning": awning,
		"mk_sign_bg": board, "mk_sign_txt": letters, "mk_roof": roof,
	})

	# A cornija cobre o telhado inteiro visto de cima: recebe o mesmo concreto claro
	var cornice := root.find_child("Cutaway_Roof_cornice", true, false) as MeshInstance3D
	if cornice != null:
		cornice.material_override = roof

	# Grades de ferro nas duas vitrines (a porta ja vem do sistema de interiores)
	var iron := surface_mat("", Color(0.10, 0.10, 0.11), 1.0, 0.7)
	for cx in [-2.35, 2.35]:
		var grille := Node3D.new()
		grille.name = "Fachada_Grade"
		grille.position = Vector3(cx, 0.0, 3.14)
		root.add_child(grille)
		for i in range(9):
			box(grille, Vector3(0.03, 1.44, 0.03), Vector3(-0.96 + i * 0.24, 1.6, 0.0), iron, "barra_%d" % i)
		for ry in [0.9, 1.6, 2.3]:
			box(grille, Vector3(2.1, 0.04, 0.04), Vector3(0.0, ry, 0.0), iron, "trilho")


# Luz do poste caindo em cone sobre a fachada e a calcada, como na arte conceitual
static func add_lamp_wash(parent: Node3D, head: Vector3, target: Vector3, energy: float = 14.0) -> SpotLight3D:
	var l := SpotLight3D.new()
	l.position = head
	l.light_color = Color(1.0, 0.76, 0.42)
	l.light_energy = energy
	l.spot_range = 13.0
	l.spot_angle = 34.0
	l.spot_attenuation = 0.8
	parent.add_child(l)
	l.look_at(target, Vector3.UP)
	return l

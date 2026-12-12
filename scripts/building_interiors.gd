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


## Cidade (City) onde os interiores ficam na cena; definido pelo alley_demo antes de registrar
var scene_root: Node3D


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


## Liga um predio aos nos que ja estao na cena da cidade (Interiors/Col_<id>, Interior_<id>).
## A geometria, colisores, portas, props e luzes sao editaveis em scenes/world/city_static.tscn.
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
	var col_root := scene_root.get_node_or_null("Interiors/Col_" + id) as Node3D
	var interior_root := scene_root.get_node_or_null("Interiors/Interior_" + id) as Node3D
	if col_root == null or interior_root == null:
		push_error("Interior '%s' nao esta na cena da cidade (scenes/world/city_static.tscn)" % id)
		return
	var hw := size.x * 0.5
	var hd := size.z * 0.5
	var floor_y := center.y
	var min_x := center.x - hw
	var max_x := center.x + hw
	var min_z := center.z - hd
	var max_z := center.z + hd
	var door_col := col_root.get_node("DoorBody_" + id + "/DoorCol") as CollisionShape3D
	var door_pivot := scene_root.find_child("DoorPivot_" + id, true, false) as Node3D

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

	# Interior visivel atraves de janelas/portas quando a casca externa e oca
	interior_root.visible = has_cutaway_shell
	# Materiais do .glb (interior e props com modelo) recebem o shader hi-bit em runtime
	dress_interior_glb(interior_root, id != "farmacia")

	var flicker_light := interior_root.find_child("Flicker_" + id, true, false) as OmniLight3D
	var flicker_base := flicker_light.light_energy if flicker_light != null else 0.0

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
		"ceiling_node": interior_root.get_node("Ceiling_" + id),
		"min_x": min_x + 0.18,
		"max_x": max_x - 0.18,
		"min_z": min_z + 0.18,
		"max_z": max_z - 0.10,
		"flicker_light": flicker_light,
		"flicker_base": flicker_base,
	})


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

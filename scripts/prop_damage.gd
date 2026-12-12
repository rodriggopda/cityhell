class_name PropDamage
extends RefCounted
# Dano, feedback e destruicao de props e veiculos do grupo "breakable".
# Metas do alvo: hp, max_hp, surface (wood/metal/glass/trash), kind (prop/vehicle), debris_color, debris_count.

const HIBIT_SHADER := preload("res://shaders/hibit_toon.gdshader")
const HIT_SOUND := {"wood": "hit_wood", "metal": "hit_metal", "glass": "hit_glass", "trash": "hit_trash"}
const BREAK_SOUND := {"wood": "break_wood", "metal": "break_metal", "glass": "break_glass", "trash": "break_wood"}
const SOUND_PITCH := {"trash": 0.62}
const GLASS_COLOR := Color(0.62, 0.84, 0.90)
const WOOD_LABELS := ["banco", "caixote", "cadeira", "engradado", "arquivos", "mantimentos", "remédios"]
const METAL_LABELS := ["tambor", "galão", "peças", "lixeira", "caçamba", "moto"]
const TRASH_LABELS := ["pneu", "saco", "cone"]

static var streams := {}


static func setup(node: Node3D, hp: float, surface: String, tint: Color, debris: int = 5, kind: String = "prop") -> void:
	node.add_to_group("breakable")
	node.set_meta("hp", hp)
	node.set_meta("max_hp", hp)
	node.set_meta("surface", surface)
	node.set_meta("kind", kind)
	node.set_meta("debris_color", tint)
	node.set_meta("debris_count", debris)


static func guess_surface(label: String, tex_path: String = "") -> String:
	var l := label.to_lower()
	for w in TRASH_LABELS:
		if w in l:
			return "trash"
	for w in WOOD_LABELS:
		if w in l:
			return "wood"
	for w in METAL_LABELS:
		if w in l:
			return "metal"
	return "metal" if "metal" in tex_path else "wood"


static func sfx(host: Node, sound: String, vol: float = -4.0, pitch: float = 1.0) -> void:
	if not streams.has(sound):
		var path := "res://assets/audio/%s.wav" % sound
		streams[sound] = load(path) if ResourceLoader.exists(path) else null
	var stream: AudioStream = streams[sound]
	if stream == null or not host.is_inside_tree():
		return
	var p := AudioStreamPlayer.new()
	p.stream = stream
	p.volume_db = vol
	p.pitch_scale = pitch * randf_range(0.94, 1.06)
	host.get_tree().root.add_child(p)
	p.finished.connect(p.queue_free)
	p.play()


static func shape_of(node: Node) -> CollisionShape3D:
	for c in node.get_children():
		if c is CollisionShape3D:
			return c
	return null


static func center(node: Node3D) -> Vector3:
	var cs := shape_of(node)
	return cs.global_position if cs != null else node.global_position


## Ponto da caixa de colisao mais proximo de p (carros grandes contam pela lataria, nao pelo centro).
static func closest_point(node: Node3D, p: Vector3) -> Vector3:
	var cs := shape_of(node)
	if cs == null or not cs.shape is BoxShape3D:
		return node.global_position
	var half := (cs.shape as BoxShape3D).size * 0.5
	var local := cs.global_transform.affine_inverse() * p
	return cs.global_transform * local.clamp(-half, half)


static func visual_of(node: Node3D) -> Node3D:
	if node.has_meta("visual"):
		return node.get_meta("visual")
	for c in node.get_children():
		if c is Node3D and not c is CollisionShape3D and not c is CPUParticles3D:
			node.set_meta("visual", c)
			return c
	return node


static func overlay_mat(color: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.albedo_color = color
	return m


static func set_overlay(vis: Node3D, mat: Material) -> void:
	for m in vis.find_children("*", "MeshInstance3D", true, false):
		(m as MeshInstance3D).material_overlay = mat


static func fx_mat(node: Node3D) -> StandardMaterial3D:
	if not node.has_meta("flash_mat"):
		node.set_meta("flash_mat", overlay_mat(Color(1, 1, 1, 0)))
	return node.get_meta("flash_mat")


## Flash branco e tremida curta no visual do alvo.
static func feedback(node: Node3D, strength: float = 1.0) -> void:
	var vis := visual_of(node)
	if not vis.is_inside_tree():
		return
	var mat := fx_mat(node)
	set_overlay(vis, mat)
	if not vis.has_meta("rest_pos"):
		vis.set_meta("rest_pos", vis.position)
	var rest: Vector3 = vis.get_meta("rest_pos")
	if node.has_meta("fx_tween"):
		var old: Tween = node.get_meta("fx_tween")
		if old != null and old.is_valid():
			old.kill()
	var amp := 0.035 * strength
	var tw := vis.create_tween().set_parallel(true)
	node.set_meta("fx_tween", tw)
	tw.tween_property(mat, "albedo_color", node.get_meta("rest_color", Color(1, 1, 1, 0)), 0.18).from(Color(1, 1, 1, 0.5 * strength))
	tw.tween_method(func(t: float) -> void:
		vis.position = rest + Vector3(sin(t * 55.0), 0.0, cos(t * 47.0)) * amp * (1.0 - t)
	, 0.0, 1.0, 0.22)
	tw.chain().tween_callback(func() -> void: vis.position = rest)


static func particles(mesh_size: Vector3, color: Color, amount: int, life: float) -> CPUParticles3D:
	var p := CPUParticles3D.new()
	var m := BoxMesh.new()
	m.size = mesh_size
	m.material = overlay_mat(color)
	p.mesh = m
	p.amount = amount
	p.lifetime = life
	return p


## Jato unico de particulas: spark (faiscas), glass (estilhacos de vidro) ou shard (lascas da cor do material).
static func burst(host: Node, pos: Vector3, kind: String, tint: Color = Color.WHITE, amount: int = 12, dir: Vector3 = Vector3.UP) -> void:
	if not host.is_inside_tree():
		return
	var p: CPUParticles3D
	match kind:
		"spark":
			p = particles(Vector3(0.035, 0.035, 0.09), Color(1.0, 0.78, 0.32), amount, 0.4)
			p.initial_velocity_min = 2.5
			p.initial_velocity_max = 5.5
		"glass":
			p = particles(Vector3(0.07, 0.015, 0.06), Color(GLASS_COLOR, 0.85), amount, 1.2)
			p.initial_velocity_min = 2.0
			p.initial_velocity_max = 5.0
		_:
			p = particles(Vector3(0.06, 0.04, 0.05), tint, amount, 0.9)
			p.initial_velocity_min = 1.5
			p.initial_velocity_max = 4.0
	p.one_shot = true
	p.explosiveness = 0.95
	p.direction = (dir + Vector3.UP).normalized()
	p.spread = 65.0
	p.gravity = Vector3(0.0, -12.0, 0.0)
	p.angular_velocity_min = -540.0
	p.angular_velocity_max = 540.0
	host.add_child(p)
	p.global_position = pos
	p.emitting = true
	host.get_tree().create_timer(p.lifetime + 0.5).timeout.connect(p.queue_free)


## Fumaca escura continua presa ao veiculo.
static func smoke(node: Node3D, heavy: bool) -> void:
	var p: CPUParticles3D = node.get_meta("smoke") if node.has_meta("smoke") else null
	if p == null or not is_instance_valid(p):
		p = CPUParticles3D.new()
		var m := SphereMesh.new()
		m.radius = 0.16
		m.height = 0.32
		var mat := overlay_mat(Color.WHITE)
		mat.vertex_color_use_as_albedo = true
		m.material = mat
		p.mesh = m
		var ramp := Gradient.new()
		ramp.set_color(0, Color(0.10, 0.09, 0.09, 0.62))
		ramp.set_color(1, Color(0.16, 0.15, 0.15, 0.0))
		p.color_ramp = ramp
		var grow := Curve.new()
		grow.add_point(Vector2(0.0, 0.5))
		grow.add_point(Vector2(1.0, 1.9))
		p.scale_amount_curve = grow
		p.lifetime = 2.4
		p.direction = Vector3.UP
		p.spread = 14.0
		p.gravity = Vector3(0.35, 0.9, 0.0)
		p.initial_velocity_min = 0.4
		p.initial_velocity_max = 0.9
		p.position = node.get_meta("smoke_local", Vector3(0.0, 0.3, 0.0))
		node.add_child(p)
		node.set_meta("smoke", p)
	p.amount = 34 if heavy else 14
	p.emitting = true


static func spawn_chunks(host: Node, origin: Vector3, tint: Color, count: int, dir: Vector3, size_mult: float = 1.0, speed_mult: float = 1.0) -> void:
	var mat := ShaderMaterial.new()
	mat.shader = HIBIT_SHADER
	mat.set_shader_parameter("has_albedo_tex", false)
	mat.set_shader_parameter("albedo_color", tint)
	mat.set_shader_parameter("roughness_val", 0.85)
	mat.set_shader_parameter("color_posterize", 12.0)
	for i in range(count):
		var chunk := RigidBody3D.new()
		chunk.mass = 1.2
		chunk.linear_damp = 0.5
		chunk.angular_damp = 0.6
		var sz := Vector3(randf_range(0.14, 0.28), randf_range(0.08, 0.18), randf_range(0.12, 0.26)) * size_mult
		var col := CollisionShape3D.new()
		var shp := BoxShape3D.new()
		shp.size = sz
		col.shape = shp
		chunk.add_child(col)
		var mi := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = sz
		mi.mesh = bm
		mi.material_override = mat
		chunk.add_child(mi)
		host.add_child(chunk)
		chunk.global_position = origin + Vector3(randf_range(-0.22, 0.22), randf_range(0.0, 0.28), randf_range(-0.22, 0.22)) * size_mult
		chunk.linear_velocity = (dir * randf_range(2.2, 5.2) + Vector3(randf_range(-1.8, 1.8), randf_range(2.2, 4.4), randf_range(-1.8, 1.8))) * speed_mult
		chunk.angular_velocity = Vector3(randf_range(-8.0, 8.0), randf_range(-8.0, 8.0), randf_range(-8.0, 8.0))
		host.get_tree().create_timer(7.0).timeout.connect(chunk.queue_free)


## Aplica dano. fist: soco rende metade em metal. Retorna true quando o alvo quebrou. Veiculos nunca quebram: so acumulam dano estrutural.
static func hit(node: Node3D, damage: float, dir: Vector3, push: float, point: Vector3, fist: bool = false) -> bool:
	var surface := str(node.get_meta("surface", "wood"))
	if fist and surface == "metal":
		damage *= 0.5
	var hp := float(node.get_meta("hp", 1.0)) - damage
	node.set_meta("hp", hp)
	if node is RigidBody3D:
		var rb := node as RigidBody3D
		rb.apply_central_impulse(dir * clampf(26.0 / maxf(rb.mass, 3.0), 1.6, 8.5) * push + Vector3(0.0, 2.2, 0.0))
	var host := node.get_parent()
	if str(node.get_meta("kind", "prop")) == "vehicle":
		return vehicle_hit(node, host, hp, dir, point)
	if hp <= 0.0:
		destroy(node, host, dir)
		return true
	feedback(node, 0.8 + damage * 0.3)
	sfx(node, HIT_SOUND[surface], -3.0, SOUND_PITCH.get(surface, 1.0))
	burst(host, point, "spark" if surface == "metal" else "shard", node.get_meta("debris_color", Color.GRAY), 8, dir)
	return false


static func destroy(node: Node3D, host: Node, dir: Vector3) -> void:
	var surface := str(node.get_meta("surface", "wood"))
	var pos := center(node)
	var tint: Color = node.get_meta("debris_color", Color(0.45, 0.36, 0.26))
	node.remove_from_group("breakable")
	node.remove_from_group("movable_prop")
	node.remove_from_group("grabbable")
	sfx(node, BREAK_SOUND[surface], -1.0, SOUND_PITCH.get(surface, 1.0))
	if host != null:
		var big := surface == "glass"
		spawn_chunks(host, pos, GLASS_COLOR if big else tint, clampi(int(node.get_meta("debris_count", 5)), 3, 9), dir, 0.55 if big else 1.0)
		burst(host, pos, "glass" if surface == "glass" else "shard", tint, 16, dir)
		if surface == "metal":
			burst(host, pos, "spark", tint, 10, dir)
	set_overlay(visual_of(node), null)
	node.queue_free()


## Estados estruturais do veiculo: intacto > 65% > amassado > 30% > danificado. Nunca some nem vira sucata.
const VEHICLE_DENT := 0.65
const VEHICLE_WRECK := 0.30
const VEHICLE_LOOK := {
	"amassado": {"color": Color(0.05, 0.04, 0.04, 0.22), "squash": 0.97, "tilt": 0.02},
	"danificado": {"color": Color(0.03, 0.025, 0.025, 0.46), "squash": 0.93, "tilt": 0.04},
}


static func vehicle_state(node: Node3D) -> String:
	return str(node.get_meta("damage_state", "intacto"))


static func vehicle_hit(node: Node3D, host: Node, hp: float, dir: Vector3, point: Vector3) -> bool:
	var max_hp := maxf(float(node.get_meta("max_hp", 1.0)), 0.01)
	hp = maxf(hp, 0.0)
	node.set_meta("hp", hp)
	var ratio := hp / max_hp
	var state := "danificado" if ratio <= VEHICLE_WRECK else ("amassado" if ratio <= VEHICLE_DENT else "intacto")
	var changed := state != vehicle_state(node)
	if changed:
		node.set_meta("damage_state", state)
		set_vehicle_look(node, state)
	feedback(node, 1.1)
	burst(host, point, "spark", Color.WHITE, 10, dir)
	sfx(node, "hit_metal", -3.0, 0.8)
	if randf() < 0.4 or changed:
		sfx(node, "hit_glass", -8.0)
	if changed:
		burst(host, center(node) + Vector3(0.0, 0.5, 0.0), "glass", Color.WHITE, 22, Vector3.UP)
		sfx(node, "break_glass", -6.0, 1.15)
		if state == "danificado":
			node.set_meta("smoking", true)
			smoke(node, false)
	return false


## Escurece e amassa levemente o visual. O flash de impacto volta para esta cor em vez de apagar.
static func set_vehicle_look(node: Node3D, state: String) -> void:
	var look: Dictionary = VEHICLE_LOOK[state]
	node.set_meta("rest_color", look["color"])
	var mat := fx_mat(node)
	mat.albedo_color = look["color"]
	var vis := visual_of(node)
	set_overlay(vis, mat)
	if vis.is_inside_tree():
		var tw := vis.create_tween().set_parallel(true)
		tw.tween_property(vis, "scale:y", float(look["squash"]), 0.3).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
		tw.tween_property(vis, "rotation:x", float(look["tilt"]), 0.3)

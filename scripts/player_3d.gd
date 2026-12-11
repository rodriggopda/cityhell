extends CharacterBody3D
class_name Player3D

const WALK_SPEED := 3.8
const SPRINT_SPEED := 6.4
const GRAVITY := 18.0

var yaw: float = 0.0
var pitch: float = -0.24
var walk_phase: float = 0.0
var iso_mode: bool = true # comeca no angulo isometrico 2:1 da scene_04_cidade.png; tecla C alterna para 3a pessoa
var dragging_cam: bool = false

var body_pivot: Node3D
var left_leg: Node3D
var right_leg: Node3D
var left_arm: Node3D
var right_arm: Node3D
var cam_pivot: Node3D
var spring_arm: SpringArm3D
var camera: Camera3D
var outline_mat: ShaderMaterial
var flashlight: SpotLight3D


func _ready() -> void:
	var col := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.32
	cap.height = 1.65
	col.shape = cap
	col.position = Vector3(0.0, 0.85, 0.0)
	add_child(col)

	build_character_mesh()

	# Camera em terceira pessoa com braco elastico para nao atravessar paredes
	cam_pivot = Node3D.new()
	cam_pivot.position = Vector3(0.0, 1.48, 0.0)
	add_child(cam_pivot)

	spring_arm = SpringArm3D.new()
	spring_arm.spring_length = 3.2
	spring_arm.collision_mask = 1
	spring_arm.position = Vector3(0.45, 0.12, 0.0)
	cam_pivot.add_child(spring_arm)

	camera = Camera3D.new()
	camera.fov = 62.0
	camera.size = 11.5
	camera.current = true
	spring_arm.add_child(camera)

	# Quad full-screen acoplado a camera para contorno 3D real (profundidade + normais)
	var outline_quad := MeshInstance3D.new()
	var qmesh := QuadMesh.new()
	qmesh.size = Vector2(2.0, 2.0)
	qmesh.flip_faces = true
	outline_quad.mesh = qmesh
	outline_quad.extra_cull_margin = 16384.0
	outline_quad.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	outline_mat = ShaderMaterial.new()
	outline_mat.shader = load("res://shaders/pixel_outline_3d.gdshader")
	outline_quad.material_override = outline_mat
	camera.add_child(outline_quad)

	# Lanterna apontando na direcao da camera ou do mouse no chao (modo isometrico)
	flashlight = SpotLight3D.new()
	flashlight.light_color = Color(1.0, 0.92, 0.72)
	flashlight.light_energy = 7.5
	flashlight.spot_range = 20.0
	flashlight.spot_angle = 28.0
	flashlight.spot_attenuation = 1.35
	flashlight.shadow_enabled = true
	flashlight.position = Vector3(0.25, 1.15, -0.2)
	add_child(flashlight)

	apply_camera_mode()


func apply_camera_mode() -> void:
	if iso_mode:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = 11.5
		spring_arm.collision_mask = 0
		spring_arm.spring_length = 16.0
		spring_arm.position = Vector3.ZERO
		yaw = deg_to_rad(-38.0)
		pitch = deg_to_rad(-30.0)
	else:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		camera.projection = Camera3D.PROJECTION_PERSPECTIVE
		camera.fov = 62.0
		spring_arm.collision_mask = 1
		spring_arm.spring_length = 3.2
		spring_arm.position = Vector3(0.45, 0.12, 0.0)
		pitch = -0.24


func make_mat(col: Color, rough: float = 0.9) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = col
	m.roughness = rough
	return m


func add_box(parent: Node3D, size: Vector3, pos: Vector3, col: Color) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = size
	mi.mesh = box
	mi.position = pos
	mi.material_override = make_mat(col)
	parent.add_child(mi)
	return mi


func build_character_mesh() -> void:
	body_pivot = Node3D.new()
	add_child(body_pivot)

	if ResourceLoader.exists("res://assets/models/roderick_3d.glb"):
		var scene: PackedScene = load("res://assets/models/roderick_3d.glb")
		var model := scene.instantiate()
		body_pivot.add_child(model)
		left_leg = model.find_child("LeftLeg", true, false) as Node3D
		right_leg = model.find_child("RightLeg", true, false) as Node3D
		left_arm = model.find_child("LeftArm", true, false) as Node3D
		right_arm = model.find_child("RightArm", true, false) as Node3D
		apply_nearest_filter(model)
		return

	# Fallback caso o .glb ainda nao tenha sido importado
	add_box(body_pivot, Vector3(0.46, 0.58, 0.28), Vector3(0.0, 1.02, 0.0), Color(0.16, 0.22, 0.28))
	add_box(body_pivot, Vector3(0.36, 0.44, 0.22), Vector3(0.0, 1.06, 0.22), Color(0.34, 0.34, 0.22))
	add_box(body_pivot, Vector3(0.30, 0.30, 0.30), Vector3(0.0, 1.50, 0.0), Color(0.76, 0.56, 0.44))
	add_box(body_pivot, Vector3(0.32, 0.14, 0.32), Vector3(0.0, 1.62, 0.02), Color(0.18, 0.12, 0.09))

	left_leg = add_box(body_pivot, Vector3(0.16, 0.66, 0.18), Vector3(-0.12, 0.35, 0.0), Color(0.12, 0.14, 0.18))
	right_leg = add_box(body_pivot, Vector3(0.16, 0.66, 0.18), Vector3(0.12, 0.35, 0.0), Color(0.12, 0.14, 0.18))
	left_arm = add_box(body_pivot, Vector3(0.14, 0.52, 0.16), Vector3(-0.31, 1.00, 0.0), Color(0.18, 0.24, 0.30))
	right_arm = add_box(body_pivot, Vector3(0.14, 0.52, 0.16), Vector3(0.31, 1.00, 0.0), Color(0.18, 0.24, 0.30))


func apply_nearest_filter(node: Node) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh != null:
			for s in range(mi.mesh.get_surface_count()):
				var src_mat := mi.get_active_material(s)
				if src_mat is StandardMaterial3D:
					var sm := src_mat.duplicate() as StandardMaterial3D
					sm.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
					mi.set_surface_override_material(s, sm)
	for child in node.get_children():
		apply_nearest_filter(child)


func _input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_RIGHT or event.button_index == MOUSE_BUTTON_MIDDLE:
			dragging_cam = event.pressed
		elif event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
			if not iso_mode and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
				Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		elif event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_UP:
			if iso_mode:
				camera.size = clampf(camera.size - 0.9, 6.5, 18.0)
			else:
				spring_arm.spring_length = clampf(spring_arm.spring_length - 0.35, 1.8, 6.0)
		elif event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			if iso_mode:
				camera.size = clampf(camera.size + 0.9, 6.5, 18.0)
			else:
				spring_arm.spring_length = clampf(spring_arm.spring_length + 0.35, 1.8, 6.0)
	elif event is InputEventMouseMotion:
		if iso_mode and dragging_cam:
			yaw -= event.relative.x * 0.006
			pitch = clampf(pitch - event.relative.y * 0.004, deg_to_rad(-55.0), deg_to_rad(-18.0))
		elif not iso_mode and (Input.mouse_mode == Input.MOUSE_MODE_CAPTURED or dragging_cam):
			yaw -= event.relative.x * 0.0042
			pitch = clampf(pitch - event.relative.y * 0.0036, -0.75, 0.38)
	elif event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_ESCAPE:
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
			dragging_cam = false
		elif event.keycode == KEY_F:
			flashlight.visible = not flashlight.visible
		elif event.keycode == KEY_C:
			iso_mode = not iso_mode
			dragging_cam = false
			apply_camera_mode()


func aim_iso_flashlight() -> void:
	var vp := get_viewport()
	var mpos := vp.get_mouse_position()
	var from := camera.project_ray_origin(mpos)
	var dir := camera.project_ray_normal(mpos)
	if absf(dir.y) > 0.001:
		var t := (global_position.y + 0.9 - from.y) / dir.y
		if t > 0.0:
			var hit := from + dir * t
			var to_hit := Vector3(hit.x - global_position.x, -0.18, hit.z - global_position.z)
			if to_hit.length_squared() > 0.05:
				flashlight.look_at(global_position + Vector3(0.0, 1.15, 0.0) + to_hit, Vector3.UP)


func _physics_process(delta: float) -> void:
	# Alternativa no teclado (Q/E) para girar a camera nos dois modos
	if Input.is_key_pressed(KEY_Q):
		yaw += 1.9 * delta
	if Input.is_key_pressed(KEY_E):
		yaw -= 1.9 * delta

	cam_pivot.rotation = Vector3(pitch, yaw, 0.0)
	if iso_mode:
		aim_iso_flashlight()
	else:
		flashlight.rotation = Vector3(pitch * 0.7, yaw, 0.0)

	var move_in := Vector2.ZERO
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP):
		move_in.y -= 1.0
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):
		move_in.y += 1.0
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
		move_in.x -= 1.0
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
		move_in.x += 1.0

	var basis := Basis(Vector3.UP, yaw)
	var dir := (basis * Vector3(move_in.x, 0.0, move_in.y)).normalized()
	var speed := SPRINT_SPEED if Input.is_key_pressed(KEY_SHIFT) else WALK_SPEED

	if dir.length_squared() > 0.01:
		velocity.x = lerpf(velocity.x, dir.x * speed, minf(1.0, delta * 12.0))
		velocity.z = lerpf(velocity.z, dir.z * speed, minf(1.0, delta * 12.0))
		var target_yaw := atan2(-dir.x, -dir.z)
		body_pivot.rotation.y = lerp_angle(body_pivot.rotation.y, target_yaw, minf(1.0, delta * 12.0))
		walk_phase += delta * (11.0 if Input.is_key_pressed(KEY_SHIFT) else 7.5)
		var swing := sin(walk_phase) * 0.55
		if left_leg != null:
			left_leg.rotation.x = swing
			right_leg.rotation.x = -swing
			left_arm.rotation.x = -swing * 0.7
			right_arm.rotation.x = swing * 0.7
		body_pivot.position.y = absf(sin(walk_phase)) * 0.06
		body_pivot.rotation.z = sin(walk_phase) * 0.04
	else:
		velocity.x = lerpf(velocity.x, 0.0, minf(1.0, delta * 12.0))
		velocity.z = lerpf(velocity.z, 0.0, minf(1.0, delta * 12.0))
		if left_leg != null:
			left_leg.rotation.x = lerpf(left_leg.rotation.x, 0.0, minf(1.0, delta * 10.0))
			right_leg.rotation.x = lerpf(right_leg.rotation.x, 0.0, minf(1.0, delta * 10.0))
			left_arm.rotation.x = lerpf(left_arm.rotation.x, 0.0, minf(1.0, delta * 10.0))
			right_arm.rotation.x = lerpf(right_arm.rotation.x, 0.0, minf(1.0, delta * 10.0))
		body_pivot.position.y = lerpf(body_pivot.position.y, 0.0, minf(1.0, delta * 10.0))
		body_pivot.rotation.z = lerpf(body_pivot.rotation.z, 0.0, minf(1.0, delta * 10.0))

	if not is_on_floor():
		velocity.y -= GRAVITY * delta
	else:
		velocity.y = 0.0

	move_and_slide()

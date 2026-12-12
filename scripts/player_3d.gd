extends CharacterBody3D
class_name Player3D

signal health_changed(hp: float, max_hp: float)
signal damage_taken(amount: float)

var WALK_SPEED := 1.5
var SPRINT_SPEED := 6.4
const GRAVITY := 18.0
const JOY_DEADZONE := 0.18
const RUN_LEAN_FIX := {"sprint": 0.55} # radianos tirados da inclinacao da corrida
const ISO_PITCH := deg_to_rad(-30.0) # inclinacao vertical fixa na camera isometrica
const ISO_CAMERA_SIZE := 8.4 # isometrica proxima com personagem protagonista do quadro
const HIBIT_SHADER := preload("res://shaders/hibit_toon.gdshader")
const GRAB_RANGE := 2.35
const TRAVERSAL_STATES := ["jump_start", "jump", "jump_land", "roll", "climb_up"]
var THROW_SPEED := 9.2
const PUSH_IMPULSE := 2.4
var JUMP_VELOCITY := 5.4
const COMBO_WINDOW := 0.75 # segundos desde o inicio do golpe para encadear o proximo
const REACH_DURATION := 0.7
const THROW_DURATION := 0.5
const THROW_RELEASE := 0.4 # fracao do gesto em que o objeto sai da mao
const REACH_TOGGLE_TIME := 0.22 # a porta so se mexe quando a mao chega nela
# Combos de 3 golpes. dur/hit/cd em segundos, range em metros, dmg e push multiplicam o dano e o empurrao.
# pose: [preparo, golpe] por osso de controle: tw giro do tronco, ln inclinacao do tronco, rf/ry braco direito
# (frente, giro para a esquerda), lf/ly braco esquerdo.
const COMBOS := {
	"crowbar": [
		{"dur": 0.5, "hit": 0.2, "cd": 0.4, "dmg": 1.0, "range": 2.05, "push": 1.0, "sound": "swing_crowbar_1", "pitch": 1.0,
			"pose": {"tw": [-0.6, 0.7], "ln": [0.0, 0.12], "rf": [1.1, 1.3], "ry": [-0.8, 0.9]}},
		{"dur": 0.5, "hit": 0.2, "cd": 0.4, "dmg": 1.0, "range": 2.05, "push": 1.0, "sound": "swing_crowbar_2", "pitch": 1.0,
			"pose": {"tw": [0.6, -0.7], "ln": [0.0, 0.12], "rf": [1.1, 1.3], "ry": [0.9, -0.8]}},
		{"dur": 0.74, "hit": 0.34, "cd": 0.64, "dmg": 2.0, "range": 2.5, "push": 1.9, "sound": "swing_crowbar_1", "pitch": 0.7,
			"pose": {"tw": [0.0, 0.0], "ln": [-0.4, 0.7], "rf": [2.7, 0.9], "ry": [0.0, 0.0], "lf": [1.2, 0.7]}},
	],
	"hands": [
		{"dur": 0.38, "hit": 0.14, "cd": 0.3, "dmg": 1.0, "range": 1.7, "push": 0.6, "sound": "punch_whoosh", "pitch": 1.15,
			"pose": {"tw": [0.25, -0.3], "lf": [0.5, 1.5], "ly": [0.0, 0.1], "rf": [0.8, 0.8]}},
		{"dur": 0.38, "hit": 0.14, "cd": 0.3, "dmg": 1.0, "range": 1.7, "push": 0.7, "sound": "punch_whoosh", "pitch": 1.0,
			"pose": {"tw": [-0.3, 0.4], "rf": [0.5, 1.5], "ry": [0.0, 0.0], "lf": [0.8, 0.8]}},
		{"dur": 0.6, "hit": 0.26, "cd": 0.5, "dmg": 2.0, "range": 1.95, "push": 1.5, "sound": "punch_whoosh", "pitch": 0.75,
			"pose": {"tw": [-0.8, 0.9], "ln": [0.0, 0.2], "rf": [1.2, 1.35], "ry": [-1.1, 0.6], "lf": [0.9, 0.9]}},
	],
}
# Pegada adaptativa. Larguras em metros, massa em kg: pequeno 1 mao, medio 2 maos, grande 2 maos abertas e tronco para tras.
const SMALL_MAX_WIDTH := 0.38
const SMALL_MAX_MASS := 5.0
const MEDIUM_MAX_WIDTH := 0.60
const LARGE_MIN_MASS := 8.0
const TORSO_GAP := 0.22 # distancia do tronco ate a face de perto do objeto segurado
const HAND_Z := -0.30 # onde as maos tocam o objeto, a frente do tronco
const NPC_RANGE := 2.1
# Carregar gente. hands: alvo das maos no espaco do corpo (x direita, y cima, -z frente); lean: inclinacao do tronco.
const NPC_CARRY := {
	"corpse": {"take": "Carregar", "speed": 0.5, "lean": 0.14, "hands": {"r": Vector3(0.36, 1.52, -0.05)}},
	"injured": {"take": "Amparar", "speed": 0.62, "lean": 0.03, "hands": {"l": Vector3(-0.40, 1.08, 0.02)}},
}
const CARRY_ROLL := 0.22
const CARRY_POS := Vector3(0.0, 1.36, 0.14)
const NPC_LOREN_HAND := {"r": Vector3(0.38, 1.47, 0.0)} # a mao do ferido sobre o ombro de quem ampara
const STEP_PHASE := {"walk": -0.05, "sprint": -0.15} # meio-ciclos ate o pe tocar o chao em cada animacao
const STREET_Z := Vector2(-1.8, 5.4) # faixa de asfalto onde existem pocas

var yaw: float = deg_to_rad(-45.0)
var pitch: float = -0.24
var walk_phase: float = 0.0
var iso_mode: bool = true # comeca no angulo isometrico 2:1 da scene_04_cidade.png; tecla C alterna para 3a pessoa
var dragging_cam: bool = false
var drag_rotates_char: bool = false
var using_gamepad: bool = false
var controls_enabled: bool = true
var joy_cam_sens: float = 2.4
var mouse_sens_mult: float = 1.0
var invert_y: bool = false

var body_pivot: Node3D
var left_leg: Node3D
var right_leg: Node3D
var left_arm: Node3D
var right_arm: Node3D
var anim: AnimationPlayer
var anim_tree: AnimationTree
var anim_sm: AnimationNodeStateMachinePlayback
var loco_blend: float = 0.0
var lantern_blend: float = 1.0
var current_anim_name: String = "idle"
var hand_l_mount: BoneAttachment3D
var straighten: PoseStraighten
var cam_pivot: Node3D
var spring_arm: SpringArm3D
var camera: Camera3D
var outline_mat: ShaderMaterial
var iso_zoom_max: float = 16.0 # limite do zoom isometrico (mundos grandes podem aumentar)
var flashlight: SpotLight3D
var ground_beam: SpotLight3D # feixe inclinado para o chao: o trapezio de luz da arte conceitual
var held_prop: RigidBody3D = null
var nearby_prop: RigidBody3D = null
var carry_grip: Dictionary = {}
var carried_npc: Node3D = null
var build_hook: Callable # base de sobreviventes (scripts/base_building.gd): consome E quando for construir
var carry_mode: String = ""
var nearby_npc: Node3D = null
var npc_saved_layer: int = 1
var npc_anim: String = ""
var npc_drop_tween: Tween
var interiors: BuildingInteriors = null
var rt_was_pressed: bool = false
var attack_timer: float = 0.0
var attack_cooldown: float = 0.0
var attack_hit_done: bool = false
var attack_dur: float = 0.5
var cur_step: Dictionary = {}
var combo_kind: String = ""
var combo_step: int = 0
var combo_timer: float = 0.0
var weapon: String = "crowbar" # crowbar ou hands
var inventory: InventorySystem = null
var nearby_pickup: Area3D = null
var hp: float = 100.0
var max_hp: float = 100.0
var hurt_invuln: float = 0.0
var god_mode: bool = false # modo invencivel (painel de debug, F1)
const SLIDE_TIME := 0.8 # duracao total do deslize em segundos
const SLIDE_SPEED := 6.0 # velocidade no inicio do deslize (m/s), desacelera ate 1.2
const CROUCH_MULT := 0.5 # fracao da velocidade andando agachado
var crouch_prev: bool = false
var slide_t: float = 0.0
var slide_dir := Vector3.ZERO
var hit_knockback: Vector3 = Vector3.ZERO
var bar_root: Node3D
var jump_buffer: float = 0.0
var air_time: float = 0.0
var squash_tween: Tween
var reach_timer: float = 0.0
var throw_timer: float = 0.0
var dismantle_target: Node3D = null # veiculo ao alcance (qualquer lugar); so desmonta na Oficina
var dismantle_timer: float = 0.0
var throw_released := false
var throw_shift := Vector3.ZERO # deslocamento do objeto acompanhando as maos no arremesso
var reach_target: Vector3 = Vector3.ZERO
var reach_toggled: bool = false
var step_player: AudioStreamPlayer
var click_player: AudioStreamPlayer
var step_streams := {"walk": [], "run": [], "water": [], "wood": [], "metal": []}
var traversal: PlayerTraversal
var last_step_idx: int = -1
var last_step_anim: String = ""
var last_step_sound: int = -1


func _ready() -> void:
	var col := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.30
	cap.height = 1.75
	col.shape = cap
	col.position = Vector3(0.0, 0.88, 0.0)
	add_child(col)

	build_character_mesh()
	traversal = PlayerTraversal.new()
	traversal.player = self
	add_child(traversal)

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
	camera.size = ISO_CAMERA_SIZE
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

	# Lanterna presa na mao esquerda (BoneAttachment3D em hand_l) quando o rig existe;
	# a animacao da camada lantern_* mantem a mao e o feixe estaveis na caminhada e corrida
	flashlight = SpotLight3D.new()
	flashlight.light_color = Color(1.0, 0.88, 0.58)
	flashlight.light_energy = 15.0
	flashlight.light_volumetric_fog_energy = 3.0 # cone amarelo visivel na neblina, como no concept
	flashlight.spot_range = 24.0
	flashlight.spot_angle = 26.0
	flashlight.spot_attenuation = 1.15
	flashlight.shadow_enabled = true
	flashlight.shadow_bias = 0.04
	if hand_l_mount != null:
		flashlight.position = Vector3(0.010, 0.046, 0.145)
		flashlight.rotation = Vector3(0.0, PI, 0.0)
		hand_l_mount.add_child(flashlight)
	else:
		flashlight.position = Vector3(-0.26, 1.08, -0.38)
		flashlight.rotation = Vector3(-0.12, 0.0, 0.0)
		body_pivot.add_child(flashlight)

	# Feixe estreito e inclinado, preso ao corpo: desenha a faixa de luz no chao sem depender da animacao da mao
	ground_beam = SpotLight3D.new()
	ground_beam.light_color = Color(1.0, 0.84, 0.46)
	ground_beam.light_energy = 22.0
	ground_beam.spot_range = 13.0
	ground_beam.spot_angle = 15.0
	ground_beam.spot_attenuation = 0.5
	ground_beam.position = Vector3(-0.2, 1.1, -0.35)
	ground_beam.rotation = Vector3(-0.30, 0.0, 0.0)
	body_pivot.add_child(ground_beam)

	build_audio()
	apply_camera_mode()


func build_audio() -> void:
	for kind in step_streams:
		for i in range(1, 5):
			step_streams[kind].append(load("res://assets/audio/step_%s_%d.wav" % [kind, i]))
	step_player = AudioStreamPlayer.new()
	add_child(step_player)
	click_player = AudioStreamPlayer.new()
	click_player.stream = load("res://assets/audio/flashlight_click.wav")
	click_player.volume_db = -8.0
	add_child(click_player)


func toggle_flashlight() -> void:
	flashlight.visible = not flashlight.visible
	click_player.play()


# Mesma formula de poca do shader wet_asphalt: o respingo toca onde a agua aparece
static func hash21(p: Vector2) -> float:
	p = (p * Vector2(123.34, 456.21))
	p -= p.floor()
	p += Vector2.ONE * p.dot(p + Vector2.ONE * 45.32)
	p -= p.floor()
	var v := p.x * p.y
	return v - floorf(v)


static func vnoise(p: Vector2) -> float:
	var i := p.floor()
	var f := p - i
	var u := f * f * (Vector2.ONE * 3.0 - f * 2.0)
	return lerpf(
		lerpf(hash21(i), hash21(i + Vector2(1.0, 0.0)), u.x),
		lerpf(hash21(i + Vector2(0.0, 1.0)), hash21(i + Vector2(1.0, 1.0)), u.x),
		u.y)


static func is_puddle(x: float, z: float, y: float = 0.0) -> bool:
	if y > 0.14:
		return false
	var min_dz := 99.0
	for rz in [-70.1, -34.1, 1.9, 37.9, 73.9]:
		min_dz = minf(min_dz, absf(z - rz))
	var min_dx := 99.0
	for rx in [-72.5, -32.5, 23.5, 63.5, 103.5]:
		min_dx = minf(min_dx, absf(x - rx))
	if min_dz > 4.0 and min_dx > 4.0:
		return false
	var q := (Vector2(x, z) * 12.0).floor() / 12.0 * 0.28 + Vector2(1.7, 3.1)
	var n := 0.55 * vnoise(q) + 0.30 * vnoise(q * 2.13 + Vector2(4.2, 1.7)) + 0.15 * vnoise(q * 4.31 + Vector2(1.1, 8.3))
	var in_cross := 1.0 if (min_dx < 3.6 and min_dz < 3.6) else 0.0
	var gz := smoothstep(1.3, 0.0, absf(min_dz - 3.85)) if min_dz <= 4.3 else 0.0
	var gx := smoothstep(1.3, 0.0, absf(min_dx - 3.85)) if min_dx <= 4.3 else 0.0
	var gutter := maxf(gz, gx) * (1.0 - in_cross)
	return clampf(smoothstep(0.54, 0.64, n) + gutter * 0.45, 0.0, 1.0) > 0.3


# Um passo a cada meio ciclo da animacao; so toca com o personagem no chao
func update_footsteps(sprinting: bool) -> void:
	if not is_on_floor():
		return
	var cycle := walk_phase / PI
	if anim_tree == null and anim != null and anim.current_animation_length > 0.0:
		cycle = anim.current_animation_position / anim.current_animation_length * 2.0
		cycle += float(STEP_PHASE.get(anim.current_animation, 0.0))
	var idx := int(floorf(fposmod(cycle, 2.0)))
	if current_anim_name != last_step_anim:
		last_step_anim = current_anim_name
		last_step_idx = -1
	if last_step_idx >= 0 and idx != last_step_idx:
		play_step(sprinting)
	last_step_idx = idx


func play_step(sprinting: bool) -> void:
	var kind := "run" if sprinting else "walk"
	if is_puddle(global_position.x, global_position.z, global_position.y):
		kind = "water"
	elif interiors != null and interiors.current_building_name != "":
		kind = "wood"
	elif global_position.y > 0.9:
		kind = "metal" # cima de carro ou telhado
	var pool: Array = step_streams[kind]
	var pick := randi() % pool.size()
	if pick == last_step_sound:
		pick = (pick + 1) % pool.size()
	last_step_sound = pick
	step_player.stream = pool[pick]
	step_player.pitch_scale = randf_range(0.93, 1.07)
	step_player.volume_db = (-4.0 if sprinting else -9.0) + randf_range(-1.5, 1.0)
	step_player.play()


func apply_camera_mode() -> void:
	cam_pivot.position = Vector3(0.0, 1.48, 0.0)
	if iso_mode:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = ISO_CAMERA_SIZE
		spring_arm.collision_mask = 0
		spring_arm.spring_length = 16.0
		spring_arm.position = Vector3.ZERO
		pitch = ISO_PITCH
	else:
		if controls_enabled and not using_gamepad:
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		else:
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		camera.projection = Camera3D.PROJECTION_PERSPECTIVE
		camera.fov = 62.0
		spring_arm.collision_mask = 1
		spring_arm.spring_length = 3.2
		spring_arm.position = Vector3(0.45, 0.12, 0.0)
		pitch = -0.24


func apply_settings(cfg: Dictionary) -> void:
	joy_cam_sens = float(cfg.get("joy_sens", 2.4))
	mouse_sens_mult = float(cfg.get("mouse_sens", 1.0))
	invert_y = bool(cfg.get("invert_y", false))


func set_controls_enabled(enabled: bool) -> void:
	controls_enabled = enabled
	dragging_cam = false
	if not enabled:
		velocity.x = 0.0
		velocity.z = 0.0
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif not iso_mode and not using_gamepad:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func update_menu_camera(delta: float) -> void:
	if iso_mode:
		pitch = ISO_PITCH
		yaw += 0.06 * delta
		cam_pivot.rotation = Vector3(pitch, yaw, 0.0)
	else:
		yaw += 0.09 * delta
		cam_pivot.rotation = Vector3(pitch, yaw, 0.0)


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


const CHAR_MODEL := "res://assets/models/roderick_v4.glb"

# Monta um modelo com esqueleto no body_pivot (usado no inicio e na troca de personagem pelo painel F1)
func attach_rig_model(path: String) -> void:
	var scene: PackedScene = load(path)
	var model := scene.instantiate()
	model.rotation.y = PI # o glb olha para +Z e o jogo usa -Z como frente
	body_pivot.add_child(model)
	anim = model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	var skel := model.find_child("Skeleton3D", true, false) as Skeleton3D
	if skel != null:
		straighten = PoseStraighten.new()
		straighten.frame = body_pivot
		skel.add_child(straighten)
		attach_crowbar_to_hand(skel)
		attach_flashlight_mount(skel)
		if anim != null:
			setup_animation_tree(model, skel)
	apply_nearest_filter(model)
	play_anim("idle")


# Troca o modelo visivel do personagem. So funciona com modelos que tenham esqueleto e AnimationPlayer.
func swap_rig_model(path: String) -> bool:
	if not ResourceLoader.exists(path) or body_pivot == null:
		return false
	for c in body_pivot.get_children():
		body_pivot.remove_child(c)
		c.queue_free()
	anim = null
	anim_tree = null
	anim_sm = null
	straighten = null
	hand_l_mount = null
	attach_rig_model(path)
	return true


func build_character_mesh() -> void:
	body_pivot = Node3D.new()
	add_child(body_pivot)

	if ResourceLoader.exists(CHAR_MODEL):
		attach_rig_model(CHAR_MODEL)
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


func attach_crowbar_to_hand(skel: Skeleton3D) -> void:
	var bone_idx := skel.find_bone("hand_r")
	if bone_idx < 0:
		bone_idx = skel.find_bone("mixamorig:RightHand")
	if bone_idx < 0:
		return
	var ba := BoneAttachment3D.new()
	ba.bone_idx = bone_idx
	skel.add_child(ba)
	bar_root = Node3D.new()
	bar_root.visible = weapon == "crowbar"
	bar_root.position = Vector3(0.0, 0.07, 0.02)
	bar_root.rotation_degrees = Vector3(90.0, 0.0, 12.0)
	ba.add_child(bar_root)
	var bar_mat := make_mat(Color(0.36, 0.16, 0.12), 0.72)
	var shaft := MeshInstance3D.new()
	var smesh := BoxMesh.new()
	smesh.size = Vector3(0.032, 0.62, 0.032)
	shaft.mesh = smesh
	shaft.position = Vector3(0.0, 0.22, 0.0)
	shaft.material_override = bar_mat
	bar_root.add_child(shaft)
	var hook := MeshInstance3D.new()
	var hmesh := BoxMesh.new()
	hmesh.size = Vector3(0.032, 0.14, 0.09)
	hook.mesh = hmesh
	hook.position = Vector3(0.0, 0.52, 0.04)
	hook.rotation_degrees = Vector3(38.0, 0.0, 0.0)
	hook.material_override = make_mat(Color(0.54, 0.56, 0.60), 0.55)
	bar_root.add_child(hook)


func attach_flashlight_mount(skel: Skeleton3D) -> void:
	var bone_idx := skel.find_bone("hand_l")
	if bone_idx < 0:
		bone_idx = skel.find_bone("mixamorig:LeftHand")
	if bone_idx < 0:
		return
	hand_l_mount = BoneAttachment3D.new()
	hand_l_mount.bone_idx = bone_idx
	skel.add_child(hand_l_mount)


func is_left_arm_bone(bone_name: String) -> bool:
	if bone_name in ["clavicle_l", "upperarm_l", "lowerarm_l", "hand_l"]:
		return true
	return bone_name.ends_with("_l") and (
		bone_name.begins_with("index_") or bone_name.begins_with("middle_")
		or bone_name.begins_with("pinky_") or bone_name.begins_with("ring_")
		or bone_name.begins_with("thumb_")
	)


func make_loco_blend_space(clips: Dictionary) -> AnimationNodeBlendSpace1D:
	var bs := AnimationNodeBlendSpace1D.new()
	bs.min_space = 0.0
	bs.max_space = 1.0
	bs.sync = true
	for pos_val in clips:
		var clip_name: String = clips[pos_val]
		if anim.has_animation(clip_name):
			var node := AnimationNodeAnimation.new()
			node.animation = clip_name
			bs.add_blend_point(node, float(pos_val), -1, clip_name)
	return bs


func setup_animation_tree(model: Node, skel: Skeleton3D) -> void:
	if not anim.has_animation("lantern_idle") or not anim.has_animation("lantern_walk"):
		return
	for cname in ["idle", "walk", "run", "sprint", "lantern_idle", "lantern_walk", "lantern_run", "lantern_sprint"]:
		if anim.has_animation(cname):
			anim.get_animation(cname).loop_mode = Animation.LOOP_LINEAR

	var tree := AnimationTree.new()
	tree.name = "CharacterAnimTree"
	model.add_child(tree)
	tree.anim_player = tree.get_path_to(anim)
	tree.root_node = tree.get_path_to(model)

	var sm := AnimationNodeStateMachine.new()
	var loco_bs := make_loco_blend_space({0.0: "idle", 0.25: "walk", 0.62: "run", 1.0: "sprint"})
	sm.add_node("locomotion", loco_bs)
	var t_start := AnimationNodeStateMachineTransition.new()
	t_start.advance_mode = AnimationNodeStateMachineTransition.ADVANCE_MODE_AUTO
	sm.add_transition("Start", "locomotion", t_start)

	for cname in ["jump", "crouch_idle", "crouch_walk", "slide"]:
		if anim.has_animation(cname):
			anim.get_animation(cname).loop_mode = Animation.LOOP_LINEAR
	# Estados de travessia (pulo, aterrissagem, rolamento, subir em borda): ligados entre si e com a locomocao
	var trav_states: Array = []
	for state_name in TRAVERSAL_STATES:
		if not anim.has_animation(state_name):
			continue
		var tn := AnimationNodeAnimation.new()
		tn.animation = state_name
		sm.add_node(state_name, tn)
		trav_states.append(state_name)
	for a_name in trav_states:
		for b_name in trav_states + ["locomotion"]:
			if a_name != b_name:
				var tt := AnimationNodeStateMachineTransition.new()
				tt.xfade_time = 0.08
				sm.add_transition(a_name, b_name, tt)
		var back := AnimationNodeStateMachineTransition.new()
		back.xfade_time = 0.08
		sm.add_transition("locomotion", a_name, back)

	for state_name in ["attack", "hit", "death"]:
		if not anim.has_animation(state_name):
			continue
		var an := AnimationNodeAnimation.new()
		an.animation = state_name
		sm.add_node(state_name, an)
		var t_in := AnimationNodeStateMachineTransition.new()
		t_in.xfade_time = 0.06 if state_name == "attack" else 0.1
		sm.add_transition("locomotion", state_name, t_in)
		if state_name != "death":
			var t_out := AnimationNodeStateMachineTransition.new()
			t_out.xfade_time = 0.12
			sm.add_transition(state_name, "locomotion", t_out)

	# Agachar (crouch_idle/crouch_walk) e deslizar (slide_start, slide, slide_exit)
	for state_name in ["crouch_idle", "crouch_walk", "slide_start", "slide", "slide_exit"]:
		if not anim.has_animation(state_name):
			continue
		var cn := AnimationNodeAnimation.new()
		cn.animation = state_name
		sm.add_node(state_name, cn)
		var c_in := AnimationNodeStateMachineTransition.new()
		c_in.xfade_time = 0.12
		sm.add_transition("locomotion", state_name, c_in)
		var c_out := AnimationNodeStateMachineTransition.new()
		c_out.xfade_time = 0.12
		sm.add_transition(state_name, "locomotion", c_out)
	for pair in [["crouch_idle", "crouch_walk"], ["crouch_walk", "crouch_idle"], ["slide_start", "slide"], ["slide", "slide_exit"]]:
		if anim.has_animation(pair[0]) and anim.has_animation(pair[1]):
			var ct := AnimationNodeStateMachineTransition.new()
			ct.xfade_time = 0.12
			sm.add_transition(pair[0], pair[1], ct)

	var lantern_bs := make_loco_blend_space({
		0.0: "lantern_idle",
		0.25: "lantern_walk",
		0.62: "lantern_run",
		1.0: "lantern_sprint",
	})

	# Camada Blend2 com mascara ligada apenas nos ossos do braco esquerdo da lanterna
	var blend := AnimationNodeBlend2.new()
	blend.filter_enabled = true
	blend.sync = true
	var skel_rel := String(model.get_path_to(skel))
	for bi in range(skel.get_bone_count()):
		var bname := skel.get_bone_name(bi)
		if is_left_arm_bone(bname):
			blend.set_filter_path(NodePath(skel_rel + ":" + bname), true)

	var speed_node := AnimationNodeTimeScale.new()

	var root_bt := AnimationNodeBlendTree.new()
	root_bt.add_node("state_machine", sm)
	root_bt.add_node("lantern_loco", lantern_bs)
	root_bt.add_node("lantern_blend", blend)
	root_bt.add_node("anim_speed", speed_node)
	root_bt.connect_node("lantern_blend", 0, "state_machine")
	root_bt.connect_node("lantern_blend", 1, "lantern_loco")
	root_bt.connect_node("anim_speed", 0, "lantern_blend")
	root_bt.connect_node("output", 0, "anim_speed")

	tree.tree_root = root_bt
	tree.active = true
	tree.set("parameters/lantern_blend/blend_amount", 1.0)
	tree.set("parameters/anim_speed/scale", 1.0)
	anim_tree = tree
	anim_sm = tree.get("parameters/state_machine/playback") as AnimationNodeStateMachinePlayback
	if anim_sm != null:
		anim_sm.start("locomotion")
	anim_tree.advance(0.0)


func is_crouch_held() -> bool:
	if Input.is_key_pressed(KEY_C):
		return true
	var joy := get_joy_id()
	return joy >= 0 and Input.is_joy_button_pressed(joy, JOY_BUTTON_LEFT_SHOULDER)


# Deslize: comeca forte e desacelera. Animacao: slide_start, depois slide, depois slide_exit.
func _slide_step(delta: float) -> void:
	slide_t = maxf(0.0, slide_t - delta)
	var k := slide_t / SLIDE_TIME
	var spd := lerpf(1.2, SLIDE_SPEED, k)
	velocity.x = slide_dir.x * spd
	velocity.z = slide_dir.z * spd
	body_pivot.rotation.y = lerp_angle(body_pivot.rotation.y, atan2(-slide_dir.x, -slide_dir.z), minf(1.0, delta * 16.0))
	if k > 0.8:
		play_anim("slide_start")
	elif k > 0.25:
		play_anim("slide")
	else:
		play_anim("slide_exit")


func should_hold_lantern() -> bool:
	if flashlight == null or not flashlight.visible:
		return false
	if is_carrying() and carry_hands().has("l"):
		return false
	if throw_timer > 0.0 and (carry_grip.get("hands", {}) as Dictionary).has("l"):
		return false
	if attack_timer > 0.0 and not cur_step.is_empty():
		var pdict: Dictionary = cur_step.get("pose", {})
		if pdict.has("lf") or pdict.has("ly"):
			return false
	return true


func update_lantern_layer(delta: float) -> void:
	if ground_beam != null and flashlight != null:
		ground_beam.visible = flashlight.visible
	var target := 1.0 if should_hold_lantern() else 0.0
	lantern_blend = lerpf(lantern_blend, target, minf(1.0, delta * 12.0))
	if anim_tree != null:
		anim_tree.set("parameters/lantern_blend/blend_amount", lantern_blend)
	if straighten != null:
		straighten.lantern_compensate = lantern_blend


func play_anim(name: String, speed: float = 1.0) -> void:
	if traversal != null and traversal.owns_anim():
		return
	current_anim_name = name
	if anim_tree != null:
		var loco_target := 0.0
		var is_loco := true
		if name == "idle":
			loco_target = 0.0
		elif name == "walk":
			loco_target = 0.25
		elif name == "run":
			loco_target = 0.62
		elif name == "sprint":
			loco_target = 1.0
		else:
			is_loco = false
		if is_loco:
			if anim_sm != null and anim_sm.get_current_node() != "locomotion":
				anim_sm.travel("locomotion")
			loco_blend = lerpf(loco_blend, loco_target, 0.25)
			if absf(loco_blend - loco_target) < 0.01:
				loco_blend = loco_target
			anim_tree.set("parameters/state_machine/locomotion/blend_position", loco_blend)
			anim_tree.set("parameters/lantern_loco/blend_position", loco_blend)
			anim_tree.set("parameters/anim_speed/scale", speed)
		elif anim_sm != null:
			anim_sm.travel(name)
			anim_tree.set("parameters/anim_speed/scale", speed)
		if straighten != null:
			straighten.lean = RUN_LEAN_FIX["sprint"] * clampf((loco_blend - 0.62) / 0.38, 0.0, 1.0)
		return
	if anim == null:
		return
	if straighten != null:
		straighten.lean = RUN_LEAN_FIX.get(name, 0.0)
	if anim.current_animation != name:
		anim.play(name, 0.14)
		anim.advance(0.0)
	anim.speed_scale = speed


func update_character_anim(delta: float) -> void:
	update_lantern_layer(delta)
	update_action_pose()


func apply_nearest_filter(node: Node) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh != null:
			for s in range(mi.mesh.get_surface_count()):
				var src_mat := mi.get_active_material(s)
				if src_mat is StandardMaterial3D:
					var sm := src_mat as StandardMaterial3D
					var hmat := ShaderMaterial.new()
					hmat.shader = HIBIT_SHADER
					hmat.set_shader_parameter("has_albedo_tex", sm.albedo_texture != null)
					if sm.albedo_texture != null:
						hmat.set_shader_parameter("albedo_tex", sm.albedo_texture)
					hmat.set_shader_parameter("albedo_color", sm.albedo_color)
					hmat.set_shader_parameter("use_triplanar", false)
					hmat.set_shader_parameter("uv_scale", Vector3.ONE)
					hmat.set_shader_parameter("emission_color", sm.emission if sm.emission_enabled else Color.BLACK)
					hmat.set_shader_parameter("has_emission_tex", sm.emission_enabled and sm.emission_texture != null)
					if sm.emission_enabled and sm.emission_texture != null:
						hmat.set_shader_parameter("emission_tex", sm.emission_texture)
					hmat.set_shader_parameter("emission_energy", minf(sm.emission_energy_multiplier, 1.4) if sm.emission_enabled else 0.0)
					hmat.set_shader_parameter("roughness_val", sm.roughness)
					hmat.set_shader_parameter("color_posterize", 14.0)
					mi.set_surface_override_material(s, hmat)
	for child in node.get_children():
		apply_nearest_filter(child)


func _input(event: InputEvent) -> void:
	# F6 liga e desliga o sombreado toon (teste visual)
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_F6:
		var on := float(RenderingServer.global_shader_parameter_get("toon_enabled")) < 0.5
		RenderingServer.global_shader_parameter_set("toon_enabled", 1.0 if on else 0.0)
	# F7 liga e desliga o pos cartoon (teste visual)
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_F7:
		var cart := float(RenderingServer.global_shader_parameter_get("cartoon_post")) < 0.5
		RenderingServer.global_shader_parameter_set("cartoon_post", 1.0 if cart else 0.0)
	if not controls_enabled:
		return
	var y_sign := -1.0 if invert_y else 1.0
	if event is InputEventMouseButton:
		using_gamepad = false
		if event.button_index == MOUSE_BUTTON_RIGHT or event.button_index == MOUSE_BUTTON_MIDDLE:
			dragging_cam = event.pressed
			drag_rotates_char = event.pressed and event.button_index == MOUSE_BUTTON_RIGHT and not event.ctrl_pressed and not iso_mode
		elif event.button_index == MOUSE_BUTTON_LEFT:
			if event.pressed and event.ctrl_pressed:
				dragging_cam = true
				drag_rotates_char = false
			elif not event.pressed and dragging_cam and not drag_rotates_char:
				dragging_cam = false
			elif event.pressed:
				if not iso_mode and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
					Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
				elif held_prop != null:
					start_throw()
				else:
					start_attack()
		elif event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_UP:
			if iso_mode:
				camera.size = clampf(camera.size - 0.8, 5.5, iso_zoom_max)
			else:
				spring_arm.spring_length = clampf(spring_arm.spring_length - 0.35, 1.8, 6.0)
		elif event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			if iso_mode:
				camera.size = clampf(camera.size + 0.8, 5.5, iso_zoom_max)
			else:
				spring_arm.spring_length = clampf(spring_arm.spring_length + 0.35, 1.8, 6.0)
	elif event is InputEventMouseMotion:
		using_gamepad = false
		if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED or dragging_cam:
			yaw -= event.relative.x * 0.0042 * mouse_sens_mult
			if not iso_mode:
				pitch = clampf(pitch - event.relative.y * 0.0036 * mouse_sens_mult * y_sign, -0.75, 0.38)
	elif event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_F:
			toggle_flashlight()
		elif event.keycode == KEY_E or event.keycode == KEY_G:
			interact()
		elif event.keycode == KEY_SPACE:
			jump_buffer = 0.15
		elif event.keycode == KEY_1 and not event.ctrl_pressed:
			if inventory != null:
				inventory.equip_slot(0)
			else:
				set_weapon("hands")
		elif event.keycode == KEY_2 and not event.ctrl_pressed:
			if inventory != null:
				inventory.equip_slot(1)
			else:
				set_weapon("crowbar")
		elif event.keycode == KEY_3 and not event.ctrl_pressed:
			if inventory != null:
				inventory.equip_slot(2)
		elif event.keycode == KEY_4 and not event.ctrl_pressed:
			if inventory != null:
				inventory.equip_slot(3)
		elif event.keycode == KEY_B:
			store_prop_in_inventory()
		elif event.keycode == KEY_R:
			if dismantle_ready():
				try_dismantle()
			elif not iso_mode:
				try_dismantle()
		elif event.keycode == KEY_V:
			start_attack("hands")
	elif event is InputEventJoypadButton and event.pressed:
		using_gamepad = true
		if event.button_index == JOY_BUTTON_X and dismantle_target != null:
			try_dismantle()
		elif event.button_index == JOY_BUTTON_RIGHT_SHOULDER:
			toggle_flashlight()
		elif event.button_index == JOY_BUTTON_X:
			interact()
		elif event.button_index == JOY_BUTTON_Y:
			jump_buffer = 0.15
		elif event.button_index == JOY_BUTTON_DPAD_UP and not left_trigger_down():
			if inventory != null:
				inventory.equip_slot(1)
			else:
				set_weapon("crowbar")
		elif event.button_index == JOY_BUTTON_DPAD_LEFT and inventory != null:
			inventory.equip_slot(2)
		elif event.button_index == JOY_BUTTON_DPAD_RIGHT and inventory != null:
			inventory.equip_slot(3)
		elif event.button_index == JOY_BUTTON_DPAD_DOWN and not left_trigger_down():
			if inventory != null:
				inventory.equip_slot(0)
			else:
				set_weapon("hands")
		elif event.button_index == JOY_BUTTON_B and held_prop == null:
			start_attack()


func get_joy_id() -> int:
	var pads := Input.get_connected_joypads()
	return pads[0] if not pads.is_empty() else -1


func read_stick(joy_id: int, ax: JoyAxis, ay: JoyAxis) -> Vector2:
	if joy_id < 0:
		return Vector2.ZERO
	var v := Vector2(Input.get_joy_axis(joy_id, ax), Input.get_joy_axis(joy_id, ay))
	var mag := v.length()
	if mag < JOY_DEADZONE:
		return Vector2.ZERO
	return v.normalized() * clampf((mag - JOY_DEADZONE) / (1.0 - JOY_DEADZONE), 0.0, 1.0)


func _physics_process(delta: float) -> void:
	update_character_anim(delta)
	if not controls_enabled:
		play_anim("idle")
		if not is_on_floor():
			velocity.y -= GRAVITY * delta
		else:
			velocity.y = 0.0
		velocity.x = 0.0
		velocity.z = 0.0
		move_and_slide()
		return

	# Rotacao livre em torno do personagem; na isometrica a inclinacao vertical fica fixa
	if Input.is_key_pressed(KEY_Q):
		yaw += 1.9 * delta
	if Input.is_key_pressed(KEY_R) and not dismantle_ready():
		yaw -= 1.9 * delta
	if iso_mode:
		pitch = ISO_PITCH

	var y_sign := -1.0 if invert_y else 1.0
	var joy_id := get_joy_id()
	var ls := read_stick(joy_id, JOY_AXIS_LEFT_X, JOY_AXIS_LEFT_Y)
	var rs := read_stick(joy_id, JOY_AXIS_RIGHT_X, JOY_AXIS_RIGHT_Y)
	if rs.length_squared() > 0.0:
		using_gamepad = true
		yaw -= rs.x * joy_cam_sens * delta
		if not iso_mode:
			pitch = clampf(pitch - rs.y * (joy_cam_sens * 0.75) * delta * y_sign, -0.75, 0.38)

	if joy_id >= 0:
		var rt_down := Input.get_joy_axis(joy_id, JOY_AXIS_TRIGGER_RIGHT) > 0.55
		if rt_down and not rt_was_pressed:
			using_gamepad = true
			if held_prop != null:
				start_throw()
			else:
				start_attack()
		rt_was_pressed = rt_down
		var zoom_dir := 0.0 # zoom no direcional so com LT segurado (sem LT o direcional troca de arma)
		if left_trigger_down():
			if Input.is_joy_button_pressed(joy_id, JOY_BUTTON_DPAD_UP):
				zoom_dir -= 1.0
			if Input.is_joy_button_pressed(joy_id, JOY_BUTTON_DPAD_DOWN):
				zoom_dir += 1.0
		if zoom_dir != 0.0:
			using_gamepad = true
			if iso_mode:
				camera.size = clampf(camera.size + zoom_dir * 7.5 * delta, 6.0, 18.0)
			else:
				spring_arm.spring_length = clampf(spring_arm.spring_length + zoom_dir * 2.8 * delta, 1.8, 6.0)

	cam_pivot.rotation = Vector3(pitch, yaw, 0.0)

	var move_in := Vector2.ZERO
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP):
		move_in.y -= 1.0
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):
		move_in.y += 1.0
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
		move_in.x -= 1.0
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
		move_in.x += 1.0
	if ls.length_squared() > 0.0:
		using_gamepad = true
		move_in += ls
	if move_in.length() > 1.0:
		move_in = move_in.normalized()
	if reach_timer > 0.0:
		move_in = Vector2.ZERO

	var sprinting := Input.is_key_pressed(KEY_SHIFT)
	if joy_id >= 0 and (Input.is_joy_button_pressed(joy_id, JOY_BUTTON_A) or Input.is_joy_button_pressed(joy_id, JOY_BUTTON_LEFT_STICK)):
		sprinting = true
		using_gamepad = true
	var carry_mult := carry_speed_mult()
	sprinting = sprinting and carry_mult >= 0.9 # so corre com a mao livre ou carregando algo pequeno

	var basis := Basis(Vector3.UP, yaw)
	var move_mag := clampf(move_in.length(), 0.0, 1.0)
	var dir := (basis * Vector3(move_in.x, 0.0, move_in.y)).normalized() if move_mag > 0.01 else Vector3.ZERO
	# Agachar (C ou LB) e deslizar (correr + agachar)
	var crouch_pressed := is_crouch_held()
	var crouch_edge := crouch_pressed and not crouch_prev
	crouch_prev = crouch_pressed
	var floor_free := is_on_floor() and not traversal.controls_body() and attack_timer <= 0.0
	if crouch_edge and sprinting and move_mag > 0.01 and floor_free and slide_t <= 0.0:
		slide_t = SLIDE_TIME
		slide_dir = Vector3(dir.x, 0.0, dir.z).normalized()
	var crouching := crouch_pressed and floor_free and slide_t <= 0.0
	var speed := (SPRINT_SPEED if sprinting else WALK_SPEED) * move_mag * carry_mult
	if crouching:
		speed *= CROUCH_MULT

	var aim_with_cam := dragging_cam and drag_rotates_char and not Input.is_key_pressed(KEY_CTRL)
	update_attack_state(delta)
	update_throw(delta)
	update_dismantle(delta, move_mag)

	if slide_t > 0.0:
		_slide_step(delta)
	elif move_mag > 0.01:
		velocity.x = lerpf(velocity.x, dir.x * speed, minf(1.0, delta * 12.0))
		velocity.z = lerpf(velocity.z, dir.z * speed, minf(1.0, delta * 12.0))
		var target_yaw := yaw if aim_with_cam else atan2(-dir.x, -dir.z)
		body_pivot.rotation.y = lerp_angle(body_pivot.rotation.y, target_yaw, minf(1.0, delta * 16.0))
		walk_phase += delta * (11.0 if sprinting else 7.5) * maxf(0.45, move_mag)
		var swing := sin(walk_phase) * 0.55
		if is_on_floor() and not traversal.controls_body():
			update_footsteps(sprinting)
		if attack_timer <= 0.0:
			if anim != null:
				# velocidade do chao que cada animacao pede (m/s): walk ~0.9, sprint 6.5
				if crouching:
					play_anim("crouch_walk")
				elif sprinting:
					play_anim("sprint", clampf(speed / 6.5, 0.9, 1.2))
				else:
					play_anim("walk", clampf(speed / 0.9, 0.5, 2.0))
			elif left_leg != null:
				left_leg.rotation.x = swing
				right_leg.rotation.x = -swing
				left_arm.rotation.x = -swing * 0.7
				right_arm.rotation.x = swing * 0.7
		if anim == null:
			body_pivot.position.y = absf(sin(walk_phase)) * 0.06
			body_pivot.rotation.z = sin(walk_phase) * 0.04
	else:
		if aim_with_cam:
			body_pivot.rotation.y = lerp_angle(body_pivot.rotation.y, yaw, minf(1.0, delta * 18.0))
		velocity.x = lerpf(velocity.x, 0.0, minf(1.0, delta * 12.0))
		velocity.z = lerpf(velocity.z, 0.0, minf(1.0, delta * 12.0))
		last_step_idx = -1
		if attack_timer <= 0.0:
			play_anim("crouch_idle" if crouching else "idle")
		if left_leg != null:
			left_leg.rotation.x = lerpf(left_leg.rotation.x, 0.0, minf(1.0, delta * 10.0))
			right_leg.rotation.x = lerpf(right_leg.rotation.x, 0.0, minf(1.0, delta * 10.0))
			left_arm.rotation.x = lerpf(left_arm.rotation.x, 0.0, minf(1.0, delta * 10.0))
			right_arm.rotation.x = lerpf(right_arm.rotation.x, 0.0, minf(1.0, delta * 10.0))
		body_pivot.position.y = lerpf(body_pivot.position.y, 0.0, minf(1.0, delta * 10.0))
		body_pivot.rotation.z = lerpf(body_pivot.rotation.z, 0.0, minf(1.0, delta * 10.0))

	if hurt_invuln > 0.0:
		hurt_invuln = maxf(0.0, hurt_invuln - delta)
	hit_knockback = hit_knockback.move_toward(Vector3.ZERO, delta * 14.0)
	velocity.x += hit_knockback.x
	velocity.z += hit_knockback.z
	if traversal.update(delta, move_in, dir):
		return
	update_jump(delta)
	update_reach(delta)
	traversal.pre_move(delta)
	move_and_slide()
	traversal.post_move(delta)
	push_colliding_props(sprinting)
	update_prop_carry(delta)
	update_npc_carry(delta)


func take_damage(amount: float, from_dir: Vector3, knockback: float = 3.0, source_label: String = "") -> void:
	if hurt_invuln > 0.0 or amount <= 0.0 or god_mode:
		return
	hurt_invuln = 0.65
	hp = maxf(0.0, hp - amount)
	hit_knockback = Vector3(from_dir.x, 0.0, from_dir.z).normalized() * knockback
	PropDamage.sfx(self, "hit_flesh", -4.0, 0.9)
	health_changed.emit(hp, max_hp)
	damage_taken.emit(amount)
	if inventory != null and source_label != "":
		inventory.status_message.emit("Atingido por %s (-%d HP)" % [source_label, int(roundf(amount))])
	if hp <= 0.0:
		respawn_player()


func heal(amount: float) -> void:
	if amount <= 0.0:
		return
	hp = minf(max_hp, hp + amount)
	health_changed.emit(hp, max_hp)


func respawn_player() -> void:
	hp = max_hp
	hurt_invuln = 1.5
	hit_knockback = Vector3.ZERO
	velocity = Vector3.ZERO
	global_position = Vector3(0.0, 0.25, 2.2)
	health_changed.emit(hp, max_hp)
	if inventory != null:
		inventory.status_message.emit("Você caiu! Retornando ao início da Av. Central")


func left_trigger_down() -> bool:
	var joy_id := get_joy_id()
	return joy_id >= 0 and Input.get_joy_axis(joy_id, JOY_AXIS_TRIGGER_LEFT) > 0.55


func set_weapon(mode: String) -> void:
	weapon = mode
	if bar_root != null:
		bar_root.visible = mode == "crowbar" and not is_carrying() and throw_timer <= 0.0
	combo_timer = 0.0


func interact() -> void:
	if reach_timer > 0.0:
		return
	if build_hook.is_valid() and build_hook.call():
		return
	if nearby_pickup != null and is_instance_valid(nearby_pickup) and inventory != null and not is_carrying():
		collect_nearby_pickup()
		return
	if interiors != null and not is_carrying():
		var door := interiors.find_nearby_door(global_position)
		if not door.is_empty():
			reach_target = door["door_pos"]
			reach_timer = REACH_DURATION
			reach_toggled = false
			attack_timer = 0.0
			return
	toggle_grab_prop()


func find_nearby_pickup() -> Area3D:
	var best: Area3D = null
	var best_d := 1.85
	for n in get_tree().get_nodes_in_group("pickup_item"):
		var a := n as Area3D
		if a == null or not is_instance_valid(a):
			continue
		var d := Vector2(a.global_position.x - global_position.x, a.global_position.z - global_position.z).length()
		if d < best_d and absf(a.global_position.y - global_position.y) < 1.3:
			best_d = d
			best = a
	return best


func collect_nearby_pickup() -> void:
	if nearby_pickup == null or not is_instance_valid(nearby_pickup) or inventory == null:
		return
	var item_id := str(nearby_pickup.get_meta("item_id", ""))
	if item_id == "":
		return
	var item := InventorySystem.make_item(item_id)
	if inventory.add_item(item):
		nearby_pickup.queue_free()
		nearby_pickup = null


func update_reach(delta: float) -> void:
	if reach_timer <= 0.0:
		return
	reach_timer = maxf(0.0, reach_timer - delta)
	var d := reach_target - global_position
	body_pivot.rotation.y = lerp_angle(body_pivot.rotation.y, atan2(-d.x, -d.z), minf(1.0, delta * 18.0))
	if not reach_toggled and REACH_DURATION - reach_timer >= REACH_TOGGLE_TIME:
		reach_toggled = true
		interiors.try_interact_door(global_position)


func update_jump(delta: float) -> void:
	jump_buffer = maxf(0.0, jump_buffer - delta)
	var on_floor := is_on_floor()
	if on_floor:
		if air_time > 0.18:
			PropDamage.sfx(self, "jump_land", -4.0)
			squash(Vector3(1.1, 0.86, 1.1))
		air_time = 0.0
	else:
		air_time += delta
	var can_jump := on_floor or (air_time < 0.12 and velocity.y <= 0.0) # tolerancia ao sair de uma borda
	if can_jump and jump_buffer > 0.0 and carry_speed_mult() >= 0.9:
		jump_buffer = 0.0
		velocity.y = JUMP_VELOCITY
		squash(Vector3(0.92, 1.12, 0.92))
	elif not on_floor:
		velocity.y -= GRAVITY * delta
	else:
		velocity.y = 0.0


func squash(from_scale: Vector3) -> void:
	if body_pivot == null:
		return
	if squash_tween != null and squash_tween.is_valid():
		squash_tween.kill()
	body_pivot.scale = from_scale
	squash_tween = create_tween()
	squash_tween.tween_property(body_pivot, "scale", Vector3.ONE, 0.24).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func start_attack(kind: String = "") -> void:
	if attack_cooldown > 0.0 or is_carrying() or reach_timer > 0.0 or throw_timer > 0.0:
		return
	if kind == "":
		kind = weapon
	if kind != combo_kind or combo_timer <= 0.0:
		combo_step = 0
	combo_kind = kind
	cur_step = COMBOS[kind][combo_step]
	combo_step = (combo_step + 1) % 3
	attack_dur = float(cur_step["dur"])
	attack_timer = attack_dur
	attack_cooldown = float(cur_step["cd"])
	combo_timer = COMBO_WINDOW
	attack_hit_done = false
	PropDamage.sfx(self, str(cur_step["sound"]), -5.0, float(cur_step["pitch"]))
	if anim_tree != null and anim_sm != null and anim != null and anim.has_animation("attack"):
		current_anim_name = "attack"
		anim_sm.travel("attack")
		anim_tree.set("parameters/anim_speed/scale", 1.4 if kind == "crowbar" else 2.0)
		anim_tree.advance(0.0)
	elif anim != null and anim.has_animation("attack"):
		anim.play("attack", 0.06)
		anim.speed_scale = 1.4 if kind == "crowbar" else 2.0
		anim.advance(0.0)


func update_attack_state(delta: float) -> void:
	combo_timer = maxf(0.0, combo_timer - delta)
	if attack_cooldown > 0.0:
		attack_cooldown = maxf(0.0, attack_cooldown - delta)
	if attack_timer <= 0.0:
		return
	attack_timer = maxf(0.0, attack_timer - delta)
	var elapsed := attack_dur - attack_timer
	if not attack_hit_done and elapsed >= float(cur_step["hit"]):
		attack_hit_done = true
		perform_melee_hit()


## Valor de uma curva de golpe: sobe ate `wind` no preparo, vai a `strike` no golpe e volta a zero.
static func arc(p: float, hit_p: float, wind: float, strike: float) -> float:
	var w_end := hit_p * 0.6
	if p < w_end:
		return lerpf(0.0, wind, p / w_end)
	var q := (p - w_end) / 0.3
	if q < 1.0:
		return lerpf(wind, strike, q)
	return lerpf(strike, 0.0, clampf((q - 1.0) / 1.3, 0.0, 1.0))


## Rotacao de osso no espaco do modelo (olhando +Z): fwd levanta para a frente, left gira para a esquerda.
static func fq(fwd: float, left: float) -> Quaternion:
	return Quaternion(Vector3.UP, left) * Quaternion(Vector3.RIGHT, -fwd)


## Pose procedural por cima da animacao: golpes, alcance da porta e carregar objetos/NPCs.
func update_action_pose() -> void:
	if straighten == null:
		return
	var pose := {}
	var hands := {}
	if bar_root != null:
		bar_root.visible = weapon == "crowbar" and not is_carrying() and throw_timer <= 0.0
	if attack_timer > 0.0 and not cur_step.is_empty():
		var p := 1.0 - attack_timer / attack_dur
		var hit_p := float(cur_step["hit"]) / attack_dur
		var v := {"tw": 0.0, "ln": 0.0, "rf": 0.0, "ry": 0.0, "lf": 0.0, "ly": 0.0}
		for k in cur_step["pose"]:
			v[k] = arc(p, hit_p, cur_step["pose"][k][0], cur_step["pose"][k][1])
		pose = build_pose(v)
	elif reach_timer > 0.0:
		var p := 1.0 - reach_timer / REACH_DURATION
		var amt := smoothstep(0.0, 0.3, p) * (1.0 - smoothstep(0.65, 1.0, p))
		pose = build_pose({"tw": 0.0, "ln": 0.18 * amt, "rf": 1.3 * amt, "ry": 0.15 * amt, "lf": 0.0, "ly": 0.0})
	elif throw_timer > 0.0:
		var p := 1.0 - throw_timer / THROW_DURATION
		var strike := smoothstep(0.3, 0.46, p)
		var amt := smoothstep(0.0, 0.3, p) - strike * 1.3
		var fwd_lean := 0.3 * strike * (1.0 - smoothstep(0.7, 1.0, p))
		pose = build_pose({"tw": -0.45 * amt, "ln": -0.2 * amt + fwd_lean, "rf": 0.0, "ry": 0.0, "lf": 0.0, "ly": 0.0})
		hands = throw_hands(p)
	elif is_carrying():
		var lean := float(carry_grip["lean"]) if carried_npc == null else float(NPC_CARRY[carry_mode]["lean"])
		pose = build_pose({"tw": 0.0, "ln": lean, "rf": 0.0, "ry": 0.0, "lf": 0.0, "ly": 0.0})
		hands = carry_hands()
	straighten.pose = pose
	straighten.hands = hands


func build_pose(v: Dictionary) -> Dictionary:
	var twist := Quaternion(Vector3.UP, float(v["tw"]) / 3.0) * Quaternion(Vector3.RIGHT, -float(v["ln"]) / 3.0)
	var pose := {"spine_01": twist, "spine_02": twist, "spine_03": twist}
	if absf(float(v["lf"])) + absf(float(v["ly"])) > 0.001:
		pose["upperarm_l"] = fq(float(v["lf"]), float(v["ly"]))
	if absf(float(v["rf"])) + absf(float(v["ry"])) > 0.001:
		pose["upperarm_r"] = fq(float(v["rf"]), float(v["ry"]))
	return pose


func perform_melee_hit() -> void:
	var fwd := -body_pivot.global_transform.basis.z
	fwd.y = 0.0
	fwd = fwd.normalized() if fwd.length_squared() > 0.001 else Vector3.FORWARD
	var fist := combo_kind == "hands"
	var seen := {}
	for group in ["breakable", "movable_prop"]:
		for n in get_tree().get_nodes_in_group(group):
			if seen.has(n) or not is_instance_valid(n) or n == held_prop or not n is Node3D:
				continue
			seen[n] = true
			var target := n as Node3D
			var point := PropDamage.closest_point(target, global_position + Vector3(0.0, 0.9, 0.0))
			var diff := point - global_position
			var dist := Vector2(diff.x, diff.z).length()
			if dist > float(cur_step["range"]) or diff.y > 1.9:
				continue
			var dir2 := Vector3(diff.x, 0.0, diff.z).normalized() if dist > 0.01 else fwd
			if fwd.dot(dir2) < 0.2:
				continue
			if target.is_in_group("breakable"):
				PropDamage.hit(target, float(cur_step["dmg"]), dir2, float(cur_step["push"]), point, fist)
			elif target is RigidBody3D:
				var rb := target as RigidBody3D
				rb.apply_central_impulse(dir2 * clampf(26.0 / maxf(rb.mass, 3.0), 1.6, 8.5) * float(cur_step["push"]) + Vector3(0.0, 2.2, 0.0))
				PropDamage.sfx(rb, "hit_wood", -8.0, 0.8)

	# Golpe corpo a corpo nas criaturas com IA
	for e_node in get_tree().get_nodes_in_group("enemy"):
		if not is_instance_valid(e_node) or not e_node is Node3D:
			continue
		var enemy := e_node as Node3D
		var ediff := enemy.global_position - global_position
		var edist := Vector2(ediff.x, ediff.z).length()
		if edist > float(cur_step["range"]) + 0.55 or absf(ediff.y) > 2.0:
			continue
		var edir := Vector3(ediff.x, 0.0, ediff.z).normalized() if edist > 0.01 else fwd
		if fwd.dot(edir) < 0.15:
			continue
		if enemy.has_method("take_hit"):
			enemy.call("take_hit", float(cur_step["dmg"]), edir, float(cur_step["push"]))


func push_colliding_props(sprinting: bool) -> void:
	var push_mult := 1.65 if sprinting else 1.0
	for i in range(get_slide_collision_count()):
		var c := get_slide_collision(i)
		var col_obj := c.get_collider()
		if col_obj is RigidBody3D:
			var rb := col_obj as RigidBody3D
			if rb == held_prop:
				continue
			var push_dir := -c.get_normal()
			push_dir.y = 0.0
			if push_dir.length_squared() < 0.001:
				continue
			push_dir = push_dir.normalized()
			var force := PUSH_IMPULSE * push_mult / clampf(sqrt(rb.mass), 1.0, 6.0)
			rb.apply_central_impulse(push_dir * force)


func find_grabbable_prop() -> RigidBody3D:
	var best: RigidBody3D = null
	var best_score := 999.0
	var fwd := -body_pivot.global_transform.basis.z
	fwd.y = 0.0
	fwd = fwd.normalized() if fwd.length_squared() > 0.001 else Vector3.FORWARD
	for n in get_tree().get_nodes_in_group("grabbable"):
		if not (n is RigidBody3D) or not is_instance_valid(n):
			continue
		var rb := n as RigidBody3D
		if not rb.is_visible_in_tree():
			continue
		var delta_pos := rb.global_position - global_position
		var dist := Vector2(delta_pos.x, delta_pos.z).length()
		if dist > GRAB_RANGE or absf(delta_pos.y) > 1.8:
			continue
		var dir2 := Vector3(delta_pos.x, 0.0, delta_pos.z).normalized()
		var align := fwd.dot(dir2)
		if align < -0.15:
			continue
		var score := dist - align * 0.55
		if score < best_score:
			best_score = score
			best = rb
	return best


func toggle_grab_prop() -> void:
	if throw_timer > 0.0:
		return
	if carried_npc != null:
		release_npc()
		return
	if held_prop != null:
		drop_held_prop()
		return
	if prefer_npc():
		carry_npc(nearby_npc)
		return
	var target := find_grabbable_prop()
	if target == null:
		return
	held_prop = target
	carry_grip = grip_for(target)
	held_prop.gravity_scale = 0.0
	held_prop.linear_damp = 8.0
	held_prop.angular_damp = 10.0
	add_collision_exception_with(held_prop)


func drop_held_prop() -> void:
	if held_prop == null:
		return
	remove_collision_exception_with(held_prop)
	held_prop.gravity_scale = 1.0
	held_prop.linear_damp = 0.4
	held_prop.angular_damp = 0.6
	held_prop.linear_velocity = velocity * 0.5
	held_prop = null


func aim_point(max_dist := 30.0) -> Vector3:
	# Ponto do mundo sob a mira (centro da tela), ignorando o que fica entre a camera e o jogador
	var center := get_viewport().get_visible_rect().size * 0.5
	var dir := camera.project_ray_normal(center)
	var from := camera.project_ray_origin(center)
	from += dir * from.distance_to(global_position + Vector3.UP)
	var to := from + dir * max_dist
	var query := PhysicsRayQueryParameters3D.create(from, to)
	query.exclude = [get_rid()]
	if held_prop != null:
		query.exclude.append(held_prop.get_rid())
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	return hit["position"] if not hit.is_empty() else to


## Comeca o arremesso: vira para o alvo e o objeto sai da mao no meio do gesto.
func start_throw() -> void:
	if held_prop == null or throw_timer > 0.0:
		return
	if not iso_mode:
		var d := aim_point() - global_position
		if Vector2(d.x, d.z).length() > 0.5:
			body_pivot.rotation.y = atan2(-d.x, -d.z)
	throw_timer = THROW_DURATION
	throw_released = false
	attack_timer = 0.0
	PropDamage.sfx(self, "punch_whoosh", -6.0, 0.8)


func update_throw(delta: float) -> void:
	if throw_timer <= 0.0:
		return
	throw_timer = maxf(0.0, throw_timer - delta)
	if not throw_released and THROW_DURATION - throw_timer >= THROW_DURATION * THROW_RELEASE:
		throw_released = true
		release_throw()


## Alvos das maos no gesto: pega, puxa atras do ombro, estica na frente e relaxa.
func throw_hands(p: float) -> Dictionary:
	var grip: Dictionary = carry_grip["hands"]
	var hands := {}
	var shift := Vector3.ZERO
	for side in grip:
		var g: Vector3 = grip[side]
		var x := g.x * 0.8
		var wind := Vector3(x, 1.5, 0.1)
		var fire := Vector3(x * 0.7, 1.36, -0.46)
		var rest := Vector3(x * 0.7, 1.18, -0.38)
		var t: Vector3
		if p < 0.3:
			t = g.lerp(wind, smoothstep(0.0, 0.3, p))
		elif p < 0.46:
			t = wind.lerp(fire, smoothstep(0.3, 0.46, p))
		else:
			t = fire.lerp(rest, smoothstep(0.46, 1.0, p))
		hands[side] = t
		shift = t - g
	throw_shift = shift
	return hands


func release_throw() -> void:
	if held_prop == null:
		return
	var rb := held_prop
	remove_collision_exception_with(rb)
	rb.gravity_scale = 1.0
	rb.linear_damp = 0.25
	rb.angular_damp = 0.4
	var fwd := -body_pivot.global_transform.basis.z
	fwd.y = 0.0
	fwd = fwd.normalized() if fwd.length_squared() > 0.001 else Vector3.FORWARD
	var throw_scale := clampf(12.0 / maxf(rb.mass, 3.0), 0.45, 1.25)
	var rise := 2.8
	if not iso_mode:
		var to_aim := aim_point() - rb.global_position
		if to_aim.length() > 1.0 and to_aim.normalized().dot(fwd) > 0.2:
			var dir := to_aim.normalized()
			dir.y = clampf(dir.y, -0.3, 0.6)
			fwd = dir.normalized()
			rise = 1.4
	rb.linear_velocity = fwd * (THROW_SPEED * throw_scale) + Vector3(0.0, rise * throw_scale, 0.0)
	held_prop = null
	throw_shift = Vector3.ZERO


func update_prop_carry(delta: float) -> void:
	if held_prop != null and not is_instance_valid(held_prop):
		held_prop = null
	if held_prop != null:
		var fwd := -body_pivot.global_transform.basis.z
		fwd.y = 0.0
		fwd = fwd.normalized() if fwd.length_squared() > 0.001 else Vector3.FORWARD
		var hold_pos := global_position + Basis(Vector3.UP, body_pivot.rotation.y) * ((carry_grip["hold"] as Vector3) + throw_shift)
		var to_hold := hold_pos - held_prop.global_position
		if to_hold.length() > 3.2:
			drop_held_prop()
			return
		held_prop.linear_velocity = to_hold * 14.0
		held_prop.angular_velocity = Vector3.ZERO
		held_prop.rotation.y = lerp_angle(held_prop.rotation.y, body_pivot.rotation.y, minf(1.0, delta * 12.0))
		nearby_prop = null
	else:
		nearby_prop = find_grabbable_prop()
	nearby_npc = null if carried_npc != null else find_carryable_npc()
	nearby_pickup = null if is_carrying() else find_nearby_pickup()


## Tamanho do objeto: meta "prop_size" se existir, senao a caixa de colisao.
func prop_size(rb: RigidBody3D) -> Vector3:
	if rb.has_meta("prop_size"):
		return rb.get_meta("prop_size")
	var cs := PropDamage.shape_of(rb)
	if cs != null and cs.shape is BoxShape3D:
		return (cs.shape as BoxShape3D).size
	return Vector3(0.45, 0.45, 0.45)


## Escolhe a pegada pela largura e massa: onde fica o objeto, onde ficam as maos, quanto o tronco tomba e a velocidade.
func grip_for(rb: RigidBody3D) -> Dictionary:
	var size := prop_size(rb)
	var w := size.x
	var front := TORSO_GAP + size.z * 0.5
	if w > MEDIUM_MAX_WIDTH or rb.mass >= LARGE_MIN_MASS:
		return {"kind": "large", "size": size, "lean": -0.18, "hold": Vector3(0.0, 0.98, -front),
			"speed": clampf(1.0 - rb.mass * 0.03 - (w - MEDIUM_MAX_WIDTH) * 0.5, 0.45, 0.8),
			"hands": {"l": Vector3(-w * 0.5, 0.98, HAND_Z + 0.03), "r": Vector3(w * 0.5, 0.98, HAND_Z + 0.03)}}
	if w <= SMALL_MAX_WIDTH and rb.mass <= SMALL_MAX_MASS:
		return {"kind": "small", "size": size, "lean": 0.0, "hold": Vector3(0.17, 1.0, -front), "speed": 0.92,
			"hands": {"r": Vector3(0.17 + w * 0.5, 1.02, HAND_Z)}}
	return {"kind": "medium", "size": size, "lean": 0.05, "hold": Vector3(0.0, 1.12, -front), "speed": 0.82,
		"hands": {"l": Vector3(-w * 0.5, 1.1, HAND_Z), "r": Vector3(w * 0.5, 1.1, HAND_Z)}}


func is_carrying() -> bool:
	return held_prop != null or carried_npc != null


func carry_speed_mult() -> float:
	if carried_npc != null:
		return float(NPC_CARRY[carry_mode]["speed"])
	return float(carry_grip["speed"]) if held_prop != null else 1.0


func carry_hands() -> Dictionary:
	return NPC_CARRY[carry_mode]["hands"] if carried_npc != null else carry_grip["hands"]


func find_carryable_npc() -> Node3D:
	var best: Node3D = null
	var best_score := 999.0
	var fwd := -body_pivot.global_transform.basis.z
	for n in get_tree().get_nodes_in_group("carryable_npc"):
		if not is_instance_valid(n) or not n is Node3D or n == carried_npc or not (n as Node3D).is_visible_in_tree():
			continue
		var diff := PropDamage.closest_point(n, global_position + Vector3(0.0, 0.9, 0.0)) - global_position
		var dist := Vector2(diff.x, diff.z).length()
		if dist > NPC_RANGE or absf(diff.y) > 1.8:
			continue
		var align := fwd.dot(Vector3(diff.x, 0.0, diff.z).normalized()) if dist > 0.05 else 1.0
		if align < -0.15:
			continue
		var score := dist - align * 0.55
		if score < best_score:
			best_score = score
			best = n
	return best


func prefer_npc() -> bool:
	if nearby_npc == null or not is_instance_valid(nearby_npc):
		return false
	if nearby_prop == null or not is_instance_valid(nearby_prop):
		return true
	return global_position.distance_to(PropDamage.center(nearby_npc)) < global_position.distance_to(nearby_prop.global_position)


func carry_npc(n: Node3D) -> void:
	if npc_drop_tween != null and npc_drop_tween.is_valid():
		npc_drop_tween.kill()
	carried_npc = n
	carry_mode = str(n.get_meta("carry_mode", "injured"))
	npc_saved_layer = (n as CollisionObject3D).collision_layer
	(n as CollisionObject3D).collision_layer = 0
	npc_anim = ""
	if carry_mode == "injured":
		var mod := npc_modifier(n)
		mod.hands = NPC_LOREN_HAND
	PropDamage.sfx(self, "hit_wood", -14.0, 0.6)


## Deposita a pessoa: o corpo desce ate o chao em frente, o ferido fica de pe ao lado.
func release_npc() -> void:
	var n := carried_npc
	carried_npc = null
	if not is_instance_valid(n):
		return
	var fwd := -body_pivot.global_transform.basis.z
	var yaw := body_pivot.rotation.y
	var to := n.global_transform
	if carry_mode == "corpse":
		var basis := Basis(Vector3.UP, yaw - PI * 0.5) # deitado de costas, cabeca para a esquerda
		var center := global_position + fwd * 1.05
		to = Transform3D(basis, Vector3(center.x, global_position.y, center.z) - basis * Vector3(0.0, 0.0, 0.55))
	else:
		npc_modifier(n).hands = {}
		to.basis = Basis(Vector3.UP, n.global_rotation.y)
		to.origin.y = global_position.y
		var ap := n.find_child("AnimationPlayer", true, false) as AnimationPlayer
		if ap != null:
			ap.speed_scale = 1.0
			ap.play("idle")
	npc_drop_tween = create_tween()
	npc_drop_tween.tween_method(place_npc_step.bind(n, n.global_transform, to), 0.0, 1.0, 0.35).set_ease(Tween.EASE_OUT)
	npc_drop_tween.tween_callback(finish_npc_drop.bind(n))


func place_npc_step(t: float, n: Node3D, from: Transform3D, to: Transform3D) -> void:
	if is_instance_valid(n):
		n.global_transform = from.interpolate_with(to, t)


func finish_npc_drop(n: Node3D) -> void:
	if is_instance_valid(n):
		(n as CollisionObject3D).collision_layer = npc_saved_layer
		PropDamage.sfx(n, "hit_wood", -10.0, 0.7)


func npc_modifier(n: Node3D) -> PoseStraighten:
	if not n.has_meta("straighten"):
		var mod := PoseStraighten.new()
		mod.frame = n
		(n.find_child("Skeleton3D", true, false) as Skeleton3D).add_child(mod)
		n.set_meta("straighten", mod)
	return n.get_meta("straighten")


func update_npc_carry(delta: float) -> void:
	if carried_npc != null and not is_instance_valid(carried_npc):
		carried_npc = null
	if carried_npc == null:
		return
	var yaw_basis := Basis(Vector3.UP, body_pivot.rotation.y)
	var moving := Vector2(velocity.x, velocity.z).length() > 0.2
	if carry_mode == "corpse":
		# de bruços atravessado nos ombros: cabeca pende para a esquerda, pes para a direita e para a frente
		var b := Basis(Vector3.BACK, CARRY_ROLL) * Basis(Vector3.UP, -PI * 0.5) * Basis(Vector3.BACK, PI)
		b = Basis(Vector3.UP, 0.6) * b
		var bob := sin(walk_phase * 2.0) * 0.02 if moving else 0.0
		var local := CARRY_POS + Vector3(0.0, bob, 0.0) - b * Vector3(0.0, 0.1, 0.7)
		carried_npc.global_transform = Transform3D(yaw_basis * b, global_position + yaw_basis * local)
		return
	var target := global_position + yaw_basis * Vector3(-0.46, 0.0, 0.04)
	var n := carried_npc
	n.global_position = n.global_position.lerp(target, minf(1.0, delta * 9.0))
	n.global_rotation.y = lerp_angle(n.global_rotation.y, body_pivot.rotation.y, minf(1.0, delta * 10.0))
	var ap := n.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if ap != null:
		var want := "walk" if moving else "idle"
		if want != npc_anim:
			npc_anim = want
			ap.play(want)
		ap.speed_scale = clampf(Vector2(velocity.x, velocity.z).length() / 0.9, 0.5, 1.4) if moving else 1.0


func store_prop_in_inventory() -> bool:
	if inventory == null:
		return false
	var target: RigidBody3D = held_prop if (held_prop != null and is_instance_valid(held_prop)) else nearby_prop
	if target == null or not is_instance_valid(target):
		return false
	var label := str(target.get_meta("prop_label", "Item"))
	var item := InventorySystem.make_item_from_prop(label)
	if not inventory.add_item(item):
		return false
	if target == held_prop:
		remove_collision_exception_with(target)
		held_prop = null
	if target == nearby_prop:
		nearby_prop = null
	target.queue_free()
	return true


func npc_prompt(take: bool) -> String:
	var n := nearby_npc if take else carried_npc
	var verb := str(NPC_CARRY[str(n.get_meta("carry_mode", "injured"))]["take"]) if take else "Soltar"
	return "[E] %s %s" % [verb, str(n.get_meta("npc_label", "Pessoa"))]


func dismantle_ready() -> bool:
	return dismantle_target != null and VehicleDismantle.at_workshop(dismantle_target, global_position)


## Acha o veiculo ao alcance, avanca a barra de desmontagem e entrega as pecas ao terminar.
func update_dismantle(delta: float, move_mag: float) -> void:
	var busy := held_prop != null or carried_npc != null or throw_timer > 0.0
	var found: Node3D = null if busy else VehicleDismantle.find_target(self)
	if dismantle_timer > 0.0:
		if found != dismantle_target or move_mag > 0.3 or found == null:
			dismantle_timer = 0.0
			dismantle_target = found
			return
		dismantle_timer -= delta
		if dismantle_timer <= 0.0:
			dismantle_timer = 0.0
			VehicleDismantle.finish_stage(dismantle_target, inventory)
			PropDamage.burst(get_parent(), PropDamage.center(dismantle_target) + Vector3(0.0, 0.7, 0.0), "spark", Color.WHITE, 14)
			PropDamage.sfx(self, "hit_metal", -6.0, 1.5)
		return
	dismantle_target = found


func try_dismantle() -> void:
	if dismantle_target == null or dismantle_timer > 0.0 or inventory == null:
		return
	var why := VehicleDismantle.block_reason(dismantle_target, global_position, inventory)
	if why != "":
		inventory.status_message.emit(why)
		return
	dismantle_timer = VehicleDismantle.DURATION
	PropDamage.feedback(dismantle_target, 0.5)
	PropDamage.sfx(self, "wrench_ratchet", -2.0)
	var to_car := PropDamage.center(dismantle_target) - global_position
	to_car.y = 0.0
	if to_car.length_squared() > 0.01:
		body_pivot.rotation.y = atan2(-to_car.x, -to_car.z)


func get_interaction_prompt() -> String:
	var base := get_base_prompt()
	if dismantle_target == null or held_prop != null or carried_npc != null:
		return base
	var dp := ""
	if dismantle_timer > 0.0:
		dp = "Desmontando... %d%%" % int((1.0 - dismantle_timer / VehicleDismantle.DURATION) * 100.0)
	else:
		dp = VehicleDismantle.prompt(dismantle_target, global_position, inventory, using_gamepad)
	if dp == "":
		return base
	return dp if base == "" else "%s   |   %s" % [base, dp]


## Ponto do mundo onde o balao do aviso aparece: em cima do item em foco, ou da cabeca do jogador.
func get_prompt_anchor() -> Vector3:
	var head := global_position + Vector3(0.0, 2.1, 0.0)
	if carried_npc != null or held_prop != null:
		return head
	if nearby_pickup != null and is_instance_valid(nearby_pickup):
		return nearby_pickup.global_position + Vector3(0.0, 0.55, 0.0)
	if prefer_npc():
		return PropDamage.center(nearby_npc) + Vector3(0.0, 0.8, 0.0)
	if nearby_prop != null and is_instance_valid(nearby_prop):
		return PropDamage.center(nearby_prop) + Vector3(0.0, 0.6, 0.0)
	return head


func get_base_prompt() -> String:
	if carried_npc != null and is_instance_valid(carried_npc):
		return npc_prompt(false)
	if nearby_pickup != null and is_instance_valid(nearby_pickup) and held_prop == null:
		return "[E] Coletar %s" % str(nearby_pickup.get_meta("item_label", "Item"))
	if prefer_npc() and held_prop == null:
		return npc_prompt(true)
	if held_prop != null and is_instance_valid(held_prop):
		var label := str(held_prop.get_meta("prop_label", "Item"))
		var bag := "   |   [B] Guardar" if inventory != null else ""
		return "[E] Soltar %s%s   |   [Clique] Arremessar" % [label, bag]
	if nearby_prop != null and is_instance_valid(nearby_prop):
		var label := str(nearby_prop.get_meta("prop_label", "Item"))
		var bag := "   |   [B] Guardar" if inventory != null else ""
		return "[E] Pegar %s%s" % [label, bag]
	return ""

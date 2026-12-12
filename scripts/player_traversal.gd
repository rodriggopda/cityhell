extends Node
class_name PlayerTraversal
# Travessia do jogador: animacoes de pulo e queda, degraus, subir em bordas (carros, muros, caixotes),
# escadas de mao (grupo "ladder"), rolamento e aterrissagem. O player_3d.gd chama:
# owns_anim() no play_anim, controls_body() no passo de chao, update() antes do pulo e pre_move()/post_move() em volta do move_and_slide.

const STEP_HEIGHT := 0.36 # degrau maximo subido andando
const LEDGE_MIN := 0.5 # abaixo disso o pulo comum resolve
const CHAR_HEIGHT := 1.75
const LEDGE_MAX := CHAR_HEIGHT * 2.0 - 0.05 # de 2x a altura do personagem para cima nao da para subir
const EASY_MAX := 1.75 # ate aqui a subida e rapida; acima disso e esforco, cada metro custa mais tempo
const VAULT_DEPTH := 1.0 # topo mais fundo que isso vira plataforma; mais fino e muro, o personagem passa por cima
const VAULT_DROP_MAX := 2.4 # queda maxima do outro lado sem machucar
const LEDGE_REACH := 0.85
const LADDER_SPEED := 1.7
const RUNG := 0.3
const ROLL_FALL_SPEED := 8.0 # velocidade de queda a partir da qual o impacto pede rolamento (cerca de 1.8 m)
const ROLL_TIME := 0.75
const ROLL_SPEED := 4.6
const FALL_DAMAGE_SPEED := 13.5
const CLIP_CLIMB := 0.7 # duracao do clip climb_up em segundos

enum Mode { NONE, MANTLE, LADDER, ROLL }

var player: Player3D
var mode := Mode.NONE
var t := 0.0
var dur := 0.0
var from_pos := Vector3.ZERO
var hang_pos := Vector3.ZERO
var to_pos := Vector3.ZERO
var rise_frac := 0.62
var face_dir := Vector3.FORWARD
var ladder: Ladder
var ladder_y := 0.0
var enter_t := 0.0
var roll_dir := Vector3.FORWARD
var airborne := false
var air_t := 0.0
var fall_v := 0.0
var land_timer := 0.0
var vault_land := Vector3.ZERO
var vaulting := false
var too_high_cd := 0.0
var air_clip := ""
var ladder_cooldown := 0.0


func _ready() -> void:
	player.floor_snap_length = 0.32 # desce degraus sem ficar flutuando


func owns_anim() -> bool:
	return mode != Mode.NONE or airborne or land_timer > 0.0


func controls_body() -> bool:
	return mode == Mode.MANTLE or mode == Mode.LADDER


## Chamado antes do pulo e do move_and_slide. Retorna true quando o corpo esta sob controle (subida de borda ou escada).
func update(delta: float, move_in: Vector2, dir: Vector3) -> bool:
	land_timer = maxf(0.0, land_timer - delta)
	ladder_cooldown = maxf(0.0, ladder_cooldown - delta)
	too_high_cd = maxf(0.0, too_high_cd - delta)
	match mode:
		Mode.MANTLE:
			return run_mantle(delta)
		Mode.LADDER:
			return run_ladder(delta, move_in)
		Mode.ROLL:
			run_roll(delta)
			return false
	if player.is_carrying() or player.attack_timer > 0.0 or not player.controls_enabled:
		return false
	if ladder_cooldown <= 0.0 and try_ladder(dir):
		return true
	var jump_down := player.jump_buffer > 0.0 or (not player.is_on_floor() and Input.is_key_pressed(KEY_SPACE))
	if jump_down and try_mantle():
		return true
	return false


# ------------------------------------------------------------------ degraus

## Se andar bate num degrau baixo, ergue o corpo para cima dele antes do move_and_slide.
func pre_move(delta: float) -> void:
	if mode != Mode.NONE or not player.is_on_floor():
		return
	var h := Vector3(player.velocity.x, 0.0, player.velocity.z) * delta
	if h.length() < 0.001:
		return
	var xf := player.global_transform
	if not player.test_move(xf, h):
		return
	var up := Vector3.UP * STEP_HEIGHT
	if player.test_move(xf, up):
		return
	var raised := xf.translated(up)
	var probe := h.normalized() * 0.3 # leva o centro da capsula para cima do degrau
	if player.test_move(raised, probe):
		return
	var over := raised.translated(probe)
	var hit := KinematicCollision3D.new()
	if player.test_move(over, Vector3.DOWN * (STEP_HEIGHT + 0.02), hit) and hit.get_normal().y > 0.7:
		var new_y := over.origin.y + hit.get_travel().y
		if new_y - xf.origin.y > 0.02:
			player.global_position.y = new_y


# ------------------------------------------------------------------ pulo, queda e aterrissagem

func post_move(delta: float) -> void:
	if mode == Mode.MANTLE or mode == Mode.LADDER:
		return
	if player.is_on_floor():
		if airborne:
			land()
		airborne = false
		air_t = 0.0
		fall_v = 0.0
		return
	air_t += delta
	fall_v = minf(fall_v, player.velocity.y)
	if not airborne and air_t > 0.12 and mode == Mode.NONE:
		airborne = true
		air_clip = "jump_start" if player.velocity.y > 1.5 else "jump"
		travel(air_clip, 2.4 if air_clip == "jump_start" else 1.0)
	elif airborne and air_clip == "jump_start" and air_t > 0.3:
		air_clip = "jump"
		travel("jump", 1.0)


func land() -> void:
	var impact := -fall_v
	var moving := Vector2(player.velocity.x, player.velocity.z).length() > 1.5
	if impact >= ROLL_FALL_SPEED and moving:
		roll_dir = Vector3(player.velocity.x, 0.0, player.velocity.z).normalized()
		start_roll()
		return
	if impact >= FALL_DAMAGE_SPEED:
		player.take_damage(20.0, Vector3.ZERO, 0.0, "queda")
	if impact >= 7.0:
		land_timer = 0.5
		player.velocity.x *= 0.3
		player.velocity.z *= 0.3
		travel("jump_land", 1.5)
	elif air_t > 0.3:
		land_timer = 0.22
		travel("jump_land", 2.6)


func start_roll() -> void:
	mode = Mode.ROLL
	t = 0.0
	player.body_pivot.rotation.y = atan2(-roll_dir.x, -roll_dir.z)
	player.hurt_invuln = maxf(player.hurt_invuln, ROLL_TIME)
	travel("roll", 1.5 / ROLL_TIME)
	PropDamage.sfx(player, "jump_land", -2.0)


func run_roll(delta: float) -> void:
	t += delta
	player.velocity.x = roll_dir.x * ROLL_SPEED
	player.velocity.z = roll_dir.z * ROLL_SPEED
	if t >= ROLL_TIME:
		mode = Mode.NONE


# ------------------------------------------------------------------ subir em bordas

func ray(from: Vector3, to: Vector3) -> Dictionary:
	var q := PhysicsRayQueryParameters3D.create(from, to, 1, [player.get_rid()])
	var r := player.get_world_3d().direct_space_state.intersect_ray(q)
	if not r.is_empty() and r["collider"] is RigidBody3D:
		return {}
	return r


func try_mantle() -> bool:
	var fwd := -player.body_pivot.global_transform.basis.z
	fwd.y = 0.0
	fwd = fwd.normalized()
	var feet := player.global_position
	var wall := {}
	for h in [0.3, 0.8, 1.2]:
		var r := ray(feet + Vector3(0, h, 0), feet + Vector3(0, h, 0) + fwd * LEDGE_REACH)
		if not r.is_empty() and absf(r["normal"].y) < 0.35:
			wall = r
			break
	if wall.is_empty():
		return false
	var n: Vector3 = wall["normal"]
	n.y = 0.0
	n = n.normalized()
	var probe: Vector3 = wall["position"] - n * 0.15
	var top := ray(Vector3(probe.x, feet.y + LEDGE_MAX + 0.3, probe.z), Vector3(probe.x, feet.y + 0.05, probe.z))
	if top.is_empty():
		warn_too_high(feet, fwd)
		return false
	if top["normal"].y < 0.85:
		return false
	var rise: float = top["position"].y - feet.y
	if rise < LEDGE_MIN:
		return false
	if rise > LEDGE_MAX:
		warn_too_high(feet, fwd)
		return false
	var tp: Vector3 = top["position"]
	if not ray(tp + Vector3.UP * 0.05, tp + Vector3.UP * 1.65).is_empty():
		return false # sem espaco para ficar de pe em cima
	var stand: Vector3 = tp - n * 0.4
	var ground := ray(stand + Vector3.UP * 0.3, stand + Vector3.DOWN * 0.3)
	if ground.is_empty() or absf(ground["position"].y - tp.y) > 0.08:
		stand = tp - n * 0.2
	stand.y = tp.y
	# muro fino: o topo nao continua por VAULT_DEPTH, entao passa por cima e cai do outro lado
	vaulting = false
	var deep := ray(tp - n * VAULT_DEPTH + Vector3.UP * 0.3, tp - n * VAULT_DEPTH + Vector3.DOWN * 0.3)
	if deep.is_empty() or absf(deep["position"].y - tp.y) > 0.08:
		var land := find_vault_landing(tp, n)
		if not land.is_empty():
			vaulting = true
			vault_land = land["position"]
			stand = tp - n * 0.1
			stand.y = tp.y
	from_pos = feet
	hang_pos = Vector3(wall["position"].x, feet.y, wall["position"].z) + n * 0.32
	to_pos = stand
	face_dir = -n
	mode = Mode.MANTLE
	t = 0.0
	dur = 0.62 + 0.22 * minf(rise, EASY_MAX) + 0.5 * maxf(0.0, rise - EASY_MAX) # acima de 1.75 m e escalada, bem mais lenta
	if vaulting:
		dur += 0.3
	rise_frac = 0.62
	player.jump_buffer = 0.0
	player.velocity = Vector3.ZERO
	airborne = false
	land_timer = 0.0
	travel("climb_up", CLIP_CLIMB / dur)
	return true


## Chao do outro lado de um muro fino: procura a 0.5 a 1.4 m depois da borda, sem passar de VAULT_DROP_MAX de queda.
func find_vault_landing(top_pos: Vector3, n: Vector3) -> Dictionary:
	for d in [0.55, 0.8, 1.1, 1.4]:
		var at: Vector3 = top_pos - n * d
		var g := ray(at + Vector3.UP * 0.3, at + Vector3.DOWN * (VAULT_DROP_MAX + 0.4))
		var drop: float = top_pos.y - g["position"].y if not g.is_empty() else 0.0
		if g.is_empty() or g["normal"].y < 0.85 or drop < 0.3 or drop > VAULT_DROP_MAX:
			continue
		if ray(g["position"] + Vector3.UP * 0.1, g["position"] + Vector3.UP * 1.7).is_empty():
			return g
	return {}


func warn_too_high(feet: Vector3, fwd: Vector3) -> void:
	if too_high_cd > 0.0 or player.inventory == null:
		return
	var from := feet + Vector3(0.0, LEDGE_MAX + 0.4, 0.0)
	if ray(from, from + fwd * LEDGE_REACH).is_empty():
		return
	too_high_cd = 2.0
	player.inventory.status_message.emit("Alto demais para subir")


func run_mantle(delta: float) -> bool:
	t += delta
	var p := clampf(t / dur, 0.0, 1.0)
	var pos: Vector3
	if p < rise_frac:
		var q := p / rise_frac
		var hug := smoothstep(0.0, 0.4, q)
		pos = Vector3(lerpf(from_pos.x, hang_pos.x, hug), lerpf(from_pos.y, to_pos.y, smoothstep(0.0, 1.0, q)), lerpf(from_pos.z, hang_pos.z, hug))
	elif vaulting:
		var q := (p - rise_frac) / (1.0 - rise_frac)
		if q < 0.45:
			var r := smoothstep(0.0, 1.0, q / 0.45)
			pos = Vector3(lerpf(hang_pos.x, to_pos.x, r), to_pos.y + 0.1 * sin(r * PI), lerpf(hang_pos.z, to_pos.z, r))
		else:
			var r := (q - 0.45) / 0.55
			pos = Vector3(lerpf(to_pos.x, vault_land.x, r), lerpf(to_pos.y, vault_land.y, r * r), lerpf(to_pos.z, vault_land.z, r))
	else:
		var q := smoothstep(0.0, 1.0, (p - rise_frac) / (1.0 - rise_frac))
		pos = Vector3(lerpf(hang_pos.x, to_pos.x, q), to_pos.y, lerpf(hang_pos.z, to_pos.z, q))
	player.global_position = pos
	player.velocity = Vector3.ZERO
	player.body_pivot.rotation.y = lerp_angle(player.body_pivot.rotation.y, atan2(-face_dir.x, -face_dir.z), minf(1.0, delta * 18.0))
	if p >= 1.0:
		mode = Mode.NONE
		player.velocity = face_dir * 1.2
		player.velocity.y = -1.0 # recola no chao do topo
		ladder_cooldown = 0.6
	return true


# ------------------------------------------------------------------ escadas de mao

func try_ladder(dir: Vector3) -> bool:
	if dir.length_squared() < 0.01:
		return false
	for node in player.get_tree().get_nodes_in_group("ladder"):
		var l := node as Ladder
		if l == null:
			continue
		var local := l.to_local(player.global_position)
		var toward := (l.global_basis * Vector3.FORWARD).dot(dir) # > 0: indo para a escada (de frente para -Z local)
		if absf(local.x) < l.width * 0.5 + 0.3 and local.z > 0.0 and local.z < 0.95 and local.y > -0.3 and local.y < 0.7 and toward > 0.6:
			begin_ladder(l, maxf(local.y, 0.0))
			return true
		# do topo, andando de volta para a borda da escada
		if absf(local.x) < l.width * 0.5 + 0.3 and local.z < -0.1 and local.z > -1.1 and absf(local.y - l.height) < 0.4 and toward < -0.6:
			begin_ladder(l, l.height - 0.3)
			return true
	return false


func begin_ladder(l: Ladder, y: float) -> void:
	ladder = l
	ladder_y = y
	mode = Mode.LADDER
	enter_t = 0.0
	from_pos = player.global_position
	player.velocity = Vector3.ZERO
	airborne = false
	land_timer = 0.0
	travel("walk", 0.0)


func ladder_slot(y: float) -> Vector3:
	return ladder.to_global(Vector3(0.0, y, 0.34))


func run_ladder(delta: float, move_in: Vector2) -> bool:
	var up := -move_in.y
	if absf(up) < 0.2:
		up = 0.0
	if player.jump_buffer > 0.0:
		player.jump_buffer = 0.0
		var back := ladder.global_basis * Vector3.BACK
		player.velocity = back * 3.0 + Vector3.UP * 3.2
		player.global_position = ladder_slot(ladder_y) + back * 0.15
		mode = Mode.NONE
		ladder_cooldown = 0.6
		clear_ladder_pose()
		return false
	enter_t = minf(1.0, enter_t + delta / 0.22)
	ladder_y = clampf(ladder_y + up * LADDER_SPEED * delta, 0.0, ladder.height)
	if ladder_y <= 0.0 and up < 0.0:
		mode = Mode.NONE
		player.global_position = ladder.bottom_position()
		player.velocity = (ladder.global_basis * Vector3.BACK) * 0.5
		ladder_cooldown = 0.6
		clear_ladder_pose()
		return false
	if ladder_y >= ladder.height - 0.02 and up > 0.0:
		begin_ladder_exit()
		return true
	player.global_position = from_pos.lerp(ladder_slot(ladder_y), smoothstep(0.0, 1.0, enter_t))
	player.velocity = Vector3.ZERO
	var face := ladder.global_basis * Vector3.FORWARD
	player.body_pivot.rotation.y = lerp_angle(player.body_pivot.rotation.y, atan2(-face.x, -face.z), minf(1.0, delta * 18.0))
	travel("walk", absf(up) * 1.3)
	set_ladder_hands()
	return true


func begin_ladder_exit() -> void:
	clear_ladder_pose()
	var top: Vector3 = ladder.top_position()
	from_pos = player.global_position
	hang_pos = ladder_slot(ladder.height)
	to_pos = top
	face_dir = ladder.global_basis * Vector3.FORWARD
	mode = Mode.MANTLE
	t = 0.0
	dur = 0.75
	rise_frac = 0.4
	travel("climb_up", CLIP_CLIMB / dur)


## Maos nos degraus: esquerda nos pares, direita nos impares, trocam sozinhas conforme o corpo sobe.
func set_ladder_hands() -> void:
	if player.straighten == null:
		return
	var left_rung := 2.0 * floorf((ladder_y + 1.5) / (RUNG * 2.0))
	var right_rung := 2.0 * floorf((ladder_y + 1.5 - RUNG) / (RUNG * 2.0)) + 1.0
	player.straighten.hands = {
		"l": Vector3(-0.2, left_rung * RUNG - ladder_y, -0.36),
		"r": Vector3(0.2, right_rung * RUNG - ladder_y, -0.36),
	}
	player.straighten.pose = {}


func clear_ladder_pose() -> void:
	if player.straighten != null:
		player.straighten.hands = {}


# ------------------------------------------------------------------ animacao

func travel(clip: String, speed: float) -> void:
	if player.straighten != null:
		player.straighten.lean = 0.0
	if player.anim_tree != null and player.anim_sm != null:
		if clip == "walk":
			if player.anim_sm.get_current_node() != "locomotion":
				player.anim_sm.travel("locomotion")
			player.anim_tree.set("parameters/state_machine/locomotion/blend_position", 0.25)
			player.anim_tree.set("parameters/lantern_loco/blend_position", 0.25)
		else:
			player.anim_sm.travel(clip)
		player.anim_tree.set("parameters/anim_speed/scale", speed)
	elif player.anim != null and player.anim.has_animation(clip):
		player.anim.play(clip, 0.1)
		player.anim.speed_scale = speed

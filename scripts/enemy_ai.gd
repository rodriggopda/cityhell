class_name EnemyAI
extends CharacterBody3D

const HIBIT_SHADER := preload("res://shaders/hibit_toon.gdshader")
const GRAVITY := 18.0

enum State { PATROL, CHASE, ATTACK, STAGGER, DEAD, SEARCH, THROW, FUSE }

const STATS := {
	"zombie_thin": {
		"label": "Zumbi Magro",
		"model": "res://assets/models/zombie_thin.glb",
		"hp": 36.0,
		"patrol_speed": 1.25,
		"chase_speed": 3.55,
		"detect_range": 10.5,
		"attack_range": 1.45,
		"attack_dmg": 10.0,
		"attack_dur": 0.72,
		"attack_hit": 0.34,
		"attack_cd": 1.10,
		"knockback": 2.6,
		"radius": 0.32,
		"height": 1.80,
		"poise": 1.0,
		"electric": false,
		"anim_scale": 1.0,
	},
	"zombie_electric": {
		"label": "Zumbi Elétrico",
		"model": "res://assets/models/zombie_electric.glb",
		"hp": 52.0,
		"patrol_speed": 1.45,
		"chase_speed": 4.05,
		"detect_range": 12.0,
		"attack_range": 1.55,
		"attack_dmg": 16.0,
		"attack_dur": 0.64,
		"attack_hit": 0.30,
		"attack_cd": 1.00,
		"knockback": 3.8,
		"radius": 0.32,
		"height": 1.80,
		"poise": 1.0,
		"electric": true,
		"explodes": true,
		"anim_scale": 1.12,
	},
	"brute": {
		"label": "Brutamontes",
		"model": "res://assets/models/brute.glb",
		"hp": 120.0,
		"patrol_speed": 0.95,
		"chase_speed": 2.65,
		"detect_range": 13.0,
		"attack_range": 1.95,
		"attack_dmg": 26.0,
		"attack_dur": 1.05,
		"attack_hit": 0.52,
		"attack_cd": 1.45,
		"knockback": 7.5,
		"radius": 0.50,
		"height": 2.15,
		"poise": 3.0,
		"electric": false,
		"throws": true,
		"anim_scale": 0.80,
	},
}

var kind: String = "zombie_thin"
var cfg: Dictionary = {}
var state: State = State.PATROL
var hp: float = 36.0
var max_hp: float = 36.0
var poise_hits: float = 0.0

var home_pos: Vector3 = Vector3.ZERO
# Rotina do roteiro: dorme de dia no covil e so ronda longe a noite
var dormant_by_day: bool = false
var roam_day: float = 4.0
var roam_night: float = 9.0
var patrol_target: Vector3 = Vector3.ZERO
var patrol_wait: float = 1.2
var lose_target_timer: float = 0.0
var wall_avoid_timer: float = 0.0
var wall_avoid_sign: float = 1.0

var attack_timer: float = 0.0
var attack_cd_timer: float = 0.0
var attack_hit_done: bool = false
var stagger_timer: float = 0.0
var flash_timer: float = 0.0
var pulse_phase: float = 0.0
var knockback_vel: Vector3 = Vector3.ZERO

# Percepcao e busca: lembra onde viu o jogador e vai ate la quando perde de vista ou ouve barulho
var last_seen_pos: Vector3 = Vector3.ZERO
var no_sight_timer: float = 0.0
var search_pos: Vector3 = Vector3.ZERO
var search_look: float = -1.0 # negativo: ainda andando ate o ponto; depois conta o tempo olhando em volta
var search_yaw: float = 0.0
# Brutamontes arremessa objetos do cenario
var throw_cd: float = 3.0
var throw_timer: float = 0.0
var throw_prop: RigidBody3D = null
var thrown: Array[Dictionary] = []
# Luminoso explode ao chegar perto ou ao morrer
var fuse_timer: float = -1.0
var fuse_beep: float = 0.0
var exploded: bool = false

var target_player: Node3D = null
var day_cycle: DayNightCycle = null
var model_root: Node3D = null
var anim: AnimationPlayer = null
var current_anim: String = ""
var electric_light: OmniLight3D = null
var mats: Array[ShaderMaterial] = []
var rng := RandomNumberGenerator.new()


static func spawn(parent: Node3D, enemy_kind: String, pos: Vector3, rot_y: float, player_ref: Node3D, cycle_ref: DayNightCycle = null, seed_val: int = 0) -> EnemyAI:
	var e := EnemyAI.new()
	e.kind = enemy_kind if STATS.has(enemy_kind) else "zombie_thin"
	e.cfg = STATS[e.kind]
	e.hp = float(e.cfg["hp"])
	e.max_hp = e.hp
	e.position = pos
	e.home_pos = pos
	e.patrol_target = pos
	e.target_player = player_ref
	e.day_cycle = cycle_ref
	e.rng.seed = seed_val if seed_val != 0 else int(absf(pos.x * 97.0 + pos.z * 31.0)) + 17
	e.pulse_phase = e.rng.randf_range(0.0, TAU)
	e.name = "Enemy_%s" % e.kind
	e.set_meta("enemy_kind", e.kind)
	e.set_meta("enemy_label", String(e.cfg["label"]))
	e.add_to_group("enemy")
	parent.add_child(e)
	e.build_body(rot_y)
	return e


func build_body(rot_y: float) -> void:
	var col := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = float(cfg["radius"])
	cap.height = float(cfg["height"])
	col.shape = cap
	col.position.y = cap.height * 0.5
	add_child(col)

	model_root = Node3D.new()
	model_root.rotation.y = rot_y
	add_child(model_root)

	var path: String = cfg["model"]
	if ResourceLoader.exists(path):
		var packed := load(path) as PackedScene
		if packed != null:
			var inst := packed.instantiate() as Node3D
			model_root.add_child(inst)
			apply_hibit_materials(inst)
			anim = inst.find_child("AnimationPlayer", true, false) as AnimationPlayer
			if anim != null:
				play_anim("idle", 0.0, 1.0, true)

	if bool(cfg["electric"]):
		electric_light = OmniLight3D.new()
		electric_light.position = Vector3(0.0, 1.25, 0.0)
		electric_light.light_color = Color(0.25, 0.90, 1.0)
		electric_light.light_energy = 1.4
		electric_light.omni_range = 4.2
		add_child(electric_light)


func apply_hibit_materials(node: Node) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh != null:
			for s in range(mi.mesh.get_surface_count()):
				var src := mi.get_active_material(s)
				if src is StandardMaterial3D:
					var sm := src as StandardMaterial3D
					var h := ShaderMaterial.new()
					h.shader = HIBIT_SHADER
					h.set_shader_parameter("has_albedo_tex", sm.albedo_texture != null)
					if sm.albedo_texture != null:
						h.set_shader_parameter("albedo_tex", sm.albedo_texture)
					h.set_shader_parameter("albedo_color", sm.albedo_color)
					h.set_shader_parameter("use_triplanar", false)
					h.set_shader_parameter("uv_scale", Vector3.ONE)
					h.set_shader_parameter("roughness_val", maxf(sm.roughness, 0.78))
					h.set_shader_parameter("color_posterize", 14.0)
					if sm.emission_enabled:
						var has_em := sm.emission_texture != null
						h.set_shader_parameter("emission_color", sm.emission)
						if has_em:
							h.set_shader_parameter("emission_tex", sm.emission_texture)
							h.set_shader_parameter("has_emission_tex", true)
						var base_e := minf(sm.emission_energy_multiplier, 2.8) if has_em else minf(sm.emission_energy_multiplier, 0.9)
						h.set_shader_parameter("emission_energy", base_e)
						h.set_meta("base_emission", base_e)
					h.set_meta("base_albedo", sm.albedo_color)
					mi.set_surface_override_material(s, h)
					mats.append(h)
	for child in node.get_children():
		apply_hibit_materials(child)


func _physics_process(delta: float) -> void:
	pulse_phase += delta
	update_visual_fx(delta)
	update_thrown(delta)
	throw_cd = maxf(0.0, throw_cd - delta)

	# Longe do jogador a patrulha nao precisa rodar (poupa fisica com o mapa todo povoado)
	if state == State.PATROL and target_player != null and is_instance_valid(target_player) and global_position.distance_squared_to(target_player.global_position) > 6400.0:
		return

	if state == State.DEAD:
		return

	if not is_on_floor():
		velocity.y -= GRAVITY * delta
	else:
		velocity.y = 0.0

	if attack_cd_timer > 0.0:
		attack_cd_timer = maxf(0.0, attack_cd_timer - delta)
	if wall_avoid_timer > 0.0:
		wall_avoid_timer = maxf(0.0, wall_avoid_timer - delta)

	knockback_vel = knockback_vel.move_toward(Vector3.ZERO, delta * 14.0)

	match state:
		State.STAGGER:
			stagger_timer -= delta
			velocity.x = knockback_vel.x
			velocity.z = knockback_vel.z
			move_and_slide()
			if stagger_timer <= 0.0:
				state = State.CHASE
		State.ATTACK:
			update_attack(delta)
		State.CHASE:
			update_chase(delta)
		State.PATROL:
			update_patrol(delta)
		State.SEARCH:
			update_search(delta)
		State.THROW:
			update_throw(delta)
		State.FUSE:
			update_fuse(delta)


func update_visual_fx(delta: float) -> void:
	if flash_timer > 0.0:
		flash_timer = maxf(0.0, flash_timer - delta)
		var f := clampf(flash_timer / 0.14, 0.0, 1.0)
		for m in mats:
			var base_col: Color = m.get_meta("base_albedo", Color.WHITE)
			m.set_shader_parameter("albedo_color", base_col.lerp(Color(1.0, 0.32, 0.25), f * 0.85))
	elif mats.size() > 0:
		for m in mats:
			var base_col: Color = m.get_meta("base_albedo", Color.WHITE)
			if (m.get_shader_parameter("albedo_color") as Color) != base_col:
				m.set_shader_parameter("albedo_color", base_col)

	if electric_light != null and state != State.DEAD:
		var aggro := state == State.CHASE or state == State.ATTACK or state == State.FUSE
		var spd := 9.0 if aggro else 3.2
		if state == State.FUSE:
			spd = 26.0
		var pulse := 0.5 + 0.5 * sin(pulse_phase * spd)
		var base_e := 2.4 if aggro else 1.15
		if state == State.FUSE:
			base_e = 5.5
		if state == State.ATTACK and attack_timer > 0.15 and attack_timer < 0.45:
			base_e = 4.6
		electric_light.light_energy = base_e + pulse * (1.2 if aggro else 0.45)
		for m in mats:
			if m.has_meta("base_emission"):
				var be := float(m.get_meta("base_emission"))
				m.set_shader_parameter("emission_energy", be * (1.15 + pulse * (0.65 if aggro else 0.25)) * (2.2 if state == State.FUSE else 1.0))


func night_factor() -> float:
	if day_cycle != null and day_cycle.has_method("get_night_factor"):
		return day_cycle.get_night_factor()
	return 1.0


func detect_range_now() -> float:
	return float(cfg["detect_range"]) * (0.72 + 0.35 * night_factor())


## Linha de visao ate o peito do jogador. Paredes e carros bloqueiam; outros inimigos e objetos soltos nao.
func has_sight() -> bool:
	if target_player == null or not is_instance_valid(target_player):
		return false
	var from := global_position + Vector3(0.0, float(cfg["height"]) * 0.85, 0.0)
	var to := target_player.global_position + Vector3(0.0, 1.2, 0.0)
	var skip: Array[RID] = [get_rid()]
	if target_player is CollisionObject3D:
		skip.append((target_player as CollisionObject3D).get_rid())
	var space := get_world_3d().direct_space_state
	for i in 4:
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, 1, skip))
		if hit.is_empty():
			return true
		var c = hit["collider"]
		if c is EnemyAI or c is RigidBody3D:
			skip.append((c as CollisionObject3D).get_rid())
			continue
		return false
	return false


## Barulho: correr ou atacar por perto atrai o inimigo ao local, sem revelar onde o jogador esta.
func hears_player() -> bool:
	if target_player == null or not is_instance_valid(target_player) or target_player.get("controls_enabled") == false:
		return false
	var diff := target_player.global_position - global_position
	var dist := Vector2(diff.x, diff.z).length()
	if absf(diff.y) > 2.6:
		return false
	var base_range := detect_range_now()
	if target_player is CharacterBody3D:
		var pvel := (target_player as CharacterBody3D).velocity
		if Vector2(pvel.x, pvel.z).length() > 4.2 and dist < base_range * 0.92:
			return true
	return float(target_player.get("attack_timer")) > 0.0 and dist < base_range * 0.95


func can_sense_player() -> bool:
	if target_player == null or not is_instance_valid(target_player):
		return false
	if target_player.get("controls_enabled") == false:
		return false
	var diff := target_player.global_position - global_position
	var dist := Vector2(diff.x, diff.z).length()
	if absf(diff.y) > 2.6:
		return false

	var nf := night_factor()
	var base_range := detect_range_now()

	# Presença imediata (mesmo de costas), mas nao atraves de parede
	if dist < 3.6:
		return dist < 1.8 or has_sight()

	# Dormindo de dia: so acorda com o jogador colado
	if dormant_by_day and nf < 0.35:
		return false

	# Lanterna ligada aumenta o alcance visual à noite
	var fl = target_player.get("flashlight")
	if fl != null and fl.visible and nf > 0.3:
		base_range *= 1.28

	if dist > base_range:
		return false

	var fwd := Vector3(sin(model_root.rotation.y), 0.0, cos(model_root.rotation.y))
	var dir := Vector3(diff.x, 0.0, diff.z).normalized()
	return fwd.dot(dir) > 0.12 and has_sight()


## Entra em perseguicao e avisa os vizinhos, que vem investigar.
func begin_chase() -> void:
	if state == State.PATROL or state == State.SEARCH:
		alert_nearby()
	state = State.CHASE
	lose_target_timer = 0.0
	no_sight_timer = 0.0
	if target_player != null and is_instance_valid(target_player):
		last_seen_pos = target_player.global_position


func alert_nearby() -> void:
	if target_player == null or not is_instance_valid(target_player):
		return
	for n in get_tree().get_nodes_in_group("enemy"):
		var e := n as EnemyAI
		if e != null and e != self and e.state == State.PATROL and global_position.distance_squared_to(e.global_position) < 81.0:
			e.investigate(target_player.global_position)


func investigate(pos: Vector3) -> void:
	search_pos = pos
	search_look = -1.0
	state = State.SEARCH


## Desvia de obstaculos a frente: testa a direcao desejada e vai abrindo o angulo ate achar caminho livre.
func steer(dir: Vector3) -> Vector3:
	var space := get_world_3d().direct_space_state
	var base := global_position + Vector3(0.0, 0.55, 0.0)
	for ang in [0.0, 0.6, -0.6, 1.1, -1.1, 1.6, -1.6]:
		var d := dir.rotated(Vector3.UP, ang)
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(base, base + d * 1.3, 1, [get_rid()]))
		if hit.is_empty() or hit["collider"] == target_player or hit["collider"] is EnemyAI or hit["collider"] is RigidBody3D:
			return d
	return dir


func update_patrol(delta: float) -> void:
	if can_sense_player():
		begin_chase()
		return
	if hears_player():
		investigate(target_player.global_position)
		return

	var to_pt := patrol_target - global_position
	to_pt.y = 0.0
	if to_pt.length() < 0.75:
		velocity.x = knockback_vel.x
		velocity.z = knockback_vel.z
		move_and_slide()
		play_anim("idle", 0.18, float(cfg["anim_scale"]), true)
		patrol_wait -= delta
		if patrol_wait <= 0.0:
			var ang := rng.randf_range(0.0, TAU)
			var reach := lerpf(roam_day, roam_night, night_factor())
			var r := rng.randf_range(minf(1.2, reach), reach)
			patrol_target = home_pos + Vector3(cos(ang) * r, 0.0, sin(ang) * r)
			patrol_wait = rng.randf_range(1.6, 3.8)
			if dormant_by_day and night_factor() < 0.35:
				patrol_target = home_pos
				patrol_wait = rng.randf_range(6.0, 12.0)
		return

	var dir := to_pt.normalized()
	if wall_avoid_timer > 0.0:
		dir = dir.rotated(Vector3.UP, wall_avoid_sign * 0.95)
	var spd := float(cfg["patrol_speed"]) * (0.85 + 0.20 * night_factor())
	velocity.x = dir.x * spd + knockback_vel.x
	velocity.z = dir.z * spd + knockback_vel.z
	face_dir(dir, delta * 5.0)
	move_and_slide()
	if is_on_wall():
		patrol_target = global_position
		patrol_wait = rng.randf_range(0.8, 2.0)
		wall_avoid_sign = -wall_avoid_sign
		wall_avoid_timer = 0.6
	play_anim("walk", 0.16, float(cfg["anim_scale"]), true)


func update_chase(delta: float) -> void:
	if target_player == null or not is_instance_valid(target_player) or target_player.get("controls_enabled") == false:
		state = State.PATROL
		return

	var diff := target_player.global_position - global_position
	var dist := Vector2(diff.x, diff.z).length()
	var max_chase := float(cfg["detect_range"]) * 1.95

	if dist > max_chase or absf(diff.y) > 3.2:
		lose_target_timer += delta
		if lose_target_timer > 4.2:
			investigate(last_seen_pos)
			return
	else:
		lose_target_timer = 0.0

	# Perdeu de vista (parede, carro): segue ate onde viu o jogador pela ultima vez e procura
	var sees := has_sight()
	if sees:
		last_seen_pos = target_player.global_position
		no_sight_timer = 0.0
	else:
		no_sight_timer += delta
		if no_sight_timer > 1.2 and dist > 2.5:
			investigate(last_seen_pos)
			return

	if bool(cfg.get("explodes", false)) and dist <= 2.7 and sees:
		start_fuse()
		return
	if bool(cfg.get("throws", false)) and sees and throw_cd <= 0.0 and dist > 4.5 and dist < 14.0:
		var prop := find_throwable()
		if prop != null:
			start_throw(prop)
			return
	if dist <= float(cfg["attack_range"]) and attack_cd_timer <= 0.0:
		start_attack()
		return

	var dir := Vector3(diff.x, 0.0, diff.z).normalized() if dist > 0.01 else Vector3.FORWARD
	dir = steer(dir) if sees else Vector3(last_seen_pos.x - global_position.x, 0.0, last_seen_pos.z - global_position.z).normalized()
	if wall_avoid_timer > 0.0:
		dir = dir.rotated(Vector3.UP, wall_avoid_sign * 0.92)
	var spd := float(cfg["chase_speed"]) * (0.84 + 0.18 * night_factor())
	velocity.x = dir.x * spd + knockback_vel.x
	velocity.z = dir.z * spd + knockback_vel.z
	face_dir(dir, delta * 9.0)
	move_and_slide()

	if is_on_wall() and wall_avoid_timer <= 0.0:
		wall_avoid_sign = 1.0 if rng.randf() < 0.5 else -1.0
		wall_avoid_timer = 0.55

	var run_anim := "run" if kind != "brute" else "walk"
	var speed_mult := float(cfg["anim_scale"]) * (1.22 if kind == "brute" else 1.08)
	play_anim(run_anim, 0.14, speed_mult, true)


func update_search(delta: float) -> void:
	if target_player == null or not is_instance_valid(target_player):
		state = State.PATROL
		return
	if can_sense_player():
		begin_chase()
		return
	var to := search_pos - global_position
	to.y = 0.0
	if search_look < 0.0:
		if to.length() > 1.0 and not is_on_wall():
			var dir := steer(to.normalized())
			var spd := float(cfg["chase_speed"]) * 0.62
			velocity.x = dir.x * spd + knockback_vel.x
			velocity.z = dir.z * spd + knockback_vel.z
			face_dir(dir, delta * 7.0)
			move_and_slide()
			play_anim("walk", 0.16, float(cfg["anim_scale"]) * 1.2, true)
			return
		search_look = 0.0
		search_yaw = model_root.rotation.y
	# chegou: olha em volta por alguns segundos antes de desistir
	search_look += delta
	velocity.x = knockback_vel.x
	velocity.z = knockback_vel.z
	move_and_slide()
	model_root.rotation.y = search_yaw + sin(search_look * 1.7) * 1.4
	play_anim("idle", 0.2, float(cfg["anim_scale"]), true)
	if search_look > 3.6:
		state = State.PATROL
		patrol_target = home_pos
		patrol_wait = 0.6


# ------------------------------------------------------------------ Brutamontes arremessa objetos

func find_throwable() -> RigidBody3D:
	var best: RigidBody3D = null
	var best_d := 12.0 # 3.5 m ao quadrado
	for n in get_tree().get_nodes_in_group("movable_prop"):
		var rb := n as RigidBody3D
		if rb == null or not is_instance_valid(rb) or rb.freeze or rb.mass > 16.0 or rb == target_player.get("held_prop"):
			continue
		var d := global_position.distance_squared_to(rb.global_position)
		if d < best_d and absf(rb.global_position.y - global_position.y) < 1.2:
			best = rb
			best_d = d
	return best


func start_throw(prop: RigidBody3D) -> void:
	state = State.THROW
	throw_timer = 0.0
	throw_prop = prop
	prop.set_meta("saved_layer", prop.collision_layer)
	prop.collision_layer = 0
	prop.freeze_mode = RigidBody3D.FREEZE_MODE_KINEMATIC
	prop.freeze = true
	velocity.x = 0.0
	velocity.z = 0.0
	play_anim("attack", 0.08, float(cfg["anim_scale"]) * 0.9, false)
	PropDamage.sfx(self, "grunt_brute", -3.0, 0.8)


func update_throw(delta: float) -> void:
	throw_timer += delta
	if throw_prop == null or not is_instance_valid(throw_prop):
		state = State.CHASE
		return
	var d := target_player.global_position - global_position
	d.y = 0.0
	if d.length_squared() > 0.01:
		face_dir(d.normalized(), delta * 10.0)
	var fwd := Vector3(sin(model_root.rotation.y), 0.0, cos(model_root.rotation.y))
	var hold := global_position + Vector3(0.0, float(cfg["height"]) + 0.2, 0.0) + fwd * 0.25
	throw_prop.global_position = throw_prop.global_position.lerp(hold, minf(1.0, delta * 9.0))
	throw_prop.rotation.y += delta * 3.0
	velocity.x = knockback_vel.x
	velocity.z = knockback_vel.z
	move_and_slide()
	if throw_timer >= 0.85:
		release_throw()


func release_throw() -> void:
	var rb := throw_prop
	throw_prop = null
	state = State.CHASE
	throw_cd = rng.randf_range(5.0, 8.0)
	if rb == null or not is_instance_valid(rb):
		return
	rb.freeze = false
	rb.collision_layer = int(rb.get_meta("saved_layer", 1))
	var aim := target_player.global_position + Vector3(0.0, 1.0, 0.0)
	if target_player is CharacterBody3D:
		var pv := (target_player as CharacterBody3D).velocity
		aim += Vector3(pv.x, 0.0, pv.z) * 0.35
	var dist := rb.global_position.distance_to(aim)
	var flight := clampf(dist / 13.0, 0.35, 1.1)
	var g := float(ProjectSettings.get_setting("physics/3d/default_gravity", 9.8))
	var v := (aim - rb.global_position) / flight
	v.y += 0.5 * g * flight
	thrown.append({"rb": rb, "t": 0.0, "hit": false, "damp": rb.linear_damp})
	rb.linear_damp = 0.0
	rb.linear_velocity = v
	rb.angular_velocity = Vector3(rng.randf_range(-6.0, 6.0), rng.randf_range(-6.0, 6.0), rng.randf_range(-6.0, 6.0))
	PropDamage.sfx(self, "hit_wood", -4.0, 0.6)


## Acompanha os objetos em voo: acertar o jogador machuca e empurra; depois de 2 s devolve o amortecimento.
func update_thrown(delta: float) -> void:
	for i in range(thrown.size() - 1, -1, -1):
		var t: Dictionary = thrown[i]
		var rb: RigidBody3D = t["rb"]
		if not is_instance_valid(rb):
			thrown.remove_at(i)
			continue
		t["t"] = float(t["t"]) + delta
		if not bool(t["hit"]) and float(t["t"]) > 0.05 and target_player != null and is_instance_valid(target_player):
			var pc := target_player.global_position + Vector3(0.0, 0.9, 0.0)
			if rb.global_position.distance_to(pc) < 1.0 and rb.linear_velocity.length() > 4.0:
				t["hit"] = true
				var dir := rb.linear_velocity.normalized()
				target_player.call("take_damage", clampf(9.0 + rb.mass * 0.9, 10.0, 22.0), dir, 5.5, String(cfg["label"]))
				PropDamage.sfx(rb, "hit_wood", -2.0, 0.8)
				if rb.is_in_group("breakable"):
					PropDamage.hit(rb, 1.0, dir, 0.2, rb.global_position)
		if float(t["t"]) > 2.0:
			if is_instance_valid(rb):
				rb.linear_damp = float(t["damp"])
			thrown.remove_at(i)


# ------------------------------------------------------------------ Luminoso explode

func start_fuse() -> void:
	if fuse_timer >= 0.0 or exploded:
		return
	state = State.FUSE
	fuse_timer = 0.9
	fuse_beep = 0.0
	velocity.x = 0.0
	velocity.z = 0.0
	play_anim("idle", 0.1, float(cfg["anim_scale"]) * 1.8, true)


func update_fuse(delta: float) -> void:
	fuse_timer -= delta
	fuse_beep -= delta
	if fuse_beep <= 0.0:
		fuse_beep = 0.16
		PropDamage.sfx(self, "hit_glass", -6.0, 0.7 + (0.9 - fuse_timer) * 0.9)
	velocity.x = knockback_vel.x
	velocity.z = knockback_vel.z
	move_and_slide()
	if fuse_timer <= 0.0:
		explode()


func explode() -> void:
	if exploded or not is_inside_tree():
		return
	exploded = true
	const RADIUS := 3.4
	var host := get_parent()
	var c := global_position + Vector3(0.0, 1.0, 0.0)
	if target_player != null and is_instance_valid(target_player):
		var pd := target_player.global_position + Vector3(0.0, 0.9, 0.0) - c
		if pd.length() < RADIUS:
			target_player.call("take_damage", lerpf(32.0, 10.0, pd.length() / RADIUS), Vector3(pd.x, 0.0, pd.z).normalized(), 8.0, "Explosão")
	for n in get_tree().get_nodes_in_group("enemy"):
		var e := n as EnemyAI
		if e == null or e == self:
			continue
		var ed := e.global_position + Vector3(0.0, 1.0, 0.0) - c
		if ed.length() < RADIUS:
			e.take_hit(lerpf(3.0, 1.0, ed.length() / RADIUS), Vector3(ed.x, 0.0, ed.z), 5.0)
	for n in get_tree().get_nodes_in_group("breakable"):
		var b := n as Node3D
		if b == null or not is_instance_valid(b) or b == self:
			continue
		var bd := PropDamage.center(b) - c
		if bd.length() < RADIUS:
			PropDamage.hit(b, 3.0, bd.normalized(), 2.0, PropDamage.center(b))
	for n in get_tree().get_nodes_in_group("movable_prop"):
		var rb := n as RigidBody3D
		if rb != null and is_instance_valid(rb) and rb.global_position.distance_to(c) < RADIUS:
			rb.apply_central_impulse((rb.global_position - c).normalized() * 6.0 + Vector3(0.0, 3.0, 0.0))
	PropDamage.burst(host, c, "spark", Color(0.4, 0.95, 1.0), 40, Vector3.UP)
	PropDamage.burst(host, c, "shard", Color(0.35, 0.75, 0.9), 14, Vector3.UP)
	var flash := OmniLight3D.new()
	flash.light_color = Color(0.55, 0.95, 1.0)
	flash.light_energy = 16.0
	flash.omni_range = 9.0
	host.add_child(flash)
	flash.global_position = c
	var tw := flash.create_tween()
	tw.tween_property(flash, "light_energy", 0.0, 0.45)
	tw.tween_callback(flash.queue_free)
	PropDamage.sfx(host, "break_metal", 2.0, 0.6)
	PropDamage.sfx(host, "hit_glass", 0.0, 0.5)
	remove_from_group("enemy")
	queue_free()


func start_attack() -> void:
	state = State.ATTACK
	attack_timer = float(cfg["attack_dur"])
	attack_hit_done = false
	velocity.x = 0.0
	velocity.z = 0.0
	play_anim("attack", 0.08, float(cfg["anim_scale"]) * 1.15, false)


func update_attack(delta: float) -> void:
	attack_timer -= delta
	if target_player != null and is_instance_valid(target_player):
		var d := target_player.global_position - global_position
		d.y = 0.0
		if d.length_squared() > 0.01:
			face_dir(d.normalized(), delta * 12.0)

	var elapsed := float(cfg["attack_dur"]) - attack_timer
	if not attack_hit_done and elapsed >= float(cfg["attack_hit"]):
		attack_hit_done = true
		apply_attack_hit()

	velocity.x = knockback_vel.x
	velocity.z = knockback_vel.z
	move_and_slide()

	if attack_timer <= 0.0:
		attack_cd_timer = float(cfg["attack_cd"])
		state = State.CHASE


func apply_attack_hit() -> void:
	if target_player == null or not is_instance_valid(target_player):
		return
	var diff := target_player.global_position - global_position
	var dist := Vector2(diff.x, diff.z).length()
	if dist > float(cfg["attack_range"]) + 0.55 or absf(diff.y) > 1.6:
		return
	var dir := Vector3(diff.x, 0.0, diff.z).normalized() if dist > 0.01 else Vector3.FORWARD
	if target_player.has_method("take_damage"):
		target_player.call("take_damage", float(cfg["attack_dmg"]), dir, float(cfg["knockback"]), String(cfg["label"]))


func take_hit(dmg: float, hit_dir: Vector3, push: float = 1.0) -> void:
	if state == State.DEAD:
		return
	var dmg_pts := dmg * 10.0
	hp -= dmg_pts
	flash_timer = 0.15
	knockback_vel = Vector3(hit_dir.x, 0.0, hit_dir.z).normalized() * clampf(push * (1.8 if kind == "brute" else 4.2), 1.5, 8.5)
	PropDamage.sfx(self, "hit_glass" if bool(cfg["electric"]) else "hit_flesh", -5.0, 0.68 if kind == "brute" else 1.05)
	PropDamage.sfx(self, "grunt_brute" if kind == "brute" else "grunt_%d" % randi_range(1, 3), -7.0)

	if hp <= 0.0:
		die()
		return

	poise_hits += 1.0
	if poise_hits >= float(cfg["poise"]):
		poise_hits = 0.0
		state = State.STAGGER
		stagger_timer = 0.34 if kind != "brute" else 0.24
		play_anim("hit", 0.06, float(cfg["anim_scale"]) * 1.15, false)
	elif state == State.PATROL or state == State.SEARCH:
		begin_chase()


func die() -> void:
	state = State.DEAD
	remove_from_group("enemy")
	collision_layer = 0
	collision_mask = 0
	velocity = Vector3.ZERO
	knockback_vel = Vector3.ZERO
	if throw_prop != null and is_instance_valid(throw_prop):
		throw_prop.freeze = false
		throw_prop.collision_layer = int(throw_prop.get_meta("saved_layer", 1))
		throw_prop = null
	var volatile := bool(cfg.get("explodes", false)) and not exploded
	if electric_light != null and not volatile:
		electric_light.visible = false
	for m in mats:
		m.set_shader_parameter("albedo_color", m.get_meta("base_albedo", Color.WHITE))
		m.set_shader_parameter("emission_energy", 3.0 if volatile else 0.0)
	if volatile:
		# o corpo ainda brilha por um instante e depois explode: da tempo de recuar
		if electric_light != null:
			electric_light.light_energy = 3.0
			electric_light.create_tween().tween_property(electric_light, "light_energy", 12.0, 0.55)
		get_tree().create_timer(0.55).timeout.connect(explode)
	if anim != null and anim.has_animation("death"):
		anim.play("death", 0.08)
		anim.speed_scale = float(cfg["anim_scale"])
		current_anim = "death"
	set_physics_process(false)


func face_dir(dir: Vector3, weight: float) -> void:
	if model_root == null or dir.length_squared() < 0.0001:
		return
	var target_yaw := atan2(dir.x, dir.z)
	model_root.rotation.y = lerp_angle(model_root.rotation.y, target_yaw, minf(1.0, weight))


func play_anim(anim_name: String, blend: float, speed: float, loop: bool) -> void:
	if anim == null or not anim.has_animation(anim_name):
		return
	if current_anim == anim_name and anim.is_playing():
		anim.speed_scale = speed
		return
	var res := anim.get_animation(anim_name)
	if res != null:
		res.loop_mode = Animation.LOOP_LINEAR if loop else Animation.LOOP_NONE
	anim.play(anim_name, blend)
	anim.speed_scale = speed
	current_anim = anim_name

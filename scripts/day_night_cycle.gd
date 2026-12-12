extends Node
class_name DayNightCycle

signal phase_changed(phase_name: String)

const PHASES := [
	{
		"name": "Noite",
		"bg": Color(0.032, 0.062, 0.118),
		"ambient": Color(0.20, 0.32, 0.48),
		"ambient_energy": 0.62,
		"fog": Color(0.052, 0.102, 0.178),
		"fog_density": 0.0028,
		"light_col": Color(0.46, 0.68, 0.96),
		"light_energy": 0.78,
		"light_pitch": -48.0,
		"light_yaw": 34.0,
		"sky_mid": Color(0.04, 0.09, 0.17),
		"sky_far": Color(0.07, 0.14, 0.24),
		"lamp": 1.0,
		"shop": 1.0,
		"rain": 1.0,
		"night": 1.0,
		"shadow_indigo": Color(0.04, 0.09, 0.16),
	},
	{
		"name": "Madrugada",
		"bg": Color(0.012, 0.024, 0.052),
		"ambient": Color(0.07, 0.14, 0.24),
		"ambient_energy": 0.36,
		"fog": Color(0.024, 0.052, 0.095),
		"fog_density": 0.0034,
		"light_col": Color(0.30, 0.48, 0.78),
		"light_energy": 0.46,
		"light_pitch": -62.0,
		"light_yaw": 12.0,
		"sky_mid": Color(0.02, 0.05, 0.10),
		"sky_far": Color(0.04, 0.08, 0.16),
		"lamp": 1.0,
		"shop": 0.92,
		"rain": 0.95,
		"night": 1.0,
		"shadow_indigo": Color(0.02, 0.05, 0.10),
	},
	{
		"name": "Amanhecer",
		"bg": Color(0.28, 0.20, 0.30),
		"ambient": Color(0.42, 0.34, 0.44),
		"ambient_energy": 0.46,
		"fog": Color(0.32, 0.25, 0.32),
		"fog_density": 0.0065,
		"light_col": Color(1.0, 0.70, 0.50),
		"light_energy": 0.78,
		"light_pitch": -20.0,
		"light_yaw": -68.0,
		"sky_mid": Color(0.18, 0.14, 0.24),
		"sky_far": Color(0.30, 0.22, 0.32),
		"lamp": 0.45,
		"shop": 0.60,
		"rain": 0.50,
		"night": 0.45,
		"shadow_indigo": Color(0.07, 0.05, 0.13),
	},
	{
		"name": "Dia",
		"bg": Color(0.32, 0.46, 0.64),
		"ambient": Color(0.50, 0.60, 0.72),
		"ambient_energy": 0.64,
		"fog": Color(0.38, 0.48, 0.60),
		"fog_density": 0.0045,
		"light_col": Color(0.95, 0.97, 1.0),
		"light_energy": 1.05,
		"light_pitch": -66.0,
		"light_yaw": -28.0,
		"sky_mid": Color(0.20, 0.28, 0.40),
		"sky_far": Color(0.32, 0.42, 0.54),
		"lamp": 0.0,
		"shop": 0.20,
		"rain": 0.12,
		"night": 0.0,
		"shadow_indigo": Color(0.08, 0.11, 0.18),
	},
	{
		"name": "Tarde",
		"bg": Color(0.34, 0.44, 0.58),
		"ambient": Color(0.54, 0.52, 0.52),
		"ambient_energy": 0.60,
		"fog": Color(0.38, 0.42, 0.48),
		"fog_density": 0.0050,
		"light_col": Color(1.0, 0.88, 0.72),
		"light_energy": 0.98,
		"light_pitch": -44.0,
		"light_yaw": 48.0,
		"sky_mid": Color(0.22, 0.26, 0.36),
		"sky_far": Color(0.34, 0.38, 0.48),
		"lamp": 0.0,
		"shop": 0.24,
		"rain": 0.0,
		"night": 0.0,
		"shadow_indigo": Color(0.08, 0.09, 0.16),
	},
	{
		"name": "Entardecer",
		"bg": Color(0.36, 0.18, 0.18),
		"ambient": Color(0.44, 0.28, 0.32),
		"ambient_energy": 0.48,
		"fog": Color(0.38, 0.22, 0.22),
		"fog_density": 0.0060,
		"light_col": Color(1.0, 0.56, 0.28),
		"light_energy": 0.88,
		"light_pitch": -18.0,
		"light_yaw": 74.0,
		"sky_mid": Color(0.18, 0.11, 0.18),
		"sky_far": Color(0.30, 0.18, 0.22),
		"lamp": 0.45,
		"shop": 0.62,
		"rain": 0.35,
		"night": 0.40,
		"shadow_indigo": Color(0.09, 0.05, 0.14),
	},
	{
		"name": "Crepúsculo",
		"bg": Color(0.10, 0.08, 0.20),
		"ambient": Color(0.24, 0.18, 0.36),
		"ambient_energy": 0.58,
		"fog": Color(0.14, 0.11, 0.24),
		"fog_density": 0.0055,
		"light_col": Color(0.72, 0.46, 0.78),
		"light_energy": 0.52,
		"light_pitch": -28.0,
		"light_yaw": 58.0,
		"sky_mid": Color(0.09, 0.08, 0.18),
		"sky_far": Color(0.15, 0.13, 0.26),
		"lamp": 0.88,
		"shop": 0.92,
		"rain": 0.75,
		"night": 0.85,
		"shadow_indigo": Color(0.06, 0.04, 0.14),
	},
	{
		"name": "Anoitecer",
		"bg": Color(0.03, 0.05, 0.11),
		"ambient": Color(0.30, 0.42, 0.58),
		"ambient_energy": 0.85,
		"fog": Color(0.05, 0.09, 0.16),
		"fog_density": 0.0034,
		"light_col": Color(0.44, 0.58, 0.88),
		"light_energy": 1.0,
		"light_pitch": -40.0,
		"light_yaw": 44.0,
		"sky_mid": Color(0.04, 0.07, 0.15),
		"sky_far": Color(0.07, 0.12, 0.22),
		"lamp": 0.96,
		"shop": 0.98,
		"rain": 0.95,
		"night": 1.0,
		"shadow_indigo": Color(0.035, 0.055, 0.12),
	},
]

@export var phase_duration: float = 32.0
@export var paused: bool = false

var cycle_pos: float = 0.0 # 0.0 .. 8.0 em loop continuo
var current_phase_idx: int = -1
var current_rain_factor: float = 1.0
var current_night_factor: float = 1.0

var world_env: Environment
var sky_light: DirectionalLight3D
var post_mat: ShaderMaterial
var skyline_mid_mat: StandardMaterial3D
var skyline_far_mat: StandardMaterial3D
var skyline_win_mat: StandardMaterial3D
var lamp_lights: Array[Dictionary] = []
var shop_lights: Array[Dictionary] = []


func register_lamp_light(light: Light3D, base_energy: float) -> void:
	lamp_lights.append({"node": light, "base": base_energy})


func register_shop_light(light: OmniLight3D, base_energy: float) -> void:
	shop_lights.append({"node": light, "base": base_energy})


func get_phase_name() -> String:
	var idx := int(floorf(cycle_pos)) % PHASES.size()
	return str(PHASES[idx]["name"])


func get_rain_factor() -> float:
	return current_rain_factor


func get_night_factor() -> float:
	return current_night_factor


func is_daytime() -> bool:
	return current_night_factor < 0.35


func skip_to_next_phase() -> void:
	var next_idx := (int(floorf(cycle_pos)) + 1) % PHASES.size()
	cycle_pos = float(next_idx)
	apply_state()


func _process(delta: float) -> void:
	if not paused and phase_duration > 0.0:
		cycle_pos = fposmod(cycle_pos + delta / phase_duration, float(PHASES.size()))
	apply_state()


func apply_state() -> void:
	var count := PHASES.size()
	var idx_a := int(floorf(cycle_pos)) % count
	var idx_b := (idx_a + 1) % count
	var frac: float = cycle_pos - floorf(cycle_pos)
	# Segura 55% do tempo no clima puro da fase e faz transicao suave nos 45% finais
	var t := smoothstep(0.55, 1.0, frac)

	var a: Dictionary = PHASES[idx_a]
	var b: Dictionary = PHASES[idx_b]

	if world_env != null:
		world_env.background_color = (a["bg"] as Color).lerp(b["bg"], t)
		world_env.ambient_light_color = (a["ambient"] as Color).lerp(b["ambient"], t)
		world_env.ambient_light_energy = lerpf(a["ambient_energy"], b["ambient_energy"], t)
		world_env.fog_light_color = (a["fog"] as Color).lerp(b["fog"], t)
		world_env.fog_density = lerpf(a["fog_density"], b["fog_density"], t)
		if world_env.volumetric_fog_enabled:
			world_env.volumetric_fog_emission = world_env.fog_light_color * 0.45
			# Névoa volumétrica leve: até 0.0085 à noite e 0.0045 de dia
			world_env.volumetric_fog_density = lerpf(0.0045, 0.0085, lerpf(a["night"], b["night"], t))

	if sky_light != null:
		sky_light.light_color = (a["light_col"] as Color).lerp(b["light_col"], t)
		sky_light.light_energy = lerpf(a["light_energy"], b["light_energy"], t)
		var pitch := lerpf(a["light_pitch"], b["light_pitch"], t)
		var yaw := rad_to_deg(lerp_angle(deg_to_rad(a["light_yaw"]), deg_to_rad(b["light_yaw"]), t))
		sky_light.rotation_degrees = Vector3(pitch, yaw, 0.0)

	if skyline_mid_mat != null:
		skyline_mid_mat.albedo_color = (a["sky_mid"] as Color).lerp(b["sky_mid"], t)
	if skyline_far_mat != null:
		skyline_far_mat.albedo_color = (a["sky_far"] as Color).lerp(b["sky_far"], t)

	var lamp_f := lerpf(a["lamp"], b["lamp"], t)
	var shop_f := lerpf(a["shop"], b["shop"], t)
	current_rain_factor = lerpf(a["rain"], b["rain"], t)
	current_night_factor = lerpf(a["night"], b["night"], t)
	if skyline_win_mat != null:
		skyline_win_mat.emission_energy_multiplier = 1.45 * lamp_f
	for entry in lamp_lights:
		var l: Light3D = entry["node"]
		if is_instance_valid(l):
			l.light_energy = float(entry["base"]) * lamp_f
			l.visible = l.light_energy > 0.05
	for entry in shop_lights:
		var s: OmniLight3D = entry["node"]
		if is_instance_valid(s):
			s.light_energy = float(entry["base"]) * shop_f
			s.visible = s.light_energy > 0.05

	if post_mat != null:
		post_mat.set_shader_parameter("shadow_indigo", (a["shadow_indigo"] as Color).lerp(b["shadow_indigo"], t))

	if idx_a != current_phase_idx:
		current_phase_idx = idx_a
		phase_changed.emit(str(a["name"]))

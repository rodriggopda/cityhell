extends Control
class_name EnemyHpBars
# Barra de vida sobre cada inimigo que ja percebeu o jogador (perseguindo, atacando ou atordoado).
# Segue a camera, some devagar quando o inimigo desiste e deixa um rastro claro no dano recebido.

const MAX_DIST := 26.0
const COL_BG := Color(0.05, 0.06, 0.075, 0.85)
const COL_EDGE := Color(0.30, 0.34, 0.40, 0.8)
const COL_HP := Color(0.78, 0.17, 0.15)
const COL_TRAIL := Color(0.95, 0.86, 0.70)

var cam: Camera3D
var view_scale := Vector2.ONE
var track: Dictionary = {} # instance id -> {"alpha": float, "trail": float}


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)


## camera: a do jogador; scale: tamanho da tela dividido pelo tamanho da viewport do mundo.
func refresh(camera: Camera3D, scale: Vector2, delta: float) -> void:
	cam = camera
	view_scale = scale
	var seen := {}
	for n in get_tree().get_nodes_in_group("enemy"):
		var e := n as EnemyAI
		if e == null or not is_instance_valid(e):
			continue
		var id := e.get_instance_id()
		seen[id] = true
		var aware := e.state == EnemyAI.State.CHASE or e.state == EnemyAI.State.ATTACK or e.state == EnemyAI.State.STAGGER or e.state == EnemyAI.State.THROW or e.state == EnemyAI.State.FUSE
		var frac := clampf(e.hp / maxf(e.max_hp, 1.0), 0.0, 1.0)
		var t: Dictionary = track.get(id, {"alpha": 0.0, "trail": frac, "frac": frac, "ref": e})
		t["ref"] = e
		t["frac"] = frac
		t["alpha"] = move_toward(float(t["alpha"]), 1.0 if aware else 0.0, delta * (6.0 if aware else 1.2))
		t["trail"] = move_toward(float(t["trail"]), frac, delta * 0.45) if float(t["trail"]) > frac else frac
		track[id] = t
	for id in track.keys():
		if not seen.has(id):
			track.erase(id)
	queue_redraw()


func _draw() -> void:
	if cam == null or not is_instance_valid(cam):
		return
	var cam_pos := cam.global_position
	for id in track:
		var t: Dictionary = track[id]
		var e: EnemyAI = t["ref"]
		if float(t["alpha"]) <= 0.02 or not is_instance_valid(e):
			continue
		var anchor := e.global_position + Vector3(0.0, float(e.cfg["height"]) + 0.3, 0.0)
		if cam.is_position_behind(anchor) or cam_pos.distance_to(anchor) > MAX_DIST:
			continue
		var p := cam.unproject_position(anchor) * view_scale
		var a := float(t["alpha"])
		var w := 56.0 if e.kind == "brute" else 38.0
		var h := 6.0 if e.kind == "brute" else 5.0
		var box := Rect2(p - Vector2(w * 0.5, h), Vector2(w, h))
		draw_rect(box.grow(1.0), Color(COL_BG.r, COL_BG.g, COL_BG.b, COL_BG.a * a))
		draw_rect(Rect2(box.position, Vector2(w * float(t["trail"]), h)), Color(COL_TRAIL.r, COL_TRAIL.g, COL_TRAIL.b, 0.85 * a))
		draw_rect(Rect2(box.position, Vector2(w * float(t["frac"]), h)), Color(COL_HP.r, COL_HP.g, COL_HP.b, a))
		draw_rect(box.grow(1.0), Color(COL_EDGE.r, COL_EDGE.g, COL_EDGE.b, COL_EDGE.a * a), false, 1.0)

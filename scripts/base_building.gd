class_name BaseBuilding
extends Node3D
## Base de sobreviventes V1: 4 pontos fixos de construcao, abrigo de pessoas carregadas e contador no HUD.

const SHELTER_RADIUS := 3.0
const BUILD_RADIUS := 2.0

# Pontos fixos na calcada, custo em itens do catalogo (ids de InventorySystem.CATALOG)
const SPOTS := {
	"barricada": {"pos": Vector3(-9.5, 0.0, 3.0), "name": "Barricada", "cost": {"pecas_carro": 2}},
	"cama": {"pos": Vector3(-7.0, 0.0, 3.0), "name": "Cama", "cost": {"food": 2, "remedios": 1}},
	"bancada": {"pos": Vector3(-7.0, 0.0, 5.5), "name": "Bancada", "cost": {"caixa_ferramentas": 1, "chave_boca": 1}},
	"gerador": {"pos": Vector3(-9.5, 0.0, 5.5), "name": "Gerador", "cost": {"gasolina": 2, "pecas_moto": 1}},
}

var alley: Node
var player: Player3D
var built: Dictionary = {}
var sheltered_count: int = 0
var last_carried: Node3D = null
var counter_label: Label
var toast_label: Label
var toast_t: float = 0.0


func setup(p_alley: Node, p_player: Player3D) -> void:
	alley = p_alley
	player = p_player
	var hud := CanvasLayer.new()
	hud.layer = 6
	add_child(hud)
	counter_label = Label.new()
	counter_label.position = Vector2(16, 120)
	counter_label.add_theme_font_size_override("font_size", 20)
	hud.add_child(counter_label)
	toast_label = Label.new()
	toast_label.position = Vector2(16, 150)
	toast_label.add_theme_font_size_override("font_size", 18)
	hud.add_child(toast_label)
	_refresh_counter()


func _process(delta: float) -> void:
	if player == null:
		return
	# Detecta a soltada de uma pessoa carregada perto da cama: ela fica abrigada
	var carried := player.carried_npc
	if last_carried != null and carried != last_carried and is_instance_valid(last_carried):
		if built.has("cama") and player.global_position.distance_to(SPOTS["cama"]["pos"]) < SHELTER_RADIUS:
			_shelter(last_carried)
	last_carried = carried if carried != null and is_instance_valid(carried) else null
	if toast_t > 0.0:
		toast_t -= delta
		if toast_t <= 0.0:
			toast_label.text = ""


## Texto do balao quando o jogador esta perto de um ponto livre (vazio se nao houver).
func get_prompt() -> String:
	if player == null or player.is_carrying():
		return ""
	var key := _nearest_spot()
	if key == "" or built.has(key):
		return ""
	return "Construir %s (E)" % SPOTS[key]["name"]


## Chamado pelo jogador ao apertar E. Devolve true quando consumiu a acao.
func try_interact() -> bool:
	if player == null or player.is_carrying():
		return false
	var key := _nearest_spot()
	if key == "" or built.has(key):
		return false
	_try_build(key)
	return true


func _nearest_spot() -> String:
	var best := ""
	var best_d := BUILD_RADIUS
	for key in SPOTS:
		var d := player.global_position.distance_to(SPOTS[key]["pos"])
		if d < best_d:
			best_d = d
			best = key
	return best


func _try_build(key: String) -> void:
	var inv: InventorySystem = player.inventory
	var cost: Dictionary = SPOTS[key]["cost"]
	for id in cost:
		if inv == null or inv.count_of(id) < int(cost[id]):
			_toast("Faltam materiais para %s" % SPOTS[key]["name"])
			return
	for id in cost:
		_consume(inv, id, int(cost[id]))
	built[key] = true
	_build_visual(key)
	_toast("%s pronto" % SPOTS[key]["name"])
	_refresh_counter()


func _consume(inv: InventorySystem, id: String, amount: int) -> void:
	var left := amount
	for i in range(inv.slots.size() - 1, -1, -1):
		if left <= 0:
			break
		if str(inv.slots[i].get("id", "")) != id:
			continue
		var c := int(inv.slots[i].get("count", 1))
		var take := mini(c, left)
		left -= take
		if c - take <= 0:
			inv.slots.remove_at(i)
		else:
			inv.slots[i]["count"] = c - take
	inv.inventory_changed.emit()


func _shelter(n: Node3D) -> void:
	sheltered_count += 1
	n.remove_from_group("carryable_npc")
	(n as CollisionObject3D).collision_layer = 0
	n.visible = false
	_toast("%s abrigado" % str(n.get_meta("npc_label", "Sobrevivente")))
	_refresh_counter()


func _refresh_counter() -> void:
	if counter_label != null:
		counter_label.text = "Abrigados: %d   |   Construções: %d/%d" % [sheltered_count, built.size(), SPOTS.size()]


func _toast(msg: String) -> void:
	if toast_label != null:
		toast_label.text = msg
		toast_t = 2.5


func _build_visual(key: String) -> void:
	var p: Vector3 = SPOTS[key]["pos"]
	var mat: Material = alley.pixel_mat(alley.mat_tex("res://assets/textures/materials/reboco_pintado.png", "res://assets/textures/plaster_wall.png"), Vector3(0.9, 0.9, 0.9), 0.85, 0.0, Color(0.78, 0.62, 0.46))
	match key:
		"barricada":
			for i in 3:
				alley.add_static_box(self, Vector3(1.8, 0.45, 0.22), p + Vector3(0.0, 0.25 + i * 0.5, 0.0), mat, true)
		"cama":
			alley.add_static_box(self, Vector3(1.0, 0.25, 2.0), p + Vector3(0.0, 0.35, 0.0), mat, true)
			alley.add_static_box(self, Vector3(0.9, 0.18, 0.5), p + Vector3(0.0, 0.6, -0.7), mat, false)
		"bancada":
			alley.add_static_box(self, Vector3(1.6, 0.08, 0.7), p + Vector3(0.0, 0.95, 0.0), mat, true)
			alley.add_static_box(self, Vector3(1.5, 0.92, 0.1), p + Vector3(0.0, 0.46, -0.3), mat, true)
		"gerador":
			alley.add_static_box(self, Vector3(0.9, 0.7, 0.6), p + Vector3(0.0, 0.35, 0.0), mat, true)
			alley.add_light(self, p + Vector3(0.0, 1.2, 0.0), Color(1.0, 0.80, 0.50), 2.4, 5.0, "lamp")

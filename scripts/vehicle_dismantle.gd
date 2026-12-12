class_name VehicleDismantle
extends RefCounted
# Desmontagem de veiculos: so na area da Oficina Marcos e com uma ferramenta de mecanico no inventario.
# Cada veiculo rende 3 etapas: pecas, pecas, gasolina. Depois fica marcado como desmontado.

const WORKSHOP_AREA := Rect2(5.9, -12.6, 9.4, 10.4) # x, z, largura, profundidade: galpao mais a baia da frente
const REACH := 2.4
const DURATION := 1.2
const STAGES := ["parts", "parts", "gasolina"]
const TOOL_NAMES := {"chave_boca": "Chave de Boca", "chave_roda": "Chave de Roda", "caixa_ferramentas": "Caixa de Ferramentas"}


static func in_workshop(pos: Vector3) -> bool:
	return WORKSHOP_AREA.has_point(Vector2(pos.x, pos.z))


static func is_moto(vehicle: Node3D) -> bool:
	return "moto" in str(vehicle.get_meta("prop_label", "")).to_lower()


static func stage_of(vehicle: Node3D) -> int:
	return int(vehicle.get_meta("dismantle_stage", 0))


static func is_done(vehicle: Node3D) -> bool:
	return stage_of(vehicle) >= STAGES.size()


## Veiculo mais proximo ao alcance do jogador (conta pela lataria, nao pelo centro).
static func find_target(player: Node3D) -> Node3D:
	var best: Node3D = null
	var best_d := REACH
	for n in player.get_tree().get_nodes_in_group("breakable"):
		var v := n as Node3D
		if v == null or str(v.get_meta("kind", "")) != "vehicle":
			continue
		var d := PropDamage.closest_point(v, player.global_position)
		d.y = player.global_position.y
		var dist := d.distance_to(player.global_position)
		if dist < best_d:
			best_d = dist
			best = v
	return best


static func at_workshop(vehicle: Node3D, player_pos: Vector3) -> bool:
	return in_workshop(player_pos) and in_workshop(PropDamage.center(vehicle))


## Mensagem do motivo de nao poder desmontar agora, ou "" quando pode.
static func block_reason(vehicle: Node3D, player_pos: Vector3, inv: InventorySystem) -> String:
	if not at_workshop(vehicle, player_pos):
		return "Desmonte veículos na Oficina Marcos"
	if is_done(vehicle):
		return "Veículo sem peças aproveitáveis"
	if inv == null or inv.find_tool() == "":
		return "Precisa de Chave de Boca, Chave de Roda ou Caixa de Ferramentas"
	return ""


static func prompt(vehicle: Node3D, player_pos: Vector3, inv: InventorySystem, pad: bool) -> String:
	if not at_workshop(vehicle, player_pos):
		return ""
	if is_done(vehicle):
		return "Veículo sem peças aproveitáveis"
	var key := "[X]" if pad else "[R]"
	var tool_id := inv.find_tool() if inv != null else ""
	if tool_id == "":
		return "%s Desmontar (precisa de Chave de Boca / Ferramentas)" % key
	return "%s Desmontar Veículo (%s)" % [key, TOOL_NAMES[tool_id]]


## Entrega a etapa atual ao inventario. Retorna false (sem avancar) se a mochila estiver cheia.
static func finish_stage(vehicle: Node3D, inv: InventorySystem) -> bool:
	var stage := stage_of(vehicle)
	var reward: String = STAGES[stage]
	if reward == "parts":
		reward = "pecas_moto" if is_moto(vehicle) else "pecas_carro"
	if not inv.add_item(InventorySystem.make_item(reward)):
		return false
	vehicle.set_meta("dismantle_stage", stage + 1)
	if stage + 1 >= STAGES.size():
		vehicle.set_meta("dismantled", true)
		inv.status_message.emit("Veículo desmontado: sem peças aproveitáveis")
	return true

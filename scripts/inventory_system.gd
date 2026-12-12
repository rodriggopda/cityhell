class_name InventorySystem
extends Node

signal inventory_changed()
signal equipped_changed(item: Dictionary)
signal item_used(item: Dictionary)
signal status_message(msg: String)

const MAX_SLOTS := 12
const MAX_WEIGHT := 18.0

var slots: Array[Dictionary] = []
var equipped_index: int = 1


func _ready() -> void:
	reset_defaults()


func reset_defaults() -> void:
	slots.clear()
	slots.append({
		"id": "fists",
		"name": "Mãos Livres",
		"short": "MÃOS",
		"category": "weapon",
		"count": 1,
		"max_stack": 1,
		"weight": 0.0,
		"equip_mode": "fists",
		"locked": true,
		"desc": "Soco rápido em combo de 3 golpes e empurrão corpo a corpo.",
	})
	slots.append({
		"id": "crowbar",
		"name": "Pé-de-cabra",
		"short": "PÉ-DE-CABRA",
		"category": "weapon",
		"count": 1,
		"max_stack": 1,
		"weight": 1.8,
		"equip_mode": "crowbar",
		"locked": false,
		"desc": "Barra de aço pesada para combate, caixas e veículos.",
	})
	slots.append({
		"id": "flashlight",
		"name": "Lanterna",
		"short": "LANTERNA",
		"category": "gear",
		"count": 1,
		"max_stack": 1,
		"weight": 0.4,
		"equip_mode": "tool",
		"locked": true,
		"desc": "Lanterna tática acoplada na mão esquerda (atalho F).",
	})
	equipped_index = 1
	inventory_changed.emit()
	equipped_changed.emit(get_equipped())


func get_equipped() -> Dictionary:
	if equipped_index >= 0 and equipped_index < slots.size():
		return slots[equipped_index]
	return slots[0] if not slots.is_empty() else {}


func get_total_weight() -> float:
	var total := 0.0
	for s in slots:
		total += float(s.get("weight", 0.5)) * float(maxi(1, int(s.get("count", 1))))
	return total


func get_weight_label() -> String:
	var ratio := get_total_weight() / MAX_WEIGHT
	if ratio < 0.25:
		return "MUITO LEVE"
	if ratio < 0.55:
		return "LEVE"
	if ratio < 0.85:
		return "MÉDIO"
	return "PESADO"


func equip_slot(index: int) -> bool:
	if index < 0 or index >= slots.size():
		return false
	var item := slots[index]
	if str(item.get("category", "")) == "consumable":
		use_slot(index)
		return true
	equipped_index = index
	equipped_changed.emit(item)
	inventory_changed.emit()
	status_message.emit("Equipado: %s" % str(item.get("name", "Item")))
	return true


func cycle_equip(step: int) -> void:
	if slots.is_empty():
		return
	var next_idx := (equipped_index + step + slots.size()) % slots.size()
	equipped_index = next_idx
	equipped_changed.emit(slots[equipped_index])
	inventory_changed.emit()


func add_item(item: Dictionary) -> bool:
	var item_id := str(item.get("id", ""))
	var add_count := maxi(1, int(item.get("count", 1)))
	var max_stack := maxi(1, int(item.get("max_stack", 1)))
	if max_stack > 1:
		for s in slots:
			if str(s.get("id", "")) == item_id and int(s.get("count", 1)) < max_stack:
				var space := max_stack - int(s.get("count", 1))
				var moved := mini(space, add_count)
				s["count"] = int(s.get("count", 1)) + moved
				add_count -= moved
				if add_count <= 0:
					inventory_changed.emit()
					status_message.emit("+ %s" % str(item.get("name", "Item")))
					return true
	if slots.size() >= MAX_SLOTS:
		status_message.emit("Mochila cheia (%d/%d)" % [slots.size(), MAX_SLOTS])
		return false
	var copy := item.duplicate(true)
	copy["count"] = add_count
	if not copy.has("weight"):
		copy["weight"] = 0.6
	slots.append(copy)
	inventory_changed.emit()
	status_message.emit("Guardado: %s" % str(copy.get("name", "Item")))
	return true


func use_slot(index: int) -> Dictionary:
	if index < 0 or index >= slots.size():
		return {}
	var item := slots[index]
	var cat := str(item.get("category", ""))
	if cat != "consumable":
		equip_slot(index)
		return item
	var used := item.duplicate(true)
	var cnt := int(item.get("count", 1)) - 1
	if cnt <= 0:
		slots.remove_at(index)
		if equipped_index >= slots.size():
			equipped_index = maxi(0, slots.size() - 1)
	else:
		item["count"] = cnt
	inventory_changed.emit()
	equipped_changed.emit(get_equipped())
	item_used.emit(used)
	status_message.emit("Usou: %s" % str(used.get("name", "Item")))
	return used


func drop_slot(index: int) -> Dictionary:
	if index < 0 or index >= slots.size():
		return {}
	var item := slots[index]
	if bool(item.get("locked", false)):
		status_message.emit("Não é possível soltar %s" % str(item.get("name", "")))
		return {}
	var dropped := item.duplicate(true)
	slots.remove_at(index)
	if equipped_index >= slots.size():
		equipped_index = maxi(0, slots.size() - 1)
	inventory_changed.emit()
	equipped_changed.emit(get_equipped())
	status_message.emit("Soltou: %s" % str(dropped.get("name", "Item")))
	return dropped


## Catalogo: id -> [nome, curto, categoria, peso, max_stack, descricao, ferramenta]. Categorias: weapon, consumable (aba MEDICO), gear (aba ITENS), ammo.
const CATALOG := {
	"crowbar": ["Pé-de-cabra", "PÉ-DE-CABRA", "weapon", 1.8, 1, "Barra de aço pesada para combate, caixas e veículos.", false],
	"bat": ["Porrete", "PORRETE", "weapon", 1.5, 1, "Porrete de madeira reforçado com abraçadeira e pregos.", false],
	"inhibitor": ["Inibidor", "INIBIDOR", "consumable", 0.35, 4, "Estabilizador químico da Farmácia Central para conter sobrecargas.", false],
	"blood_bag": ["Bolsa de Sangue", "SANGUE", "consumable", 0.55, 4, "Bolsa de transfusão para repor sangue perdido.", false],
	"medkit": ["Kit Médico", "KIT MÉD.", "consumable", 0.8, 4, "Ataduras e antisséptico para curar ferimentos.", false],
	"ammo_38": ["Munição .38", "MUN .38", "ammo", 0.08, 36, "Cartuchos calibre .38 para revólver ou carabina.", false],
	"remedios": ["Remédios", "REMÉDIOS", "consumable", 0.3, 6, "Analgésicos e suprimentos da farmácia.", false],
	"garrafa_agua": ["Garrafa de Água", "ÁGUA", "consumable", 0.6, 4, "Água potável para matar a sede e aguentar a rua.", false],
	"food": ["Mantimentos", "COMIDA", "consumable", 0.7, 6, "Enlatados secos para recuperar energia.", false],
	"pilhas": ["Pilhas", "PILHAS", "gear", 0.2, 8, "Pilhas AA para lanternas e rádios.", false],
	"gasolina": ["Gasolina", "GASOLINA", "gear", 3.5, 4, "Combustível útil para geradores e veículos.", false],
	"pecas_carro": ["Peças de Carro", "P. CARRO", "gear", 2.4, 6, "Peças de motor e lataria recuperadas de carros.", false],
	"pecas_moto": ["Peças de Moto", "P. MOTO", "gear", 1.6, 6, "Peças de motor e quadro recuperadas de motos.", false],
	"chave_boca": ["Chave de Boca", "CH. BOCA", "gear", 0.9, 1, "Ferramenta de aperto para desmontar veículos na oficina.", true],
	"chave_roda": ["Chave de Roda", "CH. RODA", "gear", 1.4, 1, "Chave em cruz para soltar rodas e parafusos pesados.", true],
	"caixa_ferramentas": ["Caixa de Ferramentas", "FERRAMENTAS", "gear", 2.8, 1, "Conjunto completo de ferramentas de mecânico.", true],
}
## Trechos do rotulo do prop (minusculos) -> id do catalogo. A primeira correspondencia vale.
const LABEL_IDS := [
	["ferrament", "caixa_ferramentas"], ["chave de boca", "chave_boca"], ["chave de roda", "chave_roda"],
	["peças de carro", "pecas_carro"], ["peças de moto", "pecas_moto"], ["pilha", "pilhas"],
	["água", "garrafa_agua"], ["agua", "garrafa_agua"], ["galão", "gasolina"], ["gasolina", "gasolina"],
	["kit", "medkit"], ["médic", "medkit"], ["medic", "medkit"], ["muni", "ammo_38"], [".38", "ammo_38"],
	["reméd", "remedios"], ["remed", "remedios"], ["mantiment", "food"],
]
const TOOL_IDS := ["chave_boca", "chave_roda", "caixa_ferramentas"]


static func make_item(id: String, count: int = 1) -> Dictionary:
	var key := "pecas_moto" if id == "moto_parts" else id
	var c: Array = CATALOG[key]
	var mode := "crowbar" if (key == "crowbar" or key == "bat") else "item"
	return {
		"id": key, "name": c[0], "short": c[1], "category": c[2], "count": count,
		"max_stack": c[4], "weight": c[3], "equip_mode": mode, "locked": false,
		"desc": c[5], "tool": c[6],
	}


static func make_item_from_prop(label: String) -> Dictionary:
	var low := label.to_lower()
	for entry in LABEL_IDS:
		if low.contains(entry[0]):
			return make_item(entry[1], 6 if entry[1] == "ammo_38" else 1)
	return {
		"id": low.replace(" ", "_"),
		"name": label,
		"short": label.to_upper().substr(0, 10),
		"category": "gear",
		"count": 1,
		"max_stack": 4,
		"weight": 0.9,
		"equip_mode": "item",
		"locked": false,
		"desc": "Item coletado no cenário.",
	}


func count_of(id: String) -> int:
	var n := 0
	for s in slots:
		if str(s.get("id", "")) == id:
			n += int(s.get("count", 1))
	return n


## Primeira ferramenta de mecanico carregada, ou "" se nao houver.
func find_tool() -> String:
	for id in TOOL_IDS:
		if count_of(id) > 0:
			return id
	return ""

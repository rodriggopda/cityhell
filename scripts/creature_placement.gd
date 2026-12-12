class_name CreaturePlacement
extends RefCounted
# Distribuicao das criaturas pelo mapa conforme o ROTEIRO:
# de dia ficam escondidas em predios escuros, becos e telhados; a noite rondam as avenidas.
# Sombrio = zombie_thin, Luminescente = zombie_electric, Brutamontes = brute.
#
# As posicoes vem de marcadores no cenario (grupo "enemy_spawn", pasta EnemySpawns em
# scenes/world/city_static.tscn). Para mexer numa criatura, mova o marcador no editor e
# ajuste as metas: kind, dormant_by_day, roam_day, roam_night.


static func spawn_all(world: Node3D, player: Node3D, day_cycle: DayNightCycle) -> void:
	var seed_val := 200
	for m in _markers(world):
		seed_val += 1
		var mk := m as Marker3D
		var e := EnemyAI.spawn(world, String(mk.get_meta("kind", "zombie_thin")), mk.global_position, mk.global_rotation.y, player, day_cycle, seed_val)
		e.dormant_by_day = bool(mk.get_meta("dormant_by_day", false))
		e.roam_day = float(mk.get_meta("roam_day", 2.0))
		e.roam_night = float(mk.get_meta("roam_night", 8.0))


# Marcadores na ordem da cena (a ordem define a seed de cada criatura)
static func _markers(root: Node) -> Array:
	var found: Array = []
	if root.is_in_group("enemy_spawn") and root is Marker3D:
		found.append(root)
	for c in root.get_children():
		found.append_array(_markers(c))
	return found

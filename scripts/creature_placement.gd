class_name CreaturePlacement
extends RefCounted
# Distribuicao das criaturas pelo mapa conforme o ROTEIRO:
# de dia ficam escondidas em predios escuros, becos e telhados; a noite rondam as avenidas.
# Sombrio = zombie_thin, Luminescente = zombie_electric, Brutamontes = brute.

# Covil: [tipo, posicao, giro, dorme de dia, alcance de dia, alcance de noite]
const SPAWNS := [
	# Predios escuros (dormem em grupos pequenos; o Mercadinho e o primeiro contato tenso)
	["zombie_thin", Vector3(3.4, 0.3, -11.4), 2.6, true, 0.9, 0.9],
	["zombie_thin", Vector3(-1.6, 0.3, -11.6), 3.4, true, 0.9, 0.9],
	["zombie_thin", Vector3(-11.4, 0.3, -11.2), 2.2, true, 0.8, 0.8],
	["zombie_thin", Vector3(-22.0, 0.3, -11.6), 3.0, true, 0.8, 0.8],
	# Becos no miolo dos quarteiroes (pares, curto alcance de dia)
	["zombie_thin", Vector3(-54.0, 0.3, -16.1), 1.0, false, 2.0, 8.0],
	["zombie_thin", Vector3(-51.0, 0.3, -15.4), -2.0, false, 2.0, 8.0],
	["zombie_thin", Vector3(42.0, 0.3, 19.4), 0.5, false, 2.0, 8.0],
	["zombie_thin", Vector3(45.0, 0.3, 20.6), 3.6, false, 2.0, 8.0],
	["zombie_thin", Vector3(42.5, 0.3, 55.4), 1.4, false, 2.0, 8.0],
	["zombie_thin", Vector3(45.0, 0.3, 56.4), -1.8, false, 2.0, 8.0],
	["zombie_thin", Vector3(-4.5, 0.3, -52.1), 0.0, false, 2.0, 7.0],
	["zombie_thin", Vector3(83.5, 0.3, -16.1), 2.2, false, 2.0, 7.0],
	["zombie_thin", Vector3(-52.5, 0.3, 19.9), -0.9, false, 2.0, 7.0],
	# Ronda noturna nas avenidas (de dia ficam quase parados)
	["zombie_thin", Vector3(-48.0, 0.3, 1.9), 1.57, false, 2.5, 14.0],
	["zombie_thin", Vector3(30.0, 0.3, 37.9), -1.57, false, 2.5, 14.0],
	["zombie_thin", Vector3(-48.0, 0.3, -34.1), 1.57, false, 2.5, 14.0],
	# Luminescentes: poucos, longe do inicio
	["zombie_electric", Vector3(-20.0, 0.3, 28.5), 0.9, false, 3.0, 9.0],
	["zombie_electric", Vector3(63.5, 0.3, -20.0), 2.9, false, 3.0, 9.0],
	["zombie_electric", Vector3(-32.5, 0.3, 50.0), 0.3, false, 3.0, 9.0],
	# Brutamontes nos cruzamentos grandes
	["brute", Vector3(63.5, 0.3, 4.0), PI, false, 2.5, 10.0],
	["brute", Vector3(-32.5, 0.3, 37.9), 1.57, false, 2.5, 10.0],
]


static func spawn_all(world: Node3D, player: Node3D, day_cycle: DayNightCycle) -> void:
	var seed_val := 200
	for s in SPAWNS:
		seed_val += 1
		var e := EnemyAI.spawn(world, s[0], s[1], s[2], player, day_cycle, seed_val)
		e.dormant_by_day = s[3]
		e.roam_day = s[4]
		e.roam_night = s[5]

class_name Ladder
extends Node3D
# Escada de mao reutilizavel. Origem = base central; o jogador sobe voltado para -Z local.
# Sem colisao propria: a subida e controlada por codigo (player_traversal.gd).
# Cores da paleta: metal_mid, metal_light e rust_dark.

@export var height := 3.0
@export var width := 0.5

const RUNG_STEP := 0.3
const RAIL_COLOR := Color("#4c5763")
const RUNG_COLOR := Color("#707c87")
const FOOT_COLOR := Color("#4d2719")


func _ready() -> void:
	add_to_group("ladder")
	build()


func build() -> void:
	for x in [-width * 0.5, width * 0.5]:
		add_box(Vector3(0.05, height, 0.05), Vector3(x, height * 0.5, 0.0), RAIL_COLOR)
	for i in range(1, int(round(height / RUNG_STEP)) + 1):
		add_box(Vector3(width, 0.04, 0.05), Vector3(0.0, i * RUNG_STEP, 0.0), RUNG_COLOR)
	for x in [-width * 0.5, width * 0.5]:
		add_box(Vector3(0.08, 0.04, 0.2), Vector3(x, 0.02, 0.0), FOOT_COLOR)


# Ponto no topo para sair: 0.5 m a frente da borda (-Z), na altura do topo
func top_position() -> Vector3:
	return to_global(Vector3(0.0, height, -0.5))


# Ponto no chao de onde se comeca a subir (atras da base, +Z)
func bottom_position() -> Vector3:
	return to_global(Vector3(0.0, 0.0, 0.5))


func add_box(size: Vector3, pos: Vector3, color: Color) -> void:
	var mesh := BoxMesh.new()
	mesh.size = size
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.roughness = 0.85
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = pos
	add_child(mi)

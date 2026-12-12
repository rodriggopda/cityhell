extends SceneTree
## Catalogo visual do kit de NPCs: renderiza N aparencias distintas em grade e salva PNG.
## Uso: godot --path . --script scripts/npc_preview.gd -- [quantidade] [pasta_de_saida] [distancia_minima] [kids]

const COLS := 10
const CELL_W := 1.0
const CELL_H := 2.2
const PX_PER_M := 190.0

var out_dir := "res://docs/previews/npc"
var count := 60
var min_dist := 6
var kids := false
var prefix := "npc_looks"


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		count = int(args[0])
	if args.size() > 1:
		out_dir = args[1]
	if args.size() > 2:
		min_dist = int(args[2])
	if args.size() > 3 and args[3] == "kids":
		kids = true
		prefix = "npc_kids"
	_run()


func _pick_recipes() -> Array:
	var picked: Array = []
	var seed_value := 1
	while picked.size() < count and seed_value < 20000:
		var r := NpcAppearance.random_recipe(seed_value, kids)
		r["seed"] = seed_value
		seed_value += 1
		var ok := true
		for p in picked:
			if NpcAppearance.distance(r, p) < min_dist:
				ok = false
				break
		if ok:
			picked.append(r)
	return picked


func _run() -> void:
	var recipes := _pick_recipes()
	var rows := int(ceil(float(recipes.size()) / COLS))
	var width := int(COLS * CELL_W * PX_PER_M)
	var height := int(rows * CELL_H * PX_PER_M)

	var vp := SubViewport.new()
	vp.size = Vector2i(width, height)
	vp.own_world_3d = true
	vp.msaa_3d = Viewport.MSAA_4X
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)

	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.16, 0.18, 0.21)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.66, 0.74)
	env.ambient_light_energy = 0.9
	var we := WorldEnvironment.new()
	we.environment = env
	vp.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-38, -28, 0)
	sun.light_energy = 1.0
	vp.add_child(sun)

	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = rows * CELL_H
	cam.position = Vector3(COLS * CELL_W * 0.5, -rows * CELL_H * 0.5 + 0.0, 20.0)
	vp.add_child(cam)

	var npcs: Array[Node3D] = []
	var tri_min := 999999
	var tri_max := 0
	var tri_sum := 0
	var dmin := 999
	for i in range(recipes.size()):
		var r: Dictionary = recipes[i]
		var npc := NpcAppearance.build(r)
		var c := i % COLS
		var row := i / COLS
		npc.position = Vector3((c + 0.5) * CELL_W, -(row + 1) * CELL_H + 0.18, 0.0)
		npc.rotation_degrees.y = 18.0
		vp.add_child(npc)
		npcs.append(npc)
		var t := NpcAppearance.triangles(r, npc)
		tri_min = mini(tri_min, t)
		tri_max = maxi(tri_max, t)
		tri_sum += t
		var lab := Label3D.new()
		lab.text = str(i + 1)
		lab.font_size = 64
		lab.pixel_size = 0.006
		lab.modulate = Color(0.85, 0.87, 0.9)
		lab.position = Vector3((c + 0.1) * CELL_W, -(row + 1) * CELL_H + 0.1, 0.1)
		vp.add_child(lab)
		for j in range(i):
			dmin = mini(dmin, NpcAppearance.distance(r, recipes[j]))

	for _f in range(6):
		await process_frame
	var img := vp.get_texture().get_image()
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(out_dir))
	var front_path := out_dir + "/" + prefix + "_%d_front.png" % recipes.size()
	img.save_png(front_path)

	# Mesma grade vista de costas
	for n in npcs:
		n.rotation_degrees.y = 198.0
	for _f in range(4):
		await process_frame
	vp.get_texture().get_image().save_png(out_dir + "/" + prefix + "_%d_back.png" % recipes.size())

	# Angulo isometrico do jogo (camera inclinada, personagens girados 45 graus)
	for n in npcs:
		n.rotation_degrees.y = 45.0
	var center := Vector3(COLS * CELL_W * 0.5, -rows * CELL_H * 0.5, 0.0)
	cam.rotation_degrees = Vector3(-35.0, 0.0, 0.0)
	cam.position = center + Vector3(0.0, sin(deg_to_rad(35.0)), cos(deg_to_rad(35.0))) * 20.0
	for _f in range(4):
		await process_frame
	vp.get_texture().get_image().save_png(out_dir + "/" + prefix + "_%d_iso.png" % recipes.size())

	# Receitas em texto
	var f := FileAccess.open(out_dir + "/" + prefix + "_%d.txt" % recipes.size(), FileAccess.WRITE)
	for i in range(recipes.size()):
		f.store_line("%d %s" % [i + 1, JSON.stringify(recipes[i])])
	f.close()

	print("NPC_PREVIEW looks=%d unicas=%d distancia_minima=%d tris_min=%d tris_max=%d tris_media=%d imagem=%s" % [
		recipes.size(), _unique(recipes), dmin, tri_min, tri_max, tri_sum / maxi(recipes.size(), 1), front_path])
	quit()


func _unique(recipes: Array) -> int:
	var seen := {}
	for r in recipes:
		seen[NpcAppearance.signature(r)] = true
	return seen.size()

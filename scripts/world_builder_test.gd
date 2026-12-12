extends SceneTree
# Teste headless do Construtor de Mundo (WorldBuilder).
# Rodar: godot --headless --path . --script res://scripts/world_builder_test.gd
# Usa um arquivo de edicoes temporario em user:// e nao toca em assets/data/.

const TEST_EDITS := "user://wb_test_edits.json"

var _fails := 0


var _finished := false


func _initialize() -> void:
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_EDITS))
	_start()


func _start() -> void:
	await process_frame
	_run()
	if not _finished:
		_fails += 1
		print("FAIL teste interrompido antes do fim")
	print("RESULTADO: %s (%d falhas)" % ["PASS" if _fails == 0 else "FAIL", _fails])
	quit(0 if _fails == 0 else 1)


func _check(label: String, ok: bool) -> void:
	print("%s %s" % ["OK  " if ok else "FAIL", label])
	if not ok:
		_fails += 1


func _make_world(vp: SubViewport) -> Node3D:
	var world := Node3D.new()
	world.name = "World"
	vp.add_child(world)
	var chunks := Node3D.new()
	chunks.name = "Chunks"
	world.add_child(chunks)
	var c := Node3D.new()
	c.name = "C_0_0"
	c.position = Vector3(0.0, 0.0, 0.0)
	chunks.add_child(c)
	var mi := MeshInstance3D.new()
	mi.name = "Solo"
	var box := BoxMesh.new()
	box.size = Vector3(4.0, 1.0, 4.0)
	mi.mesh = box
	c.add_child(mi)
	return world


func _run() -> void:
	var root_holder := Node.new()
	root.add_child(root_holder)
	var vp := SubViewport.new()
	vp.size = Vector2i(1280, 720)
	root_holder.add_child(vp)
	var world := _make_world(vp)

	var wb := WorldBuilder.new()
	root_holder.add_child(wb)
	wb.setup(world, vp, null, null, TEST_EDITS)

	# catalogo
	var counts := wb.catalog_counts()
	print("Catalogo: %s" % str(counts))
	_check("categorias do catalogo presentes", counts.size() == 7)
	_check("Hero tem assets", int(counts["Hero"]) > 0)
	_check("Comercial tem 29 bases", int(counts["Comercial"]) == 29)
	_check("Residencial tem assets", int(counts["Residencial"]) > 0)
	_check("Itens tem assets", int(counts["Itens"]) > 0)
	_check("Rua e Praca tem assets", int(counts["Rua e Praca"]) > 0)
	var excluded_ok := true
	for cat in wb.catalog_paths():
		for p in wb.catalog_paths()[cat]:
			var n := String(p).get_file()
			if n.ends_with("_lod1.glb") or n.begins_with("roderick") or n.begins_with("loren") or n.begins_with("zombie") or n.begins_with("brute") or n.begins_with("acid_suit") or n.begins_with("interior_"):
				excluded_ok = false
	_check("itens excluidos fora do catalogo", excluded_ok)
	print("Texturas: %d | Cores da paleta: %d" % [wb.texture_count(), wb.palette_count()])
	_check("texturas carregadas", wb.texture_count() > 1)
	_check("paleta carregada", wb.palette_count() > 0)

	# colocar, mover, pintar, desfazer
	var asset := String((wb.catalog_paths()["Comercial"] as Array)[0])
	var placed_node := wb.place_asset(asset, Vector3(2.0, 0.0, 2.0), 0.0, 1.0)
	_check("colocar asset cria no", placed_node != null)
	_check("colocado registrado", wb.stats()["placed"] == 1)
	var chunk := world.get_node("Chunks/C_0_0") as Node3D

	wb.select_node(placed_node)
	wb.move_selected_to(Vector3(5.0, 0.0, 6.0))
	_check("mover ajusta posicao", placed_node.position.distance_to(Vector3(5.0, 0.0, 6.0)) < 0.01)

	var solo := chunk.get_node("Solo") as Node3D
	wb.set_paint("res://assets/textures/materials/reboco_catalogo.png", "#c0392b", 1.0, 0.8, true)
	wb.select_node(solo)
	wb.paint_node(solo, "")
	var painted := solo as MeshInstance3D
	_check("pintura aplica ShaderMaterial", painted.get_surface_override_material(0) is ShaderMaterial)
	_check("pintura registrada em materials", wb.stats()["materials"] == 1)

	wb.undo()
	_check("desfazer pintura remove registro", wb.stats()["materials"] == 0)
	wb.undo()
	wb.undo()
	_check("desfazer movimento e colocacao remove colocado", wb.stats()["placed"] == 0)

	# colocar de novo, pintar o chao e salvar
	var again := wb.place_asset(asset, Vector3(3.0, 0.0, -4.0), 0.5, 1.0)
	_check("segundo colocado criado", again != null)
	wb.set_paint("res://assets/textures/materials/reboco_catalogo.png", "#c0392b", 1.0, 0.8, true)
	wb.select_node(solo)
	wb.paint_node(solo, "")
	var saved_path := wb.save_edits()
	_check("arquivo de edicoes gravado", saved_path != "")

	# recarregar em nova instancia
	var vp2 := SubViewport.new()
	vp2.size = Vector2i(1280, 720)
	root_holder.add_child(vp2)
	var world2 := _make_world(vp2)
	var wb2 := WorldBuilder.new()
	root_holder.add_child(wb2)
	wb2.setup(world2, vp2, null, null, TEST_EDITS)
	_check("recarga restaura colocados", wb2.stats()["placed"] == 1)
	var pl := world2.get_node_or_null("BuilderPlaced")
	_check("recarga cria no BuilderPlaced", pl != null and pl.get_child_count() == 1)
	var chunk2 := world2.get_node("Chunks/C_0_0") as Node3D
	var solo2 := chunk2.get_node("Solo") as MeshInstance3D
	_check("recarga restaura o colocado na posicao certa", pl != null and pl.get_child(0) is Node3D and (pl.get_child(0) as Node3D).position.distance_to(Vector3(3.0, 0.0, -4.0)) < 0.01)
	_check("recarga reaplica material do mapa", solo2.get_surface_override_material(0) is ShaderMaterial)

	# limpeza
	wb.free()
	wb2.free()
	root_holder.queue_free()
	_finished = true

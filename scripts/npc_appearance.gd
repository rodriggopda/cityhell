class_name NpcAppearance
extends RefCounted
## Monta NPCs humanos civis a partir do kit modular (assets/models/npc/npc_kit_*.glb).
## Cada peca do kit e uma malha separada sobre o mesmo rig; aqui escolhemos quais ficam visiveis e a cor de cada uma.
## Receita = Dictionary simples (veja random_recipe). Nenhuma receita e canonica: sao propostas de aparencia.

const KITS := {
	"male": "res://assets/models/npc/npc_kit_male.glb",
	"female": "res://assets/models/npc/npc_kit_female.glb",
}
const ATLAS_GREY := 0.70  # cinza neutro do atlas: cor final = cinza * tint

# Paletas (albedo alvo, sempre abaixo de 0.72)
const SKIN := [
	Color(0.69, 0.54, 0.44), Color(0.62, 0.45, 0.35), Color(0.52, 0.37, 0.28),
	Color(0.42, 0.29, 0.22), Color(0.70, 0.59, 0.50), Color(0.34, 0.23, 0.18),
]
const HAIR := [
	Color(0.10, 0.09, 0.09), Color(0.22, 0.14, 0.10), Color(0.34, 0.22, 0.14), Color(0.44, 0.20, 0.12),
	Color(0.62, 0.50, 0.28), Color(0.48, 0.48, 0.48), Color(0.66, 0.66, 0.64),
]
const TOP := [
	Color(0.16, 0.22, 0.36), Color(0.18, 0.32, 0.22), Color(0.60, 0.46, 0.16), Color(0.50, 0.20, 0.16),
	Color(0.20, 0.21, 0.23), Color(0.66, 0.62, 0.52), Color(0.14, 0.42, 0.44), Color(0.38, 0.18, 0.32),
	Color(0.36, 0.38, 0.20), Color(0.40, 0.54, 0.66),
]
const SHIRT := [
	Color(0.66, 0.62, 0.52), Color(0.68, 0.68, 0.66), Color(0.42, 0.43, 0.44),
	Color(0.20, 0.21, 0.23), Color(0.40, 0.54, 0.66), Color(0.50, 0.20, 0.16),
]
const BOTTOM := [
	Color(0.18, 0.24, 0.38), Color(0.12, 0.12, 0.13), Color(0.52, 0.46, 0.32),
	Color(0.36, 0.37, 0.38), Color(0.28, 0.31, 0.20), Color(0.30, 0.22, 0.16),
]
const SHOES := [
	Color(0.20, 0.14, 0.10), Color(0.10, 0.10, 0.11), Color(0.62, 0.62, 0.58), Color(0.50, 0.16, 0.14),
]
const ACCENT := [
	Color(0.50, 0.40, 0.26), Color(0.55, 0.18, 0.15), Color(0.20, 0.34, 0.24), Color(0.34, 0.35, 0.37), Color(0.58, 0.46, 0.16),
]

# Tipos de corpo: escala dos ossos (x largura, y comprimento, z profundidade) e altura base.
# torso = coluna e ombros, limb = bracos e coxas (x/z), head = cabeca inteira.
const BODY_TYPES := {
	"standard": {"w": 30, "h": [0.97, 1.03], "torso": Vector3(1.0, 1.0, 1.0), "limb": 1.0, "head": Vector3(1, 1, 1)},
	"slim": {"w": 18, "h": [0.96, 1.04], "torso": Vector3(0.86, 1.0, 0.84), "limb": 0.88, "head": Vector3(0.96, 1.0, 0.96)},
	"stocky": {"w": 18, "h": [0.93, 1.00], "torso": Vector3(1.24, 1.0, 1.34), "limb": 1.14, "head": Vector3(1.04, 1.0, 1.04)},
	"broad": {"w": 14, "h": [0.99, 1.06], "torso": Vector3(1.16, 1.02, 1.06), "limb": 1.06, "head": Vector3(1, 1, 1)},
	"tall": {"w": 12, "h": [1.06, 1.11], "torso": Vector3(0.94, 1.0, 0.94), "limb": 0.94, "head": Vector3(0.96, 1.0, 0.96)},
	"teen": {"w": 8, "h": [0.84, 0.90], "torso": Vector3(0.88, 1.0, 0.86), "limb": 0.90, "head": Vector3(1.08, 1.08, 1.08)},
	# crianca (1,15 a 1,40 m): peso 0, so aparece quando pedida (abrigos e safe zones), cabeca grande e pernas curtas
	"kid": {"w": 0, "h": [0.62, 0.75], "torso": Vector3(0.92, 0.94, 0.92), "limb": 0.86, "head": Vector3(1.42, 1.42, 1.42)},
}
const KID_TOPS := ["top_tee", "top_long", "top_hoodie", "top_tee_big", "top_jacket", "top_puffer"]
const KID_HAIR := ["hair_parted", "hair_swept", "hair_bob", "hair_puff", "hair_curly", "hair_braid", "hair_buzzed"]
const KID_HEADWEAR := ["", "acc_cap", "acc_beanie"]

const TOPS := ["top_tee", "top_long", "top_tank", "top_jacket", "top_puffer", "top_vest", "top_hoodie", "top_labcoat", "top_tee_big"]
const TOPS_F := ["top_dress"]  # so no corpo feminino (vem sempre com a saia)
const OPEN_TOPS := ["top_jacket", "top_vest"]
const BOTTOMS := ["bottom_slim", "bottom_baggy", "bottom_cargo", "bottom_shorts", "bottom_cropped", "bottom_flare"]
const BOTTOMS_F := ["bottom_skirt"]
const SHOE_SETS := ["shoes_boots", "shoes_sneakers", "shoes_low"]
const HAIR_STYLES_M := ["hair_buzzed", "hair_parted", "hair_swept", "hair_bob", "hair_puff", "hair_curly", "hair_braid", "bald"]
const HAIR_STYLES_F := ["hair_parted", "hair_swept", "hair_bob", "hair_mid", "hair_long", "hair_puff", "hair_buzzed", "hair_curly", "hair_braid"]
const BROWS := ["brows_thin", "brows_thick", "brows_arched", "brows_angry", ""]
const NOSES := ["", "nose_small", "nose_long", "nose_wide"]
const LONG_HAIR := ["hair_bob", "hair_mid", "hair_long"]
const HEADWEAR := ["", "acc_cap", "acc_beanie", "acc_headset", "acc_hat", "acc_hardhat"]
const HARD_HEADWEAR := ["acc_cap", "acc_beanie", "acc_hat", "acc_hardhat"]  # cobrem o cabelo: sem volume grande por baixo
const GLASSES := ["", "acc_glasses_round", "acc_glasses_square"]
const PACKS := ["", "acc_backpack_small", "acc_backpack_large"]
const BAGS := ["", "acc_shoulder_bag", "acc_belt_pouch"]

# Campos que contam para a diferenca entre duas aparencias
const SIGNATURE_FIELDS := [
	"sex", "body", "skin", "brows", "nose", "hair", "hair_color", "bun", "beard", "top", "top_color", "bottom", "bottom_color",
	"shoes", "shoes_color", "headwear", "glasses", "pack", "bag", "scarf", "belt",
]

## Opcional: o jogo pode trocar o material (ex.: o toon hi-bit de alley_demo). Assinatura: func(tex: Texture2D, tint: Color) -> Material
static var material_factory: Callable = Callable()

static var _kit_cache := {}


static func _tint(c: Color) -> Color:
	return Color(minf(c.r / ATLAS_GREY, 1.0), minf(c.g / ATLAS_GREY, 1.0), minf(c.b / ATLAS_GREY, 1.0))


## kid = true gera uma crianca (para abrigos e safe zones). O sorteio normal nunca devolve crianca.
static func random_recipe(seed_value: int, kid: bool = false) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var r := {}
	r["sex"] = "male" if rng.randf() < 0.5 else "female"
	var male: bool = r["sex"] == "male"
	r["skin"] = rng.randi() % SKIN.size()
	r["body"] = "kid" if kid else _pick_body(rng)
	var hr: Array = BODY_TYPES[r["body"]]["h"]
	r["height"] = snappedf(rng.randf_range(hr[0], hr[1]), 0.01)
	r["legs"] = snappedf(rng.randf_range(0.95, 1.06), 0.01) if not kid else snappedf(rng.randf_range(0.82, 0.90), 0.01)
	r["head_w"] = snappedf(rng.randf_range(0.94, 1.08), 0.01)
	r["head_h"] = snappedf(rng.randf_range(0.96, 1.05), 0.01)

	var styles: Array = HAIR_STYLES_M if male else HAIR_STYLES_F
	r["hair"] = styles[rng.randi() % styles.size()]
	r["hair_color"] = rng.randi() % HAIR.size()
	r["beard"] = male and not kid and rng.randf() < 0.30
	r["bun"] = false

	var tops: Array = TOPS.duplicate()
	if not male:
		tops.append_array(TOPS_F)
		tops.append_array(TOPS_F)  # peso maior: vestido aparece mais no feminino
	if kid:
		tops = KID_TOPS.duplicate()
		if not male:
			tops.append("top_dress")
	r["top"] = tops[rng.randi() % tops.size()]
	r["top_color"] = rng.randi() % TOP.size()
	r["brows"] = BROWS[rng.randi() % BROWS.size()]
	r["nose"] = NOSES[rng.randi() % NOSES.size()]
	r["shirt_color"] = rng.randi() % SHIRT.size()
	var bottoms: Array = BOTTOMS.duplicate()
	if not male:
		bottoms.append_array(BOTTOMS_F)
	if r["top"] == "top_puffer":
		bottoms.erase("bottom_shorts")  # casaco de inverno com bermuda nao faz sentido
		bottoms.erase("bottom_skirt")
	r["bottom"] = bottoms[rng.randi() % bottoms.size()]
	r["bottom_color"] = rng.randi() % BOTTOM.size()
	if r["top"] == "top_dress":
		r["bottom"] = "bottom_skirt"
		r["bottom_color"] = -1  # vestido: a saia usa a cor do corpete
	if r["top"] == "top_labcoat":
		r["top_color"] = 0  # jaleco e sempre claro, a cor nao varia
	r["shoes"] = SHOE_SETS[rng.randi() % SHOE_SETS.size()]
	r["shoes_color"] = rng.randi() % SHOES.size()
	r["accent"] = rng.randi() % ACCENT.size()
	r["belt"] = rng.randf() < 0.45 and r["top"] not in ["top_dress", "top_labcoat"]

	if kid:
		r["hair"] = KID_HAIR[rng.randi() % KID_HAIR.size()]
		r["hair_color"] = rng.randi() % 5  # sem cabelo grisalho
		r["brows"] = ["brows_thin", "brows_arched", ""][rng.randi() % 3]
		r["nose"] = ["", "nose_small"][rng.randi() % 2]
		r["belt"] = false
	r["glasses"] = GLASSES[rng.randi() % GLASSES.size()] if rng.randf() < 0.35 else ""
	var hw: Array = KID_HEADWEAR if kid else HEADWEAR
	r["headwear"] = hw[rng.randi() % hw.size()] if rng.randf() < 0.40 else ""
	var pack_roll := rng.randf()
	r["pack"] = ""
	r["bag"] = ""
	if r["top"] != "top_puffer" and pack_roll < 0.28:
		r["pack"] = PACKS[1 + rng.randi() % 2]
	elif pack_roll < 0.50:
		r["bag"] = "acc_shoulder_bag" if r["top"] not in ["top_puffer", "top_vest"] else ""
	elif pack_roll < 0.62 and r["top"] in OPEN_TOPS:
		r["bag"] = "acc_belt_pouch"
	if kid and r["pack"] == "acc_backpack_large":
		r["pack"] = "acc_backpack_small"
	r["scarf"] = r["top"] in ["top_long", "top_jacket", "top_puffer"] and rng.randf() < 0.25

	# Regras de compatibilidade
	if r["hair"] in LONG_HAIR and rng.randf() < 0.30:
		r["bun"] = true
	if r["headwear"] in HARD_HEADWEAR:
		if r["hair"] in ["hair_puff", "hair_curly"]:
			r["hair"] = "hair_parted"
		r["bun"] = false
	if r["hair"] == "bald":
		r["hair"] = ""
	if r["bun"]:
		r["hair"] = "hair_long" if r["hair"] == "" else r["hair"]
	return r


static func _pick_body(rng: RandomNumberGenerator) -> String:
	var total := 0
	for k in BODY_TYPES:
		total += int(BODY_TYPES[k]["w"])
	var roll := rng.randi() % total
	for k in BODY_TYPES:
		roll -= int(BODY_TYPES[k]["w"])
		if roll < 0:
			return k
	return "standard"


## Aplica o tipo de corpo mexendo na escala dos ossos (as animacoes nao tem trilhas de escala).
static func _apply_body(root: Node3D, recipe: Dictionary) -> void:
	var sk := _find_skeleton(root)
	if sk == null:
		return
	var def: Dictionary = BODY_TYPES.get(recipe.get("body", "standard"), BODY_TYPES["standard"])
	var torso: Vector3 = def["torso"]
	var limb: float = def["limb"]
	var limb_v := Vector3(limb, 1.0, limb)
	var legs: float = float(recipe.get("legs", 1.0))
	var head: Vector3 = def["head"]
	head *= Vector3(float(recipe.get("head_w", 1.0)), float(recipe.get("head_h", 1.0)), float(recipe.get("head_w", 1.0)))
	_scale_bone(sk, "spine_01", torso)
	# o pescoco desfaz a escala do torso para a cabeca nao esticar junto
	_scale_bone(sk, "neck_01", Vector3(1.0 / torso.x, 1.0 / torso.y, 1.0 / torso.z))
	_scale_bone(sk, "Head", head)
	for side in ["_l", "_r"]:
		_scale_bone(sk, "upperarm" + side, limb_v)
		_scale_bone(sk, "thigh" + side, Vector3(limb, legs, limb))
	# pernas mais longas ou curtas: sobe ou desce o corpo para os pes seguirem no chao
	sk.position.y += (legs - 1.0) * 0.92


static func _scale_bone(sk: Skeleton3D, bone: String, v: Vector3) -> void:
	var i := sk.find_bone(bone)
	if i >= 0:
		sk.set_bone_pose_scale(i, v)


static func _find_skeleton(node: Node) -> Skeleton3D:
	if node is Skeleton3D:
		return node as Skeleton3D
	for c in node.get_children():
		var f := _find_skeleton(c)
		if f != null:
			return f
	return null


static func signature(recipe: Dictionary) -> String:
	var parts: PackedStringArray = []
	for f in SIGNATURE_FIELDS:
		parts.append(str(recipe.get(f, "")))
	return "|".join(parts)


## Numero de campos de aparencia em que duas receitas diferem (clone obvio = poucos campos).
static func distance(a: Dictionary, b: Dictionary) -> int:
	var n := 0
	for f in SIGNATURE_FIELDS:
		if a.get(f, "") != b.get(f, ""):
			n += 1
	return n


## Visibilidade de cada peca do kit para uma receita.
static func visible_parts(recipe: Dictionary) -> Dictionary:
	var v := {"skin": true}
	var top: String = recipe["top"]
	v[top] = true
	v["shirt"] = top in OPEN_TOPS
	v["belt"] = recipe.get("belt", false)
	v[recipe["bottom"]] = true
	v[recipe["shoes"]] = true
	if recipe.get("hair", "") != "":
		v[recipe["hair"]] = true
	if recipe.get("bun", false):
		v["hair_bun"] = true
	for k in ["brows", "nose"]:
		if recipe.get(k, "") != "":
			v[recipe[k]] = true
	if recipe.get("beard", false) and recipe["sex"] == "male":
		v["beard"] = true
	for k in ["headwear", "glasses", "pack", "bag"]:
		if recipe.get(k, "") != "":
			v[recipe[k]] = true
	if recipe.get("scarf", false):
		v["acc_scarf"] = true
	return v


static func part_color(part: String, recipe: Dictionary) -> Color:
	var accent: Color = ACCENT[int(recipe.get("accent", 0)) % ACCENT.size()]
	if part == "skin":
		return SKIN[recipe["skin"]]
	if part.begins_with("hair") or part == "beard":
		return HAIR[recipe["hair_color"]]
	if part == "shirt":
		return SHIRT[int(recipe.get("shirt_color", 0)) % SHIRT.size()]
	if part == "top_labcoat":
		return Color(0.66, 0.67, 0.66)
	if part.begins_with("top_"):
		return TOP[recipe["top_color"]]
	if part.begins_with("brows"):
		var hc: Color = HAIR[recipe["hair_color"]]
		return Color(hc.r * 0.8, hc.g * 0.8, hc.b * 0.8)
	if part.begins_with("nose"):
		return SKIN[recipe["skin"]]
	if part == "acc_hardhat":
		return [Color(0.66, 0.56, 0.14), Color(0.64, 0.64, 0.62), Color(0.62, 0.34, 0.12)][int(recipe.get("accent", 0)) % 3]
	if part == "acc_hat":
		return Color(0.50, 0.42, 0.28) if int(recipe.get("accent", 0)) % 2 == 0 else Color(0.20, 0.20, 0.21)
	if part.begins_with("bottom_"):
		if int(recipe["bottom_color"]) < 0:
			return TOP[recipe["top_color"]]
		return BOTTOM[recipe["bottom_color"]]
	if part.begins_with("shoes_"):
		return SHOES[recipe["shoes_color"]]
	if part == "belt":
		return Color(0.20, 0.14, 0.10)
	if part.begins_with("acc_glasses") or part == "acc_headset":
		return Color(0.12, 0.12, 0.13)
	if part == "acc_cap" or part == "acc_beanie":
		return accent
	return accent  # mochilas, bolsas, pochete e cachecol


## Instancia o NPC. Retorna um Node3D com o rig, as pecas escolhidas e a animacao "idle" tocando.
static func build(recipe: Dictionary, anim: String = "idle") -> Node3D:
	var path: String = KITS[recipe["sex"]]
	if not _kit_cache.has(path):
		_kit_cache[path] = load(path)
	var scene: PackedScene = _kit_cache[path]
	var root := scene.instantiate() as Node3D
	var show := visible_parts(recipe)
	for mi in _meshes(root):
		var part := String(mi.name)
		mi.visible = show.has(part)
		if not mi.visible:
			continue
		var src := mi.get_active_material(0)
		var tex: Texture2D = null
		if src is BaseMaterial3D:
			tex = (src as BaseMaterial3D).albedo_texture
		var tint := _tint(part_color(part, recipe))
		if material_factory.is_valid():
			mi.set_surface_override_material(0, material_factory.call(tex, tint))
		else:
			var m := StandardMaterial3D.new()
			m.albedo_texture = tex
			m.albedo_color = tint
			m.roughness = 0.88
			m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST_WITH_MIPMAPS
			mi.set_surface_override_material(0, m)
	root.scale = Vector3.ONE * float(recipe.get("height", 1.0))
	_apply_body(root, recipe)
	var ap := _find_animation_player(root)
	if ap != null and ap.has_animation(anim):
		var a := ap.get_animation(anim)
		a.loop_mode = Animation.LOOP_LINEAR
		ap.play(anim)
		ap.seek(randf() * a.length, true)
	return root


static func triangles(recipe: Dictionary, root: Node3D) -> int:
	var n := 0
	for mi in _meshes(root):
		if mi.visible and mi.mesh != null:
			for s in range(mi.mesh.get_surface_count()):
				var arrays := mi.mesh.surface_get_arrays(s)
				var idx: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
				n += idx.size() / 3
	return n


static func _meshes(node: Node) -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	if node is MeshInstance3D:
		out.append(node as MeshInstance3D)
	for c in node.get_children():
		out.append_array(_meshes(c))
	return out


static func _find_animation_player(node: Node) -> AnimationPlayer:
	if node is AnimationPlayer:
		return node as AnimationPlayer
	for c in node.get_children():
		var f := _find_animation_player(c)
		if f != null:
			return f
	return null

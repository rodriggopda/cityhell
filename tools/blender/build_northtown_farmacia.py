"""Farmacia Central e Clinica do Northtown: canto de 2 andares, faixa verde, cruz luminosa, toldos e grades.

Gera:
- assets/models/northtown/farmacia_central.glb       (LOD0, com detalhes)
- assets/models/northtown/farmacia_central_lod1.glb  (LOD1, silhueta)
- assets/models/northtown/farmacia_central_colisao.json (caixas de colisao, fora do GLB)

Convencoes: 1 unidade = 1 m, 64 px/m, pivô no chao (y=0), centro em X e Z,
frente voltada para +Z. Materiais vem de assets/textures/materials e cores de palette.json.
"""
import json
import math
import struct
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "assets" / "models" / "northtown"
TEX_DIR = ROOT / "assets" / "textures" / "materials"
PALETTE = json.loads((TEX_DIR / "palette.json").read_text(encoding="utf-8"))
COLORS = PALETTE["colors"]
PX_PER_M = PALETTE["texel_density_px_per_m"]
NAME = "farmacia_central"
OUT_DIR.mkdir(parents=True, exist_ok=True)

IMAGES = {}
MATERIALS = {}
TILES = {}


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def palette_rgb(key):
    h = COLORS[key].lstrip("#")
    return tuple(srgb_to_linear(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4))


def texture(key):
    if key not in IMAGES:
        img = bpy.data.images.load(str(TEX_DIR / (key + ".png")), check_existing=True)
        img.colorspace_settings.name = "sRGB"
        IMAGES[key] = img
    return IMAGES[key]


def material(key, color_key, tex_key=None, roughness=0.84, emit=False):
    if key in MATERIALS:
        return MATERIALS[key]
    mat = bpy.data.materials.new(key)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = max(roughness, 0.78)
    bsdf.inputs["Metallic"].default_value = 0.0
    rgb = palette_rgb(color_key)
    mat.diffuse_color = (*rgb, 1.0)
    if tex_key:
        img = texture(tex_key)
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.interpolation = "Closest"
        tex.extension = "REPEAT"
        mul = nodes.new("ShaderNodeMixRGB")
        mul.blend_type = "MULTIPLY"
        mul.inputs[0].default_value = 1.0
        mul.inputs[1].default_value = (*rgb, 1.0)
        links.new(tex.outputs["Color"], mul.inputs[2])
        links.new(mul.outputs["Color"], bsdf.inputs["Base Color"])
        TILES[key] = (img.size[0] / PX_PER_M, img.size[1] / PX_PER_M)
    else:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        TILES[key] = (2.0, 2.0)
    if emit:
        bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 3.0
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    MATERIALS[key] = mat
    return mat


def make_materials():
    material("reboco", "plaster_cream_mid", "reboco_pintado")
    material("reboco_claro", "plaster_cream_light", "reboco_pintado")
    material("laje", "concrete_mid", "reboco_pintado")
    material("base", "concrete_shadow", "reboco_pintado")
    material("faixa", "plaster_teal_trim")
    material("toldo", "plaster_teal_dark")
    material("listra_vermelha", "sign_red")
    material("listra_clara", "plaster_cream_light")
    material("vidro", "glass_mid", "vidro")
    material("metal_pintado", "metal_mid", "metal_pintado")
    material("metal_escuro", "metal_dark")
    material("metal_claro", "metal_light", "metal_pintado")
    material("metal_ondulado", "metal_mid", "metal_ondulado")
    material("letra", "plaster_cream_light")
    material("cruz", "glass_glint", emit=True)


def box(name, bounds, mat):
    """Caixa alinhada aos eixos com UV em metros: 1 tile = largura da textura."""
    x0, x1, y0, y1, z0, z1 = bounds
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
    for v in bm.verts:
        v.co = Vector((cx + v.co.x * (x1 - x0), cy + v.co.y * (y1 - y0), cz + v.co.z * (z1 - z0)))
    uv = bm.loops.layers.uv.new("UVMap")
    tw, th = TILES[mat.name]
    for f in bm.faces:
        n = f.normal
        for loop in f.loops:
            p = loop.vert.co
            if abs(n.x) > 0.5:
                u, v = p.z, p.y
            elif abs(n.y) > 0.5:
                u, v = p.x, p.z
            else:
                u, v = p.x, p.y
            loop[uv].uv = (u / tw, v / th)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    me.materials.append(mat)
    return obj


def sign_text(body, mat, center, width, height, facing):
    """Letreiro em malha. facing: 'front' (+Z) ou 'side' (+X, texto gira 90 graus em Y)."""
    bpy.ops.object.text_add(location=(0, 0, 0))
    t = bpy.context.object
    t.name = "letreiro"
    t.data.body = body
    t.data.align_x = "CENTER"
    t.data.align_y = "CENTER"
    t.data.extrude = 0.02
    bpy.ops.object.convert(target="MESH")
    t = bpy.context.object
    t.data.materials.append(mat)
    bpy.ops.object.select_all(action="DESELECT")
    t.select_set(True)
    bpy.context.view_layer.objects.active = t
    t.scale = (width / t.dimensions.x, height / t.dimensions.y, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if facing == "side":
        t.rotation_euler = (0.0, math.pi / 2, 0.0)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    lo = Vector(t.bound_box[0])
    hi = Vector(t.bound_box[6])
    c = (lo + hi) / 2
    t.location = Vector(center) - c
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
    return t


def build(M, detail):
    parts = []
    # Corpo: dois andares em reboco, laje e platibanda
    parts.append(box("corpo_terreo", (-4.5, 4.5, 0, 3.4, -4, 4), M["reboco"]))
    parts.append(box("corpo_andar_cima", (-4.5, 4.5, 3.4, 6.6, -4, 4), M["reboco"]))
    parts.append(box("laje", (-4.65, 4.65, 6.6, 6.8, -4.15, 4.15), M["laje"]))
    parts.append(box("platibanda_frente", (-4.5, 4.5, 6.8, 7.3, 3.85, 4), M["reboco"]))
    parts.append(box("platibanda_tras", (-4.5, 4.5, 6.8, 7.3, -4, -3.85), M["reboco"]))
    parts.append(box("platibanda_esq", (-4.5, -4.35, 6.8, 7.3, -3.85, 3.85), M["reboco"]))
    parts.append(box("platibanda_dir", (4.35, 4.5, 6.8, 7.3, -3.85, 3.85), M["reboco"]))

    # Faixas verdes do letreiro: frente e lateral
    parts.append(box("faixa_frente", (-4.5, 4.5, 3.0, 3.5, 4.0, 4.12), M["faixa"]))
    parts.append(box("faixa_lateral", (4.5, 4.62, 3.0, 3.5, -4.0, 4.0), M["faixa"]))

    # Frente terrea: porta de vidro, vitrine e toldos
    parts.append(box("porta_vidro", (-2.2, -1.0, 0.0, 2.4, 4.0, 4.06), M["vidro"]))
    parts.append(box("vitrine", (0.2, 3.4, 0.6, 2.6, 4.0, 4.06), M["vidro"]))
    parts.append(box("toldo_verde", (-2.5, -0.7, 2.5, 2.8, 4.0, 4.6), M["toldo"]))
    for i in range(4):
        x0 = 0.2 + i * 0.8
        mat = M["listra_vermelha"] if i % 2 == 0 else M["listra_clara"]
        parts.append(box("toldo_listrado", (x0, x0 + 0.8, 2.5, 2.8, 4.0, 4.6), mat))

    # Frente do andar de cima: duas janelas com grade
    for x0 in (-3.2, 1.4):
        parts.append(box("janela_frente", (x0, x0 + 1.6, 4.0, 5.4, 4.0, 4.06), M["vidro"]))
    # Fundos
    parts.append(box("porta_servico", (-2.0, -1.0, 0.0, 2.4, -4.08, -4.0), M["metal_pintado"]))
    parts.append(box("janela_fundos", (0.5, 2.1, 4.0, 5.4, -4.06, -4.0), M["vidro"]))
    # Laterais direita (+X) e esquerda (-X)
    for x_face, sx in ((4.5, 1), (-4.5, -1)):
        lo, hi = sorted((x_face, x_face + sx * 0.06))
        parts.append(box("janela_lateral_terrea", (lo, hi, 0.6, 2.2, -2.8, -1.0), M["vidro"]))
        for z0 in (-2.6, 0.4):
            parts.append(box("janela_lateral", (lo, hi, 4.0, 5.4, z0, z0 + 2.0), M["vidro"]))

    # Cruz luminosa na esquina frontal esquerda
    parts.append(box("cruz_vertical", (-5.2, -4.8, 3.8, 5.0, 4.0, 4.3), M["cruz"]))
    parts.append(box("cruz_horizontal", (-5.6, -4.4, 4.22, 4.58, 4.0, 4.3), M["cruz"]))

    # Telhado: ar-condicionado e antena
    parts.append(box("ar_telhado", (1.2, 2.8, 7.3, 8.0, 0.8, 2.2), M["metal_claro"]))
    parts.append(box("exaustor", (-2.6, -0.6, 7.3, 7.5, -2.6, -1.2), M["metal_escuro"]))
    parts.append(box("antena", (-2.0, -1.9, 7.3, 9.4, 1.5, 1.6), M["metal_escuro"]))

    # Texto do letreiro, frente e lateral
    parts.append(sign_text("FARMÁCIA CENTRAL", M["letra"], (0, 3.25, 4.14), 7.4, 0.3, "front"))
    parts.append(sign_text("CLÍNICA", M["letra"], (4.64, 3.25, 0.0), 3.2, 0.3, "side"))

    if detail:
        # Ar-condicionado de parede, grades nas janelas e cano, so no LOD0
        parts.append(box("ar_parede_frente", (-4.0, -3.2, 4.2, 4.8, 4.0, 4.5), M["metal_claro"]))
        parts.append(box("ar_parede_lateral", (4.5, 5.0, 1.2, 1.8, -1.4, -0.6), M["metal_claro"]))
        parts.append(box("plinto", (-4.55, 4.55, 0.0, 0.35, 4.0, 4.06), M["base"]))
        for x0 in (-3.2, 1.4):
            for k in range(4):
                bx = x0 + 0.2 + k * 0.4
                parts.append(box("grade", (bx, bx + 0.07, 4.0, 5.4, 4.06, 4.14), M["metal_escuro"]))
        for k in range(5):
            bx = 0.2 + k * 0.65
            parts.append(box("grade_vitrine", (bx, bx + 0.07, 0.6, 2.6, 4.06, 4.14), M["metal_escuro"]))
        parts.append(box("cano_agua", (4.2, 4.4, 0.0, 6.8, 4.0, 4.12), M["metal_escuro"]))
    return parts


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)


def stand_up(objs):
    """A altura foi montada no eixo Y do Blender. Gira 90 graus em X para ela virar Z (para cima),
    e assim o exportador Y-up leva a altura para o Y do GLB e a frente para +Z."""
    for o in objs:
        o.rotation_euler = (math.pi / 2, 0.0, 0.0)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)


def measure(objs, label):
    lo = [min(o.bound_box[i][k] for o in objs for i in range(8)) for k in range(3)]
    hi = [max(o.bound_box[i][k] for o in objs for i in range(8)) for k in range(3)]
    size = [hi[k] - lo[k] for k in range(3)]
    faces = sum(len(o.data.polygons) for o in objs)
    print(f"MEASURE {label} largura_x={size[0]:.3f} altura_y={size[1]:.3f} profundidade_z={size[2]:.3f} "
          f"min={[round(v, 3) for v in lo]} max={[round(v, 3) for v in hi]} faces={faces}")
    return size


def enforce_gltf_roughness(path, minimum=0.78):
    blob = path.read_bytes()
    json_length, chunk_type = struct.unpack_from("<II", blob, 12)
    if chunk_type != 0x4E4F534A:
        raise RuntimeError(f"{path.name}: primeiro chunk do GLB nao e JSON")
    document = json.loads(blob[20:20 + json_length].decode("utf-8").rstrip("\0 "))
    changed = False
    for material_entry in document.get("materials", []):
        pbr = material_entry.get("pbrMetallicRoughness", {})
        if pbr.get("roughnessFactor", 1.0) < minimum:
            pbr["roughnessFactor"] = minimum
            changed = True
    if not changed:
        return
    encoded = json.dumps(document, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    encoded += b" " * ((-len(encoded)) % 4)
    remainder = blob[20 + json_length:]
    result = bytearray(blob[:12])
    result.extend(struct.pack("<II", len(encoded), chunk_type))
    result.extend(encoded)
    result.extend(remainder)
    struct.pack_into("<I", result, 8, len(result))
    path.write_bytes(result)


def export(objs, path):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True,
                              export_yup=True, export_apply=True, export_image_format="AUTO")
    enforce_gltf_roughness(path)
    print("EXPORTED", path, path.stat().st_size, "bytes")


def write_collision():
    boxes = [
        ("corpo", (-4.5, 4.5, 0, 7.3, -4, 4)),
        ("ar_telhado", (1.2, 2.8, 7.3, 8.0, 0.8, 2.2)),
    ]
    data = {"modelo": NAME, "unidade": "m", "caixas": []}
    for label, (x0, x1, y0, y1, z0, z1) in boxes:
        data["caixas"].append({
            "nome": label,
            "centro": [(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2],
            "tamanho": [x1 - x0, y1 - y0, z1 - z0],
        })
    path = OUT_DIR / (NAME + "_colisao.json")
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("EXPORTED", path)


def main():
    make_materials()
    clear_scene()
    lod0 = build(MATERIALS, detail=True)
    stand_up(lod0)
    measure(lod0, "LOD0")
    export(lod0, OUT_DIR / (NAME + ".glb"))
    clear_scene()

    lod1 = build(MATERIALS, detail=False)
    stand_up(lod1)
    measure(lod1, "LOD1")
    export(lod1, OUT_DIR / (NAME + "_lod1.glb"))
    clear_scene()

    write_collision()


main()

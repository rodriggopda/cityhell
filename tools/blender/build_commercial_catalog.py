"""Catalogo de comercios e predios publicos do CITY HELL (sem marca e sem letreiro legivel).

Execucao: blender -b --python tools/blender/build_commercial_catalog.py
Saida: assets/models/catalog_commercial/<nome>.glb (completo) e <nome>_lod1.glb (volume simples).
Escala 1 unidade = 1 metro, pivo no chao, fachada principal em -Y no Blender (+Z no Godot), export_yup.
Texturas: reboco liso (reboco_catalogo.png), tijolo, chapa lisa (metal_pintado.png) e madeira, a 64 px por metro, filtro Nearest Mipmap.
"""
import json
import struct
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "assets" / "models" / "catalog_commercial"
TEXTURE_DIR = ROOT / "assets" / "textures" / "materials"
PREVIEW_PATH = OUT_DIR / "commercial_catalog_preview.png"
TEXEL_DENSITY = 64
ATLAS_FILES = {
    "plaster": "reboco_catalogo.png",
    "brick": "tijolo.png",
    "metal": "metal_pintado.png",
    "roof": "metal_pintado.png",
    "wood": "madeira.png",
    "glass": "vidro.png",
}
PROJ = 0.06  # saliencia de janelas e portas em relacao a parede
FACE_DIR = {  # horizontal da face e normal para fora
    "front": ((1, 0), (0, -1)),
    "back": ((1, 0), (0, 1)),
    "left": ((0, 1), (-1, 0)),
    "right": ((0, 1), (1, 0)),
}
FACES = ("front", "back", "left", "right")

IMAGE = {}
MATERIALS = {}
MATERIAL_TEXTURES = {}
PARTS = []
PREVIEW = []


def hexrgb(code):
    code = code.lstrip("#")
    return tuple(int(code[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


# Cores tiradas de assets/textures/materials/palette.json
CREAM = hexrgb("#b5b2a0")
YELLOW = hexrgb("#b8a97d")
ROSE = hexrgb("#8c6966")
TEAL = hexrgb("#2f5954")
BRICK = hexrgb("#8f5644")
BRICK_DARK = hexrgb("#754336")
CONCRETE = hexrgb("#7c8388")
CONCRETE_DARK = hexrgb("#5c646b")
METAL_DARK = hexrgb("#2b333d")
METAL_MID = hexrgb("#4c5763")
METAL_LIGHT = hexrgb("#707c87")
GLASS = hexrgb("#335361")
GLASS_DEEP = hexrgb("#1d313d")
WOOD_MID = hexrgb("#573b29")
WOOD_DARK = hexrgb("#38251a")
WHITE_CAR = hexrgb("#b3b0a4")
SIGN_RED = hexrgb("#8f322c")


def load_atlases():
    for key, fname in ATLAS_FILES.items():
        image = bpy.data.images.load(str(TEXTURE_DIR / fname), check_existing=True)
        image.pack()
        IMAGE[key] = image


def make_material(name, color, key, roughness=0.84):
    if name in MATERIALS:
        return MATERIALS[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    shader = nodes.new("ShaderNodeBsdfPrincipled")
    shader.inputs["Roughness"].default_value = roughness
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = IMAGE[key]
    tex.interpolation = "Closest"
    tex.extension = "REPEAT"
    mul = nodes.new("ShaderNodeMixRGB")
    mul.blend_type = "MULTIPLY"
    mul.inputs[0].default_value = 1.0
    mul.inputs[1].default_value = (*color, 1.0)
    links.new(tex.outputs["Color"], mul.inputs[2])
    links.new(mul.outputs["Color"], shader.inputs["Base Color"])
    links.new(shader.outputs["BSDF"], output.inputs["Surface"])
    MATERIALS[name] = mat
    MATERIAL_TEXTURES[name] = key
    return mat


def make_solid_material(name, color, roughness=0.9):
    if name in MATERIALS:
        return MATERIALS[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Roughness"].default_value = roughness
    MATERIALS[name] = mat
    return mat


def add_mesh(name, verts, faces, mat):
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    PARTS.append(obj)
    return obj


def add_box(name, loc, dims, mat):
    hx, hy, hz = (v * 0.5 for v in dims)
    verts = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
             (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    verts = [(v[0] + loc[0], v[1] + loc[1], v[2] + loc[2]) for v in verts]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (3, 7, 6, 2), (0, 4, 7, 3), (1, 2, 6, 5)]
    return add_mesh(name, verts, faces, mat)


def add_cylinder(name, loc, radius, depth, mat, segments=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segments, radius=radius, depth=depth, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    PARTS.append(obj)
    return obj


def project_uv(mesh):
    """UV planar em 64 px por metro: o eixo dominante da face sai da projecao."""
    while mesh.uv_layers:
        mesh.uv_layers.remove(mesh.uv_layers[0])
    layer = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        n = poly.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        ua, va = [i for i in range(3) if i != ax]
        material = mesh.materials[poly.material_index] if poly.material_index < len(mesh.materials) else None
        key = MATERIAL_TEXTURES.get(material.name) if material else None
        tex_w, tex_h = IMAGE[key].size if key else (128, 192)
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            layer.data[li].uv = (co[ua] * TEXEL_DENSITY / tex_w, co[va] * TEXEL_DENSITY / tex_h)


def enforce_gltf_roughness(path, minimum=0.78):
    """Mantem a rugosidade alta mesmo apos a conversao do material pelo exportador."""
    blob = path.read_bytes()
    json_length, chunk_type = struct.unpack_from("<II", blob, 12)
    document = json.loads(blob[20:20 + json_length].decode("utf-8").rstrip("\0 "))
    changed = False
    for material in document.get("materials", []):
        pbr = material.get("pbrMetallicRoughness", {})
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


def export_model(name, keep_preview):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in PARTS:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = PARTS[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    obj = bpy.context.object
    obj.name = name
    mesh = obj.data
    lo = [min(v.co[i] for v in mesh.vertices) for i in range(3)]
    hi = [max(v.co[i] for v in mesh.vertices) for i in range(3)]
    for v in mesh.vertices:
        v.co.x -= (lo[0] + hi[0]) * 0.5
        v.co.y -= (lo[1] + hi[1]) * 0.5
        v.co.z -= lo[2]
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()
    project_uv(mesh)
    dims = (hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2])
    tris = sum(max(0, len(p.vertices) - 2) for p in mesh.polygons)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    out_path = OUT_DIR / (name + ".glb")
    bpy.ops.export_scene.gltf(filepath=str(out_path), export_format="GLB", use_selection=True,
                              export_yup=True, export_apply=True, export_image_format="AUTO")
    enforce_gltf_roughness(out_path)
    print("EXPORTED", name, "dims(x,y,z)", tuple(round(d, 2) for d in dims), "tris", tris)
    if keep_preview:
        PREVIEW.append((name, mesh.copy()))
    bpy.data.objects.remove(obj, do_unlink=True)
    PARTS.clear()


# ---------- volumes ----------

def vol(**kw):
    spec = dict(x=0.0, y=0.0, z0=0.0, w=8.0, d=8.0, floors=1, ground_h=3.4, fh=3.0,
                wall="plaster", tint=CREAM, roof="flat", roof_h=0.9, up="grid", ground="blank",
                rolls=0, canopy=0.0, columns=0, ac=0, flag=False)
    spec.update(kw)
    return spec


def face_point(v, face, s, z):
    if face == "front":
        cx, cy = v["x"] + s, v["y"] - v["d"] / 2
    elif face == "back":
        cx, cy = v["x"] + s, v["y"] + v["d"] / 2
    elif face == "left":
        cx, cy = v["x"] - v["w"] / 2, v["y"] + s
    else:
        cx, cy = v["x"] + v["w"] / 2, v["y"] + s
    return cx, cy, z + v["z0"]


def fbox(v, face, s, z, sw, sh, mat, name, pd=PROJ, off=0.0):
    cx, cy, cz = face_point(v, face, s, z)
    ox, oy = FACE_DIR[face][1]
    dist = pd / 2 + off
    cx += ox * dist
    cy += oy * dist
    dims = (sw, pd, sh) if face in ("front", "back") else (pd, sw, sh)
    return add_box(name, (cx, cy, cz), dims, mat)


def window(v, face, s, z, sw, sh, frame, glass, name):
    t = 0.09
    fbox(v, face, s, z + sh / 2 - t / 2, sw, t, frame, name + "_top", pd=0.12)
    fbox(v, face, s, z - sh / 2 + t / 2, sw, t, frame, name + "_bot", pd=0.12)
    fbox(v, face, s - sw / 2 + t / 2, z, t, sh, frame, name + "_l", pd=0.12)
    fbox(v, face, s + sw / 2 - t / 2, z, t, sh, frame, name + "_r", pd=0.12)
    fbox(v, face, s, z, sw - 2 * t, sh - 2 * t, glass, name + "_glass", pd=0.03)


def door(v, face, s, sw, sh, mat, name):
    fbox(v, face, s, sh / 2, sw, sh, mat, name, pd=0.10, off=0.02)


def roll_door(v, face, s, sw, sh, mat, name):
    fbox(v, face, s, sh / 2, sw, sh, mat, name, pd=0.08, off=0.02)


def fill_ground(v, face, mode, length, mats, tag):
    gh = v["ground_h"]
    if mode == "blank":
        return
    if mode == "shop":
        if length < 4.0:
            return
        door(v, face, -length / 2 + 0.6, 0.9, 2.2, mats["door"], tag + "_door")
        sw = length - 1.55
        s = -length / 2 + 1.25 + sw / 2
        window(v, face, s, (0.8 + gh - 0.5) / 2, sw, gh - 1.3, mats["frame"], mats["glass"], tag + "_shop")
    elif mode == "glass":
        sw = max(1.5, length - 2.0)
        window(v, face, -1.0, gh / 2, sw, gh - 0.6, mats["frame"], mats["glass"], tag + "_glass")
        door(v, face, length / 2 - 1.0, 0.9, 2.2, mats["door"], tag + "_door")
    elif mode == "door":
        door(v, face, 0.0, 1.2, 2.3, mats["door"], tag + "_door")
        for i, s in enumerate((-length / 4, length / 4)):
            window(v, face, s, 1.5, 1.2, 1.2, mats["frame"], mats["glass"], f"{tag}_win{i}")
    elif mode == "roll":
        n = v["rolls"] or 2
        sp = length / n
        for i in range(n):
            s = -length / 2 + sp * (i + 0.5)
            sh = min(3.2, gh - 0.3)
            roll_door(v, face, s, min(2.8, sp * 0.72), sh, mats["roll"], f"{tag}_roll{i}")


def fill_upper(v, face, mode, length, fz, mats, tag):
    fh = v["fh"]
    if mode == "grid":
        bays = max(1, round(length / 2.8))
        sp = length / bays
        for i in range(bays):
            s = -length / 2 + sp * (i + 0.5)
            window(v, face, s, fz + fh * 0.52, min(1.3, sp * 0.5), min(1.4, fh - 1.0),
                   mats["frame"], mats["glass"], f"{tag}_w{i}")
    elif mode == "band":
        window(v, face, 0.0, fz + fh * 0.55, length * 0.8, 0.9, mats["frame"], mats["glass"], tag + "_band")


def build_volume(v, lod, tag, mats):
    gh, fh, floors = v["ground_h"], v["fh"], v["floors"]
    H = gh + (floors - 1) * fh
    top = v["z0"] + H
    wall = make_material("wall_%s_%s" % (v["wall"], "_".join(str(int(c * 255)) for c in v["tint"])),
                         v["tint"], v["wall"])
    add_box(tag + "_wall", (v["x"], v["y"], v["z0"] + H / 2), (v["w"], v["d"], H), wall)
    roof = mats["roof_metal"] if v["roof"] in ("gable", "shed") else mats["roof_concrete"]
    rh = v["roof_h"]
    if v["roof"] == "flat":
        add_box(tag + "_cap", (v["x"], v["y"], top + 0.06), (v["w"] + 0.3, v["d"] + 0.3, 0.12), roof)
    elif v["roof"] == "parapet":
        add_box(tag + "_rim_f", (v["x"], v["y"] - v["d"] / 2 + 0.1, top + rh / 2), (v["w"], 0.2, rh), roof)
        add_box(tag + "_rim_b", (v["x"], v["y"] + v["d"] / 2 - 0.1, top + rh / 2), (v["w"], 0.2, rh), roof)
        add_box(tag + "_rim_l", (v["x"] - v["w"] / 2 + 0.1, v["y"], top + rh / 2), (0.2, v["d"], rh), roof)
        add_box(tag + "_rim_r", (v["x"] + v["w"] / 2 - 0.1, v["y"], top + rh / 2), (0.2, v["d"], rh), roof)
    elif v["roof"] in ("gable", "shed"):
        add_prism_roof(tag + "_roof", v, top, rh, roof, shed=(v["roof"] == "shed"))
    elif v["roof"] == "drum":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1.0,
                                             location=(v["x"], v["y"], top))
        dome = bpy.context.object
        dome.name = tag + "_dome"
        dome.scale = (v["w"] / 2 + 0.2, v["d"] / 2 + 0.2, rh)
        dome.data.materials.append(roof)
        PARTS.append(dome)
    if lod:
        return
    if v["ac"] and v["roof"] in ("flat", "parapet"):
        ac = make_material("ac_unit", METAL_LIGHT, "metal")
        for i in range(v["ac"]):
            sx = v["x"] + (i - (v["ac"] - 1) / 2) * 1.6
            add_box(f"{tag}_ac{i}", (sx, v["y"] - v["d"] * 0.2, top + 0.35), (0.9, 0.7, 0.6), ac)
    for face in FACES:
        length = v["w"] if face in ("front", "back") else v["d"]
        ground_mode = v["_ground"][face]
        up_mode = v["_up"][face]
        fill_ground(v, face, ground_mode, length, mats, f"{tag}_g_{face}")
        for f in range(1, floors):
            fz = gh + (f - 1) * fh
            fill_upper(v, face, up_mode, length, fz, mats, f"{tag}_{face}_f{f}")
    if v["canopy"] > 0:
        cw = v["w"] * v["canopy"]
        cy = v["y"] - v["d"] / 2 - 0.7
        cz = v["z0"] + gh - 0.25
        add_box(tag + "_canopy", (v["x"], cy, cz), (cw, 1.4, 0.14), mats["frame"])
        for i, sx in enumerate((v["x"] - cw / 2 + 0.15, v["x"] + cw / 2 - 0.15)):
            add_box(f"{tag}_post{i}", (sx, v["y"] - v["d"] / 2 - 1.3, v["z0"] + (gh - 0.25) / 2),
                    (0.1, 0.1, gh - 0.25), mats["frame"])
    for i in range(v["columns"]):
        s = -v["w"] / 2 + (i + 0.5) * v["w"] / v["columns"]
        add_cylinder(f"{tag}_col{i}", (v["x"] + s, v["y"] - v["d"] / 2 - 0.6, v["z0"] + (gh - 0.2) / 2),
                     0.17, gh - 0.2, mats["column"])
    if v["flag"]:
        add_cylinder(tag + "_flagpole", (v["x"] - v["w"] * 0.3, v["y"] - v["d"] / 2 - 2.5, v["z0"] + 3.5),
                     0.05, 7.0, mats["frame"])


def add_prism_roof(name, v, zt, rh, mat, shed):
    xl, xr = v["x"] - v["w"] / 2 - 0.15, v["x"] + v["w"] / 2 + 0.15
    ya, yb = v["y"] - v["d"] / 2 - 0.15, v["y"] + v["d"] / 2 + 0.15
    ym = v["y"]
    if shed:
        # secao (y, z): A = frente baixa, B = fundo alto, C = fundo na altura da parede
        pts = [(ya, zt), (yb, zt + rh), (yb, zt)]
        verts = [(xl, pts[0][0], pts[0][1]), (xl, pts[1][0], pts[1][1]), (xl, pts[2][0], pts[2][1]),
                 (xr, pts[0][0], pts[0][1]), (xr, pts[1][0], pts[1][1]), (xr, pts[2][0], pts[2][1])]
        faces = [(0, 3, 4, 1), (0, 1, 2), (3, 5, 4), (1, 4, 5, 2)]
    else:
        pts = [(ya, zt), (yb, zt), (ym, zt + rh)]
        verts = [(xl, pts[0][0], pts[0][1]), (xl, pts[1][0], pts[1][1]), (xl, pts[2][0], pts[2][1]),
                 (xr, pts[0][0], pts[0][1]), (xr, pts[1][0], pts[1][1]), (xr, pts[2][0], pts[2][1])]
        faces = [(0, 3, 5, 2), (2, 5, 4, 1), (0, 2, 1), (3, 4, 5)]
    add_mesh(name, verts, faces, mat)


# ---------- catalogo ----------

def catalog():
    return [
        ("loja_rua_4m", [vol(w=4, d=9, ground_h=3.6, ground="shop", roof="parapet", roof_h=0.8,
                              wall="plaster", tint=YELLOW)]),
        ("loja_rua_8m_marquise", [vol(w=8, d=9, floors=2, ground="shop", canopy=0.85, roof="flat",
                                       wall="plaster", tint=CREAM, ac=2)]),
        ("loja_esquina_duas_frentes", [vol(w=8, d=8, ground={"front": "shop", "right": "shop"},
                                           roof="parapet", roof_h=0.9, wall="brick", tint=BRICK_DARK)]),
        ("loja_galpao_baixo_10x12", [vol(w=10, d=12, ground_h=4.5, ground="glass", roof="shed", roof_h=1.2,
                                          wall="metal", tint=METAL_LIGHT, up="blank")]),
        ("loja_sobrado_comercial_7x8", [vol(w=7, d=8, floors=2, ground="shop", roof="flat", wall="brick",
                                             tint=BRICK, ac=2)]),
        ("mercado_pequeno_12x10", [vol(w=12, d=10, ground={"front": "glass", "back": "roll"}, rolls=2, roof="shed", roof_h=1.5,
                                        wall="plaster", tint=CREAM, up="blank")]),
        ("mercado_grande_30x24", [vol(w=30, d=24, ground_h=4.2, ground="glass", ground_back="roll", roof="gable",
                                       roof_h=3.2, wall="metal", tint=METAL_MID, up="blank", canopy=0.6,
                                       rolls=4)]),
        ("farmacia_balcao_6x8", [vol(w=6, d=8, ground="shop", roof="parapet", roof_h=0.8, canopy=0.9,
                                      wall="plaster", tint=TEAL)]),
        ("eletronicos_loja_9x8", [vol(w=9, d=8, ground="glass", up="band", roof="parapet", roof_h=0.9,
                                       wall="plaster", tint=CONCRETE, canopy=0.8)]),
        ("concessionaria_showroom_16x12", [vol(w=16, d=12, ground_h=5.0, ground="glass", up="blank",
                                                roof="parapet", roof_h=0.9, wall="metal", tint=WHITE_CAR,
                                                canopy=1.0)]),
        ("concessionaria_moto_10x8", [vol(w=10, d=8, ground_h=4.0, ground="roll", rolls=2, roof="shed",
                                           roof_h=0.8, wall="metal", tint=METAL_MID, up="blank")]),
        ("oficina_duas_portas_10x9", [vol(w=10, d=9, ground_h=4.0, ground="roll", rolls=2, roof="gable",
                                           roof_h=2.0, wall="metal", tint=METAL_LIGHT, up="blank")]),
        ("shopping_galeria_40x30", [
            vol(w=40, d=30, ground_h=4.5, floors=2, ground={"front": "glass", "back": "glass"}, up="band",
                roof="parapet", roof_h=0.9, wall="plaster", tint=CREAM, ac=6, canopy=0.5),
            vol(w=14, d=10, z0=7.5, ground_h=3.0, floors=1, roof="drum", roof_h=3.0, wall="metal",
                tint=METAL_LIGHT, up="blank")]),
        ("shopping_dois_blocos", [
            vol(x=-14, w=16, d=20, floors=2, ground="shop", roof="parapet", wall="plaster", tint=YELLOW,
                canopy=0.7),
            vol(x=12, w=16, d=20, floors=3, roof="parapet", wall="plaster", tint=CREAM, up="band",
                ground="blank", ac=3)]),
        ("armazem_distribuicao_40x24", [vol(w=40, d=24, ground_h=6.0, ground="roll", rolls=4,
                                             roof="gable", roof_h=4.5, wall="metal", tint=METAL_MID, up="blank",
                                             ground_back="roll")]),
        ("armazem_grande_60x30", [vol(w=60, d=30, ground_h=7.0, ground="roll", rolls=6, roof="shed",
                                       roof_h=5.0, wall="metal", tint=CONCRETE_DARK, up="blank")]),
        ("armazem_pequeno_18x12", [vol(w=18, d=12, ground_h=5.0, ground="roll", rolls=2, roof="gable",
                                        roof_h=2.5, wall="metal", tint=METAL_LIGHT, up="blank")]),
        ("bombeiros_quartel_16x12", [
            vol(w=16, d=12, ground_h=4.6, ground="roll", rolls=3, roof="parapet", roof_h=0.9,
                wall="brick", tint=BRICK, up="blank"),
            vol(x=10.5, w=5, d=5, floors=4, roof="gable", roof_h=2.2, wall="brick", tint=BRICK_DARK,
                ground="blank")]),
        ("prefeitura_18x12", [vol(w=18, d=12, ground_h=4.0, ground="door", roof="parapet", roof_h=0.9,
                                  wall="plaster", tint=CREAM, columns=4, flag=True, up="grid")]),
        ("escola_linear_36x10", [vol(w=36, d=10, floors=2, ground="door", roof="gable", roof_h=3.0,
                                     wall="brick", tint=BRICK)]),
        ("escola_u_30x24", [
            vol(x=-11, w=8, d=24, floors=2, ground="door", roof="parapet", roof_h=0.8, wall="brick", tint=BRICK),
            vol(x=11, w=8, d=24, floors=2, ground="door", roof="parapet", roof_h=0.8, wall="brick", tint=BRICK),
            vol(y=-8, w=14, d=8, floors=2, ground="door", roof="parapet", roof_h=0.8, wall="brick", tint=BRICK_DARK)]),
        ("universidade_bloco_alto_12x14", [vol(w=12, d=14, floors=7, ground="door", roof="parapet",
                                              roof_h=0.9, wall="plaster", tint=CONCRETE, up="band")]),
        ("universidade_campus_40x20", [vol(w=40, d=20, floors=3, ground="door", roof="parapet", roof_h=0.8,
                                           wall="plaster", tint=YELLOW, up="band")]),
        ("centro_pesquisa_laboratorio_20x16", [
            vol(w=20, d=16, floors=3, ground="glass", up="band", roof="parapet", roof_h=0.9, wall="plaster",
                tint=CONCRETE, ac=4),
            vol(x=4, w=6, d=6, z0=9.4, floors=1, roof="flat", wall="metal", tint=METAL_MID, up="blank")]),
        ("centro_pesquisa_cupula_12x12", [vol(w=12, d=12, floors=2, ground="door", up="blank", roof="drum",
                                              roof_h=4.0, wall="plaster", tint=CREAM)]),
        ("posto_saude_10x8", [vol(w=10, d=8, ground="door", roof="parapet", roof_h=0.8, canopy=0.4,
                                   wall="brick", tint=ROSE)]),
        ("agencia_banco_10x9", [vol(w=10, d=9, ground="door", roof="parapet", roof_h=0.9, columns=4,
                                    canopy=0.6, wall="plaster", tint=TEAL)]),
        ("restaurante_pergolado_12x10", [vol(w=12, d=10, ground={"front": "glass", "right": "glass"},
                                              roof="shed", roof_h=0.9, canopy=1.0, wall="brick", tint=SIGN_RED,
                                              up="blank")]),
        ("galeria_tres_lojas_20x10", [
            vol(x=-6.7, w=6.6, d=10, ground="shop", roof="parapet", roof_h=0.8, wall="plaster", tint=YELLOW),
            vol(x=0, w=6.6, d=10, ground="shop", roof="parapet", roof_h=0.8, wall="plaster", tint=CREAM),
            vol(x=6.7, w=6.6, d=10, ground="shop", roof="parapet", roof_h=0.8, wall="plaster", tint=ROSE)]),
    ]


def normalize(v):
    """ground e up aceitam texto (aplica a face da frente ou a todas) ou dicionario por face."""
    ground = v.get("ground", "blank")
    up = v.get("up", "grid")
    if isinstance(ground, str):
        g = {f: "blank" for f in FACES}
        g["front"] = ground
    else:
        g = {f: "blank" for f in FACES}
        g.update(ground)
    if "ground_back" in v:
        g["back"] = v["ground_back"]
    if isinstance(up, str):
        u = {f: up for f in FACES}
    else:
        u = {f: "grid" for f in FACES}
        u.update(up)
    v["_ground"] = g
    v["_up"] = u
    return v


def build_mats():
    return {
        "frame": make_material("frame_metal_dark", METAL_DARK, "metal"),
        "glass": make_material("glass_deep", GLASS_DEEP, "glass", roughness=0.84),
        "door": make_material("door_wood", WOOD_MID, "wood"),
        "roll": make_material("roll_metal_mid", METAL_MID, "metal"),
        "roof_metal": make_material("roof_metal", METAL_DARK, "roof", roughness=0.9),
        "roof_concrete": make_solid_material("roof_concrete_mid", hexrgb("#5c646b"), roughness=0.92),
        "column": make_material("column_plaster", CREAM, "plaster"),
    }


def build_all():
    load_atlases()
    mats = build_mats()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, volumes in catalog():
        for lod in (False, True):
            model = name + ("_lod1" if lod else "")
            PARTS.clear()
            for i, raw in enumerate(volumes):
                v = normalize(dict(raw))
                build_volume(v, lod, f"{name}_v{i}", mats)
            export_model(model, keep_preview=not lod)
    render_preview()


def render_preview():
    scene = bpy.context.scene
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 24
    scene.render.resolution_x = 2400
    scene.render.resolution_y = 1600
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(PREVIEW_PATH)
    world = bpy.data.worlds.new("preview_world")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.025, 0.038, 0.060, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.50
    ground = make_material("preview_ground", (0.24, 0.27, 0.29), "plaster", 0.94)
    cols = 6
    for i, (name, mesh) in enumerate(PREVIEW):
        row, col = divmod(i, cols)
        x = (col - (cols - 1) / 2) * 6.0
        y = ((len(PREVIEW) - 1) // cols / 2 - row) * 7.5
        obj = bpy.data.objects.new(name + "_preview", mesh.copy())
        scene.collection.objects.link(obj)
        size = max(max(v.co[k] for v in mesh.vertices) - min(v.co[k] for v in mesh.vertices) for k in range(3))
        obj.location = (x, y, 0.0)
        obj.scale = (min(1.0, 4.2 / size),) * 3
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, -0.045))
        tile = bpy.context.object
        tile.name = "preview_only_tile"
        tile.dimensions = (4.6, 4.6, 0.08)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        tile.data.materials.append(ground)
    bpy.ops.object.light_add(type="AREA", location=(4.0, -20.0, 30.0))
    key = bpy.context.object
    key.data.energy = 9000
    key.data.shape = "DISK"
    key.data.size = 18.0
    key.rotation_euler = (Vector((0, 0, 4)) - key.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.object.light_add(type="AREA", location=(-20, 10, 20))
    fill = bpy.context.object
    fill.data.energy = 4300
    fill.data.color = (0.42, 0.56, 0.78)
    fill.data.size = 14.0
    fill.rotation_euler = (Vector((0, 0, 3)) - fill.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.object.camera_add(location=(0.0, -90.0, 45.0))
    camera = bpy.context.object
    camera.rotation_euler = (Vector((0, 0, 3.0)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 46.0
    camera.data.clip_end = 500.0
    scene.camera = camera
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", PREVIEW_PATH)


if __name__ == "__main__":
    build_all()

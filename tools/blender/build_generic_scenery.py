"""Pecas de cenario genericas (sem marca, sem letreiro) e protótipo de medidor de clima.

Execucao: blender -b --python tools/blender/build_generic_scenery.py
Pivo no chao, 1 unidade = 1 metro, 64 px por metro com atlas do kit modular.
"""
import struct
import json
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / "assets" / "models" / "modular"
TEXTURE_DIR = ROOT / "assets" / "textures" / "modular"
PREVIEW_PATH = MODEL_DIR / "generic_scenery_preview.png"
TEXEL_DENSITY = 64
TEX_W, TEX_H = 128, 192
ATLAS_FILES = {
    "plaster": "plaster_wet_wear_128x192.png",
    "metal": "zinc_steel_wear_128x192.png",
    "wood": "painted_wood_wear_128x192.png",
}

IMAGE = {}
MATERIALS = {}
PARTS = []
PREVIEW = []


def load_atlases():
    for key, fname in ATLAS_FILES.items():
        IMAGE[key] = bpy.data.images.load(str(TEXTURE_DIR / fname), check_existing=True)


def make_material(name, color, key=None, roughness=0.84, emission=None, strength=2.0):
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
    if key is None:
        shader.inputs["Base Color"].default_value = (*color, 1.0)
    else:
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
    if emission is not None:
        shader.inputs["Emission Color"].default_value = (*emission, 1.0)
        shader.inputs["Emission Strength"].default_value = strength
    links.new(shader.outputs["BSDF"], output.inputs["Surface"])
    MATERIALS[name] = mat
    return mat


def add_box(name, loc, dims, mat):
    """Cubo com UV em 64 px por metro, medido no mundo."""
    hx, hy, hz = (v * 0.5 for v in dims)
    verts = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
             (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (3, 7, 6, 2),
             (0, 4, 7, 3), (1, 2, 6, 5)]
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    uv_layer = mesh.uv_layers.new(name="UVMap")
    axis_pairs = ((0, 1), (0, 1), (0, 2), (0, 2), (1, 2), (1, 2))
    for poly, (ua, va) in zip(mesh.polygons, axis_pairs):
        for loop_index in poly.loop_indices:
            vertex = mesh.vertices[mesh.loops[loop_index].vertex_index].co
            u_world = loc[ua] + vertex[ua]
            v_world = loc[va] + vertex[va]
            uv_layer.data[loop_index].uv = (u_world * TEXEL_DENSITY / TEX_W,
                                            v_world * TEXEL_DENSITY / TEX_H)
    PARTS.append(obj)
    return obj


def add_cylinder(name, loc, radius, depth, mat, segments=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segments, radius=radius, depth=depth, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    PARTS.append(obj)
    return obj


def add_frame(prefix, cx, cz, w, h, y, mat, t=0.05, depth=0.04):
    """Moldura retangular (quatro barras) centrada em (cx, cz)."""
    add_box(prefix + "_top", (cx, y, cz + (h - t) * 0.5), (w, depth, t), mat)
    add_box(prefix + "_bottom", (cx, y, cz - (h - t) * 0.5), (w, depth, t), mat)
    add_box(prefix + "_left", (cx - (w - t) * 0.5, y, cz), (t, depth, h - 2 * t), mat)
    add_box(prefix + "_right", (cx + (w - t) * 0.5, y, cz), (t, depth, h - 2 * t), mat)


def clear_parts():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    PARTS.clear()


def join_module(name, expected):
    if not PARTS:
        raise RuntimeError(f"{name}: empty module")
    bpy.ops.object.select_all(action="DESELECT")
    for obj in PARTS:
        obj.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.context.view_layer.objects.active = PARTS[0]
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
    lo2 = [min(v.co[i] for v in mesh.vertices) for i in range(3)]
    hi2 = [max(v.co[i] for v in mesh.vertices) for i in range(3)]
    dims = (hi2[0] - lo2[0], hi2[2] - lo2[2], hi2[1] - lo2[1])
    if abs(lo2[2]) > 0.002 or abs((lo2[0] + hi2[0]) * 0.5) > 0.002 or abs((lo2[1] + hi2[1]) * 0.5) > 0.002:
        raise RuntimeError(f"{name}: pivot invalido, limites {lo2} {hi2}")
    if any(abs(dims[i] - expected[i]) > 0.012 for i in range(3)):
        raise RuntimeError(f"{name}: dimensoes {dims}, esperado {expected}")
    tris = sum(max(0, len(poly.vertices) - 2) for poly in mesh.polygons)
    print("MODULE", name, "dimensions", tuple(round(v, 3) for v in dims), "triangles", tris,
          "vertices", len(mesh.vertices))
    return obj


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


def export_module(name, expected, save_preview=True):
    obj = join_module(name, expected)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    out_path = MODEL_DIR / (name + ".glb")
    bpy.ops.export_scene.gltf(filepath=str(out_path), export_format="GLB", use_selection=True,
                              export_yup=True, export_apply=True, export_image_format="AUTO")
    enforce_gltf_roughness(out_path)
    if save_preview:
        PREVIEW.append((name, obj.data.copy()))
    print("EXPORTED", out_path)


def build_sign_board():
    """Placa em branco sobre dois postes: a face aceita qualquer texto ou nenhum."""
    clear_parts()
    metal = make_material("metal_grey", (0.62, 0.64, 0.62), "metal")
    board = make_material("board_cream", (0.95, 0.92, 0.84), "plaster")
    wood = make_material("wood_frame", (0.80, 0.68, 0.52), "wood")
    for x in (-0.9, 0.9):
        add_box(f"post_{x}", (x, 0, 0.775), (0.08, 0.08, 1.55), metal)
    add_box("board", (0, 0, 1.11), (2.0, 0.10, 0.76), board)
    add_box("frame_top", (0, 0, 1.52), (2.1, 0.12, 0.06), wood)
    add_box("frame_bottom", (0, 0, 0.70), (2.1, 0.12, 0.06), wood)
    export_module("sign_board_blank_standing", (2.1, 1.55, 0.12))


def build_shop_facade(lod=False):
    """Fachada de 2 x 3 m sem letreiro: porta e vitrine com moldura, faixa lisa em cima."""
    clear_parts()
    plaster = make_material("facade_plaster", (0.66, 0.64, 0.58), "plaster")
    metal = make_material("facade_metal", (0.20, 0.22, 0.22), "metal")
    glass = make_material("facade_glass", (0.20, 0.26, 0.30), "metal")
    add_box("facade_wall", (0, 0, 1.5), (2.0, 0.18, 3.0), plaster)
    if lod:
        add_box("facade_lod1_front", (0, -0.10, 1.5), (2.0, 0.02, 3.0), plaster)
        export_module("shop_facade_blank_2x3_lod1", (2.0, 3.0, 0.20), save_preview=False)
        return
    add_box("facade_fascia", (0, -0.09, 2.62), (1.96, 0.04, 0.40), plaster)
    add_box("door_glass", (-0.45, -0.095, 1.15), (0.70, 0.02, 2.30), glass)
    add_frame("door_frame", -0.45, 1.15, 0.80, 2.30, -0.09, metal)
    add_box("window_glass", (0.475, -0.095, 1.50), (0.75, 0.02, 1.20), glass)
    add_frame("window_frame", 0.475, 1.50, 0.85, 1.30, -0.09, metal)
    export_module("shop_facade_blank_2x3", (2.0, 3.0, 0.20))
    build_shop_facade(lod=True)


def build_crates():
    clear_parts()
    wood = make_material("crate_wood", (0.88, 0.72, 0.52), "wood")
    for i, x in enumerate((-0.6, 0.0, 0.6)):
        add_box(f"crate_low_{i}", (x, 0, 0.19), (0.56, 0.38, 0.38), wood)
    for i, x in enumerate((-0.3, 0.3)):
        add_box(f"crate_high_{i}", (x, 0, 0.57), (0.56, 0.38, 0.38), wood)
    export_module("crate_stack_wood_1m8", (1.76, 0.76, 0.38))


def build_shelf():
    """Estante aberta de metal com quatro prateleiras de madeira, vazia e sem marca."""
    clear_parts()
    metal = make_material("metal_grey", (0.62, 0.64, 0.62), "metal")
    wood = make_material("wood_shelf", (0.80, 0.68, 0.52), "wood")
    for x in (-0.98, 0.98):
        for y in (-0.23, 0.23):
            add_box(f"upright_{x}_{y}", (x, y, 1.0), (0.04, 0.04, 2.0), metal)
    for i, z in enumerate((0.04, 0.62, 1.22, 1.82)):
        add_box(f"shelf_{i}", (0, 0, z), (1.96, 0.46, 0.04), wood)
    export_module("shelf_open_metal_2x2", (2.0, 2.0, 0.50))


def build_counter():
    clear_parts()
    wood = make_material("wood_counter", (0.78, 0.64, 0.48), "wood")
    metal = make_material("metal_grey", (0.62, 0.64, 0.62), "metal")
    add_box("counter_body", (0, 0, 0.43), (1.92, 0.54, 0.86), wood)
    add_box("counter_top", (0, 0, 0.89), (2.0, 0.60, 0.06), metal)
    export_module("counter_shop_2m", (2.0, 0.92, 0.60))


def build_weather_meter():
    """Protótipo de medidor de clima: poste, caixa com tela de barras, pluviometro e biruta."""
    clear_parts()
    metal = make_material("metal_grey", (0.62, 0.64, 0.62), "metal")
    body = make_material("instrument_cream", (0.95, 0.92, 0.84), "plaster")
    screen = make_material("screen_teal", (0.05, 0.12, 0.14), None, emission=(0.25, 0.95, 0.80), strength=1.6)
    bar = make_material("bar_amber", (0.9, 0.6, 0.1), None, emission=(1.0, 0.72, 0.2), strength=2.0)
    add_cylinder("base_plate", (0, 0, 0.02), 0.16, 0.04, metal)
    add_cylinder("pole", (0, 0, 1.2), 0.04, 2.4, metal)
    add_box("housing", (0, 0, 2.55), (0.36, 0.26, 0.30), body)
    add_box("screen", (0, -0.135, 2.55), (0.26, 0.01, 0.16), screen)
    for i, (x, h) in enumerate(((-0.07, 0.06), (0.0, 0.10), (0.07, 0.04))):
        add_box(f"bar_{i}", (x, -0.14, 2.49 + h * 0.5), (0.04, 0.01, h), bar)
    add_box("arm_left", (-0.22, 0, 2.1), (0.44, 0.03, 0.03), metal)
    add_box("vane", (-0.44, 0, 2.1), (0.02, 0.22, 0.14), body)
    add_box("arm_right", (0.15, 0, 2.1), (0.30, 0.03, 0.03), metal)
    add_cylinder("rain_gauge", (0.30, 0, 2.05), 0.06, 0.30, body)
    export_module("weather_meter_post", (0.81, 2.70, 0.32))


def render_preview():
    clear_parts()
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 24
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1280
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(PREVIEW_PATH)
    scene.render.film_transparent = False
    world = bpy.data.worlds.new("preview_world")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.025, 0.038, 0.060, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.50
    ground = make_material("preview_ground", (0.24, 0.27, 0.29), "plaster", 0.94)
    for i, (name, mesh) in enumerate(PREVIEW):
        row, col = divmod(i, 3)
        x = (col - 1) * 4.4
        y = (0.5 - row) * 4.6
        obj = bpy.data.objects.new(name + "_preview", mesh.copy())
        scene.collection.objects.link(obj)
        obj.location = (x, y, 0.0)
        local_dims = [max(v.co[k] for v in mesh.vertices) - min(v.co[k] for v in mesh.vertices)
                      for k in range(3)]
        obj.scale = (min(1.0, 2.45 / max(local_dims)),) * 3
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, -0.045))
        tile = bpy.context.object
        tile.name = "preview_only_tile"
        tile.dimensions = (3.2, 3.2, 0.08)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        tile.data.materials.append(ground)
    bpy.ops.object.light_add(type="AREA", location=(4.0, -10.0, 17.0))
    key = bpy.context.object
    key.data.energy = 9000
    key.data.shape = "DISK"
    key.data.size = 10.0
    key.rotation_euler = (Vector((0, 0, 4)) - key.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.object.light_add(type="AREA", location=(-12, 6, 10))
    fill = bpy.context.object
    fill.data.energy = 4300
    fill.data.color = (0.42, 0.56, 0.78)
    fill.data.size = 8.0
    fill.rotation_euler = (Vector((0, 0, 3)) - fill.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.object.camera_add(location=(13.5, -24.0, 25.0))
    camera = bpy.context.object
    camera.rotation_euler = (Vector((0, 0, 0.6)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 14.5
    scene.camera = camera
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", PREVIEW_PATH)


def build_all():
    clear_parts()
    load_atlases()
    build_sign_board()
    build_shop_facade()
    build_crates()
    build_shelf()
    build_counter()
    build_weather_meter()
    render_preview()


if __name__ == "__main__":
    build_all()

"""Kit modular do quarteirao do mercadinho, com LOD0 e LOD1."""
import math
import random
import struct
import json
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / "assets" / "models" / "modular"
TEXTURE_DIR = ROOT / "assets" / "textures" / "modular"
PREVIEW_PATH = Path("/tmp/modular_kit_preview.png")
TEXEL_DENSITY = 64
TEX_W, TEX_H = 128, 192
MODEL_DIR.mkdir(parents=True, exist_ok=True)
TEXTURE_DIR.mkdir(parents=True, exist_ok=True)

IMAGE = {}
MATERIALS = {}
PARTS = []
PREVIEW = []
COUNTS = {}


def smooth_noise_image(name, base, seed, kind):
    """128x192 painted atlas: two metres wide by three metres high at 64 px/m."""
    rng = random.Random(seed)
    plaster_drips = []
    plaster_stains = []
    if kind == "plaster":
        for _ in range(10):
            plaster_drips.append((rng.uniform(0, TEX_W), rng.uniform(4, 104),
                                  rng.uniform(30, 86), rng.uniform(1.2, 4.8),
                                  rng.uniform(0.035, 0.105), rng.uniform(0, math.tau)))
        for _ in range(5):
            plaster_stains.append((rng.uniform(0, TEX_W), rng.uniform(96, 188),
                                   rng.uniform(8, 22), rng.uniform(5, 15),
                                   rng.uniform(0.025, 0.075)))
    image = bpy.data.images.new(name, width=TEX_W, height=TEX_H, alpha=True)
    pixels = [0.0] * (TEX_W * TEX_H * 4)
    brick_shades = [0.78, 0.88, 0.98, 1.05, 0.92]
    for y in range(TEX_H):
        for x in range(TEX_W):
            grain = rng.uniform(-0.008, 0.008)
            if kind == "brick":
                row = y // 16
                offset = 12 if row % 2 else 0
                local_x = (x + offset) % 28
                local_y = y % 16
                mortar = local_x < 1 or local_y < 1
                tile_id = ((x + offset) // 28 + row * 3) % len(brick_shades)
                shade = 1.0 if mortar else brick_shades[tile_id]
                wash = 0.94 + 0.06 * math.sin(y * 0.052 + x * 0.013)
            elif kind == "metal":
                rib = 0.80 if (y % 12) < 2 else 1.0
                streak = 0.92 + 0.08 * math.sin(x * 0.095 + (x % 13) * 0.18)
                shade = rib * streak
                wash = 0.94 + 0.06 * math.sin(y * 0.025)
            elif kind == "wood":
                grainline = 0.88 + 0.12 * (0.5 + 0.5 * math.sin(x * 0.27 + math.sin(y * 0.05) * 2.0))
                plank = 0.82 if (x % 32) < 1 else 1.0
                shade = grainline * plank
                wash = 0.96 + 0.04 * math.sin(y * 0.042)
            else:
                # Reboco pintado com variacao ampla e irregular. As marcas de agua
                # sao poucas, curvas e afuniladas, sem listras periodicas de ponta a ponta.
                broad = 1.0 + 0.028 * math.sin(x * 0.037 + 0.7 * math.sin(y * 0.031))
                broad += 0.018 * math.sin(y * 0.024 + x * 0.019)
                damp = 0.0
                for center_x, start_y, length, width, strength, phase in plaster_drips:
                    along = y - start_y
                    if 0.0 <= along <= length:
                        curve_x = center_x + math.sin(along * 0.052 + phase) * 1.7
                        curve_x += math.sin(along * 0.13 + phase * 0.7) * 0.45
                        edge = max(0.0, 1.0 - abs(x - curve_x) / width)
                        taper = min(1.0, along / 7.0, (length - along) / 10.0)
                        damp = max(damp, strength * edge * max(0.0, taper))
                stain = 0.0
                for center_x, center_y, radius_x, radius_y, strength in plaster_stains:
                    dx = (x - center_x) / radius_x
                    dy = (y - center_y) / radius_y
                    stain = max(stain, strength * math.exp(-2.2 * (dx * dx + dy * dy)))
                shade = broad * (1.0 - damp - stain)
                wash = 0.985 + 0.018 * math.sin(y * 0.017 + x * 0.009)
            value = max(0.68, min(1.06, shade * wash + grain))
            k = (y * TEX_W + x) * 4
            pixels[k:k + 4] = [min(0.70, base[0] * value),
                               min(0.70, base[1] * value),
                               min(0.70, base[2] * value), 1.0]
    image.pixels = pixels
    image.filepath_raw = str(TEXTURE_DIR / (name + ".png"))
    image.file_format = "PNG"
    image.save()
    image.pack()
    return image


def make_material(name, color, texture_key, roughness=0.84, metallic=0.0):
    if name in MATERIALS:
        return MATERIALS[name]
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    shader = nodes.new("ShaderNodeBsdfPrincipled")
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = IMAGE[texture_key]
    tex.interpolation = "Closest"
    tex.extension = "REPEAT"
    multiply = nodes.new("ShaderNodeMixRGB")
    multiply.blend_type = "MULTIPLY"
    multiply.inputs[0].default_value = 1.0
    multiply.inputs[1].default_value = (*color, 1.0)
    mat.node_tree.links.new(tex.outputs["Color"], multiply.inputs[2])
    mat.node_tree.links.new(multiply.outputs["Color"], shader.inputs["Base Color"])
    mat.node_tree.links.new(shader.outputs["BSDF"], output.inputs["Surface"])
    MATERIALS[name] = mat
    return mat


def add_box(name, loc, dims, mat, texel=True):
    """Cube with face UVs scaled at exactly 64 pixels per physical metre."""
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
    for poly, pair in zip(mesh.polygons, axis_pairs):
        ua, va = pair
        for loop_index in poly.loop_indices:
            vertex = mesh.vertices[mesh.loops[loop_index].vertex_index].co
            u_world = loc[ua] + vertex[ua]
            v_world = loc[va] + vertex[va]
            if texel:
                uv_layer.data[loop_index].uv = (u_world * TEXEL_DENSITY / TEX_W,
                                                v_world * TEXEL_DENSITY / TEX_H)
            else:
                uv_layer.data[loop_index].uv = (0.0, 0.0)
    PARTS.append(obj)
    return obj


def add_mesh(name, verts, faces, mat, uv_scale_axes=None):
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    uv = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        n = poly.normal
        drop = max(range(3), key=lambda i: abs(n[i]))
        u_axis, v_axis = ((1, 2), (0, 2), (0, 1))[drop]
        for li in poly.loop_indices:
            vert = mesh.vertices[mesh.loops[li].vertex_index].co
            uv.data[li].uv = (vert[u_axis] * TEXEL_DENSITY / TEX_W,
                              vert[v_axis] * TEXEL_DENSITY / TEX_H)
    PARTS.append(obj)
    return obj


def add_cylinder(name, loc, radius, depth, mat, segments=12, axis="Z"):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segments, radius=radius, depth=depth,
                                       location=loc)
    obj = bpy.context.object
    obj.name = name
    if axis == "X":
        obj.rotation_euler[1] = math.pi / 2
    elif axis == "Y":
        obj.rotation_euler[0] = math.pi / 2
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    PARTS.append(obj)
    return obj


def add_beam(name, a, b, radius, mat, segments=8):
    a, b = Vector(a), Vector(b)
    axis = b - a
    obj = add_cylinder(name, (a + b) * 0.5, radius, axis.length, mat, segments)
    obj.rotation_euler = axis.to_track_quat("Z", "Y").to_euler()
    return obj


def add_panel_wall(name, mat, width=2.0, height=3.0, thickness=0.18,
                   opening=None, detail_mat=None, glass_mat=None, wood_mat=None):
    """Front is Blender -Y. One rectangular opening may be filled with a window/door."""
    if opening is None:
        add_box(name + "_wall", (0, 0, height * 0.5), (width, thickness, height), mat)
        return
    x0, bottom, ow, oh = opening
    left, right = x0 - ow * 0.5, x0 + ow * 0.5
    top = bottom + oh
    side_y = 0.0
    if left > -width * 0.5:
        add_box(name + "_left_pier", ((-width * 0.5 + left) * 0.5, side_y, height * 0.5),
                (left + width * 0.5, thickness, height), mat)
    if right < width * 0.5:
        add_box(name + "_right_pier", ((right + width * 0.5) * 0.5, side_y, height * 0.5),
                (width * 0.5 - right, thickness, height), mat)
    if bottom > 0:
        add_box(name + "_sill_wall", (x0, side_y, bottom * 0.5), (ow, thickness, bottom), mat)
    if top < height:
        add_box(name + "_lintel_wall", (x0, side_y, (top + height) * 0.5), (ow, thickness, height - top), mat)
    trim = detail_mat or mat
    yfront = -thickness * 0.5 + 0.02
    yback = thickness * 0.5 - 0.02
    frame_w = 0.055
    jamb_extra = frame_w if bottom > 0.001 else 0.0
    for y in (yfront, yback):
        for x in (left - frame_w * 0.5, right + frame_w * 0.5):
            add_box(name + "_jamb", (x, y, (bottom + top) * 0.5 + jamb_extra * 0.5),
                    (frame_w, 0.045, oh + jamb_extra), trim)
        for z, frame_name in ((bottom - frame_w * 0.5, "sill"), (top + frame_w * 0.5, "head")):
            if frame_name == "sill" and bottom <= 0.001:
                continue
            add_box(name + "_" + frame_name, (x0, y, z), (ow + frame_w, 0.045, frame_w), trim)
    if glass_mat:
        add_box(name + "_glass_front", (x0, yfront + 0.008, (bottom + top) * 0.5),
                (ow - 0.10, 0.012, oh - 0.10), glass_mat)
        add_box(name + "_glass_back", (x0, yback - 0.008, (bottom + top) * 0.5),
                (ow - 0.10, 0.012, oh - 0.10), glass_mat)
    if wood_mat:
        add_box(name + "_wood_door", (x0, -thickness * 0.5 + 0.02, (bottom + top) * 0.5),
                (ow - 0.08, 0.045, oh - 0.08), wood_mat)


def add_horizontal_slats(name, x0, x1, y, z0, z1, mat, spacing=0.105, thickness=0.018):
    z = z0
    while z <= z1:
        add_box(name + "_slat", ((x0 + x1) * 0.5, y, z), (x1 - x0, 0.045, thickness), mat)
        z += spacing


def add_flat_detail(name, points, y, mat):
    verts = [(x, y, z) for x, z in points]
    return add_mesh(name, verts, [tuple(range(len(verts)))], mat)


def add_circle_ring(name, x, y, z, major_radius, minor_radius, mat, segments=8):
    verts, faces = [], []
    for i in range(segments):
        a = math.tau * i / segments
        for j in range(4):
            b = math.tau * j / 4
            r = major_radius + minor_radius * math.cos(b)
            verts.append((x + r * math.cos(a), y + minor_radius * math.sin(b), z + r * math.sin(a)))
    for i in range(segments):
        ni = (i + 1) % segments
        for j in range(4):
            nj = (j + 1) % 4
            faces.append((i * 4 + j, ni * 4 + j, ni * 4 + nj, i * 4 + nj))
    return add_mesh(name, verts, faces, mat)


def join_module(name, expected=None):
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
    # Pivo no centro X/Y e no piso local Z=0.
    for v in mesh.vertices:
        v.co.x -= (lo[0] + hi[0]) * 0.5
        v.co.y -= (lo[1] + hi[1]) * 0.5
        v.co.z -= lo[2]
    mesh.update()
    lo2 = [min(v.co[i] for v in mesh.vertices) for i in range(3)]
    hi2 = [max(v.co[i] for v in mesh.vertices) for i in range(3)]
    dims = (hi2[0] - lo2[0], hi2[2] - lo2[2], hi2[1] - lo2[1])
    if abs(lo2[2]) > 0.002 or abs((lo2[0] + hi2[0]) * 0.5) > 0.002 or abs((lo2[1] + hi2[1]) * 0.5) > 0.002:
        raise RuntimeError(f"{name}: invalid pivot, bounds {lo2} {hi2}")
    if expected and any(abs(dims[i] - expected[i]) > 0.012 for i in range(3)):
        raise RuntimeError(f"{name}: dimensions {dims}, expected {expected}")
    tris = sum(max(0, len(poly.vertices) - 2) for poly in mesh.polygons)
    COUNTS[name] = tris
    print("MODULE", name, "dimensions", tuple(round(v, 4) for v in dims), "triangles", tris,
          "vertices", len(mesh.vertices), "pivot", tuple(round(v, 4) for v in lo2))
    return obj


def export_module(name, expected=None, save_preview=True):
    obj = join_module(name, expected)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    out_path = MODEL_DIR / (name + ".glb")
    bpy.ops.export_scene.gltf(filepath=str(out_path), export_format="GLB", use_selection=True,
                              export_yup=True, export_apply=True, export_image_format="AUTO")
    enforce_gltf_roughness(out_path)
    if save_preview:
        PREVIEW.append((name, obj.data.copy(), [slot.material for slot in obj.material_slots]))
    print("EXPORTED", out_path)
    return obj


def enforce_gltf_roughness(path, minimum=0.78):
    """Mantem a rugosidade alta mesmo apos a conversao do material pelo exportador."""
    blob = path.read_bytes()
    json_length, chunk_type = struct.unpack_from("<II", blob, 12)
    if chunk_type != 0x4E4F534A:
        raise RuntimeError(f"{path.name}: primeiro chunk do GLB nao e JSON")
    document = json.loads(blob[20:20 + json_length].decode("utf-8").rstrip("\\0 "))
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


def clear_parts():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    PARTS.clear()


def wall_lod1(name, mat, dims, corner=False):
    clear_parts()
    w, h, d = dims
    if corner:
        add_box(name + "_lod1_front", (0, -d * 0.5 + 0.09, h * 0.5), (w, 0.18, h), mat)
        add_box(name + "_lod1_return", (w * 0.5 - 0.09, 0, h * 0.5), (0.18, d, h), mat)
    else:
        add_box(name + "_lod1_solid", (0, 0, h * 0.5), (w, d, h), mat)
    return export_module(name + "_lod1", dims, save_preview=False)


def build_wall_plaster():
    clear_parts()
    wall = make_material("plaster", (0.64, 0.62, 0.55), "plaster")
    add_box("plain_plaster_wall", (0, 0, 1.5), (2, 0.18, 3), wall)
    export_module("wall_plaster_2x3", (2, 3, 0.18))
    wall_lod1("wall_plaster_2x3", wall, (2, 3, 0.18))


def build_wall_window():
    clear_parts()
    wall = make_material("plaster_window", (0.62, 0.60, 0.53), "plaster")
    iron = make_material("window_iron", (0.16, 0.18, 0.18), "metal", 0.82, 0.22)
    glass = make_material("window_glass", (0.42, 0.49, 0.48), "plaster", 0.82, 0.03)
    add_panel_wall("wall_window", wall, opening=(0, 1.0, 1.0, 1.0), detail_mat=iron, glass_mat=glass)
    for y in (-0.085, 0.085):
        for x in (-0.34, -0.17, 0.0, 0.17, 0.34):
            add_box("window_vertical_grille", (x, y, 1.50), (0.025, 0.018, 0.98), iron)
        add_box("window_grille_crossbar", (0, y, 1.48), (0.99, 0.018, 0.035), iron)
    export_module("wall_window_grille_2x3", (2, 3, 0.18))
    wall_lod1("wall_window_grille_2x3", wall, (2, 3, 0.18))


def build_wall_storefront():
    clear_parts()
    wall = make_material("storefront_plaster", (0.56, 0.53, 0.46), "plaster")
    iron = make_material("storefront_frame", (0.17, 0.20, 0.20), "metal", 0.80, 0.25)
    glass = make_material("shop_glass", (0.45, 0.52, 0.51), "plaster", 0.82, 0.04)
    add_panel_wall("storefront", wall, opening=(0, 0.54, 1.68, 1.82), detail_mat=iron, glass_mat=glass)
    for y in (-0.085, 0.085):
        add_box("storefront_mullion", (0, y, 1.45), (0.035, 0.018, 1.76), iron)
        add_box("storefront_crossrail", (0, y, 1.45), (1.64, 0.018, 0.035), iron)
    export_module("wall_storefront_2x3", (2, 3, 0.18))
    wall_lod1("wall_storefront_2x3", wall, (2, 3, 0.18))


def build_wall_door():
    clear_parts()
    wall = make_material("doorwall_plaster", (0.61, 0.59, 0.52), "plaster")
    wood = make_material("door_wood", (0.38, 0.25, 0.15), "wood", 0.90)
    iron = make_material("door_hardware", (0.20, 0.20, 0.18), "metal", 0.80, 0.28)
    add_panel_wall("wood_door_wall", wall, opening=(0, 0, 0.94, 2.16), detail_mat=iron, wood_mat=wood)
    for y in (-0.065, 0.065):
        for x in (-0.29, 0.0, 0.29):
            add_box("door_vertical_plank", (x, y, 1.06), (0.012, 0.012, 1.98), iron)
        for z in (0.36, 1.80):
            add_box("door_cross_brace", (0, y, z), (0.88, 0.018, 0.045), wood)
    add_cylinder("old_door_knob", (0.34, -0.075, 1.02), 0.032, 0.035, iron, 10, "Y")
    export_module("wall_wood_door_2x3", (2, 3, 0.18))
    wall_lod1("wall_wood_door_2x3", wall, (2, 3, 0.18))


def build_wall_corner():
    clear_parts()
    wall = make_material("corner_plaster", (0.60, 0.58, 0.51), "plaster")
    add_box("corner_front", (0, -0.91, 1.5), (2, 0.18, 3), wall)
    add_box("corner_return", (0.91, 0, 1.5), (0.18, 2, 3), wall)
    export_module("wall_corner_2x3", (2, 3, 2))
    wall_lod1("wall_corner_2x3", wall, (2, 3, 2), corner=True)


def build_wall_narrow():
    clear_parts()
    wall = make_material("narrow_wall_paint", (0.62, 0.59, 0.52), "plaster")
    add_box("narrow_wall", (0, 0, 1.5), (1, 0.18, 3), wall)
    export_module("wall_narrow_1x3", (1, 3, 0.18))
    wall_lod1("wall_narrow_1x3", wall, (1, 3, 0.18))


def build_shutter(name, half_open):
    clear_parts()
    plaster = make_material("shutter_pier_plaster", (0.56, 0.54, 0.48), "plaster")
    metal = make_material("shutter_metal", (0.32, 0.35, 0.34), "metal", 0.82, 0.22)
    iron = make_material("shutter_guide_iron", (0.15, 0.17, 0.17), "metal", 0.80, 0.3)
    add_box("left_masonry_pier", (-0.93, 0, 1.5), (0.14, 0.18, 3), plaster)
    add_box("right_masonry_pier", (0.93, 0, 1.5), (0.14, 0.18, 3), plaster)
    add_box("shutter_header", (0, 0, 2.87), (1.72, 0.18, 0.26), plaster)
    for x in (-0.85, 0.85):
        add_box("shutter_guide", (x, -0.06, 1.5), (0.055, 0.05, 2.68), iron)
    low = 1.47 if half_open else 0.16
    high = 2.75
    slat_z = low
    while slat_z <= high:
        add_box("rolling_shutter_slat", (0, -0.06, slat_z), (1.63, 0.05, 0.045), metal)
        slat_z += 0.115
    add_box("shutter_bottom_bar", (0, -0.06, low), (1.65, 0.055, 0.07), iron)
    export_module(name, (2, 3, 0.18))
    wall_lod1(name, plaster, (2, 3, 0.18))


def build_awning():
    clear_parts()
    wall = make_material("awning_wall_plaster", (0.61, 0.58, 0.51), "plaster")
    canvas_a = make_material("awning_faded_cream", (0.67, 0.63, 0.54), "plaster")
    canvas_b = make_material("awning_faded_olive", (0.31, 0.34, 0.29), "wood")
    iron = make_material("awning_brackets", (0.18, 0.20, 0.19), "metal", 0.80, 0.25)
    add_box("awning_back_wall", (0, 0.29, 1.50), (2, 0.18, 3), wall)
    # Cobertura com queda frontal de chuva e listras pintadas.
    for i in range(8):
        x = -1.0 + i * 0.25
        stripe_mat = canvas_a if i % 2 == 0 else canvas_b
        add_mesh("awning_stripe", [(x, -0.38, 2.15), (x + 0.25, -0.38, 2.15),
                                    (x + 0.25, 0.22, 2.48), (x, 0.22, 2.48)],
                 [(0, 1, 2, 3)], stripe_mat)
    add_box("awning_front_edge", (0, -0.39, 2.12), (2, 0.055, 0.10), canvas_b)
    for x in (-0.84, 0.84):
        add_beam("awning_diagonal_bracket", (x, 0.18, 2.42), (x, -0.34, 2.13), 0.035, iron)
    export_module("awning_2m", (2, 3, 0.80))


def build_marquee():
    clear_parts()
    wall = make_material("marquee_wall", (0.59, 0.57, 0.50), "plaster")
    metal = make_material("marquee_iron", (0.18, 0.20, 0.19), "metal", 0.82, 0.28)
    face = make_material("marquee_painted_face", (0.47, 0.49, 0.44), "wood")
    add_box("marquee_back_wall", (0, 0.31, 1.50), (2, 0.18, 3), wall)
    add_box("marquee_canopy", (0, -0.12, 2.40), (2, 0.72, 0.18), face)
    add_box("marquee_front_band", (0, -0.50, 2.35), (2, 0.06, 0.42), metal)
    add_box("marquee_letter_panel", (0, -0.536, 2.35), (1.78, 0.012, 0.26), face)
    for x in (-0.78, 0.78):
        add_box("marquee_support", (x, -0.30, 1.275), (0.07, 0.07, 2.55), metal)
    export_module("marquee_2m", (2, 3, 0.94))


def build_parapet():
    clear_parts()
    mat = make_material("parapet_paint", (0.59, 0.57, 0.51), "plaster")
    add_box("parapet_main", (0, 0, 0.30), (2, 0.18, 0.60), mat)
    add_box("parapet_cap", (0, 0, 0.59), (2.04, 0.22, 0.05), mat)
    export_module("parapet_2m", (2.04, 0.615, 0.22))


def build_parapet_corner():
    clear_parts()
    mat = make_material("parapet_corner_paint", (0.59, 0.57, 0.51), "plaster")
    add_box("parapet_corner_front", (0, -0.91, 0.30), (2, 0.18, 0.60), mat)
    add_box("parapet_corner_return", (0.91, 0, 0.30), (0.18, 2, 0.60), mat)
    add_box("parapet_corner_cap_front", (0, -0.91, 0.59), (2.04, 0.22, 0.05), mat)
    add_box("parapet_corner_cap_side", (0.91, 0, 0.59), (0.22, 2.04, 0.05), mat)
    export_module("parapet_corner_2m", (2.04, 0.615, 2.04))


def build_roof():
    clear_parts()
    zinc = make_material("sloped_zinc_roof", (0.32, 0.36, 0.36), "metal", 0.82, 0.22)
    # Plano inclinado em uma agua, 2 m de largura por 2 m de queda com 0,55 m de desnivel.
    verts = [(-1, -1, 0), (1, -1, 0), (1, 1, 0.55), (-1, 1, 0.55),
             (-1, -1, -0.10), (1, -1, -0.10), (1, 1, 0.45), (-1, 1, 0.45)]
    faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2),
             (2, 6, 7, 3), (3, 7, 4, 0)]
    add_mesh("sloped_roof_panel", verts, faces, zinc)
    for x in (-0.75, -0.50, -0.25, 0, 0.25, 0.50, 0.75):
        add_beam("roof_fold_seam", (x, -1, 0.005), (x, 1, 0.555), 0.006, zinc, 6)
    export_module("sloped_roof_2m", (2, 0.65, 2))


def build_low_wall():
    clear_parts()
    plaster = make_material("low_wall_concrete", (0.57, 0.56, 0.51), "plaster")
    brick = make_material("low_wall_brick", (0.38, 0.24, 0.18), "brick")
    add_box("garden_wall_core", (0, 0, 0.40), (2, 0.18, 0.80), plaster)
    add_box("garden_wall_brick_base", (0, -0.10, 0.24), (2, 0.015, 0.36), brick)
    add_box("garden_wall_cap", (0, 0, 0.81), (2.04, 0.23, 0.06), plaster)
    export_module("low_wall_2m", (2.04, 0.84, 0.23))


def build_iron_fence():
    clear_parts()
    iron = make_material("residential_fence_iron", (0.17, 0.19, 0.18), "metal", 0.80, 0.35)
    for y in (-0.0675, 0.0675):
        for z in (0.15, 1.12):
            add_box("fence_rail", (0, y, z), (2, 0.025, 0.045), iron)
        for x in [i * 0.16 - 0.96 for i in range(13)]:
            add_box("fence_picket", (x, y, 0.59), (0.025, 0.025, 1.18), iron)
        for x in (-0.972, 0.972):
            add_cylinder("fence_post_cap", (x, 0, 1.16), 0.020, 0.04, iron, 8)
    export_module("iron_fence_2m", (2, 1.18, 0.16))


def build_sign_support():
    clear_parts()
    wall = make_material("sign_support_plaster", (0.59, 0.57, 0.50), "plaster")
    iron = make_material("sign_support_iron", (0.16, 0.19, 0.18), "metal", 0.81, 0.28)
    face = make_material("sign_changeable_face", (0.40, 0.42, 0.38), "wood")
    add_box("sign_support_backing", (0, 0.28, 1.5), (2, 0.18, 3), wall)
    add_box("sign_header", (0, -0.12, 2.43), (1.84, 0.12, 0.70), iron)
    add_box("sign_insert_face", (0, -0.185, 2.43), (1.68, 0.015, 0.52), face)
    for x in (-0.82, 0.82):
        add_box("sign_mount_bracket", (x, -0.18, 1.72), (0.06, 0.08, 1.25), iron)
    export_module("sign_support_2m", (2, 3, 0.59))


def build_sidewalk(name, corner=False):
    clear_parts()
    concrete = make_material("sidewalk_concrete", (0.53, 0.55, 0.53), "plaster", 0.90)
    seam = make_material("sidewalk_joint", (0.31, 0.34, 0.34), "metal", 0.94)
    add_box("sidewalk_slab", (0, 0, 0.09), (2, 2, 0.18), concrete)
    # Juntas de placas com 1 m, na face superior, mais um ralo e fissuras pintadas.
    for x in (-0.5, 0.5):
        add_box("sidewalk_joint_x", (x, 0, 0.181), (0.012, 2, 0.004), seam)
    for y in (-0.5, 0.5):
        add_box("sidewalk_joint_y", (0, y, 0.181), (2, 0.012, 0.004), seam)
    if corner:
        add_box("corner_curb_back", (0, 0.91, 0.20), (2, 0.18, 0.22), seam)
        add_box("corner_curb_right", (0.91, 0, 0.20), (0.18, 2, 0.22), seam)
        add_box("corner_ramp", (0.64, 0.64, 0.12), (0.72, 0.72, 0.06), concrete)
        export_module(name, (2, 0.31, 2))
    else:
        add_box("drain_frame", (-0.70, 0.55, 0.184), (0.32, 0.42, 0.008), seam)
        for i in range(5):
            add_box("drain_grate", (-0.82 + i * 0.06, 0.55, 0.19), (0.018, 0.34, 0.006), concrete)
        export_module(name, (2, 0.20, 2))


def build_curb():
    clear_parts()
    stone = make_material("curb_worn_concrete", (0.48, 0.50, 0.49), "plaster", 0.92)
    top = make_material("curb_edge_dirt", (0.34, 0.36, 0.35), "brick", 0.91)
    add_box("curb_body", (0, 0, 0.08), (2, 0.18, 0.16), stone)
    add_box("curb_top_edge", (0, 0, 0.157), (2, 0.185, 0.006), top)
    export_module("curb_2m", (2, 0.16, 0.185))


def build_street_pole():
    clear_parts()
    concrete = make_material("utility_pole_concrete", (0.53, 0.54, 0.51), "plaster", 0.90)
    iron = make_material("pole_hardware", (0.19, 0.22, 0.22), "metal", 0.82, 0.31)
    housing = make_material("lamp_housing", (0.28, 0.29, 0.27), "metal", 0.83, 0.22)
    bulb = make_material("lamp_diffuser", (0.67, 0.57, 0.37), "wood", 0.82)
    add_cylinder("tapered_concrete_pole", (0, 0, 2.58), 0.095, 5.16, concrete, 10)
    add_box("pole_base_collar", (0, 0, 0.28), (0.30, 0.30, 0.56), concrete)
    add_beam("lamp_arm", (0, 0, 4.64), (0.91, 0, 4.84), 0.035, iron, 8)
    add_box("street_lamp_body", (0.76, 0, 4.79), (0.42, 0.26, 0.16), housing)
    add_box("street_lamp_diffuser", (0.76, -0.005, 4.695), (0.31, 0.18, 0.035), bulb)
    for z in (4.20, 4.42):
        add_box("wire_hook_bracket", (-0.13, 0, z), (0.24, 0.055, 0.045), iron)
        add_circle_ring("wire_hook", -0.25, 0, z - 0.045, 0.055, 0.012, iron, 8)
    export_module("street_pole_lamp_hooks", (1.287, 5.16, 0.30))


def build_background_building(name, variant=0, lod=False):
    clear_parts()
    plaster = make_material("distant_building_plaster", (0.44, 0.49, 0.50), "plaster", 0.89)
    brick = make_material("distant_building_brick", (0.36, 0.26, 0.21), "brick", 0.90)
    iron = make_material("distant_window_iron", (0.15, 0.19, 0.20), "metal", 0.83, 0.16)
    roof = make_material("distant_roof_metal", (0.31, 0.35, 0.36), "metal", 0.87, 0.18)
    if variant == 0:
        w, d, h = 8.0, 6.0, 10.0
        base_h, setback_w, setback_h = 6.0, 5.4, 3.2
    else:
        w, d, h = 10.0, 7.0, 14.0
        base_h, setback_w, setback_h = 8.0, 6.6, 5.2
    add_box("distant_main_volume", (0, 0.15, base_h * 0.5), (w, d, base_h), brick if variant else plaster)
    add_box("distant_upper_setback", (0.35, -0.15, base_h + setback_h * 0.5),
            (setback_w, d * 0.76, setback_h), plaster)
    # Parapet, roof access block, and rooftop water tanks establish a true building silhouette.
    add_box("distant_roof_slab", (0.35, -0.15, h - 0.08), (setback_w + 0.20, d * 0.80, 0.16), roof)
    for x in (-setback_w * 0.5, setback_w * 0.5):
        add_box("distant_parapet_side", (0.35 + x, -0.15, h + 0.22), (0.12, d * 0.82, 0.44), plaster)
    add_box("roof_access_house", (1.0, 0.55, h + 0.54), (1.2, 1.0, 0.62), plaster)
    tank_mat = make_material("distant_tank_bluegray", (0.28, 0.37, 0.40), "metal", 0.88, 0.06)
    add_cylinder("rooftop_water_tank", (-1.3, 0.55, h + 0.775), 0.52, 1.05, tank_mat, 10)
    if not lod:
        levels = 2 if variant == 0 else 3
        for level in range(levels):
            z = 1.65 + level * 2.55
            for x in (-w * 0.30, 0, w * 0.30):
                front_y = 0.15 - d * 0.5
                add_box("distant_window_recess", (x, front_y + 0.02, z),
                        (0.90, 0.035, 1.28), iron)
                add_box("distant_window_glass", (x, front_y + 0.04, z),
                        (0.72, 0.015, 1.06), plaster)
                add_box("distant_sill", (x, front_y + 0.045, z - 0.68),
                        (1.02, 0.07, 0.08), plaster)
            for x in (-setback_w * 0.30 + 0.35, 0.35, setback_w * 0.30 + 0.35):
                setback_front_y = -0.15 - d * 0.76 * 0.5
                add_box("setback_window", (x, setback_front_y + 0.018, base_h + z * 0.24),
                        (0.74, 0.03, 1.1), iron)
        for z in (base_h * 0.5, base_h - 0.06):
            add_box("storefront_band", (0, 0.15 - d * 0.5 + 0.025, z), (w - 0.35, 0.05, 0.12), plaster)
    expected = (w, h + 1.3, d)
    if lod:
        # A simplified silhouette keeps the setback and the rooftop water tank.
        clear_parts()
        add_box("distant_lod_base", (0, 0.15, base_h * 0.5), (w, d, base_h), brick if variant else plaster)
        add_box("distant_lod_top", (0.35, -0.15, base_h + setback_h * 0.5),
                (setback_w, d * 0.76, setback_h), plaster)
        add_box("distant_lod_roof_slab", (0.35, -0.15, h - 0.08), (setback_w + 0.2, d * 0.8, 0.16), roof)
        add_box("distant_lod_access", (1.0, 0.55, h + 0.54), (1.2, 1.0, 0.62), plaster)
        add_cylinder("distant_lod_tank", (-1.3, 0.55, h + 0.775), 0.52, 1.05, tank_mat, 8)
        expected = (w, h + 1.3, d)
        export_module(name + "_lod1", expected, save_preview=False)
    else:
        export_module(name, expected)


def build_all():
    IMAGE["plaster"] = smooth_noise_image("plaster_wet_wear_128x192", (0.64, 0.62, 0.55), 100, "plaster")
    IMAGE["brick"] = smooth_noise_image("brick_mortar_wear_128x192", (0.44, 0.30, 0.23), 200, "brick")
    IMAGE["metal"] = smooth_noise_image("zinc_steel_wear_128x192", (0.49, 0.51, 0.49), 300, "metal")
    IMAGE["wood"] = smooth_noise_image("painted_wood_wear_128x192", (0.47, 0.39, 0.29), 400, "wood")
    build_wall_plaster()
    build_wall_window()
    build_wall_storefront()
    build_wall_door()
    build_wall_corner()
    build_wall_narrow()
    build_shutter("roller_shutter_closed_2x3", False)
    build_shutter("roller_shutter_half_open_2x3", True)
    build_awning()
    build_marquee()
    build_parapet()
    build_parapet_corner()
    build_roof()
    build_low_wall()
    build_iron_fence()
    build_sign_support()
    build_sidewalk("sidewalk_block_2x2", False)
    build_sidewalk("sidewalk_corner_2x2", True)
    build_curb()
    build_street_pole()
    build_background_building("background_building_01", 0, False)
    build_background_building("background_building_01", 0, True)
    build_background_building("background_building_02", 1, False)
    build_background_building("background_building_02", 1, True)
    checker_density_test()
    render_preview()


def checker_density_test():
    """Confere a face frontal 2 x 3 m contra uma grade quadriculada de 64 px."""
    test = bpy.data.images.new("debug_checker_64px_per_metre", width=TEX_W, height=TEX_H, alpha=True)
    pixels = []
    for y in range(TEX_H):
        for x in range(TEX_W):
            v = 0.82 if ((x // 64) + (y // 64)) % 2 else 0.52
            pixels.extend((v, v, v, 1.0))
    test.pixels = pixels
    test.filepath_raw = "/tmp/modular_kit_checker_64px_per_m.png"
    test.file_format = "PNG"
    test.save()
    IMAGE["checker"] = test
    check_mat = make_material("temporary_checker_test", (1.0, 1.0, 1.0), "checker", 0.9)
    obj = add_box("temporary_checker_wall_2x3", (0, 0, 1.5), (2.0, 0.18, 3.0), check_mat)
    face = max((p for p in obj.data.polygons if abs(p.normal.y) > 0.99), key=lambda p: len(p.loop_indices))
    uvs = [obj.data.uv_layers.active.data[li].uv for li in face.loop_indices]
    u_span = max(v.x for v in uvs) - min(v.x for v in uvs)
    v_span = max(v.y for v in uvs) - min(v.y for v in uvs)
    width_px = u_span * TEX_W
    height_px = v_span * TEX_H
    density_x, density_z = width_px / 2.0, height_px / 3.0
    if abs(width_px - 128) > 0.01 or abs(height_px - 192) > 0.01:
        raise RuntimeError("Texel density check failed for the 2 x 3 m wall")
    bpy.data.objects.remove(obj, do_unlink=True)
    PARTS.remove(obj)
    print("TEXEL_CHECK checker UV face:", round(width_px, 2), "x", round(height_px, 2),
          "px, density", round(density_x, 2), "x", round(density_z, 2), "px/m")


def render_preview():
    clear_parts()
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 24
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1500
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(PREVIEW_PATH)
    scene.render.film_transparent = False
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.025, 0.038, 0.060, 1)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.50
    ground = make_material("preview_ground", (0.24, 0.27, 0.29), "plaster", 0.94)
    label_mat = make_material("preview_label", (0.66, 0.66, 0.60), "plaster", 0.92)
    x_spacing, y_spacing = 4.4, 4.3
    for i, (name, mesh, mats) in enumerate(PREVIEW):
        row, col = divmod(i, 5)
        x = (col - 2) * x_spacing
        y = (1.5 - row) * y_spacing
        obj = bpy.data.objects.new(name + "_preview", mesh.copy())
        scene.collection.objects.link(obj)
        # Copy of an exported mesh retains its material slots and UV map.
        obj.location = (x, y, 0.0)
        local_dims = [max(v.co[i] for v in mesh.vertices) - min(v.co[i] for v in mesh.vertices)
                      for i in range(3)]
        obj.scale = (min(1.0, 2.45 / max(local_dims)),) * 3
        ground_dims = (3.2, 3.2, 0.08)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, -0.045))
        tile = bpy.context.object
        tile.name = "preview_only_tile"
        tile.dimensions = ground_dims
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        tile.data.materials.append(ground)
        bpy.ops.object.text_add(location=(x, y - 1.35, 0.005))
        label = bpy.context.object
        label.name = "preview_only_label"
        label.data.body = name.upper().replace("_", " ")
        label.data.size = 0.20
        label.data.align_x = "CENTER"
        label.data.materials.append(label_mat)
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
    camera.rotation_euler = (Vector((0, 0, 4)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 33.0
    scene.camera = camera
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", PREVIEW_PATH)


if __name__ == "__main__":
    build_all()

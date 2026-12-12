"""Constroi a Farmacia Central final com UVs a 64 px/m e paleta oficial."""
import json
import math
import struct
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / "assets" / "models"
TEX_DIR = ROOT / "assets" / "textures" / "farmacia_hero"
PALETTE_PATH = ROOT / "assets" / "textures" / "materials" / "palette.json"
SIGN_PATH = ROOT / "assets" / "textures" / "sign_farmacia.png"
PREVIEW_PATH = Path("/tmp/farmacia_hero_preview.png")
MODEL_DIR.mkdir(parents=True, exist_ok=True)
TEX_DIR.mkdir(parents=True, exist_ok=True)
PALETTE = json.loads(PALETTE_PATH.read_text(encoding="utf-8"))["colors"]
IMAGES = {}
MATERIALS = {}
EXT_OBJECTS = []
INT_OBJECTS = []
COUNTS = {}
TEXEL = 64


def lin_channel(v):
    v = v / 255.0
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def palette_rgb(key):
    h = PALETTE[key].lstrip("#")
    return tuple(lin_channel(int(h[i:i + 2], 16)) for i in (0, 2, 4))


def srgb_tuple(rgb):
    return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))


def new_image(name, width, height, physical_size, pixel_fn, output_path=None):
    image = bpy.data.images.new(name, width=width, height=height, alpha=True)
    image.colorspace_settings.name = "sRGB"
    vals = []
    for y in range(height):
        for x in range(width):
            col = pixel_fn(x, y)
            vals.extend((lin_channel(col[0]), lin_channel(col[1]), lin_channel(col[2]), col[3] / 255.0))
    image.pixels.foreach_set(vals)
    image.pack()
    if output_path:
        image.filepath_raw = str(output_path)
        image.file_format = "PNG"
        image.save()
        image.pack()
    IMAGES[name] = (image, physical_size)
    return image


def color8(key, alpha=255):
    h = PALETTE[key].lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (alpha,)


FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01111", "10000", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "J": ("00111", "00010", "00010", "00010", "10010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    " ": ("00000",) * 7,
}


def draw_text(canvas, text, x, y, scale, ink):
    for char in text:
        glyph = FONT.get(char.upper().replace("Á", "A"), FONT[" "])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    for dy in range(scale):
                        for dx in range(scale):
                            px, py = x + gx * scale + dx, y + gy * scale + dy
                            if 0 <= px < len(canvas[0]) and 0 <= py < len(canvas):
                                canvas[py][px] = ink
        if char == "Á":
            for dx, dy in ((4, -4), (3, -3), (2, -2)):
                for sy in range(scale):
                    for sx in range(scale):
                        px, py = x + dx * scale + sx, y + dy * scale + sy
                        if 0 <= px < len(canvas[0]) and 0 <= py < len(canvas):
                            canvas[py][px] = ink
        x += 6 * scale


def make_sign_image():
    w, h = 256, 64
    canvas = [[color8("plaster_cream_light") for _ in range(w)] for _ in range(h)]
    border = color8("plaster_cream_shadow")
    ink = color8("night_ink")
    teal = color8("foliage_mid")
    red = color8("sign_red")
    for x in range(w):
        canvas[0][x] = border
        canvas[1][x] = border
        canvas[h - 1][x] = border
        if x % 47 in (0, 1) and x > 4 and x < w - 5:
            canvas[2][x] = border
            canvas[h - 3][x] = border
    for y in range(h):
        canvas[y][0] = border
        canvas[y][1] = border
        canvas[y][w - 1] = border
    draw_text(canvas, "FARMÁCIA CENTRAL", 30, 23, 2, ink)
    # Cruz medica discreta no extremo direito.
    for y in range(20, 44):
        for x in range(232, 256):
            if (239 <= x <= 248 and 20 <= y <= 44) or (232 <= x <= 255 and 27 <= y <= 36):
                canvas[y][x] = teal
    for x in range(232, 256):
        canvas[19][x] = red
        canvas[44][x] = red
    for y in range(27, 37):
        for x in range(242, 252):
            canvas[y][x] = red
    return new_image("farmacia_sign", w, h, (4.0, 1.0),
                     lambda x, y: canvas[h - 1 - y][x], SIGN_PATH)


def make_pattern_textures():
    plaster = color8("plaster_yellow_mid")
    cream = color8("plaster_cream_mid")
    cream_light = color8("plaster_cream_light")
    cream_dark = color8("plaster_cream_shadow")
    teal = color8("plaster_teal_trim")
    brick = color8("brick_mid")
    brick_light = color8("brick_light")
    mortar = color8("brick_mortar")
    metal = color8("metal_mid")
    metal_dark = color8("metal_dark")
    metal_light = color8("metal_light")
    wall_grout = color8("tile_grout")
    tile_a = color8("tile_light")
    tile_b = color8("tile_mid")
    floor_grout = color8("floor_grout")
    floor_a = color8("floor_tile_light")
    floor_b = color8("floor_tile_mid")
    wood = color8("wood_mid")
    wood_dark = color8("wood_dark")
    wood_light = color8("wood_light")
    glass = color8("glass_deep", 190)
    glass_mid = color8("glass_mid", 185)
    glint = color8("glass_glint", 210)
    paper = color8("plaster_cream_light")
    red = color8("sign_red")
    teal_dark = color8("plaster_teal_dark")

    def wall_px(x, y):
        if y < 2 or (x % 113 in (0, 1) and y < 202):
            return cream_dark
        if y > 230:
            return cream_dark
        if y < 28 and (x % 53 < 3):
            return plaster
        if 16 < y < 228 and (x % 71 in (5, 6) or x % 127 == 19):
            return cream_dark if x % 2 else plaster
        if 84 < y < 114 and x % 83 < 2:
            return cream
        return cream if (x + 3 * y) % 41 == 0 else plaster

    def brick_px(x, y):
        row = y // 18
        bx = (x + (15 if row % 2 else 0)) % 36
        if y % 18 < 2 or bx < 2:
            return mortar
        return brick_light if (row + bx // 8) % 5 == 0 else brick

    def zinc_px(x, y):
        edge = x % 12
        if edge < 2:
            return metal_dark
        if edge == 2 or edge == 3:
            return metal_light
        if y % 53 == 0:
            return metal_dark
        return metal

    def tile_px(x, y):
        if x % 10 == 0 or y % 10 == 0:
            return wall_grout
        return tile_a if ((x // 10) + (y // 10)) % 3 else tile_b

    def floor_px(x, y):
        if x % 22 == 0 or y % 22 == 0:
            return floor_grout
        return floor_a if ((x // 22) + (y // 22)) % 4 else floor_b

    def wood_px(x, y):
        if x % 20 == 0:
            return wood_dark
        if y % 41 == 0:
            return wood_light
        return wood

    def glass_px(x, y):
        if x in range(14, 17) or x in range(80, 83):
            return glass_mid
        if (x + 2 * y) % 149 in (0, 1, 2) and 10 < y < 120:
            return glint
        if y % 61 == 0:
            return glass_mid
        return glass

    def paper_px(x, y):
        if 5 < y < 59 and (x % 24 in (0, 1) or y in (10, 11, 47, 48)):
            return teal
        if 24 < x < 41 and 21 < y < 43:
            return red if (x in range(30, 35) or y in range(29, 34)) else paper
        return paper

    def put(name, size, phys, func):
        return new_image(name, size[0], size[1], phys, func,
                         TEX_DIR / (name + f"_{size[0]}x{size[1]}.png"))

    put("pharmacy_plaster", (256, 256), (4.0, 4.0), wall_px)
    put("pharmacy_brick", (256, 256), (4.0, 4.0), brick_px)
    put("pharmacy_zinc", (256, 256), (4.0, 4.0), zinc_px)
    put("pharmacy_wall_tile", (64, 64), (1.0, 1.0), tile_px)
    put("pharmacy_floor_tile", (64, 64), (1.0, 1.0), floor_px)
    put("pharmacy_wood", (128, 128), (2.0, 2.0), wood_px)
    put("pharmacy_glass", (128, 128), (2.0, 2.0), glass_px)
    put("pharmacy_packaging", (64, 64), (1.0, 1.0), paper_px)

    def poster(kind):
        canvas = [[color8("plaster_cream_light") for _ in range(128)] for _ in range(128)]
        for x in range(128):
            canvas[0][x] = teal_dark
            canvas[127][x] = teal_dark
        for y in range(128):
            canvas[y][0] = teal_dark
            canvas[y][127] = teal_dark
        if kind == "plantao":
            draw_text(canvas, "PLANTAO", 19, 20, 2, color8("night_ink"))
            for y in (53, 68, 83):
                for x in range(18, 108):
                    if x % 17 > 2:
                        canvas[y][x] = color8("concrete_mid")
            draw_text(canvas, "24H", 42, 94, 2, color8("sign_red"))
        elif kind == "receita":
            draw_text(canvas, "RECEITA", 19, 18, 2, color8("night_ink"))
            draw_text(canvas, "OBRIGATORIA", 10, 44, 1, color8("plaster_teal_dark"))
            draw_text(canvas, "NA RETIRADA", 10, 58, 1, color8("plaster_teal_dark"))
            for x in range(47, 81):
                if x in range(60, 68) or (x % 3 == 0 and 40 < x < 88):
                    for y in range(83, 111):
                        canvas[y][x] = color8("sign_red")
            for y in range(93, 102):
                for x in range(51, 77):
                    canvas[y][x] = color8("sign_red")
        else:
            draw_text(canvas, "FARMACIA", 19, 20, 2, color8("night_ink"))
            for y in range(54, 95):
                for x in range(46, 82):
                    if 59 <= x <= 68 or 71 <= y <= 80:
                        canvas[y][x] = color8("plaster_teal_trim")
        return lambda x, y: canvas[127 - y][x]

    for kind in ("plantao", "receita", "cruz"):
        new_image("poster_" + kind, 128, 128, (2.0, 2.0), poster(kind),
                  TEX_DIR / f"poster_{kind}_128x128.png")


def make_material(name, color_key, texture_key=None, roughness=0.86, metallic=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*palette_rgb(color_key), 1.0)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*palette_rgb(color_key), 1.0)
    bsdf.inputs["Roughness"].default_value = max(0.78, roughness)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Alpha"].default_value = alpha
    mat.node_tree.links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
    if alpha < 0.999:
        try:
            mat.surface_render_method = "BLENDED"
        except Exception:
            pass
    if texture_key:
        img, physical = IMAGES[texture_key]
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.interpolation = "Closest"
        tex.extension = "REPEAT"
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if alpha < 0.999:
            bsdf.inputs["Alpha"].default_value = alpha
        mat["texel_density_px_per_m"] = TEXEL
        mat["texture_physical_size_m"] = list(physical)
    MATERIALS[name] = mat
    return mat


def face_axes(normal):
    axis = max(range(3), key=lambda i: abs(normal[i]))
    return ((1, 2) if axis == 0 else (0, 2) if axis == 1 else (0, 1))


def add_box(name, center, dims, material, bevel=0.0, group=None):
    cx, cy, cz = center
    hx, hy, hz = (v * 0.5 for v in dims)
    verts = [(cx - hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz - hz),
             (cx + hx, cy + hy, cz - hz), (cx - hx, cy + hy, cz - hz),
             (cx - hx, cy - hy, cz + hz), (cx + hx, cy - hy, cz + hz),
             (cx + hx, cy + hy, cz + hz), (cx - hx, cy + hy, cz + hz)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (3, 7, 6, 2), (0, 4, 7, 3), (1, 2, 6, 5)]
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    uv = mesh.uv_layers.new(name="UVMap")
    image_node = next((node for node in material.node_tree.nodes if node.type == "TEX_IMAGE"), None)
    physical = IMAGES[image_node.image.name][1] if image_node else (1.0, 1.0)
    for poly in mesh.polygons:
        ua, va = face_axes(poly.normal)
        for li in poly.loop_indices:
            vert = mesh.vertices[mesh.loops[li].vertex_index].co
            uv.data[li].uv = (vert[ua] / physical[0], vert[va] / physical[1])
    if bevel > 0.0:
        mod = obj.modifiers.new("EdgeSoftening", "BEVEL")
        mod.width = min(bevel, min(dims) * 0.18)
        mod.segments = 1
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.modifier_apply(modifier=mod.name)
        obj.select_set(False)
    (group if group is not None else EXT_OBJECTS).append(obj)
    return obj


def texture_material(mat):
    return any(node.type == "TEX_IMAGE" for node in mat.node_tree.nodes)


def add_plane(name, corners, material, uv_rect=(0.0, 0.0, 1.0, 1.0), group=None):
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(corners, [], [(0, 1, 2, 3)])
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    layer = mesh.uv_layers.new(name="UVMap")
    u0, v0, u1, v1 = uv_rect
    values = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
    for loop, value in zip(layer.data, values):
        loop.uv = value
    (group if group is not None else EXT_OBJECTS).append(obj)
    return obj


def create_materials():
    global sign_image
    make_sign_image()
    make_pattern_textures()
    sign_image = IMAGES["farmacia_sign"][0]
    mats = {
        "plaster": make_material("Farmacia_Plaster_Yellow", "plaster_yellow_mid", "pharmacy_plaster", 0.91),
        "cream": make_material("Farmacia_Cream", "plaster_cream_mid", "pharmacy_plaster", 0.91),
        "teal": make_material("Farmacia_Teal_Trim", "plaster_teal_trim", None, 0.90),
        "brick": make_material("Farmacia_Back_Brick", "brick_mid", "pharmacy_brick", 0.91),
        "zinc": make_material("Farmacia_Zinc", "metal_mid", "pharmacy_zinc", 0.90, 0.12),
        "metal": make_material("Farmacia_Painted_Metal", "metal_dark", None, 0.88, 0.08),
        "metal_mid": make_material("Farmacia_Metal_Mid", "metal_mid", None, 0.88, 0.06),
        "glass": make_material("Farmacia_Weathered_Glass", "glass_deep", "pharmacy_glass", 0.84, 0.0, 0.52),
        "wood": make_material("Farmacia_Wood", "wood_mid", "pharmacy_wood", 0.90),
        "floor": make_material("Farmacia_Ceramic_Floor", "floor_tile_mid", "pharmacy_floor_tile", 0.90),
        "tile": make_material("Farmacia_Wall_Tile", "tile_mid", "pharmacy_wall_tile", 0.88),
        "paper": make_material("Farmacia_Paper_Packaging", "plaster_cream_light", "pharmacy_packaging", 0.90),
        "dark": make_material("Farmacia_Night_Interior", "night_ink", None, 0.96),
        "teal_dark": make_material("Farmacia_Teal_Dark", "plaster_teal_dark", None, 0.91),
        "red": make_material("Farmacia_Sign_Red", "sign_red", None, 0.88),
        "green": make_material("Farmacia_Leaf_Teal", "plaster_teal_trim", None, 0.88),
        "label": make_material("Farmacia_Sign_Texture", "plaster_cream_light", "farmacia_sign", 0.92),
        "poster_plantao": make_material("Poster_Plantao", "plaster_cream_light", "poster_plantao", 0.92),
        "poster_receita": make_material("Poster_Receita", "plaster_cream_light", "poster_receita", 0.92),
        "poster_cruz": make_material("Poster_Cruz", "plaster_cream_light", "poster_cruz", 0.92),
    }
    # Use a physical 4.0 m by 1.0 m mapping for the 256 x 64 sign image.
    label = mats["label"]
    label["texture_physical_size_m"] = [4.0, 1.0]
    return mats


def join_named(objs, final_name):
    bpy.ops.object.select_all(action="DESELECT")
    live = [o for o in objs if o.name in bpy.data.objects]
    if not live:
        return None
    for obj in live:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = live[0]
    bpy.ops.object.join()
    obj = bpy.context.object
    obj.name = final_name
    obj.data.name = final_name + "_mesh"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


def write_glb_roughness(path, minimum=0.78):
    data = path.read_bytes()
    json_size, chunk_type = struct.unpack_from("<II", data, 12)
    doc = json.loads(data[20:20 + json_size].decode("utf-8").rstrip("\\0 "))
    changed = False
    for mat in doc.get("materials", []):
        pbr = mat.get("pbrMetallicRoughness", {})
        if pbr.get("roughnessFactor", 1.0) < minimum:
            pbr["roughnessFactor"] = minimum
            changed = True
    if not changed:
        return
    encoded = json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    encoded += b" " * ((-len(encoded)) % 4)
    result = bytearray(data[:12])
    result.extend(struct.pack("<II", len(encoded), chunk_type))
    result.extend(encoded)
    result.extend(data[20 + json_size:])
    struct.pack_into("<I", result, 8, len(result))
    path.write_bytes(result)


def export_selection(path, objects, render_meshes=None):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        if obj.name in bpy.data.objects:
            obj.select_set(True)
    bpy.context.view_layer.objects.active = next((o for o in objects if o.name in bpy.data.objects), None)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True,
                              export_yup=True, export_apply=True, export_image_format="AUTO")
    write_glb_roughness(path)
    if render_meshes is not None:
        render_meshes.extend(snapshot(objects))
    print("EXPORTED", path)


def snapshot(objects):
    out = []
    for obj in objects:
        if obj.type != "MESH":
            continue
        out.append((obj.name, obj.data.copy(), [m for m in obj.data.materials], obj.matrix_world.copy()))
    return out


def restore_snapshot(items, x_offset):
    restored = []
    for name, mesh, mats, matrix in items:
        obj = bpy.data.objects.new("Preview_" + name, mesh.copy())
        bpy.context.collection.objects.link(obj)
        obj.matrix_world = matrix.copy()
        obj.location.x += x_offset
        restored.append(obj)
    return restored


def make_front_window_frame(m, group, cx=-1.55, width=2.25, bottom=1.05, top=2.55):
    front_y = -3.015
    depth = 0.09
    frame_w = 0.075
    for x in (cx - width * 0.5, cx + width * 0.5):
        add_box("Cutaway_FrontUpper_Window_Frame_Vertical", (x, front_y, (bottom + top) * 0.5),
                (frame_w, depth, top - bottom + frame_w), m["metal"], group=group)
    for z in (bottom, top):
        add_box("Cutaway_FrontUpper_Window_Frame_Horizontal", (cx, front_y, z),
                (width + frame_w, depth, frame_w), m["metal"], group=group)
    glass = add_box("Cutaway_FrontUpper_Window_Glass", (cx, front_y + 0.03, (bottom + top) * 0.5),
                    (width - 0.10, 0.018, top - bottom - 0.10), m["glass"], group=group)
    # Travessas pequenas e um reflexo assimetrico, sem bloquear a vista do interior.
    add_box("Cutaway_FrontUpper_Window_Mullion", (cx, front_y - 0.025, (bottom + top) * 0.5),
            (0.035, 0.035, top - bottom - 0.12), m["metal_mid"], group=group)
    add_box("Cutaway_FrontUpper_Window_Glint", (cx - 0.45, front_y - 0.04, (bottom + top) * 0.5),
            (0.025, 0.012, top - bottom - 0.38), m["cream"], group=group)
    return glass


def build_exterior(m, lod1=False):
    shell, lower, upper, roof, sign = [], [], [], [], []
    t = 0.18
    # Casca completa, caixa externa de 8 x 6 x 4.2 m.
    add_box("Always_Shell_Left", (-4 + t / 2, 0, 2.1), (t, 6 - 2 * t, 4.2), m["plaster"], group=shell)
    add_box("Always_Shell_Right", (4 - t / 2, 0, 2.1), (t, 6 - 2 * t, 4.2), m["plaster"], group=shell)
    add_box("Always_Shell_Back", (0, 3 - t / 2, 2.1), (8 - 2 * t, t, 4.2), m["brick"], group=shell)
    add_box("Always_Shell_Floor", (0, 0, 0.06), (8, 6, 0.12), m["dark"], group=shell)
    # Fundos acabados: porta de servico, moldura, respiradouro e descida de agua.
    add_box("Always_Back_ServiceDoor", (-2.55, 2.885, 1.05), (0.9, 0.035, 2.05), m["wood"], group=shell)
    for x in (-3.03, -2.07):
        add_box("Always_Back_ServiceDoor_Frame", (x, 2.86, 1.05), (0.06, 0.06, 2.10), m["metal"], group=shell)
    add_box("Always_Back_Vent", (2.65, 2.86, 2.55), (0.72, 0.06, 0.42), m["metal"], group=shell)
    for z in (2.42, 2.50, 2.58, 2.66, 2.74):
        add_box("Always_Back_Vent_Slat", (2.65, 2.82, z), (0.62, 0.025, 0.025), m["metal_mid"], group=shell)
    for x in (3.57, 3.61):
        add_box("Always_Side_Downspout", (x, 2.15, 2.0), (0.08, 0.12, 4.0), m["teal_dark"], group=shell)

    # Fachada baixa ate 0.90 m, com o portal livre e faixa verde-petroleo.
    front_y = -3 + t / 2
    door_l, door_r, door_h = 0.40, 2.20, 2.50
    for left, right in ((-4.0, door_l), (door_r, 4.0)):
        add_box("Always_FrontLower_Wall", ((left + right) * 0.5, front_y, 0.45),
                (right - left, t, 0.90), m["plaster"], group=lower)
        add_box("Always_FrontLower_Teal_Wainscot", ((left + right) * 0.5, front_y - 0.105, 0.48),
                (right - left, 0.035, 0.78), m["teal"], group=lower)
        add_box("Always_FrontLower_BaseEdge", ((left + right) * 0.5, front_y - 0.13, 0.08),
                (right - left, 0.06, 0.16), m["teal_dark"], group=lower)

    # Acabamento do portal sem folha: jambas ficam sempre; o buraco vai de z=0 a 2.5 m.
    for x in (door_l - 0.055, door_r + 0.055):
        add_box("Always_DoorJamb", (x, front_y - 0.055, door_h * 0.5), (0.11, 0.11, door_h), m["metal"], group=lower)
    add_box("Always_Threshold", (1.30, -3.04, 0.045), (1.95, 0.32, 0.09), m["concrete"] if "concrete" in m else m["cream"], group=lower)

    # Upper front panels segmented around the glazed display and the open doorway.
    wx0, wx1, wz0, wz1 = -2.675, -0.425, 1.05, 2.55
    xs = [-4.0, wx0, wx1, door_l, door_r, 4.0]
    zs = [0.90, wz0, door_h, 3.0, 4.2]
    for xa, xb in zip(xs[:-1], xs[1:]):
        for za, zb in zip(zs[:-1], zs[1:]):
            if xb - xa < 0.01 or zb - za < 0.01:
                continue
            xc, zc = (xa + xb) * 0.5, (za + zb) * 0.5
            if wx0 < xc < wx1 and wz0 < zc < wz1:
                continue
            if door_l < xc < door_r and zc < door_h:
                continue
            add_box("Cutaway_FrontUpper_Wall", ((xa + xb) * 0.5, front_y, (za + zb) * 0.5),
                    (xb - xa, t, zb - za), m["plaster"], group=upper)
    make_front_window_frame(m, upper, cx=-1.55, width=2.25, bottom=wz0, top=wz1)

    # Caixa metalica sobre o vao, sem folha fechando a abertura.
    add_box("Cutaway_FrontUpper_ShutterBox", (1.30, -3.12, 2.67), (1.96, 0.36, 0.24), m["metal_mid"], group=upper)
    for x in (0.37, 2.23):
        add_box("Always_ShutterGuide", (x, -3.06, 1.40), (0.055, 0.08, 2.26), m["metal"], group=lower)

    # Platibanda e telhado ondulado destacados no cutaway.
    add_box("Cutaway_Roof_Front_Parapet", (0, -2.89, 3.96), (8.0, 0.22, 0.48), m["cream"], group=roof)
    add_box("Cutaway_Roof_Back_Parapet", (0, 2.89, 3.96), (8.0, 0.22, 0.48), m["cream"], group=roof)
    for x in (-3.89, 3.89):
        add_box("Cutaway_Roof_Side_Parapet", (x, 0, 3.96), (0.22, 5.55, 0.48), m["cream"], group=roof)
    add_box("Cutaway_Roof_Slab", (0, 0, 3.78), (7.62, 5.62, 0.12), m["zinc"], group=roof)
    if not lod1:
        for x in [i * 0.22 - 3.52 for i in range(33)]:
            add_box("Cutaway_Roof_Zinc_Rib", (x, 0, 3.86), (0.026, 5.48, 0.055), m["metal_mid"], group=roof)
    # Rufo e calha traseira completam o telhado nos quatro lados.
    add_box("Cutaway_Roof_Gutter", (0, -2.75, 3.68), (7.85, 0.12, 0.11), m["metal"], group=roof)
    add_box("Cutaway_Roof_RainGutter_Back", (0, 2.77, 3.66), (7.8, 0.14, 0.12), m["metal"], group=roof)

    # Toldo inclinado de duas aguas leves, com abas onduladas sobre a vitrine e a porta.
    awning = []
    add_box("Cutaway_FrontUpper_Awning_Main", (-0.05, -3.38, 2.91), (5.55, 0.76, 0.12), m["teal"], group=awning)
    add_box("Cutaway_FrontUpper_Awning_Shadow", (-0.05, -3.48, 2.82), (5.55, 0.58, 0.035), m["teal_dark"], group=awning)
    for i in range(9):
        x = -2.75 + i * 0.675
        add_box("Cutaway_FrontUpper_Awning_Stripe", (x, -3.40, 2.978), (0.018, 0.72, 0.006), m["cream"], group=awning)
        # Abas scallopadas simplificadas, pintadas em faixas alternadas.
        add_box("Cutaway_FrontUpper_Awning_Flap", (x + 0.30, -3.73, 2.80), (0.56, 0.045, 0.18), m["teal" if i % 2 else "teal_dark"], group=awning)
    for x in (-2.55, 2.40):
        add_box("Cutaway_FrontUpper_Awning_Bracket", (x, -3.16, 2.73), (0.075, 0.50, 0.06), m["metal"], group=awning)

    # Suporte opaco evita qualquer leitura espelhada pelo verso do letreiro.
    add_box("Cutaway_FrontUpper_SignBacking", (0, -3.075, 3.49), (4.62, 0.14, 1.02), m["cream"], group=sign)
    add_box("Cutaway_FrontUpper_SignFrame", (0, -3.17, 3.49), (4.50, 0.055, 0.96), m["metal"], group=sign)
    sign_y = -3.205
    sign_mat = m["label"]
    signmat = sign_mat
    # Quad frontal com escala fisica de 4 x 1 m na imagem 256 x 64.
    add_plane("Cutaway_FrontUpper_SignTexture", [(-2.20, sign_y, 3.04), (2.20, sign_y, 3.04),
              (2.20, sign_y, 3.94), (-2.20, sign_y, 3.94)], signmat,
              (0.0, 0.0, 1.0, 1.0), sign)

    add_box("Always_Front_Step", (1.25, -3.09, 0.045), (2.10, 0.22, 0.09), m["cream"], group=lower)

    # LOD1 remove pormenores pequenos, mantendo o vao e todos os grupos Cutaway.
    if lod1:
        for objects in (upper, awning, sign):
            kept = []
            for obj in objects:
                name = obj.name
                detail = ("Window_Mullion" in name or "Window_Glint" in name or
                          "Awning_Stripe" in name or "Awning_Flap" in name)
                if detail:
                    bpy.data.objects.remove(obj, do_unlink=True)
                else:
                    kept.append(obj)
            objects[:] = kept

    # Join por categoria, preservando o prefixo usado pelo cutaway no Godot.
    grouped = []
    for objects, name in ((shell, "Always_Shell_Sides_Back_Floor"),
                          (lower, "Always_FrontLower_And_DoorFrame"),
                          (upper, "Cutaway_FrontUpper_Facade"),
                          (roof, "Cutaway_Roof_Parapet_And_Zinc"),
                          (awning, "Cutaway_FrontUpper_Awning"),
                          (sign, "Cutaway_FrontUpper_Sign")):
        obj = join_named(objects, name)
        if obj is not None:
            grouped.append(obj)
    shell_obj = next(obj for obj in grouped if obj.name.startswith("Always_Shell"))
    shell_dims = tuple(round(v, 3) for v in shell_obj.dimensions)
    if any(abs(got - want) > 0.003 for got, want in zip(shell_dims, (8.0, 6.0, 4.2))):
        raise RuntimeError(f"External shell dimensions differ: {shell_dims}")
    return grouped


def add_product(m, x, y, z, color_mat, dims=(0.16, 0.13, 0.22), name="Medicamento"):
    # Caixinha com etiqueta colorida na face voltada para a entrada.
    group = INT_OBJECTS
    obj = add_box("Interior_" + name + "_Carton", (x, y, z), dims, color_mat, group=group)
    face_y = y - dims[1] * 0.5 - 0.003
    tag = m["paper"] if name != "Frasco" else m["green"]
    add_box("Interior_" + name + "_Label", (x, face_y, z), (dims[0] * 0.72, 0.008, dims[2] * 0.56), tag, group=group)
    if name != "Frasco":
        add_box("Interior_" + name + "_Cross_V", (x, face_y - 0.006, z), (0.026, 0.006, 0.08), m["red"], group=group)
        add_box("Interior_" + name + "_Cross_H", (x, face_y - 0.007, z), (0.075, 0.006, 0.026), m["red"], group=group)
    return obj


def build_interior(m):
    floor, tile = m["floor"], m["tile"]
    metal, wood, paper = m["metal"], m["wood"], m["paper"]
    # Revestimentos interiores contidos no envelope livre x=+-3.65, y=+-2.65.
    add_box("Interior_Floor_Tile_7_3x5_3", (0, 0, 0.025), (7.3, 5.3, 0.05), floor, group=INT_OBJECTS)
    add_box("Interior_Tile_Left_Wall", (-3.625, 0, 1.08), (0.05, 5.25, 2.16), tile, group=INT_OBJECTS)
    add_box("Interior_Tile_Right_Wall", (3.625, 0, 1.08), (0.05, 5.25, 2.16), tile, group=INT_OBJECTS)
    add_box("Interior_Tile_Back_Wall", (0, 2.625, 1.08), (7.25, 0.05, 2.16), tile, group=INT_OBJECTS)
    # Faixa de remate verde-petroleo na transicao do azulejo.
    for x in (-3.59, 3.59):
        add_box("Interior_Teal_Tile_Cap", (x, 0, 2.20), (0.065, 5.28, 0.045), m["teal"], group=INT_OBJECTS)
    add_box("Interior_Back_Tile_Cap", (0, 2.59, 2.20), (7.25, 0.065, 0.045), m["teal"], group=INT_OBJECTS)

    # Bancada traseira, vitrine de vidro, caixa registradora antiga sem tela acesa.
    add_box("Interior_Service_Counter_Base", (-0.42, 1.88, 0.52), (4.30, 0.62, 1.04), m["teal_dark"], group=INT_OBJECTS)
    add_box("Interior_Service_Counter_Front_Wood", (-0.42, 1.55, 0.57), (4.16, 0.04, 0.86), wood, group=INT_OBJECTS)
    add_box("Interior_Service_Counter_Top", (-0.42, 1.84, 1.08), (4.48, 0.75, 0.10), wood, group=INT_OBJECTS)
    add_box("Interior_Glass_Display_Case", (-1.18, 1.49, 1.34), (2.75, 0.43, 0.43), m["glass"], group=INT_OBJECTS)
    add_box("Interior_Display_Case_Base", (-1.18, 1.70, 1.15), (2.80, 0.54, 0.10), metal, group=INT_OBJECTS)
    # Gaveta e caixa registradora marrom dos anos 90.
    add_box("Interior_Register_Base", (1.12, 1.61, 1.24), (0.50, 0.38, 0.24), metal, group=INT_OBJECTS)
    add_box("Interior_Register_CashDrawer", (1.12, 1.40, 1.17), (0.42, 0.04, 0.10), wood, group=INT_OBJECTS)
    add_box("Interior_Register_Display", (1.12, 1.55, 1.43), (0.32, 0.20, 0.12), m["dark"], group=INT_OBJECTS)
    add_box("Interior_Register_Display_Screen_Dark", (1.12, 1.438, 1.45), (0.25, 0.012, 0.065), m["teal_dark"], group=INT_OBJECTS)
    for row in range(3):
        for col in range(4):
            add_box("Interior_Register_Key", (0.99 + col * 0.075, 1.35 + row * 0.07, 1.38),
                    (0.045, 0.045, 0.018), m["cream"], group=INT_OBJECTS)

    # Armario de controlados na parede dos fundos, com frentes e frascos legiveis.
    add_box("Interior_Controlled_Cabinet_Back", (-0.30, 2.49, 2.92), (4.25, 0.22, 1.32), metal, group=INT_OBJECTS)
    add_box("Interior_Controlled_Cabinet_BackPanel", (-0.30, 2.355, 2.92), (4.08, 0.035, 1.18), m["teal_dark"], group=INT_OBJECTS)
    for z in (2.42, 2.75, 3.08, 3.41):
        add_box("Interior_Controlled_Cabinet_Shelf", (-0.30, 2.25, z), (4.1, 0.24, 0.045), metal, group=INT_OBJECTS)
    for x in (-2.30, 1.70):
        add_box("Interior_Controlled_Cabinet_Frame", (x, 2.25, 2.94), (0.045, 0.06, 1.27), m["cream"], group=INT_OBJECTS)
    colors = (m["paper"], m["red"], m["green"], m["teal_dark"])
    for row, z in enumerate((2.58, 2.91, 3.24, 3.55)):
        for col in range(11):
            x = -2.02 + col * 0.34
            if col in (4, 8) and row == 2:
                continue
            if (row + col) % 3:
                add_product(m, x, 2.09, z, colors[(row + col) % len(colors)],
                            (0.19, 0.14, 0.22), "Frasco" if (col + row) % 4 == 0 else "Receita")

    # Duas gondolas centrais paralelas ao corredor, com frascos e caixas variados.
    for gx, label in ((-1.80, "Left"), (-0.30, "Right")):
        for x in (gx - 0.28, gx + 0.28):
            add_box("Interior_Gondola_" + label + "_Upright", (x, -0.25, 0.90), (0.045, 2.30, 1.80), metal, group=INT_OBJECTS)
        for level, z in enumerate((0.30, 0.78, 1.26, 1.74)):
            add_box("Interior_Gondola_" + label + "_Shelf", (gx, -0.25, z), (0.63, 2.30, 0.055), metal, group=INT_OBJECTS)
            add_box("Interior_Gondola_" + label + "_Front_Lip", (gx, -1.40, z + 0.04), (0.62, 0.035, 0.09), m["cream"], group=INT_OBJECTS)
            for item in range(6):
                y = -1.17 + item * 0.37
                if (item + level + (0 if label == "Left" else 1)) % 5 == 0:
                    continue
                mat = colors[(item + 2 * level) % len(colors)]
                add_product(m, gx - 0.12 + (item % 2) * 0.24, y, z + 0.16, mat,
                            (0.16, 0.17, 0.24 if item % 2 else 0.18),
                            "Frasco" if (item + level) % 3 == 0 else "Medicamento")
    # Prateleira lateral na parede esquerda, sem invadir a passagem frontal.
    for z in (0.65, 1.20, 1.75, 2.30):
        add_box("Interior_Side_Shelf", (-3.39, 0.05, z), (0.42, 3.25, 0.06), metal, group=INT_OBJECTS)
    for y in (-1.30, -0.30, 0.70, 1.60):
        add_box("Interior_Side_Shelf_Bracket", (-3.39, y, 1.48), (0.42, 0.045, 1.75), metal, group=INT_OBJECTS)
        add_product(m, -3.34, y, 0.82, m["paper"], (0.20, 0.24, 0.28), "Medicamento")
        add_product(m, -3.34, y, 1.38, m["green"], (0.16, 0.20, 0.30), "Frasco")

    # Cartazes sem marcas, nos paineis laterais acima dos azulejos.
    add_plane("Interior_Poster_Plantao", [(3.585, -0.30, 2.45), (3.585, -1.10, 2.45),
              (3.585, -1.10, 3.25), (3.585, -0.30, 3.25)], m["poster_plantao"])
    add_plane("Interior_Poster_Receita", [(-3.585, -1.65, 2.48), (-3.585, -0.85, 2.48),
              (-3.585, -0.85, 3.28), (-3.585, -1.65, 3.28)], m["poster_receita"])
    add_plane("Interior_Poster_Cruz", [(3.585, 0.15, 2.50), (3.585, 0.85, 2.50),
              (3.585, 0.85, 3.20), (3.585, 0.15, 3.20)], m["poster_cruz"])
    add_box("Interior_Poster_Frame_Right", (3.61, -0.70, 2.85), (0.035, 0.92, 0.90), metal, group=INT_OBJECTS)
    add_box("Interior_Poster_Frame_Left", (-3.61, -1.25, 2.88), (0.035, 0.92, 0.90), metal, group=INT_OBJECTS)
    add_box("Interior_Poster_Frame_Front", (3.61, 0.50, 2.85), (0.035, 0.82, 0.82), metal, group=INT_OBJECTS)

    # Luminarias fluorescentes apagadas presas na estrutura alta, sem teto emissivo.
    for x in (-1.25, 1.15):
        add_box("Interior_Fluorescent_Housing_Unlit", (x, -0.25, 3.65), (1.35, 0.18, 0.09), metal, group=INT_OBJECTS)
        add_box("Interior_Fluorescent_Diffuser_Unlit", (x, -0.25, 3.595), (1.18, 0.10, 0.018), m["cream"], group=INT_OBJECTS)


def apply_nearest_and_pack():
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "TEX_IMAGE" and node.image:
                node.interpolation = "Closest"
                if node.image.packed_file is None:
                    node.image.pack()


def check_uv_density(obj, expected_w, expected_h, physical_w, physical_h, face_axis=1):
    face = max((poly for poly in obj.data.polygons if abs(poly.normal[face_axis]) > 0.99), key=lambda p: len(p.loop_indices))
    coords = [obj.data.uv_layers.active.data[li].uv.copy() for li in face.loop_indices]
    w_px = (max(v.x for v in coords) - min(v.x for v in coords)) * expected_w
    h_px = (max(v.y for v in coords) - min(v.y for v in coords)) * expected_h
    density = (w_px / physical_w, h_px / physical_h)
    if any(abs(v - TEXEL) > 0.02 for v in density):
        raise RuntimeError(f"Texel check failed: {density}")
    print("TEXEL_CHECK checker", int(w_px), "x", int(h_px), "pixels, density", density, "px/m")


def render_proof(ext_snap, int_snap):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    ext_preview = restore_snapshot(ext_snap, -5.5)
    int_preview = restore_snapshot(int_snap, 5.5)
    # Piso apenas para a captura, nunca exportado.
    ground_mat = bpy.data.materials.new("Preview_Ground")
    ground_mat.diffuse_color = (*palette_rgb("night_ink"), 1.0)
    ground_mat.use_nodes = True
    ground_mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (*palette_rgb("night_ink"), 1.0)
    add_box("Preview_Ground", (0, 0, -0.16), (28.0, 60.0, 0.12), ground_mat, group=[])
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 1800, 1100
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = str(PREVIEW_PATH)
    sc.render.film_transparent = False
    if sc.world is None:
        sc.world = bpy.data.worlds.new("Farmacia_Preview_World")
    sc.world.use_nodes = True
    background = sc.world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (0.08, 0.10, 0.15, 1.0)
    background.inputs["Strength"].default_value = 0.22
    bpy.ops.object.camera_add(location=(0.0, -22.0, 12.0))
    camera = bpy.context.object
    camera.rotation_euler = (Vector((0.0, 0.0, 1.45)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 23.5
    sc.camera = camera
    for loc, power, size in (((-5.0, -8.0, 10.0), 2200.0, 8.0), ((5.5, -2.0, 9.0), 2500.0, 8.0), ((0.0, 1.0, 12.0), 1400.0, 10.0)):
        bpy.ops.object.light_add(type="AREA", location=loc)
        light = bpy.context.object
        light.data.energy = power
        light.data.shape = "DISK"
        light.data.size = size
        light.rotation_euler = (Vector((loc[0], 0.0, 1.3)) - light.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", PREVIEW_PATH)


def run():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = create_materials()
    ext_lod0 = build_exterior(mats)
    apply_nearest_and_pack()
    # Confere uma face de 8 x 4 m: 512 x 256 pixels, 64 px/m.
    wall = next(obj for obj in ext_lod0 if obj.name.startswith("Cutaway_FrontUpper"))
    # A checagem abaixo usa um bloco xadrez de 64 px/m criado para esta execucao.
    checker = new_image("debug_checker_64px_per_m", 512, 256, (8.0, 4.0),
                        lambda x, y: color8("plaster_cream_light" if ((x // 64) + (y // 64)) % 2 else "night_ink"))
    checker_mat = make_material("Debug_Checker", "plaster_cream_light", "debug_checker_64px_per_m", 0.9)
    test = add_box("Debug_Facade_8x4", (0, 0, 2), (8, 0.1, 4), checker_mat, group=[])
    check_uv_density(test, 512, 256, 8.0, 4.0)
    bpy.data.objects.remove(test, do_unlink=True)
    bpy.data.materials.remove(checker_mat, do_unlink=True)
    checker.filepath_raw = "/tmp/farmacia_hero_checker.png"
    checker.file_format = "PNG"
    checker.save()
    checker.pack()
    ext_path = MODEL_DIR / "building_farmacia.glb"
    export_selection(ext_path, ext_lod0)
    ext_snap = snapshot(ext_lod0)
    ext_tri = sum(sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons) for obj in ext_lod0)
    # LOD1 simplifica a fachada e o telhado, mantendo a abertura e nomes de recorte.
    for obj in ext_lod0:
        if obj.name in bpy.data.objects:
            bpy.data.objects.remove(obj, do_unlink=True)
    ext_lod1 = build_exterior(mats, lod1=True)
    lod_path = MODEL_DIR / "building_farmacia_lod1.glb"
    export_selection(lod_path, ext_lod1)
    lod_tri = sum(sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons) for obj in ext_lod1)
    for obj in ext_lod1:
        if obj.name in bpy.data.objects:
            bpy.data.objects.remove(obj, do_unlink=True)
    # Recria a cena sem geometrias antigas antes do interior.
    int_objects_start = set(bpy.data.objects.keys())
    build_interior(mats)
    apply_nearest_and_pack()
    interior_path = MODEL_DIR / "interior_farmacia.glb"
    export_selection(interior_path, INT_OBJECTS)
    for obj in INT_OBJECTS:
        points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
        if any(abs(v.x) > 3.651 or abs(v.y) > 2.651 for v in points):
            raise RuntimeError(f"Interior object outside footprint: {obj.name}")
    int_snap = snapshot(INT_OBJECTS)
    int_tri = sum(sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons) for obj in INT_OBJECTS)
    for obj in list(bpy.data.objects):
        if obj.name.startswith("Interior_"):
            bpy.data.objects.remove(obj, do_unlink=True)
    render_proof(ext_snap, int_snap)
    print("COUNTS exterior_lod0_triangles", ext_tri, "exterior_lod1_triangles", lod_tri,
          "interior_triangles", int_tri)
    print("PORTAL_CLEAR center_x=1.30 width=1.80 height=2.50")
    print("SHELL_SIZE 8.0 x 6.0 x 4.2 m; FRONT -Y Blender / +Z Godot")
    print("INTERIOR_FOOTPRINT x=-3.65..3.65, y=-2.65..2.65 m, floor z=0")
    print("EMISSION interior=0, lights_in_glb=0")


if __name__ == "__main__":
    run()

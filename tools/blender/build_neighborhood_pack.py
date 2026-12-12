"""Gera sete modelos de bairro brasileiro anos 90 em escala realista."""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "models")
PREVIEW = "/tmp/cityhell_neighborhood_pack"
os.makedirs(OUT, exist_ok=True)
os.makedirs(PREVIEW, exist_ok=True)

MATS = {}
GLYPHS = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
}


def reset_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.materials, bpy.data.meshes, bpy.data.images, bpy.data.cameras, bpy.data.lights):
        for block in list(datablocks):
            if block.users == 0:
                datablocks.remove(block)
    MATS.clear()


def smooth_value_noise(size, grid, rng):
    """Gera ruido bilinear suave (sem quadrados estilo Minecraft) para manchas organicas."""
    coarse = rng.random((grid + 1, grid + 1), dtype=np.float32)
    coarse[-1, :] = coarse[0, :]
    coarse[:, -1] = coarse[:, 0]
    coords = np.linspace(0.0, float(grid), size, endpoint=False, dtype=np.float32)
    i0 = np.floor(coords).astype(np.int32)
    f = coords - i0
    f = f * f * (3.0 - 2.0 * f)
    i1 = i0 + 1
    c00 = coarse[i0[:, None], i0[None, :]]
    c10 = coarse[i0[:, None], i1[None, :]]
    c01 = coarse[i1[:, None], i0[None, :]]
    c11 = coarse[i1[:, None], i1[None, :]]
    top = c00 * (1.0 - f[None, :]) + c10 * f[None, :]
    bot = c01 * (1.0 - f[None, :]) + c11 * f[None, :]
    return top * (1.0 - f[:, None]) + bot * f[:, None]


def classify_surface(name, metallic, rough, stripe):
    low = name.lower()
    if stripe or "awning" in low:
        return "awning"
    if "glass" in low:
        return "glass"
    if "brick" in low:
        return "brick"
    if "tile" in low:
        return "tile"
    if "sign" in low or "letter" in low or "ink" in low or "cover" in low:
        return "painted"
    if metallic >= 0.35 or any(k in low for k in ("zinc", "iron", "roof", "shutter", "metal", "ac")):
        return "metal"
    if any(k in low for k in ("stone", "concrete", "mortar", "floor")):
        return "concrete"
    return "plaster"


def pixel_image(name, base, shade, light, seed=1, stripe=False, metallic=0.0, rough=0.86):
    """Textura PS1/PS2 realista 256x256 (granulacao fina + desgaste organico, zero blocos Minecraft)."""
    size = 256
    rng = np.random.default_rng(seed)
    base = np.asarray(base, dtype=np.float32)
    shade = np.asarray(shade, dtype=np.float32)
    light = np.asarray(light, dtype=np.float32)
    kind = classify_surface(name, metallic, rough, stripe)

    n_low = smooth_value_noise(size, 6, rng)
    n_mid = smooth_value_noise(size, 18, rng)
    n_fine = rng.normal(0.0, 1.0, (size, size)).astype(np.float32)
    # Suaviza levemente o grao fino para textura organica de argamassa/reboco PS1
    n_grain = (n_fine + np.roll(n_fine, 1, 0) + np.roll(n_fine, 1, 1)) / 3.0

    ys = np.linspace(0.0, 1.0, size, dtype=np.float32)[:, None]  # 0=topo, 1=base
    xs = np.linspace(0.0, 1.0, size, dtype=np.float32)[None, :]
    pixels = np.empty((size, size, 4), dtype=np.float32)

    if kind == "brick":
        # Tijolos aparentes brasileiros em fiadas alinhadas com rejunte escuro e desgaste vertical
        rows, cols = 16, 8
        row_h = size // rows
        col_w = size // cols
        img = np.broadcast_to(base, (size, size, 3)).copy()
        for r in range(rows):
            y0, y1 = r * row_h, (r + 1) * row_h
            shift = (col_w // 2) if (r % 2 == 1) else 0
            for c in range(cols + 1):
                x0 = c * col_w - shift
                x1 = x0 + col_w
                xa, xb = max(0, x0), min(size, x1)
                if xb <= xa:
                    continue
                tint = float(rng.uniform(0.84, 1.14))
                warm = np.array([tint, tint * float(rng.uniform(0.95, 1.03)), tint * float(rng.uniform(0.92, 1.02))], dtype=np.float32)
                img[y0:y1, xa:xb, :] = np.clip(base * warm, 0.02, 0.95)
            # Junta horizontal de argamassa (2 px)
            img[y0:min(size, y0 + 2), :, :] = shade * 0.65
            # Juntas verticais de argamassa (2 px)
            for c in range(cols + 1):
                jx = c * col_w - shift
                if 0 <= jx < size - 1:
                    img[y0:y1, jx:jx + 2, :] = shade * 0.65
        # Escorridos verticais de chuva e umidade na base
        streaks = np.clip((n_low - 0.55) * 1.4, 0.0, 0.35) * (0.4 + 0.6 * ys)
        damp = np.clip((ys - 0.72) / 0.28, 0.0, 1.0) * 0.38
        img *= (1.0 - streaks[:, :, None] - damp[:, :, None] + n_grain[:, :, None] * 0.028)
        pixels[:, :, :3] = np.clip(img, 0.02, 0.95)

    elif kind == "tile":
        # Telha colonial de barro em fiadas horizontais com sombra entre curvas
        wave_x = 0.5 + 0.5 * np.sin(xs * math.tau * 12.0)
        row_phase = (ys * 10.0) % 1.0
        lap_shadow = np.where(row_phase > 0.86, 0.62, 1.0 - row_phase * 0.14)
        moss = np.clip((n_low - 0.62) * 1.8, 0.0, 0.45)
        factor = (0.86 + 0.16 * wave_x) * lap_shadow * (1.0 - moss * 0.42) + n_grain * 0.025
        img = base[None, None, :] * factor[:, :, None]
        img[:, :, 1] = np.clip(img[:, :, 1] + moss * 0.045, 0.0, 1.0)
        pixels[:, :, :3] = np.clip(img, 0.02, 0.95)

    elif kind == "glass":
        # Vidro escuro chuvoso com reflexo diagonal suave e poeira na base (como scene_04_cidade.png)
        diag = np.sin((xs * 1.35 + ys * 0.85) * math.tau * 1.2)
        sheen = np.clip((diag - 0.55) * 1.1, 0.0, 0.38)
        dust = np.clip((ys - 0.68) / 0.32, 0.0, 1.0) * (0.18 + 0.15 * n_mid)
        img = base[None, None, :] * (0.82 + 0.22 * n_low[:, :, None]) + light[None, None, :] * (sheen[:, :, None] * 0.48)
        img = img * (1.0 - dust[:, :, None]) + np.array([0.16, 0.17, 0.16], dtype=np.float32) * dust[:, :, None]
        pixels[:, :, :3] = np.clip(img + n_grain[:, :, None] * 0.012, 0.015, 0.95)

    elif kind == "metal":
        # Zinco ondulado / aco pintado gasto com riscados finos e ferrugem discreta
        ribs = 0.90 + 0.12 * np.sin(ys * math.tau * 16.0)
        scratches = (smooth_value_noise(size, 32, rng) - 0.5) * 0.07
        rust_mask = np.clip((n_low * 0.65 + n_mid * 0.35 - 0.66) * 2.4, 0.0, 0.52)
        rust_col = np.array([0.26, 0.13, 0.08], dtype=np.float32)
        img = base[None, None, :] * (ribs + scratches + n_grain * 0.022)[:, :, None]
        img = img * (1.0 - rust_mask[:, :, None]) + rust_col[None, None, :] * rust_mask[:, :, None]
        pixels[:, :, :3] = np.clip(img, 0.02, 0.92)

    elif kind == "awning":
        # Toldo de lona gasto com sujeira concentrada na borda da chuva
        fabric = 0.94 + 0.06 * np.sin(xs * math.tau * 32.0)
        grime = np.clip((ys - 0.45) / 0.55, 0.0, 1.0) * (0.20 + 0.28 * n_low)
        mottling = (n_mid - 0.5) * 0.10
        img = base[None, None, :] * (fabric + mottling - grime + n_grain * 0.022)[:, :, None]
        pixels[:, :, :3] = np.clip(img, 0.02, 0.92)

    elif kind == "painted":
        # Placa pintada / detalhe limpo com leve desgaste de tempo (sem blocos gigantes)
        wear = (n_low - 0.5) * 0.10 + (n_mid - 0.5) * 0.06 + n_grain * 0.018
        edge = np.clip((ys - 0.80) / 0.20, 0.0, 1.0) * 0.16
        img = base[None, None, :] * (1.0 + wear - edge)[:, :, None]
        pixels[:, :, :3] = np.clip(img, 0.02, 0.95)

    elif kind == "concrete":
        # Concreto / pedra de calcada e coreto com juntas sutis e umidade
        mottle = (n_low - 0.5) * 0.16 + (n_mid - 0.5) * 0.09 + n_grain * 0.032
        img = base[None, None, :] * (1.0 + mottle)[:, :, None]
        # Juntas finas de concreto
        img[0:2, :, :] *= 0.72
        img[size // 2:size // 2 + 2, :, :] *= 0.76
        img[:, 0:2, :] *= 0.72
        img[:, size // 2:size // 2 + 2, :] *= 0.76
        damp = np.clip((ys - 0.78) / 0.22, 0.0, 1.0) * 0.22
        img *= (1.0 - damp[:, :, None])
        pixels[:, :, :3] = np.clip(img, 0.02, 0.92)

    else:
        # Reboco brasileiro realista (fiel a scene_04_cidade.png): grao fino, escorridos verticais suaves e umidade na base
        mottle = (n_low - 0.5) * 0.14 + (n_mid - 0.5) * 0.08 + n_grain * 0.026
        img = base[None, None, :] * (1.0 + mottle)[:, :, None]
        # Escorridos verticais de chuva saindo do beiral/topo (linhas finas de 2-5 px, suaves)
        streak_layer = np.zeros((size, size), dtype=np.float32)
        for _ in range(14):
            sx = int(rng.integers(4, size - 4))
            sw = int(rng.integers(2, 6))
            slen = int(rng.integers(size // 4, int(size * 0.72)))
            strength = float(rng.uniform(0.08, 0.22))
            fade = np.linspace(1.0, 0.0, slen, dtype=np.float32)[:, None]
            profile = np.hanning(sw + 2)[1:-1].astype(np.float32)[None, :]
            streak_layer[:slen, sx:sx + sw] = np.maximum(streak_layer[:slen, sx:sx + sw], strength * fade * profile)
        img *= (1.0 - streak_layer[:, :, None])
        # Umidade e limo subindo da calcada na parte inferior da parede
        damp_wave = 0.74 + (n_low[size - 1, :] - 0.5) * 0.12
        damp_mask = np.clip((ys - damp_wave[None, :]) / 0.26, 0.0, 1.0)
        moss_tint = np.array([0.16, 0.18, 0.14], dtype=np.float32)
        img = img * (1.0 - damp_mask[:, :, None] * 0.44) + moss_tint[None, None, :] * (damp_mask[:, :, None] * 0.22)
        pixels[:, :, :3] = np.clip(img, 0.02, 0.92)

    pixels[:, :, 3] = 1.0
    image = bpy.data.images.new(name, size, size, alpha=True)
    image.pixels.foreach_set(pixels[::-1].ravel())
    image.pack()
    return image


def mat(name, base, shade=None, light=None, metallic=0.0, rough=0.86, seed=1, stripe=False):
    if name in MATS:
        return MATS[name]
    shade = shade or tuple(max(0.015, c * 0.52) for c in base)
    light = light or tuple(min(1.0, c * 1.18 + 0.03) for c in base)
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*base, 1.0)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    nodes.clear()
    shader = nodes.new("ShaderNodeBsdfPrincipled")
    output = nodes.new("ShaderNodeOutputMaterial")
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Metallic"].default_value = metallic
    texture = nodes.new("ShaderNodeTexImage")
    texture.image = pixel_image(name + "_tex", base, shade, light, seed, stripe, metallic, rough)
    texture.interpolation = "Closest"
    material.node_tree.links.new(texture.outputs["Color"], shader.inputs["Base Color"])
    material.node_tree.links.new(shader.outputs["BSDF"], output.inputs["Surface"])
    MATS[name] = material
    return material


def box(name, loc, dims, material, bevel=0.0, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    if bevel > 0:
        mod = obj.modifiers.new("edge_softening", "BEVEL")
        mod.width = min(bevel, min(dims) * 0.22)
        mod.segments = 2
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return obj


def cyl(name, loc, radius, depth, material, vertices=20, rot=(0.0, 0.0, 0.0), bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(material)
    if bevel > 0:
        mod = obj.modifiers.new("rim", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return obj


def beam(name, start, end, radius, material, vertices=12):
    start, end = Vector(start), Vector(end)
    vector = end - start
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=vector.length,
                                       location=(start + end) * 0.5)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = vector.to_track_quat("Z", "Y").to_euler()
    obj.data.materials.append(material)
    return obj


def front_wall(width, depth, height, thickness, openings, wall_mat, label, offset_y=0.0):
    """Painela a fachada em torno de vãos retangulares. Frente Blender: -Y."""
    x_edges = {-width * 0.5, width * 0.5}
    z_edges = {0.0, height}
    for x, z, w, h in openings:
        x_edges.update((max(-width * 0.5, x - w * 0.5), min(width * 0.5, x + w * 0.5)))
        z_edges.update((max(0.0, z - h * 0.5), min(height, z + h * 0.5)))
    xs, zs = sorted(x_edges), sorted(z_edges)
    y = offset_y - depth * 0.5 + thickness * 0.5
    n = 0
    for xa, xb in zip(xs[:-1], xs[1:]):
        if xb - xa < 0.015:
            continue
        xc = (xa + xb) * 0.5
        for za, zb in zip(zs[:-1], zs[1:]):
            if zb - za < 0.015:
                continue
            zc = (za + zb) * 0.5
            if any(abs(xc - ox) < ow * 0.5 and oz - oh * 0.5 < zc < oz + oh * 0.5
                   for ox, oz, ow, oh in openings):
                continue
            n += 1
            box(f"{label}_front_panel_{n:02d}", (xc, y, zc), (xb - xa, thickness, zb - za), wall_mat, 0.008)


def shell(width, depth, height, wall_mat, openings, label, side_windows=None, offset_y=0.0):
    t = 0.18
    box(f"{label}_floor", (0.0, offset_y, 0.055), (width, depth, 0.11), mat("floor_cement", (0.25, 0.28, 0.30), seed=12))
    box(f"{label}_left_wall", (-width * 0.5 + t * 0.5, offset_y, height * 0.5), (t, depth, height), wall_mat)
    box(f"{label}_right_wall", (width * 0.5 - t * 0.5, offset_y, height * 0.5), (t, depth, height), wall_mat)
    box(f"{label}_back_wall", (0.0, offset_y + depth * 0.5 - t * 0.5, height * 0.5), (width, t, height), wall_mat)
    front_wall(width, depth, height, t, openings, wall_mat, label, offset_y)
    if side_windows:
        for side, y, z, w, h, glass, frame in side_windows:
            x = (width * 0.5 - 0.09) * (1 if side == "right" else -1)
            box(f"{label}_{side}_side_glass", (x, y, z), (0.035, w, h), glass)
            for yy in (y - w * 0.5, y + w * 0.5):
                box(f"{label}_{side}_side_frame", (x - 0.025, yy, z), (0.07, 0.055, h + 0.10), frame, 0.008)
            for zz in (z - h * 0.5, z + h * 0.5):
                box(f"{label}_{side}_side_frame", (x - 0.025, y, zz), (0.07, w + 0.11, 0.055), frame, 0.008)


def front_frame(x, y, z, width, height, frame, mullions=0):
    t = 0.07
    for side in (-1, 1):
        box("front_frame_jamb", (x + side * width * 0.5, y, z + t * 0.5), (t, 0.09, height), frame, 0.008)
    for zz in (z - height * 0.5, z + height * 0.5):
        box("front_frame_lintel", (x, y, max(zz, t * 0.5)), (width + t, 0.09, t), frame, 0.008)
    for i in range(1, mullions + 1):
        xx = x - width * 0.5 + width * i / (mullions + 1)
        box("front_window_mullion", (xx, y - 0.015, z), (0.035, 0.045, height), frame)


def pixel_sign(text, x, y, z, width, height, face_mat, ink_mat, frame_mat):
    box("sign_frame", (x, y, z), (width, 0.10, height), frame_mat, 0.025)
    box("sign_face", (x, y - 0.057, z), (width - 0.12, 0.018, height - 0.12), face_mat, 0.008)
    text = text.upper()
    total_columns = len(text) * 6 - 1
    cell = min((width - 0.34) / total_columns, (height - 0.30) / 7.0)
    gap = cell * 0.25
    drawn_width = total_columns * cell
    start_x = x - drawn_width * 0.5
    start_z = z + cell * 3.5
    for ci, char in enumerate(text):
        glyph = GLYPHS.get(char)
        if glyph is None:
            continue
        for row, bits in enumerate(glyph):
            for col, bit in enumerate(bits):
                if bit == "1":
                    px = start_x + ci * 6 * cell + col * cell
                    pz = start_z - row * cell
                    box(f"sign_pixel_{char}_{ci}_{row}_{col}", (px, y - 0.072, pz),
                        (cell * 0.92, 0.018, cell * 0.92), ink_mat)


def front_door_glass(x, front_y, z, width, height, frame, glass, double=False, open_angle=0.0):
    front_frame(x, front_y - 0.025, z, width, height, frame)
    if not double:
        box("door_glass", (x, front_y + 0.025, z), (width - 0.14, 0.04, height - 0.12), glass)
        box("door_rail", (x, front_y - 0.005, z - height * 0.10), (width - 0.14, 0.06, 0.055), frame)
        cyl("door_handle", (x + width * 0.32, front_y - 0.05, z), 0.018, 0.18, frame, vertices=10, rot=(math.pi / 2, 0, 0))
        return
    leaf_width = (width - 0.10) * 0.5
    for side in (-1, 1):
        hinge_x = x + side * width * 0.5
        leaf_x = hinge_x - side * leaf_width * 0.5
        leaf_y = front_y + 0.045
        box("door_leaf_glass", (leaf_x, leaf_y, z), (leaf_width, 0.045, height - 0.12), glass,
            rot=(0, 0, side * open_angle))
        box("door_leaf_frame", (leaf_x, leaf_y - 0.035, z), (leaf_width, 0.055, 0.055), frame)
        cyl("double_door_handle", (x + side * 0.08, front_y - 0.07, z), 0.018, 0.18, frame, vertices=10, rot=(math.pi / 2, 0, 0))


def awning_stripes(width, front_y, z, depth, cloth_a, cloth_b, label):
    count = max(5, int(width / 0.38))
    stripe_w = width / count
    for i in range(count):
        material = cloth_a if i % 2 == 0 else cloth_b
        box(f"{label}_awning_stripe_{i:02d}",
            (-width * 0.5 + stripe_w * (i + 0.5), front_y - depth * 0.5, z - 0.11),
            (stripe_w + 0.012, depth, 0.055), material, 0.015, rot=(0.20, 0.0, 0.0))
    box(f"{label}_awning_lip", (0.0, front_y - depth + 0.045, z - 0.19), (width, 0.09, 0.18), cloth_a, 0.025)
    for x in (-width * 0.42, width * 0.42):
        beam(f"{label}_awning_support", (x, front_y + 0.02, z - 0.30), (x, front_y - depth + 0.04, z - 0.17), 0.025, cloth_b, 10)


def add_steps(x, front_y, width, count, tread, rise, material):
    for i in range(count):
        d = (i + 1) * tread
        z = (i + 1) * rise * 0.5
        box(f"entrance_step_{i+1}", (x, front_y - d * 0.5, z), (width + i * 0.10, d, (i + 1) * rise), material, 0.02)


def wall_gable(width, y, eaves_z, ridge_z, thickness, wall_material, label):
    # Front-facing triangular gable above the rectangular facade.
    verts = [(-width * 0.5, y, eaves_z), (width * 0.5, y, eaves_z), (0, y, ridge_z),
             (-width * 0.5, y + thickness, eaves_z), (width * 0.5, y + thickness, eaves_z), (0, y + thickness, ridge_z)]
    faces = [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (0, 2, 5, 3), (1, 4, 5, 2)]
    mesh = bpy.data.meshes.new(label + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(wall_material)
    obj = bpy.data.objects.new(label, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def gable_roof_tiles(width, depth, eaves_z, ridge_z, roof_material, tile_material, label, columns=20, rows=8):
    # Telhado colonial em duas aguas com base solida + ripas leves (baixo poligono, visual pixel art)
    half = width * 0.5
    angle = math.atan2(ridge_z - eaves_z, half)
    slope_len = math.hypot(half, ridge_z - eaves_z)
    for side in (-1, 1):
        cx = side * half * 0.5
        cz = (eaves_z + ridge_z) * 0.5
        box(f"{label}_roof_slope_{side}", (cx, 0.0, cz), (slope_len, depth, 0.08),
            tile_material, 0.0, rot=(0.0, side * angle, 0.0))
        rib_count = max(6, min(rows, 10))
        for r in range(rib_count):
            y = -depth * 0.5 + depth * (r + 0.5) / rib_count
            box(f"{label}_roof_rib_{side}_{r}", (cx, y, cz + 0.045), (slope_len * 0.99, 0.055, 0.035),
                tile_material, 0.0, rot=(0.0, side * angle, 0.0))
    beam(label + "_ridge_cap", (0, -depth * 0.5, ridge_z + 0.055), (0, depth * 0.5, ridge_z + 0.055), 0.055, roof_material, 12)


def stair_run(name, start_xy, end_xy, z0, z1, steps, width, tread_mat, rail_mat, rail_h=0.92):
    start = Vector((start_xy[0], start_xy[1]))
    end = Vector((end_xy[0], end_xy[1]))
    delta = end - start
    horizontal = delta.length
    direction = delta.normalized()
    across = Vector((-direction.y, direction.x))
    tread = horizontal / steps
    rise = (z1 - z0) / steps
    rotation = (0, 0, math.atan2(direction.y, direction.x) - math.pi * 0.5)
    for i in range(steps):
        progress = (i + 0.5) / steps
        center_xy = start + direction * (progress * horizontal)
        top = z0 + (i + 1) * rise
        box(f"{name}_concrete_tread_{i:02d}", (center_xy.x, center_xy.y, top - 0.07),
            (width, tread + 0.025, 0.14), tread_mat, 0.014, rot=rotation)
        edge_xy = start + direction * (i * tread)
        box(f"{name}_concrete_riser_{i:02d}", (edge_xy.x + direction.x * 0.045, edge_xy.y + direction.y * 0.045,
                                                 z0 + (i + 0.5) * rise),
            (width, 0.09, rise), tread_mat, 0.008, rot=rotation)
    for side in (-1, 1):
        a = start + across * side * (width * 0.5 - 0.08)
        b = end + across * side * (width * 0.5 - 0.08)
        beam(name + "_concrete_stringer", (a.x, a.y, z0 + 0.04), (b.x, b.y, z1 + 0.04), 0.08, tread_mat, 12)
    for side in (-1, 1):
        a = start + across * side * width * 0.5
        b = end + across * side * width * 0.5
        beam(name + "_steel_handrail", (a.x, a.y, z0 + rail_h), (b.x, b.y, z1 + rail_h), 0.035, rail_mat, 12)
        for i in range(0, steps + 1, 2):
            progress = i / steps
            p = a + (b - a) * progress
            zz = z0 + (z1 - z0) * progress
            beam(name + "_baluster", (p.x, p.y, zz + 0.12), (p.x, p.y, zz + rail_h), 0.018, rail_mat, 8)


def window_ac(x, y, z, material):
    y += 0.15
    box("ac_unit_body", (x, y, z), (0.72, 0.42, 0.34), material, 0.045)
    box("ac_unit_grille", (x, y - 0.218, z), (0.58, 0.022, 0.19), mat("ac_grille", (0.20, 0.23, 0.25), seed=51))
    for i in range(5):
        xx = x - 0.22 + i * 0.11
        box("ac_grille_slats", (xx, y - 0.234, z), (0.018, 0.018, 0.16), mat("ac_metal", (0.34, 0.37, 0.39), metallic=0.55, seed=52))


def make_padaria():
    W, D, H = 8.5, 6.0, 4.6
    wall = mat("padaria_plaster", (0.55, 0.44, 0.37), (0.28, 0.22, 0.19), (0.68, 0.56, 0.46), seed=61)
    stone = mat("padaria_stone", (0.27, 0.28, 0.29), seed=62)
    brick = mat("padaria_brick", (0.41, 0.25, 0.20), (0.20, 0.13, 0.12), (0.55, 0.35, 0.28), seed=63)
    iron = mat("padaria_iron", (0.12, 0.15, 0.17), metallic=0.68, seed=64)
    glass = mat("padaria_glass", (0.10, 0.26, 0.32), (0.04, 0.10, 0.16), (0.28, 0.45, 0.48), rough=0.2, seed=65)
    awn_a = mat("padaria_awning_red", (0.43, 0.17, 0.14), (0.20, 0.08, 0.08), seed=66, stripe=True)
    awn_b = mat("padaria_awning_cream", (0.65, 0.52, 0.37), seed=67, stripe=True)
    sign_bg = mat("padaria_sign_dark", (0.10, 0.16, 0.19), seed=68)
    sign_ink = mat("padaria_sign_letters", (0.76, 0.61, 0.35), (0.45, 0.33, 0.20), seed=69)
    openings = [(-2.25, 1.92, 2.75, 1.55), (1.75, 1.125, 1.20, 2.25)]
    shell_depth, offset = D - 0.92, 0.46
    shell(W, shell_depth, 4.46, wall, openings, "padaria", offset_y=offset)
    front_y = offset - shell_depth * 0.5
    box("brick_base_course", (0, front_y - 0.035, 0.28), (8.5, 0.09, 0.56), brick, 0.015)
    front_frame(-2.25, front_y - 0.06, 1.92, 2.75, 1.55, iron, mullions=2)
    box("display_glass", (-2.25, front_y + 0.03, 1.92), (2.60, 0.035, 1.43), glass)
    front_frame(1.75, front_y - 0.04, 1.125, 1.20, 2.25, iron)
    front_door_glass(1.75, front_y, 1.125, 1.20, 2.25, iron, glass)
    # Trays and baked goods silhouettes behind the vitrine.
    for i, x in enumerate((-3.12, -2.55, -1.93, -1.37)):
        box("vitrine_shelf", (x, front_y + 0.22, 1.50 + (i % 2) * 0.22), (0.44, 0.06, 0.055), stone)
        for j in range(3):
            cyl("bread_loaf", (x - 0.13 + j * 0.12, front_y + 0.15, 1.64 + (i % 2) * 0.22), 0.055, 0.16,
                mat("bread_golden", (0.56, 0.31, 0.12), seed=70), vertices=10, rot=(math.pi * 0.5, 0, 0))
    awning_stripes(3.2, front_y, 3.05, 0.92, awn_a, awn_b, "padaria")
    pixel_sign("PADARIA", -0.1, front_y - 0.09, 3.88, 4.8, 0.72, sign_bg, sign_ink, iron)
    box("shop_roof_slab", (0, 0, 4.53), (W, D, 0.14), mat("bakery_roof", (0.24, 0.28, 0.30), metallic=0.35, seed=72))
    for y in np.linspace(-2.7, 2.7, 18):
        box("roof_zinc_rib", (0, float(y), 4.582), (W - 0.12, 0.025, 0.035), iron)
    add_steps(1.75, front_y, 1.45, 2, 0.16, 0.10, stone)
    return (W, H, D)


def make_bar():
    W, D, H = 8.0, 6.0, 4.4
    wall = mat("bar_plaster", (0.46, 0.49, 0.45), (0.23, 0.25, 0.24), (0.58, 0.60, 0.55), seed=81)
    brick = mat("bar_brick", (0.33, 0.21, 0.18), seed=82)
    iron = mat("bar_iron", (0.10, 0.13, 0.16), metallic=0.70, seed=83)
    glass = mat("bar_glass", (0.08, 0.21, 0.28), (0.03, 0.08, 0.13), (0.22, 0.39, 0.46), rough=0.18, seed=84)
    dark = mat("bar_awning", (0.08, 0.11, 0.15), (0.035, 0.05, 0.08), metallic=0.22, seed=85)
    cream = mat("bar_awning_edge", (0.39, 0.31, 0.23), seed=86)
    red = mat("bar_sign", (0.28, 0.055, 0.045), seed=87)
    ink = mat("bar_letter", (0.83, 0.64, 0.36), seed=88)
    openings = [(-2.2, 1.95, 2.75, 1.55), (1.35, 1.15, 1.25, 2.30)]
    side_window = [("right", 0.25, 2.05, 1.45, 1.2, glass, iron)]
    shell_depth, offset = D - 0.88, 0.44
    shell(W, shell_depth, 4.16, wall, openings, "bar", side_window, offset_y=offset)
    front_y = offset - shell_depth * 0.5
    box("bar_base_brick", (0, front_y - 0.03, 0.30), (8, 0.07, 0.60), brick)
    front_frame(-2.2, front_y - 0.07, 1.95, 2.75, 1.55, iron, mullions=2)
    box("bar_front_window", (-2.2, front_y + 0.01, 1.95), (2.60, 0.035, 1.42), glass)
    # Outer security grille with narrow bars and a proper steel perimeter.
    for x in np.linspace(-3.45, -0.95, 8):
        box("bar_window_grille_vertical", (float(x), front_y - 0.09, 1.95), (0.035, 0.05, 1.48), iron)
    for z in (1.47, 1.95, 2.43):
        box("bar_window_grille_horizontal", (-2.2, front_y - 0.095, z), (2.66, 0.05, 0.035), iron)
    front_frame(1.35, front_y - 0.07, 1.15, 1.25, 2.30, iron)
    front_door_glass(1.35, front_y, 1.15, 1.25, 2.30, iron, glass, double=True, open_angle=0.55)
    awning_stripes(3.35, front_y, 3.02, 0.88, dark, cream, "bar")
    pixel_sign("BAR", 0.0, front_y - 0.11, 3.72, 2.40, 0.64, red, ink, iron)
    box("bar_roof", (0, 0, 4.28), (W, D, 0.24), mat("bar_roof_metal", (0.23, 0.27, 0.30), metallic=0.42, seed=89))
    for y in np.linspace(-2.75, 2.75, 18):
        box("bar_roof_seam", (0.0, float(y), 4.382), (W - 0.10, 0.023, 0.035), iron)
    add_steps(1.35, front_y, 1.5, 1, 0.18, 0.13, brick)
    return (W, H, D)


def make_casa_terrea():
    W, D, H = 8.0, 6.2, 3.8
    wall = mat("house_plaster", (0.54, 0.48, 0.40), (0.28, 0.25, 0.21), (0.66, 0.58, 0.48), seed=91)
    painted = mat("house_paint_teal", (0.15, 0.27, 0.26), (0.06, 0.12, 0.13), seed=92)
    iron = mat("house_iron", (0.09, 0.13, 0.16), metallic=0.72, seed=93)
    glass = mat("house_glass", (0.08, 0.21, 0.28), rough=0.22, seed=94)
    tile = mat("house_clay_tile", (0.39, 0.17, 0.12), (0.20, 0.08, 0.07), (0.56, 0.28, 0.18), seed=95)
    mortar = mat("house_mortar", (0.26, 0.25, 0.23), seed=96)
    openings = [(-1.55, 1.75, 1.55, 1.15), (1.05, 1.12, 1.10, 2.10)]
    shell(7.60, 4.90, 3.05, wall, openings, "casa_terrea")
    front_y = -2.45
    box("house_front_dado", (0, front_y - 0.03, 0.35), (7.60, 0.07, 0.70), painted)
    front_frame(-1.55, front_y - 0.055, 1.75, 1.55, 1.15, iron, mullions=2)
    box("house_window_glass", (-1.55, front_y + 0.02, 1.75), (1.43, 0.035, 1.03), glass)
    # Janela basculante: duas folhas e barras finas no centro.
    for i in range(4):
        x = -2.10 + i * 0.36
        box("awning_window_louver", (x, front_y - 0.035, 1.75), (0.018, 0.03, 1.01), iron)
    front_frame(1.05, front_y - 0.07, 1.10, 1.12, 2.10, iron)
    front_door_glass(1.05, front_y, 1.10, 1.12, 2.10, iron, glass)
    # Covered veranda and two square masonry columns.
    for x in (-2.65, 2.45):
        box("veranda_column_base", (x, -2.38, 0.20), (0.43, 0.43, 0.40), mortar, 0.025)
        box("veranda_column", (x, -2.38, 1.33), (0.27, 0.27, 2.26), wall, 0.02)
        box("veranda_column_cap", (x, -2.38, 2.53), (0.39, 0.39, 0.16), painted, 0.015)
    box("veranda_roof", (0, -2.28, 2.72), (5.70, 1.20, 0.16), tile, 0.03)
    # Front boundary wall with a walk gate and spaced iron pickets.
    gate_center, gate_width = 0.10, 1.45
    fence_y = -2.54
    for xa, xb in ((-3.80, gate_center - gate_width * 0.5), (gate_center + gate_width * 0.5, 3.80)):
        box("front_low_masonry_wall", ((xa + xb) * 0.5, fence_y, 0.40), (xb - xa, 0.20, 0.80), painted, 0.025)
        for x in np.linspace(xa + 0.12, xb - 0.12, max(2, int((xb - xa) / 0.22))):
            beam("front_iron_picket", (float(x), fence_y, 0.78), (float(x), fence_y, 1.62), 0.022, iron, 8)
        for z in (0.83, 1.58):
            box("front_fence_rail", ((xa + xb) * 0.5, fence_y, z), (xb - xa, 0.07, 0.075), iron, 0.01)
    # Gate leaf and masonry posts aligned to the open path.
    for x in (gate_center - gate_width * 0.5, gate_center + gate_width * 0.5):
        box("gate_post", (x, fence_y, 0.92), (0.18, 0.23, 1.84), mortar, 0.02)
    for x in np.linspace(gate_center - gate_width * 0.5 + 0.08, gate_center + gate_width * 0.5 - 0.08, 7):
        beam("walk_gate_picket", (float(x), fence_y - 0.04, 0.08), (float(x), fence_y - 0.04, 1.62), 0.018, iron, 8)
    box("walk_gate_rail_lower", (gate_center, fence_y - 0.04, 0.18), (gate_width - 0.08, 0.06, 0.07), iron)
    box("walk_gate_rail_upper", (gate_center, fence_y - 0.04, 1.58), (gate_width - 0.08, 0.06, 0.07), iron)
    # Colonial roof tile courses. The planes and rows are kept inside the requested envelope.
    wall_gable(7.60, -2.45, 3.05, 3.58, 0.16, wall, "house_front_gable")
    wall_gable(7.60, 2.29, 3.05, 3.58, 0.16, wall, "house_back_gable")
    gable_roof_tiles(8.0, 6.20, 3.18, 3.68, mortar, tile, "casa_terrea", columns=20, rows=12)
    for x in (-3.95, 3.95):
        box("house_roof_edge_fascia", (x, 0.0, 3.20), (0.10, 6.20, 0.16), mortar, 0.015)
    add_steps(0.10, fence_y - 0.02, 1.55, 3, 0.16, 0.09, mortar)
    return (W, H, D)


def shutter(x, y, z, width, height, steel, iron, rib_count=12):
    box("rolling_shutter_panel", (x, y, z), (width, 0.075, height), steel, 0.015)
    for i in range(rib_count):
        zz = z - height * 0.5 + (i + 0.5) * height / rib_count
        box("rolling_shutter_rib", (x, y - 0.052, zz), (width - 0.04, 0.035, 0.025), iron)


def make_sobrado():
    W, D, H = 8.0, 6.2, 6.6
    wall = mat("sobrado_plaster", (0.52, 0.42, 0.35), (0.26, 0.21, 0.18), (0.64, 0.53, 0.43), seed=101)
    painted = mat("sobrado_mustard", (0.37, 0.26, 0.13), seed=102)
    concrete = mat("sobrado_concrete", (0.27, 0.29, 0.30), seed=103)
    iron = mat("sobrado_iron", (0.08, 0.12, 0.15), metallic=0.68, seed=104)
    glass = mat("sobrado_glass", (0.08, 0.22, 0.28), rough=0.2, seed=105)
    zinc = mat("sobrado_zinc", (0.25, 0.29, 0.31), metallic=0.50, seed=106)
    blue = mat("water_tank_blue", (0.07, 0.19, 0.34), (0.035, 0.09, 0.18), (0.16, 0.31, 0.48), seed=107)
    openings = [(-1.65, 1.25, 2.25, 2.45), (1.15, 1.12, 1.15, 2.24),
                (2.98, 1.24, 1.16, 2.48),
                (-2.70, 4.55, 1.30, 1.45), (0.35, 4.55, 1.30, 1.45), (2.65, 4.55, 1.15, 2.22)]
    shell(7.60, 5.85, 5.98, wall, openings, "sobrado")
    front_y = -5.85 * 0.5
    # Garage and residence entry remain separate openings at ground level, plus open hall for internal stairs.
    front_frame(-1.65, front_y - 0.04, 1.25, 2.25, 2.45, iron)
    shutter(-1.65, front_y + 0.08, 1.25, 2.17, 2.32, zinc, iron, rib_count=15)
    front_frame(1.15, front_y - 0.04, 1.12, 1.15, 2.24, iron)
    front_door_glass(1.15, front_y, 1.12, 1.15, 2.24, iron, glass)
    front_frame(2.98, front_y - 0.02, 1.24, 1.16, 2.48, concrete)
    # Parede interna separando a caixa de escada do corpo fechado do sobrado
    box("sobrado_stairwell_divider", (2.15, 0.0, 2.99), (0.16, 5.65, 5.98), wall)
    # Second storey windows and a shallow balcony with forged railings.
    for x in (-2.70, 0.35):
        front_frame(x, front_y - 0.05, 4.55, 1.30, 1.45, iron, mullions=1)
        box("upper_window_glass", (x, front_y + 0.03, 4.55), (1.17, 0.035, 1.32), glass)
        box("window_sill", (x, front_y + 0.04, 3.78), (1.50, 0.25, 0.10), concrete)
        window_ac(x + 0.92, front_y + 0.03, 3.94, zinc)
    # Upper balcony door is glazed and framed.
    front_frame(2.65, front_y - 0.05, 4.55, 1.15, 2.22, iron)
    box("balcony_door_glass", (2.65, front_y + 0.03, 4.55), (1.02, 0.035, 2.10), glass)
    box("balcony_slab", (2.60, front_y, 3.40), (2.30, 0.30, 0.20), concrete, 0.025)
    for x in np.linspace(1.48, 3.72, 12):
        beam("balcony_baluster", (float(x), front_y - 0.08, 3.50), (float(x), front_y - 0.08, 4.37), 0.018, iron, 8)
    for z in (3.55, 4.34):
        box("balcony_rail", (2.60, front_y - 0.08, z), (2.30, 0.06, 0.06), iron)
    # A escada principal fica dentro da planta. Por fora ha apenas uma escada marinheiro rente a parede.
    stair_run("sobrado_internal_flight", (2.98, -2.10), (2.98, 1.25), 0.12, 3.08, 14, 1.05, concrete, iron, 0.86)
    box("sobrado_internal_landing", (2.96, 2.00, 3.04), (1.36, 1.50, 0.20), concrete, 0.02)
    for y in (-0.20, 0.20):
        beam("sobrado_emergency_ladder_rail", (3.91, y, 0.35), (3.91, y, 5.95), 0.024, iron, 8)
    for z in np.arange(0.55, 5.90, 0.32):
        beam("sobrado_emergency_ladder_rung", (3.91, -0.20, float(z)), (3.91, 0.20, float(z)), 0.018, iron, 8)
    box("sobrado_roof_slab", (0, 0, 6.13), (8.0, 6.2, 0.30), zinc, 0.025)
    for y in np.linspace(-2.85, 2.85, 18):
        box("sobrado_roof_seam", (0, float(y), 6.30), (7.80, 0.025, 0.04), iron)
    # Blue water tank within the roof profile.
    cyl("blue_water_tank", (-2.55, 1.25, 6.39), 0.57, 0.38, blue, vertices=20, bevel=0.025)
    cyl("water_tank_lid", (-2.55, 1.25, 6.572), 0.55, 0.035, blue, vertices=20)
    add_steps(1.15, front_y + 0.15, 1.35, 2, 0.16, 0.10, concrete)
    return (W, H, D)


def apartment_window(x, front_y, z, width, height, frame, glass, ac_mat):
    front_frame(x, front_y - 0.045, z, width, height, frame, mullions=1)
    box("apartment_window_glass", (x, front_y + 0.02, z), (width - 0.13, 0.04, height - 0.13), glass)
    box("apartment_window_sill", (x, front_y + 0.04, z - height * 0.5 - 0.04), (width + 0.20, 0.25, 0.11), frame)
    window_ac(x + width * 0.62, front_y + 0.03, z - height * 0.5 - 0.26, ac_mat)


def make_predio_escada():
    W, D, H = 9.0, 6.4, 9.6
    wall = mat("apartment_plaster", (0.48, 0.47, 0.43), (0.24, 0.24, 0.23), (0.59, 0.57, 0.52), seed=111)
    brick = mat("apartment_brick", (0.36, 0.23, 0.18), seed=112)
    concrete = mat("apartment_concrete", (0.27, 0.29, 0.30), seed=113)
    iron = mat("apartment_iron", (0.08, 0.12, 0.16), metallic=0.72, seed=114)
    glass = mat("apartment_glass", (0.07, 0.20, 0.27), rough=0.2, seed=115)
    ac = mat("apartment_ac", (0.39, 0.41, 0.41), metallic=0.24, seed=116)
    roof = mat("apartment_roof", (0.24, 0.28, 0.31), metallic=0.48, seed=117)
    openings = [(-2.65, 1.55, 2.45, 1.80), (1.15, 1.18, 1.32, 2.36), (3.30, 1.24, 1.26, 2.48),
                (-2.55, 4.45, 1.25, 1.55), (0.15, 4.45, 1.25, 1.55),
                (-2.55, 7.40, 1.25, 1.55), (0.15, 7.40, 1.25, 1.55)]
    shell(8.55, 6.08, 9.10, wall, openings, "predio_escada")
    front_y = -6.08 * 0.5
    box("ground_floor_brick_band", (-0.80, front_y - 0.045, 0.52), (6.95, 0.09, 1.04), brick)
    front_frame(-2.65, front_y - 0.06, 1.55, 2.45, 1.80, iron, mullions=2)
    box("shop_window_glass", (-2.65, front_y + 0.04, 1.55), (2.30, 0.035, 1.65), glass)
    for x in np.linspace(-3.55, -1.75, 7):
        box("shop_security_bar", (float(x), front_y - 0.11, 1.55), (0.035, 0.045, 1.75), iron)
    # Retail entrance beside the showcase + open hall for internal stairs on the right.
    front_frame(1.15, front_y - 0.04, 1.18, 1.32, 2.36, iron)
    front_door_glass(1.15, front_y, 1.18, 1.32, 2.36, iron, glass, double=True, open_angle=0.30)
    front_frame(3.30, front_y - 0.02, 1.24, 1.26, 2.48, concrete)
    box("predio_stairwell_divider", (2.40, 0.0, 4.55), (0.16, 5.88, 9.10), wall)
    # Apartment windows with air-conditioners and stained concrete sills.
    for z in (4.45, 7.40):
        for x in (-2.55, 0.15):
            apartment_window(x, front_y, z, 1.25, 1.55, iron, glass, ac)
    # Escadaria interna: 1o lance sobe ate o patamar do 2o andar; 2o lance sobe ao 3o (barricado no Godot).
    stair_run("predio_internal_flight_one", (3.30, -2.25), (3.30, 1.25), 0.12, 3.05, 14, 1.12, concrete, iron, 0.90)
    box("predio_internal_landing_one", (3.30, 2.05, 3.00), (1.50, 1.55, 0.22), concrete, 0.025)
    stair_run("predio_internal_flight_two", (3.30, 1.25), (3.30, -2.10), 3.15, 6.08, 14, 1.05, concrete, iron, 0.90)
    box("predio_internal_landing_two", (3.30, -2.50, 6.05), (1.50, 0.95, 0.22), concrete, 0.025)
    # Firefighter ladders sit flush against the right side wall, within the lot envelope.
    for y in (-0.55, -0.20):
        beam("predio_emergency_ladder_rail", (4.34, y, 0.35), (4.34, y, 8.70), 0.024, iron, 8)
    for z in np.arange(0.55, 8.65, 0.32):
        beam("predio_emergency_ladder_rung", (4.34, -0.55, float(z)), (4.34, -0.20, float(z)), 0.018, iron, 8)
    # Continuous floor bands and restrained balcony/utility details.
    for z in (3.0, 6.0, 8.92):
        box("floor_belt_course", (0, front_y - 0.045, z), (8.55, 0.09, 0.12), concrete)
    box("predio_roof_slab", (0, 0.0, 9.25), (9.0, 6.4, 0.30), roof)
    box("predio_parapet_front", (0, -3.10, 9.48), (9.0, 0.20, 0.24), wall)
    box("predio_parapet_back", (0, 3.10, 9.48), (9.0, 0.20, 0.24), wall)
    for x in (-4.40, 4.40):
        box("predio_parapet_side", (x, 0, 9.48), (0.20, 6.4, 0.24), wall)
    return (W, H, D)


def octagonal_prism(name, radius, z0, z1, material, sides=8):
    verts = []
    for z in (z0, z1):
        for i in range(sides):
            angle = math.tau * i / sides
            verts.append((radius * math.cos(angle), radius * math.sin(angle), z))
    faces = [tuple(range(sides - 1, -1, -1)), tuple(range(sides, 2 * sides))]
    for i in range(sides):
        j = (i + 1) % sides
        faces.append((i, j, sides + j, sides + i))
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def make_coreto():
    W, D, H = 5.4, 5.4, 4.4
    stone = mat("coreto_stone", (0.42, 0.39, 0.34), (0.20, 0.20, 0.20), (0.57, 0.51, 0.42), seed=121)
    iron = mat("coreto_iron", (0.08, 0.13, 0.17), metallic=0.72, seed=122)
    zinc = mat("coreto_zinc", (0.24, 0.29, 0.32), metallic=0.48, seed=123)
    tile = mat("coreto_roof_tiles", (0.36, 0.24, 0.18), seed=124)
    octagonal_prism("octagonal_platform", 2.28, 0.0, 0.85, stone, sides=8)
    octagonal_prism("platform_edge_course", 2.38, 0.72, 0.88, zinc, sides=8)
    # Eight tapered piers and iron panels form the raised pavilion perimeter.
    radius = 2.03
    points = []
    for i in range(8):
        a = math.pi / 8.0 + math.tau * i / 8.0
        points.append((radius * math.cos(a), radius * math.sin(a)))
    for i, (x, y) in enumerate(points):
        cyl("gazebo_column_foot", (x, y, 0.98), 0.14, 0.25, stone, vertices=24)
        beam("gazebo_turned_pillar", (x, y, 1.05), (x, y, 2.87), 0.065, stone, 20)
        cyl("gazebo_pillar_cap", (x, y, 2.84), 0.12, 0.13, zinc, vertices=20)
        nx, ny = points[(i + 1) % 8]
        # Slim guard rail and vertical iron pickets, leaving a wide stair opening at front.
        midx, midy = (x + nx) * 0.5, (y + ny) * 0.5
        front_edge = y < -1.5 and ny < -1.5
        if not front_edge:
            beam("gazebo_guard_toprail", (x, y, 1.62), (nx, ny, 1.62), 0.035, iron, 12)
            beam("gazebo_guard_bottomrail", (x, y, 0.98), (nx, ny, 0.98), 0.025, iron, 10)
            for t in (0.25, 0.50, 0.75):
                bx, by = x + (nx - x) * t, y + (ny - y) * t
                beam("gazebo_guard_picket", (bx, by, 1.0), (bx, by, 1.60), 0.016, iron, 8)
    # Octagonal hip roof from eave ring to a restrained capped peak.
    octagonal_prism("gazebo_eave_ring", 2.70, 2.86, 3.08, zinc, sides=8)
    for i in range(8):
        a = math.pi / 8.0 + math.tau * i / 8.0
        x = 2.67 * math.cos(a)
        y = 2.67 * math.sin(a)
        beam("gazebo_hip_rafter", (x, y, 3.05), (0.0, 0.0, 4.21), 0.045, zinc, 12)
    # A set of overlapping polygon courses gives the roof a crafted, not toy-like profile.
    for row in range(7):
        z = 3.12 + row * 0.15
        r = 2.48 * (1.0 - row / 8.0)
        octagonal_prism(f"gazebo_roof_course_{row}", r, z, z + 0.08, tile if row % 2 == 0 else zinc, sides=8)
    cyl("gazebo_finial_base", (0, 0, 4.28), 0.15, 0.10, zinc, vertices=20)
    beam("gazebo_finial", (0, 0, 4.29), (0, 0, 4.40), 0.045, iron, 12)
    # Three broad stone steps lead up to the pavilion from +Z in Godot, front -Y here.
    for i in range(3):
        tread = 0.22 * (i + 1)
        z = (i + 1) * 0.85 / 3.0 - 0.85 / 6.0
        box(f"coreto_front_step_{i+1}", (0, -1.95 - tread * 0.5, z), (1.65 + i * 0.18, tread, 0.85 / 3.0), stone, 0.025)
    return (W, H, D)


def cover_material(name, color, seed):
    shade = tuple(c * 0.45 for c in color)
    light = tuple(min(1.0, c * 1.20 + 0.05) for c in color)
    return mat(name, color, shade, light, seed=seed)


def make_banca():
    W, D, H = 3.2, 2.2, 2.5
    wall = mat("newsstand_painted_metal", (0.30, 0.27, 0.21), (0.14, 0.14, 0.12), (0.43, 0.37, 0.27), metallic=0.30, seed=131)
    steel = mat("newsstand_shutter", (0.23, 0.27, 0.30), metallic=0.58, seed=132)
    iron = mat("newsstand_iron", (0.09, 0.13, 0.16), metallic=0.72, seed=133)
    red = mat("newsstand_awning_red", (0.43, 0.14, 0.10), seed=134, stripe=True)
    cream = mat("newsstand_awning_cream", (0.62, 0.49, 0.34), seed=135, stripe=True)
    sign_bg = mat("newsstand_sign_bg", (0.08, 0.14, 0.19), seed=136)
    sign_ink = mat("newsstand_sign_ink", (0.77, 0.60, 0.34), seed=137)
    frame = mat("newsstand_magazine_frame", (0.13, 0.17, 0.20), metallic=0.38, seed=138)
    box("newsstand_floor", (0, 0, 0.055), (W, D, 0.11), mat("newsstand_floor_concrete", (0.25, 0.27, 0.28), seed=139))
    # Two solid side returns, rear panel, and an open service counter.
    box("newsstand_left_side", (-1.50, 0, 1.18), (0.20, 2.0, 2.36), wall, 0.025)
    box("newsstand_right_side", (1.50, 0, 1.18), (0.20, 2.0, 2.36), wall, 0.025)
    box("newsstand_back", (0, 0.91, 1.18), (3.0, 0.18, 2.36), steel)
    box("newsstand_counter", (0, -0.70, 0.98), (3.0, 0.54, 0.18), wall, 0.02)
    box("newsstand_counter_front", (0, -0.46, 0.55), (3.0, 0.12, 0.84), wall, 0.02)
    box("newsstand_header", (0, -0.92, 2.12), (3.0, 0.14, 0.38), wall, 0.02)
    # Security shutter detail across the front serving aperture.
    for x in (-1.25, 1.25):
        box("newsstand_front_post", (x, -0.95, 1.24), (0.12, 0.13, 1.40), iron)
    shutter(0, -0.90, 1.20, 2.34, 1.30, steel, iron, rib_count=12)
    # Magazines and newspapers arranged in stepped display rows with pixel-cluster covers.
    colors = ((0.47, 0.12, 0.10), (0.12, 0.28, 0.39), (0.48, 0.31, 0.10),
              (0.22, 0.34, 0.22), (0.42, 0.40, 0.34), (0.34, 0.16, 0.23))
    for i in range(9):
        x = -1.28 + i * 0.32
        c = colors[i % len(colors)]
        cover = cover_material(f"magazine_cover_{i%6}", c, 140 + i % 6)
        box("magazine_stack", (x, -0.78, 1.36), (0.26, 0.07, 0.44), cover, 0.008, rot=(0, 0, (i % 3 - 1) * 0.035))
        box("magazine_cover_band", (x, -0.825, 1.43), (0.20, 0.018, 0.08), sign_ink)
    for i in range(7):
        x = -1.18 + i * 0.36
        cover = cover_material(f"newspaper_cover_{i%6}", colors[(i + 2) % len(colors)], 150 + i % 6)
        box("newspaper_front_display", (x, -0.96, 1.70), (0.30, 0.035, 0.46), cover, 0.006)
    awning_stripes(3.15, -0.02, 2.30, 1.08, red, cream, "newsstand")
    pixel_sign("JORNAIS", 0.0, -1.03, 2.12, 2.5, 0.54, sign_bg, sign_ink, iron)
    for x in (-1.42, 1.42):
        box("newsstand_roof_corner", (x, 0.0, 2.42), (0.18, 2.0, 0.16), steel)
    box("newsstand_roof", (0, 0.0, 2.45), (3.2, 2.2, 0.10), steel, 0.015)
    return (W, H, D)


BUILDERS = {
    "building_padaria": make_padaria,
    "building_bar": make_bar,
    "building_casa_terrea": make_casa_terrea,
    "building_sobrado": make_sobrado,
    "building_predio_escada": make_predio_escada,
    "plaza_coreto": make_coreto,
    "plaza_banca": make_banca,
}

EXPECTED = {
    "building_padaria": (8.5, 4.6, 6.0),
    "building_bar": (8.0, 4.4, 6.0),
    "building_casa_terrea": (8.0, 3.8, 6.2),
    "building_sobrado": (8.0, 6.6, 6.2),
    "building_predio_escada": (9.0, 9.6, 6.4),
    "plaza_coreto": (5.4, 4.4, 5.4),
    "plaza_banca": (3.2, 2.5, 2.2),
}


def uv_project_all():
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.cube_project(cube_size=3.2)
        bpy.ops.object.mode_set(mode="OBJECT")


def bounds(objects):
    points = []
    for obj in objects:
        if obj.type == "MESH":
            points.extend(obj.matrix_world @ Vector(corner) for corner in obj.bound_box)
    minimum = [min(point[i] for point in points) for i in range(3)]
    maximum = [max(point[i] for point in points) for i in range(3)]
    return minimum, maximum


def render_preview(name, width, depth, height):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 24
    scene.render.resolution_x, scene.render.resolution_y = 900, 650
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = os.path.join(PREVIEW, name + ".png")
    scene.render.film_transparent = False
    scene.world.color = (0.035, 0.045, 0.065)
    scene.view_settings.view_transform = "AgX"
    bpy.ops.object.camera_add(location=(width * 0.88, -depth * 1.65, height * 1.18))
    camera = bpy.context.object
    camera.name = "preview_camera"
    target = Vector((0, 0, height * 0.48))
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = max(width * 1.62, depth * 2.15, height * 1.50)
    scene.camera = camera
    for name_l, loc, energy, size, color in (
        ("cool_key", (2.0, -6.0, height + 4.0), 1250, 7.0, (0.48, 0.64, 1.0)),
        ("warm_fill", (-5.0, -1.5, height * 0.70), 680, 5.0, (1.0, 0.58, 0.32)),
        ("rim", (0.0, 4.0, height + 2.0), 900, 4.5, (0.36, 0.58, 1.0)),
    ):
        bpy.ops.object.light_add(type="AREA", location=loc)
        light = bpy.context.object
        light.name = name_l
        light.data.energy = energy
        light.data.shape = "DISK"
        light.data.size = size
        light.data.color = color
        light.rotation_euler = (target - light.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.render.render(write_still=True)
    print("PREVIEW:", scene.render.filepath)


def build_one(name, render=True):
    reset_scene()
    nominal = BUILDERS[name]()
    uv_project_all()
    lo, hi = bounds(bpy.context.scene.objects)
    expected = EXPECTED[name]
    # Blender axes map to the requested GLTF order as X, Z-height, Y-depth.
    got = (hi[0] - lo[0], hi[2] - lo[2], hi[1] - lo[1])
    error = tuple(round(got[i] - expected[i], 3) for i in range(3))
    print("BOUNDS", name, "GLTF XYZ", tuple(round(v, 3) for v in got),
          "offset", error, "Blender minimum", tuple(round(v, 3) for v in lo), "nominal", nominal)
    if abs(lo[2]) > 0.02:
        raise RuntimeError(f"{name}: floor pivot is offset ({lo[2]:.3f})")
    if any(abs(got[i] - expected[i]) > 0.035 for i in range(3)):
        raise RuntimeError(f"{name}: dimensions exceed tolerance, got {got}, expected {expected}")
    bpy.ops.object.select_all(action="DESELECT")
    mesh_objects = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    for obj in mesh_objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = mesh_objects[0]
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    path = os.path.join(OUT, name + ".glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True,
                              export_yup=True, export_apply=True)
    print("EXPORTED:", path)
    if render:
        render_preview(name, expected[0], expected[2], expected[1])


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    no_render = "--no-render" in args
    selected = [arg for arg in args if arg in BUILDERS]
    for key in selected or list(BUILDERS):
        build_one(key, render=not no_render)

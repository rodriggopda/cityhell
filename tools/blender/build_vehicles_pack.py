# Gera os 4 veiculos definitivos low-poly (Gol, Uno, Kombi, moto) e as variacoes de textura hi-bit.
# Uso: Blender --background --python tools/blender/build_vehicles_pack.py
# Saidas: assets/models/vehicles/*.glb e assets/textures/vehicles/<veiculo>_<cor>_<estado>.png
# Blender: X = comprimento (frente em +X), Y = largura, Z = altura. O export converte para Y para cima.
# Rodas sao objetos separados (wheel_fl, wheel_fr, wheel_rl, wheel_rr e wheel_front, wheel_rear na moto)
# com pivo no eixo. Faroleis e lanternas ficam nos materiais "headlights" e "taillights".
# UV: projecao planar a 64 px/m numa textura 512x256 (metade de baixo = vertical, metade de cima = horizontal).
# Cores: so assets/textures/materials/palette.json (car_*, rust_*, metal_*, asphalt_*, concrete_*). Sem ruido aleatorio na lataria.
import json
import math
import os
import struct
import zlib

import bmesh
import bpy
import numpy as np
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "models", "vehicles")
TEX = os.path.join(ROOT, "assets", "textures", "vehicles")
W, H = 512, 256
PPM = 64.0

with open(os.path.join(ROOT, "assets", "textures", "materials", "palette.json")) as f:
    PAL = {k: tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) for k, v in json.load(f)["colors"].items()}

# Cor do nome de textura: (tinta base, tom de sombra para frestas e vincos), sempre da paleta oficial
PAINT = {
    "branco": ("car_white", "concrete_warm"),
    "prata": ("car_silver", "metal_light"),
    "azul": ("car_blue", "night_ink"),
    "vermelho": ("car_red", "rust_dark"),
}
PALETTES = tuple(PAINT)
KOMBI_LOWER = dict(PAINT, branco=("plaster_yellow_mid", "plaster_cream_shadow"))
STATES = ("inteiro", "batido", "enferrujado", "abandonado")
# dirt: altura da banda de sujeira (m), dents/prim/scratch: amassados, raspados ate o primer e riscos,
# rust: alcance da ferrugem a partir das bordas (px), streaks: escorridos longos, drip: escorrido da macaneta (px)
STATE_FX = {
    "inteiro": dict(dirt=0.10, dents=0, prim=0, scratch=0, rust=0.0, streaks=0, drip=6, moss=False),
    "batido": dict(dirt=0.14, dents=5, prim=2, scratch=7, rust=0.0, streaks=2, drip=8, moss=False),
    "enferrujado": dict(dirt=0.20, dents=2, prim=1, scratch=4, rust=2.2, streaks=5, drip=12, moss=False),
    "abandonado": dict(dirt=0.34, dents=4, prim=2, scratch=6, rust=3.8, streaks=10, drip=16, moss=True),
}
# Elementos pintados por veiculo (metros, eixo x do carro): L comprimento, wmax meia largura, hlines vincos horizontais,
# seams frestas de porta, stripe friso (z0, z1, cor), handle macanetas, hood (x0, x1, meia largura),
# axles (x, raio da cava, z do centro), roof (x, meio comprimento, meia largura), dirt0 base da sujeira
SPECS = {
    "gol": dict(L=3.97, wmax=0.82, belt=0.92, hlines=[0.92], seams=[0.30, -0.80, -1.80], seam_z=(0.25, 1.40), stripe=(0.50, 0.58, "night_ink"),
                handle=[0.05, -0.55], hood=(0.85, 1.92, 0.62), axles=[(1.24, 0.36, 0.29), (-1.23, 0.36, 0.29)], roof=(-0.3, 0.55, 0.45),
                two_tone=None, dirt0=0.0, dent_box=((-1.5, 1.4), (0.30, 0.85))),
    "uno": dict(L=3.69, wmax=0.775, belt=0.92, hlines=[0.92], seams=[0.25, -0.78, -1.62], seam_z=(0.25, 1.40), stripe=(0.46, 0.56, "night_ink"),
                handle=[0.02, -0.52], hood=(0.66, 1.80, 0.60), axles=[(1.18, 0.35, 0.28), (-1.18, 0.35, 0.28)], roof=(-0.4, 0.60, 0.50),
                two_tone=None, dirt0=0.0, dent_box=((-1.4, 1.3), (0.30, 0.85))),
    "kombi": dict(L=4.5, wmax=0.86, belt=1.05, hlines=[1.05], seams=[1.90, 0.95, -0.45, -1.50], seam_z=(0.25, 1.90), stripe=(0.62, 0.68, "metal_light"),
                  handle=[1.20, 0.75, -0.30], hood=(1.95, 2.20, 0.70), axles=[(1.38, 0.40, 0.33), (-1.02, 0.40, 0.33)], roof=(-0.1, 1.40, 0.60),
                  two_tone=1.05, dirt0=0.0, dent_box=((-1.7, 1.6), (0.30, 0.95))),
    "moto": dict(L=2.07, wmax=0.16, belt=0.0, hlines=[0.49, 0.56, 0.62, 0.64, 0.73], seams=[0.50, 0.02, -0.10, -0.42, -0.84], seam_z=(0.45, 1.0),
                 stripe=(0.0, 0.0, "night_ink"), handle=[], hood=(0.0, 0.0, 0.0), axles=[], roof=None, two_tone=None, dirt0=0.46,
                 dent_box=((-0.35, 0.15), (0.50, 0.70))),
}


# ------------------------------------------------------------------ texturas

def save_png(path, arr):
    h, w, _ = arr.shape
    raw = b"".join(b"\x00" + arr[y].tobytes() for y in range(h))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


IMPORT_PARAMS = """[remap]

importer="texture"
type="CompressedTexture2D"

[params]

compress/mode=0
mipmaps/generate=true
process/fix_alpha_border=true
detect_3d/compress_to=1
"""


def blob(cx, cy, rx, ry, ph=0.0, tilt=0.0):
    # Forma irregular deterministica (elipse com raio modulado), usada em amassados e raspados
    yy, xx = np.mgrid[0:H, 0:W]
    dx, dy = xx - cx, yy - cy
    ca, sa = math.cos(tilt), math.sin(tilt)
    u, v = (dx * ca + dy * sa) / rx, (-dx * sa + dy * ca) / ry
    th = np.arctan2(v, u)
    return np.sqrt(u * u + v * v) <= 1.0 + 0.2 * np.sin(3 * th + ph) + 0.1 * np.sin(5 * th + ph * 2)


def erode(m):
    return m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)


def dist(mask, maxd):
    # Distancia ate a mascara de bordas por propagacao em 8 vizinhos
    d = np.full(mask.shape, float(maxd + 1), np.float32)
    d[mask] = 0
    for _ in range(maxd):
        best = d.copy()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx or dy:
                    best = np.minimum(best, np.roll(d, (dy, dx), (0, 1)) + (1.414 if dx and dy else 1.0))
        d = best
    return d


class Frame:
    # Campos geometricos do atlas de um veiculo: zonas, coordenadas em metros e mascara de bordas
    def __init__(self, name):
        sp = SPECS[name]
        self.sp = sp
        yy, xx = np.mgrid[0:H, 0:W]
        self.yy, self.xx = yy, xx
        self.vz = yy >= 128
        self.z = (255.5 - yy) / PPM
        self.xm = ((xx + 0.5) / W - 0.5) * 8.0
        self.ym = (127.5 - yy) / PPM - 1.0
        self.side = self.vz & (xx >= 112) & (xx <= 400)
        front = self.vz & (xx < 112)
        self.s = np.where(self.side, self.xm, np.where(front, (xx + 0.5 - 61.44) / PPM, (xx + 0.5 - 450.56) / PPM))
        half = 0.5 / PPM + 1e-4
        z, xm, ym, side = self.z, self.xm, self.ym, self.side
        self.row = lambda z0: np.abs(z - z0) < half
        self.col = lambda x0: np.abs(xm - x0) < half
        self.well = np.zeros((H, W), bool)
        self.ring = np.zeros((H, W), bool)
        self.lip = np.zeros((H, W), bool)
        for x0, ra, zc in sp["axles"]:
            dd = np.hypot(xm - x0, z - zc)
            self.well |= side & (dd < ra)
            self.ring |= side & (np.abs(dd - ra) < 1.0 / PPM)
            self.lip |= side & (dd >= ra) & (dd < ra + 1.2 / PPM)
        # Area realmente usada pelo modelo: so ali existem bordas de verdade
        aL, aW = sp["L"] / 2, sp["wmax"]
        used_side = side & (np.abs(xm) <= aL)
        used_end = self.vz & ~side & (np.abs(self.s) <= aW)
        used_top = (~self.vz) & (np.abs(ym) <= aW) & (np.abs(xm) <= aL)
        ev = self.ring | ((used_side | used_end) & (z < 3.0 / PPM))
        for z0 in sp["hlines"]:
            ev |= used_side & self.row(z0)
        for x0 in sp["seams"]:
            ev |= used_side & self.col(x0) & (z >= sp["seam_z"][0]) & (z <= sp["seam_z"][1])
        if sp["stripe"][1] > 0:
            ev |= used_side & (self.row(sp["stripe"][0]) | self.row(sp["stripe"][1]))
        ev |= (used_side & (np.abs(xm) > aL - 2.0 / PPM)) | (used_end & (np.abs(self.s) > aW - 0.05))
        h0, h1, hy = sp["hood"]
        self.hood_line = (~self.vz) & (((np.abs(xm - h0) < half) & (np.abs(ym) < hy)) | ((np.abs(np.abs(ym) - hy) < half) & (xm > h0) & (xm < h1)))
        eh = self.hood_line | (used_top & ((np.abs(ym) > aW - 0.05) | (np.abs(xm) > aL - 0.08)))
        self.edges = (ev | eh) & ~self.well
        self.d = dist(self.edges, 10)


def tuft(img, x, y, seed):
    # Musgo em tufos finos que nascem da base da lataria
    for i, dx in enumerate((-2, 0, 2)):
        hgt = 5 + (hsh(seed, i) % 5)
        for k in range(hgt):
            c = "foliage_dark" if k == 0 else ("foliage_light" if k >= hgt - 2 else "foliage_mid")
            img[y - k, x + dx + (k % 3 - 1) * (i - 1)] = PAL[c]


def hsh(a, b=0, c=0):
    return ((a * 73856093) ^ (b * 19349663) ^ (c * 83492791)) & 0xFFFF


def paint_texture(name, pal, state, fr, seed):
    # Cada pixel vem da paleta oficial: sujeira de baixo para cima, ferrugem so em bordas, amassados limpos
    sp, st = fr.sp, STATE_FX[state]
    rng = np.random.default_rng(seed)
    yy, xx, z, xm, ym, vz, side = fr.yy, fr.xx, fr.z, fr.xm, fr.ym, fr.vz, fr.side
    base, shade = (KOMBI_LOWER if name == "kombi" else PAINT)[pal]
    img = np.zeros((H, W, 3), np.uint8)
    img[:] = PAL[base]

    def put(m, c):
        img[m] = PAL[c]

    if sp["two_tone"] is not None:
        put((vz & (z >= sp["two_tone"])) | ((~vz) & (xm > -2.05) & (xm < 1.9)), "car_white")
        put(vz & fr.row(sp["two_tone"]), shade)

    # Sujeira de baixo para cima: banda irregular na base, halo ao redor das caixas de roda
    depth = sp["dirt0"] + st["dirt"] + 0.035 * np.sin(5.3 * fr.s) + 0.02 * np.sin(13.1 * fr.s + 1.0) - z
    for x0, ra, zc in sp["axles"]:
        depth = np.where(side, np.maximum(depth, ra + 0.05 + st["dirt"] * 0.6 - np.hypot(xm - x0, z - zc)), depth)
    put(vz & (depth > 0.05), "asphalt_light")
    put(vz & (depth > 0.01) & (depth <= 0.05) & ((xx + yy) % 2 == 0), "asphalt_light")
    put(vz & (depth > -0.04) & (depth <= 0.01) & (xx % 2 == 0) & (yy % 2 == 0), "concrete_shadow")
    put(fr.well, "asphalt_dark")
    put(fr.lip, "asphalt_mid")

    # Vincos, frestas, friso, macanetas e capo
    for z0 in sp["hlines"]:
        put(side & fr.row(z0) & ~fr.well, shade)
    for x0 in sp["seams"]:
        put(side & fr.col(x0) & (z >= sp["seam_z"][0]) & (z <= sp["seam_z"][1]) & ~fr.well, shade)
    z0, z1, sc = sp["stripe"]
    if z1 > 0:
        put(side & (z >= z0) & (z < z1) & ~fr.well, sc)
    put(fr.hood_line, shade)
    belt_row = int(round(256 - sp["belt"] * PPM))
    dripc = "rust_mid" if state in ("enferrujado", "abandonado") else "concrete_shadow"
    for hx in sp["handle"]:
        col = int((hx / 8 + 0.5) * W)
        put(side & (np.abs(xm - hx) < 0.07) & (z > sp["belt"] - 0.13) & (z < sp["belt"] - 0.08), "asphalt_dark")
        img[belt_row + 9:belt_row + 9 + st["drip"], col] = PAL[dripc]
    if sp["axles"] and st["streaks"]:
        for k, x0 in enumerate(np.linspace(-sp["L"] / 2 + 0.4, sp["L"] / 2 - 0.4, st["streaks"])):
            col = int(((x0 + (hsh(k, 3) % 9 - 4) * 0.02) / 8 + 0.5) * W)
            img[belt_row + 2:belt_row + 2 + 12 + hsh(k, 5) % 24, col] = PAL[dripc]

    # Amassados limpos: aro de sombra no canto superior esquerdo e, nos mais fundos, raspado ate o primer
    bx, bz = sp["dent_box"]
    for i in range(st["dents"]):
        px_, py_ = (rng.uniform(*bx) / 8 + 0.5) * W, 256 - rng.uniform(*bz) * PPM
        rx, ry = rng.uniform(6, 13), rng.uniform(4, 8)
        m = blob(px_, py_, rx, ry, i * 1.3, rng.uniform(-0.4, 0.4)) & side & ~fr.well
        put(m & ~np.roll(m, (2, 2), (0, 1)), shade)
        if i < st["prim"]:
            m2 = blob(px_ + 2, py_ + 1, rx * 0.5, ry * 0.5, i) & m
            put(m2, "metal_mid")
            put(m2 & ~np.roll(m2, (1, 1), (0, 1)), "metal_light")
            if st["rust"] > 0:
                put(m2 & ~np.roll(m2, (-1, -1), (0, 1)), "rust_dark")
    for i in range(st["scratch"]):
        x0, y0 = (rng.uniform(*bx) / 8 + 0.5) * W, 256 - rng.uniform(*bz) * PPM
        x1, y1 = x0 + rng.uniform(10, 24), y0 + rng.uniform(-3, 3)
        n = int(max(abs(x1 - x0), abs(y1 - y0)))
        for t in range(n + 1):
            ix, iy = int(x0 + (x1 - x0) * t / n), int(y0 + (y1 - y0) * t / n)
            if side[iy, ix] and not fr.well[iy, ix]:
                img[iy, ix] = PAL["rust_dark" if (t == n and st["rust"] > 0) else "metal_light"]

    # Sujeira acumulada nas bordas do capo e do teto (calha), so nos estados velhos
    if state in ("enferrujado", "abandonado"):
        lim = 1 if state == "enferrujado" else 3
        put((~vz) & (fr.d <= lim), "concrete_shadow")

    # Ferrugem nasce nas bordas: frestas, vincos, friso, caixa de roda e quinas. Os cortes do senoide quebram a borda em trechos
    if st["rust"] > 0:
        wv = (np.sin(xx * 0.55) + np.sin(yy * 0.45 + xx * 0.17)) / 2.0
        reach = st["rust"] * (0.35 + 0.85 * wv) + np.where(vz, st["rust"] * 0.6 * np.clip(1.0 - z / 0.35, 0, 1), 0.0)
        ok = ~fr.well
        put(ok & (reach > 0.6) & (fr.d <= reach), "rust_light")
        put(ok & (reach > 0.6) & (fr.d <= reach * 0.72), "rust_mid")
        put(ok & (reach > 0.6) & (fr.d <= reach * 0.40), "rust_dark")

    # Abandonado: tinta descascada no capo e no teto (primer exposto, bordas enferrujadas) e musgo na base
    if state == "abandonado":
        spots = []
        if sp["hood"][1] > 0:
            spots.append(((sp["hood"][0] + sp["hood"][1]) / 2, 0.0, (sp["hood"][1] - sp["hood"][0]) * PPM * 0.28, sp["hood"][2] * PPM * 0.35))
        if sp["roof"]:
            spots.append((sp["roof"][0], 0.0, sp["roof"][1] * PPM * 0.45, sp["roof"][2] * PPM * 0.45))
        for i, (cx, cy, rx, ry) in enumerate(spots):
            m = blob((cx / 8 + 0.5) * W, 127.5 - (cy + 1) * PPM, rx, ry, i * 2.1, 0.3) & ~vz
            put(m, "rust_dark")
            put(erode(m), "rust_mid")
            inner = erode(erode(m))
            put(inner, "metal_mid")
            put(inner & ((xx + yy) % 9 == 0), "metal_light")
        if sp["axles"]:
            for k in range(int(sp["L"] / 0.55)):
                x0 = -sp["L"] / 2 + 0.3 + k * 0.55 + (hsh(k, 2) % 5) * 0.02
                if any(abs(x0 - ax) < ra + 0.05 for ax, ra, _ in sp["axles"]):
                    continue
                tuft(img, int((x0 / 8 + 0.5) * W), 253, k)
    return img


def build_textures():
    os.makedirs(TEX, exist_ok=True)
    count, bad = 0, 0
    pal_set = set(PAL.values())
    for vi, name in enumerate(SPECS):
        fr = Frame(name)
        for pi, pal in enumerate(PALETTES):
            for si, st in enumerate(STATES):
                path = os.path.join(TEX, "%s_%s_%s.png" % (name, pal, st))
                img = paint_texture(name, pal, st, fr, 1000 + vi * 100 + pi * 10 + si)
                bad += len({tuple(int(v) for v in c) for c in img.reshape(-1, 3)} - pal_set)
                save_png(path, img)
                if not os.path.exists(path + ".import"):
                    with open(path + ".import", "w") as f:
                        f.write(IMPORT_PARAMS)
                count += 1
    print("TEXTURAS", count, "FORA_DA_PALETA", bad)

# ------------------------------------------------------------------ materiais e primitivas

MATS = {}


def mat(name, color, rough=0.8, metal=0.0, texture=None):
    if name not in MATS:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.node_tree.nodes.clear()
        b = m.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
        out = m.node_tree.nodes.new("ShaderNodeOutputMaterial")
        m.node_tree.links.new(b.outputs["BSDF"], out.inputs["Surface"])
        b.inputs["Base Color"].default_value = (*color, 1.0)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        if texture is not None:
            t = m.node_tree.nodes.new("ShaderNodeTexImage")
            t.image = bpy.data.images.load(texture)
            t.interpolation = "Closest"
            m.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
        MATS[name] = m
    return MATS[name]


def make_mats(tex_name):
    path = os.path.join(TEX, tex_name)
    return dict(
        paint=mat("paint", (1, 1, 1), 0.82, 0.0, path),
        glass=mat("glass", (0.05, 0.08, 0.11), 0.30),
        trim=mat("trim", (0.07, 0.07, 0.08), 0.92),
        tire=mat("tire", (0.03, 0.03, 0.03), 0.95),
        rim=mat("rim", (0.42, 0.44, 0.45), 0.7),
        chrome=mat("chrome", (0.60, 0.62, 0.63), 0.55, 0.4),
        head=mat("headlights", (1.0, 0.93, 0.72), 0.35),
        tail=mat("taillights", (0.62, 0.05, 0.04), 0.45),
        plate=mat("plate", (0.70, 0.70, 0.66), 0.8),
        engine=mat("engine", (0.28, 0.28, 0.30), 0.7, 0.3),
        seat=mat("seat", (0.05, 0.05, 0.06), 0.95),
        indicator=mat("indicator", (0.80, 0.42, 0.06), 0.5),
    )


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()


def activate(ob):
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)


def put(ob, name, m):
    ob.name = name
    ob.data.name = name
    ob.data.materials.append(m)
    return ob


def box(name, center, size, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center, rotation=rot)
    ob = bpy.context.active_object
    ob.scale = size
    bpy.ops.object.transform_apply(scale=True)
    return put(ob, name, m)


def cyl(name, center, radius, depth, m, rot=(0, 0, 0), segs=10):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=radius, depth=depth, location=center, rotation=rot)
    return put(bpy.context.active_object, name, m)


def cyl_between(name, a, b, radius, m, segs=6):
    a, b = Vector(a), Vector(b)
    d = b - a
    ob = cyl(name, (a + b) / 2.0, radius, d.length, m, segs=segs)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = d.to_track_quat("Z", "Y")
    return ob


def chamfer(ob, width=0.03):
    activate(ob)
    md = ob.modifiers.new("b", "BEVEL")
    md.width = width
    md.segments = 1
    md.limit_method = "ANGLE"
    bpy.ops.object.modifier_apply(modifier="b")
    return ob


def make_wheel(name, center, radius, width, M, segs=16, spokes=False):
    # Pneu + aro + cubo num so objeto, com pivo exatamente no eixo da roda
    rot = (math.pi / 2, 0, 0)
    tire = cyl(name, center, radius, width, M["tire"], rot, segs)
    activate(tire)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    parts = [cyl(name + "_aro", center, radius * 0.64, width + 0.02, M["rim"], rot, segs),
             cyl(name + "_cubo", center, radius * 0.22, width + 0.05, M["chrome"], rot, 8)]
    if spokes:
        for k in range(3):
            a = k * math.pi / 3
            parts.append(box("%s_raio%d" % (name, k), center, (radius * 1.5, width * 0.5, 0.018), M["chrome"], rot=(0, -a, 0)))
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    tire.select_set(True)
    bpy.context.view_layer.objects.active = tire
    bpy.ops.object.join()
    return tire


# ------------------------------------------------------------------ carroceria carro

def ring(st):
    # Seccao transversal (y, z): 9 pontos do lado direito, do fundo ate o teto, mais o espelho esquerdo
    x, zb, zbelt, zroof, wmax, wg, wr, fg = st[:8]
    p0, p1 = (0, zb), (wmax * 0.82, zb)
    p2, p3 = (wmax, zb + 0.22 * (zbelt - zb)), (wmax * 0.985, zbelt)
    if zroof > zbelt + 0.02:
        p4 = (wg, zbelt + 0.02)
        p5 = (wr, zroof - 0.05)
        p4g = (wg + (wr - wg) * fg, p4[1] + (p5[1] - p4[1]) * fg)
        p6, p7 = (wr * 0.8, zroof), (0, zroof)
    else:
        p4, p4g, p5 = (wmax * 0.95, zbelt + 0.015), (wmax * 0.85, zbelt + 0.03), (wmax * 0.70, zbelt + 0.05)
        p6, p7 = (wmax * 0.40, zbelt + 0.065), (0, zbelt + 0.07)
    right = [p0, p1, p2, p3, p4, p4g, p5, p6, p7]
    left = [(-y, z) for y, z in (p6, p5, p4g, p4, p3, p2, p1)]
    return [(x, y, z) for y, z in right + left]


def loft_body(name, stations, pillars, M):
    rings = [ring(st) for st in stations]
    n = len(rings[0])
    verts = [v for rg in rings for v in rg]
    faces, mids = [], []
    for i in range(len(rings) - 1):
        ka, kb = stations[i][8], stations[i + 1][8]
        for j in range(n):
            k = (j + 1) % n
            faces.append([i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j])
            g = 0
            if j in (6, 7, 8, 9) and ((ka == "ws0" and kb == "ws") or (kb == "rearglass" and ka in ("cabin", "rearglass"))):
                g = 1
            if j in (4, 11) and ka in ("ws", "cabin", "rearglass") and kb in ("cabin", "rearglass") and i not in pillars:
                g = 1
            mids.append(g)
    faces.append(list(range(n)))
    mids.append(0)
    faces.append([(len(rings) - 1) * n + j for j in range(n - 1, -1, -1)])
    mids.append(0)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(M["paint"])
    ob.data.materials.append(M["glass"])
    for pg, mi in zip(ob.data.polygons, mids):
        pg.material_index = mi
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    return ob


def cut_arch(body, x, wmax, z, r):
    for side in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=r, depth=0.5, location=(x, side * 0.77, z), rotation=(math.pi / 2, 0, 0))
        cutter = bpy.context.active_object
        activate(body)
        md = body.modifiers.new("arco", "BOOLEAN")
        md.operation = "DIFFERENCE"
        md.solver = "EXACT"
        md.object = cutter
        bpy.ops.object.modifier_apply(modifier="arco")
        bpy.data.objects.remove(cutter, do_unlink=True)


def car_wheels(xs, wmax, radius, width, M):
    # Retorna os 4 objetos de roda (fl, fr, rl, rr) e cria o forro escuro dentro de cada cava
    names = {(0, 1): "wheel_fl", (0, -1): "wheel_fr", (1, 1): "wheel_rl", (1, -1): "wheel_rr"}
    objs, liners = [], []
    yc = wmax - 0.02 - width / 2.0
    for i, x in enumerate(xs):
        for side in (1, -1):
            objs.append(make_wheel(names[(i, side)], (x, side * yc, radius), radius, width, M))
            liners.append(cyl("forro", (x, side * 0.56, radius + 0.06), radius, 0.02, M["trim"], (math.pi / 2, 0, 0), 12))
    return objs, liners


def car_lights(x_front, x_rear, y_head, z_head, size_head, y_tail, z_tail, size_tail, M):
    for s in (-1, 1):
        box("farol", (x_front, s * y_head, z_head), size_head, M["head"])
        box("lanterna", (x_rear, s * y_tail, z_tail), size_tail, M["tail"])


def finish_body(name, wheels):
    # Junta tudo menos as rodas num so objeto "body", projeta UV a 64 px/m, endurece as quinas e triangula
    others = [o for o in bpy.context.scene.objects if o.type == "MESH" and o not in wheels]
    bpy.ops.object.select_all(action="DESELECT")
    for o in others:
        o.select_set(True)
    bpy.context.view_layer.objects.active = others[0]
    bpy.ops.object.join()
    body = bpy.context.active_object
    body.name = "body"
    body.data.name = "body"
    for ob in [body] + list(wheels):
        project_uvs(ob)
        finalize_mesh(ob)
    return body


def project_uvs(ob):
    me = ob.data
    layer = me.uv_layers.new(name="UVMap") if not me.uv_layers else me.uv_layers[0]
    for poly in me.polygons:
        n = poly.normal
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if abs(n.z) >= 0.75:
                uv = (co.x / 8.0 + 0.5, 0.5 + (co.y + 1.0) / 4.0)
            elif abs(n.x) > 0.6 and abs(n.x) > abs(n.y):
                uv = ((0.12 if n.x > 0 else 0.88) + co.y / 8.0, co.z / 4.0)
            else:
                uv = (co.x / 8.0 + 0.5, co.z / 4.0)
            layer.data[li].uv = uv


def finalize_mesh(ob):
    activate(ob)
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    md = ob.modifiers.new("es", "EDGE_SPLIT")
    md.split_angle = math.radians(40)
    bpy.ops.object.modifier_apply(modifier="es")
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def texel_density(ob):
    # Confere 64 px/m: media de sqrt(area_uv_em_pixels / area_mundo) nas faces de pintura (xadrez analitico)
    me = ob.data
    layer = me.uv_layers[0]
    vals = []
    for poly in me.polygons:
        if me.materials[poly.material_index].name != "paint" or poly.area < 0.01:
            continue
        uvs = [layer.data[li].uv for li in poly.loop_indices]
        a = 0.0
        for k in range(len(uvs)):
            u0, u1 = uvs[k], uvs[(k + 1) % len(uvs)]
            a += u0[0] * u1[1] - u1[0] * u0[1]
        vals.append(math.sqrt(abs(a) * 0.5 * W * H / poly.area))
    return (sum(vals) / len(vals), min(vals), max(vals)) if vals else (0, 0, 0)


def export(name, wheels):
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    path = os.path.join(OUT, name + ".glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True)
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    tris = {}
    for o in objs:
        tris[o.name] = len(o.data.polygons)
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo, hi = Vector(map(min, lo, w)), Vector(map(max, hi, w))
    body = bpy.data.objects["body"]
    td = texel_density(body)
    print("EXPORT %s dim X/Y/Z = %s min z = %.2f tris = %d %s texel/m medio %.1f min %.1f max %.1f" % (
        path, tuple(round(v, 2) for v in (hi - lo)), lo.z, sum(tris.values()), tris, td[0], td[1], td[2]))
    preview(name)


def preview(name):
    # Prévia opcional (VEH_PREVIEW=1) para iterar no Blender sem abrir o Godot
    if not os.environ.get("VEH_PREVIEW"):
        return
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.resolution_x, sc.render.resolution_y = 900, 560
    sc.display.shading.color_type = "MATERIAL"
    sc.display.shading.light = "STUDIO"
    bpy.ops.object.camera_add(location=(5.2, -5.2, 3.2))
    cam = bpy.context.active_object
    cam.rotation_euler = (math.radians(68), 0, math.radians(45))
    sc.camera = cam
    sc.render.filepath = "/tmp/veh_%s.png" % name
    bpy.ops.render.render(write_still=True)


# ------------------------------------------------------------------ carros

#  (x, zb, zbelt, zroof, wmax, wg, wr, fg, tipo)
GOL = [
    (1.985, 0.40, 0.58, 0.58, 0.72, 0, 0, 0, "body"),
    (1.94, 0.24, 0.76, 0.76, 0.81, 0, 0, 0, "body"),
    (1.45, 0.22, 0.88, 0.88, 0.82, 0, 0, 0, "body"),
    (0.80, 0.22, 0.92, 0.92, 0.82, 0, 0, 0, "ws0"),
    (0.38, 0.22, 0.92, 1.40, 0.82, 0.76, 0.58, 0.85, "ws"),
    (0.10, 0.22, 0.92, 1.42, 0.82, 0.76, 0.60, 0.85, "cabin"),
    (-0.78, 0.22, 0.92, 1.42, 0.82, 0.76, 0.60, 0.85, "cabin"),
    (-0.90, 0.22, 0.92, 1.42, 0.82, 0.76, 0.60, 0.85, "cabin"),
    (-1.25, 0.22, 0.92, 1.38, 0.82, 0.76, 0.59, 0.85, "rearglass"),
    (-1.80, 0.22, 0.92, 1.05, 0.81, 0.75, 0.56, 0.85, "rearglass"),
    (-1.94, 0.24, 0.90, 0.90, 0.79, 0, 0, 0, "body"),
    (-1.985, 0.40, 0.78, 0.78, 0.74, 0, 0, 0, "body"),
]
UNO = [
    (1.845, 0.42, 0.62, 0.62, 0.70, 0, 0, 0, "body"),
    (1.80, 0.24, 0.74, 0.74, 0.77, 0, 0, 0, "body"),
    (1.30, 0.22, 0.86, 0.86, 0.775, 0, 0, 0, "body"),
    (0.62, 0.22, 0.92, 0.92, 0.775, 0, 0, 0, "ws0"),
    (0.22, 0.22, 0.93, 1.42, 0.775, 0.73, 0.58, 0.85, "ws"),
    (0.00, 0.22, 0.93, 1.43, 0.775, 0.73, 0.59, 0.85, "cabin"),
    (-0.70, 0.22, 0.93, 1.43, 0.775, 0.73, 0.59, 0.85, "cabin"),
    (-0.82, 0.22, 0.93, 1.43, 0.775, 0.73, 0.59, 0.85, "cabin"),
    (-1.35, 0.22, 0.93, 1.42, 0.775, 0.73, 0.58, 0.85, "cabin"),
    (-1.52, 0.22, 0.93, 1.38, 0.77, 0.72, 0.57, 0.85, "rearglass"),
    (-1.74, 0.22, 0.93, 1.00, 0.76, 0.71, 0.55, 0.85, "rearglass"),
    (-1.80, 0.24, 0.90, 0.90, 0.75, 0, 0, 0, "body"),
    (-1.845, 0.42, 0.78, 0.78, 0.71, 0, 0, 0, "body"),
]
KOMBI = [
    (2.25, 0.40, 1.00, 1.00, 0.76, 0, 0, 0, "body"),
    (2.21, 0.26, 1.04, 1.04, 0.85, 0, 0, 0, "body"),
    (2.12, 0.24, 1.06, 1.06, 0.86, 0, 0, 0, "ws0"),
    (1.96, 0.24, 1.06, 1.88, 0.86, 0.84, 0.74, 0.62, "ws"),
    (1.80, 0.24, 1.06, 1.95, 0.86, 0.84, 0.76, 0.62, "cabin"),
    (0.98, 0.24, 1.06, 1.95, 0.86, 0.84, 0.76, 0.62, "cabin"),
    (0.90, 0.24, 1.06, 1.95, 0.86, 0.84, 0.76, 0.62, "cabin"),
    (0.00, 0.24, 1.06, 1.95, 0.86, 0.84, 0.76, 0.62, "cabin"),
    (-0.08, 0.24, 1.06, 1.95, 0.86, 0.84, 0.76, 0.62, "cabin"),
    (-1.00, 0.24, 1.06, 1.95, 0.86, 0.84, 0.76, 0.62, "cabin"),
    (-1.08, 0.24, 1.06, 1.95, 0.86, 0.84, 0.76, 0.62, "cabin"),
    (-2.02, 0.24, 1.06, 1.93, 0.86, 0.84, 0.75, 0.62, "cabin"),
    (-2.15, 0.24, 1.06, 1.62, 0.86, 0.84, 0.74, 0.62, "rearglass"),
    (-2.21, 0.24, 1.06, 1.30, 0.85, 0.83, 0.72, 0.62, "rearglass"),
    (-2.23, 0.26, 1.04, 1.04, 0.84, 0, 0, 0, "body"),
    (-2.25, 0.40, 0.96, 0.96, 0.78, 0, 0, 0, "body"),
]


def build_gol():
    M = make_mats("gol_branco_inteiro.png")
    body = loft_body("carroceria", GOL, (6,), M)
    xs = (1.24, -1.23)
    cut_arch(body, xs[0], 0.82, 0.29, 0.36)
    cut_arch(body, xs[1], 0.82, 0.29, 0.36)
    wheels, _ = car_wheels(xs, 0.82, 0.29, 0.17, M)
    chamfer(box("para_choque_f", (1.92, 0, 0.40), (0.14, 1.62, 0.20), M["trim"]))
    chamfer(box("para_choque_t", (-1.92, 0, 0.40), (0.14, 1.60, 0.20), M["trim"]))
    car_lights(1.93, -1.97, 0.58, 0.68, (0.10, 0.36, 0.14), 0.60, 0.80, (0.07, 0.34, 0.16), M)
    box("grade", (1.98, 0, 0.62), (0.04, 0.50, 0.10), M["trim"])
    box("placa_f", (1.995, 0, 0.42), (0.02, 0.40, 0.12), M["plate"])
    box("placa_t", (-1.995, 0, 0.44), (0.02, 0.40, 0.12), M["plate"])
    for s in (-1, 1):
        box("retrovisor", (0.62, s * 0.90, 1.02), (0.10, 0.14, 0.10), M["trim"])
    finish_body("car_gol", wheels)
    export("car_gol", wheels)


def build_uno():
    M = make_mats("uno_branco_inteiro.png")
    body = loft_body("carroceria", UNO, (6,), M)
    xs = (1.18, -1.18)
    cut_arch(body, xs[0], 0.775, 0.28, 0.35)
    cut_arch(body, xs[1], 0.775, 0.28, 0.35)
    wheels, _ = car_wheels(xs, 0.775, 0.28, 0.16, M)
    chamfer(box("para_choque_f", (1.78, 0, 0.40), (0.14, 1.52, 0.22), M["trim"]))
    chamfer(box("para_choque_t", (-1.78, 0, 0.40), (0.14, 1.50, 0.22), M["trim"]))
    car_lights(1.78, -1.82, 0.55, 0.69, (0.10, 0.36, 0.16), 0.61, 0.88, (0.06, 0.18, 0.30), M)
    box("grade", (1.83, 0, 0.64), (0.04, 0.50, 0.12), M["trim"])
    box("placa_f", (1.85, 0, 0.42), (0.02, 0.40, 0.12), M["plate"])
    box("placa_t", (-1.85, 0, 0.44), (0.02, 0.40, 0.12), M["plate"])
    for s in (-1, 1):
        box("retrovisor", (0.40, s * 0.85, 1.02), (0.10, 0.14, 0.10), M["trim"])
    finish_body("car_uno", wheels)
    export("car_uno", wheels)


def build_kombi():
    M = make_mats("kombi_branco_inteiro.png")
    body = loft_body("carroceria", KOMBI, (4, 6, 8, 10), M)
    xs = (1.38, -1.02)
    cut_arch(body, xs[0], 0.86, 0.33, 0.40)
    cut_arch(body, xs[1], 0.86, 0.33, 0.40)
    wheels, _ = car_wheels(xs, 0.86, 0.33, 0.19, M)
    chamfer(box("para_choque_f", (2.19, 0, 0.46), (0.12, 1.66, 0.14), M["chrome"]))
    chamfer(box("para_choque_t", (-2.19, 0, 0.44), (0.12, 1.66, 0.14), M["chrome"]))
    for s in (-1, 1):
        cyl("farol", (2.24, s * 0.56, 0.80), 0.10, 0.07, M["head"], (0, math.pi / 2, 0), 10)
        box("lanterna", (-2.235, s * 0.74, 0.84), (0.06, 0.14, 0.28), M["tail"])
        box("retrovisor", (1.98, s * 1.00, 1.34), (0.08, 0.14, 0.22), M["trim"])
    box("placa_f", (2.26, 0, 0.58), (0.02, 0.40, 0.12), M["plate"])
    box("placa_t", (-2.26, 0, 0.64), (0.02, 0.40, 0.12), M["plate"])
    for a in (-1, 1):
        box("friso_v", (2.255, a * 0.18, 0.86), (0.02, 0.40, 0.03), M["chrome"], rot=(a * 0.55, 0, 0))
    finish_body("car_kombi", wheels)
    export("car_kombi", wheels)


# ------------------------------------------------------------------ moto

def build_moto():
    M = make_mats("moto_vermelho_inteiro.png")
    P, T, C = M["paint"], M["trim"], M["chrome"]
    wheels = [make_wheel("wheel_front", (0.64, 0, 0.30), 0.30, 0.09, M, 20, True),
              make_wheel("wheel_rear", (-0.63, 0, 0.30), 0.30, 0.10, M, 20, True)]
    chamfer(box("tanque", (0.20, 0, 0.84), (0.60, 0.30, 0.22), P), 0.05)
    chamfer(box("banco", (-0.26, 0, 0.78), (0.66, 0.26, 0.10), M["seat"]), 0.03)
    chamfer(box("rabeta", (-0.62, 0, 0.72), (0.44, 0.22, 0.16), P), 0.04)
    for s in (-1, 1):
        chamfer(box("lateral", (-0.20, s * 0.14, 0.62), (0.44, 0.04, 0.26), P), 0.02)
    chamfer(box("paralama_t", (-0.86, 0, 0.58), (0.36, 0.14, 0.04), T), 0.01)
    box("lanterna", (-0.99, 0, 0.66), (0.06, 0.16, 0.07), M["tail"])
    box("bagageiro", (-0.80, 0, 0.82), (0.32, 0.24, 0.02), T)
    box("motor", (0.06, 0, 0.40), (0.38, 0.26, 0.32), M["engine"])
    box("cabecote", (0.12, 0, 0.62), (0.22, 0.22, 0.18), M["engine"], rot=(0, -0.35, 0))
    cyl_between("escape_1", (0.28, -0.17, 0.20), (-0.30, -0.17, 0.26), 0.035, C, 8)
    cyl_between("escape_2", (-0.30, -0.17, 0.26), (-0.92, -0.17, 0.32), 0.065, C, 8)
    cyl_between("quadro", (0.36, 0, 0.94), (-0.25, 0, 0.58), 0.035, T)
    cyl_between("quadro_b", (0.30, 0, 0.60), (-0.38, 0, 0.30), 0.03, T)
    for s in (-1, 1):
        cyl_between("garfo", (0.64, s * 0.075, 0.30), (0.44, s * 0.075, 0.98), 0.028, C)
        cyl_between("balanca", (0.00, s * 0.12, 0.30), (-0.63, s * 0.12, 0.30), 0.022, T)
        cyl_between("amortecedor", (-0.34, s * 0.14, 0.58), (-0.62, s * 0.14, 0.32), 0.03, M["engine"])
        box("pedaleira", (0.12, s * 0.20, 0.26), (0.10, 0.10, 0.02), T)
    cyl_between("guidao", (0.42, -0.36, 1.04), (0.42, 0.36, 1.04), 0.014, T)
    chamfer(box("paralama_f", (0.66, 0, 0.56), (0.46, 0.12, 0.03), P), 0.01)
    cyl("farol_cuba", (0.56, 0, 0.96), 0.095, 0.10, T, (0, math.pi / 2, 0), 10)
    cyl("farol", (0.62, 0, 0.96), 0.085, 0.04, M["head"], (0, math.pi / 2, 0), 10)
    for s in (-1, 1):
        cyl_between("haste_retro", (0.40, s * 0.30, 1.05), (0.34, s * 0.34, 1.30), 0.01, T, 4)
        cyl("retrovisor", (0.34, s * 0.34, 1.32), 0.06, 0.012, T, (0, math.pi / 2, 0), 8)
        box("seta_f", (0.54, s * 0.17, 0.97), (0.05, 0.05, 0.04), M["indicator"])
        box("seta_t", (-0.96, s * 0.13, 0.70), (0.05, 0.05, 0.04), M["indicator"])
    for s in (-1, 1):
        cyl("manopla", (0.42, s * 0.40, 1.04), 0.022, 0.12, M["seat"], (math.pi / 2, 0, 0), 8)
        cyl("disco", (0.64, s * 0.05, 0.30), 0.12, 0.012, C, (math.pi / 2, 0, 0), 12)
        cyl_between("tampa_motor", (0.10, s * 0.14, 0.44), (-0.02, s * 0.14, 0.34), 0.07, M["engine"], 8)
    cyl("coroa", (-0.63, 0.06, 0.30), 0.10, 0.012, C, (math.pi / 2, 0, 0), 12)
    cyl_between("corrente", (0.00, 0.08, 0.28), (-0.63, 0.08, 0.34), 0.012, T, 4)
    cyl_between("corrente_b", (0.00, 0.08, 0.20), (-0.63, 0.08, 0.26), 0.012, T, 4)
    chamfer(box("painel", (0.46, 0, 1.00), (0.08, 0.14, 0.08), T), 0.01)
    cyl_between("cavalete", (0.04, 0.10, 0.20), (0.04, 0.10, 0.02), 0.015, T, 4)
    finish_body("moto", wheels)
    export("moto", wheels)


def run():
    os.makedirs(OUT, exist_ok=True)
    build_textures()
    for fn in (build_gol, build_uno, build_kombi, build_moto):
        reset()
        fn()


run()

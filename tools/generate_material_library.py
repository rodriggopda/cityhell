# Gera a biblioteca fechada de materiais base a 64 px/m em assets/textures/materials/.
# Todo pixel vem de uma cor de palette.json e pertence a um elemento reconhecivel (junta, tijolo, veio, rebite).
# Sem mistura de cores, sem ruido por pixel: cada material e desenhado com primitivas deterministicas.
# Uso: /home/rodrigo/Apps/blender-5.3.1-linux-x64/5.3/python/bin/python3.13 tools/generate_material_library.py
# Saidas: <material>.png, <material>.png.import (mipmaps ligados) e /tmp/material_library_sheet.png
import json
import math
import os
import struct
import zlib

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DIR = os.path.join(ROOT, "assets", "textures", "materials")
with open(os.path.join(DIR, "palette.json")) as f:
    PAL = {k: tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) for k, v in json.load(f)["colors"].items()}

IMPORT_PARAMS = """[remap]

importer="texture"
type="CompressedTexture2D"

[params]

compress/mode=0
mipmaps/generate=true
process/fix_alpha_border=true
detect_3d/compress_to=1
"""


def hsh(a, b=0, c=0):
    return ((a * 73856093) ^ (b * 19349663) ^ (c * 83492791)) & 0xFFFF


class Cv:
    # Tela RGBA com escrita ladrilhada (indices fora da borda dao a volta)
    def __init__(self, w, h, base=None):
        self.w, self.h = w, h
        self.a = np.zeros((h, w, 4), np.uint8)
        if base:
            self.a[..., :3] = PAL[base]
            self.a[..., 3] = 255

    def px(self, x, y, c):
        self.a[y % self.h, x % self.w, :3] = PAL[c]
        self.a[y % self.h, x % self.w, 3] = 255

    def rect(self, x, y, w, h, c):
        ys = np.arange(y, y + h) % self.h
        xs = np.arange(x, x + w) % self.w
        self.a[np.ix_(ys, xs, [0, 1, 2])] = PAL[c]
        self.a[np.ix_(ys, xs, [3])] = 255

    def mask(self, m, c):
        self.a[m, :3] = PAL[c]
        self.a[m, 3] = 255

    def line(self, x0, y0, x1, y1, c):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            self.px(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), c)

    def blob(self, cx, cy, rx, ry, ph=0.0, tilt=0.0):
        # Mascara de forma irregular mas deterministica (elipse com raio modulado)
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        dx, dy = xx - cx, yy - cy
        ca, sa = math.cos(tilt), math.sin(tilt)
        u, v = (dx * ca + dy * sa) / rx, (-dx * sa + dy * ca) / ry
        th = np.arctan2(v, u)
        r = 1.0 + 0.22 * np.sin(3 * th + ph) + 0.12 * np.sin(5 * th + ph * 2)
        return np.sqrt(u * u + v * v) <= r


def dist(mask, maxd):
    # Distancia a mascara (com wrap) por propagacao 8 vizinhos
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


def wave(w, h, terms):
    # Soma de senos com periodos inteiros: ladrilha sem emenda
    yy, xx = np.mgrid[0:h, 0:w]
    out = np.zeros((h, w), np.float32)
    for a, b, amp, ph in terms:
        out += amp * np.sin(2 * math.pi * (a * xx / w + b * yy / h) + ph)
    return out


def tuft(t, x, y, seed):
    # Micro tufo de mato nascendo numa junta: lâminas finas de 4 a 7 px
    for i, dx in enumerate((-2, 0, 2)):
        hgt = 4 + (hsh(seed, i) % 4)
        lean = (hsh(seed, i, 3) % 3) - 1
        for k in range(hgt):
            c = "foliage_dark" if k == 0 else ("foliage_light" if k >= hgt - 2 else "foliage_mid")
            t.px(x + dx + (lean * k) // 3, y - k, c)


# ------------------------------------------------------------------ materiais

def asfalto():
    t = Cv(128, 128, "asphalt_mid")
    for gy in range(0, 128, 6):
        for gx in range(0, 128, 6):
            h = hsh(gx, gy)
            if h % 3 == 0:
                x, y = gx + h % 4, gy + (h >> 3) % 4
                t.rect(x, y, 2, 1, "asphalt_light" if (h >> 4) % 2 else "asphalt_dark")
    for x, y, w, h in ((14, 74, 46, 30), (84, 12, 30, 18)):
        t.rect(x, y, w, h, "asphalt_dark")
        t.rect(x + 1, y + 1, w - 2, h - 2, "asphalt_patch")
    pts = [(70, 0), (74, 14), (71, 30), (79, 46), (83, 60), (81, 76), (90, 92)]
    for a, b in zip(pts, pts[1:]):
        t.line(*a, *b, "asphalt_dark")
    for a, b in zip([(79, 46), (98, 52)], [(98, 52), (108, 60)]):
        t.line(*a, *b, "asphalt_dark")
    return t


def calcada():
    # Placas de 64x32 px (1 m x 0,5 m) em fiada alternada. Todas usam o mesmo tom (concrete_mid)
    # e so a junta escura separa uma da outra: sem borda clara por placa, que virava grade.
    t = Cv(128, 128, "concrete_mid")
    for r in range(4):
        for c in range(2):
            x0, y0 = c * 64 + 32 * (r % 2), r * 32
            t.rect(x0, y0, 64, 32, "concrete_shadow")
            t.rect(x0 + 1, y0 + 1, 62, 30, "concrete_mid")
    # Dois tufos nas juntas, sem mancha isolada que marque a repeticao.
    for i, (x, y) in enumerate(((22, 32), (88, 64))):
        tuft(t, x, y, i + 1)
    return t


def meio_fio():
    t = Cv(128, 64, "concrete_mid")
    t.rect(0, 0, 128, 16, "concrete_light")
    t.rect(0, 16, 128, 1, "concrete_shadow")
    t.rect(0, 17, 128, 1, "concrete_warm")
    t.rect(0, 56, 128, 8, "concrete_shadow")
    for x in (0, 64):
        t.rect(x, 0, 2, 64, "concrete_shadow")
        t.rect(x + 2, 17, 1, 39, "concrete_light")
        for i in range(3):
            t.rect(x + 2, i, 3 - i, 1, "concrete_shadow")
            t.rect(x - 3 + i + 1, i, 2 - i + 1, 1, "concrete_shadow")
    for x, y, w in ((12, 5, 7), (40, 9, 5), (84, 4, 6), (105, 10, 8)):
        t.rect(x, y, w, 2, "curb_wear")
    for x, y, w in ((20, 36, 9), (50, 44, 6), (88, 40, 10), (112, 34, 5)):
        t.rect(x, y, w, 1, "curb_wear")
    for x in (10, 29, 47, 80, 99, 120):
        t.rect(x, 53 - hsh(x) % 3, 1, 3 + hsh(x) % 3, "concrete_shadow")
    return t


def reboco_pintado():
    t = Cv(128, 192, "plaster_cream_light")
    t.rect(0, 0, 128, 4, "plaster_cream_mid")
    t.rect(0, 176, 128, 16, "plaster_cream_mid")
    t.rect(0, 175, 128, 1, "plaster_cream_shadow")
    for x, w, n in ((8, 6, 60), (30, 4, 38), (48, 8, 92), (78, 5, 50), (100, 7, 74), (118, 4, 30)):
        for y in range(n):
            ww = max(2, w - (y * (w - 2)) // n)
            t.rect(x + (w - ww) // 2, y, ww, 1, "plaster_cream_mid")
        t.rect(x + w // 2, 4, 1, n + 10, "plaster_cream_shadow")
        t.rect(x + w // 2 + 1, 4, 1, n // 2, "plaster_cream_mid")
    for i, (cx, cy, rx, ry) in enumerate(((22, 160, 13, 9), (84, 170, 17, 7), (116, 182, 8, 6))):
        m = t.blob(cx, cy, rx, ry, i * 1.7)
        inner = t.blob(cx, cy, rx - 1.5, ry - 1.5, i * 1.7)
        t.mask(m, "plaster_cream_shadow")
        t.mask(inner, "brick_mid")
        yy = np.mgrid[0:192, 0:128][0]
        t.mask(inner & (yy % 5 == 0), "brick_mortar")
        t.mask(inner & (yy % 5 == 1), "brick_light")
    return t


def tijolo():
    t = Cv(128, 128, "brick_mortar")
    tones = {"brick_mid": ("brick_light", "brick_dark"), "brick_dark": ("brick_mid", "brick_dark"), "brick_light": ("brick_light", "brick_mid")}
    for r in range(16):
        for c in range(8):
            x0, y0 = c * 16 + 8 * (r % 2), r * 8
            h = hsh(r, c) % 7
            body = "brick_dark" if h == 0 else ("brick_light" if h == 1 else "brick_mid")
            top, bot = tones[body]
            t.rect(x0, y0 + 1, 15, 7, body)
            t.rect(x0, y0 + 1, 15, 1, top)
            t.rect(x0, y0 + 7, 15, 1, bot)
            if hsh(r, c, 5) % 9 == 0:
                t.rect(x0 + 13, y0 + 1, 2, 2, "brick_mortar")
                t.px(x0, y0 + 7, "brick_mortar")
    return t


def azulejo():
    t = Cv(128, 128, "tile_grout")
    b = [round(i * 128 / 13) for i in range(14)]
    for r in range(13):
        for c in range(13):
            x0, y0, w, h = b[c], b[r], b[c + 1] - b[c] - 1, b[r + 1] - b[r] - 1
            light = hsh(r, c) % 4 == 0
            t.rect(x0, y0, w, h, "tile_light" if light else "tile_mid")
            if not light:
                t.rect(x0 + 1, y0 + 1, 3, 1, "tile_light")
                t.px(x0 + 1, y0 + 2, "tile_light")
            if hsh(r, c, 7) % 3 == 0 and r < 11:
                t.rect(x0 + 2, y0 + h + 1, 1, max(2, 6 - r // 2), "tile_grout")
    return t


def piso_ceramico():
    t = Cv(128, 128, "floor_grout")
    b = [round(i * 128 / 6) for i in range(7)]
    for r in range(6):
        for c in range(6):
            x0, y0, w, h = b[c], b[r], b[c + 1] - b[c] - 1, b[r + 1] - b[r] - 1
            t.rect(x0, y0, w, h, "floor_tile_light" if (hsh(r, c) >> 3) % 3 == 0 else "floor_tile_mid")
            t.rect(x0, y0, w, 1, "floor_tile_light")
            t.rect(x0, y0, 1, h, "floor_tile_light")
            for dx, dy in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
                if hsh(r, c, dx + dy) % 3 == 0:
                    t.px(x0 + dx, y0 + dy, "floor_grout")
                    t.px(x0 + (dx == 0) * 1 + (dx > 0) * -1 + dx, y0 + dy, "floor_grout")
    return t


def plates(t, wear):
    # Chapas de 1 m com costura e rebites; devolve a mascara das bordas e dos rebites
    edge = np.zeros((128, 128), bool)
    for p in (0, 64):
        t.rect(p, 0, 1, 128, "metal_dark")
        t.rect(p + 1, 0, 1, 128, "metal_light")
        t.rect(0, p, 128, 1, "metal_dark")
        t.rect(0, p + 1, 128, 1, "metal_light")
        edge[:, p:p + 2] = True
        edge[p:p + 2, :] = True
    for px_ in (6, 32, 58, 70, 96, 122):
        for py in (6, 32, 58, 70, 96, 122):
            if (px_ in (6, 58, 70, 122) and py in (6, 58, 70, 122)) or (px_ in (32, 96)) != (py in (32, 96)):
                t.rect(px_, py, 2, 2, "metal_light")
                t.rect(px_ + 1, py + 2, 2, 1, "metal_dark")
                t.px(px_ + 2, py + 1, "metal_dark")
                edge[py:py + 3, px_:px_ + 3] = True
    if wear:
        for i in range(36):
            p = (0, 64)[i % 2]
            pos = (hsh(i, 1) % 126)
            n = 2 + hsh(i, 2) % 4
            if i % 4 < 2:
                t.rect(p + 2 + hsh(i, 3) % 2, pos, 1 + hsh(i, 4) % 2, n, "metal_light")
            else:
                t.rect(pos, p + 2 + hsh(i, 3) % 2, n, 1 + hsh(i, 4) % 2, "metal_light")
    return edge


def metal_pintado():
    t = Cv(128, 128, "metal_mid")
    t.rect(0, 2, 128, 4, "metal_light")
    t.rect(0, 66, 128, 4, "metal_light")
    plates(t, True)
    return t


def metal_ondulado():
    t = Cv(128, 128, "metal_mid")
    ridge = ("metal_light", "metal_mid", "metal_mid", "metal_mid", "metal_mid", "metal_dark", "metal_dark", "metal_mid")
    for y in range(128):
        t.rect(0, y, 128, 1, ridge[y % 8])
    t.rect(0, 0, 3, 128, "metal_dark")
    t.rect(125, 0, 3, 128, "metal_dark")
    t.rect(3, 0, 1, 128, "metal_light")
    for i in range(18):
        y = (hsh(i, 9) % 16) * 8
        t.rect(4 + hsh(i, 1) % 4, y, 3 + hsh(i, 2) % 5, 1, "metal_light")
        t.rect(121 - hsh(i, 3) % 4, y + 5, 3 + hsh(i, 4) % 4, 1, "metal_light")
    return t


def metal_enferrujado():
    t = Cv(128, 128, "metal_mid")
    edge = plates(t, False)
    d = dist(edge, 9)
    corners = np.zeros((128, 128), np.float32)
    yy, xx = np.mgrid[0:128, 0:128]
    for cx in (0, 64):
        for cy in (0, 64):
            dx, dy = np.minimum(abs(xx - cx), 128 - abs(xx - cx)), np.minimum(abs(yy - cy), 128 - abs(yy - cy))
            corners += np.clip(3.5 - np.sqrt(dx * dx + dy * dy) / 3.0, 0, 3.5)
    reach = 2.0 + 1.3 * wave(128, 128, [(3, 1, 1, 0), (1, 4, 0.8, 1.3), (5, 2, 0.6, 2.1)]) + corners
    for c, k in (("rust_light", 1.0), ("rust_mid", 0.72), ("rust_dark", 0.40)):
        m = d <= reach * k
        if c == "rust_light":
            m &= ((xx + yy) % 2 == 0) | (d <= reach * 0.9)
        t.mask(m & (reach > 0.8), c)
    for px_ in (6, 58, 70, 122):
        for py in (6, 58, 70, 122):
            n = 6 + hsh(px_, py) % 6
            t.rect(px_ + 1, py + 3, 1, n, "rust_mid")
            t.px(px_ + 1, py + 3 + n, "rust_dark")
    return t


def glass_base():
    t = Cv(128, 128, "glass_mid")
    s = (np.mgrid[0:128, 0:128][0] + np.mgrid[0:128, 0:128][1]) % 128
    t.mask(s >= 70, "glass_deep")
    t.mask((s >= 22) & (s < 30), "glass_glint")
    t.mask((s >= 36) & (s < 39), "glass_glint")
    yy, xx = np.mgrid[0:128, 0:128]
    for cx, cy in ((0, 0), (127, 0), (0, 127), (127, 127)):
        t.mask(abs(xx - cx) + abs(yy - cy) < 13, "night_ink")
        t.mask((abs(xx - cx) + abs(yy - cy) >= 13) & (abs(xx - cx) + abs(yy - cy) < 17) & ((xx + yy) % 2 == 0), "night_ink")
    t.rect(0, 122, 128, 6, "night_ink")
    for x in (30, 64, 101):
        t.rect(x, 4, 1, 14 + hsh(x) % 10, "glass_deep")
    return t


def vidro():
    return glass_base()


def vidro_quebrado():
    t = glass_base()
    cx, cy = 54, 60
    hole = t.blob(cx, cy, 13, 16, 0.6, 0.4)
    ring = t.blob(cx, cy, 15, 18, 0.6, 0.4)
    rad = [(-170, 62), (-120, 70), (-75, 58), (-35, 80), (10, 66), (55, 72), (100, 60), (150, 75)]
    for ang, ln in rad:
        a = math.radians(ang)
        x1, y1 = cx + math.cos(a) * ln, cy + math.sin(a) * ln
        t.line(round(cx + math.cos(a) * 14), round(cy + math.sin(a) * 14) + 1, round(x1), round(y1) + 1, "glass_deep")
        t.line(round(cx + math.cos(a) * 14), round(cy + math.sin(a) * 14), round(x1), round(y1), "glass_glint")
    for r in (24, 38):
        pts = [(cx + math.cos(math.radians(a)) * r * (0.9 + 0.1 * ((i % 2))), cy + math.sin(math.radians(a)) * r * (0.9 + 0.1 * ((i % 2)))) for i, (a, _) in enumerate(rad)]
        for p, q in zip(pts, pts[1:] + pts[:1]):
            t.line(round(p[0]), round(p[1]), round(q[0]), round(q[1]), "glass_glint")
    t.mask(ring & ~hole, "glass_glint")
    t.a[hole, 3] = 0
    t.a[hole, :3] = 0
    corner = t.blob(112, 108, 7, 6, 1.2)
    t.a[corner, 3] = 0
    t.a[corner, :3] = 0
    return t


def madeira():
    t = Cv(128, 128, "wood_mid")
    for k in range(8):
        x0 = k * 16
        t.rect(x0, 0, 1, 128, "wood_dark")
        t.rect(x0 + 1, 0, 1, 128, "wood_light")
        if k % 3 == 0:
            t.rect(x0 + 2, 0, 13, 128, "wood_light")
            t.rect(x0 + 3, 0, 11, 128, "wood_mid")
        per = (32, 64, 128, 64)
        for j in range(4):
            ph = hsh(k, j) % 6
            for y in range(128):
                if (y + j * 7 + k * 5) % 29 > 20:
                    continue
                x = x0 + 3 + 3 * j + round(1.3 * math.sin(2 * math.pi * y / per[j] + ph))
                t.px(x, y, "wood_dark" if j % 2 == 0 else "wood_light")
        for y in (6, 120):
            t.rect(x0 + 7, y, 2, 2, "metal_dark")
            t.px(x0 + 7, y, "metal_light")
    for cy, k in ((44, 2), (96, 5)):
        x0 = k * 16 + 8
        m = t.blob(x0, cy, 4, 7, 0.9)
        t.mask(m, "wood_dark")
        t.mask(t.blob(x0, cy, 2.2, 4.5, 0.9), "wood_mid")
        t.px(x0, cy, "wood_dark")
    return t


def blade(t, x0, y0, hgt, curve, wid, c, tip=None):
    for k in range(hgt):
        f = k / hgt
        cx = x0 + round(curve * f * f)
        w = max(1, round(wid * (1 - f)))
        t.rect(cx - w // 2, y0 - k, w, 1, tip if tip and k >= hgt - 3 else c)


def leaf(t, cx, cy, ang, ln, wd):
    yy, xx = np.mgrid[0:t.h, 0:t.w]
    ca, sa = math.cos(ang), math.sin(ang)
    u = ((xx - cx) * ca + (yy - cy) * sa) / ln
    v = (-(xx - cx) * sa + (yy - cy) * ca) / wd
    shape = lambda s: (u * u + v * v) <= s * s
    t.mask((((u * u) + (v * v)) <= 1.0) | (((u * u) + (v * v)) <= 1.25), "foliage_dark")
    t.mask(shape(0.88), "foliage_mid")
    t.mask(shape(0.88) & (v < -0.15) & (u > -0.6), "foliage_light")
    t.mask(shape(1.0) & (abs(v) < 0.1 / wd * 1.2) & (abs(u) < 0.7), "foliage_dark")


def vegetacao():
    t = Cv(128, 128)
    for i, (x, hh, cv) in enumerate(((12, 46, -7), (34, 58, 9), (58, 40, -5), (84, 62, 8), (108, 50, -9), (122, 36, 5))):
        for j in range(3):
            blade(t, x + j * 3 - 3, 127, hh - j * 7, cv + j * 3, 3, "foliage_dark")
    for i, (x, hh, cv) in enumerate(((22, 40, 6), (46, 52, -8), (72, 44, 7), (96, 54, -6), (116, 34, 4))):
        for j in range(3):
            blade(t, x + j * 2 - 2, 127, hh - j * 6, cv - j * 3, 2, "foliage_mid", "foliage_light")
    for x, hh, cv in ((8, 24, 4), (40, 28, -5), (64, 22, 5), (90, 30, -4), (104, 24, 3)):
        blade(t, x, 127, hh, cv, 2, "foliage_light")
    for i in range(22):
        a = i * 2.4
        r = 6 + (hsh(i, 4) % 20)
        leaf(t, 64 + math.cos(a) * r * 1.2, 56 + math.sin(a) * r * 0.9, a + 0.6, 9 + hsh(i, 2) % 3, 3.2)
    for i in range(8):
        leaf(t, 64 + (hsh(i, 6) % 21) - 10, 56 + (hsh(i, 7) % 15) - 7, -1.3 + i * 0.4, 8, 3)
    return t


def lataria():
    t = Cv(128, 128, "car_white")
    t.rect(0, 0, 128, 18, "plaster_cream_light")
    t.rect(0, 18, 128, 2, "car_white")
    t.rect(0, 47, 128, 1, "plaster_cream_light")
    t.rect(0, 48, 128, 1, "car_silver")
    t.rect(0, 49, 128, 1, "car_white")
    t.rect(0, 92, 128, 20, "concrete_warm")
    t.rect(0, 92, 128, 2, "car_white")
    t.rect(0, 112, 128, 16, "car_silver")
    t.rect(0, 112, 128, 1, "concrete_warm")
    return t


MATERIALS = [asfalto, calcada, meio_fio, reboco_pintado, tijolo, azulejo, piso_ceramico, metal_pintado, metal_ondulado,
             metal_enferrujado, vidro, vidro_quebrado, madeira, vegetacao, lataria]
ALPHA = ("vidro_quebrado", "vegetacao")


def save_png(path, arr, alpha):
    h, w, _ = arr.shape
    data = arr if alpha else arr[..., :3]
    raw = b"".join(b"\x00" + data[y].tobytes() for y in range(h))

    def chunk(tag, body):
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6 if alpha else 2, 0, 0, 0))
    with open(path, "wb") as f:
        f.write(png + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def sheet(textures):
    cw, ch = 256, 384
    out = np.zeros((4 * ch, 4 * cw, 3), np.uint8)
    out[:] = PAL["night_ink"]
    yy, xx = np.mgrid[0:ch, 0:cw]
    checker = np.where(((xx // 8 + yy // 8) % 2 == 0)[..., None], np.array(PAL["concrete_shadow"], np.uint8), np.array(PAL["asphalt_dark"], np.uint8))
    for i, (name, a) in enumerate(textures):
        up = np.repeat(np.repeat(a, 2, 0), 2, 1)
        h, w, _ = up.shape
        cell = checker.copy()
        al = (up[..., 3:4] > 0)
        cell[:h, :w] = np.where(al, up[..., :3], cell[:h, :w])
        r, c = divmod(i, 4)
        out[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw] = cell
    r, c = divmod(len(textures), 4)
    cell = np.zeros((ch, cw, 3), np.uint8)
    cell[:] = PAL["night_ink"]
    for k, col in enumerate(PAL.values()):
        cell[(k // 8) * 32:(k // 8) * 32 + 30, (k % 8) * 32:(k % 8) * 32 + 30] = col
    out[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw] = cell
    save_png("/tmp/material_library_sheet.png", np.dstack([out, np.full(out.shape[:2], 255, np.uint8)]), False)


def run():
    pal_set = set(PAL.values())
    textures, bad = [], 0
    for fn in MATERIALS:
        t = fn()
        a = t.a
        opaque = a[..., 3] > 0
        colors = {tuple(int(v) for v in px) for px in a[opaque][:, :3]}
        off = colors - pal_set
        bad += len(off)
        assert opaque.all() or fn.__name__ in ALPHA, fn.__name__
        path = os.path.join(DIR, fn.__name__ + ".png")
        save_png(path, a, fn.__name__ in ALPHA)
        with open(path + ".import", "w") as f:
            f.write(IMPORT_PARAMS)
        textures.append((fn.__name__, a))
        print("OK %-18s %dx%d cores %d fora da paleta %d max_branco %d" % (fn.__name__, t.w, t.h, len(colors), len(off), a[opaque][:, :3].max()))
    sheet(textures)
    print("FORA_DA_PALETA", bad)


run()

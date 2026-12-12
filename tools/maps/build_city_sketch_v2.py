#!/usr/bin/env python3
"""Esboco 2D v2 da Cidade X: traçado copiado da estrutura real de Cianorte (PR), em escala reduzida.

Uso: python3 tools/maps/build_city_sketch_v2.py [--seed N]
Saida: docs/maps/esboco_cidade_v2.svg e .png (via rsvg-convert).

A referencia (print do mapa real, 1377 x 882 px) foi convertida para metros do jogo com T():
1 px da referencia = 1,3 m. A cidade real tem cerca de 7 km, a nossa fica com cerca de 1,5 km.
Os predios, portas e personagens continuam em 1:1, so as distancias foram comprimidas.
Reaproveita as funcoes de desenho de build_city_sketch.py (lotes, galpoes, predios publicos).
"""
import math
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_city_sketch as v  # noqa: E402
from build_city_sketch import C, H, W, add, catmull, ell, f, path_d, poly_dist, rnd, rot  # noqa: E402

OUT_DIR = v.OUT_DIR
SC = 1.3


def T(x, y):
    return (x * SC, y * SC - 20)


def TP(pts):
    return [T(*p) for p in pts]


def TS(pts):
    return catmull(TP(pts))


C0 = T(730, 495)                       # centro radial (Zona 1)
v.CX, v.CY = C0
v.CONDO = (1638, 702, 140, 64)
v.PARK = (1014, 935, 118, 66)
PARK_PAR = (T(952, 508), T(1018, 592))  # parque junto a Av. Paraiba

# ------------------------------------------------------------ vias (referencia -> metros)
# (nome, pontos, largura, tipo)  tipo: hwy rodovia, av avenida com canteiro, st rua larga
HWY323 = TS([(90, 890), (170, 835), (250, 800), (330, 772), (400, 764), (480, 768), (540, 790), (600, 820),
             (670, 833), (730, 830), (800, 808), (880, 785), (960, 770), (1040, 750), (1100, 727), (1180, 708),
             (1260, 692), (1377, 672)])
HWY082N = TS([(725, -10), (750, 40), (800, 75), (860, 105), (880, 150), (870, 215), (925, 290), (978, 360),
              (976, 385), (940, 425), (970, 455), (985, 490), (992, 545), (985, 600), (1000, 650), (1050, 695), (1100, 728)])
HWY082S = TS([(1100, 728), (1140, 755), (1200, 785), (1250, 820), (1268, 900)])
OVAL = [(T(515, 478)[0] + 36 * math.cos(math.tau * i / 40), T(515, 478)[1] + 21 * math.sin(math.tau * i / 40)) for i in range(41)]
ARTS = [
    ("PR-323", HWY323, 30, "hwy"), ("PR-082", HWY082N, 26, "hwy"), ("PR-082 sul", HWY082S, 26, "hwy"),
    ("Av. America", TP([(250, 468), (400, 470), (480, 472), (545, 470), (620, 468), (725, 495)]), 24, "av"),
    ("Av. America sul", TS([(275, 552), (400, 526), (520, 520), (620, 510), (725, 495)]), 20, "av"),
    ("Anel America", OVAL, 12, "st"),
    ("Av. Jose da Silveira", TP([(320, 582), (420, 570), (540, 552), (600, 540)]), 16, "st"),
    ("Av. Santos Dumont", TP([(115, 645), (190, 580), (255, 545)]), 16, "st"),
    ("Av. Rio Branco", TS([(725, 495), (800, 520), (880, 508), (945, 490), (985, 488)]), 22, "av"),
    ("Av. Amazonas", TS([(725, 495), (780, 538), (860, 560), (940, 585), (990, 597)]), 22, "av"),
    ("Av. Piaui", TP([(930, 640), (945, 590), (960, 545), (975, 500)]), 14, "st"),
    ("Av. Pernambuco", TP([(930, 745), (940, 690), (950, 650), (960, 630)]), 14, "st"),
    ("Av. Industrial", TP([(635, 560), (638, 620), (642, 668)]), 16, "st"),
    ("Av. Nordeste", TP([(725, 495), (765, 430), (815, 365), (860, 300), (868, 225)]), 22, "av"),
    ("Av. Norte", TP([(725, 495), (722, 400), (724, 300), (727, 232)]), 16, "st"),
    ("Av. Sudoeste", TS([(725, 495), (690, 570), (650, 650), (600, 720), (550, 775)]), 20, "av"),
    ("Via Oeste", TP([(300, 100), (280, 250), (268, 350), (262, 450)]), 14, "st"),
    ("Via Paroquia", TS([(340, 300), (450, 310), (560, 280), (655, 255), (727, 293)]), 16, "st"),
    ("Av. Leste", TS([(985, 495), (1100, 480), (1200, 520), (1250, 540)]), 14, "st"),
    ("Av. Sudeste", TS([(960, 650), (1080, 670), (1170, 700)]), 14, "st"),
    ("Av. Cohab", TS([(980, 350), (1060, 370), (1120, 400)]), 12, "st"),
]
ARTS = [(n, p_, round(w * 0.85), k) for n, p_, w, k in ARTS]
HWYS = [a for a in ARTS if a[3] == "hwy"]
URBAN_ARTS = [a for a in ARTS if a[3] != "hwy"]
ART_BOX = []
for _n, _p, _w, _k in ARTS:
    xs, ys = [p[0] for p in _p], [p[1] for p in _p]
    ART_BOX.append((min(xs) - _w, min(ys) - _w, max(xs) + _w, max(ys) + _w))

RIVERS = [TS([(450, 900), (500, 835), (545, 808), (600, 835), (680, 862), (760, 900)]),
          TS([(672, -10), (680, 60), (690, 110)]),
          TS([(1377, 330), (1290, 350), (1220, 400), (1190, 470)])]
LAKES = [(T(528, 805), 14, 8), (T(548, 830), 8, 5), (T(1180, 270), 36, 20), (T(1240, 215), 22, 12), (T(1110, 160), 18, 10),
         (T(1290, 330), 22, 10)]


# ------------------------------------------------------------ geometria
def pip(x, y, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-9) + xi:
            inside = not inside
        j = i
    return inside


def road_hit(x, y, margin=-1.0):
    for (n, pts, w, k), (x0, y0, x1, y1) in zip(ARTS, ART_BOX):
        if x < x0 or x > x1 or y < y0 or y > y1:
            continue
        if poly_dist(x, y, pts)[0] < w / 2 + margin:
            return True
    for r in RIVERS:
        if poly_dist(x, y, r)[0] < 20:
            return True
    return False


def green_zone(x, y):
    if ell(x, y, *v.PARK) < 1.1 or ell(x, y, *v.CONDO) < 1.12:
        return True
    (ax, ay), (bx, by) = PARK_PAR
    return ax - 4 < x < bx + 4 and ay - 4 < y < by + 4


def samples(b, k=0.96):
    hw, hh = b["bw"] / 2 * k, b["bh"] / 2 * k
    out = []
    for x, y in ((0, 0), (hw, hh), (-hw, hh), (hw, -hh), (-hw, -hh), (hw, 0), (-hw, 0), (0, hh), (0, -hh)):
        rx, ry = rot(x, y, b["a"])
        out.append((b["cx"] + rx, b["cy"] + ry))
    return out


def inside_blk(o, px, py, exp):
    lx, ly = rot(px - o["cx"], py - o["cy"], -o["a"])
    return abs(lx) <= o["bw"] / 2 + exp and abs(ly) <= o["bh"] / 2 + exp


def overlaps(b, blocks):
    sb = samples(b)
    r = math.hypot(b["bw"], b["bh"]) / 2
    for o in blocks:
        if math.hypot(o["cx"] - b["cx"], o["cy"] - b["cy"]) > r + math.hypot(o["bw"], o["bh"]) / 2:
            continue
        if any(inside_blk(o, px, py, 3) for px, py in sb) or any(inside_blk(b, px, py, 3) for px, py in samples(o)):
            return True
    return False


# ------------------------------------------------------------ zonas
# nome, poligono (referencia), angulo, bw, bh, st, classe
ZONES = [
    ("Polo Logistico", [(70, 425), (250, 440), (250, 585), (80, 600)], 8, 100, 52, 12, "ind"),
    ("Distrito Industrial", [(150, 735), (330, 690), (550, 655), (565, 755), (380, 768), (170, 800)], -12, 108, 52, 12, "ind"),
    ("Conj. Habitacional", [(1030, 340), (1190, 350), (1195, 440), (1040, 440)], 0, 80, 44, 12, "cohab"),
    ("Universidade", [(30, 270), (258, 270), (258, 405), (30, 405)], 0, 130, 76, 16, "campus"),
    ("POLAR", None, 0, 0, 0, 0, "centro"),
    ("Zona Noroeste", [(350, 70), (520, 50), (650, 200), (662, 262), (560, 352), (400, 362), (345, 282)], 35, 52, 34, 9, "medio"),
    ("Zona Norte", [(722, 170), (810, 180), (910, 255), (990, 345), (950, 432), (860, 372), (780, 330), (735, 300)], -50, 54, 34, 9, "medio"),
    ("Zona Leste Centro", [(790, 415), (1000, 425), (1000, 600), (940, 610), (790, 575)], 15, 54, 34, 9, "medio"),
    ("Zona Leste", [(1000, 440), (1150, 440), (1200, 470), (1210, 545), (1165, 592), (1050, 592), (1000, 560)], -28, 52, 32, 9, "medio"),
    ("Zona Sudeste", [(840, 650), (1010, 645), (1130, 665), (1180, 692), (1100, 716), (940, 742), (850, 736)], -12, 48, 30, 8, "peri"),
    ("Zona Oeste", [(255, 385), (545, 380), (545, 592), (255, 580)], 90, 48, 28, 8, "peri"),
    ("Zona Sudoeste", [(140, 600), (300, 572), (420, 628), (425, 690), (150, 742)], -38, 46, 30, 8, "peri"),
    ("Zona Sul", [(545, 660), (705, 680), (735, 745), (700, 792), (560, 778)], -55, 52, 32, 9, "medio"),
]
ZONE_POLY = {z[0]: TP(z[1]) for z in ZONES if z[1]}


def accept(b, strict_n, poly, blocks, allow_out=1):
    if green_zone(b["cx"], b["cy"]):
        return False
    sp = samples(b)
    if any(not (0 < px < W and 0 < py < H) for px, py in sp):
        return False
    if road_hit(sp[0][0], sp[0][1], 2.0):
        return False
    hits = sum(1 for px, py in sp[1:] if road_hit(px, py, -1.5) or green_zone(px, py))
    if hits > strict_n:
        return False
    if poly is not None:
        out = sum(1 for px, py in sp[1:5] if not pip(px, py, poly))
        if out > allow_out:
            return False
    return not overlaps(b, blocks)


def make_blocks():
    blocks = []
    for name, ref, a, bw, bh, st, cls in ZONES:
        if name == "POLAR":
            for k, r in enumerate((60, 104, 148, 192)):
                n = int(2 * math.pi * r / 58)
                step = 360 / n
                pitch = 2 * math.pi * r / n
                for i in range(n):
                    th = math.radians(k * step / 2 + i * step)
                    b = dict(cx=C0[0] + r * math.cos(th), cy=C0[1] + r * math.sin(th), a=math.degrees(th) + 90,
                             bw=min(62, pitch - 10), bh=34, d="centro", zone="Centro", kind=None)
                    if accept(b, 3, None, blocks):
                        blocks.append(b)
            continue
        poly = ZONE_POLY[name]
        mx, my = sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)
        sx, sy = bw + st, bh + st
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        for i in range(-45, 46):
            for j in range(-45, 46):
                lx, ly = (i + 0.5) * sx, (j + 0.5) * sy
                gx, gy = rot(lx, ly, a)
                gx, gy = gx + mx, gy + my
                if not (min(xs) - 20 < gx < max(xs) + 20 and min(ys) - 20 < gy < max(ys) + 20) or not pip(gx, gy, poly):
                    continue
                b = dict(cx=gx, cy=gy, a=a, bw=bw, bh=bh, d=cls, zone=name, kind=None)
                strict = 3
                allow_out = 0 if cls in ("cohab", "campus") else 1
                if accept(b, strict, poly, blocks, allow_out):
                    blocks.append(b)
    return grow(blocks)


HULL = TP([(350, 60), (520, 40), (665, 200), (690, 280), (725, 170), (810, 170), (910, 250), (995, 345), (1000, 425),
           (1150, 430), (1215, 470), (1218, 595), (1185, 650), (1185, 700), (1100, 740), (950, 760), (850, 745), (740, 792),
           (560, 782), (545, 740), (430, 705), (330, 770), (170, 792), (140, 600), (200, 500), (250, 440), (255, 385),
           (340, 360), (345, 282)])


def grow(blocks, passes=14):
    """Quarteiroes novos nascem ao lado dos vizinhos, no mesmo angulo, ate preencher a mancha urbana."""
    for _ in range(passes):
        new = []
        for b in blocks:
            if b["d"] in ("ind", "cohab", "campus") or b["zone"] == "Centro":
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                px, py = rot(dx * (b["bw"] + 8), dy * (b["bh"] + 8), b["a"])
                nb = dict(b, cx=b["cx"] + px, cy=b["cy"] + py, kind=None)
                if not pip(nb["cx"], nb["cy"], HULL):
                    continue
                if sum(1 for qx, qy in samples(nb)[1:5] if not pip(qx, qy, HULL)) > 1:
                    continue
                if accept(nb, 3, None, blocks + new):
                    new.append(nb)
        if not new:
            break
        blocks += new
    return blocks


# vizinhanca urbana
GRID = {}


def index_blocks(blocks):
    for b in blocks:
        GRID.setdefault((int(b["cx"] // 80), int(b["cy"] // 80)), []).append(b)


def near_urban(x, y, r):
    gx, gy = int(x // 80), int(y // 80)
    n = int(r // 80) + 1
    for i in range(gx - n, gx + n + 1):
        for j in range(gy - n, gy + n + 1):
            for b in GRID.get((i, j), ()):
                if math.hypot(b["cx"] - x, b["cy"] - y) < r:
                    return True
    return False


def near_art(x, y, r, arts=None):
    for (n, pts, w, k), (x0, y0, x1, y1) in zip(ARTS, ART_BOX):
        if arts and k not in arts:
            continue
        if x < x0 - r or x > x1 + r or y < y0 - r or y > y1 + r:
            continue
        if poly_dist(x, y, pts)[0] < r + w / 2:
            return True
    return False


# ------------------------------------------------------------ andares
def floors_for2(b, x, y):
    d = b["d"]
    dist = math.hypot(x - C0[0], y - C0[1])
    if d == "centro":
        base = 8 - int(dist / 36)
        return max(3, min(8, base + rnd.choice((-1, 0, 0, 1))))
    if d == "medio":
        return rnd.choice((2, 2, 3, 3, 4, 4, 5)) if dist < 340 else rnd.choice((1, 1, 2, 2, 3, 3))
    return rnd.choice((1, 1, 1, 1, 2))


v.floors_for = floors_for2

# ------------------------------------------------------------ mata, campos, fazendas
FOREST_AREAS = [(T(1060, 215), 170, 150), (T(1250, 150), 120, 80), (T(1320, 440), 110, 70), (T(80, 120), 150, 80),
                (T(60, 520), 90, 50), (T(160, 860), 140, 80), (T(560, 880), 140, 80), (T(930, 860), 160, 90),
                (T(1340, 830), 150, 80), (T(1330, 120), 120, 70), (T(520, 40), 110, 60), (T(890, 40), 110, 60)]


def build_forest():
    for (cx, cy), R, n in FOREST_AREAS:
        for _ in range(n):
            a, d = rnd.uniform(0, math.tau), R * math.sqrt(rnd.random())
            x, y = cx + d * math.cos(a), cy + d * math.sin(a) * 0.85
            if not (-20 < x < W + 20 and -20 < y < H + 20) or near_urban(x, y, 70) or near_art(x, y, 6):
                continue
            v.FOREST_C.append((x, y, rnd.uniform(15, 36)))
    for river in RIVERS:
        for i in range(0, len(river), 2):
            x, y = river[i]
            for _ in range(2):
                xx, yy = x + rnd.uniform(-34, 34), y + rnd.uniform(-34, 34)
                if near_urban(xx, yy, 60) or near_art(xx, yy, 4):
                    continue
                v.FOREST_C.append((xx, yy, rnd.uniform(13, 26)))
    for x, y, r in v.FOREST_C:
        add("forest", f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{C["forest"]}"/>')
    for x, y, r in v.FOREST_C:
        add("forest_hi", f'<circle cx="{f(x - r * 0.22)}" cy="{f(y - r * 0.22)}" r="{f(r * 0.62)}" fill="{C["forest_hi"]}"/>')
        if r > 24:
            add("forest_hi", f'<circle cx="{f(x - r * 0.36)}" cy="{f(y - r * 0.36)}" r="{f(r * 0.26)}" fill="{C["forest_dot"]}"/>')
    for (cx, cy), rx, ry in LAKES:
        add("water", f'<ellipse cx="{f(cx)}" cy="{f(cy)}" rx="{rx}" ry="{ry}" fill="#5f9a54" stroke="#cfe0b8" stroke-width="2"/>')


def draw_rural():
    ang = 22
    sx, sy = 140, 104
    for i in range(-24, 25):
        for j in range(-24, 25):
            lx, ly = i * sx, j * sy
            gx, gy = rot(lx, ly, ang)
            gx, gy = gx + C0[0], gy + C0[1]
            if not (-60 < gx < W + 60 and -60 < gy < H + 60):
                continue
            if near_urban(gx, gy, 95) or v.in_forest(gx, gy) or near_art(gx, gy, 36, ("hwy",)):
                continue
            if any(poly_dist(gx, gy, r)[0] < 48 for r in RIVERS):
                continue
            pts = [(C0[0] + a, C0[1] + b) for a, b in (rot(lx + ox * sx / 2, ly + oy * sy / 2, ang) for ox, oy in ((-1, -1), (1, -1), (1, 1), (-1, 1)))]
            k = rnd.randrange(len(v.FIELD_STRIPES))
            add("fields", f'<polygon points="{" ".join(f(x) + "," + f(y) for x, y in pts)}" fill="url(#st{k})" stroke="#6f8a47" stroke-width="0.8"/>')
            if i % 3 == 0:
                (x1, y1), (x2, y2) = pts[0], pts[3]
                add("fields", f'<line x1="{f(x1)}" y1="{f(y1)}" x2="{f(x2)}" y2="{f(y2)}" stroke="{C["terra"]}" stroke-width="3.4"/>')


def draw_farms():
    spots = []
    tries = 0
    while len(spots) < 12 and tries < 6000:
        tries += 1
        x, y = rnd.uniform(50, W - 50), rnd.uniform(50, H - 50)
        if near_urban(x, y, 120) or v.in_forest(x, y) or near_art(x, y, 60) or any(poly_dist(x, y, r)[0] < 70 for r in RIVERS):
            continue
        if any(math.hypot(x - sx, y - sy) < 230 for sx, sy in spots):
            continue
        spots.append((x, y))
    for x, y in spots:
        best = min((poly_dist(x, y, a[1]) for a in ARTS if a[3] != "st" or a[0] in ("Via Oeste",)), key=lambda t: t[0])
        qx, qy = best[1]
        add("ground", f'<line x1="{f(x)}" y1="{f(y)}" x2="{f(qx)}" y2="{f(qy)}" stroke="{C["terra"]}" stroke-width="3.2"/>')
        add("ground", f'<rect x="{f(x - 34)}" y="{f(y - 26)}" width="68" height="52" fill="#8da45f" stroke="#6b5a42" stroke-width="0.8" stroke-dasharray="3 2"/>')
        add("bld", f'<rect x="{f(x - 14)}" y="{f(y - 12)}" width="12" height="8" fill="#000" opacity="0.28"/><rect x="{f(x - 16)}" y="{f(y - 14)}" width="12" height="8" fill="#c98c6f" stroke="#6e655a" stroke-width="0.5"/>')
        add("bld", f'<rect x="{f(x + 6)}" y="{f(y - 14)}" width="14" height="9" fill="#d6d0c3" stroke="#6e655a" stroke-width="0.5"/>')
        if rnd.random() < 0.5:
            add("water", f'<ellipse cx="{f(x + 16)}" cy="{f(y + 12)}" rx="10" ry="6" fill="{C["water"]}"/>')
        for _ in range(7):
            add("tree", f'<circle cx="{f(x + rnd.uniform(-30, 30))}" cy="{f(y + rnd.uniform(-22, 22))}" r="{f(rnd.uniform(2.5, 4.5))}" fill="#3f7a45"/>')
    for rx_, ry_ in ((215, 826), (1225, 748)):
        sx, sy = T(rx_, ry_)
        for k in range(4):
            add("bld", f'<circle cx="{f(sx + k * 17)}" cy="{f(sy)}" r="7.5" fill="#dfe3e6" stroke="#666" stroke-width="0.6"/>')
        add("bld", f'<rect x="{f(sx - 8)}" y="{f(sy + 14)}" width="60" height="24" fill="#d8d5c8" stroke="#6e655a" stroke-width="0.5"/>')
        add("label", f'<text x="{f(sx + 26)}" y="{f(sy + 52)}" class="lbl" text-anchor="middle">Silos</text>')


# ------------------------------------------------------------ vias e arvores
def draw_roads():
    for name, pts, w, k in ARTS:
        add("road", f'<path d="{path_d(pts)}" fill="none" stroke="#3f434a" stroke-width="{w + 3}" stroke-linejoin="round"/>')
    for name, pts, w, k in ARTS:
        add("road", f'<path d="{path_d(pts)}" fill="none" stroke="{C["road_in"]}" stroke-width="{w}" stroke-linejoin="round"/>')
        if k == "av" and w >= 20:
            add("road", f'<path d="{path_d(pts)}" fill="none" stroke="#7fae68" stroke-width="3.4"/>')
        if k == "hwy":
            add("road", f'<path d="{path_d(pts)}" fill="none" stroke="#e6c04a" stroke-width="1.6" stroke-dasharray="10 8"/>')
    for name, pts, w, k in ARTS:
        if name in ("Anel America", "PR-082 sul") or k == "st":
            continue
        best = max(range(len(pts) - 1), key=lambda i: math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]))
        a, b = pts[best], pts[best + 1]
        if math.hypot(b[0] - a[0], b[1] - a[1]) < 40:
            continue
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        if ang > 90 or ang < -90:
            ang += 180
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        add("label", f'<text x="{f(mx)}" y="{f(my + 3)}" class="lbl2" text-anchor="middle" transform="rotate({f(ang)} {f(mx)} {f(my + 3)})">{name}</text>')
    for river in RIVERS:
        add("water", f'<path d="{path_d(river)}" fill="none" stroke="{C["water_dk"]}" stroke-width="14" stroke-linejoin="round"/>')
        add("water", f'<path d="{path_d(river)}" fill="none" stroke="{C["water"]}" stroke-width="10" stroke-linejoin="round"/>')


def draw_street_trees():
    for name, pts, w, k in URBAN_ARTS:
        acc = 0.0
        for p, q in zip(pts, pts[1:]):
            dx, dy = q[0] - p[0], q[1] - p[1]
            L2 = math.hypot(dx, dy)
            if L2 < 0.01:
                continue
            ux, uy = dx / L2, dy / L2
            t = (15 - acc) if acc < 15 else 0
            while t < L2:
                x, y = p[0] + ux * t, p[1] + uy * t
                if near_urban(x, y, 60):
                    for s in (-1, 1):
                        tx, ty = x - uy * s * (w / 2 + 4), y + ux * s * (w / 2 + 4)
                        add("tree", f'<circle cx="{f(tx)}" cy="{f(ty)}" r="3.4" fill="#4a8a4c" stroke="#2f5d34" stroke-width="0.4"/>')
                t += 15
            acc = (acc + L2) % 15


def draw_plaza_and_parks():
    cx, cy = C0
    add("ground", f'<circle cx="{f(cx)}" cy="{f(cy)}" r="38" fill="#79ab63" stroke="#e4d9bf" stroke-width="3"/>')
    for ang in (0, 45, 90, 135):
        x, y = rot(36, 0, ang)
        add("ground", f'<line x1="{f(cx - x)}" y1="{f(cy - y)}" x2="{f(cx + x)}" y2="{f(cy + y)}" stroke="#e4d9bf" stroke-width="2.4"/>')
    add("ground", f'<circle cx="{f(cx)}" cy="{f(cy)}" r="10" fill="#e4d9bf"/><circle cx="{f(cx)}" cy="{f(cy)}" r="6" fill="{C["water"]}"/>')
    for _ in range(18):
        a, d = rnd.uniform(0, math.tau), rnd.uniform(14, 34)
        add("tree", f'<circle cx="{f(cx + d * math.cos(a))}" cy="{f(cy + d * math.sin(a))}" r="{f(rnd.uniform(2.4, 3.6))}" fill="#3f7a45"/>')
    add("label", f'<text x="{f(cx)}" y="{f(cy + 52 + 4)}" class="lbl" text-anchor="middle">Praca Central</text>')
    (ax, ay), (bx, by) = PARK_PAR
    add("ground", f'<rect x="{f(ax)}" y="{f(ay)}" width="{f(bx - ax)}" height="{f(by - ay)}" fill="#8fc27a" stroke="#d2cbb4" stroke-width="2"/>')
    add("ground", f'<rect x="{f(ax + 8)}" y="{f(ay + 10)}" width="{f(bx - ax - 16)}" height="{f((by - ay) * 0.4)}" fill="#7fb25f" stroke="#fff" stroke-width="0.8"/>')
    for _ in range(26):
        x, y = rnd.uniform(ax + 4, bx - 4), rnd.uniform(ay + 4, by - 4)
        add("tree", f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(rnd.uniform(2.8, 4.5))}" fill="#3a7442"/>')
    add("label", f'<text x="{f((ax + bx) / 2)}" y="{f(by + 12)}" class="lbl" text-anchor="middle">Parque Esportivo</text>')
    gx, gy = T(1040, 150)
    add("label", f'<text x="{f(gx)}" y="{f(gy)}" class="lbl3" text-anchor="middle">Cinturao Verde (mata e lagoas)</text>')


# ------------------------------------------------------------ predios publicos
INST = [
    ("prefeitura", "Prefeitura", 730, 455), ("forum", "Forum", 775, 495), ("biblioteca", "Biblioteca", 685, 495),
    ("mercado", "Mercado Municipal", 690, 535), ("delegacia", "Delegacia", 775, 535), ("correios", "Correios", 730, 545),
    ("hospital", "Hospital", 845, 440), ("pronto", "Pronto Atend.", 920, 470), ("bombeiros", "Bombeiros", 880, 565),
    ("escola", "Escola", 640, 405), ("escola", "Escola", 820, 360), ("escola", "Escola", 440, 470), ("escola", "Escola", 1090, 500),
    ("creche", "Creche", 610, 505), ("ubs", "Posto de Saude", 330, 505), ("ubs", "Posto de Saude", 1050, 690),
    ("ubs", "Posto de Saude", 480, 400), ("rodoviaria", "Terminal", 880, 720), ("cemiterio", "Cemiterio", 205, 680),
    ("estadio", "Estadio", 330, 612), ("praca", "", 600, 640), ("praca", "", 520, 250), ("praca", "", 1120, 560),
]


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    blocks = make_blocks()
    index_blocks(blocks)
    build_forest()
    draw_rural()
    draw_farms()
    used = set()
    for kind, label, rx_, ry_ in INST:
        tx, ty = T(rx_, ry_)
        cand = [b for b in blocks if b["d"] in ("centro", "medio", "peri") and id(b) not in used and b["bw"] >= 44]
        if not cand:
            continue
        b = min(cand, key=lambda q: math.hypot(q["cx"] - tx, q["cy"] - ty))
        used.add(id(b))
        b["kind"] = (kind, label)
    counts = {}
    for b in blocks:
        counts[b["zone"]] = counts.get(b["zone"], 0) + 1
        g = f'<g transform="translate({f(b["cx"])},{f(b["cy"])}) rotate({f(b["a"])})">'
        add("under", f'{g}<rect x="{f(-b["bw"] / 2 - 5)}" y="{f(-b["bh"] / 2 - 5)}" width="{f(b["bw"] + 10)}" height="{f(b["bh"] + 10)}" fill="{C["asphalt"]}"/></g>')
        add("blocks", f'{g}<rect x="{f(-b["bw"] / 2)}" y="{f(-b["bh"] / 2)}" width="{f(b["bw"])}" height="{f(b["bh"])}" fill="{C["walk"]}" stroke="#a69d89" stroke-width="0.6"/></g>')
        if b["kind"]:
            v.gen_inst(b, *b["kind"])
            parts = b["parts"]
        elif b["d"] in ("centro", "medio", "peri"):
            if b["d"] == "peri" and rnd.random() < 0.035:
                parts = [f'<rect x="{f(-b["bw"] / 2 + 2)}" y="{f(-b["bh"] / 2 + 2)}" width="{f(b["bw"] - 4)}" height="{f(b["bh"] - 4)}" fill="#8fb872"/>',
                         f'<rect x="{f(-b["bw"] / 2 + 10)}" y="{f(-b["bh"] / 2 + 8)}" width="{f(b["bw"] - 20)}" height="{f(b["bh"] - 16)}" fill="none" stroke="#fff" stroke-width="0.8"/>']
            else:
                parts = v.gen_lots(b)
        elif b["d"] == "cohab":
            parts = v.gen_cohab(b)
        elif b["d"] == "campus":
            parts = v.gen_campus(b)
        else:
            parts = v.gen_ind(b)
        add("bld", g + "".join(parts) + "</g>")
    # rotulos de zona na media dos quarteiroes
    for name in counts:
        zb = [b for b in blocks if b["zone"] == name]
        mx, my = sum(b["cx"] for b in zb) / len(zb), sum(b["cy"] for b in zb) / len(zb)
        if name == "Centro":
            my -= 232
        add("label", f'<text x="{f(mx)}" y="{f(my + 14 if name != "Centro" else my)}" class="lbl4" text-anchor="middle">{name}</text>')
    v.draw_condo()
    v.draw_park()
    draw_plaza_and_parks()
    draw_roads()
    draw_street_trees()
    # interface
    add("ui", '<rect x="22" y="22" width="520" height="60" fill="#10151c" opacity="0.88" rx="4"/>')
    add("ui", '<text x="34" y="46" class="title">CITY HELL: Cidade X (esboco 2D v2, tracado inspirado em Cianorte)</text>')
    add("ui", '<text x="34" y="66" class="sub">1800 x 1100 m | 1 px = 1 m | predios ate 30 m (8 andares) | cidade real comprimida cerca de 4,5x</text>')
    items = [("#8f98a8", "Centro radial (3 a 8 andares)"), ("#d9c2a0", "Bairros de classe media (1 a 5)"), ("#d9aa8c", "Periferia (1 a 2, lotes pequenos)"),
             ("#b9cf8e", "Condominio fechado"), ("#b7aea0", "Conjunto habitacional (5)"), ("#c6cac9", "Industrial e armazens"),
             ("#a7c07d", "Campus universitario"), (C["public"], "Predios publicos (faixa azul)"), (C["park"], "Parques e pracas"),
             (C["forest"], "Mata e fundo de vale"), ("#9ab85f", "Lavouras e chacaras"), (C["water"], "Agua"), (C["terra"], "Estrada de terra")]
    lx, ly = W - 254, 150
    add("ui", f'<rect x="{lx}" y="{ly}" width="232" height="{18 * len(items) + 12}" fill="#10151c" opacity="0.88" rx="4"/>')
    for i, (col, txt) in enumerate(items):
        add("ui", f'<rect x="{lx + 10}" y="{ly + 10 + i * 18}" width="14" height="11" fill="{col}" stroke="#fff" stroke-width="0.5"/>'
                  f'<text x="{lx + 32}" y="{ly + 19 + i * 18}" class="leg">{txt}</text>')
    bx, by = W - 250, H - 60
    add("ui", f'<rect x="{bx - 12}" y="{by - 26}" width="240" height="56" fill="#10151c" opacity="0.88" rx="4"/>')
    add("ui", f'<rect x="{bx}" y="{by}" width="200" height="4" fill="#fff"/><rect x="{bx}" y="{by}" width="100" height="4" fill="#222"/>')
    add("ui", f'<text x="{bx}" y="{by - 8}" class="leg">0           100           200 m</text>')
    add("ui", f'<g transform="translate({W - 60},{110})"><circle r="22" fill="#10151c" opacity="0.88"/><path d="M0,-17 L6,6 L0,2 L-6,6 Z" fill="#fff"/><text y="-22" class="leg" text-anchor="middle">N</text></g>')
    defs = "".join(
        f'<pattern id="st{k}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(22)">'
        f'<rect width="6" height="6" fill="{a}"/><line x1="0" y1="0" x2="0" y2="6" stroke="{b}" stroke-width="2.2"/></pattern>'
        for k, (a, b) in enumerate(v.FIELD_STRIPES))
    style = ("<style>.lbl{font:bold 9px 'Liberation Sans',sans-serif;fill:#10151c;paint-order:stroke;stroke:#fff;stroke-width:2.6px;stroke-linejoin:round}"
             ".lbl2{font:bold 10px 'Liberation Sans',sans-serif;fill:#fff;paint-order:stroke;stroke:#2b2f36;stroke-width:2.4px}"
             ".lbl3{font:bold 13px 'Liberation Sans',sans-serif;fill:#e9f3df;paint-order:stroke;stroke:#183a1d;stroke-width:3px}"
             ".lbl4{font:bold 12px 'Liberation Sans',sans-serif;fill:#10151c;paint-order:stroke;stroke:#fff;stroke-width:3.4px;stroke-linejoin:round}"
             ".title{font:bold 15px 'Liberation Sans',sans-serif;fill:#fff}.sub{font:11px 'Liberation Sans',sans-serif;fill:#cfd6df}"
             ".leg{font:10px 'Liberation Sans',sans-serif;fill:#e6ebf2}</style>")
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', f"<defs>{defs}</defs>", style,
           f'<rect width="{W}" height="{H}" fill="{C["grass"]}"/>']
    for k in ("fields", "forest", "forest_hi", "under", "ground", "water", "blocks", "bld", "road", "tree", "label", "ui"):
        svg += v.L[k]
    svg.append("</svg>")
    svg_path = OUT_DIR / "esboco_cidade_v2.svg"
    svg_path.write_text("\n".join(svg), encoding="utf-8")
    png_path = OUT_DIR / "esboco_cidade_v2.png"
    subprocess.run(["rsvg-convert", "-w", "3000", "-o", str(png_path), str(svg_path)], check=True)
    print("quarteiroes por zona:", counts, "total", len(blocks))
    print("SVG", svg_path, svg_path.stat().st_size // 1024, "KB | PNG", png_path)
    print("DONE")


if __name__ == "__main__":
    main()

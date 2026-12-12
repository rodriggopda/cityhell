#!/usr/bin/env python3
"""Esboco 2D plano da Cidade X (inspirada em uma cidade planejada do norte do Parana, ~80 mil habitantes).

Uso: python3 tools/maps/build_city_sketch.py [--seed N]
Saida: docs/maps/esboco_cidade_v1.svg e .png (via rsvg-convert).

Escala do jogo: 1 px = 1 m. Mapa de 1800 x 1100 m. Casas, portas e personagens continuam em 1:1,
so as distancias foram comprimidas. Predios de ate 30 m (8 andares). Luz vinda do noroeste: a sombra
alongada mostra a altura de cada predio.
"""
import math
import random
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "docs" / "maps"
W, H = 1800, 1100
CX, CY = 860, 540            # centro da cidade
URX, URY = 650, 385          # elipse da mancha urbana
SEED = 11
if "--seed" in sys.argv:
    SEED = int(sys.argv[sys.argv.index("--seed") + 1])
rnd = random.Random(SEED)

LAYERS = ("fields", "forest", "forest_hi", "under", "water", "ground", "blocks", "bld", "road", "tree", "label", "ui")
L = {k: [] for k in LAYERS}


def add(layer, s):
    L[layer].append(s)


def f(v):
    return f"{v:.1f}"


def rot(x, y, a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return x * c - y * s, x * s + y * c


def ell(x, y, cx, cy, rx, ry):
    return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2


def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy)), (ax + t * dx, ay + t * dy)


def poly_dist(px, py, pts):
    best = (1e9, None)
    for a, b in zip(pts, pts[1:]):
        d, q = seg_dist(px, py, a[0], a[1], b[0], b[1])
        if d < best[0]:
            best = (d, q)
    return best


def catmull(pts, steps=8):
    out = []
    p = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for k in range(steps):
            t = k / steps
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    out.append(tuple(pts[-1]))
    return out


def path_d(pts):
    return "M" + " L".join(f"{f(x)},{f(y)}" for x, y in pts)


def rect_poly(x, y, w, h, fill, extra=""):
    return f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" fill="{fill}" {extra}/>'


# ------------------------------------------------------------ paleta
C = {
    "grass": "#a3b86e", "asphalt": "#5b6068", "road_in": "#767b84", "walk": "#d8d0bc", "yard": "#c9cfa6",
    "conc": "#bdb8ad", "water": "#5b93a8", "water_dk": "#477b90", "forest": "#2d5a34", "forest_hi": "#3f7a45",
    "forest_dot": "#528f55", "park": "#76a85f", "terra": "#b5593c", "terra_dk": "#8f432d", "ind_yard": "#a39d90",
    "public": "#4f7cc4", "public_dk": "#35599a", "red": "#c0392b",
}

# ------------------------------------------------------------ geografia
RIVER = catmull([(1800, 90), (1450, 135), (1180, 105), (900, 118), (620, 140), (330, 200), (190, 380),
                 (140, 620), (210, 860), (180, 1100)])
RODOVIA = catmull([(0, 985), (400, 1000), (800, 985), (1100, 950), (1400, 940), (1800, 962)])
FERROVIA = [(x, y + 40) for x, y in RODOVIA]
RING = [(CX + 490 * math.cos(math.tau * i / 72), CY + 290 * math.sin(math.tau * i / 72)) for i in range(73)]
ARTS = [
    ("Av. Principal", catmull([(120, 540), (500, 540), (860, 540), (1220, 540), (1620, 548)]), 28),
    ("Av. Central", [(860, 150), (860, 540), (860, 990)], 28),
    ("Av. Diagonal", catmull([(640, 205), (745, 380), (860, 540), (1080, 700), (1420, 890), (1560, 940)]), 18),
    ("Anel Viario", RING, 16),
    ("Acesso Condominio", [(1050, 330), (1050, 440), (1050, 540)], 12),
    ("Acesso Universidade", [(1290, 540), (1290, 640), (1290, 760), (1290, 950)], 14),
    ("Rodovia", RODOVIA, 30),
]
URBAN_ARTS = [a for a in ARTS if a[0] != "Rodovia"]

# florestas: (cx, cy, raio, quantidade)
FOREST_AREAS = [(1620, 260, 190, 190), (1500, 430, 90, 60), (1700, 580, 120, 100), (1650, 780, 90, 50), (1740, 930, 80, 40),
                (300, 110, 160, 90), (700, 60, 150, 70), (1100, 55, 150, 70), (110, 830, 110, 60), (1000, 1065, 100, 50),
                (60, 300, 110, 60), (1450, 1060, 120, 60)]
FOREST_C = []


def build_forest():
    for cx, cy, R, n in FOREST_AREAS:
        for _ in range(n):
            a, d = rnd.uniform(0, math.tau), R * math.sqrt(rnd.random())
            x, y = cx + d * math.cos(a), cy + d * math.sin(a) * 0.85
            if ell(x, y, CX, CY, URX * 1.04, URY * 1.04) < 1 or not (-20 < x < W + 20 and -20 < y < H + 20):
                continue
            FOREST_C.append((x, y, rnd.uniform(16, 38)))
    for i in range(0, len(RIVER) - 1, 2):
        x, y = RIVER[i]
        for _ in range(2):
            ox, oy = rnd.uniform(-34, 34), rnd.uniform(-34, 34)
            xx, yy = x + ox, y + oy
            if ell(xx, yy, CX, CY, URX * 1.0, URY * 1.0) < 1:
                continue
            FOREST_C.append((xx, yy, rnd.uniform(14, 28)))
    for x, y, r in FOREST_C:
        add("forest", f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{C["forest"]}"/>')
    for x, y, r in FOREST_C:
        add("forest_hi", f'<circle cx="{f(x - r * 0.22)}" cy="{f(y - r * 0.22)}" r="{f(r * 0.62)}" fill="{C["forest_hi"]}"/>')
        if r > 24:
            add("forest_hi", f'<circle cx="{f(x - r * 0.36)}" cy="{f(y - r * 0.36)}" r="{f(r * 0.26)}" fill="{C["forest_dot"]}"/>')


def in_forest(x, y):
    for cx, cy, r in FOREST_C:
        if abs(x - cx) < r and abs(y - cy) < r and (x - cx) ** 2 + (y - cy) ** 2 < (r * 0.9) ** 2:
            return True
    return False


# ------------------------------------------------------------ distritos
PARK = (420, 345, 115, 72)
CONDO = (1200, 330, 150, 68)
COHAB = (1300, 600, 160, 95)
CAMPUS = (1300, 790, 175, 95)
IND = (240, 690, 820, 940)  # x0, y0, x1, y1


def district(x, y):
    if ell(x, y, *PARK) < 1.12:
        return None
    if ell(x, y, *CONDO) < 1.1:
        return None
    if ell(x, y, *COHAB) < 1:
        return "cohab"
    if ell(x, y, *CAMPUS) < 1:
        return "campus"
    if IND[0] < x < IND[2] and IND[1] < y < IND[3] and (y > 790 or x < 520):
        return "ind"
    r = ell(x, y, CX, CY, URX, URY)
    if r > 1:
        return None
    if r > 0.60 and r < 0.84:
        pass
    if abs(x - CX) < 250 and abs(y - CY) < 150:
        return "centro"
    if r > 0.62 and (x < CX - 300 or y > CY + 190):
        return "peri"
    return "medio"


PAR = {
    "centro": dict(a=0, bw=66, bh=44, st=10), "medio": dict(a=0, bw=66, bh=44, st=10),
    "peri": dict(a=16, bw=54, bh=34, st=8), "cohab": dict(a=0, bw=96, bh=50, st=14),
    "campus": dict(a=0, bw=130, bh=76, st=16), "ind": dict(a=-6, bw=120, bh=76, st=16),
}


def road_blocked(x, y, tol=6):
    for name, pts, w in ARTS:
        d, _ = poly_dist(x, y, pts)
        if d < w / 2 - tol:
            return True
    d, _ = poly_dist(x, y, FERROVIA)
    if d < 16:
        return True
    d, _ = poly_dist(x, y, RIVER)
    return d < 26


def make_blocks():
    blocks = []
    grids = {"urb": ("centro", "medio"), "peri": ("peri",), "cohab": ("cohab",), "campus": ("campus",), "ind": ("ind",)}
    for gname, allowed in grids.items():
        p = PAR["centro" if gname == "urb" else gname]
        a, bw, bh, st = p["a"], p["bw"], p["bh"], p["st"]
        sx, sy = bw + st, bh + st
        for i in range(-30, 31):
            for j in range(-30, 31):
                lx, ly = (i + 0.5) * sx, (j + 0.5) * sy
                gx, gy = rot(lx, ly, a)
                gx, gy = gx + CX, gy + CY
                if not (0 < gx < W and 0 < gy < H):
                    continue
                dc = district(gx, gy)
                if dc not in allowed or road_blocked(gx, gy):
                    continue
                bad = 0
                for ox, oy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    cx2, cy2 = rot(lx + ox * bw * 0.48, ly + oy * bh * 0.48, a)
                    cx2, cy2 = cx2 + CX, cy2 + CY
                    if district(cx2, cy2) not in allowed or road_blocked(cx2, cy2, 14) or in_forest(cx2, cy2):
                        bad += 1
                if bad == 0 or (bad == 1 and gname in ("peri", "ind")):
                    blocks.append(dict(cx=gx, cy=gy, a=a, bw=bw, bh=bh, d=dc, kind=None))
    return blocks


# ------------------------------------------------------------ construcao dos lotes
FLOOR_COL = {
    1: ["#d9aa8c", "#e7d6b5", "#c98d70", "#d6c8ac", "#bcc5a9", "#e3b9a0"],
    2: ["#c6977f", "#dac3a1", "#b9aa9d", "#cfae8f", "#c2b8a5"],
    3: ["#bbafa4", "#aaa7a1", "#c5b59b", "#b3a79a"],
    4: ["#b0a79e", "#a7a49f", "#bfae95"],
    5: ["#a39f9c", "#9fa3a8", "#b2a58f"],
    6: ["#919aab", "#a4aab4", "#808c9c"],
    7: ["#8890a1", "#98a0ad", "#79869a"],
    8: ["#7f899b", "#8f98a8", "#707d92"],
}


def local_shadow(a, floors):
    h = floors * 3.0 if floors > 1 else 2.6
    sx, sy = rot(0.72 * h * 0.55, 0.55 * h * 0.55, -a)
    return sx, sy


def bld(parts, x, y, w, h, floors, a, color=None, roof_tier=True, edge="#6e655a"):
    """Predio retangular no sistema local do quarteirao, com sombra pela altura."""
    sx, sy = local_shadow(a, floors)
    col = color or rnd.choice(FLOOR_COL[min(8, max(1, floors))])
    if floors >= 2:
        parts.append(f'<rect x="{f(x + sx)}" y="{f(y + sy)}" width="{f(w)}" height="{f(h)}" fill="#000" opacity="0.30"/>')
    parts.append(f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" fill="{col}" stroke="{edge}" stroke-width="0.5"/>')
    if floors >= 6 and roof_tier and w > 12 and h > 10:
        iw, ih = w * 0.55, h * 0.5
        ix, iy = x + (w - iw) / 2, y + (h - ih) / 2
        parts.append(f'<rect x="{f(ix + sx * 0.4)}" y="{f(iy + sy * 0.4)}" width="{f(iw)}" height="{f(ih)}" fill="#000" opacity="0.25"/>')
        parts.append(f'<rect x="{f(ix)}" y="{f(iy)}" width="{f(iw)}" height="{f(ih)}" fill="#c3c9d2" stroke="{edge}" stroke-width="0.4"/>')


def floors_for(b, x, y):
    d = b["d"]
    if d == "centro":
        dist = math.hypot(x - CX, (y - CY) * 1.4)
        base = 8 - min(6, int(dist / 42))
        return max(2, min(8, base + rnd.choice((-2, -1, 0, 0, 1))))
    if d == "medio":
        return rnd.choice((1, 1, 1, 2, 2, 2, 3, 3, 4, 5))
    return rnd.choice((1, 1, 1, 1, 2))


def gen_lots(b):
    d, bw, bh, a = b["d"], b["bw"], b["bh"], b["a"]
    parts = []
    wr = {"centro": (12, 26), "medio": (9, 13), "peri": (6, 9)}[d]
    for row in (-1, 1):
        y_front = row * (bh / 2 - 1.0)
        y_back = row * 1.0
        depth_lot = abs(y_front - y_back)
        x = -bw / 2 + 1.0
        while x < bw / 2 - 4:
            lw = min(rnd.uniform(*wr), bw / 2 - 1.0 - x)
            if lw < 5:
                break
            gx, gy = rot(x + lw / 2, (y_front + y_back) / 2, a)
            fl = floors_for(b, gx + b["cx"], gy + b["cy"])
            lot_fill = C["conc"] if d == "centro" else C["yard"]
            ly0 = min(y_front, y_back)
            parts.append(f'<rect x="{f(x)}" y="{f(ly0)}" width="{f(lw)}" height="{f(depth_lot)}" fill="{lot_fill}" stroke="#a9a08c" stroke-width="0.35"/>')
            if d == "centro":
                sf, dep, ws = 0.0, depth_lot * rnd.uniform(0.8, 0.95), 0.4
            elif d == "medio":
                sf, dep, ws = rnd.uniform(2.0, 5.0), depth_lot * rnd.uniform(0.5, 0.68), rnd.uniform(1.4, 3.0)
            else:
                sf, dep, ws = rnd.uniform(0.0, 2.0), depth_lot * rnd.uniform(0.5, 0.72), rnd.choice((0.3, 0.3, 1.5))
            if row > 0:
                by = y_front - sf - dep
            else:
                by = y_front + sf
            bld(parts, x + ws / 2, by, lw - ws, dep, fl, a)
            if d != "centro" and rnd.random() < 0.55:
                ty = (y_back + (by + dep if row < 0 else by)) / 2 + row * 0.0
                parts.append(f'<circle cx="{f(x + rnd.uniform(1.5, lw - 1.5))}" cy="{f(y_back - row * rnd.uniform(1.4, 3.2))}" r="{f(rnd.uniform(1.2, 2.3))}" fill="#4f8a4a" opacity="0.9"/>')
            x += lw
    return parts


def gen_cohab(b):
    parts = [f'<rect x="{f(-b["bw"] / 2)}" y="{f(-b["bh"] / 2)}" width="{f(b["bw"])}" height="{f(b["bh"])}" fill="#b5c28f"/>']
    n = rnd.choice((2, 3))
    for i in range(n):
        y = -b["bh"] / 2 + 8 + i * (b["bh"] - 16) / max(1, n - 1) - (6 if n == 2 and i == 0 else 0)
        bld(parts, -b["bw"] / 2 + 12, -b["bh"] / 2 + 6 + i * (b["bh"] - 12) / n, b["bw"] - 24, 13, 5, b["a"], color="#b7aea0")
    parts.append(f'<rect x="{f(b["bw"] / 2 - 30)}" y="{f(b["bh"] / 2 - 18)}" width="22" height="12" fill="#c46f4e" opacity="0.8"/>')
    return parts


def gen_campus(b):
    bw, bh, a = b["bw"], b["bh"], b["a"]
    parts = [f'<rect x="{f(-bw / 2)}" y="{f(-bh / 2)}" width="{f(bw)}" height="{f(bh)}" fill="#a7c07d"/>']
    bld(parts, -bw / 2 + 14, -bh / 2 + 12, 72, 22, 3, a, color="#c8b79a")
    bld(parts, -bw / 2 + 14, -bh / 2 + 12, 22, 70, 3, a, color="#c8b79a")
    bld(parts, bw / 2 - 70, -bh / 2 + 18, 54, 26, 4, a, color="#b0a79c")
    bld(parts, -10, bh / 2 - 36, 60, 20, 2, a, color="#d2c2a4")
    parts.append(f'<rect x="{f(bw / 2 - 58)}" y="{f(bh / 2 - 36)}" width="42" height="24" fill="#c7623f" stroke="#fff" stroke-width="0.8"/>')
    return parts


def gen_ind(b):
    bw, bh, a = b["bw"], b["bh"], b["a"]
    parts = [f'<rect x="{f(-bw / 2)}" y="{f(-bh / 2)}" width="{f(bw)}" height="{f(bh)}" fill="{C["ind_yard"]}"/>']
    roofs = ["#d9d6cb", "#c6cac9", "#d8c9a6", "#e4e2da", "#b9bfc4"]
    mode = rnd.choice(("one", "two", "saw", "l"))
    if mode == "one":
        w, h = bw * rnd.uniform(0.62, 0.8), bh * rnd.uniform(0.5, 0.68)
        gal(parts, -bw / 2 + 6, -bh / 2 + 6, w, h, rnd.choice(roofs), a)
    elif mode == "two":
        gal(parts, -bw / 2 + 6, -bh / 2 + 6, bw * 0.46, bh * 0.62, rnd.choice(roofs), a)
        gal(parts, bw * 0.04, -bh / 2 + 6, bw * 0.44, bh * 0.5, rnd.choice(roofs), a)
    elif mode == "saw":
        w, h = bw * 0.78, bh * 0.58
        gal(parts, -bw / 2 + 6, -bh / 2 + 6, w, h, "#cfcdc2", a, saw=True)
    else:
        gal(parts, -bw / 2 + 6, -bh / 2 + 6, bw * 0.7, bh * 0.36, rnd.choice(roofs), a)
        gal(parts, -bw / 2 + 6, -bh / 2 + 6 + bh * 0.36, bw * 0.3, bh * 0.3, rnd.choice(roofs), a)
    parts.append(f'<rect x="{f(bw / 2 - 30)}" y="{f(-bh / 2 + 6)}" width="22" height="14" fill="#c9b99a" stroke="#6e655a" stroke-width="0.5"/>')
    for k in range(rnd.randint(2, 6)):
        tx, ty = rnd.uniform(-bw / 2 + 10, bw / 2 - 22), bh / 2 - rnd.uniform(6, 18)
        parts.append(f'<rect x="{f(tx)}" y="{f(ty)}" width="9" height="3" fill="{rnd.choice(("#f2f2f2", "#d95f3b", "#4b7cb8", "#e6c04a"))}" stroke="#333" stroke-width="0.3"/>')
    if rnd.random() < 0.4:
        for k in range(2):
            parts.append(f'<circle cx="{f(bw / 2 - 14 - k * 14)}" cy="{f(bh / 2 - 14)}" r="5" fill="#dfe3e6" stroke="#666" stroke-width="0.5"/>')
    return parts


def gal(parts, x, y, w, h, col, a, saw=False):
    parts.append(f'<rect x="{f(x + 3)}" y="{f(y + 3)}" width="{f(w)}" height="{f(h)}" fill="#000" opacity="0.28"/>')
    parts.append(f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" fill="{col}" stroke="#6e655a" stroke-width="0.6"/>')
    step = 6 if saw else 9
    k = 1
    while x + k * step < x + w:
        xx = x + k * step
        parts.append(f'<line x1="{f(xx)}" y1="{f(y + 0.5)}" x2="{f(xx)}" y2="{f(y + h - 0.5)}" stroke="#000" opacity="{0.22 if saw else 0.12}" stroke-width="{1.0 if saw else 0.5}"/>')
        k += 1


# ------------------------------------------------------------ predios publicos
INST = [
    ("praca", "Praca Central", 905, 510), ("prefeitura", "Prefeitura", 815, 510), ("mercado", "Mercado Municipal", 815, 570),
    ("forum", "Forum", 905, 450), ("biblioteca", "Biblioteca", 905, 570), ("hospital", "Hospital", 680, 600),
    ("pronto", "Pronto Atend.", 1010, 450), ("delegacia", "Delegacia", 995, 570), ("bombeiros", "Bombeiros", 1040, 640),
    ("escola", "Escola", 610, 440), ("escola", "Escola", 1090, 440), ("escola", "Escola", 480, 640),
    ("creche", "Creche", 700, 420), ("correios", "Correios", 725, 510), ("ubs", "Posto de Saude", 430, 500),
    ("ubs", "Posto de Saude", 1120, 650), ("rodoviaria", "Terminal", 960, 850), ("cemiterio", "Cemiterio", 1100, 850),
    ("estadio", "Estadio", 420, 720),
]
INST_COL = {"prefeitura": "#d9d0b8", "mercado": "#d5a97a", "forum": "#d9d0b8", "biblioteca": "#cdbd9a", "hospital": "#e9ecf0",
            "pronto": "#e9ecf0", "delegacia": "#8aa1c4", "bombeiros": "#c9523e", "escola": "#e6c570", "creche": "#f0b8a0",
            "correios": "#e2c34f", "ubs": "#e9ecf0"}


def gen_inst(b, kind, label):
    bw, bh, a = b["bw"], b["bh"], b["a"]
    parts = [f'<rect x="{f(-bw / 2)}" y="{f(-bh / 2)}" width="{f(bw)}" height="{f(bh)}" fill="#c4c0b1"/>']
    if kind == "praca":
        parts.append(f'<rect x="{f(-bw / 2 + 1)}" y="{f(-bh / 2 + 1)}" width="{f(bw - 2)}" height="{f(bh - 2)}" fill="#79ab63"/>')
        parts.append(f'<line x1="{f(-bw / 2)}" y1="{f(-bh / 2)}" x2="{f(bw / 2)}" y2="{f(bh / 2)}" stroke="#e4d9bf" stroke-width="3"/>')
        parts.append(f'<line x1="{f(bw / 2)}" y1="{f(-bh / 2)}" x2="{f(-bw / 2)}" y2="{f(bh / 2)}" stroke="#e4d9bf" stroke-width="3"/>')
        parts.append(f'<circle cx="0" cy="0" r="9" fill="#e4d9bf"/><circle cx="0" cy="0" r="5" fill="{C["water"]}"/>')
        bld(parts, -bw / 2 + 6, -8, 18, 16, 3, a, color="#e6dcc4")
        for _ in range(14):
            parts.append(f'<circle cx="{f(rnd.uniform(-bw / 2 + 4, bw / 2 - 4))}" cy="{f(rnd.uniform(-bh / 2 + 4, bh / 2 - 4))}" r="2.6" fill="#3f7a45"/>')
    elif kind == "cemiterio":
        parts.append(f'<rect x="{f(-bw / 2 + 2)}" y="{f(-bh / 2 + 2)}" width="{f(bw - 4)}" height="{f(bh - 4)}" fill="#9cb982"/>')
        for i in range(8):
            for j in range(4):
                parts.append(f'<rect x="{f(-bw / 2 + 8 + i * 9.5)}" y="{f(-bh / 2 + 10 + j * 10)}" width="5" height="3" fill="#e8e6e0"/>')
        bld(parts, bw / 2 - 18, -bh / 2 + 4, 12, 9, 1, a, color="#e0d8c6")
    elif kind == "estadio":
        parts.append(f'<rect x="{f(-bw / 2 + 2)}" y="{f(-bh / 2 + 2)}" width="{f(bw - 4)}" height="{f(bh - 4)}" fill="#8fb872"/>')
        parts.append(f'<ellipse cx="0" cy="0" rx="{f(bw / 2 - 8)}" ry="{f(bh / 2 - 6)}" fill="none" stroke="#d6d0c0" stroke-width="5"/>')
        parts.append(f'<rect x="{f(-bw / 2 + 14)}" y="{f(-bh / 2 + 12)}" width="{f(bw - 28)}" height="{f(bh - 24)}" fill="#7fb25f" stroke="#fff" stroke-width="0.8"/>')
    elif kind == "rodoviaria":
        bld(parts, -bw / 2 + 5, -bh / 2 + 5, bw - 10, 14, 2, a, color="#d5c8a8")
        for k in range(6):
            parts.append(f'<rect x="{f(-bw / 2 + 8 + k * 13)}" y="{f(bh / 2 - 17)}" width="9" height="4" fill="{rnd.choice(("#e6c04a", "#d95f3b", "#f2f2f2"))}" stroke="#333" stroke-width="0.3"/>')
    else:
        col = INST_COL.get(kind, "#d9d0b8")
        if kind in ("escola", "creche"):
            bld(parts, -bw / 2 + 6, -bh / 2 + 6, bw - 12, 14, 2, a, color=col)
            bld(parts, -bw / 2 + 6, -bh / 2 + 6, 14, bh - 12, 2, a, color=col)
            bld(parts, bw / 2 - 20, -bh / 2 + 6, 14, bh - 12, 2, a, color=col)
            parts.append(f'<rect x="{f(-bw / 2 + 24)}" y="{f(-bh / 2 + 24)}" width="{f(bw - 48)}" height="{f(bh - 32)}" fill="#c7623f" opacity="0.85" stroke="#fff" stroke-width="0.7"/>')
        elif kind in ("hospital", "pronto"):
            fl = 5 if kind == "hospital" else 3
            bld(parts, -bw / 2 + 6, -bh / 2 + 6, bw - 12, 16, fl, a, color=col)
            bld(parts, -bw / 2 + 10, -bh / 2 + 6, 18, bh - 12, fl, a, color=col)
            bld(parts, bw / 2 - 28, -bh / 2 + 6, 18, bh - 12, fl, a, color=col)
            parts.append(f'<rect x="-3" y="{f(-bh / 2 + 9)}" width="6" height="10" fill="{C["red"]}"/><rect x="-5" y="{f(-bh / 2 + 11)}" width="10" height="6" fill="{C["red"]}"/>')
        else:
            bld(parts, -bw / 2 + 8, -bh / 2 + 8, bw - 16, bh - 20, 3 if kind in ("prefeitura", "forum") else 2, a, color=col)
        parts.append(f'<rect x="{f(-bw / 2)}" y="{f(-bh / 2)}" width="{f(bw)}" height="3" fill="{C["public"]}"/>')
    b["parts"] = parts
    gx, gy = b["cx"], b["cy"]
    add("label", f'<text x="{f(gx)}" y="{f(gy + 3)}" class="lbl" text-anchor="middle">{label}</text>')


# ------------------------------------------------------------ condominio, parque, rural
def draw_condo():
    cx, cy, rx, ry = CONDO
    add("ground", f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="#b9cf8e"/>')
    add("ground", f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="#7d7a70" stroke-width="2" stroke-dasharray="6 3"/>')
    add("ground", f'<ellipse cx="{cx}" cy="{cy}" rx="{rx - 32}" ry="{ry - 22}" fill="none" stroke="{C["asphalt"]}" stroke-width="9"/>')
    add("ground", f'<ellipse cx="{cx}" cy="{cy}" rx="{rx - 32}" ry="{ry - 22}" fill="none" stroke="{C["road_in"]}" stroke-width="6"/>')
    add("water", f'<ellipse cx="{cx}" cy="{cy}" rx="{rx - 70}" ry="14" fill="{C["water"]}" stroke="#d6ead4" stroke-width="1.5"/>')
    add("ground", f'<rect x="{cx - rx - 6}" y="{cy - 8}" width="14" height="16" fill="#8a8a86"/>')
    n = 36
    for side, off in ((1, 18), (-1, -17)):
        for i in range(n):
            t = math.tau * (i + rnd.uniform(-0.15, 0.15)) / n
            ex, ey = (rx - 32) * math.cos(t), (ry - 22) * math.sin(t)
            tx, ty = -(rx - 32) * math.sin(t), (ry - 22) * math.cos(t)
            ang = math.degrees(math.atan2(ty, tx))
            nl = math.hypot(ex / (rx - 32) ** 2, ey / (ry - 22) ** 2)
            nx, ny = ex / (rx - 32) ** 2 / nl, ey / (ry - 22) ** 2 / nl
            px, py = cx + ex + nx * off * side * (1 if side > 0 else 1) * (1 if off > 0 else -1) * (1 if off > 0 else 1), cy + ey + ny * off
            if side < 0:
                px, py = cx + ex + nx * off, cy + ey + ny * off
            w, h = rnd.uniform(10, 14), rnd.uniform(8, 11)
            add("bld", f'<g transform="translate({f(px)},{f(py)}) rotate({f(ang)})">'
                       f'<rect x="{f(-w / 2 + 2)}" y="{f(-h / 2 + 2)}" width="{f(w)}" height="{f(h)}" fill="#000" opacity="0.3"/>'
                       f'<rect x="{f(-w / 2)}" y="{f(-h / 2)}" width="{f(w)}" height="{f(h)}" fill="{rnd.choice(("#e9e1d0", "#d9cdb4", "#cfd6d9", "#e4d3c1"))}" stroke="#6e655a" stroke-width="0.5"/>'
                       f'<rect x="{f(-w / 2 + 1)}" y="{f(-h / 2 + 1)}" width="{f(w * 0.35)}" height="{f(h - 2)}" fill="#a85a3d" opacity="0.7"/>'
                       + (f'<rect x="{f(w / 2 + 1)}" y="{f(-3)}" width="7" height="5" fill="{C["water"]}" stroke="#fff" stroke-width="0.4"/>' if rnd.random() < 0.45 else '')
                       + '</g>')
            if rnd.random() < 0.7:
                tx2, ty2 = px + nx * off * 0.9 * (1 if off > 0 else 1), py + ny * off * 0.9
                add("tree", f'<circle cx="{f(tx2)}" cy="{f(ty2)}" r="{f(rnd.uniform(2.4, 3.8))}" fill="#3f7a45"/>')
    add("label", f'<text x="{cx}" y="{cy + 4}" class="lbl" text-anchor="middle">Condominio</text>')


def draw_park():
    cx, cy, rx, ry = PARK
    add("ground", f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{C["park"]}" stroke="#d2cbb4" stroke-width="3"/>')
    add("water", f'<ellipse cx="{cx + 22}" cy="{cy + 6}" rx="56" ry="26" fill="{C["water"]}" stroke="#e0dcc6" stroke-width="2.4" transform="rotate(-12 {cx + 22} {cy + 6})"/>')
    for pts in (catmull([(cx - 120, cy + 20), (cx - 60, cy - 30), (cx + 10, cy - 52), (cx + 80, cy - 30), (cx + 125, cy + 10)]),
                catmull([(cx - 80, cy + 60), (cx - 20, cy + 40), (cx + 30, cy + 45), (cx + 90, cy + 50)])):
        add("ground", f'<path d="{path_d(pts)}" fill="none" stroke="#e5dcc3" stroke-width="3"/>')
    add("ground", f'<rect x="{cx - 108}" y="{cy - 14}" width="24" height="14" fill="#c7623f" stroke="#fff" stroke-width="0.8"/>')
    for _ in range(190):
        a, d = rnd.uniform(0, math.tau), math.sqrt(rnd.random())
        x, y = cx + rx * 0.97 * d * math.cos(a), cy + ry * 0.97 * d * math.sin(a)
        if ell(x, y, cx + 22, cy + 6, 62, 32) < 1:
            continue
        r = rnd.uniform(3.5, 7)
        add("tree", f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="#3a7442"/><circle cx="{f(x - r * 0.25)}" cy="{f(y - r * 0.25)}" r="{f(r * 0.6)}" fill="#4f9150"/>')
    add("label", f'<text x="{cx}" y="{cy + ry + 14}" class="lbl" text-anchor="middle">Parque Municipal</text>')


FIELD_STRIPES = [("#9ab85f", "#86a74e"), ("#c8c27a", "#b5b066"), ("#7fa95a", "#6d9a4b"), ("#b86d4a", "#a15c3d"), ("#d2c785", "#bfb572")]


def draw_rural(blocks):
    ang = 22
    sx, sy = 140, 104
    for i in range(-22, 23):
        for j in range(-22, 23):
            lx, ly = i * sx, j * sy
            gx, gy = rot(lx, ly, ang)
            gx, gy = gx + CX, gy + CY
            if not (-60 < gx < W + 60 and -60 < gy < H + 60):
                continue
            if ell(gx, gy, CX, CY, URX * 1.12, URY * 1.18) < 1:
                continue
            corners = [rot(lx + ox * sx / 2, ly + oy * sy / 2, ang) for ox, oy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            pts = [(CX + cx2, CY + cy2) for cx2, cy2 in corners]
            if in_forest(gx, gy) or poly_dist(gx, gy, RIVER)[0] < 50:
                continue
            if poly_dist(gx, gy, RODOVIA)[0] < 50 or poly_dist(gx, gy, FERROVIA)[0] < 36:
                continue
            k = rnd.randrange(len(FIELD_STRIPES))
            add("fields", f'<polygon points="{" ".join(f(x) + "," + f(y) for x, y in pts)}" fill="url(#st{k})" stroke="#6f8a47" stroke-width="0.8"/>')
            if i % 3 == 0:
                (x1, y1), (x2, y2) = pts[0], pts[3]
                add("fields", f'<line x1="{f(x1)}" y1="{f(y1)}" x2="{f(x2)}" y2="{f(y2)}" stroke="{C["terra"]}" stroke-width="3.4"/>')


def draw_farms():
    roads = [RODOVIA] + [a[1] for a in ARTS if a[0] in ("Av. Principal", "Av. Central", "Av. Diagonal")]
    spots = []
    tries = 0
    while len(spots) < 11 and tries < 4000:
        tries += 1
        x, y = rnd.uniform(40, W - 40), rnd.uniform(40, H - 40)
        if ell(x, y, CX, CY, URX * 1.25, URY * 1.3) < 1 or in_forest(x, y) or poly_dist(x, y, RIVER)[0] < 70:
            continue
        if poly_dist(x, y, RODOVIA)[0] < 70 or any(math.hypot(x - sx, y - sy) < 220 for sx, sy in spots):
            continue
        spots.append((x, y))
    for x, y in spots:
        best = min((poly_dist(x, y, r) for r in roads), key=lambda t: t[0])
        qx, qy = best[1]
        add("ground", f'<line x1="{f(x)}" y1="{f(y)}" x2="{f(qx)}" y2="{f(qy)}" stroke="{C["terra"]}" stroke-width="3.2"/>')
        add("ground", f'<rect x="{f(x - 34)}" y="{f(y - 26)}" width="68" height="52" fill="#8da45f" stroke="#6b5a42" stroke-width="0.8" stroke-dasharray="3 2"/>')
        add("bld", f'<rect x="{f(x - 14)}" y="{f(y - 12)}" width="12" height="8" fill="#000" opacity="0.28"/><rect x="{f(x - 16)}" y="{f(y - 14)}" width="12" height="8" fill="#c98c6f" stroke="#6e655a" stroke-width="0.5"/>')
        add("bld", f'<rect x="{f(x + 6)}" y="{f(y - 14)}" width="14" height="9" fill="#d6d0c3" stroke="#6e655a" stroke-width="0.5"/>')
        if rnd.random() < 0.5:
            add("water", f'<ellipse cx="{f(x + 16)}" cy="{f(y + 12)}" rx="10" ry="6" fill="{C["water"]}"/>')
        for _ in range(7):
            add("tree", f'<circle cx="{f(x + rnd.uniform(-30, 30))}" cy="{f(y + rnd.uniform(-22, 22))}" r="{f(rnd.uniform(2.5, 4.5))}" fill="#3f7a45"/>')
    # silos e galpoes rurais junto a rodovia
    for sx, sy in ((1500, 898), (330, 1040)):
        for k in range(4):
            add("bld", f'<circle cx="{sx + k * 17}" cy="{sy}" r="7.5" fill="#dfe3e6" stroke="#666" stroke-width="0.6"/>')
        add("bld", f'<rect x="{sx - 8}" y="{sy + 14}" width="60" height="24" fill="#d8d5c8" stroke="#6e655a" stroke-width="0.5"/>')
    for k in range(6):
        x, y = 1040 + k * 78, 905 + math.sin(k) * 4
        add("bld", f'<rect x="{f(x + 3)}" y="{f(y + 3)}" width="62" height="28" fill="#000" opacity="0.28"/><rect x="{f(x)}" y="{f(y)}" width="62" height="28" fill="{rnd.choice(("#d9d6cb", "#e4e2da", "#c6cac9"))}" stroke="#6e655a" stroke-width="0.6"/>')


# ------------------------------------------------------------ estradas e rotulos
def draw_roads():
    add("road", f'<path d="{path_d(FERROVIA)}" fill="none" stroke="#6b6560" stroke-width="7"/>')
    add("road", f'<path d="{path_d(FERROVIA)}" fill="none" stroke="#d9d4c8" stroke-width="3" stroke-dasharray="2 6"/>')
    for name, pts, w in ARTS:
        add("road", f'<path d="{path_d(pts)}" fill="none" stroke="#3f434a" stroke-width="{w + 3}" stroke-linejoin="round" stroke-linecap="butt"/>')
    for name, pts, w in ARTS:
        add("road", f'<path d="{path_d(pts)}" fill="none" stroke="{C["road_in"]}" stroke-width="{w}" stroke-linejoin="round"/>')
        if w >= 18 and name not in ("Rodovia", "Anel Viario"):
            add("road", f'<path d="{path_d(pts)}" fill="none" stroke="#7fae68" stroke-width="3.4"/>')
        if name == "Rodovia":
            add("road", f'<path d="{path_d(pts)}" fill="none" stroke="#e6c04a" stroke-width="1.6" stroke-dasharray="10 8"/>')
    for pts_name in ("Av. Principal", "Av. Central", "Av. Diagonal", "Rodovia"):
        pts = next(p for n, p, w in ARTS if n == pts_name)
        i = len(pts) // 3 if pts_name != "Av. Central" else 1
        a, b = pts[i], pts[i + 1]
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        if ang > 90 or ang < -90:
            ang += 180
        add("label", f'<text x="{f((a[0] + b[0]) / 2)}" y="{f((a[1] + b[1]) / 2 - 18)}" class="lbl2" text-anchor="middle" transform="rotate({f(ang)} {f((a[0] + b[0]) / 2)} {f((a[1] + b[1]) / 2 - 18)})">{pts_name}</text>')
    for pts in (RIVER,):
        add("water", f'<path d="{path_d(pts)}" fill="none" stroke="{C["water_dk"]}" stroke-width="14" stroke-linejoin="round"/>')
        add("water", f'<path d="{path_d(pts)}" fill="none" stroke="{C["water"]}" stroke-width="10" stroke-linejoin="round"/>')
    add("label", f'<text x="1180" y="88" class="lbl2" text-anchor="middle">Corrego</text>')


def draw_trees_on_arts():
    for name, pts, w in URBAN_ARTS:
        if name in ("Anel Viario",) and False:
            continue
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
                if ell(x, y, CX, CY, URX * 1.02, URY * 1.02) < 1:
                    for s in (-1, 1):
                        tx, ty = x - uy * s * (w / 2 + 4), y + ux * s * (w / 2 + 4)
                        if district(tx, ty) is not None or True:
                            add("tree", f'<circle cx="{f(tx)}" cy="{f(ty)}" r="3.4" fill="#4a8a4c" stroke="#2f5d34" stroke-width="0.4"/>')
                t += 15
            acc = (acc + L2) % 15


def ui(blocks, counts):
    x0, y0 = 22, 22
    add("ui", f'<rect x="{x0}" y="{y0}" width="330" height="60" fill="#10151c" opacity="0.88" rx="4"/>')
    add("ui", f'<text x="{x0 + 12}" y="{y0 + 24}" class="title">CITY HELL: Cidade X (esboco 2D v1)</text>')
    add("ui", f'<text x="{x0 + 12}" y="{y0 + 44}" class="sub">1800 x 1100 m | 1 px = 1 m | predios ate 30 m (8 andares)</text>')
    items = [("#8f98a8", "Centro (4 a 8 andares)"), ("#d9c2a0", "Bairro de classe media (1 a 3)"), ("#d9aa8c", "Periferia (1 a 2, lotes pequenos)"),
             ("#b9cf8e", "Condominio fechado"), ("#b7aea0", "Conjunto habitacional (5)"), ("#c6cac9", "Distrito industrial e galpoes"),
             ("#a7c07d", "Campus universitario"), (C["public"], "Predios publicos (faixa azul)"), (C["park"], "Parque e pracas"),
             (C["forest"], "Mata e fundo de vale"), ("#9ab85f", "Lavouras e chacaras"), (C["water"], "Agua"), (C["terra"], "Estrada de terra")]
    lx, ly = 22, H - 22 - 18 * len(items) - 14
    add("ui", f'<rect x="{lx}" y="{ly}" width="232" height="{18 * len(items) + 12}" fill="#10151c" opacity="0.88" rx="4"/>')
    for i, (col, txt) in enumerate(items):
        add("ui", f'<rect x="{lx + 10}" y="{ly + 10 + i * 18}" width="14" height="11" fill="{col}" stroke="#fff" stroke-width="0.5"/>'
                  f'<text x="{lx + 32}" y="{ly + 19 + i * 18}" class="leg">{txt}</text>')
    bx, by = W - 250, H - 60
    add("ui", f'<rect x="{bx - 12}" y="{by - 26}" width="240" height="56" fill="#10151c" opacity="0.88" rx="4"/>')
    add("ui", f'<rect x="{bx}" y="{by}" width="200" height="4" fill="#fff"/><rect x="{bx}" y="{by}" width="100" height="4" fill="#222"/>')
    add("ui", f'<text x="{bx}" y="{by - 8}" class="leg">0           100           200 m</text>')
    add("ui", f'<g transform="translate({W - 60},{110})"><circle r="22" fill="#10151c" opacity="0.88"/><path d="M0,-17 L6,6 L0,2 L-6,6 Z" fill="#fff"/><text y="-22" class="leg" text-anchor="middle">N</text></g>')


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    build_forest()
    add("water", f'<g/>')
    draw_rural([])
    draw_farms()
    blocks = make_blocks()
    # lagos nas matas
    for cx, cy, rx, ry, rt in ((1650, 360, 66, 28, -18), (1560, 300, 36, 15, 10), (1705, 455, 48, 20, -8), (1590, 480, 30, 13, 20)):
        add("water", f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="#5f9a54" stroke="#cfe0b8" stroke-width="2" transform="rotate({rt} {cx} {cy})"/>')
    # blocos institucionais
    used = set()
    for kind, label, tx, ty in INST:
        cand = [b for b in blocks if b["d"] in ("centro", "medio", "peri") and id(b) not in used]
        if not cand:
            break
        b = min(cand, key=lambda q: math.hypot(q["cx"] - tx, q["cy"] - ty))
        used.add(id(b))
        b["kind"] = (kind, label)
    counts = {}
    for b in blocks:
        counts[b["d"]] = counts.get(b["d"], 0) + 1
        g = f'<g transform="translate({f(b["cx"])},{f(b["cy"])}) rotate({b["a"]})">'
        base = C["walk"] if b["d"] not in ("ind",) else C["walk"]
        add("under", f'{g}<rect x="{f(-b["bw"] / 2 - 5)}" y="{f(-b["bh"] / 2 - 5)}" width="{f(b["bw"] + 10)}" height="{f(b["bh"] + 10)}" fill="{C["asphalt"]}"/></g>')
        add("blocks", f'{g}<rect x="{f(-b["bw"] / 2)}" y="{f(-b["bh"] / 2)}" width="{f(b["bw"])}" height="{f(b["bh"])}" fill="{base}" stroke="#a69d89" stroke-width="0.6"/></g>')
        if b["kind"]:
            gen_inst(b, *b["kind"])
            parts = b["parts"]
        elif b["d"] in ("centro", "medio", "peri"):
            if b["d"] != "centro" and rnd.random() < 0.04:
                b["kind"] = ("praca", "")
                gen_inst(b, "praca", "")
                parts = b["parts"]
            elif b["d"] == "peri" and rnd.random() < 0.035:
                parts = [f'<rect x="{f(-b["bw"] / 2 + 2)}" y="{f(-b["bh"] / 2 + 2)}" width="{f(b["bw"] - 4)}" height="{f(b["bh"] - 4)}" fill="#8fb872"/>',
                         f'<rect x="{f(-b["bw"] / 2 + 10)}" y="{f(-b["bh"] / 2 + 8)}" width="{f(b["bw"] - 20)}" height="{f(b["bh"] - 16)}" fill="none" stroke="#fff" stroke-width="0.8"/>']
            else:
                parts = gen_lots(b)
        elif b["d"] == "cohab":
            parts = gen_cohab(b)
        elif b["d"] == "campus":
            parts = gen_campus(b)
        else:
            parts = gen_ind(b)
        add("bld", g + "".join(parts) + "</g>")
    add("label", f'<text x="{CAMPUS[0]}" y="{CAMPUS[1] + 4}" class="lbl" text-anchor="middle">Universidade</text>')
    add("label", f'<text x="{COHAB[0]}" y="{COHAB[1] + 4}" class="lbl" text-anchor="middle">Conj. habitacional</text>')
    add("label", f'<text x="470" y="946" class="lbl" text-anchor="middle">Distrito industrial</text>')
    add("label", f'<text x="{CX}" y="{CY - 175}" class="lbl" text-anchor="middle">Centro</text>')
    add("label", f'<text x="330" y="520" class="lbl" text-anchor="middle">Periferia oeste</text>')
    add("label", f'<text x="1640" y="250" class="lbl3" text-anchor="middle">Mata e lagos</text>')
    add("label", f'<text x="640" y="1050" class="lbl3" text-anchor="middle">Lavouras</text>')
    draw_condo()
    draw_park()
    draw_roads()
    draw_trees_on_arts()
    ui(blocks, counts)
    defs = "".join(
        f'<pattern id="st{k}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(22)">'
        f'<rect width="6" height="6" fill="{a}"/><line x1="0" y1="0" x2="0" y2="6" stroke="{b}" stroke-width="2.2"/></pattern>'
        for k, (a, b) in enumerate(FIELD_STRIPES))
    style = ("<style>.lbl{font:bold 9px 'Liberation Sans',sans-serif;fill:#10151c;paint-order:stroke;stroke:#fff;stroke-width:2.6px;stroke-linejoin:round}"
             ".lbl2{font:bold 10px 'Liberation Sans',sans-serif;fill:#fff;paint-order:stroke;stroke:#2b2f36;stroke-width:2.4px}"
             ".lbl3{font:bold 13px 'Liberation Sans',sans-serif;fill:#e9f3df;paint-order:stroke;stroke:#183a1d;stroke-width:3px}"
             ".title{font:bold 15px 'Liberation Sans',sans-serif;fill:#fff}.sub{font:11px 'Liberation Sans',sans-serif;fill:#cfd6df}"
             ".leg{font:10px 'Liberation Sans',sans-serif;fill:#e6ebf2}</style>")
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', f"<defs>{defs}</defs>", style,
           f'<rect width="{W}" height="{H}" fill="{C["grass"]}"/>']
    # fundo da mancha urbana (ruas) sob os quarteiroes
    for k in ("fields",):
        svg += L[k]
    # redesenha o asfalto por cima dos campos (a mancha urbana nao tem lavoura, entao basta o fundo acima)
    svg.insert(4, "")
    for k in ("forest", "forest_hi", "under", "ground", "water", "blocks", "bld", "road", "tree", "label", "ui"):
        svg += L[k]
    svg.append("</svg>")
    svg_path = OUT_DIR / "esboco_cidade_v1.svg"
    svg_path.write_text("\n".join(svg), encoding="utf-8")
    png_path = OUT_DIR / "esboco_cidade_v1.png"
    subprocess.run(["rsvg-convert", "-w", "3000", "-o", str(png_path), str(svg_path)], check=True)
    print("quarteiroes por distrito:", counts)
    print("SVG", svg_path, svg_path.stat().st_size // 1024, "KB | PNG", png_path)
    print("DONE")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Gera o layout jogavel do Northtown (mapa de 2 km) com os predios e quarteiroes do tamanho de hoje.

Uso: python3 tools/maps/build_northtown.py
Entrada: assets/data/northtown_coast.json (feito por tools/maps/northtown_coast.py)
Saidas:  assets/data/northtown_map.json  e  docs/maps/northtown_jogo.svg/.png (previa)

Coordenadas do JSON: metros, origem na Praca Central, x para leste, z para o sul. Rotacao em radianos (eixo Y do Godot).
A frente dos modelos e +Z. Quarteiroes alinhados aos eixos do mapa (o desenho do conceito e alinhado).
"""
import json
import math
import random
import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "assets" / "models"
COAST = ROOT / "assets" / "data" / "northtown_coast.json"
OUT_JSON = ROOT / "assets" / "data" / "northtown_map.json"
SVG = ROOT / "docs" / "maps" / "northtown_jogo.svg"
rnd = random.Random(11)

# referencial do contorno (canto noroeste do mapa) -> praca central
PLAZA_M = (807.0, 1024.0)
BW, BH, ST = 62.0, 34.0, 12.0      # quarteirao de hoje e rua
PX, PZ = BW + ST, BH + ST          # passo da grade: 74 x 46
COAST_MARGIN = 16.0                # faixa de chao livre entre o ultimo predio e a agua


def W(p):
    """metros do contorno -> metros do jogo"""
    return (p[0] - PLAZA_M[0], p[1] - PLAZA_M[1])


# ------------------------------------------------------------ modelos
def glb_bounds(path):
    d = path.read_bytes()
    ln = struct.unpack("<I", d[12:16])[0]
    j = json.loads(d[20:20 + ln])
    mn, mx = [1e9] * 3, [-1e9] * 3

    def walk(ni, off, sc):
        n = j["nodes"][ni]
        t, s = n.get("translation", [0, 0, 0]), n.get("scale", [1, 1, 1])
        o = [off[i] + t[i] * sc[i] for i in range(3)]
        s2 = [sc[i] * s[i] for i in range(3)]
        if "mesh" in n:
            for p in j["meshes"][n["mesh"]]["primitives"]:
                a = j["accessors"][p["attributes"]["POSITION"]]
                for i in range(3):
                    mn[i] = min(mn[i], o[i] + a["min"][i] * s2[i])
                    mx[i] = max(mx[i], o[i] + a["max"][i] * s2[i])
        for c in n.get("children", []):
            walk(c, o, s2)

    for r in j["scenes"][0]["nodes"]:
        walk(r, [0, 0, 0], [1, 1, 1])
    return mn, mx


MODEL_DB = {}
FOLDERS = {"res_": "catalog_residential"}


def folder_of(name):
    if name.startswith("res_"):
        return "catalog_residential"
    if name in ("mini_mercado", "farmacia_central"):
        return "northtown"
    return "catalog_commercial"


def model(name):
    if name in MODEL_DB:
        return name
    folder = folder_of(name)
    p = MODELS / folder / f"{name}.glb"
    mn, mx = glb_bounds(p)
    lod = MODELS / folder / f"{name}_lod1.glb"
    MODEL_DB[name] = {
        "path": f"res://assets/models/{folder}/{name}.glb",
        "lod1": f"res://assets/models/{folder}/{name}_lod1.glb" if lod.exists() else "",
        "size": [round(mx[0] - mn[0], 2), round(mx[1], 2), round(mx[2] - mn[2], 2)],
        "off": [round((mx[0] + mn[0]) / 2, 2), round((mx[2] + mn[2]) / 2, 2)],
    }
    return name


CENTRO_NEAR = [("res_apto_torre_8", 34), ("res_apto_6_sacadas", 26), ("res_apto_4_pilotis", 10), ("loja_rua_8m_marquise", 10),
               ("loja_sobrado_comercial_7x8", 8), ("agencia_banco_10x9", 6), ("galeria_tres_lojas_20x10", 6)]
CENTRO_MID = [("res_apto_6_sacadas", 22), ("res_apto_4_pilotis", 20), ("res_apto_torre_8", 10), ("res_apto_3_escada_externa", 10),
              ("loja_rua_8m_marquise", 12), ("loja_sobrado_comercial_7x8", 10), ("galeria_tres_lojas_20x10", 6), ("restaurante_pergolado_12x10", 5),
              ("farmacia_balcao_6x8", 5)]
CENTRO_FAR = [("res_apto_4_pilotis", 20), ("res_apto_3_escada_externa", 16), ("res_apto_6_sacadas", 10), ("loja_sobrado_comercial_7x8", 14),
              ("loja_rua_8m_marquise", 12), ("res_sobrado_estreito_platibanda", 10), ("loja_galpao_baixo_10x12", 6), ("mercado_pequeno_12x10", 6),
              ("oficina_duas_portas_10x9", 6)]
MEDIO = [("res_casa_simples_empena", 12), ("res_casa_l_quatro_aguas", 10), ("res_sobrado_empena_sacada", 12), ("res_sobrado_quatro_aguas_corrida", 10),
         ("res_sobrado_estreito_platibanda", 6), ("res_sobrado_escada_externa", 8), ("res_geminada_par", 8), ("res_geminada_sobrados_par", 6),
         ("res_casa_carport", 6), ("res_casa_esquina_muro_alto", 5), ("res_casa_laje_ferragem", 5), ("res_vila_corredor", 3),
         ("res_apto_3_escada_externa", 4), ("loja_sobrado_comercial_7x8", 4), ("loja_rua_4m", 3), ("mercado_pequeno_12x10", 2)]
PERI = [("res_periferia_tijolo_laje", 16), ("res_casa_simples_empena", 14), ("res_casa_tabua_zinco", 12), ("res_casa_madeira_palafita", 8),
        ("res_casa_edicula_zinco", 6), ("res_casa_laje_ferragem", 10), ("res_geminada_fileira4", 8), ("res_kitnets_fileira", 6),
        ("res_vila_corredor", 6), ("res_casa_estreita_quintal", 4), ("res_casa_abandonada", 3), ("res_cortico_patio", 3), ("loja_rua_4m", 2)]


def pick(table, depth_max, width_max):
    ok = []
    for name, w in table:
        mid = model(name)
        sx, _, sz = MODEL_DB[mid]["size"]
        if sz <= depth_max and sx <= width_max:
            ok.append((mid, w))
    if not ok:
        return None
    tot = sum(w for _, w in ok)
    r = rnd.uniform(0, tot)
    for mid, w in ok:
        r -= w
        if r <= 0:
            return mid
    return ok[-1][0]


# ------------------------------------------------------------ geometria
def pip(x, z, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, z1 = poly[i]
        x2, z2 = poly[(i + 1) % n]
        if (z1 > z) != (z2 > z) and x < (x2 - x1) * (z - z1) / (z2 - z1) + x1:
            inside = not inside
    return inside


def seg_dist(px, pz, a, b):
    dx, dz = b[0] - a[0], b[1] - a[1]
    l2 = dx * dx + dz * dz
    t = 0 if l2 == 0 else max(0, min(1, ((px - a[0]) * dx + (pz - a[1]) * dz) / l2))
    return math.hypot(px - a[0] - t * dx, pz - a[1] - t * dz)


def poly_dist(px, pz, poly):
    return min(seg_dist(px, pz, poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly)))


class Island:
    def __init__(self, name, poly):
        self.name, self.poly = name, poly
        xs, zs = [p[0] for p in poly], [p[1] for p in poly]
        self.bb = (min(xs), min(zs), max(xs), max(zs))

    def inside(self, x, z, margin=0.0):
        b = self.bb
        if not (b[0] - 1 <= x <= b[2] + 1 and b[1] - 1 <= z <= b[3] + 1):
            return False
        if not pip(x, z, self.poly):
            return False
        return margin <= 0 or poly_dist(x, z, self.poly) >= margin


def rect_has(r, x, z, pad=0.0):
    return abs(x - r["x"]) <= r["w"] / 2 + pad and abs(z - r["z"]) <= r["d"] / 2 + pad


def along(p, q, t):
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)


# ------------------------------------------------------------ lotes
def add_lot(lots, bx, bz, mid, lx, ly, row, slot=None):
    wx, wz = bx + lx, bz + ly
    lot = {"m": mid, "x": round(wx, 2), "z": round(wz, 2), "ry": round(0.0 if row > 0 else math.pi, 4)}
    if slot:
        lot["slot"] = slot
    lots.append(lot)


def fill_rows(b, lots, table_fn, gap, setback, first=None):
    bw, bh = b["bw"], b["bh"]
    depth = bh / 2 - 1.5
    for row in (-1, 1):
        x = -bw / 2 + 1.0
        guard = 0
        forced = first if row == 1 else None
        while x < bw / 2 - 5 and guard < 30:
            guard += 1
            sf = setback()
            if forced:
                mid, forced = forced, None
                sx, _, sz = MODEL_DB[mid]["size"]
                if sz > depth - sf or sx > bw / 2 - 1.0 - x:
                    mid = None
            else:
                mid = pick(table_fn(b["dist"]), depth - sf, bw / 2 - 1.0 - x)
            if mid is None:
                x += 4
                continue
            sx, _, sz = MODEL_DB[mid]["size"]
            add_lot(lots, b["x"], b["z"], mid, x + sx / 2, row * (bh / 2 - 1.0 - sf - sz / 2), row)
            x += sx + gap


def centro_table(dist):
    return CENTRO_NEAR if dist < 150 else CENTRO_MID if dist < 280 else CENTRO_FAR


def layout_ind(b, lots):
    t = rnd.choice(("a", "b", "c"))
    bw = b["bw"]
    if t == "a":
        spots = [("armazem_grande_60x30", -bw / 2 + 36, -12), ("armazem_pequeno_18x12", 34, -20), ("armazem_pequeno_18x12", 34, 4),
                 ("armazem_pequeno_18x12", 34, 22)]
    elif t == "b":
        spots = [("armazem_distribuicao_40x24", -27, -16), ("armazem_distribuicao_40x24", 24, -16), ("armazem_pequeno_18x12", -30, 20),
                 ("armazem_pequeno_18x12", 0, 20), ("armazem_pequeno_18x12", 30, 20)]
    else:
        spots = [("armazem_grande_60x30", 8, -12), ("armazem_pequeno_18x12", -36, -18), ("armazem_pequeno_18x12", -36, 8),
                 ("armazem_distribuicao_40x24", -20, 22)]
    for name, lx, ly in spots:
        mid = model(name)
        sx, _, sz = MODEL_DB[mid]["size"]
        if abs(lx) + sx / 2 > bw / 2 or abs(ly) + sz / 2 > b["bh"] / 2:
            continue
        add_lot(lots, b["x"], b["z"], mid, lx, ly, 1)


# slot -> (modelo, placeholder?)
INST_MODEL = {
    "prefeitura": ("prefeitura_18x12", False), "forum": ("prefeitura_18x12", True), "biblioteca": ("centro_pesquisa_cupula_12x12", True),
    "mercado": ("mercado_grande_30x24", False), "delegacia": ("posto_saude_10x8", True), "correios": ("agencia_banco_10x9", True),
    "hospital": ("universidade_campus_40x20", True), "pronto": ("posto_saude_10x8", True), "bombeiros": ("bombeiros_quartel_16x12", False),
    "escola": ("escola_linear_36x10", False), "creche": ("escola_u_30x24", True), "ubs": ("posto_saude_10x8", False),
    "rodoviaria": ("shopping_dois_blocos", True),
}
# onde cada predio publico procura o quarteirao (metros do jogo, relativos a praca)
INST_TARGET = {
    "prefeitura": (-80, -50), "forum": (80, -50), "biblioteca": (-150, 0), "mercado": (150, 50), "delegacia": (0, 100),
    "correios": (-80, 50), "hospital": (-330, 190), "pronto": (330, 190), "bombeiros": (-220, -150), "escola": (-420, 180),
    "creche": (-420, -100), "ubs": (-250, 350), "rodoviaria": (260, -80),
}


def layout_inst(b, lots, kind):
    name, ph = INST_MODEL[kind]
    mid = model(name)
    sx, _, sz = MODEL_DB[mid]["size"]
    if sx > b["bw"] - 4 or sz > b["bh"] - 4:
        return False
    add_lot(lots, b["x"], b["z"], mid, 0, 0, 1, slot=("placeholder:" if ph else "") + kind)
    return True


# ------------------------------------------------------------ mapa
def main():
    coast = json.loads(COAST.read_text())
    isl = {}
    for i, il in enumerate(coast["ilhas"]):
        # ordem do arquivo: maior area primeiro: Central, Oeste (sul), Leste
        cx = il["centro"]
        name = "Central" if i == 0 else ("Oeste" if cx[1] > 1400 else "Leste")
        isl[name] = Island(name, [W(p) for p in il["poly"]])
    central, west, east = isl["Central"], isl["Oeste"], isl["Leste"]
    land = list(isl.values())

    def on_land(x, z, margin=0.0):
        return any(i.inside(x, z, margin) for i in land)

    # elementos grandes da Ilha Central (metros do contorno, medidos no conceito)
    stadium = {"x": W((800, 510))[0], "z": W((800, 510))[1], "w": 218, "d": 218}
    parking = {"x": W((1063, 597))[0], "z": W((1063, 597))[1], "w": 160, "d": 124}
    community = {"x": W((801, 85))[0], "z": W((801, 85))[1], "w": 209, "d": 133, "zone": "Comunidade do Estadio"}
    strip = {"x": W((359, 82))[0], "z": W((359, 82))[1], "w": 304, "d": 133, "zone": "Vila do Norte"}
    west_district = {"x": W((287, 802))[0], "z": W((287, 802))[1], "w": 555, "d": 750}
    hw0, hw1, hw2 = W((10, 226)), W((1164, 247)), W((1358, 275))
    highway = {"name": "Rodovia Interestadual", "kind": "hwy", "w": 16, "pts": [hw0, hw1]}

    def hw_z(x):
        t = (x - hw0[0]) / (hw1[0] - hw0[0])
        return hw0[1] + (hw1[1] - hw0[1]) * max(0, min(1, t))

    # ---- quarteiroes residenciais/comerciais na grade 74 x 46 alinhada aos eixos
    blocks, cells = [], {}
    for i in range(-30, 30):
        for j in range(-30, 30):
            x, z = i * PX, j * PZ
            if not (-820 < x < 560 and -1030 < z < 960):
                continue
            if math.hypot(x, z) < 62:
                continue
            corners = [(x + sx * BW / 2, z + sz * BH / 2) for sx in (-1, 1) for sz in (-1, 1)]
            if not all(central.inside(cx_, cz_, COAST_MARGIN) for cx_, cz_ in corners):
                continue
            if abs(x - stadium["x"]) < 109 + 8 + BW / 2 and abs(z - stadium["z"]) < 109 + 8 + BH / 2:
                continue
            if abs(x - parking["x"]) < 80 + 8 + BW / 2 and abs(z - parking["z"]) < 62 + 8 + BH / 2:
                continue
            north = z < hw_z(x) - 20
            if abs(z - hw_z(x)) < 16 + BH / 2 + 6:
                continue
            zone = None
            if north:
                for r in (community, strip):
                    if abs(x - r["x"]) <= r["w"] / 2 + 8 and abs(z - r["z"]) <= r["d"] / 2 + 8:
                        zone = r["zone"]
                if zone is None:
                    continue
                cls = "peri"
            else:
                d = math.hypot(x, z)
                inw = abs(x - west_district["x"]) <= west_district["w"] / 2 and abs(z - west_district["z"]) <= west_district["d"] / 2
                if d < 250:
                    cls, zone = "centro", "Centro"
                elif inw:
                    cls, zone = ("medio", "Bairro Oeste") if d < 520 else ("peri", "Bairro Oeste")
                elif d < 480:
                    cls, zone = "medio", "Bairro Central"
                else:
                    cls, zone = "peri", "Bairro Leste"
            b = {"x": x, "z": z, "bw": BW, "bh": BH, "d": cls, "zone": zone, "kind": "", "dist": math.hypot(x, z), "ij": (i, j)}
            blocks.append(b)
            cells[(i, j)] = b
    # ---- predios publicos: o quarteirao livre mais perto do alvo
    used = set()
    for kind, (tx, tz) in INST_TARGET.items():
        cand = [b for b in blocks if id(b) not in used and b["d"] in ("centro", "medio", "peri")]
        if not cand:
            continue
        b = min(cand, key=lambda q: math.hypot(q["x"] - tx, q["z"] - tz))
        used.add(id(b))
        b["kind"] = kind
    # lojas do BigBig: uma por quarteirao proximo do centro
    shop_blocks = [b for b in sorted(blocks, key=lambda q: q["dist"]) if b["d"] in ("centro", "medio") and not b["kind"]]
    shop_first = {}
    for idx, b in enumerate(shop_blocks[2:40:6]):
        shop_first[id(b)] = model("mini_mercado" if idx % 2 == 0 else "farmacia_central")
    lots = []
    for b in blocks:
        n0 = len(lots)
        if b["kind"]:
            if not layout_inst(b, lots, b["kind"]):
                fill_rows(b, lots, lambda d: MEDIO, 1.5, lambda: rnd.uniform(2, 4))
        elif b["d"] == "centro":
            fill_rows(b, lots, centro_table, 0.8, lambda: rnd.uniform(0.0, 0.6), shop_first.get(id(b)))
        elif b["d"] == "medio":
            if rnd.random() < 0.05 and id(b) not in shop_first:
                b["kind"] = "praca"
            else:
                fill_rows(b, lots, lambda d: MEDIO, 1.6, lambda: rnd.uniform(2.0, 4.0), shop_first.get(id(b)))
        else:
            if rnd.random() < 0.035:
                b["kind"] = "praca"
            else:
                fill_rows(b, lots, lambda d: PERI, 1.2, lambda: rnd.uniform(0.5, 2.0))
        b["n"] = len(lots) - n0

    # ---- Ilha Leste: quarteiroes industriais e docas (grade maior)
    IW, IH, IS = 96.0, 60.0, 14.0
    ind_blocks = []
    for i in range(-3, 40):
        for j in range(-40, 40):
            x, z = 560 + i * (IW + IS) + 20, j * (IH + IS)
            corners = [(x + sx * IW / 2, z + sz * IH / 2) for sx in (-1, 1) for sz in (-1, 1)]
            if not all(east.inside(cx_, cz_, 16) for cx_, cz_ in corners):
                continue
            if x < 560 or z < -560 or (x > 880 and z < -300):
                continue
            ind_blocks.append({"x": x, "z": z, "bw": IW, "bh": IH, "d": "ind", "zone": "Polo Industrial", "kind": "", "dist": 0})
    # faixa do cais ao sul: docas
    for b in ind_blocks:
        if b["z"] > 120:
            b["zone"] = "Docas"
        n0 = len(lots)
        layout_ind(b, lots)
        b["n"] = len(lots) - n0
    blocks += ind_blocks

    # ---- ruas: lados de cada quarteirao, unidos em linhas retas
    segs = set()
    for b in blocks:
        hw_, hh_ = (b["bw"] + (ST if b["d"] != "ind" else IS)) / 2, (b["bh"] + (ST if b["d"] != "ind" else IS)) / 2
        x0, x1, z0, z1 = b["x"] - hw_, b["x"] + hw_, b["z"] - hh_, b["z"] + hh_
        segs.add(("h", round(z0, 1), round(x0, 1), round(x1, 1)))
        segs.add(("h", round(z1, 1), round(x0, 1), round(x1, 1)))
        segs.add(("v", round(x0, 1), round(z0, 1), round(z1, 1)))
        segs.add(("v", round(x1, 1), round(z0, 1), round(z1, 1)))
    roads = []
    for kind in ("h", "v"):
        lines = {}
        for k, c, a, bb in segs:
            if k == kind:
                lines.setdefault(c, []).append((a, bb))
        for c, lst in lines.items():
            lst.sort()
            cur = list(lst[0])
            for a, bb in lst[1:]:
                if a <= cur[1] + 0.2:
                    cur[1] = max(cur[1], bb)
                else:
                    roads.append(((cur[0], c), (cur[1], c)) if kind == "h" else ((c, cur[0]), (c, cur[1])))
                    cur = [a, bb]
            roads.append(((cur[0], c), (cur[1], c)) if kind == "h" else ((c, cur[0]), (c, cur[1])))
    # ruas fora da terra (sobra de cantos) saem
    kept = []
    for a, bb in roads:
        mid = along(a, bb, 0.5)
        if on_land(*a, 6) and on_land(*bb, 6) and on_land(*mid, 6):
            kept.append((a, bb))
    road_out = [{"name": "Rua", "kind": "st", "w": ST, "pts": [[round(a[0], 1), round(a[1], 1)], [round(bb[0], 1), round(bb[1], 1)]]} for a, bb in kept]

    # nos de rua (cruzamentos) para ligar rodovia e pontes
    nodes = set()
    for a, bb in kept:
        nodes.add((round(a[0], 1), round(a[1], 1)))
        nodes.add((round(bb[0], 1), round(bb[1], 1)))
    nodes = sorted(nodes)

    def nearest_node(p, maxd=260):
        best = min(nodes, key=lambda n: math.hypot(n[0] - p[0], n[1] - p[1]))
        return best if math.hypot(best[0] - p[0], best[1] - p[1]) <= maxd else None

    # ligacoes da rodovia: a cada ~300 m, desce ate o cruzamento mais proximo ao sul
    link_roads = []
    for x in range(-700, 330, 300):
        p = (x, hw_z(x))
        cand = [n for n in nodes if n[1] > p[1] and abs(n[0] - p[0]) < 200]
        if not cand:
            continue
        n = min(cand, key=lambda q: math.hypot(q[0] - p[0], q[1] - p[1]))
        link_roads.append({"name": "Acesso a Rodovia", "kind": "st", "w": ST,
                           "pts": [[round(p[0], 1), round(p[1], 1)], [round(n[0], 1), round(n[1], 1)]]})

    # ---- pontes: o vao e a parte da linha sobre a agua; o tabuleiro entra 18 m nas duas margens
    def bridge(name, a, b, w, kind="bridge"):
        a, b = W(a), W(b)
        n = 400
        pts = [along(a, b, k / n) for k in range(n + 1)]
        mids = [k for k in range(n // 4, 3 * n // 4) if not on_land(*pts[k])]
        if not mids:
            return None
        lo, hi = mids[0], mids[-1]
        while lo > 0 and not on_land(*pts[lo]):
            lo -= 1
        while hi < n and not on_land(*pts[hi]):
            hi += 1
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        pad = 18 / L * n
        p0, p1 = pts[max(0, int(lo - pad))], pts[min(n, int(hi + pad))]
        span = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        return {"name": name, "kind": kind, "w": w, "pts": [[round(p0[0], 1), round(p0[1], 1)], [round(p1[0], 1), round(p1[1], 1)]], "len": round(span)}

    bridges = [bridge("Ponte da Rodovia", (1164, 247), (1358, 275), 16),
               bridge("Ponte Oeste", (807, 1320), (810, 1600), 14),
               bridge("Ponte Leste", (1176, 980), (1443, 957), 14)]
    bridges = [b for b in bridges if b]
    hw_end = bridges[0]["pts"][0] if bridges and bridges[0]["name"] == "Ponte da Rodovia" else hw1
    highway["pts"] = [[round(hw0[0], 1), round(hw0[1], 1)], [round(hw_end[0], 1), round(hw_end[1], 1)]]
    approach = []
    ind_nodes = [n for n in nodes if n[0] > 540]
    if ind_nodes and bridges and bridges[0]["name"] == "Ponte da Rodovia":
        e = bridges[0]["pts"][1]
        n = min(ind_nodes, key=lambda q: math.hypot(q[0] - e[0], q[1] - e[1]))
        approach.append({"name": "Rodovia Interestadual", "kind": "hwy", "w": 16, "pts": [list(e), [e[0], n[1]], [n[0], n[1]]]})
    for br in bridges:
        if br["kind"] == "bridge" and br["name"] != "Ponte da Rodovia":
            for p in br["pts"]:
                n = nearest_node(p)
                if n and math.hypot(n[0] - p[0], n[1] - p[1]) > 6:
                    approach.append({"name": "Acesso a Ponte", "kind": "st", "w": ST, "pts": [list(p), [n[0], n[1]]]})

    # ---- fecha o JSON
    zc = {}
    blocks_out = []
    for b in blocks:
        zc[b["zone"]] = zc.get(b["zone"], 0) + 1
        blocks_out.append({"x": round(b["x"], 1), "z": round(b["z"], 1), "ry": 0.0, "bw": b["bw"], "bh": b["bh"], "d": b["d"], "zone": b["zone"],
                           "kind": b["kind"], "n": b["n"]})
    data = {
        "meta": {"city": "Northtown", "size": [2000, 2000], "origin_map": [PLAZA_M[0], PLAZA_M[1]], "seed": 11,
                 "note": "gerado por tools/maps/build_northtown.py; nao editar a mao"},
        "models": MODEL_DB,
        "islands": [{"name": i.name, "poly": [[round(p[0], 1), round(p[1], 1)] for p in i.poly]} for i in land],
        "roads": [highway] + bridges + road_out + link_roads + approach,
        "blocks": blocks_out,
        "lots": lots,
        "plaza": {"x": 0, "z": 0, "r": 38},
        "stadium": stadium, "parking": parking,
        "areas": {"comunidade": community, "vila_norte": strip},
    }
    OUT_JSON.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    byk = {}
    for b in blocks_out:
        byk[b["d"]] = byk.get(b["d"], 0) + 1
    print("quarteiroes:", len(blocks_out), byk)
    print("por zona:", zc)
    print("lotes:", len(lots), "| modelos distintos:", len(MODEL_DB), "| ruas:", len(road_out), "| pontes:", [(b["name"], b.get("len")) for b in bridges])
    cen = sum(1 for b in blocks if b["ij"] is not None) if False else None
    print("JSON", OUT_JSON, OUT_JSON.stat().st_size // 1024, "KB")
    preview(data)


COL = {"centro": "#8f98a8", "medio": "#d9c2a0", "peri": "#d9aa8c", "ind": "#c6cac9"}


def preview(data):
    ox, oz = 1000, 1000   # origem do svg = canto do mapa
    px_, pz_ = PLAZA_M
    s = ['<svg xmlns="http://www.w3.org/2000/svg" width="2000" height="2000" viewBox="0 0 2000 2000">', '<rect width="2000" height="2000" fill="#2d5f8f"/>']

    def P(x, z):
        return f"{x + px_:.1f},{z + pz_:.1f}"

    for il in data["islands"]:
        s.append('<polygon points="' + " ".join(P(*p) for p in il["poly"]) + '" fill="#9fc07a" stroke="#d7cfa4" stroke-width="5"/>')
    for r in data["roads"]:
        col = "#3f434a" if r["kind"] != "bridge" else "#7a6a58"
        s.append('<polyline points="' + " ".join(P(*p) for p in r["pts"]) + f'" fill="none" stroke="{col}" stroke-width="{r["w"]}"/>')
    st, pk = data["stadium"], data["parking"]
    s.append(f'<rect x="{st["x"] + px_ - st["w"] / 2:.1f}" y="{st["z"] + pz_ - st["d"] / 2:.1f}" width="{st["w"]}" height="{st["d"]}" fill="#c64b4b"/>')
    s.append(f'<rect x="{pk["x"] + px_ - pk["w"] / 2:.1f}" y="{pk["z"] + pz_ - pk["d"] / 2:.1f}" width="{pk["w"]}" height="{pk["d"]}" fill="#555"/>')
    md = data["models"]
    for l in data["lots"]:
        sx, sy, sz = md[l["m"]]["size"]
        t = "#e0b48c" if l["m"].startswith("res_") else "#9fb4cf"
        if l.get("slot", "").startswith("placeholder"):
            t = "#e05050"
        if l["m"] in ("mini_mercado", "farmacia_central"):
            t = "#f0e040"
        s.append(f'<g transform="translate({l["x"] + px_:.1f},{l["z"] + pz_:.1f}) rotate({-math.degrees(l["ry"]):.1f})"><rect x="{-sx / 2:.1f}" y="{-sz / 2:.1f}" width="{sx}" height="{sz}" fill="{t}"/></g>')
    s.append('<circle cx="%.1f" cy="%.1f" r="38" fill="#e8d28a"/>' % (px_, pz_))
    s.append("</svg>")
    SVG.write_text("\n".join(s), encoding="utf-8")
    subprocess.run(["rsvg-convert", "-w", "2400", "-o", str(SVG.with_suffix(".png")), str(SVG)], check=True)


if __name__ == "__main__":
    main()

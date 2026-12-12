#!/usr/bin/env python3
"""Gera a Cidade X para o jogo: traçado do esboco v2 + modelos reais dos catalogos.

Uso: python3 tools/maps/build_cidade_x.py [--seed N]
Saidas:
  assets/data/cidade_x_map.json   dados lidos por scripts/worlds/cidade_x_world.gd
  docs/maps/cidade_x_jogo.svg/.png  previa do que foi exportado (cada predio e uma caixa colorida)

Coordenadas do JSON: metros do jogo, origem na Praca Central. x cresce para leste, z para o sul
(mesma orientacao do Godot com o norte no -z). Rotacao em radianos, eixo Y do Godot.
A frente dos modelos e +Z.
"""
import json
import math
import struct
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_city_sketch as v  # noqa: E402
import build_city_sketch_v2 as m  # noqa: E402
from build_city_sketch import rnd, rot  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "assets" / "models"
OUT_JSON = ROOT / "assets" / "data" / "cidade_x_map.json"
C0 = m.C0

# ------------------------------------------------------------ ajustes do traçado (centro mais denso, industria maior)
for i, z in enumerate(m.ZONES):
    if z[0] == "Distrito Industrial":
        m.ZONES[i] = (z[0], [(110, 715), (330, 668), (560, 636), (578, 772), (380, 792), (150, 835)], z[2], z[3], z[4], z[5], z[6])
    elif z[0] == "Polo Logistico":
        m.ZONES[i] = (z[0], [(40, 412), (250, 428), (250, 602), (50, 618)], z[2], z[3], z[4], z[5], z[6])
m.ZONE_POLY = {z[0]: m.TP(z[1]) for z in m.ZONES if z[1]}
RINGS = (60, 104, 148, 192, 236)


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


def model(name, folder):
    """Registra um modelo do catalogo e devolve o id."""
    key = name
    if key in MODEL_DB:
        return key
    p = MODELS / folder / f"{name}.glb"
    mn, mx = glb_bounds(p)
    lod = MODELS / folder / f"{name}_lod1.glb"
    MODEL_DB[key] = {
        "path": f"res://assets/models/{folder}/{name}.glb",
        "lod1": f"res://assets/models/{folder}/{name}_lod1.glb" if lod.exists() else "",
        "size": [round(mx[0] - mn[0], 2), round(mx[1], 2), round(mx[2] - mn[2], 2)],
        "off": [round((mx[0] + mn[0]) / 2, 2), round((mx[2] + mn[2]) / 2, 2)],
    }
    return key


def R(name):
    return model(name, "catalog_residential")


def K(name):
    return model(name, "catalog_commercial")


# ------------------------------------------------------------ lotes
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
        folder = "catalog_residential" if name.startswith("res_") else "catalog_commercial"
        mid = model(name, folder)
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


def to_world(b, lx, ly):
    gx, gy = rot(lx, ly, b["a"])
    return b["cx"] + gx - C0[0], b["cy"] + gy - C0[1]


def lot_blocked(b, lx, ly, sx, sz, ry_local):
    """Descarta lote se centro ou cantos caem em via, rio ou area verde."""
    c, s = math.cos(ry_local), math.sin(ry_local)
    for ox, oz in ((0, 0), (sx / 2, sz / 2), (-sx / 2, sz / 2), (sx / 2, -sz / 2), (-sx / 2, -sz / 2)):
        px, py = lx + ox * c - oz * s, ly + ox * s + oz * c
        gx, gy = rot(px, py, b["a"])
        gx, gy = gx + b["cx"], gy + b["cy"]
        if m.road_hit(gx, gy, 1.0) or m.green_zone(gx, gy):
            return True
    return False


def add_lot(lots, b, mid, lx, ly, row, slot=None):
    """lx, ly: centro do modelo no sistema local do quarteirao. row=+1 frente para +y, -1 para -y."""
    sx, sy, sz = MODEL_DB[mid]["size"]
    ry_local = 0.0 if row > 0 else math.pi
    if lot_blocked(b, lx, ly, sx, sz, 0.0):
        return False
    wx, wz = to_world(b, lx, ly)
    ry = -math.radians(b["a"]) + ry_local
    lot = {"m": mid, "x": round(wx, 2), "z": round(wz, 2), "ry": round(ry, 4)}
    if slot:
        lot["slot"] = slot
    lots.append(lot)
    return True


def fill_rows(b, lots, table_fn, gap, setback):
    bw, bh = b["bw"], b["bh"]
    depth = bh / 2 - 1.5
    for row in (-1, 1):
        x = -bw / 2 + 1.0
        guard = 0
        while x < bw / 2 - 5 and guard < 30:
            guard += 1
            dist = math.hypot(b["cx"] - C0[0], b["cy"] - C0[1])
            sf = setback()
            mid = pick(table_fn(dist), depth - sf, bw / 2 - 1.0 - x)
            if mid is None:
                x += 4
                continue
            sx, _, sz = MODEL_DB[mid]["size"]
            cx = x + sx / 2
            cy = row * (bh / 2 - 1.0 - sf - sz / 2)
            add_lot(lots, b, mid, cx, cy, row)
            x += sx + gap


def centro_table(dist):
    return CENTRO_NEAR if dist < 95 else CENTRO_MID if dist < 170 else CENTRO_FAR


def layout_ind(b, lots):
    t = rnd.choice(("a", "b", "c"))
    bw = b["bw"]
    if t == "a":
        spots = [("armazem_grande_60x30", -bw / 2 + 31, -9), ("armazem_pequeno_18x12", 30, -15), ("armazem_pequeno_18x12", 30, 8),
                 ("armazem_pequeno_18x12", 40, 21)]
    elif t == "b":
        spots = [("armazem_distribuicao_40x24", -27, -12), ("armazem_distribuicao_40x24", 24, -12), ("armazem_pequeno_18x12", -30, 17),
                 ("armazem_pequeno_18x12", 0, 17), ("armazem_pequeno_18x12", 30, 17)]
    else:
        spots = [("armazem_grande_60x30", 6, -9), ("armazem_pequeno_18x12", -36, -14), ("armazem_pequeno_18x12", -36, 8),
                 ("armazem_distribuicao_40x24", -22, 20)]
    for name, lx, ly in spots:
        mid = K(name)
        sx, _, sz = MODEL_DB[mid]["size"]
        if abs(lx) + sx / 2 > bw / 2 or abs(ly) + sz / 2 > b["bh"] / 2:
            continue
        add_lot(lots, b, mid, lx, ly, 1)


def layout_cohab(b, lots):
    spots = [("res_apto_cohab_bloco", -22, -13), ("res_apto_cohab_bloco", -22, 13), ("res_apto_cohab_bloco", 22, -13),
             ("res_apto_3_escada_externa", 28, 13)]
    for name, lx, ly in spots:
        add_lot(lots, b, R(name), lx, ly, 1 if ly > 0 else -1)


def layout_campus(b, lots):
    spots = [("universidade_campus_40x20", -34, -22), ("universidade_campus_40x20", 22, -22), ("universidade_bloco_alto_12x14", 56, -24),
             ("centro_pesquisa_laboratorio_20x16", -42, 22), ("centro_pesquisa_cupula_12x12", -10, 26), ("universidade_bloco_alto_12x14", 14, 24),
             ("escola_linear_36x10", 48, 20)]
    for name, lx, ly in spots:
        add_lot(lots, b, K(name), lx, ly, 1 if ly > 0 else -1)


# slot -> (modelo principal, placeholder?)
INST_MODEL = {
    "prefeitura": ("prefeitura_18x12", False), "forum": ("prefeitura_18x12", True), "biblioteca": ("centro_pesquisa_cupula_12x12", True),
    "mercado": ("mercado_grande_30x24", False), "delegacia": ("posto_saude_10x8", True), "correios": ("agencia_banco_10x9", True),
    "hospital": ("universidade_campus_40x20", True), "pronto": ("posto_saude_10x8", True), "bombeiros": ("bombeiros_quartel_16x12", False),
    "escola": ("escola_linear_36x10", False), "creche": ("escola_u_30x24", True), "ubs": ("posto_saude_10x8", False),
    "rodoviaria": ("shopping_dois_blocos", True),
}


def layout_inst(b, lots, kind):
    if kind in ("cemiterio", "estadio", "praca"):
        return False
    name, ph = INST_MODEL[kind]
    mid = K(name)
    sx, _, sz = MODEL_DB[mid]["size"]
    if sx > b["bw"] - 4 or sz > b["bh"] - 4:
        return False
    return add_lot(lots, b, mid, 0, 0, 1, slot=("placeholder:" if ph else "") + kind)


def layout_condo(lots, extra):
    cx, cy, rx, ry = v.CONDO
    houses = ("res_casa_condominio_alto_padrao", "res_mansao_moderna_cubica", "res_mansao_colonial_terrea", "res_mansao_portico_colunas",
              "res_mansao_chateau_torre")
    n = 20
    for i in range(n):
        th = math.tau * (i + 0.5) / n
        x, y = cx + rx * 0.80 * math.cos(th), cy + ry * 0.84 * math.sin(th)
        mid = R(houses[rnd.choice((0, 0, 0, 1, 2, 3, 4))])
        # frente aponta para o centro
        dx, dy = cx - x, cy - y
        ang = math.atan2(dx, dy)  # direcao do +z do modelo no mapa (z=+y do mapa)
        lots.append({"m": mid, "x": round(x - C0[0], 2), "z": round(y - C0[1], 2), "ry": round(ang, 4), "slot": "condo"})
    loop = [[round(cx + rx * 0.56 * math.cos(math.tau * i / 36) - C0[0], 2), round(cy + ry * 0.56 * math.sin(math.tau * i / 36) - C0[1], 2)] for i in range(37)]
    extra.append({"name": "Alameda do Condominio", "kind": "st", "w": 7, "pts": loop})
    best = min(((n_, w_, m.poly_dist(cx, cy, p_)) for n_, p_, w_, k in m.ARTS if k != "hwy"), key=lambda t: t[2][0])
    qx, qy = best[2][1]
    ex, ey = cx - rx * 0.56, cy
    extra.append({"name": "Acesso Condominio", "kind": "st", "w": 7, "pts": [[round(qx - C0[0], 2), round(qy - C0[1], 2)], [round(ex - C0[0], 2), round(ey - C0[1], 2)]]})


def out_pts(pts):
    return [[round(x - C0[0], 2), round(y - C0[1], 2)] for x, y in pts]


def main():
    blocks = make_blocks_with_rings()
    m.index_blocks(blocks)
    v.FOREST_C.clear()
    v.L["forest"].clear()
    m.build_forest()
    # predios publicos
    used = set()
    for kind, label, rx_, ry_ in m.INST:
        tx, ty = m.T(rx_, ry_)
        cand = [b for b in blocks if b["d"] in ("centro", "medio", "peri") and id(b) not in used and b["bw"] >= 44]
        if not cand:
            continue
        b = min(cand, key=lambda q: math.hypot(q["cx"] - tx, q["cy"] - ty))
        used.add(id(b))
        b["kind"] = (kind, label)
    lots, blocks_out, extra_roads = [], [], []
    for b in blocks:
        n0 = len(lots)
        kind = b["kind"][0] if b["kind"] else None
        if kind:
            if not layout_inst(b, lots, kind) and kind in INST_MODEL:
                fill_rows(b, lots, lambda d: MEDIO, 1.5, lambda: rnd.uniform(2, 4))
        elif b["d"] == "centro":
            fill_rows(b, lots, centro_table, 0.8, lambda: rnd.uniform(0.0, 0.6))
        elif b["d"] == "medio":
            fill_rows(b, lots, lambda d: MEDIO, 1.6, lambda: rnd.uniform(2.0, 4.0))
        elif b["d"] == "peri":
            if rnd.random() < 0.035:
                b["kind"] = ("praca", "")
            else:
                fill_rows(b, lots, lambda d: PERI, 1.2, lambda: rnd.uniform(0.5, 2.0))
        elif b["d"] == "ind":
            layout_ind(b, lots)
        elif b["d"] == "cohab":
            layout_cohab(b, lots)
        elif b["d"] == "campus":
            layout_campus(b, lots)
        bx, bz = b["cx"] - C0[0], b["cy"] - C0[1]
        blocks_out.append({"x": round(bx, 2), "z": round(bz, 2), "ry": round(-math.radians(b["a"]), 4), "bw": round(b["bw"], 1), "bh": round(b["bh"], 1),
                           "d": b["d"], "zone": b["zone"], "kind": (b["kind"][0] if b["kind"] else ""), "n": len(lots) - n0})
    layout_condo(lots, extra_roads)
    # lavouras (mesmo mosaico do esboco)
    fields = []
    ang, sx, sy = 22, 140, 104
    for i in range(-24, 25):
        for j in range(-24, 25):
            lx, ly = i * sx, j * sy
            gx, gy = rot(lx, ly, ang)
            gx, gy = gx + C0[0], gy + C0[1]
            if not (-60 < gx < v.W + 60 and -60 < gy < v.H + 60):
                continue
            if m.near_urban(gx, gy, 95) or v.in_forest(gx, gy) or m.near_art(gx, gy, 36, ("hwy",)):
                continue
            if any(m.poly_dist(gx, gy, r)[0] < 48 for r in m.RIVERS):
                continue
            cs = [rot(lx + ox * sx / 2, ly + oy * sy / 2, ang) for ox, oy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            fields.append({"pts": [[round(C0[0] + a - C0[0], 1), round(C0[1] + b_ - C0[1], 1)] for a, b_ in cs], "k": rnd.randrange(len(v.FIELD_STRIPES)),
                           "dirt": i % 3 == 0})
    # fazendas
    farms, tries = [], 0
    while len(farms) < 12 and tries < 6000:
        tries += 1
        x, y = rnd.uniform(50, v.W - 50), rnd.uniform(50, v.H - 50)
        if m.near_urban(x, y, 120) or v.in_forest(x, y) or m.near_art(x, y, 60) or any(m.poly_dist(x, y, r)[0] < 70 for r in m.RIVERS):
            continue
        if any(math.hypot(x - fx, y - fy) < 230 for fx, fy in farms):
            continue
        farms.append((x, y))
    farm_out = []
    for x, y in farms:
        best = min((m.poly_dist(x, y, a[1]) for a in m.ARTS if a[3] != "st" or a[0] in ("Via Oeste",)), key=lambda t: t[0])
        qx, qy = best[1]
        farm_out.append({"x": round(x - C0[0], 1), "z": round(y - C0[1], 1), "road": [round(qx - C0[0], 1), round(qy - C0[1], 1)],
                         "ry": round(rnd.choice((0, math.pi / 2, math.pi, -math.pi / 2)), 3)})
        lots.append({"m": R("res_chacara_varanda"), "x": round(x - C0[0] - 12, 1), "z": round(y - C0[1] - 8, 1), "ry": round(rnd.uniform(-0.4, 0.4), 3), "slot": "farm"})
        lots.append({"m": K("armazem_pequeno_18x12"), "x": round(x - C0[0] + 24, 1), "z": round(y - C0[1] - 6, 1), "ry": 0.0, "slot": "farm"})
    silos = []
    for rx_, ry_ in ((215, 826), (1225, 748)):
        sxp, syp = m.T(rx_, ry_)
        silos.append({"x": round(sxp - C0[0], 1), "z": round(syp - C0[1], 1)})
    # entradas de lotes que cairam no mesmo lugar
    # estruturas finais
    roads = [{"name": n, "kind": k, "w": w, "pts": out_pts(p)} for n, p, w, k in m.ARTS] + extra_roads
    ppx, ppz = m.PARK_PAR
    data = {
        "meta": {"city": "Cidade X", "size": [v.W, v.H], "origin_map": [round(C0[0], 1), round(C0[1], 1)], "seed": v.SEED,
                 "note": "gerado por tools/maps/build_cidade_x.py; nao editar a mao"},
        "models": MODEL_DB,
        "roads": roads,
        "rivers": [out_pts(r) for r in m.RIVERS],
        "lakes": [{"x": round(c[0] - C0[0], 1), "z": round(c[1] - C0[1], 1), "rx": rx, "rz": rz} for c, rx, rz in m.LAKES],
        "blocks": blocks_out,
        "lots": lots,
        "forest": [[round(x - C0[0], 1), round(y - C0[1], 1), round(r, 1)] for x, y, r in v.FOREST_C],
        "fields": fields,
        "stripes": [list(s) for s in v.FIELD_STRIPES],
        "farms": farm_out,
        "silos": silos,
        "parks": {
            "municipal": {"x": round(v.PARK[0] - C0[0], 1), "z": round(v.PARK[1] - C0[1], 1), "rx": v.PARK[2], "rz": v.PARK[3]},
            "esportivo": {"x0": round(ppx[0] - C0[0], 1), "z0": round(ppx[1] - C0[1], 1), "x1": round(ppz[0] - C0[0], 1), "z1": round(ppz[1] - C0[1], 1)},
            "condo": {"x": round(v.CONDO[0] - C0[0], 1), "z": round(v.CONDO[1] - C0[1], 1), "rx": v.CONDO[2], "rz": v.CONDO[3]},
        },
        "plaza": {"x": 0, "z": 0, "r": 38},
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    zc = {}
    for b in blocks_out:
        zc[b["zone"]] = zc.get(b["zone"], 0) + 1
    print("quarteiroes:", len(blocks_out), zc)
    print("lotes:", len(lots), "| modelos distintos:", len(MODEL_DB), "| mata:", len(v.FOREST_C), "| lavouras:", len(fields), "| fazendas:", len(farm_out))
    ph = sorted({l["slot"] for l in lots if str(l.get("slot", "")).startswith("placeholder")})
    print("placeholders:", ph)
    print("JSON", OUT_JSON, OUT_JSON.stat().st_size // 1024, "KB")
    preview(data)
    print("DONE")


def make_blocks_with_rings():
    """Mesmo make_blocks do v2, mas com 5 aneis no centro."""
    blocks = []
    for name, ref, a, bw, bh, st, cls in m.ZONES:
        if name == "POLAR":
            for k, r in enumerate(RINGS):
                n = int(2 * math.pi * r / (40 if r <= 110 else 58))
                step = 360 / n
                pitch = 2 * math.pi * r / n
                for i in range(n):
                    th = math.radians(k * step / 2 + i * step)
                    b = dict(cx=C0[0] + r * math.cos(th), cy=C0[1] + r * math.sin(th), a=math.degrees(th) + 90,
                             bw=min(62, pitch - 10), bh=34, d="centro", zone="Centro", kind=None)
                    if m.accept(b, 3, None, blocks):
                        blocks.append(b)
            continue
        poly = m.ZONE_POLY[name]
        mx, my = sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)
        sx, sy = bw + st, bh + st
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        for i in range(-45, 46):
            for j in range(-45, 46):
                lx, ly = (i + 0.5) * sx, (j + 0.5) * sy
                gx, gy = rot(lx, ly, a)
                gx, gy = gx + mx, gy + my
                if not (min(xs) - 20 < gx < max(xs) + 20 and min(ys) - 20 < gy < max(ys) + 20) or not m.pip(gx, gy, poly):
                    continue
                b = dict(cx=gx, cy=gy, a=a, bw=bw, bh=bh, d=cls, zone=name, kind=None)
                allow_out = 0 if cls in ("cohab", "campus") else 1
                if m.accept(b, 3, poly, blocks, allow_out):
                    blocks.append(b)
    return m.grow(blocks)


COL = {"centro": "#8f98a8", "medio": "#d9c2a0", "peri": "#d9aa8c", "ind": "#c6cac9", "cohab": "#b7aea0", "campus": "#a7c07d"}


def preview(data):
    W, H = v.W, v.H
    ox, oy = C0
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', f'<rect width="{W}" height="{H}" fill="#9fc07a"/>']
    for fd in data["fields"]:
        pts = " ".join(f"{p[0] + ox:.1f},{p[1] + oy:.1f}" for p in fd["pts"])
        s.append(f'<polygon points="{pts}" fill="{data["stripes"][fd["k"]][0]}"/>')
    for x, z, r in data["forest"]:
        s.append(f'<circle cx="{x + ox:.1f}" cy="{z + oy:.1f}" r="{r}" fill="#2f6b3a" opacity="0.85"/>')
    for rv in data["rivers"]:
        s.append('<polyline points="' + " ".join(f"{p[0] + ox:.1f},{p[1] + oy:.1f}" for p in rv) + '" fill="none" stroke="#4a86c5" stroke-width="12"/>')
    for lk in data["lakes"]:
        s.append(f'<ellipse cx="{lk["x"] + ox:.1f}" cy="{lk["z"] + oy:.1f}" rx="{lk["rx"]}" ry="{lk["rz"]}" fill="#4a86c5"/>')
    for b in data["blocks"]:
        s.append(f'<g transform="translate({b["x"] + ox:.1f},{b["z"] + oy:.1f}) rotate({-math.degrees(b["ry"]):.1f})"><rect x="{-b["bw"] / 2 - 5}" y="{-b["bh"] / 2 - 5}" width="{b["bw"] + 10}" height="{b["bh"] + 10}" fill="#4a4d54"/>'
                 f'<rect x="{-b["bw"] / 2}" y="{-b["bh"] / 2}" width="{b["bw"]}" height="{b["bh"]}" fill="#cfc7b2"/></g>')
    for rd in data["roads"]:
        w = rd["w"]
        col = "#3f434a"
        s.append('<polyline points="' + " ".join(f"{p[0] + ox:.1f},{p[1] + oy:.1f}" for p in rd["pts"]) + f'" fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round"/>')
    md = data["models"]
    for l in data["lots"]:
        sx, sy, sz = md[l["m"]]["size"]
        t = "#e0b48c" if l["m"].startswith("res_") else "#9fb4cf"
        if l.get("slot", "").startswith("placeholder"):
            t = "#e05050"
        s.append(f'<g transform="translate({l["x"] + ox:.1f},{l["z"] + oy:.1f}) rotate({-math.degrees(l["ry"]):.1f})"><rect x="{-sx / 2:.1f}" y="{-sz / 2:.1f}" width="{sx}" height="{sz}" fill="{t}" stroke="#333" stroke-width="0.3"/>'
                 f'<rect x="{-sx / 2:.1f}" y="{sz / 2 - 1:.1f}" width="{sx}" height="1" fill="#222"/></g>')
    s.append("</svg>")
    svg = ROOT / "docs" / "maps" / "cidade_x_jogo.svg"
    svg.write_text("\n".join(s), encoding="utf-8")
    subprocess.run(["rsvg-convert", "-w", "3000", "-o", str(svg.with_suffix(".png")), str(svg)], check=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Extrai o contorno das tres ilhas do Northtown a partir de assets/concepts/north-town.jpeg.

Uso: python3 tools/maps/northtown_coast.py
Saida: assets/data/northtown_coast.json (poligonos das ilhas em metros, origem no canto norte-oeste do mapa de 2 km,
x para leste, z para o sul). Precisa de ImageMagick (magick) para ler a imagem.

O desenho e isometrico (2:1). Cada ponto do chao e levado para o pixel da imagem e classificado como agua pela cor.
As pontes sao apagadas do mapa de terra (o jogo coloca as pontes pelo desenho proprio).
"""
import json
import math
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IMG = ROOT / "assets" / "concepts" / "north-town.jpeg"
OUT = ROOT / "assets" / "data" / "northtown_coast.json"
SIDE = 2000.0          # lado do mapa em metros
N = 250                # celulas por lado (8 m)
CELL = SIDE / N
# cantos da lamina no desenho, em coordenadas de uma imagem de 1800 px de largura
T, L, R = (900, 148), (70, 562), (1730, 565)
# pontes (metros, mesmo referencial): apagadas do mapa de terra no trecho do meio
BRIDGES = [((807, 1320), (810, 1600)), ((1176, 980), (1443, 957)), ((1164, 247), (1358, 275))]
# recortes manuais de agua (x0, z0, x1, z1) onde o tabuleiro da ponte ainda liga duas ilhas
CUTS = [(780, 1330, 835, 1560)]


def read_ppm(path):
    d = path.read_bytes()
    i, parts = 0, []
    while len(parts) < 4:
        while d[i:i + 1].isspace():
            i += 1
        j = i
        while not d[j:j + 1].isspace():
            j += 1
        parts.append(d[i:j])
        i = j
    return d, i + 1, int(parts[1]), int(parts[2])


def is_water(c):
    r, g, b = c
    return (b - r > 10 and g - r > 6) or (r < 40 and g < 50 and 60 > b >= r)


def comps(grid, val):
    h, w = len(grid), len(grid[0])
    seen = [[False] * w for _ in range(h)]
    out = []
    for y in range(h):
        for x in range(w):
            if grid[y][x] != val or seen[y][x]:
                continue
            st, cells = [(x, y)], []
            seen[y][x] = True
            while st:
                cx, cy = st.pop()
                cells.append((cx, cy))
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if 0 <= nx < w and 0 <= ny < h and not seen[ny][nx] and grid[ny][nx] == val:
                        seen[ny][nx] = True
                        st.append((nx, ny))
            out.append(cells)
    return out


def outline(cells_set):
    """Bordas orientadas (terra a esquerda) ligadas em lacos."""
    nxt = {}
    for (x, y) in cells_set:
        if (x, y - 1) not in cells_set:
            nxt.setdefault((x, y), []).append((x + 1, y))
        if (x + 1, y) not in cells_set:
            nxt.setdefault((x + 1, y), []).append((x + 1, y + 1))
        if (x, y + 1) not in cells_set:
            nxt.setdefault((x + 1, y + 1), []).append((x, y + 1))
        if (x - 1, y) not in cells_set:
            nxt.setdefault((x, y + 1), []).append((x, y))
    loops = []
    while nxt:
        start = next(iter(nxt))
        loop, cur = [start], start
        while True:
            lst = nxt[cur]
            n = lst.pop()
            if not lst:
                del nxt[cur]
            if n == start:
                break
            loop.append(n)
            cur = n
            if cur not in nxt:
                break
        loops.append(loop)
    return loops


def area(p):
    return sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p))) / 2


def dp(pts, tol):
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(dx, dy) or 1e-9
    best, bi = 0, 0
    for i in range(1, len(pts) - 1):
        d = abs((pts[i][0] - a[0]) * dy - (pts[i][1] - a[1]) * dx) / ln
        if d > best:
            best, bi = d, i
    if best > tol:
        return dp(pts[:bi + 1], tol)[:-1] + dp(pts[bi:], tol)
    return [a, b]


def simplify_loop(p, tol):
    k = len(p) // 2
    a = dp(p[:k + 1], tol)
    b = dp(p[k:] + [p[0]], tol)
    return a[:-1] + b[:-1]


def chaikin(p, it=2):
    for _ in range(it):
        q = []
        for i in range(len(p)):
            a, b = p[i], p[(i + 1) % len(p)]
            q.append((0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]))
            q.append((0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]))
        p = q
    return p


def opening(grid, r):
    n = len(grid)
    offs = [(i, j) for j in range(-r, r + 1) for i in range(-r, r + 1) if i * i + j * j <= r * r + 1]

    def morph(g, want):
        out = [[0] * n for _ in range(n)]
        for y in range(n):
            for x in range(n):
                ok = True
                for i, j in offs:
                    xx, yy = x + i, y + j
                    v = g[yy][xx] if 0 <= xx < n and 0 <= yy < n else want
                    if v != want:
                        ok = False
                        break
                out[y][x] = want if ok else 1 - want
        return out
    return morph(morph(grid, 1), 0)


def main():
    raw = Path("/tmp/northtown_concept.ppm")
    subprocess.run(["magick", str(IMG), "-depth", "8", f"ppm:{raw}"], check=True)
    d, off, W, H = read_ppm(raw)
    f = W / 1800.0

    def px(x, y):
        x, y = int(x * f), int(y * f)
        if not (0 <= x < W and 0 <= y < H):
            return (0, 0, 0)
        o = off + (y * W + x) * 3
        return d[o], d[o + 1], d[o + 2]

    grid = []
    for si in range(N):
        row = []
        for ei in range(N):
            e, s = (ei + .5) / N, (si + .5) / N
            x = T[0] + e * (R[0] - T[0]) + s * (L[0] - T[0])
            y = T[1] + e * (R[1] - T[1]) + s * (L[1] - T[1])
            row.append(0 if is_water(px(x, y)) else 1)
        grid.append(row)
    # a borda da lamina (parede de terra do corte) nao e chao: repete o valor de dentro
    B = 14
    for y in range(N):
        for x in range(N):
            if x < B or x >= N - B or y < B or y >= N - B:
                grid[y][x] = grid[min(max(y, B), N - B - 1)][min(max(x, B), N - B - 1)]
    # pontes: agua no meio do vao
    for (ax, az), (bx, bz) in BRIDGES:
        for k in range(0, 101):
            t = 0.12 + 0.76 * k / 100
            cx, cz = ax + (bx - ax) * t, az + (bz - az) * t
            for oy in range(-6, 7):
                for ox in range(-6, 7):
                    ci, cj = int(cx / CELL) + ox, int(cz / CELL) + oy
                    if 0 <= ci < N and 0 <= cj < N and math.hypot(ox, oy) <= 5.5:
                        grid[cj][ci] = 0
    for x0, z0, x1, z1 in CUTS:
        for cj in range(int(z0 / CELL), int(z1 / CELL) + 1):
            for ci in range(int(x0 / CELL), int(x1 / CELL) + 1):
                if 0 <= ci < N and 0 <= cj < N:
                    grid[cj][ci] = 0
    # limpeza: lagos pequenos viram terra, manchas pequenas de terra viram agua
    for cells in comps(grid, 0):
        if len(cells) < 25 and not any(x in (0, N - 1) or y in (0, N - 1) for x, y in cells):
            for x, y in cells:
                grid[y][x] = 1
    for cells in comps(grid, 1):
        if len(cells) < 400:
            for x, y in cells:
                grid[y][x] = 0
    # abertura: corta ligacoes finas (restos de ponte) entre ilhas
    grid = opening(grid, 4)
    # suaviza serrilhado: abertura e fechamento de 1 celula por maioria 3x3
    for _ in range(2):
        g2 = [row[:] for row in grid]
        for y in range(1, N - 1):
            for x in range(1, N - 1):
                s = sum(grid[y + j][x + i] for j in (-1, 0, 1) for i in (-1, 0, 1))
                g2[y][x] = 1 if s >= 5 else 0
        grid = g2
    islands = []
    for cells in sorted(comps(grid, 1), key=len, reverse=True):
        if len(cells) < 400:
            continue
        cs = set(cells)
        loops = [lp for lp in outline(cs)]
        loops.sort(key=lambda p: -abs(area(p)))
        outer = loops[0]
        poly = chaikin(simplify_loop(outer, 1.4), 2)
        poly = [(round(x * CELL, 1), round(y * CELL, 1)) for x, y in poly]
        cx = sum(p[0] for p in poly) / len(poly)
        cz = sum(p[1] for p in poly) / len(poly)
        islands.append({"cells": len(cells), "area_m2": round(len(cells) * CELL * CELL), "centro": [round(cx), round(cz)],
                        "poly": [list(p) for p in poly]})
    OUT.write_text(json.dumps({"lado_m": SIDE, "celula_m": CELL, "pontes": BRIDGES, "ilhas": islands}, separators=(",", ":")), encoding="utf-8")
    for i, il in enumerate(islands):
        xs, zs = [p[0] for p in il["poly"]], [p[1] for p in il["poly"]]
        print(i, il["area_m2"], "m2 centro", il["centro"], "x", min(xs), max(xs), "z", min(zs), max(zs), "pts", len(il["poly"]))
    prev = ["P3\n%d %d\n255" % (N * 3, N * 3)]
    for y in range(N):
        line = " ".join(("120 160 90" if grid[y][x] else "40 80 150") for x in range(N) for _ in range(3))
        prev += [line] * 3
    Path("/tmp/work/nt_clean.ppm").write_text("\n".join(prev))


if __name__ == "__main__":
    main()

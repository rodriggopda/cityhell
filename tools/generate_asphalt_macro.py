# Gera a mascara macro do asfalto: rachaduras, remendos e manchas num ladrilho de 16 m a 64 px/m.
# Canais: R = rachadura, G = remendo de reparo, B = mancha de oleo e sujeira.
# Uso: /home/rodrigo/Apps/blender-5.3.1-linux-x64/5.3/python/bin/python3.13 tools/generate_asphalt_macro.py
# Saida: assets/textures/asfalto_macro.png e .import (mipmaps ligados)
import os
import random
import struct
import zlib

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "assets", "textures", "asfalto_macro.png")
N = 1024
rng = random.Random(7)
crack = np.zeros((N, N), bool)
patch = np.zeros((N, N), bool)
stain = np.zeros((N, N), np.float32)


def dot(x, y, r=1):
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r + 1:
                crack[(y + dy) % N, (x + dx) % N] = True


def walk(x, y, ang, length, width, depth):
    # Rachadura em passeio aleatorio com ramos que afinam
    import math
    for i in range(length):
        ang += rng.uniform(-0.13, 0.13)
        x += math.cos(ang)
        y += math.sin(ang)
        dot(int(x), int(y), width)
        if depth > 0 and rng.random() < 0.007:
            walk(x, y, ang + rng.choice((-1, 1)) * rng.uniform(0.5, 1.2), rng.randint(40, 150), 0, depth - 1)


for _ in range(14):
    walk(rng.randrange(N), rng.randrange(N), rng.uniform(0, 6.28), rng.randint(260, 600), 1, 1)

# Pele de jacare: rede de celulas (bordas de Voronoi) em manchas do asfalto
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
for cx, cy, rx, ry in ((220, 260, 110, 70), (760, 640, 100, 80)):
    seeds = np.array([(cx + rng.uniform(-rx, rx), cy + rng.uniform(-ry, ry)) for _ in range(16)], np.float32)
    d = np.stack([np.hypot(xx - sx, yy - sy) for sx, sy in seeds])
    d.sort(axis=0)
    edge = (d[1] - d[0]) < 1.6
    area = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 < 1.0
    crack |= edge & area

# Remendos de reparo: faixas retangulares com borda irregular
for _ in range(5):
    w, h = rng.randint(110, 260), rng.randint(60, 110)
    x0, y0 = rng.randrange(N), rng.randrange(N)
    for j in range(h):
        jit = rng.randint(-2, 2)
        patch[(y0 + j) % N, [(x0 + i + jit) % N for i in range(w)]] = True

# Manchas escuras (oleo, sujeira acumulada) com borda suave
for _ in range(9):
    cx, cy, r = rng.randrange(N), rng.randrange(N), rng.randint(30, 80)
    stain = np.maximum(stain, np.clip(1.0 - np.hypot(((xx - cx + N / 2) % N) - N / 2, ((yy - cy + N / 2) % N) - N / 2) / r, 0, 1))

out = np.zeros((N, N, 3), np.uint8)
out[..., 0] = np.where(crack, 255, 0)
out[..., 1] = np.where(patch, 255, 0)
out[..., 2] = (stain * 255).astype(np.uint8)


def chunk(tag, body):
    return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body) & 0xFFFFFFFF)


raw = b"".join(b"\x00" + out[y].tobytes() for y in range(N))
with open(OUT, "wb") as f:
    f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", N, N, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
with open(OUT + ".import", "w") as f:
    f.write('[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[params]\n\ncompress/mode=0\nmipmaps/generate=true\n')
print("OK", OUT, "rachadura %.1f%% remendo %.1f%%" % (100 * crack.mean(), 100 * patch.mean()))

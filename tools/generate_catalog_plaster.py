# Gera o reboco liso dos predios do catalogo (commercial e residential) a 64 px/m.
# 128x192 px = 2 m x 3 m por repeticao, so cores de palette.json, sem escorridos e sem ruido.
# Uso: /home/rodrigo/Apps/blender-5.3.1-linux-x64/5.3/python/bin/python3.13 tools/generate_catalog_plaster.py
# Saida: assets/textures/materials/reboco_catalogo.png (+ .import com mipmaps)
import json
import os
import struct
import zlib

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DIR = os.path.join(ROOT, "assets", "textures", "materials")
with open(os.path.join(DIR, "palette.json")) as f:
    PAL = {k: tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) for k, v in json.load(f)["colors"].items()}

# Mesmos parametros de importacao da biblioteca (mipmaps ligados, filtro Nearest na cena)
IMPORT_PARAMS = open(os.path.join(DIR, "calcada.png.import")).read()

W, H = 128, 192
t = np.zeros((H, W, 3), np.uint8)
t[:] = PAL["plaster_cream_mid"]
# Juntas leves de painel nas bordas da repeticao (1 px), para o reboco nao parecer uma chapa unica
t[:, 0] = PAL["plaster_cream_shadow"]
t[0, :] = PAL["plaster_cream_shadow"]
# Faixa de sombra junto ao rodape e luz suave no topo, em faixas largas e sem ruido
t[H - 6:H, :] = PAL["plaster_cream_shadow"]
t[1:5, :] = PAL["plaster_cream_light"]

colors = {tuple(int(v) for v in px) for px in t.reshape(-1, 3)}
assert colors <= set(PAL.values()), "cor fora da paleta"


def chunk(tag, body):
    return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body) & 0xFFFFFFFF)


raw = b"".join(b"\x00" + t[y].tobytes() for y in range(H))
path = os.path.join(DIR, "reboco_catalogo.png")
with open(path, "wb") as f:
    f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
with open(path + ".import", "w") as f:
    f.write(IMPORT_PARAMS)
print("OK", path, "cores", len(colors))

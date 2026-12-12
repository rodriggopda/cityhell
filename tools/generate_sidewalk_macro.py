#!/usr/bin/env python3
"""Gera mascara suave, repetivel e world-aligned para desgaste de calcadas."""
import os
import struct
import zlib

import numpy as np


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "assets", "textures", "calcada_macro.png")
SIZE = 2048
WORLD_TILE_M = 32.0
rng = np.random.default_rng(20261211)
y, x = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)


def torus_delta(value, center):
	return (value - center + SIZE * 0.5) % SIZE - SIZE * 0.5


def stain_field(count, r_min, r_max, elongation, amplitude):
	field = np.zeros((SIZE, SIZE), np.float32)
	for _ in range(count):
		cx = float(rng.uniform(0, SIZE))
		cy = float(rng.uniform(0, SIZE))
		rx = float(rng.uniform(r_min, r_max))
		ry = float(rng.uniform(r_min * elongation, r_max * elongation))
		theta = float(rng.uniform(0.0, np.pi))
		dx = torus_delta(x, cx)
		dy = torus_delta(y, cy)
		ct, st = np.cos(theta), np.sin(theta)
		u = (dx * ct + dy * st) / rx
		v = (-dx * st + dy * ct) / ry
		d = np.sqrt(u * u + v * v)
		warp = 0.055 * np.sin(dx * 0.035 + dy * 0.019) + 0.035 * np.sin(dx * 0.013 - dy * 0.041)
		t = np.clip((1.16 + warp - d) / 0.38, 0.0, 1.0)
		mask = t * t * (3.0 - 2.0 * t) * float(rng.uniform(0.48, 1.0))
		field = np.maximum(field, mask)
	return np.clip(field * amplitude, 0.0, 1.0)


# R: poeira e umidade antiga, G: piso umido, B: marcas oleosas quase apagadas.
dirt = stain_field(55, 35, 120, 0.52, 0.78)
damp = stain_field(31, 52, 175, 0.82, 0.70)
oil = stain_field(10, 24, 70, 0.38, 0.34)

pixels = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)
pixels[..., 0] = np.rint(dirt * 255.0).astype(np.uint8)
pixels[..., 1] = np.rint(damp * 255.0).astype(np.uint8)
pixels[..., 2] = np.rint(oil * 255.0).astype(np.uint8)


def chunk(tag, body):
	return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body) & 0xFFFFFFFF)


raw = b"".join(b"\x00" + pixels[row].tobytes() for row in range(SIZE))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "wb") as file:
	file.write(
		b"\x89PNG\r\n\x1a\n"
		+ chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
		+ chunk(b"IDAT", zlib.compress(raw, 9))
		+ chunk(b"IEND", b"")
	)

with open(OUT + ".import", "w", encoding="utf-8") as file:
	file.write(
		'[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n'
		'[params]\n\ncompress/mode=0\nmipmaps/generate=true\n'
	)

print("OK", OUT, "tile=%.0fm x %.0fm" % (WORLD_TILE_M, WORLD_TILE_M))

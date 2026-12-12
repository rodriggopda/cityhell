"""Catalogo residencial do sandbox: casas, sobrados, geminadas, vilas, predios e mansoes.

Uso: blender -b --python tools/blender/build_residential_catalog.py -- [nome ...] [--no-preview]

Cada base sai em assets/models/catalog_residential/<nome>.glb (LOD0) e <nome>_lod1.glb (LOD1).
Escala 1 m, pivo no centro da base com z=0 no chao, frente em -Y no Blender (+Z no Godot),
export_yup=True. Texturas: as quatro do kit modular (128x192 = 2 x 3 m, 64 px/m, Nearest),
cores por multiplicacao. Todo lado recebe janela, porta ou elemento (conferido na exportacao).
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_modular_kit import enforce_gltf_roughness  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "models" / "catalog_residential"
PREVIEW_DIR = ROOT / "docs" / "previews" / "residential"
TEX_DIR = ROOT / "assets" / "textures" / "materials"
TEXTURES = {
    "brick": TEX_DIR / "tijolo.png",
    "wood": TEX_DIR / "madeira.png",
    "plaster": TEX_DIR / "reboco_catalogo.png",
    "zinc": TEX_DIR / "metal_pintado.png",
    "metal": TEX_DIR / "metal_enferrujado.png",
    "glass": TEX_DIR / "vidro.png",
    "foliage": TEX_DIR / "vegetacao.png",
}
DENS = 64

# nome: (textura, cor multiplicada, rugosidade, metalico, ripas ao longo da agua nos telhados)
MATS = {
    "white": ("plaster", (1.0, 1.0, 0.97)), "cream": ("plaster", (1.0, 0.96, 0.82)),
    "yellow": ("plaster", (1.0, 0.82, 0.42)), "rose": ("plaster", (1.0, 0.64, 0.60)),
    "green": ("plaster", (0.66, 0.88, 0.68)), "blue": ("plaster", (0.60, 0.76, 0.95)),
    "gray": ("plaster", (0.74, 0.77, 0.80)), "terra": ("plaster", (0.92, 0.54, 0.40)),
    "teal": ("plaster", (0.42, 0.72, 0.70)), "ocre": ("plaster", (0.96, 0.74, 0.38)),
    "concrete": ("solid_concrete", (0.36, 0.39, 0.42)), "dark": ("plaster", (0.46, 0.48, 0.52)),
    "burnt": ("plaster", (0.30, 0.28, 0.27)), "sand": ("plaster", (0.94, 0.86, 0.68)),
    "brick": ("brick", (1.0, 1.0, 1.0)), "brick_dark": ("brick", (0.70, 0.64, 0.62)),
    "wood": ("wood", (1.0, 1.0, 1.0)), "wood_blue": ("wood", (0.70, 0.88, 1.0)),
    "wood_white": ("wood", (1.0, 1.0, 0.96)), "wood_green": ("wood", (0.66, 0.90, 0.72)),
    "wood_dark": ("wood", (0.62, 0.50, 0.42)), "door_wood": ("wood", (0.74, 0.50, 0.34)),
    "tile": ("brick", (1.0, 0.84, 0.74)), "tile_old": ("brick", (0.72, 0.64, 0.62)),
    "zinc": ("zinc", (1.0, 1.0, 1.0)), "zinc_old": ("zinc", (0.72, 0.74, 0.74)),
    "zinc_rust": ("zinc", (1.0, 0.64, 0.46)), "iron": ("metal", (0.26, 0.28, 0.28), 0.82, 0.0),
    "iron_green": ("metal", (0.30, 0.46, 0.38), 0.82, 0.0), "tank_blue": ("metal", (0.32, 0.52, 0.80)),
    "tank_white": ("metal", (0.94, 0.96, 1.0)),
    "glass": ("glass", (0.38, 0.46, 0.50), 0.84, 0.0), "glass_dark": ("glass", (0.20, 0.26, 0.30), 0.84, 0.0),
    "leaf": ("foliage", (0.40, 0.62, 0.38)), "lawn": ("foliage", (0.52, 0.68, 0.42)),
    "water": ("glass", (0.30, 0.55, 0.70), 0.84, 0.0), "paver": ("brick", (0.84, 0.80, 0.78)),
    "trim_white": ("plaster", (1.0, 1.0, 1.0)), "trim_dark": ("plaster", (0.40, 0.42, 0.44)),
}
ROOF_ALONG_SLOPE = {"zinc", "zinc_old", "zinc_rust"}
_IMAGES, _MATS = {}, {}


def image(key):
    if key not in _IMAGES:
        img = bpy.data.images.load(str(TEXTURES[key]))
        img.pack()
        _IMAGES[key] = img
    return _IMAGES[key]


def material(name):
    if name in _MATS:
        return _MATS[name]
    spec = MATS[name]
    tex_key, color = spec[0], spec[1]
    rough = spec[2] if len(spec) > 2 else 0.86
    metal = spec[3] if len(spec) > 3 else 0.0
    mat = bpy.data.materials.new("res_" + name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    links = mat.node_tree.links
    if tex_key in TEXTURES:
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = image(tex_key)
        tex.interpolation = "Closest"
        tex.extension = "REPEAT"
        mix = nodes.new("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        mix.inputs[1].default_value = (*color, 1.0)
        links.new(tex.outputs["Color"], mix.inputs[2])
        links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    _MATS[name] = mat
    return mat


def newell(pts):
    n = Vector((0, 0, 0))
    for i, a in enumerate(pts):
        b = pts[(i + 1) % len(pts)]
        n.x += (a[1] - b[1]) * (a[2] + b[2])
        n.y += (a[2] - b[2]) * (a[0] + b[0])
        n.z += (a[0] - b[0]) * (a[1] + b[1])
    return n.normalized() if n.length > 1e-9 else Vector((0, 0, 1))


class Vol:
    """Volume retangular de parede: x0..x1 (largura), y0..y1 (profundidade, frente em y0), z0..z1."""

    def __init__(self, x0, x1, y0, y1, z0, z1):
        self.x0, self.x1, self.y0, self.y1, self.z0, self.z1 = x0, x1, y0, y1, z0, z1

    @property
    def cx(self):
        return (self.x0 + self.x1) / 2

    @property
    def cy(self):
        return (self.y0 + self.y1) / 2

    @property
    def w(self):
        return self.x1 - self.x0

    @property
    def d(self):
        return self.y1 - self.y0

    def at(self, side, frac):
        """Coordenada ao longo do lado (F/B: x, L/R: y) em fracao de 0 a 1."""
        if side in "FB":
            return self.x0 + self.w * frac
        return self.y0 + self.d * frac


class B:
    """Acumula poligonos por material, com UV a 64 px/m no plano de cada face."""

    def __init__(self, detail=True):
        self.d = detail
        self.polys = []
        self.sides = {"F": 0, "B": 0, "L": 0, "R": 0}

    def poly(self, mat, pts):
        self.polys.append((mat, [tuple(p) for p in pts]))

    # ---- primitivas
    def box(self, x0, x1, y0, y1, z0, z1, mat, top=None, caps=True, bottom=None):
        top = top or mat
        if bottom is None:
            bottom = z0 > 0.001
        if bottom and caps:
            self.poly(mat, [(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)])
        if caps:
            self.poly(top, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
        self.poly(mat, [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)])
        self.poly(mat, [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)])
        self.poly(mat, [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)])
        self.poly(mat, [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)])

    def vbox(self, v, mat, top=None):
        self.box(v.x0, v.x1, v.y0, v.y1, v.z0, v.z1, mat, top)

    def cyl(self, cx, cy, z0, z1, r, mat, n=10, top=None, phase=0.0):
        ring = [(cx + r * math.cos(math.tau * i / n + phase), cy + r * math.sin(math.tau * i / n + phase)) for i in range(n)]
        for i in range(n):
            a, b = ring[i], ring[(i + 1) % n]
            self.poly(mat, [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)])
        self.poly(top or mat, [(p[0], p[1], z1) for p in ring])

    def cone(self, cx, cy, z0, r, h, mat, n=10, phase=0.0):
        ring = [(cx + r * math.cos(math.tau * i / n + phase), cy + r * math.sin(math.tau * i / n + phase)) for i in range(n)]
        tip = (cx, cy, z0 + h)
        for i in range(n):
            a, b = ring[i], ring[(i + 1) % n]
            self.poly(mat, [(a[0], a[1], z0), (b[0], b[1], z0), tip])

    def post(self, x, y, z0, z1, s, mat):
        self.box(x - s / 2, x + s / 2, y - s / 2, y + s / 2, z0, z1, mat)

    # ---- coberturas (solidos fechados)
    def gable(self, v, z, pitch, mat, end_mat, along="x", ov=0.35, oe=0.2, ridge_lift=0.0):
        """Duas aguas. along='x': cumeeira paralela a x (empena em x0 e x1)."""
        if along == "x":
            ya, yb, ym = v.y0 - ov, v.y1 + ov, v.cy
            xa, xb = v.x0 - oe, v.x1 + oe
            half = v.d / 2
            zr, ze = z + pitch * half + ridge_lift, z - pitch * ov
            self.poly(mat, [(xa, ya, ze), (xb, ya, ze), (xb, ym, zr), (xa, ym, zr)])
            self.poly(mat, [(xb, yb, ze), (xa, yb, ze), (xa, ym, zr), (xb, ym, zr)])
            self.poly(end_mat, [(xa, yb, ze), (xa, ya, ze), (xa, ym, zr)])
            self.poly(end_mat, [(xb, ya, ze), (xb, yb, ze), (xb, ym, zr)])
            self.poly(mat, [(xa, ya, ze), (xa, yb, ze), (xb, yb, ze), (xb, ya, ze)])
        else:
            xa, xb, xm = v.x0 - ov, v.x1 + ov, v.cx
            ya, yb = v.y0 - oe, v.y1 + oe
            half = v.w / 2
            zr, ze = z + pitch * half + ridge_lift, z - pitch * ov
            self.poly(mat, [(xa, yb, ze), (xa, ya, ze), (xm, ya, zr), (xm, yb, zr)])
            self.poly(mat, [(xb, ya, ze), (xb, yb, ze), (xm, yb, zr), (xm, ya, zr)])
            self.poly(end_mat, [(xa, ya, ze), (xb, ya, ze), (xm, ya, zr)])
            self.poly(end_mat, [(xb, yb, ze), (xa, yb, ze), (xm, yb, zr)])
            self.poly(mat, [(xa, ya, ze), (xa, yb, ze), (xb, yb, ze), (xb, ya, ze)])

    def hip(self, v, z, pitch, mat, ov=0.35):
        xa, xb, ya, yb = v.x0 - ov, v.x1 + ov, v.y0 - ov, v.y1 + ov
        half = min(v.w, v.d) / 2
        zr, ze = z + pitch * half, z - pitch * ov
        if v.w >= v.d:
            r0, r1 = (v.x0 + half, v.cy), (v.x1 - half, v.cy)
        else:
            r0, r1 = (v.cx, v.y0 + half), (v.cx, v.y1 - half)
        a0, a1, a2, a3 = (xa, ya, ze), (xb, ya, ze), (xb, yb, ze), (xa, yb, ze)
        p0, p1 = (r0[0], r0[1], zr), (r1[0], r1[1], zr)
        if v.w >= v.d:
            self.poly(mat, [a0, a1, p1, p0])
            self.poly(mat, [a2, a3, p0, p1])
            self.poly(mat, [a3, a0, p0])
            self.poly(mat, [a1, a2, p1])
        else:
            self.poly(mat, [a3, a0, p0, p1])
            self.poly(mat, [a1, a2, p1, p0])
            self.poly(mat, [a0, a1, p0])
            self.poly(mat, [a2, a3, p1])
        self.poly(mat, [a0, a3, a2, a1])

    def shed(self, v, zw, rise, mat, fall="F", ov=0.3, thick=0.16):
        """Uma agua fechada: base plana na altura da parede zw, cai para o lado `fall` (F, B, L, R)."""
        xa, xb, ya, yb = v.x0 - ov, v.x1 + ov, v.y0 - ov, v.y1 + ov
        zl, zh = zw + thick, zw + thick + rise
        if fall == "F":
            top = [(xa, ya, zl), (xb, ya, zl), (xb, yb, zh), (xa, yb, zh)]
        elif fall == "B":
            top = [(xa, ya, zh), (xb, ya, zh), (xb, yb, zl), (xa, yb, zl)]
        elif fall == "L":
            top = [(xa, ya, zl), (xb, ya, zh), (xb, yb, zh), (xa, yb, zl)]
        else:
            top = [(xa, ya, zh), (xb, ya, zl), (xb, yb, zl), (xa, yb, zh)]
        bot = [(p[0], p[1], zw) for p in top]
        self.poly(mat, top)
        self.poly(mat, [bot[3], bot[2], bot[1], bot[0]])
        for i in range(4):
            j = (i + 1) % 4
            self.poly(mat, [bot[i], bot[j], top[j], top[i]])

    def prism_xz(self, pts, ya, yb, mat):
        """Extrude um poligono no plano XZ (anti-horario visto de frente) ao longo de y."""
        n = len(pts)
        self.poly(mat, [(x, ya, z) for x, z in pts])
        self.poly(mat, [(x, yb, z) for x, z in reversed(pts)])
        for i in range(n):
            (xi, zi), (xj, zj) = pts[i], pts[(i + 1) % n]
            self.poly(mat, [(xi, yb, zi), (xj, yb, zj), (xj, ya, zj), (xi, ya, zi)])

    def flat_roof(self, v, parapet, mat_roof, mat_par, thick=0.18, pw=0.15):
        self.box(v.x0 - 0.04, v.x1 + 0.04, v.y0 - 0.04, v.y1 + 0.04, v.z1, v.z1 + thick, mat_par, top=mat_roof)
        if parapet > 0:
            z0, z1 = v.z1 + thick, v.z1 + thick + parapet
            self.box(v.x0 - 0.04, v.x1 + 0.04, v.y0 - 0.04, v.y0 - 0.04 + pw, z0, z1, mat_par)
            self.box(v.x0 - 0.04, v.x1 + 0.04, v.y1 + 0.04 - pw, v.y1 + 0.04, z0, z1, mat_par)
            self.box(v.x0 - 0.04, v.x0 - 0.04 + pw, v.y0 - 0.04 + pw, v.y1 + 0.04 - pw, z0, z1, mat_par)
            self.box(v.x1 + 0.04 - pw, v.x1 + 0.04, v.y0 - 0.04 + pw, v.y1 + 0.04 - pw, z0, z1, mat_par)

    # ---- elementos sobre a parede
    def _plane(self, v, side, c, z0, w, h, off):
        a, b = c - w / 2, c + w / 2
        if side == "F":
            y = v.y0 - off
            return [(a, y, z0), (b, y, z0), (b, y, z0 + h), (a, y, z0 + h)]
        if side == "B":
            y = v.y1 + off
            return [(b, y, z0), (a, y, z0), (a, y, z0 + h), (b, y, z0 + h)]
        if side == "L":
            x = v.x0 - off
            return [(x, b, z0), (x, a, z0), (x, a, z0 + h), (x, b, z0 + h)]
        x = v.x1 + off
        return [(x, a, z0), (x, b, z0), (x, b, z0 + h), (x, a, z0 + h)]

    def quad_on(self, v, side, c, z0, w, h, off, mat):
        self.poly(mat, self._plane(v, side, c, z0, w, h, off))

    def box_on(self, v, side, c, z0, w, h, t, mat, inset=0.0):
        """Caixa colada na parede, saindo t para fora."""
        a, b = c - w / 2, c + w / 2
        if side == "F":
            self.box(a, b, v.y0 - t, v.y0 + inset, z0, z0 + h, mat)
        elif side == "B":
            self.box(a, b, v.y1 - inset, v.y1 + t, z0, z0 + h, mat)
        elif side == "L":
            self.box(v.x0 - t, v.x0 + inset, a, b, z0, z0 + h, mat)
        else:
            self.box(v.x1 - inset, v.x1 + t, a, b, z0, z0 + h, mat)

    def window(self, v, side, c, z0=1.0, w=1.2, h=1.1, frame="trim_white", glass="glass", kind="plain"):
        self.sides[side] += 1
        if not self.d:
            self.quad_on(v, side, c, z0, w, h, 0.02, glass)
            return
        self.box_on(v, side, c, z0, w, h, 0.05, frame)
        self.quad_on(v, side, c, z0 + 0.07, w - 0.14, h - 0.14, 0.056, glass)
        self.box_on(v, side, c, z0 - 0.07, w + 0.16, 0.07, 0.13, frame)
        if kind in ("slide", "grille") or w > 1.5:
            self.box_on(v, side, c, z0 + 0.07, 0.05, h - 0.14, 0.075, frame)
        if kind == "grille":
            n = max(3, int(w / 0.16))
            for i in range(1, n):
                self.box_on(v, side, c - w / 2 + w * i / n, z0 + 0.04, 0.025, h - 0.08, 0.10, "iron")
            self.box_on(v, side, c, z0 + h / 2, w, 0.03, 0.10, "iron")
        if kind == "shutters":
            self.box_on(v, side, c - w / 2 - 0.20, z0, 0.40, h, 0.09, "wood_green")
            self.box_on(v, side, c + w / 2 + 0.20, z0, 0.40, h, 0.09, "wood_green")

    def door(self, v, side, c, w=0.95, h=2.1, leaf="door_wood", frame="trim_white", z0=0.0, step=True, glass=False):
        self.sides[side] += 1
        if not self.d:
            self.quad_on(v, side, c, z0, w, h, 0.02, leaf)
            return
        self.box_on(v, side, c, z0, w + 0.18, h + 0.09, 0.05, frame)
        self.box_on(v, side, c, z0, w, h, 0.08, leaf)
        if glass:
            self.quad_on(v, side, c, z0 + h * 0.45, w * 0.6, h * 0.4, 0.085, "glass")
        if step and z0 < 0.05:
            self.box_on(v, side, c, 0.0, w + 0.5, 0.06, 0.45, "concrete")

    def garage(self, v, side, c, w=2.7, h=2.15, leaf="zinc_old", z0=0.0):
        self.sides[side] += 1
        if not self.d:
            self.quad_on(v, side, c, z0, w, h, 0.02, leaf)
            return
        self.box_on(v, side, c, z0, w + 0.24, h + 0.12, 0.06, "trim_dark")
        self.box_on(v, side, c, z0, w, h, 0.10, leaf)

    def wall_item(self, v, side, c, z0, w, h, t, mat):
        """Elemento qualquer na parede (ar condicionado, caixa de luz, grade)."""
        self.sides[side] += 1
        self.box_on(v, side, c, z0, w, h, t, mat)

    def stairs(self, side, edge, c, w, z_top, n=4, tread=0.30, mat="concrete"):
        """Escada com n degraus, saindo da linha `edge` (coordenada da parede) para fora."""
        rise = z_top / n
        for i in range(n):
            zt = z_top - rise * i
            out = tread * (i + 1)
            a, b = c - w / 2, c + w / 2
            if side == "F":
                self.box(a, b, edge - out, edge, 0, zt, mat)
            elif side == "B":
                self.box(a, b, edge, edge + out, 0, zt, mat)
            elif side == "L":
                self.box(edge - out, edge, a, b, 0, zt, mat)
            else:
                self.box(edge, edge + out, a, b, 0, zt, mat)

    def tank(self, x, y, z, r=0.8, h=1.1, mat="tank_blue", stilts=0.0):
        if stilts > 0:
            for dx in (-r * 0.7, r * 0.7):
                for dy in (-r * 0.7, r * 0.7):
                    self.post(x + dx, y + dy, z, z + stilts, 0.12, "concrete")
            self.box(x - r, x + r, y - r, y + r, z + stilts, z + stilts + 0.12, "concrete")
            z += stilts + 0.12
        self.cyl(x, y, z, z + h, r, mat, n=12, top="tank_white")
        self.cone(x, y, z + h, r * 1.02, 0.22, "tank_white", n=12)

    def antenna(self, x, y, z):
        if not self.d:
            return
        self.post(x, y, z, z + 2.4, 0.04, "iron")
        self.box(x - 0.55, x + 0.55, y - 0.015, y + 0.015, z + 2.3, z + 2.34, "iron")
        self.box(x - 0.4, x + 0.4, y - 0.015, y + 0.015, z + 1.95, z + 1.99, "iron")

    def balcony(self, v, side, c0, c1, z, depth=1.2, rail="solid", slab="concrete", rail_mat="concrete", h=1.05):
        """Sacada com laje e guarda-corpo em tres lados."""
        self.sides[side] += 1
        a, b = c0, c1
        if side == "F":
            y0, y1 = v.y0 - depth, v.y0
            self.box(a, b, y0, y1, z - 0.16, z, slab)
            self._rail(a, b, y0, y0 + 0.08, z, h, rail, rail_mat)
            self._rail(a, a + 0.08, y0, y1, z, h, rail, rail_mat)
            self._rail(b - 0.08, b, y0, y1, z, h, rail, rail_mat)
        elif side == "B":
            y0, y1 = v.y1, v.y1 + depth
            self.box(a, b, y0, y1, z - 0.16, z, slab)
            self._rail(a, b, y1 - 0.08, y1, z, h, rail, rail_mat)
            self._rail(a, a + 0.08, y0, y1, z, h, rail, rail_mat)
            self._rail(b - 0.08, b, y0, y1, z, h, rail, rail_mat)
        elif side == "L":
            x0, x1 = v.x0 - depth, v.x0
            self.box(x0, x1, a, b, z - 0.16, z, slab)
            self._rail(x0, x0 + 0.08, a, b, z, h, rail, rail_mat)
            self._rail(x0, x1, a, a + 0.08, z, h, rail, rail_mat)
            self._rail(x0, x1, b - 0.08, b, z, h, rail, rail_mat)
        else:
            x0, x1 = v.x1, v.x1 + depth
            self.box(x0, x1, a, b, z - 0.16, z, slab)
            self._rail(x1 - 0.08, x1, a, b, z, h, rail, rail_mat)
            self._rail(x0, x1, a, a + 0.08, z, h, rail, rail_mat)
            self._rail(x0, x1, b - 0.08, b, z, h, rail, rail_mat)

    def _rail(self, x0, x1, y0, y1, z, h, rail, mat):
        if rail == "solid" or not self.d:
            self.box(x0, x1, y0, y1, z, z + h, mat, top=mat)
            return
        self.box(x0, x1, y0, y1, z + h - 0.06, z + h, "iron")
        if x1 - x0 > y1 - y0:
            n = max(2, int((x1 - x0) / 0.16))
            for i in range(n + 1):
                x = x0 + (x1 - x0 - 0.03) * i / n
                self.box(x, x + 0.03, y0, y1, z, z + h - 0.06, "iron", caps=False)
        else:
            n = max(2, int((y1 - y0) / 0.16))
            for i in range(n + 1):
                y = y0 + (y1 - y0 - 0.03) * i / n
                self.box(x0, x1, y, y + 0.03, z, z + h - 0.06, "iron", caps=False)

    def band(self, v, z, h=0.14, out=0.06, mat="trim_white"):
        """Cinta horizontal em volta do volume."""
        if self.d:
            self.box(v.x0 - out, v.x1 + out, v.y0 - out, v.y1 + out, z, z + h, mat)

    def lot_wall(self, x0, x1, y, h=1.0, gate=None, mat="cream", cap="concrete", gate_mat="iron", t=0.18, gate_h=None, side_walls=None):
        """Muro de frente com portao (gate = (centro, largura)); side_walls=(y_fundo) fecha as laterais."""
        gate_h = gate_h or h + 0.2
        if gate:
            gc, gw = gate
            self.box(x0, gc - gw / 2, y - t, y, 0, h, mat, top=cap)
            self.box(gc + gw / 2, x1, y - t, y, 0, h, mat, top=cap)
            self.box(gc - gw / 2 - 0.25, gc - gw / 2, y - t - 0.04, y + 0.04, 0, gate_h + 0.15, mat, top=cap)
            self.box(gc + gw / 2, gc + gw / 2 + 0.25, y - t - 0.04, y + 0.04, 0, gate_h + 0.15, mat, top=cap)
            if self.d:
                n = int(gw / 0.14)
                for i in range(n + 1):
                    x = gc - gw / 2 + (gw - 0.03) * i / n
                    self.box(x, x + 0.03, y - 0.10, y - 0.07, 0.12, gate_h, gate_mat, caps=False)
                self.box(gc - gw / 2, gc + gw / 2, y - 0.11, y - 0.06, 0.25, 0.32, gate_mat)
                self.box(gc - gw / 2, gc + gw / 2, y - 0.11, y - 0.06, gate_h - 0.1, gate_h, gate_mat)
            else:
                self.box(gc - gw / 2, gc + gw / 2, y - 0.10, y - 0.06, 0.1, gate_h, gate_mat)
        else:
            self.box(x0, x1, y - t, y, 0, h, mat, top=cap)
        self.sides["F"] += 1
        if side_walls is not None:
            self.box(x0, x0 + t, y, side_walls, 0, h, mat, top=cap)
            self.box(x1 - t, x1, y, side_walls, 0, h, mat, top=cap)
            self.box(x0, x1, side_walls - t, side_walls, 0, h, mat, top=cap)
            self.sides["L"] += 1
            self.sides["R"] += 1
            self.sides["B"] += 1

    # ---- saida
    def tris(self):
        return sum(len(p) - 2 for _, p in self.polys)

    def build_object(self, name):
        names, verts, faces, mats, uvs = [], [], [], [], []
        for mat, pts in self.polys:
            if mat not in names:
                names.append(mat)
            base = len(verts)
            verts.extend(pts)
            faces.append(tuple(range(base, base + len(pts))))
            mats.append(names.index(mat))
            n = newell(pts)
            if abs(n.z) > 0.9:
                t, bv = Vector((1, 0, 0)), Vector((0, 1, 0))
            else:
                t = Vector((-n.y, n.x, 0)).normalized()
                bv = n.cross(t)
            tex_key = MATS[mat][0]
            tex_w, tex_h = image(tex_key).size if tex_key in TEXTURES else (128, 192)
            along = tex_key == "zinc" and mat in ROOF_ALONG_SLOPE and abs(n.z) > 0.2
            for p in pts:
                pv = Vector(p)
                if along:
                    uvs.append((pv.dot(bv) * DENS / tex_w, pv.dot(t) * DENS / tex_h))
                else:
                    uvs.append((pv.dot(t) * DENS / tex_w, pv.dot(bv) * DENS / tex_h))
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        for m in names:
            mesh.materials.append(material(m))
        uv = mesh.uv_layers.new(name="UVMap")
        for i, uvp in enumerate(uvs):
            uv.data[i].uv = uvp
        for poly, mi in zip(mesh.polygons, mats):
            poly.material_index = mi
            poly.use_smooth = False
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


def finish(b, name):
    """Cria o objeto, centra em X/Y, encosta no chao e devolve (objeto, dimensoes em Godot: x, y, z)."""
    obj = b.build_object(name)
    me = obj.data
    lo = [min(v.co[i] for v in me.vertices) for i in range(3)]
    hi = [max(v.co[i] for v in me.vertices) for i in range(3)]
    for v in me.vertices:
        v.co.x -= (lo[0] + hi[0]) / 2
        v.co.y -= (lo[1] + hi[1]) / 2
        v.co.z -= lo[2]
    me.update()
    return obj, (hi[0] - lo[0], hi[2] - lo[2], hi[1] - lo[1])


def export(obj, path):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True,
                              export_yup=True, export_apply=True, export_image_format="AUTO")
    enforce_gltf_roughness(path)


# ============================================================ CATALOGO
CATALOG = []


def home(group, title):
    def deco(fn):
        CATALOG.append((fn.__name__, group, title, fn))
        return fn
    return deco


def casa_basica(b, v, wall, roof, roof_mat="tile", door_c=None, win_cs=(), back=True, grille=False):
    """Caixa de casa terrea com porta e janelas na frente e janelas em fundos e laterais."""
    b.vbox(v, wall)
    b.box(v.x0 - 0.03, v.x1 + 0.03, v.y0 - 0.03, v.y1 + 0.03, 0, 0.45, "dark")
    door_c = v.cx - v.w * 0.25 if door_c is None else door_c
    b.door(v, "F", door_c)
    for c in win_cs:
        b.window(v, "F", c, kind="grille" if grille else "plain")
    if back:
        b.window(v, "B", v.cx - v.w * 0.2, kind="grille" if grille else "plain")
        b.window(v, "B", v.cx + v.w * 0.2, z0=1.4, w=0.8, h=0.7)
        b.window(v, "L", v.cy, kind="grille" if grille else "plain")
        b.window(v, "R", v.cy - v.d * 0.2)
        b.door(v, "R", v.cy + v.d * 0.25, w=0.85, leaf="iron", step=True)


# ------------------------------------------------------------ pecas de apoio
def facade(b, v, side, floors, n, w=1.1, h=1.2, sill=0.9, fh=3.0, skip=(), z_base=None, **kw):
    """Janelas igualmente espacadas: `floors` andares de altura `fh`, `n` colunas."""
    z_base = v.z0 if z_base is None else z_base
    for f in range(floors):
        for i in range(n):
            if (f, i) not in skip:
                b.window(v, side, v.at(side, (i + 0.5) / n), z0=z_base + f * fh + sill, w=w, h=h, **kw)


def porch(b, v, x0, x1, depth, h=2.55, rise=0.4, post="wood_white", roof="zinc", step=True):
    """Varanda frontal coberta: laje, pilares e uma agua."""
    y0 = v.y0
    b.box(x0, x1, y0 - depth, y0, 0, 0.18, "concrete")
    n = max(2, int((x1 - x0) / 2.4) + 1)
    for i in range(n):
        b.post(x0 + 0.12 + (x1 - x0 - 0.24) * i / (n - 1), y0 - depth + 0.14, 0.18, h, 0.15, post)
    b.shed(Vol(x0, x1, y0 - depth, y0 + 0.02, 0, h), h, rise, roof, fall="F", ov=0.12)
    if step:
        b.box((x0 + x1) / 2 - 0.7, (x0 + x1) / 2 + 0.7, y0 - depth - 0.3, y0 - depth, 0, 0.09, "concrete")


def side_stairs(b, side, edge, a0, a1, z_top, w=1.1, n=15, mat="concrete"):
    """Escada colada na parede lateral (side L ou R), subindo de a0 ate a1 (eixo y) com patamar no topo."""
    for i in range(n):
        lo = a0 + (a1 - a0) * i / n
        zt = z_top * (i + 1) / n
        if side == "R":
            b.box(edge, edge + w, lo, a1, 0, zt, mat)
        else:
            b.box(edge - w, edge, lo, a1, 0, zt, mat)
    x0, x1 = (edge, edge + w) if side == "R" else (edge - w, edge)
    b.box(x0, x1, a1, a1 + 1.3, z_top - 0.15, z_top, mat)
    for yy in (a1 + 1.2,):
        b.post(x0 + 0.08 if side == "R" else x1 - 0.08, yy, 0, z_top - 0.15, 0.14, mat)
        b.post(x1 - 0.08 if side == "R" else x0 + 0.08, yy, 0, z_top - 0.15, 0.14, mat)
    out = x1 - 0.04 if side == "R" else x0
    b.box(out, out + 0.04, a0, a1 + 1.3, z_top, z_top + 1.0, "iron", caps=True)
    b.sides[side] += 1


def fence(b, x0, y0, x1, y1, style="wall", h=1.0, mat="cream", gates=(), side="F", t=0.16, gate_mat="iron"):
    """Muro, gradil, tabuas ou arame ao longo de um eixo, com portoes (centro, largura)."""
    hor = abs(y1 - y0) < 1e-6
    a0, a1 = (min(x0, x1), max(x0, x1)) if hor else (min(y0, y1), max(y0, y1))
    fixed = y0 if hor else x0
    cuts = sorted((c - w / 2, c + w / 2) for c, w in gates)
    spans, cur = [], a0
    for lo, hi in cuts:
        spans.append((cur, lo))
        cur = hi
    spans.append((cur, a1))

    def bx(lo, hi, z0, z1, m, th=t, top=None):
        if hor:
            b.box(lo, hi, fixed - th / 2, fixed + th / 2, z0, z1, m, top=top)
        else:
            b.box(fixed - th / 2, fixed + th / 2, lo, hi, z0, z1, m, top=top)

    def bars(lo, hi, z0, z1, pitch=0.14):
        n = max(1, int((hi - lo) / pitch))
        for i in range(n + 1):
            p = lo + (hi - lo - 0.03) * i / n
            bx(p, p + 0.03, z0, z1, "iron", 0.03)

    for lo, hi in spans:
        if hi - lo < 0.05:
            continue
        if style == "wall":
            bx(lo, hi, 0, h, mat, top="concrete")
            if h > 2.0 and b.d:
                bx(lo, hi, h, h + 0.22, "iron", 0.04)
        elif style == "grille":
            bx(lo, hi, 0, 0.55, mat, top="concrete")
            if b.d:
                bars(lo, hi, 0.55, h - 0.08)
                bx(lo, hi, h - 0.08, h, "iron", 0.05)
                bx(lo, hi, 0.6, 0.66, "iron", 0.05)
            else:
                bx(lo, hi, 0.55, h, "iron", 0.04)
            k = max(1, int((hi - lo) / 2.6))
            for i in range(k + 1):
                p = lo + (hi - lo) * i / k
                bx(p - 0.1, p + 0.1, 0, h + 0.1, mat, 0.22, top="concrete")
        elif style == "board":
            bx(lo, hi, 0, h, "wood", 0.06)
        elif style == "wire":
            k = max(1, int((hi - lo) / 2.2))
            for i in range(k + 1):
                p = lo + (hi - lo) * i / k
                bx(p - 0.04, p + 0.04, 0, h, "wood_dark", 0.08)
            if b.d:
                for zz in (0.3, 0.6, 0.9, 1.2):
                    if zz < h:
                        bx(lo, hi, zz, zz + 0.015, "iron", 0.015)
            else:
                bx(lo, hi, 0.2, h - 0.1, "zinc_old", 0.02)
    for lo, hi in cuts:
        ph = h + 0.35
        bx(lo - 0.22, lo, 0, ph, mat, 0.3, top="concrete")
        bx(hi, hi + 0.22, 0, ph, mat, 0.3, top="concrete")
        if b.d:
            bars(lo + 0.02, hi - 0.02, 0.14, h + 0.1)
            bx(lo, hi, 0.14, 0.24, gate_mat, 0.05)
            bx(lo, hi, h + 0.02, h + 0.1, gate_mat, 0.05)
        else:
            bx(lo, hi, 0.12, h + 0.1, gate_mat, 0.05)
    b.sides[side] += 1


def ground(b, x0, x1, y0, y1, mat="sand", h=0.06):
    b.box(x0, x1, y0, y1, 0, h, mat)


def lawn(b, x0, x1, y0, y1, h=0.09):
    b.box(x0, x1, y0, y1, 0.05, h, "lawn")


def path_to(b, x0, x1, y0, y1, h=0.1):
    b.box(x0, x1, y0, y1, 0.05, h, "paver")


def tanque_lavar(b, x, y):
    """Area de servico: tanque de lavar com cobertura simples de zinco."""
    b.box(x - 0.4, x - 0.25, y - 0.3, y + 0.3, 0, 0.62, "concrete")
    b.box(x + 0.25, x + 0.4, y - 0.3, y + 0.3, 0, 0.62, "concrete")
    b.box(x - 0.45, x + 0.45, y - 0.34, y + 0.34, 0.62, 0.92, "concrete")
    if b.d:
        for dx in (-0.85, 0.85):
            for dy in (-0.7, 0.7):
                b.post(x + dx, y + dy, 0, 2.1, 0.08, "iron")
    b.shed(Vol(x - 0.85, x + 0.85, y - 0.7, y + 0.7, 0, 2.1), 2.1, 0.22, "zinc_old", fall="F", ov=0.15, thick=0.05)


def clothesline(b, x0, x1, y, z=1.95, cloth=("white", "blue", "rose", "yellow")):
    if not b.d:
        b.box(x0, x1, y - 0.01, y + 0.01, z - 0.7, z, "white")
        return
    b.post(x0, y, 0, z + 0.2, 0.06, "iron")
    b.post(x1, y, 0, z + 0.2, 0.06, "iron")
    b.box(x0, x1, y - 0.01, y + 0.01, z + 0.15, z + 0.17, "iron")
    k = int((x1 - x0) / 0.9)
    for i in range(k):
        xa = x0 + 0.35 + i * (x1 - x0 - 0.7) / max(1, k)
        b.box(xa, xa + 0.55, y - 0.012, y + 0.012, z - 0.55, z + 0.15, cloth[i % len(cloth)])


def tree(b, x, y, h=4.4, r=1.7):
    b.cyl(x, y, 0, h * 0.55, 0.2, "wood_dark", n=8)
    b.cyl(x, y, h * 0.42, h * 0.78, r, "leaf", n=10)
    b.cyl(x, y, h * 0.70, h * 0.92, r * 0.72, "leaf", n=10)
    b.cone(x, y, h * 0.92, r * 0.5, h * 0.14, "leaf", n=10)


def planter(b, x0, x1, y0, y1, h=0.45):
    b.box(x0, x1, y0, y1, 0, h, "brick_dark")
    b.box(x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, h - 0.02, h + 0.05, "lawn")


def shrub(b, x, y, r=0.45):
    b.cyl(x, y, 0, r * 1.3, r, "leaf", n=8)


def boarded(b, v, side, c, z0=1.0, w=1.1, h=1.2):
    """Abertura tapada com tabuas (casa abandonada)."""
    b.sides[side] += 1
    b.box_on(v, side, c, z0 - 0.05, w + 0.2, h + 0.1, 0.03, "burnt")
    for i, off in enumerate((0.0, 0.38, 0.78)):
        b.box_on(v, side, c + (i - 1) * 0.04, z0 + off, w + 0.3, 0.22, 0.07, "wood_dark")


def column(b, x, y, z0, z1, r=0.3, mat="trim_white"):
    b.cyl(x, y, z0, z1, r, mat, n=12)
    b.box(x - r * 1.3, x + r * 1.3, y - r * 1.3, y + r * 1.3, z0, z0 + 0.22, mat)
    b.box(x - r * 1.3, x + r * 1.3, y - r * 1.3, y + r * 1.3, z1 - 0.2, z1, mat)


def roof_extras(b, x, y, z, tank=True, antenna=True):
    if tank:
        b.tank(x, y, z, r=0.75, h=1.0, stilts=0.55)
    if antenna:
        b.antenna(x + 2.0, y + 0.2, z)


# ============================================================ CASAS E PERIFERIA
@home("casa", "Casa simples de duas aguas com varanda")
def res_casa_simples_empena(b):
    v = Vol(0, 8, 0, 9, 0, 2.9)
    casa_basica(b, v, "cream", None, door_c=2.0, win_cs=(5.4,))
    b.window(v, "F", 7.2, w=0.7, h=0.9, z0=1.3)
    porch(b, v, 0.4, 6.4, 1.8)
    b.gable(v, 2.9, 0.42, "zinc", "cream", along="x", ov=0.4)
    b.box(6.0, 6.55, 5.5, 6.05, 2.5, 4.9, "brick_dark")


@home("casa", "Casa em L com varanda na reentrancia e telhado de quatro aguas")
def res_casa_l_quatro_aguas(b):
    main = Vol(0, 11, 0, 6.5, 0, 2.9)
    wing = Vol(0, 5.2, -3.6, 3.0, 0, 2.9)
    b.vbox(main, "ocre")
    b.vbox(wing, "ocre")
    for vv in (main, wing):
        b.box(vv.x0 - 0.03, vv.x1 + 0.03, vv.y0 - 0.03, vv.y1 + 0.03, 0, 0.4, "dark")
    b.window(wing, "F", 1.5, w=1.3)
    b.window(wing, "F", 3.7, w=1.3)
    b.window(wing, "L", -0.5)
    b.window(wing, "L", 1.5, w=0.8, h=0.8, z0=1.3)
    b.window(wing, "R", -1.8, w=1.0)
    b.door(main, "F", 6.7)
    b.window(main, "F", 9.6, w=1.4)
    porch(b, main, 5.4, 11.0, 1.7, post="wood_dark", roof="tile")
    b.window(main, "R", 2.2)
    b.window(main, "R", 4.6, w=0.8, h=0.8, z0=1.3)
    b.window(main, "B", 2.2)
    b.window(main, "B", 5.6, w=0.8, h=0.7, z0=1.5)
    b.window(main, "B", 8.8)
    b.hip(main, 2.9, 0.5, "tile", ov=0.45)
    b.gable(wing, 2.9, 0.55, "tile", "ocre", along="y", ov=0.4, oe=0.2)


@home("casa", "Casa de periferia em tijolo aparente com laje, caixa d'agua e ferragem")
def res_periferia_tijolo_laje(b):
    v = Vol(0, 6, 0, 10, 0, 2.8)
    b.vbox(v, "brick")
    b.box(-0.1, 6.1, -0.1, 10.1, 2.8, 3.0, "concrete")
    for x in (-0.02, 5.77):
        for y in (-0.02, 9.77):
            b.box(x, x + 0.25, y, y + 0.25, 0, 2.8, "concrete")
    b.window(v, "F", 4.3, w=1.0, kind="grille")
    b.door(v, "F", 1.6, leaf="iron")
    b.wall_item(v, "F", 5.5, 1.1, 0.4, 0.55, 0.1, "concrete")
    b.window(v, "L", 3.0, w=0.8, h=0.8, kind="grille")
    b.window(v, "L", 7.0, w=0.8, h=0.8, kind="grille")
    b.window(v, "R", 3.0, w=1.0, kind="grille")
    b.door(v, "R", 7.5, leaf="iron", w=0.85)
    b.window(v, "B", 2.0, w=0.8, h=0.8, kind="grille")
    b.window(v, "B", 4.5, w=0.8, h=0.7, z0=1.5, kind="grille")
    b.box(-0.1, 6.1, -0.1, 0.12, 3.0, 3.3, "brick")
    b.box(-0.1, 0.12, 0.12, 10.1, 3.0, 3.3, "brick")
    if b.d:
        for x, y in ((0.1, 0.1), (5.9, 0.1), (0.1, 9.9), (5.9, 9.9), (3.0, 9.9)):
            b.post(x, y, 3.0, 4.1, 0.03, "iron")
    b.tank(1.5, 7.2, 3.0, r=0.8, h=1.1, stilts=0.5)


@home("casa", "Casa de madeira sobre pilotis com escada e deck frontal")
def res_casa_madeira_palafita(b):
    v = Vol(0, 8, 0, 7, 0.7, 3.5)
    for x in (0.2, 4.0, 7.8):
        for y in (0.2, 3.5, 6.8):
            b.post(x, y, 0, 0.7, 0.2, "concrete")
    b.box(-0.05, 8.05, -0.05, 7.05, 0.6, 0.72, "wood_dark")
    b.vbox(v, "wood_white")
    b.box(-0.02, 8.02, -1.7, 0.0, 0.6, 0.72, "wood_dark")
    b.balcony(Vol(0, 8, 0, 7, 0.7, 3.5), "F", -0.02, 8.02, 0.72, depth=1.7, rail="iron", slab="wood_dark", h=0.95)
    b.stairs("F", -1.7, 4.0, 1.4, 0.72, n=4, tread=0.3, mat="wood_dark")
    b.door(v, "F", 2.2, z0=0.72, step=False)
    b.window(v, "F", 5.4, z0=1.75, w=1.2, kind="shutters")
    b.window(v, "L", 2.0, z0=1.75, kind="shutters")
    b.window(v, "L", 5.0, z0=1.75, kind="shutters")
    b.window(v, "R", 2.5, z0=1.75, kind="shutters")
    b.door(v, "R", 5.5, z0=0.72, w=0.85, step=False)
    b.window(v, "B", 2.0, z0=1.75, kind="shutters")
    b.window(v, "B", 6.0, z0=1.75, w=1.0)
    b.gable(v, 3.5, 0.5, "zinc_old", "wood_white", along="x", ov=0.5, oe=0.35)


@home("casa", "Casa com edicula de zinco e quintal com area de servico")
def res_casa_edicula_zinco(b):
    ground(b, -1.2, 9.4, -3.2, 14.2)
    house = Vol(0, 7, 0, 8, 0, 2.9)
    b.vbox(house, "blue")
    b.box(-0.03, 7.03, -0.03, 8.03, 0, 0.4, "dark")
    b.door(house, "F", 1.8)
    b.window(house, "F", 4.4, w=1.3)
    b.window(house, "F", 6.1, w=0.7, h=0.9, z0=1.3)
    b.window(house, "L", 2.5)
    b.window(house, "L", 5.8, w=0.8, h=0.8, z0=1.3)
    b.window(house, "R", 2.5)
    b.gable(house, 2.9, 0.5, "tile", "blue", along="y", ov=0.4)
    ed = Vol(0.6, 6.4, 8.0, 11.6, 0, 2.4)
    b.vbox(ed, "wood_dark")
    b.door(ed, "B", 1.6, w=0.85, leaf="zinc_rust", step=False)
    b.window(ed, "B", 4.4, w=1.0, h=0.9, z0=1.2)
    b.window(ed, "L", 9.8, w=0.9, h=0.8, z0=1.2)
    b.shed(ed, 2.4, 0.55, "zinc_rust", fall="B", ov=0.35)
    b.window(house, "B", 4.5, w=1.0)
    fence(b, -1.2, -3.2, 9.4, -3.2, "wall", 0.95, "cream", gates=[(5.5, 2.4)], side="F")
    fence(b, -1.2, -3.2, -1.2, 14.2, "board", 1.6, side="L")
    fence(b, 9.4, -3.2, 9.4, 14.2, "board", 1.6, side="R")
    fence(b, -1.2, 14.2, 9.4, 14.2, "wire", 1.5, side="B")
    path_to(b, 1.2, 2.4, -3.1, -0.4)
    tanque_lavar(b, 8.3, 4.2)
    clothesline(b, 7.4, 8.9, 6.6)
    clothesline(b, 7.4, 8.9, 8.2)


@home("casa", "Casa de laje com segundo pavimento inacabado e ferragem de espera")
def res_casa_laje_ferragem(b):
    v = Vol(0, 6.5, 0, 9, 0, 2.9)
    b.vbox(v, "gray")
    b.box(-0.1, 6.6, -0.1, 9.1, 2.9, 3.1, "concrete")
    b.door(v, "F", 1.6, leaf="iron")
    b.window(v, "F", 4.4, w=1.3, kind="grille")
    b.window(v, "L", 3.0, kind="grille")
    b.window(v, "L", 6.5, w=0.8, h=0.8, kind="grille")
    b.window(v, "R", 3.0, kind="grille")
    b.window(v, "B", 2.2, kind="grille")
    b.window(v, "B", 4.8, w=0.8, h=0.7, z0=1.5, kind="grille")
    for x, y in ((0.12, 0.12), (3.25, 0.12), (6.38, 0.12), (0.12, 4.5), (6.38, 4.5), (0.12, 8.88), (3.25, 8.88), (6.38, 8.88)):
        b.post(x, y, 3.1, 5.9, 0.24, "concrete")
        if b.d:
            for dx in (-0.06, 0.06):
                b.post(x + dx, y, 5.9, 6.9, 0.025, "iron")
    b.box(0, 6.5, 8.78, 9.0, 3.1, 4.7, "brick")
    b.box(6.28, 6.5, 4.5, 9.0, 3.1, 4.7, "brick")
    b.box(0, 0.22, 6.0, 9.0, 3.1, 4.7, "brick")
    b.box(-0.1, 6.6, 4.5, 9.1, 5.9, 6.1, "concrete")
    b.sides["F"] += 1
    side_stairs(b, "L", 0.0, 1.2, 5.9, 3.1, w=1.0, n=17)
    b.door(Vol(0, 6.5, 0, 9, 3.1, 5.9), "L", 6.55, w=0.85, z0=3.1, leaf="iron", step=False)


@home("casa", "Casa de esquina com muro alto, portao de garagem e guarita")
def res_casa_esquina_muro_alto(b):
    ground(b, -2.4, 11.4, -3.2, 11.2)
    v = Vol(0, 9, 0, 8, 0, 3.0)
    b.vbox(v, "terra")
    b.box(-0.03, 9.03, -0.03, 8.03, 0, 0.45, "dark")
    b.door(v, "F", 2.0, w=1.0)
    b.window(v, "F", 5.0, w=1.5, kind="grille")
    b.window(v, "F", 7.7, w=1.0, kind="grille")
    b.window(v, "L", 2.5, kind="grille")
    b.window(v, "L", 5.8, w=0.8, h=0.8, kind="grille")
    b.window(v, "R", 2.5, kind="grille")
    b.window(v, "R", 5.5, w=0.9, h=1.0, kind="grille")
    b.window(v, "B", 2.5)
    b.window(v, "B", 6.0, w=0.8, h=0.7, z0=1.5)
    b.gable(v, 3.0, 0.45, "tile", "terra", along="x", ov=0.45, oe=0.3)
    fence(b, -2.4, -3.2, 11.4, -3.2, "wall", 2.4, "cream", gates=[(8.9, 3.2), (-0.2, 1.1)], side="F")
    fence(b, -2.4, -3.2, -2.4, 11.2, "wall", 2.4, "cream", side="L")
    fence(b, 11.4, -3.2, 11.4, 11.2, "wall", 2.4, "cream", side="R")
    fence(b, -2.4, 11.2, 11.4, 11.2, "wall", 2.4, "cream", side="B")
    for x in (-2.4, 11.4):
        b.box(x - 0.2, x + 0.2, -3.4, -3.0, 0, 2.9, "terra", top="concrete")
        b.box(x - 0.14, x + 0.14, -3.34, -3.06, 2.9, 3.15, "trim_white", top="trim_white")


@home("casa", "Casa com garagem aberta (carport) de laje e jardim frontal")
def res_casa_carport(b):
    house = Vol(4, 12, 0, 8, 0, 3.0)
    b.vbox(house, "gray")
    b.box(3.97, 12.03, -0.03, 8.03, 0, 0.4, "dark")
    b.door(house, "F", 6.0, w=1.0, glass=True)
    b.window(house, "F", 9.0, w=2.0, h=1.3)
    b.window(house, "F", 11.1, w=0.7, h=0.9, z0=1.3)
    b.window(house, "R", 2.5)
    b.window(house, "R", 5.6, w=0.8, h=0.8, z0=1.3)
    b.window(house, "B", 6.0)
    b.window(house, "B", 10.0, w=1.2)
    b.gable(house, 3.0, 0.32, "zinc", "gray", along="x", ov=0.4, oe=0.3)
    b.box(-4, 4, -1, 7, 0, 0.12, "concrete")
    for x in (-3.8, 3.8):
        for y in (-0.8, 6.8):
            b.post(x, y, 0.12, 2.8, 0.22, "concrete")
    cp = Vol(-4, 4, -1, 7, 0, 2.8)
    b.flat_roof(cp, 0.22, "concrete", "trim_white", thick=0.24, pw=0.18)
    b.box(3.7, 4.0, 3.0, 7.0, 0.12, 2.8, "brick_dark")
    b.window(house, "L", 3.0, w=1.0, h=1.0)
    b.sides["L"] += 1
    planter(b, -4, -0.5, -3.2, -2.5)
    planter(b, 5, 12, -2.4, -1.7)
    shrub(b, -2.0, -2.85)
    shrub(b, 8.5, -2.05)


@home("casa", "Casa estreita com platibanda, fundos livres e varal")
def res_casa_estreita_quintal(b):
    ground(b, -0.4, 5.0, -2.4, 17.2)
    v = Vol(0, 4.6, 0, 8, 0, 2.9)
    b.vbox(v, "rose")
    b.box(-0.03, 4.63, -0.03, 8.03, 0, 0.4, "dark")
    b.flat_roof(v, 0.45, "concrete", "trim_white", thick=0.18)
    b.door(v, "F", 1.1)
    b.window(v, "F", 3.4, w=1.2, kind="grille")
    b.window(v, "L", 2.0, w=0.9, z0=1.3, h=0.8)
    b.window(v, "L", 5.5, w=0.9, z0=1.3, h=0.8)
    b.window(v, "R", 2.0)
    b.door(v, "B", 1.1, w=0.9, leaf="iron")
    b.window(v, "B", 3.5, w=1.0)
    b.box(3.0, 4.2, 8.0, 9.0, 0.0, 0.09, "concrete")
    fence(b, -0.4, -2.4, 5.0, -2.4, "grille", 1.5, "cream", gates=[(1.1, 1.1)], side="F")
    fence(b, -0.4, -2.4, -0.4, 17.2, "wall", 1.8, "cream", side="L")
    fence(b, 5.0, -2.4, 5.0, 17.2, "wall", 1.8, "cream", side="R")
    fence(b, -0.4, 17.2, 5.0, 17.2, "wire", 1.4, side="B")
    tanque_lavar(b, 1.0, 9.7)
    clothesline(b, 0.7, 4.3, 12.0)
    tree(b, 3.5, 15.0, h=4.8, r=1.6)
    lawn(b, 0.0, 2.6, 13.4, 16.8)


@home("casa", "Casa de tabua e zinco com caixa d'agua elevada")
def res_casa_tabua_zinco(b):
    v = Vol(0, 5.5, 0, 6.5, 0, 2.6)
    b.box(0, 5.5, 0, 6.5, 0, 1.5, "wood_dark")
    b.box(0, 5.5, 0, 6.5, 1.5, 2.6, "zinc_old", top="zinc_old")
    b.box(-0.04, 5.54, -0.04, 6.54, 0, 0.3, "concrete")
    b.door(v, "F", 1.3, w=0.9)
    b.window(v, "F", 3.8, w=1.0, h=0.9, kind="shutters")
    b.window(v, "L", 3.2, w=0.9, h=0.9, kind="shutters")
    b.window(v, "R", 3.2, w=0.9, h=0.9, kind="shutters")
    b.window(v, "B", 2.7, w=0.8, h=0.8, z0=1.2)
    b.shed(v, 2.6, 0.7, "zinc_rust", fall="B", ov=0.4)
    b.tank(6.6, 1.2, 0, r=0.6, h=1.0, stilts=1.6)
    b.box(5.5, 6.9, 1.0, 1.4, 1.5, 1.6, "iron")
    b.box(5.5, 5.62, 4.6, 6.4, 0, 1.1, "wood")
    b.box(-0.6, 0.0, 4.4, 6.4, 0, 0.9, "wood")


# ============================================================ SOBRADOS
@home("sobrado", "Sobrado de empena frontal com garagem e sacada")
def res_sobrado_empena_sacada(b):
    lo = Vol(0, 7.5, 0, 11, 0, 3.0)
    up = Vol(0, 7.5, 0, 11, 3.0, 6.0)
    b.vbox(lo, "cream")
    b.vbox(up, "teal")
    b.box(-0.03, 7.53, -0.03, 11.03, 0, 0.45, "dark")
    b.band(lo, 2.93, 0.14)
    b.garage(lo, "F", 1.8)
    b.door(lo, "F", 4.7)
    b.window(lo, "F", 6.5, w=0.9, h=1.0)
    b.balcony(up, "F", 0.3, 7.2, 3.0, depth=1.4, rail="iron")
    b.window(up, "F", 2.0, z0=3.15, w=1.5, h=2.0, kind="slide")
    b.window(up, "F", 5.2, z0=3.15, w=1.5, h=2.0, kind="slide")
    facade(b, lo, "L", 1, 2, w=1.0)
    facade(b, up, "L", 1, 3, w=1.0, z_base=3.0)
    facade(b, lo, "R", 1, 2, w=1.0)
    facade(b, up, "R", 1, 3, w=1.0, z_base=3.0)
    b.door(lo, "B", 2.0, w=0.9, leaf="iron")
    b.window(lo, "B", 5.0, w=1.2)
    facade(b, up, "B", 1, 3, w=1.0, z_base=3.0)
    b.gable(up, 6.0, 0.55, "tile", "teal", along="y", ov=0.4, oe=0.35)


@home("sobrado", "Sobrado de quatro aguas com sacada corrida sobre pilares")
def res_sobrado_quatro_aguas_corrida(b):
    v = Vol(0, 9, 0, 9, 0, 6.0)
    b.vbox(Vol(0, 9, 0, 9, 0, 3.0), "sand")
    b.vbox(Vol(0, 9, 0, 9, 3.0, 6.0), "white")
    b.box(-0.03, 9.03, -0.03, 9.03, 0, 0.45, "dark")
    b.balcony(v, "F", -1.2, 9.0, 3.0, depth=1.5, rail="iron", slab="concrete")
    b.balcony(v, "L", 0.0, 9.0, 3.0, depth=1.2, rail="iron")
    for x in (-1.0, 1.9, 4.8, 7.7, 8.9):
        b.post(x, -1.38, 0, 2.84, 0.22, "trim_white")
    for y in (2.0, 5.0, 8.8):
        b.post(-1.1, y, 0, 2.84, 0.22, "trim_white")
    b.door(v, "F", 4.5, w=1.6, h=2.2, step=True)
    b.window(v, "F", 1.6, w=1.4)
    b.window(v, "F", 7.5, w=1.4)
    for c in (1.6, 4.5, 7.4):
        b.window(v, "F", c, z0=3.1, w=1.5, h=2.1, kind="slide")
    b.window(v, "L", 2.0, w=1.2)
    b.window(v, "L", 6.5, z0=3.1, w=1.2, h=2.1, kind="slide")
    b.window(v, "R", 2.5)
    b.window(v, "R", 6.5)
    facade(b, v, "R", 1, 2, z_base=3.0, w=1.0)
    facade(b, v, "B", 2, 3, w=1.2)
    b.hip(v, 6.0, 0.5, "tile_old", ov=0.45)


@home("sobrado", "Sobrado estreito com fachada de platibanda e garagem")
def res_sobrado_estreito_platibanda(b):
    v = Vol(0, 5.2, 0, 14, 0, 6.2)
    b.vbox(Vol(0, 5.2, 0, 14, 0, 3.1), "ocre")
    b.vbox(Vol(0, 5.2, 0, 14, 3.1, 6.2), "ocre")
    b.box(-0.03, 5.23, -0.03, 14.03, 0, 0.5, "dark")
    b.flat_roof(v, 0.5, "concrete", "trim_white", thick=0.16)
    b.box(-0.08, 5.28, -0.08, 0.3, 6.2, 7.5, "ocre")
    b.box(0.5, 4.7, -0.14, 0.34, 6.6, 7.2, "trim_white")
    b.box(-0.14, 5.34, -0.14, 0.36, 6.05, 6.3, "trim_white")
    b.box(-0.14, 5.34, -0.14, 0.36, 7.4, 7.6, "trim_white")
    b.garage(v, "F", 1.5, w=2.4)
    b.door(v, "F", 3.7, w=0.9)
    b.window(v, "F", 4.7, w=0.5, h=1.6, z0=0.7)
    b.balcony(v, "F", 0.2, 5.0, 3.1, depth=0.9, rail="iron")
    b.window(v, "F", 2.6, z0=3.25, w=3.2, h=2.0, kind="grille")
    facade(b, v, "L", 2, 3, w=0.9, h=1.0, sill=1.3, fh=3.1)
    facade(b, v, "R", 2, 3, w=0.9, h=1.0, sill=1.3, fh=3.1)
    b.door(v, "B", 1.4, w=0.9, leaf="iron")
    b.window(v, "B", 3.6, w=1.0)
    b.window(v, "B", 2.6, z0=4.4, w=2.0)
    b.tank(2.6, 9.5, 6.7, r=0.8, h=1.1, stilts=0.4)
    b.antenna(1.0, 6.0, 6.7)


@home("sobrado", "Sobrado com escada externa lateral e quarto de aluguel")
def res_sobrado_escada_externa(b):
    v = Vol(0, 6, 0, 9, 0, 6.0)
    b.vbox(Vol(0, 6, 0, 9, 0, 3.0), "gray")
    b.vbox(Vol(0, 6, 0, 9, 3.0, 6.0), "yellow")
    b.box(-0.03, 6.03, -0.03, 9.03, 0, 0.4, "dark")
    b.band(Vol(0, 6, 0, 9, 0, 3.0), 2.93, 0.14, mat="concrete")
    b.door(v, "F", 1.4)
    b.window(v, "F", 3.9, w=1.4)
    b.window(v, "F", 3.0, z0=3.9, w=2.4, h=1.2, kind="slide")
    b.balcony(v, "F", 0.6, 5.4, 3.0, depth=0.8, rail="iron")
    b.window(v, "L", 2.5)
    b.window(v, "L", 6.0)
    b.window(v, "L", 2.5, z0=3.9, w=1.0)
    b.window(v, "L", 6.0, z0=3.9, w=1.0)
    side_stairs(b, "R", 6.0, 0.8, 5.2, 3.0, w=1.1, n=15)
    b.door(Vol(0, 6, 0, 9, 3.0, 6.0), "R", 6.45, w=0.9, z0=3.0, step=False)
    b.window(v, "R", 8.0, z0=3.9, w=0.9, h=1.0)
    b.window(v, "R", 3.0, z0=3.9, w=1.0)
    b.door(v, "B", 1.4, w=0.9, leaf="iron")
    b.window(v, "B", 4.2, w=1.2)
    facade(b, v, "B", 1, 2, z_base=3.0, w=1.0)
    b.gable(v, 6.0, 0.38, "zinc", "yellow", along="x", ov=0.4, oe=0.25)


@home("sobrado", "Sobrado recuado com jardim frontal, gradil e fundos livres")
def res_sobrado_recuado_jardim(b):
    ground(b, -1.6, 9.6, -5.6, 14.0)
    v = Vol(0, 8, 0, 10, 0, 6.0)
    b.vbox(Vol(0, 8, 0, 10, 0, 3.0), "white")
    b.vbox(Vol(0, 8, 0, 10, 3.0, 6.0), "rose")
    b.box(-0.03, 8.03, -0.03, 10.03, 0, 0.45, "dark")
    b.band(Vol(0, 8, 0, 10, 0, 3.0), 2.93, 0.16)
    b.hip(v, 6.0, 0.4, "tile", ov=0.55)
    b.door(v, "F", 2.2, w=1.0, glass=True)
    b.window(v, "F", 4.7, w=1.6, kind="shutters")
    b.garage(v, "F", 6.7, w=2.0, h=2.1)
    b.balcony(v, "F", 0.4, 5.6, 3.0, depth=1.2, rail="iron")
    b.window(v, "F", 1.6, z0=3.15, w=1.2, h=2.0, kind="slide")
    b.window(v, "F", 4.2, z0=3.15, w=1.5, h=2.0, kind="slide")
    b.window(v, "F", 6.8, z0=3.9, w=1.2, h=1.1)
    facade(b, v, "L", 2, 3, w=1.0, sill=1.0)
    facade(b, v, "R", 2, 3, w=1.0, sill=1.0)
    b.door(v, "B", 5.5, w=0.9, step=True, leaf="iron")
    b.window(v, "B", 2.0, w=1.4)
    facade(b, v, "B", 1, 3, w=1.0, z_base=3.0)
    fence(b, -1.6, -5.6, 9.6, -5.6, "grille", 1.7, "white", gates=[(6.7, 3.0), (1.6, 1.0)], side="F")
    fence(b, -1.6, -5.6, -1.6, 14.0, "wall", 1.8, "white", side="L")
    fence(b, 9.6, -5.6, 9.6, 14.0, "wall", 1.8, "white", side="R")
    fence(b, -1.6, 14.0, 9.6, 14.0, "wall", 1.8, "white", side="B")
    path_to(b, 1.1, 2.3, -5.5, -0.2)
    path_to(b, 5.7, 7.7, -5.5, 0.0)
    lawn(b, -1.4, 0.8, -5.4, -0.5)
    lawn(b, 2.6, 5.5, -5.4, -0.5)
    planter(b, -1.4, 0.6, -2.0, -1.2)
    shrub(b, 3.5, -3.0)
    shrub(b, 4.6, -4.2)
    tree(b, 7.4, 12.0, h=4.6, r=1.5)
    lawn(b, 0.0, 9.4, 10.6, 13.8)


# ============================================================ GEMINADAS E VILAS
@home("geminada", "Casas geminadas em par espelhado com muro baixo e portao individual")
def res_geminada_par(b):
    ground(b, -0.4, 11.4, -3.2, 9.4)
    a = Vol(0, 5.5, 0, 9, 0, 2.9)
    c = Vol(5.5, 11, 0, 9, 0, 2.9)
    b.vbox(a, "cream")
    b.vbox(c, "terra")
    b.box(-0.03, 11.03, -0.03, 9.03, 0, 0.4, "dark")
    b.box(5.3, 5.7, -0.12, 0.1, 0, 3.4, "trim_white")
    for (u, x_door, x_win, name) in ((a, 4.3, 1.5, "a"), (c, 6.7, 9.5, "c")):
        b.door(u, "F", x_door, w=0.95)
        b.window(u, "F", x_win, w=1.3)
        b.window(u, "B", u.cx, w=1.2)
        b.window(u, "B", u.cx + (1.4 if name == "a" else -1.4), w=0.7, h=0.7, z0=1.5)
        b.gable(u, 2.9, 0.5, "tile", u is a and "cream" or "terra", along="y", ov=0.3, oe=0.25)
    b.window(a, "L", 3.0)
    b.window(a, "L", 6.5, w=0.8, h=0.8, z0=1.3)
    b.window(c, "R", 3.0)
    b.window(c, "R", 6.5, w=0.8, h=0.8, z0=1.3)
    fence(b, -0.4, -3.2, 11.4, -3.2, "wall", 0.95, "cream", gates=[(4.3, 1.0), (6.7, 1.0)], side="F")
    fence(b, 5.5, -3.2, 5.5, -0.1, "wall", 0.95, "cream", side="F")
    fence(b, -0.4, -3.2, -0.4, -0.1, "wall", 0.95, "cream", side="L")
    fence(b, 11.4, -3.2, 11.4, -0.1, "wall", 0.95, "cream", side="R")
    path_to(b, 3.8, 4.8, -3.1, -0.1)
    path_to(b, 6.2, 7.2, -3.1, -0.1)
    shrub(b, 1.6, -1.8)
    shrub(b, 9.4, -1.8)


@home("geminada", "Fileira de quatro casas com alturas e coberturas alternadas")
def res_geminada_fileira4(b):
    cols = ["cream", "ocre", "green", "rose"]
    for i in range(4):
        x0 = i * 4.2
        v = Vol(x0, x0 + 4.2, 0, 8.5, 0, 2.9 + (0.45 if i % 2 else 0.0))
        b.vbox(v, cols[i])
        b.box(x0 - 0.02 if i == 0 else x0, x0 + 4.22 if i == 3 else x0 + 4.2, -0.03, 8.53, 0, 0.4, "dark")
        dc = x0 + (1.0 if i % 2 == 0 else 3.2)
        wc = x0 + (3.0 if i % 2 == 0 else 1.2)
        b.door(v, "F", dc, w=0.9)
        b.window(v, "F", wc, w=1.0, h=1.1)
        b.window(v, "B", x0 + 2.1, w=1.1)
        if i % 2:
            b.flat_roof(v, 0.5, "concrete", "trim_white", thick=0.16)
        else:
            b.shed(v, v.z1, 0.5, "tile", fall="F" if i == 0 else "B", ov=0.25)
    b.window(Vol(0, 4.2, 0, 8.5, 0, 2.9), "L", 3.0)
    b.window(Vol(0, 4.2, 0, 8.5, 0, 2.9), "L", 6.2, w=0.8, h=0.8, z0=1.3)
    last = Vol(12.6, 16.8, 0, 8.5, 0, 3.35)
    b.window(last, "R", 3.0)
    b.window(last, "R", 6.2, w=0.8, h=0.8, z0=1.3)
    for i in range(4):
        x0 = i * 4.2
        b.wall_item(Vol(x0, x0 + 4.2, 0, 8.5, 0, 2.9), "F", x0 + (1.8 if i % 2 == 0 else 2.4), 1.2, 0.35, 0.45, 0.1, "concrete")


@home("geminada", "Vila com dois blocos de casas voltadas para um corredor interno")
def res_vila_corredor(b):
    ground(b, 5.0, 8.0, 0, 12.0, "concrete", 0.05)
    b.box(6.35, 6.65, 0, 12.0, 0.04, 0.07, "dark")
    cols = ["cream", "ocre", "rose"]
    for i in range(3):
        y0 = i * 4.0
        l = Vol(0, 5, y0, y0 + 4.0, 0, 2.9)
        r = Vol(8, 13, y0, y0 + 4.0, 0, 2.9)
        b.vbox(l, cols[i])
        b.vbox(r, cols[(i + 1) % 3])
        b.box(-0.03, 5.03, y0, y0 + 4.0, 0, 0.4, "dark")
        b.box(7.97, 13.03, y0, y0 + 4.0, 0, 0.4, "dark")
        b.door(l, "R", y0 + 1.2, w=0.9)
        b.window(l, "R", y0 + 3.0, w=0.9, h=1.0)
        b.door(r, "L", y0 + 2.8, w=0.9)
        b.window(r, "L", y0 + 1.0, w=0.9, h=1.0)
        b.window(l, "L", y0 + 2.0, w=1.0)
        b.window(r, "R", y0 + 2.0, w=1.0)
    b.window(Vol(0, 5, 0, 4, 0, 2.9), "F", 2.5, w=1.2)
    b.window(Vol(8, 13, 0, 4, 0, 2.9), "F", 10.5, w=1.2)
    b.window(Vol(0, 5, 8, 12, 0, 2.9), "B", 2.5, w=1.2)
    b.window(Vol(8, 13, 8, 12, 0, 2.9), "B", 10.5, w=1.2)
    b.shed(Vol(0, 5, 0, 12, 0, 2.9), 2.9, 0.65, "tile", fall="R", ov=0.25)
    b.shed(Vol(8, 13, 0, 12, 0, 2.9), 2.9, 0.65, "tile_old", fall="L", ov=0.25)
    fence(b, 5.0, -0.1, 8.0, -0.1, "wall", 2.4, "cream", gates=[(6.5, 2.0)], side="F")
    fence(b, 5.0, 12.1, 8.0, 12.1, "wall", 2.4, "cream", side="B")
    clothesline(b, 5.15, 7.85, 4.0, z=2.2)
    clothesline(b, 5.15, 7.85, 8.0, z=2.2)


@home("geminada", "Fileira de kitnets com galeria coberta e caixas d'agua")
def res_kitnets_fileira(b):
    cols = ["yellow", "blue", "green", "rose", "cream", "terra"]
    v = Vol(0, 18, 0, 4.2, 0, 2.8)
    for i in range(6):
        u = Vol(i * 3, i * 3 + 3, 0, 4.2, 0, 2.8)
        b.vbox(u, cols[i])
        b.door(u, "F", i * 3 + 0.7, w=0.85, step=False)
        b.window(u, "F", i * 3 + 2.0, w=0.9, h=1.0, z0=1.1)
        b.wall_item(u, "F", i * 3 + 1.4, 1.2, 0.3, 0.4, 0.1, "concrete")
        b.window(u, "B", i * 3 + 1.5, w=0.8, h=0.5, z0=1.7)
    b.box(-0.03, 18.03, -0.03, 4.23, 0, 0.35, "dark")
    b.box(0, 18, -1.5, 0, 0, 0.15, "concrete")
    for i in range(7):
        b.post(0.1 + i * 2.97, -1.38, 0.15, 2.7, 0.14, "iron_green")
    b.shed(Vol(0, 18, -1.5, 0.02, 0, 2.7), 2.7, 0.35, "zinc", fall="F", ov=0.1, thick=0.05)
    b.shed(v, 2.8, 0.6, "zinc_old", fall="B", ov=0.3)
    b.window(Vol(0, 18, 0, 4.2, 0, 2.8), "L", 2.1, w=0.9, h=1.0)
    b.window(Vol(0, 18, 0, 4.2, 0, 2.8), "R", 2.1, w=0.9, h=1.0)
    b.tank(13.5, 2.0, 3.4, r=0.8, h=1.0, stilts=0.4)
    b.tank(16.0, 2.0, 3.4, r=0.8, h=1.0, stilts=0.4)


@home("geminada", "Par de sobrados geminados com empenas em M e sacadas espelhadas")
def res_geminada_sobrados_par(b):
    for k, (x0, col, mirror) in enumerate(((0, "sand", False), (5.5, "blue", True))):
        lo = Vol(x0, x0 + 5.5, 0, 10, 0, 3.0)
        up = Vol(x0, x0 + 5.5, 0, 10, 3.0, 6.0)
        b.vbox(lo, col)
        b.vbox(up, col)
        b.box(x0, x0 + 5.5, -0.03, 10.03, 0, 0.45, "dark")
        b.band(lo, 2.93, 0.14)
        gc = x0 + (1.5 if not mirror else 4.0)
        dc = x0 + (4.3 if not mirror else 1.2)
        b.garage(lo, "F", gc, w=2.4)
        b.door(lo, "F", dc, w=0.9)
        b.balcony(up, "F", x0 + 0.3, x0 + 5.2, 3.0, depth=1.0, rail="iron")
        b.window(up, "F", x0 + 1.5, z0=3.15, w=1.4, h=2.0, kind="slide")
        b.window(up, "F", x0 + 4.0, z0=3.15, w=1.4, h=2.0, kind="slide")
        b.window(lo, "B", x0 + 2.8, w=1.2)
        b.window(up, "B", x0 + 2.8, w=1.4)
        b.gable(up, 6.0, 0.6, "tile", col, along="y", ov=0.2, oe=0.35)
    b.box(5.25, 5.75, -0.1, 10.1, 0, 7.2, "trim_white")
    facade(b, Vol(0, 5.5, 0, 10, 0, 6.0), "L", 2, 2, w=1.0, sill=1.1)
    facade(b, Vol(5.5, 11, 0, 10, 0, 6.0), "R", 2, 2, w=1.0, sill=1.1)


# ============================================================ APARTAMENTOS
@home("apartamento", "Predio de 4 andares sobre pilotis com sacadas e cobertura de caixas d'agua")
def res_apto_4_pilotis(b):
    up = Vol(0, 17, 0, 12, 3.0, 15.0)
    b.vbox(up, "yellow")
    for x in (0.6, 5.7, 11.3, 16.4):
        for y in (0.6, 6.0, 11.4):
            b.post(x, y, 0, 3.0, 0.55, "concrete")
    lobby = Vol(6.2, 10.8, 5.0, 12.0, 0, 3.0)
    b.vbox(lobby, "dark")
    b.door(lobby, "F", 8.5, w=1.6, h=2.2, leaf="glass_dark", glass=False, step=True)
    b.window(lobby, "R", 8.5, w=1.2, h=1.3, z0=0.9)
    b.window(lobby, "L", 8.5, w=1.2, h=1.3, z0=0.9)
    b.door(lobby, "B", 8.5, w=1.0, leaf="iron", step=False)
    for f in range(4):
        z = 3.0 + f * 3.0
        b.band(Vol(0, 17, 0, 12, z, z + 3.0), z, 0.18, mat="trim_white")
    for f in range(4):
        z = 3.0 + f * 3.0
        b.balcony(up, "F", 1.0, 5.4, z + 0.15, depth=1.3, rail="solid", rail_mat="trim_white", h=0.95)
        b.balcony(up, "F", 11.6, 16.0, z + 0.15, depth=1.3, rail="solid", rail_mat="trim_white", h=0.95)
        b.window(up, "F", 3.2, z0=z + 0.2, w=2.2, h=2.2, kind="slide")
        b.window(up, "F", 13.8, z0=z + 0.2, w=2.2, h=2.2, kind="slide")
        b.window(up, "F", 8.5, z0=z + 0.9, w=0.7, h=1.5)
    facade(b, up, "B", 4, 5, w=1.2, h=1.2, sill=1.0)
    facade(b, up, "L", 4, 3, w=1.0, h=1.2, sill=1.0)
    facade(b, up, "R", 4, 3, w=1.0, h=1.2, sill=1.0)
    b.flat_roof(up, 0.7, "concrete", "trim_white", thick=0.2)
    b.box(6.5, 10.5, 7.0, 10.0, 15.2, 17.4, "concrete")
    b.tank(2.5, 3.5, 15.2, r=1.1, h=1.5, stilts=0.4)
    b.tank(14.0, 3.5, 15.2, r=1.1, h=1.5, stilts=0.4)


@home("apartamento", "Predio de 3 andares com galeria de acesso e torre de escada externa")
def res_apto_3_escada_externa(b):
    v = Vol(0, 14, 0, 9, 0, 9.0)
    b.vbox(v, "gray")
    b.box(-0.03, 14.03, -0.03, 9.03, 0, 0.5, "dark")
    for f in range(3):
        z = f * 3.0
        b.box(0, 14.0, -1.4, 0, z, z + 0.16, "concrete")
        b._rail(0, 14.0, -1.4, -1.32, z + 0.16, 1.0, "iron", "iron")
        b._rail(0, 0.08, -1.4, 0, z + 0.16, 1.0, "iron", "iron")
        for i in range(4):
            u = 1.2 + i * 3.2
            b.door(v, "F", u, w=0.9, z0=z + 0.16, step=False)
            b.window(v, "F", u + 1.5, w=1.1, h=1.1, z0=z + 1.0)
            b.window(v, "B", u + 0.4, w=0.8, h=0.7, z0=z + 1.6, kind="grille")
            b.window(v, "B", u + 1.7, w=1.1, h=1.1, z0=z + 0.9)
    b.sides["F"] += 1
    for x in (0.2, 4.7, 9.2):
        b.post(x, -1.32, 0, 8.9, 0.18, "concrete")
    t = Vol(14, 17.2, -1.4, 5.0, 0, 9.4)
    b.vbox(t, "concrete")
    b.band(t, 9.0, 0.4, 0.06, "trim_white")
    for f in range(3):
        z = f * 3.0
        b.door(t, "L", -0.7, w=1.0, z0=z + 0.16, step=False, leaf="iron")
        b.window(t, "F", 15.6, w=0.5, h=1.6, z0=z + 0.7)
        b.window(t, "R", 1.8, w=0.5, h=1.6, z0=z + 0.7)
        b.window(t, "B", 15.6, w=0.5, h=1.6, z0=z + 0.7)
    b.shed(v, 9.0, 0.8, "zinc_old", fall="B", ov=0.35)
    b.flat_roof(t, 0.0, "concrete", "trim_white", thick=0.3)
    b.window(v, "L", 2.5, z0=1.0, w=1.0)
    facade(b, v, "L", 3, 2, w=1.0, sill=1.0)
    facade(b, v, "R", 3, 1, w=1.0, sill=1.0, skip=())


@home("apartamento", "Predio de 6 andares com sacadas empilhadas, maquinas e caixas d'agua")
def res_apto_6_sacadas(b):
    base = Vol(0, 12, 0, 14, 0, 3.4)
    up = Vol(0, 12, 0, 14, 3.4, 18.4)
    b.vbox(base, "dark")
    b.vbox(up, "concrete")
    b.door(base, "F", 6.0, w=1.8, h=2.3, leaf="glass_dark", step=True)
    b.window(base, "F", 2.4, w=2.4, h=2.2, z0=0.4, glass="glass_dark")
    b.window(base, "F", 9.6, w=2.4, h=2.2, z0=0.4, glass="glass_dark")
    b.garage(base, "R", 3.0, w=2.6)
    b.window(base, "R", 9.0, w=1.2)
    b.window(base, "L", 5.0, w=1.2)
    b.door(base, "L", 11.0, w=0.9, leaf="iron", step=True)
    b.window(base, "B", 3.0, w=1.2)
    b.window(base, "B", 9.0, w=1.2)
    b.box(-0.04, 0.5, -0.04, 14.04, 3.4, 18.4, "terra")
    b.box(11.5, 12.04, -0.04, 14.04, 3.4, 18.4, "terra")
    for f in range(5):
        z = 3.4 + f * 3.0
        b.balcony(up, "F", 1.0, 5.0, z + 0.16, depth=1.4, rail="solid", rail_mat="trim_white", h=0.95)
        b.balcony(up, "F", 7.0, 11.0, z + 0.16, depth=1.4, rail="iron")
        b.window(up, "F", 3.0, z0=z + 0.2, w=2.4, h=2.2, kind="slide")
        b.window(up, "F", 9.0, z0=z + 0.2, w=2.4, h=2.2, kind="slide")
        b.window(up, "F", 6.0, z0=z + 0.8, w=0.5, h=1.8)
    facade(b, up, "L", 5, 3, w=1.0, sill=1.0, z_base=3.4)
    facade(b, up, "R", 5, 3, w=1.0, sill=1.0, z_base=3.4)
    facade(b, up, "B", 5, 4, w=1.1, h=1.2, sill=1.0, z_base=3.4)
    b.flat_roof(up, 0.8, "concrete", "trim_white", thick=0.2)
    b.vbox(Vol(3.5, 8.5, 5.0, 10.0, 19.4, 22.0), "gray")
    b.window(Vol(3.5, 8.5, 5.0, 10.0, 19.4, 22.0), "F", 6.0, w=1.4, h=0.9, z0=20.2, kind="grille")
    b.flat_roof(Vol(3.5, 8.5, 5.0, 10.0, 19.4, 22.0), 0.0, "concrete", "trim_white", thick=0.2)
    b.tank(2.3, 11.8, 19.4, r=1.0, h=1.5, stilts=0.4)
    b.tank(10.0, 11.8, 19.4, r=1.0, h=1.5, stilts=0.4)
    b.antenna(6.0, 7.5, 22.2)


@home("apartamento", "Bloco habitacional longo de 5 andares com tres torres de escada")
def res_apto_cohab_bloco(b):
    v = Vol(0, 30, 0, 9.5, 0, 15.5)
    b.vbox(v, "cream")
    b.box(-0.03, 30.03, -0.03, 9.53, 0, 0.55, "dark")
    towers = (4.5, 13.5, 25.5)
    for f in range(5):
        z = f * 3.1
        b.band(v, z + 3.0, 0.14, 0.05, "trim_white")
    skip = {(0, int(c // 3)) for c in towers}
    facade(b, v, "F", 5, 10, w=1.0, h=1.2, sill=1.0, fh=3.1, skip=skip)
    for c in towers:
        b.door(v, "F", c, w=1.4, h=2.2, leaf="iron", step=True)
        b.window(v, "F", c, z0=3.9, w=0.6, h=0.8, glass="glass")
        tw = Vol(c - 1.6, c + 1.6, 9.5, 11.7, 0, 15.5)
        b.vbox(tw, "concrete")
        b.sides["B"] += 1
        for f in range(5):
            b.window(tw, "B", c, z0=f * 3.1 + 1.2, w=0.7, h=1.4)
            b.window(tw, "L", 10.6, z0=f * 3.1 + 1.2, w=0.4, h=1.2)
            b.window(tw, "R", 10.6, z0=f * 3.1 + 1.2, w=0.4, h=1.2)
        b.flat_roof(tw, 0.0, "concrete", "trim_white", thick=0.25)
    facade(b, v, "B", 5, 10, w=0.9, h=0.9, sill=1.3, fh=3.1, skip={(f, int(c // 3)) for c in towers for f in range(5)})
    facade(b, v, "L", 5, 2, w=0.9, sill=1.2, fh=3.1)
    facade(b, v, "R", 5, 2, w=0.9, sill=1.2, fh=3.1)
    b.gable(v, 15.5, 0.16, "zinc_old", "cream", along="x", ov=0.45, oe=0.35)


@home("apartamento", "Torre residencial de 8 andares com coroamento recuado e varandas de canto")
def res_apto_torre_8(b):
    base = Vol(0, 11, 0, 11, 0, 3.6)
    body = Vol(0, 11, 0, 11, 3.6, 23.9)
    crown = Vol(1.4, 9.6, 1.4, 9.6, 23.9, 27.4)
    b.vbox(base, "dark")
    b.vbox(body, "concrete")
    b.vbox(crown, "gray")
    b.window(base, "F", 4.0, w=5.0, h=2.5, z0=0.4, glass="glass_dark")
    b.door(base, "F", 8.4, w=1.6, h=2.3, leaf="glass_dark")
    b.window(base, "L", 5.5, w=3.0, h=2.2, z0=0.5, glass="glass_dark")
    b.window(base, "R", 5.5, w=3.0, h=2.2, z0=0.5, glass="glass_dark")
    b.garage(base, "B", 3.0, w=2.7)
    b.door(base, "B", 8.0, w=0.9, leaf="iron")
    for x in (-0.05, 10.45):
        for y in (-0.05, 10.45):
            b.box(x, x + 0.6, y, y + 0.6, 3.6, 23.9, "dark")
    for f in range(7):
        z = 3.6 + f * 2.9
        b.band(Vol(0, 11, 0, 11, z, z + 2.9), z + 2.75, 0.16, 0.05, "trim_white")
    for f in range(7):
        z = 3.6 + f * 2.9
        b.window(body, "F", 5.5, z0=z + 0.7, w=7.0, h=1.5, kind="slide")
        b.window(body, "B", 5.5, z0=z + 0.7, w=7.0, h=1.5, kind="slide")
        b.window(body, "L", 5.5, z0=z + 0.7, w=7.0, h=1.5, kind="slide")
        b.window(body, "R", 5.5, z0=z + 0.7, w=7.0, h=1.5, kind="slide")
    for f in (1, 3, 5):
        z = 3.6 + f * 2.9 + 0.16
        b.balcony(body, "F", 0.0, 3.4, z, depth=1.3, rail="iron")
        b.balcony(body, "F", 7.6, 11.0, z, depth=1.3, rail="solid", rail_mat="trim_white", h=0.95)
    for f in range(2):
        z = 23.9 + f * 1.75
        b.window(crown, "F", 5.5, z0=z + 0.3, w=5.5, h=1.2, glass="glass_dark")
        b.window(crown, "B", 5.5, z0=z + 0.3, w=5.5, h=1.2, glass="glass_dark")
        b.window(crown, "L", 5.5, z0=z + 0.3, w=5.5, h=1.2, glass="glass_dark")
        b.window(crown, "R", 5.5, z0=z + 0.3, w=5.5, h=1.2, glass="glass_dark")
    b.flat_roof(crown, 0.5, "concrete", "trim_white", thick=0.25)
    b.flat_roof(body, 0.6, "concrete", "trim_white", thick=0.25)
    b.antenna(5.5, 5.5, 27.9)
    b.tank(7.5, 7.5, 28.2 - 0.3, r=0.9, h=1.0, stilts=0.3)


@home("apartamento", "Cortico antigo de 3 andares em volta de patio interno com galerias")
def res_cortico_patio(b):
    H = 9.0
    wings = {
        "F": Vol(0, 14, 0, 4.5, 0, H), "B": Vol(0, 14, 9.5, 14, 0, H),
        "L": Vol(0, 4.5, 4.5, 9.5, 0, H), "R": Vol(9.5, 14, 4.5, 9.5, 0, H),
    }
    for k, w in wings.items():
        b.vbox(w, "brick")
        b.box(w.x0 - 0.03, w.x1 + 0.03, w.y0 - 0.03, w.y1 + 0.03, 0, 0.5, "dark")
    ground(b, 4.5, 9.5, 4.5, 9.5, "concrete", 0.05)
    b.cyl(7.0, 7.0, 0, 0.5, 0.9, "concrete", n=10)
    b.cyl(7.0, 7.0, 0.5, 0.58, 0.6, "water", n=10)
    F, B_, L, R = wings["F"], wings["B"], wings["L"], wings["R"]
    b.door(F, "F", 7.0, w=2.0, h=2.6, leaf="door_wood")
    b.box_on(F, "F", 7.0, 2.8, 3.2, 0.5, 0.2, "trim_white")
    for f in range(3):
        z = f * 3.0
        for c in (1.8, 4.4, 9.6, 12.2):
            if f > 0 or abs(c - 7.0) > 1.6:
                b.window(F, "F", c, z0=z + 0.9, w=1.0, h=1.3, kind="shutters")
        if f > 0:
            b.window(F, "F", 7.0, z0=z + 0.9, w=1.0, h=1.3, kind="shutters")
        for c in (1.8, 4.4, 7.0, 9.6, 12.2):
            b.window(B_, "B", c, z0=z + 0.9, w=1.0, h=1.3, kind="shutters")
        for c in (6.0, 8.0):
            b.window(L, "L", c, z0=z + 0.9, w=1.0, h=1.3, kind="shutters")
            b.window(R, "R", c, z0=z + 0.9, w=1.0, h=1.3, kind="shutters")
            b.window(L, "R", c, z0=z + 0.9, w=1.0, h=1.3)
            b.window(R, "L", c, z0=z + 0.9, w=1.0, h=1.3)
    for f in range(1, 3):
        z = f * 3.0 + 0.16
        b.balcony(F, "B", 4.7, 9.3, z, depth=0.9, rail="iron")
        b.balcony(B_, "F", 4.7, 9.3, z, depth=0.9, rail="iron")
    for c in (2.5, 4.5):
        for f in range(3):
            b.door(F, "B", c * 2.0, z0=f * 3.0 + 0.16, w=0.9, step=False)
            b.door(B_, "F", c * 2.0 + 1.0, z0=f * 3.0 + 0.16, w=0.9, step=False)
    b.shed(F, H, 1.0, "tile_old", fall="F", ov=0.35)
    b.shed(B_, H, 1.0, "tile_old", fall="B", ov=0.35)
    b.shed(L, H, 1.0, "tile_old", fall="L", ov=0.35)
    b.shed(R, H, 1.0, "tile_old", fall="R", ov=0.35)


# ============================================================ MANSOES E OUTRAS
@home("mansao", "Mansao classica com portico de colunas, frontao e alas laterais")
def res_mansao_portico_colunas(b):
    v = Vol(0, 18, 0, 12, 0, 7.2)
    b.vbox(Vol(0, 18, 0, 12, 0, 3.6), "white")
    b.vbox(Vol(0, 18, 0, 12, 3.6, 7.2), "white")
    b.box(-0.04, 18.04, -0.04, 12.04, 0, 0.7, "gray")
    b.band(v, 3.55, 0.18, 0.08)
    b.hip(v, 7.2, 0.42, "tile_old", ov=0.6)
    lw = Vol(-6, 0, 0.5, 9.5, 0, 3.8)
    rw = Vol(18, 24, 0.5, 9.5, 0, 3.8)
    for w in (lw, rw):
        b.vbox(w, "white")
        b.box(w.x0 - 0.04, w.x1 + 0.04, w.y0 - 0.04, w.y1 + 0.04, 0, 0.7, "gray")
        b.hip(w, 3.8, 0.35, "tile_old", ov=0.5)
    b.garage(lw, "F", -3.0, w=3.0)
    b.window(lw, "L", 5.0, w=1.4)
    b.window(lw, "B", -3.0, w=1.6)
    for c in (20.0, 22.5):
        b.window(rw, "F", c, w=1.4, h=1.7, z0=0.8)
    b.window(rw, "R", 5.0, w=1.4)
    b.window(rw, "B", 21.0, w=1.6)
    pv = Vol(5.2, 12.8, -3.4, 0.0, 0, 7.2)
    b.box(5.2, 12.8, -3.4, 0, 0, 0.5, "gray")
    for x in (5.9, 7.6, 10.4, 12.1):
        column(b, x, -2.9, 0.5, 6.9, r=0.34)
    b.box(5.2, 12.8, -3.5, 0.0, 6.9, 7.3, "trim_white")
    b.gable(Vol(5.2, 12.8, -3.5, 0.0, 0, 7.3), 7.3, 0.4, "trim_white", "white", along="y", ov=0.0, oe=0.05)
    b.stairs("F", -3.4, 9.0, 7.6, 0.5, n=3, tread=0.35, mat="gray")
    b.door(v, "F", 9.0, w=1.8, h=2.9, step=False)
    b.window(v, "F", 9.0, z0=3.9, w=1.2, h=2.2, kind="slide")
    for c in (1.8, 3.9, 14.1, 16.2):
        b.window(v, "F", c, z0=0.9, w=1.2, h=1.8)
        b.window(v, "F", c, z0=4.5, w=1.2, h=1.8)
    for c in (6.2, 11.8):
        b.window(v, "F", c, z0=4.5, w=1.0, h=1.8)
    facade(b, v, "B", 2, 6, w=1.2, h=1.6, sill=1.0, fh=3.6)
    b.window(v, "L", 3.0, z0=4.5, w=1.2, h=1.8)
    b.window(v, "L", 9.0, z0=4.5, w=1.2, h=1.8)
    b.window(v, "R", 3.0, z0=4.5, w=1.2, h=1.8)
    b.window(v, "R", 9.0, z0=4.5, w=1.2, h=1.8)
    b.box(15.5, 16.4, 5.0, 5.9, 7.5, 10.0, "brick_dark")


@home("mansao", "Mansao moderna de volumes cubicos com balanco, vidro, deck e piscina")
def res_mansao_moderna_cubica(b):
    ground(b, -3.0, 24.0, -4.0, 21.0, "concrete", 0.05)
    lo = Vol(0, 14, 0, 11, 0, 3.4)
    up = Vol(4, 20, -1.5, 9, 3.4, 6.9)
    b.vbox(lo, "white")
    b.vbox(up, "concrete")
    b.flat_roof(lo, 0.0, "concrete", "trim_white", thick=0.25)
    b.flat_roof(up, 0.0, "concrete", "trim_white", thick=0.3)
    b.window(lo, "F", 4.5, w=7.0, h=2.7, z0=0.15, glass="glass_dark")
    b.garage(lo, "F", 11.5, w=3.4, leaf="wood_dark")
    b.box_on(lo, "F", 8.9, 0.0, 0.8, 3.4, 0.16, "wood")
    b.window(up, "F", 10.0, w=11.0, h=2.4, z0=3.8, glass="glass_dark")
    b.window(up, "L", 3.5, w=3.0, h=2.2, z0=3.9, glass="glass_dark")
    b.window(up, "R", 3.5, w=3.0, h=2.2, z0=3.9, glass="glass_dark")
    b.window(up, "B", 12.0, w=8.0, h=2.2, z0=3.9, glass="glass_dark")
    b.window(lo, "L", 5.0, w=3.0, h=2.2, z0=0.4, glass="glass_dark")
    b.window(lo, "B", 4.0, w=4.0, h=2.4, z0=0.2, glass="glass_dark")
    b.window(lo, "B", 11.0, w=0.9, h=2.1, z0=0.0, glass="glass")
    for x in (14.3, 19.6):
        b.post(x, 8.6, 0, 3.4, 0.3, "dark")
    b.box(0, 14, 11, 17.5, 0, 0.3, "wood_dark")
    b.box(2.0, 12.0, 13.0, 17.0, 0, 0.1, "concrete")
    b.box(2.4, 11.6, 13.4, 16.6, 0.04, 0.12, "water")
    fence(b, -3.0, -4.0, 24.0, -4.0, "wall", 1.9, "white", gates=[(11.5, 3.6), (19.0, 1.1)], side="F")
    fence(b, -3.0, -4.0, -3.0, 21.0, "board", 1.9, side="L")
    fence(b, 24.0, -4.0, 24.0, 21.0, "board", 1.9, side="R")
    fence(b, -3.0, 21.0, 24.0, 21.0, "wall", 1.9, "white", side="B")
    path_to(b, 18.4, 19.6, -3.9, -0.5)
    shrub(b, 1.0, -1.5, 0.6)
    shrub(b, 6.0, -1.5, 0.6)


@home("mansao", "Casa colonial terrea em U com varanda de pilares e patio frontal")
def res_mansao_colonial_terrea(b):
    main = Vol(0, 20, 4, 10, 0, 3.6)
    wl = Vol(0, 5.5, -3, 4, 0, 3.6)
    wr = Vol(14.5, 20, -3, 4, 0, 3.6)
    for w in (main, wl, wr):
        b.vbox(w, "white")
        b.box(w.x0 - 0.03, w.x1 + 0.03, w.y0 - 0.03, w.y1 + 0.03, 0, 0.55, "ocre")
    b.hip(main, 3.6, 0.5, "tile", ov=0.5)
    b.hip(wl, 3.6, 0.5, "tile", ov=0.5)
    b.hip(wr, 3.6, 0.5, "tile", ov=0.5)
    ground(b, 5.5, 14.5, -3.0, 4.0, "sand", 0.06)
    path_to(b, 9.0, 11.0, -3.0, 1.4)
    b.box(5.5, 14.5, 1.4, 4.0, 0, 0.25, "concrete")
    for x in (6.2, 8.7, 11.3, 13.8):
        b.post(x, 1.6, 0.25, 3.3, 0.24, "wood_white")
    b.shed(Vol(5.5, 14.5, 1.4, 4.0, 0, 3.3), 3.3, 0.45, "tile", fall="F", ov=0.2)
    b.door(main, "F", 10.0, w=1.8, h=2.6, step=False, z0=0.25)
    for c in (7.0, 13.0):
        b.window(main, "F", c, w=1.3, h=1.9, z0=0.8, kind="shutters")
    for c in (1.8, 4.0):
        b.window(wl, "F", c, w=1.0, h=1.8, z0=0.8, kind="shutters")
    for c in (16.0, 18.2):
        b.window(wr, "F", c, w=1.0, h=1.8, z0=0.8, kind="shutters")
    b.window(wl, "R", 0.0, w=1.2, kind="shutters")
    b.window(wr, "L", 0.0, w=1.2, kind="shutters")
    b.window(wl, "L", 0.5, w=1.2, kind="shutters")
    b.window(wl, "L", 7.0, w=1.2, kind="shutters")
    b.window(wr, "R", 0.5, w=1.2, kind="shutters")
    b.window(wr, "R", 7.0, w=1.2, kind="shutters")
    facade(b, main, "B", 1, 5, w=1.2, h=1.8, sill=0.8)
    b.box(2.0, 2.8, 5.0, 5.8, 3.6, 6.2, "brick_dark")


@home("mansao", "Mansao estilo chateau com torre redonda, mansardas e telhado ingreme")
def res_mansao_chateau_torre(b):
    v = Vol(0, 14, 0, 10, 0, 6.4)
    b.vbox(Vol(0, 14, 0, 10, 0, 3.2), "sand")
    b.vbox(Vol(0, 14, 0, 10, 3.2, 6.4), "sand")
    b.box(-0.04, 14.04, -0.04, 10.04, 0, 0.7, "gray")
    b.band(v, 3.15, 0.16, 0.06)
    b.gable(v, 6.4, 1.0, "tile_old", "sand", along="x", ov=0.45, oe=0.35)
    cg = Vol(4.5, 9.5, -1.8, 4.0, 0, 6.4)
    b.vbox(cg, "sand")
    b.box(cg.x0 - 0.04, cg.x1 + 0.04, cg.y0 - 0.04, cg.y1 + 0.04, 0, 0.7, "gray")
    b.gable(cg, 6.4, 1.2, "tile_old", "sand", along="y", ov=0.3, oe=0.3)
    b.door(cg, "F", 7.0, w=1.5, h=2.6)
    b.window(cg, "F", 7.0, z0=3.8, w=1.4, h=1.8, kind="shutters")
    b.window(cg, "L", 1.5, w=1.0, h=1.5, z0=1.0)
    b.window(cg, "R", 1.5, w=1.0, h=1.5, z0=1.0)
    for c in (10.7, 12.7):
        b.window(v, "F", c, z0=1.0, w=1.0, h=1.6, kind="shutters")
        b.window(v, "F", c, z0=4.2, w=1.0, h=1.6, kind="shutters")
    b.window(v, "F", 2.8, z0=4.2, w=1.0, h=1.6)
    cx, cy, r = 0.6, 0.2, 2.4
    b.cyl(cx, cy, 0, 9.4, r, "sand", n=12, phase=-math.pi / 12)
    b.cyl(cx, cy, 0, 0.7, r + 0.1, "gray", n=12, phase=-math.pi / 12)
    b.cyl(cx, cy, 9.0, 9.4, r + 0.18, "trim_white", n=12, phase=-math.pi / 12)
    b.cone(cx, cy, 9.4, r + 0.6, 4.4, "tile_old", n=12, phase=-math.pi / 12)
    face = r * math.cos(math.pi / 12)
    tv = Vol(cx - 1.0, cx + 1.0, cy - face, cy + face, 0, 9.4)
    for z in (1.2, 4.4, 7.0):
        b.window(tv, "F", cx, z0=z, w=0.9, h=1.3, kind="shutters" if z < 5 else "plain")
        b.window(tv, "B", cx, z0=z, w=0.9, h=1.3)
    tv2 = Vol(cx - face, cx + face, cy - 1.0, cy + 1.0, 0, 9.4)
    for z in (1.2, 4.4, 7.0):
        b.window(tv2, "L", cy, z0=z, w=0.9, h=1.3)
    dv = Vol(10.2, 12.4, 0.2, 2.4, 6.2, 8.4)
    b.vbox(dv, "sand")
    b.window(dv, "F", 11.3, z0=6.9, w=1.0, h=1.2)
    b.gable(dv, 8.4, 0.9, "tile_old", "sand", along="y", ov=0.15, oe=0.1)
    dv2 = Vol(10.2, 12.4, 7.6, 9.8, 6.2, 8.4)
    b.vbox(dv2, "sand")
    b.window(dv2, "B", 11.3, z0=6.9, w=1.0, h=1.2)
    b.gable(dv2, 8.4, 0.9, "tile_old", "sand", along="y", ov=0.15, oe=0.1)
    facade(b, v, "B", 2, 4, w=1.0, h=1.6, sill=1.0, fh=3.2)
    facade(b, v, "R", 2, 3, w=1.0, h=1.6, sill=1.0, fh=3.2)
    b.window(v, "L", 6.5, z0=1.0, w=1.0, h=1.6)
    b.window(v, "L", 6.5, z0=4.2, w=1.0, h=1.6)
    b.box(8.2, 9.0, 6.0, 6.8, 6.4, 10.6, "brick_dark")
    b.box(8.1, 9.1, 5.9, 6.9, 10.6, 10.8, "concrete")


@home("chacara", "Casa de chacara de madeira com varanda, poco, arvores e cerca de arame")
def res_chacara_varanda(b):
    ground(b, -4.0, 20.0, -8.0, 17.0, "sand", 0.06)
    lawn(b, -3.8, 19.8, -7.8, -2.6)
    v = Vol(0, 10, 0, 7, 0, 2.9)
    b.vbox(v, "wood_white")
    b.box(-0.05, 10.05, -0.05, 7.05, 0, 0.6, "brick")
    b.hip(v, 2.9, 0.45, "tile", ov=0.7)
    b.box(0, 10, -2.2, 0, 0, 0.35, "wood_dark")
    for i in range(5):
        b.post(0.3 + i * 2.35, -2.0, 0.35, 2.8, 0.18, "wood_dark")
    b.shed(Vol(0, 10, -2.2, 0.02, 0, 2.8), 2.8, 0.4, "tile", fall="F", ov=0.2)
    b.door(v, "F", 3.0, w=1.0, step=False, z0=0.35)
    for c in (6.0, 8.4):
        b.window(v, "F", c, w=1.2, kind="shutters", z0=1.0)
    b.window(v, "L", 2.5, kind="shutters")
    b.window(v, "L", 5.0, w=0.9, h=0.9, z0=1.3)
    b.window(v, "R", 2.5, kind="shutters")
    b.door(v, "R", 5.5, w=0.9, leaf="door_wood")
    b.window(v, "B", 2.5, kind="shutters")
    b.window(v, "B", 7.0, kind="shutters")
    b.box(7.5, 8.2, 4.5, 5.2, 2.0, 5.2, "brick_dark")
    paiol = Vol(12.5, 17.5, 9.0, 14.0, 0, 2.6)
    b.vbox(paiol, "wood_dark")
    b.window(paiol, "F", 15.0, w=1.2, h=1.0, z0=1.0)
    b.door(paiol, "L", 11.5, w=1.4, h=2.1, leaf="wood", step=False)
    b.window(paiol, "R", 11.5, w=1.0, h=0.9, z0=1.2)
    b.window(paiol, "B", 15.0, w=1.2, h=1.0, z0=1.0)
    b.gable(paiol, 2.6, 0.45, "zinc_old", "wood_dark", along="x", ov=0.4, oe=0.3)
    b.cyl(-1.8, 3.5, 0, 0.9, 0.8, "brick_dark", n=10)
    for dx in (-0.7, 0.7):
        b.post(-1.8 + dx, 3.5, 0.9, 2.3, 0.1, "wood_dark")
    b.shed(Vol(-2.7, -0.9, 2.6, 4.4, 0, 2.3), 2.3, 0.35, "zinc_old", fall="F", ov=0.1, thick=0.06)
    tree(b, 14.5, 2.5, h=5.8, r=2.3)
    tree(b, -1.5, 12.0, h=5.0, r=2.0)
    tree(b, 17.5, -5.5, h=4.6, r=1.8)
    b.tank(13.0, 6.0, 0, r=0.9, h=1.2, stilts=2.0)
    fence(b, -4.0, -8.0, 20.0, -8.0, "wire", 1.4, gates=[(5.0, 3.2)], mat="wood", side="F")
    fence(b, -4.0, -8.0, -4.0, 17.0, "wire", 1.4, side="L")
    fence(b, 20.0, -8.0, 20.0, 17.0, "wire", 1.4, side="R")
    fence(b, -4.0, 17.0, 20.0, 17.0, "wire", 1.4, side="B")
    path_to(b, 2.4, 3.6, -8.0, -2.4)


@home("mansao", "Casa de alto padrao em condominio com garagem dupla, gradil e jardim")
def res_casa_condominio_alto_padrao(b):
    ground(b, -3.0, 17.0, -5.4, 16.0, "concrete", 0.04)
    lo = Vol(0, 12, 0, 10, 0, 3.0)
    up = Vol(0, 12, 0, 10, 3.0, 6.0)
    b.vbox(lo, "white")
    b.vbox(up, "white")
    b.box(7.0, 11.8, -0.14, 0.02, 0.0, 6.0, "wood_dark")
    b.hip(up, 6.0, 0.26, "dark", ov=0.8)
    b.garage(lo, "F", 2.2, w=2.7, leaf="wood_dark")
    b.garage(lo, "F", 5.2, w=2.7, leaf="wood_dark")
    b.door(lo, "F", 9.4, w=1.4, h=2.5, leaf="wood_dark")
    b.balcony(up, "F", 0.3, 7.2, 3.0, depth=1.5, rail="iron")
    b.window(up, "F", 2.2, z0=3.15, w=2.4, h=2.2, kind="slide")
    b.window(up, "F", 5.2, z0=3.15, w=2.4, h=2.2, kind="slide")
    b.window(up, "F", 9.4, z0=3.9, w=2.6, h=1.6, glass="glass_dark")
    b.window(lo, "L", 3.0, w=2.4, h=1.8, z0=0.6)
    b.window(lo, "L", 7.0, w=1.2)
    b.window(up, "L", 5.0, w=2.0, h=1.6, z0=3.9)
    b.window(lo, "R", 3.0, w=2.4, h=1.8, z0=0.6)
    b.door(lo, "R", 7.5, w=0.9, leaf="wood_dark")
    b.window(up, "R", 5.0, w=2.0, h=1.6, z0=3.9)
    b.window(lo, "B", 4.0, w=4.0, h=2.2, z0=0.4, glass="glass_dark")
    b.window(up, "B", 3.0, w=2.0, h=1.6, z0=3.9)
    b.window(up, "B", 8.0, w=2.0, h=1.6, z0=3.9)
    fence(b, -3.0, -5.4, 17.0, -5.4, "grille", 1.8, "white", gates=[(3.7, 4.4), (9.6, 1.1)], side="F")
    fence(b, -3.0, -5.4, -3.0, 16.0, "grille", 1.8, "white", side="L")
    fence(b, 17.0, -5.4, 17.0, 16.0, "wall", 1.9, "white", side="R")
    fence(b, -3.0, 16.0, 17.0, 16.0, "wall", 1.9, "white", side="B")
    b.box(1.0, 6.4, -5.3, -0.1, 0.04, 0.09, "paver")
    path_to(b, 9.0, 10.2, -5.3, -0.1)
    lawn(b, 7.0, 16.8, -5.2, -0.5)
    lawn(b, 12.6, 16.8, 0.0, 15.8)
    lawn(b, -2.8, -0.4, -5.2, 15.8)
    for x in (-1.6, 14.5):
        tree(b, x, -3.5 if x < 0 else 8.0, h=4.6, r=1.6)
    planter(b, 7.2, 8.6, -4.6, -3.4)
    tanque_lavar(b, 14.2, 3.0)
    clothesline(b, 12.6, 16.2, 6.0, z=2.0)
    b.box(2.0, 10.0, 11.5, 14.5, 0, 0.1, "concrete")
    b.box(2.4, 9.6, 11.9, 14.1, 0.05, 0.13, "water")


@home("abandonada", "Casa abandonada e queimada com telhado parcialmente caido e janelas tapadas")
def res_casa_abandonada(b):
    v = Vol(0, 7, 0, 9, 0, 3.0)
    b.box(0, 7, 0, 9, 0, 1.2, "dark")
    b.box(0, 7, 0, 9, 1.2, 3.0, "burnt", top="burnt")
    b.box(-0.03, 7.03, -0.03, 9.03, 0, 0.35, "concrete")
    for c in (2.0, 5.2):
        boarded(b, v, "F", c)
    b.box_on(v, "F", 3.6, 0.0, 1.0, 2.1, 0.04, "wood_dark")
    b.sides["F"] += 1
    for c in (2.5, 6.0):
        boarded(b, v, "L", c)
    boarded(b, v, "R", 3.0)
    b.box_on(v, "R", 6.5, 0.0, 0.9, 2.0, 0.04, "iron")
    boarded(b, v, "B", 2.2)
    b.box_on(v, "B", 5.0, 1.3, 0.8, 0.7, 0.04, "wood_dark")
    for c in (2.0, 5.2):
        b.box_on(v, "F", c, 2.2, 1.5, 0.8, 0.03, "burnt")
    cx = 3.5
    rise, ze = 0.5, 3.0
    zr = ze + rise * 3.5
    b.box(cx - 0.12, cx + 0.12, 0.0, 9.0, zr - 0.2, zr, "wood_dark")
    for y in (0.4, 2.6, 4.8, 7.0, 8.7):
        b.prism_xz([(-0.5, ze - 0.25), (cx, zr - 0.22), (cx, zr - 0.02), (-0.5, ze - 0.07)], y, y + 0.14, "wood_dark")
        if y > 2.8:
            b.prism_xz([(cx, zr - 0.22), (7.5, ze - 0.25), (7.5, ze - 0.07), (cx, zr - 0.02)], y, y + 0.14, "wood_dark")
    b.prism_xz([(-0.5, ze - 0.25), (cx, zr - 0.22), (cx, zr), (-0.5, ze - 0.1)], 0.0, 5.0, "tile_old")
    b.prism_xz([(cx, zr - 0.22), (7.5, ze - 0.25), (7.5, ze - 0.1), (cx, zr)], 0.0, 2.6, "tile_old")
    b.prism_xz([(-0.1, 3.0), (7.1, 3.0), (cx, zr - 0.2)], 8.8, 9.0, "burnt")
    b.box(4.6, 6.3, 4.4, 6.0, 0, 0.7, "burnt")
    b.box(2.0, 3.6, 6.4, 7.6, 0, 0.5, "dark")
    b.box(1.2, 1.9, 3.0, 4.1, 0, 0.35, "wood_dark")
    b.sides["R"] += 1
    fence(b, -1.5, -2.6, 3.0, -2.6, "wire", 1.4, side="F")
    fence(b, 5.0, -2.6, 8.5, -2.6, "wire", 1.4, side="F")


@home("quintal", "Casa de telhado de uma agua com gradil, area de servico coberta e fundos livres")
def res_casa_gradil_area_servico(b):
    ground(b, -2.0, 11.0, -4.6, 17.0)
    v = Vol(0, 9, 0, 8, 0, 3.0)
    b.vbox(v, "green")
    b.box(-0.03, 9.03, -0.03, 8.03, 0, 0.4, "dark")
    b.shed(v, 3.0, 0.9, "zinc", fall="F", ov=0.4)
    b.door(v, "F", 2.0, w=0.95)
    b.window(v, "F", 5.0, w=1.6, kind="grille")
    b.window(v, "F", 7.6, w=0.9, h=1.0, kind="grille")
    b.window(v, "L", 2.5, kind="grille")
    b.window(v, "L", 5.8, w=0.8, h=0.8, z0=1.3, kind="grille")
    b.window(v, "R", 2.5, kind="grille")
    b.window(v, "B", 2.5)
    b.door(v, "B", 6.5, w=0.95, leaf="iron")
    area = Vol(0.5, 8.5, 8.0, 11.5, 0, 2.5)
    b.box(0.5, 8.5, 8.0, 11.5, 0, 0.12, "concrete")
    for x, y in ((0.7, 11.3), (4.5, 11.3), (8.3, 11.3)):
        b.post(x, y, 0.12, 2.5, 0.16, "trim_white")
    b.shed(area, 2.5, 0.5, "zinc_old", fall="B", ov=0.2)
    b.box(0.5, 2.9, 11.0, 11.5, 0.12, 1.2, "brick_dark")
    tanque_lavar(b, 6.4, 10.0)
    b.box(1.2, 2.2, 9.2, 10.4, 0.12, 1.0, "tank_white")
    b.cyl(1.7, 9.8, 0.12, 1.0, 0.5, "tank_white", n=10)
    path_to(b, 9.1, 10.8, 0.5, 14.0)
    clothesline(b, 0.5, 8.5, 14.2, z=2.0)
    lawn(b, 0.0, 8.8, 12.2, 16.8)
    planter(b, 0.4, 3.0, 15.8, 16.6)
    planter(b, 4.5, 8.5, 15.8, 16.6)
    fence(b, -2.0, -4.6, 11.0, -4.6, "grille", 1.7, "gray", gates=[(8.2, 3.2), (0.0, 1.0)], side="F")
    fence(b, -2.0, -4.6, -2.0, 17.0, "grille", 1.7, "gray", side="L")
    fence(b, 11.0, -4.6, 11.0, 17.0, "wall", 1.8, "gray", side="R")
    fence(b, -2.0, 17.0, 11.0, 17.0, "wall", 1.8, "gray", side="B")
    path_to(b, -0.6, 0.6, -4.5, -0.1)
    b.box(6.2, 10.4, -4.5, -0.1, 0.04, 0.09, "concrete")
    b.tank(9.8, 9.0, 0, r=0.8, h=1.1, stilts=1.8)


@home("quintal", "Casa recuada em lote comprido com horta, galinheiro e fundos livres")
def res_casa_quintal_fundo_livre(b):
    ground(b, -1.0, 11.0, -2.8, 29.0)
    v = Vol(0, 7.5, 0, 8.5, 0, 2.9)
    b.vbox(v, "yellow")
    b.box(-0.03, 7.53, -0.03, 8.53, 0, 0.4, "brick_dark")
    b.gable(v, 2.9, 0.48, "tile_old", "yellow", along="x", ov=0.4, oe=0.3)
    porch(b, v, 0.5, 4.5, 1.5, post="wood_dark", roof="tile_old")
    b.door(v, "F", 2.0, w=0.95)
    b.window(v, "F", 5.8, w=1.4, kind="shutters")
    b.window(v, "L", 3.0, kind="shutters")
    b.window(v, "L", 6.0, w=0.9, h=0.9, z0=1.3)
    b.window(v, "R", 3.0)
    b.window(v, "R", 6.0, w=0.9, h=0.9, z0=1.3)
    b.door(v, "B", 2.0, w=0.9, leaf="iron")
    b.window(v, "B", 5.2, w=1.3)
    path_to(b, 1.4, 2.6, -2.7, -1.4)
    for i in range(4):
        y0 = 12.5 + i * 2.8
        b.box(1.0, 5.0, y0, y0 + 1.2, 0, 0.3, "wood_dark")
        b.box(1.15, 4.85, y0 + 0.15, y0 + 1.05, 0.25, 0.34, "lawn")
        for k in range(4):
            shrub(b, 1.6 + k * 0.9, y0 + 0.6, 0.18)
    coop = Vol(7.6, 9.8, 13.0, 15.4, 0.5, 1.9)
    for x, y in ((7.7, 13.1), (9.7, 13.1), (7.7, 15.3), (9.7, 15.3)):
        b.post(x, y, 0, 0.5, 0.12, "wood_dark")
    b.vbox(coop, "wood_green")
    b.door(coop, "F", 8.7, w=0.5, h=0.7, z0=0.7, step=False)
    b.window(coop, "L", 14.2, w=0.5, h=0.5, z0=1.0, kind="grille")
    b.window(coop, "R", 14.2, w=0.5, h=0.5, z0=1.0, kind="grille")
    b.window(coop, "B", 8.7, w=0.5, h=0.5, z0=1.0, kind="grille")
    b.shed(coop, 1.9, 0.35, "zinc_rust", fall="F", ov=0.2, thick=0.05)
    tree(b, 8.8, 21.5, h=5.2, r=2.0)
    tree(b, 2.0, 26.0, h=4.4, r=1.6)
    lawn(b, -0.5, 6.0, 9.4, 12.0)
    lawn(b, 6.0, 10.5, 16.5, 28.5)
    tanque_lavar(b, 9.6, 5.0)
    clothesline(b, 8.0, 10.6, 7.8)
    fence(b, -1.0, -2.8, 11.0, -2.8, "wall", 0.9, "cream", gates=[(2.0, 1.1)], side="F")
    fence(b, -1.0, -2.8, -1.0, 29.0, "board", 1.7, side="L")
    fence(b, 11.0, -2.8, 11.0, 29.0, "board", 1.7, side="R")
    fence(b, -1.0, 29.0, 11.0, 29.0, "wire", 1.4, side="B")


# ============================================================ GERACAO
def tex_check():
    """Confere 64 px/m: parede de 2 x 3 m deve cobrir exatamente 128 x 192 px da textura."""
    t = B()
    t.box(0, 2, 0, 0.2, 0, 3, "white")
    obj = t.build_object("texel_check")
    mesh = obj.data
    face = max((p for p in mesh.polygons if p.normal.y < -0.9), key=lambda p: p.area)
    uvs = [mesh.uv_layers.active.data[li].uv for li in face.loop_indices]
    tex_w, tex_h = image(MATS["white"][0]).size
    wpx = (max(u.x for u in uvs) - min(u.x for u in uvs)) * tex_w
    hpx = (max(u.y for u in uvs) - min(u.y for u in uvs)) * tex_h
    bpy.data.objects.remove(obj, do_unlink=True)
    if abs(wpx - 128) > 0.01 or abs(hpx - 192) > 0.01:
        raise RuntimeError(f"Densidade de texel fora de 64 px/m: {wpx} x {hpx}")
    print("TEXEL_CHECK 2 x 3 m =", round(wpx, 2), "x", round(hpx, 2), "px, densidade", wpx / 2, "x", hpx / 3, "px/m")


def clear_scene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m)


def build_all(only):
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = []
    for name, group, title, fn in CATALOG:
        if only and name not in only:
            continue
        entry = {"name": name, "group": group, "title": title}
        for lod, detail in (("", True), ("_lod1", False)):
            b = B(detail)
            fn(b)
            obj, dims = finish(b, name + lod)
            path = OUT / f"{name}{lod}.glb"
            export(obj, path)
            bpy.data.objects.remove(obj, do_unlink=True)
            tag = "lod1" if lod else "lod0"
            entry[tag + "_tris"] = b.tris()
            entry[tag + "_bytes"] = path.stat().st_size
            if not lod:
                entry["size_m"] = {"x": round(dims[0], 2), "y": round(dims[1], 2), "z": round(dims[2], 2)}
                entry["sides_with_elements"] = dict(b.sides)
                missing = [k for k, n in b.sides.items() if n == 0]
                print(f"BASE {name} x={dims[0]:.1f} y={dims[1]:.1f} z={dims[2]:.1f} tris={b.tris()}"
                      + (f" ALERTA lados sem elemento: {missing}" if missing else ""))
        manifest.append(entry)
    (OUT / "manifest.json").write_text(json.dumps({
        "front": "+Z no Godot (-Y no Blender)", "scale": "1 unidade = 1 m", "pivot": "centro X/Z no chao",
        "texel_density_px_per_m": DENS, "bases": manifest}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def render_sheet(items, path, back=False, cols=3, tile=18.0):
    clear_scene()
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 16
    rows = (len(items) + cols - 1) // cols
    sc.render.resolution_x = 2000
    sc.render.resolution_y = 1300
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = str(path)
    sc.world = sc.world or bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.05, 0.07, 0.10, 1)
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
    gmat = material("concrete")
    for i, (name, title, fn) in enumerate(items):
        r, c = divmod(i, cols)
        cx = (c - (cols - 1) / 2) * tile
        cy = ((rows - 1) / 2 - r) * tile
        b = B(True)
        fn(b)
        obj, dims = finish(b, name)
        s = min(1.4, tile * 0.64 / max(dims[0], dims[2], dims[1] * 0.8))
        obj.scale = (s, s, s)
        obj.location = (cx, cy, 0)
        for p in obj.data.materials:
            p.use_backface_culling = True
        bpy.ops.mesh.primitive_plane_add(size=tile * 0.96, location=(cx, cy, -0.02))
        bpy.context.object.data.materials.append(gmat)
        bpy.ops.object.text_add(location=(cx - tile * 0.45, cy - tile * 0.45, 0.02))
        t = bpy.context.object
        t.data.body = f"{name.replace('res_', '')}  {dims[0]:.0f}x{dims[2]:.0f}x{dims[1]:.0f} m"
        t.data.size = tile * 0.055
        t.rotation_euler = (0, 0, math.pi if back else 0)
        if back:
            t.location = (cx + tile * 0.45, cy + tile * 0.45, 0.02)
        t.data.materials.append(material("trim_dark"))
    for energy, loc in ((3.0, (-40, -60, 90)), (1.2, (60, 30, 50))):
        bpy.ops.object.light_add(type="SUN", location=loc)
        bpy.context.object.data.energy = energy
        bpy.context.object.rotation_euler = (math.radians(45), math.radians(10), math.radians(-35 if energy > 2 else 140))
    bpy.ops.object.camera_add()
    cam = bpy.context.object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = cols * tile * 1.42
    d = 120
    sign = -1 if not back else 1
    cam.location = (sign * d * 0.50, sign * d * 0.80, d * 0.62)
    cam.rotation_euler = (Vector((0, 0, -2.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.clip_end = 600
    sc.camera = cam
    bpy.ops.render.render(write_still=True)


def render_previews(names):
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    items = [(n, t, fn) for n, g, t, fn in CATALOG if not names or n in names]
    per = 9
    for k in range(0, len(items), per):
        chunk = items[k:k + per]
        for back in (False, True):
            render_sheet(chunk, PREVIEW_DIR / f"prancha_{k // per + 1}_{'costas' if back else 'frente'}.png", back)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    names = {a for a in args if not a.startswith("--")}
    clear_scene()
    tex_check()
    if "--preview-only" not in args:
        manifest = build_all(names)
        print("CATALOGO bases:", len(manifest), "tris LOD0 total:", sum(m["lod0_tris"] for m in manifest))
    if "--no-preview" not in args:
        render_previews(names)
    print("DONE")


if __name__ == "__main__":
    main()

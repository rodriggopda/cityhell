# Gera car_corsa.glb, car_uno.glb e street_lamp.glb em assets/models/
# Uso: Blender --background --python tools/blender/build_vehicles.py
# Blender: X = comprimento (frente em +X), Y = largura, Z = altura. O export converte para Y para cima.
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Vector

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "assets", "models"))
MATS = {}


def mat(name, color, rough=0.7, metal=0.0, emit=0.0):
    if name not in MATS:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.node_tree.nodes.clear()
        b = m.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
        out = m.node_tree.nodes.new("ShaderNodeOutputMaterial")
        m.node_tree.links.new(b.outputs["BSDF"], out.inputs["Surface"])
        b.inputs["Base Color"].default_value = (*color, 1.0)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        if emit > 0.0:
            b.inputs["Emission Color"].default_value = (*color, 1.0)
            b.inputs["Emission Strength"].default_value = emit
        MATS[name] = m
    return MATS[name]


TEXS = {}
TAU5 = 2 * math.pi / 5


def noise(rng, n, k):
    # Ruido suave e repetivel: grade aleatoria ampliada e borrada
    c = rng.random((k, k))
    t = np.arange(n) * k / n
    i0 = t.astype(int) % k
    i1 = (i0 + 1) % k
    f = t - np.floor(t)
    f = f * f * (3 - 2 * f)
    rows = c[i0][:, :] * (1 - f)[:, None] + c[i1][:, :] * f[:, None]
    g = rows[:, i0] * (1 - f)[None, :] + rows[:, i1] * f[None, :]
    return (g - g.min()) / (g.max() - g.min() + 1e-6)


def paint_texture(name, base, rust, dirt, seed):
    # Pintura gasta: variacao fina, sujeira subindo da barra, manchas de ferrugem e escorridos
    n = 256
    rng = np.random.default_rng(seed)
    v = np.linspace(1.0, 0.0, n)[:, None] * np.ones((1, n))  # v = 0 embaixo
    fine = noise(rng, n, 24)
    mid = noise(rng, n, 8)
    streak = np.kron(rng.random((1, 32)), np.ones((n, n // 32)))
    streak = (streak + np.roll(streak, 1, 1)) / 2.0
    img = np.array(base)[None, None, :] * (0.92 + 0.12 * fine[..., None])
    d = np.clip((0.4 - v) / 0.4, 0, 1) * (0.5 + 0.5 * mid) * dirt + 0.18 * dirt * streak * (v < 0.7)
    img = img * (1 - d[..., None]) + np.array((0.2, 0.15, 0.1))[None, None, :] * d[..., None]
    r = np.clip((mid - (1.0 - rust * 0.3)) * 5.0, 0, 1) * (0.6 + 0.4 * fine) * (v < 0.6 + 0.3 * mid)
    r += np.clip((fine - 0.9) * 4.0, 0, 1) * rust * (v < 0.35)
    rc = np.array((0.42, 0.2, 0.08))[None, None, :] * (0.7 + 0.6 * fine[..., None])
    img = img * (1 - np.clip(r, 0, 1)[..., None]) + rc * np.clip(r, 0, 1)[..., None]
    rgba = np.dstack([np.clip(img, 0, 1), np.ones((n, n))]).astype(np.float32)
    im = bpy.data.images.new(name, n, n)
    im.pixels.foreach_set(rgba[::-1].ravel())
    im.pack()
    return im


def mat_tex(m, im):
    nt = m.node_tree
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = im
    nt.links.new(t.outputs["Color"], next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"])
    TEXS[m.name] = True


def unwrap_textured():
    for ob in bpy.context.scene.objects:
        if ob.type == "MESH" and ob.data.materials and ob.data.materials[0].name in TEXS:
            bpy.ops.object.select_all(action="DESELECT")
            bpy.context.view_layer.objects.active = ob
            ob.select_set(True)
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.cube_project(cube_size=2.0, scale_to_bounds=True)
            bpy.ops.object.mode_set(mode="OBJECT")


def reset():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()


def put(ob, name, m):
    ob.name = name
    ob.data.materials.append(m)
    return ob


def box(name, center, size, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center, rotation=rot)
    ob = bpy.context.active_object
    ob.scale = size
    bpy.ops.object.transform_apply(scale=True)
    return put(ob, name, m)


def cyl(name, center, radius, depth, m, rot=(0, 0, 0), r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=radius, depth=depth, location=center, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=radius, radius2=r2, depth=depth, location=center, rotation=rot)
    return put(bpy.context.active_object, name, m)


def cyl_between(name, a, b, radius, m):
    a, b = Vector(a), Vector(b)
    d = b - a
    ob = cyl(name, (a + b) / 2.0, radius, d.length, m)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = d.to_track_quat("Z", "Y")
    return ob


def extrude_profile(name, pts, width, m):
    # pts: perfil lateral (x, z), extrudado ao longo de Y e centrado nele
    h = width / 2.0
    n = len(pts)
    verts = [(x, -h, z) for x, z in pts] + [(x, h, z) for x, z in pts]
    faces = [list(range(n)), list(range(2 * n - 1, n - 1, -1))]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, j + n, i + n])
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    bmesh_fix(ob)
    ob.data.materials.append(m)
    return ob


def bmesh_fix(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def round_off(ob, width=0.035, segs=2):
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bm = ob.modifiers.new("b", "BEVEL")
    bm.width = width
    bm.segments = segs
    bm.limit_method = "ANGLE"
    bpy.ops.object.modifier_apply(modifier="b")
    bpy.ops.object.shade_smooth()
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    return ob


def glass_slab(name, p0, p1, thick, width, m):
    # Vidro inclinado que fica por fora da cabine (para-brisa e vidro traseiro)
    d = Vector(p1) - Vector(p0)
    n = Vector((d.y * 0 + d[1], 0, 0))
    n = Vector((-d[1], 0, d[0]))
    n.normalize()
    if (p0[0] < 0) != (n.x < 0):
        n = -n
    a, b = Vector(p0), Vector(p1)
    return extrude_profile(name, [(a.x, a.y), (b.x, b.y), (b.x + n.x * thick, b.y + n.z * thick), (a.x + n.x * thick, a.y + n.z * thick)], width, m)


def cut_arch(body, x, y, z, r):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=r, depth=0.3, location=(x, y, z), rotation=(math.pi / 2, 0, 0))
    cutter = bpy.context.active_object
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = body
    body.select_set(True)
    md = body.modifiers.new("arco", "BOOLEAN")
    md.operation = "DIFFERENCE"
    md.object = cutter
    bpy.ops.object.modifier_apply(modifier="arco")
    bpy.data.objects.remove(cutter, do_unlink=True)


def wheels(xs, track, radius, width, tire, hub, arch_m, body):
    for i, x in enumerate(xs):
        for side in (-1, 1):
            cut_arch(body, x, side * (track / 2.0 - 0.1), radius, radius + 0.09)
            y = side * (track / 2.0 - width / 2.0 - 0.04)
            cyl("caixa_roda_%d_%d" % (i, side), (x, side * (track / 2.0 - 0.24), radius), radius + 0.085, 0.02, arch_m, rot=(math.pi / 2, 0, 0))
            cyl("pneu_%d_%d" % (i, side), (x, y, radius), radius, width, tire, rot=(math.pi / 2, 0, 0))
            cyl("calota_%d_%d" % (i, side), (x, y + side * (width / 2.0 + 0.005), radius), radius * 0.6, 0.03, hub, rot=(math.pi / 2, 0, 0))
            cyl("miolo_%d_%d" % (i, side), (x, y + side * (width / 2.0 + 0.02), radius), radius * 0.2, 0.03, tire, rot=(math.pi / 2, 0, 0))
            cyl("aro_%d_%d" % (i, side), (x, y + side * (width / 2.0 + 0.012), radius), radius * 0.72, 0.012, tire, rot=(math.pi / 2, 0, 0))
            for k in range(5):
                a = k * TAU5
                box("raio_%d_%d_%d" % (i, side, k), (x + math.cos(a) * radius * 0.3, y + side * (width / 2.0 + 0.03), radius + math.sin(a) * radius * 0.3), (radius * 0.4, 0.015, 0.045), hub, rot=(0, -a, 0))


def rust(prefix, spots, m):
    for i, (x, y, z, sx, sy) in enumerate(spots):
        box("%s_%d" % (prefix, i), (x, y, z), (sx, sy, 0.012), m)


def export(name):
    unwrap_textured()
    bpy.ops.object.select_all(action="DESELECT")
    for ob in bpy.context.scene.objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = bpy.context.scene.objects[0]
    path = os.path.join(OUT, name + ".glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True)
    lo = Vector((1e9,) * 3)
    hi = Vector((-1e9,) * 3)
    for ob in bpy.context.scene.objects:
        for c in ob.bound_box:
            w = ob.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    print("EXPORT", path, "dim X/Y/Z =", tuple(round(v, 2) for v in (hi - lo)), "min z =", round(lo.z, 2))


def ring_points(st):
    # Seccao transversal (y, z) de uma estacao da carroceria, de cima do capo ate o fundo e de volta
    x, zb, zbel, zr, wmax, wbel, wr, kind = st
    if zr > zbel + 0.01:
        up = zr - zbel
        r = [(0, zb), (wmax * 0.75, zb), (wmax * 0.97, zb + 0.07), (wmax, zb + 0.35 * (zbel - zb)), (wbel, zbel),
             (wbel - 0.07, zbel + 0.4 * up), (wr, zbel + 0.96 * up), (0, zr)]
    else:
        r = [(0, zb), (wmax * 0.75, zb), (wmax * 0.97, zb + 0.07), (wmax, zb + 0.35 * (zbel - zb)), (wbel, zbel),
             (wbel * 0.82, zbel + 0.02), (wbel * 0.45, zbel + 0.045), (0, zbel + 0.055)]
    right = [r[7], r[6], r[5], r[4], r[3], r[2], r[1], r[0]]
    left = [(-y, z) for y, z in r[1:7]]
    return [(x, y, z) for y, z in right + left]


def loft_body(name, stations, pillar_pairs, paint, glass, dims):
    # Casca curva: aneis ao longo do carro, vidro nas faces do para-brisa, laterais e vidro traseiro
    rings = [ring_points(st) for st in stations]
    n = len(rings[0])
    verts = [v for rg in rings for v in rg]
    faces, mats = [], []
    for i in range(len(rings) - 1):
        ka, kb = stations[i][7], stations[i + 1][7]
        for j in range(n):
            k = (j + 1) % n
            faces.append([i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j])
            top = j in (0, n - 1)
            side = j in (1, n - 2)
            g = 0
            if top and ((ka == "ws0" and kb == "ws") or (kb == "rearglass" and ka in ("cabin", "rearglass"))):
                g = 1
            if side and ka in ("ws", "cabin") and kb in ("cabin", "rearglass") and i not in pillar_pairs:
                g = 1
            mats.append(g)
    faces.append(list(range(n)))
    mats.append(0)
    faces.append([(len(rings) - 1) * n + j for j in range(n - 1, -1, -1)])
    mats.append(0)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(paint)
    ob.data.materials.append(glass)
    for pg, m in zip(ob.data.polygons, mats):
        pg.material_index = m
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    sd = ob.modifiers.new("sd", "SUBSURF")
    sd.levels = 2
    sd.render_levels = 2
    bpy.ops.object.modifier_apply(modifier="sd")
    bpy.ops.object.shade_smooth()
    # A suavizacao encolhe a casca: reescala para o comprimento, largura e altura reais
    vs = ob.data.vertices
    lo = [min(v.co[i] for v in vs) for i in range(3)]
    hi = [max(v.co[i] for v in vs) for i in range(3)]
    length, width, top = dims
    for v in vs:
        v.co.x = (v.co.x - (lo[0] + hi[0]) / 2) * length / (hi[0] - lo[0])
        v.co.y = v.co.y * width / (hi[1] - lo[1])
        v.co.z = 0.3 + (v.co.z - lo[2]) * (top - 0.3) / (hi[2] - lo[2])
    ob.data.update()
    return ob


CORSA = [
    (1.90, 0.34, 0.60, 0.60, 0.74, 0.70, 0, "body"),
    (1.80, 0.30, 0.72, 0.72, 0.80, 0.74, 0, "body"),
    (1.40, 0.30, 0.82, 0.82, 0.82, 0.75, 0, "body"),
    (0.85, 0.30, 0.90, 0.90, 0.82, 0.76, 0, "body"),
    (0.62, 0.30, 0.93, 0.93, 0.82, 0.76, 0, "ws0"),
    (0.22, 0.30, 0.94, 1.40, 0.82, 0.76, 0.52, "ws"),
    (0.00, 0.30, 0.94, 1.45, 0.82, 0.76, 0.55, "cabin"),
    (-0.38, 0.30, 0.94, 1.46, 0.82, 0.76, 0.56, "cabin"),
    (-0.52, 0.30, 0.94, 1.46, 0.82, 0.76, 0.56, "cabin"),
    (-1.00, 0.30, 0.93, 1.45, 0.82, 0.76, 0.55, "cabin"),
    (-1.45, 0.30, 0.92, 1.40, 0.82, 0.75, 0.52, "cabin"),
    (-1.72, 0.30, 0.92, 1.18, 0.81, 0.74, 0.5, "rearglass"),
    (-1.86, 0.32, 0.92, 1.00, 0.79, 0.72, 0.45, "rearglass"),
    (-1.90, 0.34, 0.90, 0.90, 0.76, 0.70, 0, "body"),
]
UNO = [
    (1.825, 0.34, 0.62, 0.62, 0.72, 0.68, 0, "body"),
    (1.72, 0.30, 0.78, 0.78, 0.78, 0.73, 0, "body"),
    (1.30, 0.30, 0.90, 0.90, 0.78, 0.73, 0, "body"),
    (0.65, 0.30, 0.94, 0.94, 0.78, 0.73, 0, "ws0"),
    (0.30, 0.30, 0.95, 1.45, 0.78, 0.72, 0.56, "ws"),
    (0.00, 0.30, 0.95, 1.47, 0.78, 0.72, 0.58, "cabin"),
    (-0.35, 0.30, 0.95, 1.47, 0.78, 0.72, 0.58, "cabin"),
    (-0.50, 0.30, 0.95, 1.47, 0.78, 0.72, 0.58, "cabin"),
    (-1.30, 0.30, 0.94, 1.46, 0.78, 0.72, 0.57, "cabin"),
    (-1.58, 0.30, 0.93, 1.45, 0.78, 0.72, 0.56, "cabin"),
    (-1.76, 0.30, 0.92, 1.02, 0.77, 0.71, 0.5, "rearglass"),
    (-1.825, 0.34, 0.88, 0.88, 0.73, 0.68, 0, "body"),
]


def build_corsa():
    paint = mat("corsa_pintura", (0.66, 0.62, 0.5), 0.75)
    mat_tex(paint, paint_texture("corsa_tex", (0.86, 0.85, 0.8), 0.7, 0.8, 11))
    glass = mat("vidro", (0.02, 0.03, 0.04), 0.1, 0.3)
    bump = mat("parachoque", (0.08, 0.08, 0.09), 0.9)
    tire = mat("pneu", (0.02, 0.02, 0.02), 0.95)
    hub = mat("calota", (0.55, 0.56, 0.56), 0.4, 0.7)
    head = mat("farol", (1.0, 0.95, 0.75), 0.3, 0.0, 1.5)
    tail = mat("lanterna", (0.75, 0.04, 0.03), 0.4, 0.0, 1.0)
    trim = mat("friso", (0.04, 0.04, 0.05), 0.8)
    plate = mat("placa", (0.9, 0.9, 0.85), 0.6)
    body = loft_body("carroceria", CORSA, (7,), paint, glass, (3.8, 1.64, 1.45))
    for s in (-1, 1):
        round_off(box("farol_%d" % s, (1.84, s * 0.54, 0.7), (0.1, 0.4, 0.14), head), 0.04, 2)
        round_off(box("lanterna_%d" % s, (-1.88, s * 0.58, 0.8), (0.06, 0.34, 0.14), tail), 0.03, 2)
        box("retrovisor_%d" % s, (0.55, s * 0.74, 0.98), (0.1, 0.12, 0.08), bump)
    round_off(box("parachoque_frente", (1.86, 0, 0.42), (0.18, 1.6, 0.22), bump), 0.05, 2)
    round_off(box("parachoque_tras", (-1.9, 0, 0.42), (0.16, 1.56, 0.22), bump), 0.05, 2)
    box("grade", (1.9, 0, 0.62), (0.04, 0.5, 0.08), trim)
    box("placa_tras", (-1.96, 0, 0.55), (0.02, 0.4, 0.12), plate)
    box("placa_frente", (1.96, 0, 0.45), (0.02, 0.4, 0.12), plate)
    wheels([1.2, -1.15], 1.65, 0.31, 0.21, tire, hub, trim, body)
    export("car_corsa")


def build_uno():
    paint = mat("uno_pintura", (0.68, 0.7, 0.72), 0.6, 0.2)
    mat_tex(paint, paint_texture("uno_tex", (0.8, 0.82, 0.84), 0.6, 0.8, 23))
    glass = mat("vidro", (0.02, 0.03, 0.04), 0.1, 0.3)
    bump = mat("parachoque", (0.08, 0.08, 0.09), 0.9)
    tire = mat("pneu", (0.02, 0.02, 0.02), 0.95)
    hub = mat("calota", (0.55, 0.56, 0.56), 0.4, 0.7)
    head = mat("farol", (1.0, 0.95, 0.75), 0.3, 0.0, 1.5)
    tail = mat("lanterna", (0.75, 0.04, 0.03), 0.4, 0.0, 1.0)
    trim = mat("friso", (0.04, 0.04, 0.05), 0.8)
    plate = mat("placa", (0.9, 0.9, 0.85), 0.6)
    body = loft_body("carroceria", UNO, (6,), paint, glass, (3.65, 1.54, 1.47))
    for s in (-1, 1):
        round_off(box("farol_%d" % s, (1.78, s * 0.55, 0.72), (0.1, 0.34, 0.18), head), 0.03, 2)
        round_off(box("lanterna_%d" % s, (-1.83, s * 0.58, 0.8), (0.06, 0.3, 0.2), tail), 0.03, 2)
        box("retrovisor_%d" % s, (0.55, s * 0.7, 0.98), (0.1, 0.12, 0.08), bump)
    round_off(box("parachoque_frente", (1.82, 0, 0.42), (0.18, 1.52, 0.22), bump), 0.05, 2)
    round_off(box("parachoque_tras", (-1.84, 0, 0.42), (0.16, 1.5, 0.22), bump), 0.05, 2)
    box("grade", (1.85, 0, 0.7), (0.04, 0.5, 0.14), trim)
    box("placa_tras", (-1.9, 0, 0.55), (0.02, 0.4, 0.12), plate)
    box("placa_frente", (1.9, 0, 0.45), (0.02, 0.4, 0.12), plate)
    wheels([1.15, -1.1], 1.55, 0.3, 0.19, tire, hub, trim, body)
    export("car_uno")


def build_lamp():
    conc = mat("concreto", (0.45, 0.45, 0.43), 0.95)
    mat_tex(conc, paint_texture("concreto_tex", (0.68, 0.68, 0.64), 0.1, 0.45, 5))
    metal = mat("metal", (0.16, 0.17, 0.18), 0.6, 0.6)
    mat_tex(metal, paint_texture("metal_tex", (0.2, 0.21, 0.22), 1.0, 0.5, 9))
    insul = mat("isolador", (0.35, 0.2, 0.12), 0.4)
    lens = mat("luminaria_luz", (1.0, 0.8, 0.45), 0.3, 0.0, 3.0)
    cyl("poste", (0, 0, 2.4), 0.15, 4.8, conc, r2=0.09)
    box("cruzeta", (0, 0, 4.3), (0.12, 1.4, 0.1), metal)
    for i, y in enumerate((-0.6, 0.0, 0.6)):
        cyl("isolador_%d" % i, (0, y, 4.42), 0.045, 0.14, insul)
    pts = [(0, 0, 4.8), (0.1, 0, 5.0), (0.45, 0, 5.1), (0.9, 0, 5.04)]
    for i in range(3):
        cyl_between("braco_%d" % i, pts[i], pts[i + 1], 0.04, metal)
    tilt = math.radians(14)
    box("luminaria", (1.05, 0, 4.98), (0.7, 0.28, 0.1), metal, rot=(0, tilt, 0))
    box("lente", (1.07, 0, 4.92), (0.6, 0.22, 0.03), lens, rot=(0, tilt, 0))
    export("street_lamp")


os.makedirs(OUT, exist_ok=True)
for fn in (build_corsa, build_uno, build_lamp):
    reset()
    MATS.clear()
    TEXS.clear()
    fn()

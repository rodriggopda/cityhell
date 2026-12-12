import os
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

REPO = "/home/rodrigo/Workstation/cityhell"
OUT_MODELS = os.path.join(REPO, "assets", "models", "items")
OUT_TEX = os.path.join(REPO, "assets", "textures", "items")
os.makedirs(OUT_MODELS, exist_ok=True)
os.makedirs(OUT_TEX, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_flat_or_smooth(obj, smooth=False):
    for p in obj.data.polygons:
        p.use_smooth = smooth


def create_image(name, width, height, fill_rgba=(0.5, 0.5, 0.5, 1.0)):
    img = bpy.data.images.new(name, width=width, height=height, alpha=True)
    px = list(fill_rgba) * (width * height)
    img.pixels.foreach_set(px)
    return img


def paint_hi_bit_atlas(name, width, height, regions, seed=11, is_emission=False):
    rng = random.Random(seed)
    px = [0.0] * (width * height * 4)
    for y in range(height):
        for x in range(width):
            idx = (y * width + x) * 4
            if is_emission:
                px[idx:idx + 4] = [0.0, 0.0, 0.0, 1.0]
            else:
                px[idx:idx + 4] = [0.16, 0.16, 0.18, 1.0]

    for reg in regions:
        x0, y0, x1, y1 = reg["rect"]
        c_bot = reg["c0"]
        c_top = reg.get("c1", c_bot)
        noise_amp = reg.get("noise", 0.04)
        stripes = reg.get("stripes", None)
        border = reg.get("border", None)
        cross = reg.get("cross", None)
        for y in range(max(0, y0), min(height, y1)):
            t = (y - y0) / max(1, (y1 - y0 - 1))
            for x in range(max(0, x0), min(width, x1)):
                u = (x - x0) / max(1, (x1 - x0 - 1))
                n = (rng.random() - 0.5) * 2.0 * noise_amp
                r = c_bot[0] * (1.0 - t) + c_top[0] * t + n
                g = c_bot[1] * (1.0 - t) + c_top[1] * t + n
                b = c_bot[2] * (1.0 - t) + c_top[2] * t + n

                if stripes:
                    period, col_s, axis = stripes
                    coord = x if axis == "x" else y
                    if (coord // period) % 2 == 0:
                        r, g, b = col_s[0] + n * 0.5, col_s[1] + n * 0.5, col_s[2] + n * 0.5

                if border:
                    bw, col_b = border
                    if (x - x0) < bw or (x1 - 1 - x) < bw or (y - y0) < bw or (y1 - 1 - y) < bw:
                        r, g, b = col_b[0], col_b[1], col_b[2]

                if cross:
                    cx, cy, arm, thick, col_c = cross
                    dx = abs(x - cx)
                    dy = abs(y - cy)
                    if (dx <= thick and dy <= arm) or (dy <= thick and dx <= arm):
                        r, g, b = col_c[0], col_c[1], col_c[2]

                idx = (y * width + x) * 4
                px[idx] = max(0.0, min(0.72 if not is_emission else 1.0, r))
                px[idx + 1] = max(0.0, min(0.72 if not is_emission else 1.0, g))
                px[idx + 2] = max(0.0, min(0.72 if not is_emission else 1.0, b))
                px[idx + 3] = 1.0

    img = bpy.data.images.new(name, width=width, height=height, alpha=True)
    img.pixels.foreach_set(px)
    path = os.path.join(OUT_TEX, f"{name}.png")
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    return img, path


def make_material(name, tex_img, emissive_img=None, roughness=0.82, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = tex_img
    tex.interpolation = "Closest"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    if emissive_img is not None:
        etex = nt.nodes.new("ShaderNodeTexImage")
        etex.image = emissive_img
        etex.interpolation = "Closest"
        nt.links.new(etex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 2.6

    return mat


def assign_uv_box(bm, faces, uv_rect, tex_w, tex_h):
    uv_layer = bm.loops.layers.uv.verify()
    u0 = (uv_rect[0] + 1) / tex_w
    v0 = (uv_rect[1] + 1) / tex_h
    u1 = (uv_rect[2] - 1) / tex_w
    v1 = (uv_rect[3] - 1) / tex_h

    coords = [v.co for f in faces for v in f.verts]
    if not coords:
        return
    xs = [c.x for c in coords]
    ys = [c.y for c in coords]
    zs = [c.z for c in coords]
    min_v = Vector((min(xs), min(ys), min(zs)))
    max_v = Vector((max(xs), max(ys), max(zs)))
    span = max_v - min_v
    span.x = max(span.x, 1e-4)
    span.y = max(span.y, 1e-4)
    span.z = max(span.z, 1e-4)

    for f in faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            c = loop.vert.co
            if az >= ax and az >= ay:
                tu = (c.x - min_v.x) / span.x
                tv = (c.y - min_v.y) / span.y
            elif ax >= ay and ax >= az:
                tu = (c.y - min_v.y) / span.y
                tv = (c.z - min_v.z) / span.z
            else:
                tu = (c.x - min_v.x) / span.x
                tv = (c.z - min_v.z) / span.z
            loop[uv_layer].uv = (u0 + tu * (u1 - u0), v0 + tv * (v1 - v0))


def add_prism(bm, p0, p1, rx, ry, segs=6):
    d = p1 - p0
    length = d.length
    if length < 1e-5:
        return []
    z_axis = d.normalized()
    up = Vector((0, 0, 1)) if abs(z_axis.z) < 0.95 else Vector((0, 1, 0))
    x_axis = up.cross(z_axis).normalized()
    y_axis = z_axis.cross(x_axis).normalized()

    ring0 = []
    ring1 = []
    for i in range(segs):
        a = (2.0 * math.pi * i) / segs
        off = x_axis * (math.cos(a) * rx) + y_axis * (math.sin(a) * ry)
        ring0.append(bm.verts.new(p0 + off))
        ring1.append(bm.verts.new(p1 + off))

    faces = []
    for i in range(segs):
        j = (i + 1) % segs
        faces.append(bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i])))
    faces.append(bm.faces.new(list(reversed(ring0))))
    faces.append(bm.faces.new(ring1))
    return faces


def add_tube_along_points(bm, pts, radii, segs=6, cap_start=True, cap_end=True):
    rings = []
    for idx, p in enumerate(pts):
        if idx == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif idx == len(pts) - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[idx + 1] - pts[idx - 1]).normalized()
        up = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((0, 1, 0))
        xa = up.cross(tang).normalized()
        ya = tang.cross(xa).normalized()
        rx, ry = radii[idx]
        ring = []
        for s in range(segs):
            a = (2.0 * math.pi * s) / segs
            v = bm.verts.new(p + xa * (math.cos(a) * rx) + ya * (math.sin(a) * ry))
            ring.append(v)
        rings.append(ring)

    faces = []
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for s in range(segs):
            ns = (s + 1) % segs
            faces.append(bm.faces.new((r0[s], r0[ns], r1[ns], r1[s])))
    if cap_start:
        faces.append(bm.faces.new(list(reversed(rings[0]))))
    if cap_end:
        faces.append(bm.faces.new(rings[-1]))
    return faces


def add_box(bm, center, size, rot=Euler((0, 0, 0))):
    mat = Matrix.Translation(center) @ rot.to_matrix().to_4x4() @ Matrix.Diagonal((size.x, size.y, size.z, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = res["verts"]
    return [f for f in bm.faces if all(v in verts for v in f.verts)]


def finalize_and_export(bm, name, mat, out_filename):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)

    # Coloca a base exatamente em z = 0 (que vira y = 0 com export_yup=True)
    min_z = min(v.co.z for v in bm.verts)
    for v in bm.verts:
        v.co.z -= min_z

    mesh = bpy.data.meshes.new(name + "_mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    set_flat_or_smooth(obj, smooth=False)

    tri_count = len(mesh.polygons)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    out_path = os.path.join(OUT_MODELS, out_filename)
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )
    dims = obj.dimensions
    print(f"[EXPORT] {out_filename}: {tri_count} tris | size=({dims.x:.2f}, {dims.y:.2f}, {dims.z:.2f}) m")
    return tri_count


def build_crowbar():
    clear_scene()
    W, H = 64, 64
    regions = [
        # Haste vermelha oxidada/gasta (classico pe-de-cabra de obra)
        {"rect": (0, 0, 32, 64), "c0": (0.42, 0.08, 0.07), "c1": (0.58, 0.14, 0.11), "noise": 0.05},
        # Pontas de aco forjado polido/cinza com ferrugem leve
        {"rect": (32, 0, 64, 64), "c0": (0.30, 0.33, 0.37), "c1": (0.56, 0.59, 0.63), "noise": 0.05},
    ]
    img, _ = paint_hi_bit_atlas("item_crowbar", W, H, regions, seed=101)
    mat = make_material("crowbar_mat", img, roughness=0.68, metallic=0.35)

    bm = bmesh.new()
    # Deitado plano sobre XY (altura ~0.04 m, comprimento ~0.72 m)
    shaft_pts = [
        Vector((-0.34, 0.0, 0.022)),
        Vector((-0.26, 0.0, 0.022)),
        Vector((0.0, 0.0, 0.022)),
        Vector((0.20, 0.0, 0.022)),
    ]
    shaft_r = [(0.015, 0.015)] * 4
    f_shaft = add_tube_along_points(bm, shaft_pts, shaft_r, segs=6, cap_start=False, cap_end=False)
    assign_uv_box(bm, f_shaft, (0, 0, 32, 64), W, H)

    # Gancho curvo na frente (+X)
    hook_pts = [
        Vector((0.20, 0.0, 0.022)),
        Vector((0.28, 0.025, 0.022)),
        Vector((0.32, 0.085, 0.022)),
        Vector((0.29, 0.135, 0.022)),
    ]
    hook_r = [(0.015, 0.015), (0.015, 0.016), (0.012, 0.022), (0.008, 0.028)]
    f_hook = add_tube_along_points(bm, hook_pts, hook_r, segs=6, cap_start=False, cap_end=True)

    # Dois dentes da fenda do gancho
    f_prong1 = add_box(bm, Vector((0.268, 0.148, 0.029)), Vector((0.045, 0.018, 0.011)), Euler((0, 0, -0.55)))
    f_prong2 = add_box(bm, Vector((0.268, 0.148, 0.015)), Vector((0.045, 0.018, 0.011)), Euler((0, 0, -0.55)))

    # Ponta achatada traseira (-X)
    tip_pts = [
        Vector((-0.34, 0.0, 0.022)),
        Vector((-0.39, -0.012, 0.022)),
        Vector((-0.43, -0.028, 0.022)),
    ]
    tip_r = [(0.015, 0.015), (0.010, 0.022), (0.004, 0.026)]
    f_tip = add_tube_along_points(bm, tip_pts, tip_r, segs=6, cap_start=False, cap_end=True)

    assign_uv_box(bm, f_hook + f_prong1 + f_prong2 + f_tip, (32, 0, 64, 64), W, H)
    return finalize_and_export(bm, "item_crowbar", mat, "item_crowbar.glb")


def build_bat():
    clear_scene()
    W, H = 64, 64
    regions = [
        # Madeira desgastada
        {"rect": (0, 0, 32, 64), "c0": (0.34, 0.21, 0.11), "c1": (0.54, 0.37, 0.20), "noise": 0.05},
        # Fita isolante / grip escuro na empunhadura
        {"rect": (32, 0, 64, 32), "c0": (0.10, 0.10, 0.12), "c1": (0.18, 0.18, 0.20), "noise": 0.03,
         "stripes": (3, (0.07, 0.07, 0.08), "y")},
        # Metal (abracadeira e pregos)
        {"rect": (32, 32, 64, 64), "c0": (0.34, 0.36, 0.39), "c1": (0.56, 0.58, 0.62), "noise": 0.04},
    ]
    img, _ = paint_hi_bit_atlas("item_bat", W, H, regions, seed=202)
    mat = make_material("bat_mat", img, roughness=0.84, metallic=0.1)

    bm = bmesh.new()
    # Cabo (grip)
    grip_pts = [
        Vector((-0.39, 0.0, 0.042)),
        Vector((-0.36, 0.0, 0.042)),
        Vector((-0.14, 0.0, 0.042)),
    ]
    grip_r = [(0.024, 0.024), (0.017, 0.017), (0.020, 0.020)]
    f_grip = add_tube_along_points(bm, grip_pts, grip_r, segs=8, cap_start=True, cap_end=False)
    assign_uv_box(bm, f_grip, (32, 0, 64, 32), W, H)

    # Corpo de madeira engrossando ate a cabeca
    wood_pts = [
        Vector((-0.14, 0.0, 0.042)),
        Vector((0.05, 0.0, 0.042)),
        Vector((0.26, 0.0, 0.042)),
        Vector((0.37, 0.0, 0.042)),
        Vector((0.40, 0.0, 0.042)),
    ]
    wood_r = [(0.020, 0.020), (0.030, 0.030), (0.041, 0.041), (0.039, 0.039), (0.022, 0.022)]
    f_wood = add_tube_along_points(bm, wood_pts, wood_r, segs=8, cap_start=False, cap_end=True)
    assign_uv_box(bm, f_wood, (0, 0, 32, 64), W, H)

    # Abracadeira metalica + 4 pregos curtos para silhueta improvisada
    f_metal = []
    f_metal += add_tube_along_points(
        bm,
        [Vector((0.20, 0.0, 0.042)), Vector((0.25, 0.0, 0.042))],
        [(0.044, 0.044), (0.044, 0.044)],
        segs=8,
    )
    for x_pos, ang in [(0.28, 0.3), (0.31, 1.8), (0.34, 3.3), (0.29, 4.9)]:
        dx = 0.0
        dy = math.cos(ang) * 0.068
        dz = math.sin(ang) * 0.068
        p0 = Vector((x_pos, math.cos(ang) * 0.032, 0.042 + math.sin(ang) * 0.032))
        p1 = Vector((x_pos + dx, dy, 0.042 + dz))
        f_metal += add_prism(bm, p0, p1, 0.0045, 0.0045, segs=4)

    assign_uv_box(bm, f_metal, (32, 32, 64, 64), W, H)
    return finalize_and_export(bm, "item_bat", mat, "item_bat.glb")


def build_inhibitor():
    clear_scene()
    W, H = 64, 64
    regions = [
        # Corpo medico metalico grafite/cinza claro (<= 0.70)
        {"rect": (0, 0, 32, 32), "c0": (0.24, 0.27, 0.30), "c1": (0.50, 0.54, 0.58), "noise": 0.03},
        # Tampa e anel de seguranca laranja/amarelo tecnico
        {"rect": (32, 0, 64, 32), "c0": (0.58, 0.36, 0.08), "c1": (0.68, 0.48, 0.14), "noise": 0.03},
        # Ampola de liquido ciano-esmeralda (brilha no escuro)
        {"rect": (0, 32, 32, 64), "c0": (0.12, 0.56, 0.62), "c1": (0.28, 0.70, 0.72), "noise": 0.03},
        # Acabamento escuro / clip
        {"rect": (32, 32, 64, 64), "c0": (0.11, 0.13, 0.16), "c1": (0.20, 0.22, 0.26), "noise": 0.02},
    ]
    img, _ = paint_hi_bit_atlas("item_inhibitor", W, H, regions, seed=303, is_emission=False)

    em_regions = [
        {"rect": (0, 32, 32, 64), "c0": (0.18, 0.85, 0.92), "c1": (0.45, 0.98, 1.0), "noise": 0.02},
    ]
    eimg, _ = paint_hi_bit_atlas("item_inhibitor_em", W, H, em_regions, seed=304, is_emission=True)
    mat = make_material("inhibitor_mat", img, emissive_img=eimg, roughness=0.55, metallic=0.25)

    bm = bmesh.new()
    # Auto-injetor compacto em pe (~0.24 m de altura, escala bem legivel em isometrica)
    # Base emborrachada
    f_dark = add_tube_along_points(
        bm,
        [Vector((0, 0, 0.0)), Vector((0, 0, 0.035))],
        [(0.044, 0.044), (0.042, 0.042)],
        segs=8,
    )
    # Ampola luminosa central (vidro/liquido)
    f_glow = add_tube_along_points(
        bm,
        [Vector((0, 0, 0.035)), Vector((0, 0, 0.145))],
        [(0.034, 0.034), (0.034, 0.034)],
        segs=8,
    )
    # 3 hastes de protecao ao redor da ampola
    f_body = []
    for k in range(3):
        a = (2.0 * math.pi * k) / 3.0
        p0 = Vector((math.cos(a) * 0.041, math.sin(a) * 0.041, 0.032))
        p1 = Vector((math.cos(a) * 0.041, math.sin(a) * 0.041, 0.155))
        f_body += add_prism(bm, p0, p1, 0.008, 0.008, segs=4)

    # Corpo superior metalico
    f_body += add_tube_along_points(
        bm,
        [Vector((0, 0, 0.145)), Vector((0, 0, 0.205))],
        [(0.045, 0.045), (0.042, 0.042)],
        segs=8,
    )
    # Botao/tampa de seguranca amarela no topo
    f_cap = add_tube_along_points(
        bm,
        [Vector((0, 0, 0.205)), Vector((0, 0, 0.245))],
        [(0.036, 0.036), (0.030, 0.030)],
        segs=8,
    )
    # Anel trava lateral
    f_cap += add_box(bm, Vector((0.045, 0.0, 0.185)), Vector((0.022, 0.018, 0.036)))

    assign_uv_box(bm, f_body, (0, 0, 32, 32), W, H)
    assign_uv_box(bm, f_cap, (32, 0, 64, 32), W, H)
    assign_uv_box(bm, f_glow, (0, 32, 32, 64), W, H)
    assign_uv_box(bm, f_dark, (32, 32, 64, 64), W, H)
    return finalize_and_export(bm, "item_inhibitor", mat, "item_inhibitor.glb")


def build_blood_bag():
    clear_scene()
    W, H = 64, 64
    regions = [
        # Vinil com sangue vermelho escuro
        {"rect": (0, 0, 32, 64), "c0": (0.28, 0.02, 0.03), "c1": (0.48, 0.06, 0.07), "noise": 0.04,
         "border": (2, (0.52, 0.48, 0.44))},
        # Etiqueta medica clara (<= 0.70) com cruz vermelha
        {"rect": (32, 0, 64, 32), "c0": (0.62, 0.60, 0.56), "c1": (0.68, 0.66, 0.62), "noise": 0.02,
         "border": (1, (0.36, 0.34, 0.32)), "cross": (48, 16, 7, 2, (0.58, 0.09, 0.09))},
        # Tubo e conectores
        {"rect": (32, 32, 64, 64), "c0": (0.48, 0.46, 0.44), "c1": (0.62, 0.58, 0.54), "noise": 0.02},
    ]
    img, _ = paint_hi_bit_atlas("item_blood_bag", W, H, regions, seed=404)
    mat = make_material("blood_bag_mat", img, roughness=0.62, metallic=0.0)

    bm = bmesh.new()
    # Bolsa deitada no chao (almofada de vinil ~0.26 x 0.18 x 0.065 m)
    bag_pts = [
        Vector((-0.12, 0.0, 0.032)),
        Vector((-0.07, 0.0, 0.036)),
        Vector((0.0, 0.0, 0.038)),
        Vector((0.07, 0.0, 0.036)),
        Vector((0.12, 0.0, 0.032)),
    ]
    bag_r = [
        (0.082, 0.010),
        (0.090, 0.030),
        (0.094, 0.036),
        (0.090, 0.030),
        (0.082, 0.010),
    ]
    f_bag = add_tube_along_points(bm, bag_pts, bag_r, segs=8, cap_start=True, cap_end=True)
    # Borda selada ao redor da bolsa
    f_bag += add_box(bm, Vector((0.0, 0.0, 0.028)), Vector((0.26, 0.195, 0.010)))
    assign_uv_box(bm, f_bag, (0, 0, 32, 64), W, H)

    # Etiqueta branca com cruz vermelha no topo da bolsa
    f_label = add_box(bm, Vector((0.0, 0.0, 0.074)), Vector((0.12, 0.11, 0.005)))
    assign_uv_box(bm, f_label, (32, 0, 64, 32), W, H)

    # Conectores superiores e mangueira dobrada ao lado
    f_tube = []
    f_tube += add_prism(bm, Vector((0.125, -0.028, 0.030)), Vector((0.165, -0.028, 0.030)), 0.011, 0.011, segs=6)
    f_tube += add_prism(bm, Vector((0.125, 0.028, 0.030)), Vector((0.165, 0.028, 0.030)), 0.011, 0.011, segs=6)
    hose_pts = [
        Vector((0.162, 0.028, 0.030)),
        Vector((0.205, 0.060, 0.022)),
        Vector((0.180, 0.125, 0.014)),
        Vector((0.095, 0.145, 0.014)),
        Vector((0.020, 0.125, 0.014)),
    ]
    f_tube += add_tube_along_points(bm, hose_pts, [(0.008, 0.008)] * len(hose_pts), segs=6)
    assign_uv_box(bm, f_tube, (32, 32, 64, 64), W, H)

    return finalize_and_export(bm, "item_blood_bag", mat, "item_blood_bag.glb")


def build_moto_parts():
    clear_scene()
    W, H = 64, 64
    regions = [
        # Caixa/carcaca da bateria 12V preta-grafite
        {"rect": (0, 0, 32, 32), "c0": (0.10, 0.11, 0.13), "c1": (0.18, 0.20, 0.23), "noise": 0.02,
         "border": (2, (0.28, 0.29, 0.32))},
        # Etiqueta amarela/vermelha de oficina na bateria + borne positivo
        {"rect": (32, 0, 64, 32), "c0": (0.58, 0.42, 0.10), "c1": (0.68, 0.52, 0.14), "noise": 0.03,
         "stripes": (4, (0.54, 0.12, 0.10), "y")},
        # Metal usinado (coroa, vela, chave de boca)
        {"rect": (0, 32, 32, 64), "c0": (0.34, 0.37, 0.40), "c1": (0.56, 0.59, 0.62), "noise": 0.04},
        # Ceramica da vela / filtro laranja-claro
        {"rect": (32, 32, 64, 64), "c0": (0.56, 0.54, 0.50), "c1": (0.68, 0.66, 0.62), "noise": 0.02},
    ]
    img, _ = paint_hi_bit_atlas("item_moto_parts", W, H, regions, seed=505)
    mat = make_material("moto_parts_mat", img, roughness=0.76, metallic=0.22)

    bm = bmesh.new()
    # Bateria 12V de moto (~0.20 x 0.13 x 0.18 m)
    f_bat = add_box(bm, Vector((-0.07, 0.0, 0.095)), Vector((0.20, 0.13, 0.18)))
    f_bat += add_box(bm, Vector((-0.07, 0.0, 0.190)), Vector((0.21, 0.14, 0.022)))
    assign_uv_box(bm, f_bat, (0, 0, 32, 32), W, H)

    # Faixa / adesivo frontal da bateria + capa vermelha do borne positivo
    f_lbl = add_box(bm, Vector((-0.07, -0.068, 0.10)), Vector((0.15, 0.008, 0.08)))
    f_lbl += add_box(bm, Vector((-0.13, 0.0, 0.214)), Vector((0.032, 0.032, 0.026)))
    assign_uv_box(bm, f_lbl, (32, 0, 64, 32), W, H)

    # Borne negativo + engrenagem/coroa de moto ao lado + chave de vela
    f_met = add_box(bm, Vector((-0.01, 0.0, 0.214)), Vector((0.028, 0.028, 0.024)))
    # Coroa dentada encostada na bateria
    f_met += add_tube_along_points(
        bm,
        [Vector((0.085, 0.02, 0.012)), Vector((0.085, 0.02, 0.030))],
        [(0.085, 0.085), (0.085, 0.085)],
        segs=12,
    )
    # Corpo metalico da vela de ignicao
    f_met += add_prism(bm, Vector((0.09, -0.095, 0.020)), Vector((0.135, -0.085, 0.020)), 0.015, 0.015, segs=6)
    assign_uv_box(bm, f_met, (0, 32, 32, 64), W, H)

    # Isolador ceramico branco-sujo da vela de ignicao
    f_cer = add_prism(bm, Vector((0.135, -0.085, 0.020)), Vector((0.195, -0.072, 0.020)), 0.011, 0.011, segs=6)
    assign_uv_box(bm, f_cer, (32, 32, 64, 64), W, H)

    return finalize_and_export(bm, "item_moto_parts", mat, "item_moto_parts.glb")


if __name__ == "__main__":
    totals = {
        "item_crowbar.glb": build_crowbar(),
        "item_bat.glb": build_bat(),
        "item_inhibitor.glb": build_inhibitor(),
        "item_blood_bag.glb": build_blood_bag(),
        "item_moto_parts.glb": build_moto_parts(),
    }
    print("DONE:", totals)

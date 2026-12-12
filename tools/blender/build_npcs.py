# Kit modular de NPCs humanos civis: 2 corpos base (masculino e feminino) com o rig comum de 65 ossos
# e pecas intercambiaveis (cabelo, barba, roupas de cima e de baixo, calcados, acessorios) como malhas separadas.
# Todas as pecas de um corpo dividem um atlas neutro 512x512 a 64 px/m. A cor de cada peca e aplicada no motor
# (scripts/npc_appearance.gd), entao uma peca serve para muitas paletas. As aparencias sao propostas abertas.
#
# Uso:
#   blender -b --python tools/blender/build_npcs.py -- [male] [female] [--preview DIR] [--checker DIR]
import importlib.util
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("bcr", os.path.join(HERE, "build_characters_rigged.py"))
bc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bc)
OUT = os.path.abspath(os.path.join(HERE, "..", "..", "assets", "models", "npc"))
ATLAS = 512
NEUTRAL = (0.70, 0.70, 0.70)

# Parametros por corpo base: comprimento da manga inteira e queda da barra
SEX = {
    "male": dict(base="Superhero_Male_FullBody.gltf", sleeve=0.695, hem_drop=0.04, seed=300, beard=True, skirt=False),
    "female": dict(base="Superhero_Female_FullBody.gltf", sleeve=0.665, hem_drop=0.03, seed=400, beard=False, skirt=True),
}

# Roupas de cima: nome -> (id de pintura, manga ate x, altura da barra acima do osso da pelve, aberta na frente, volume extra, triangulos)
TOPS = {
    "top_tee": (bc.PART_SHIRT, 0.44, 0.03, False, -0.004, 700),
    "top_long": (bc.PART_SHIRT, None, 0.03, False, 0.0, 850),
    "top_tank": (bc.PART_SHIRT, 0.20, 0.03, False, -0.004, 480),
    "top_jacket": (bc.PART_JACKET, None, -0.01, False, 0.0, 960),
    "top_puffer": (bc.PART_JACKET, None, -0.03, False, 0.014, 820),
    "top_vest": (bc.PART_JACKET, 0.20, 0.01, False, 0.010, 560),
    "top_hoodie": (bc.PART_JACKET, None, -0.02, False, 0.018, 900),
    "top_labcoat": (bc.PART_SHIRT, None, -0.02, False, 0.012, 760),  # a aba de baixo e um anel unico (make_skirt)
    "top_tee_big": (bc.PART_SHIRT, 0.44, -0.10, False, 0.010, 760),
    "top_dress": (bc.PART_SHIRT, 0.30, 0.02, False, -0.002, 560),  # corpete do vestido: so no corpo feminino
}
# Roupas de baixo: nome -> (barra z ou "knee", volume base, volume extra na perna, triangulos, bolsos cargo)
BOTTOMS = {
    "bottom_slim": (0.135, 0.020, 0.014, 780, False),
    "bottom_baggy": (0.135, 0.026, 0.034, 780, False),
    "bottom_cargo": (0.135, 0.024, 0.018, 780, True),
    "bottom_shorts": ("knee", 0.022, 0.018, 520, False),
    "bottom_cropped": ("calf", 0.021, 0.012, 640, False),
    "bottom_flare": (0.135, 0.022, 0.058, 780, False),
}
# Calcados: nome -> (altura, volume, triangulos)
SHOES = {
    "shoes_boots": (0.295, 0.018, 460),
    "shoes_sneakers": (0.14, 0.024, 360),
    "shoes_low": (0.11, 0.018, 300),
}
# Cabelos do pacote Quaternius: nome -> (arquivo, esticar, pivo)
HAIRS = {
    "hair_buzzed": ("Hair_Buzzed", 1.0, 0.17),
    "hair_parted": ("Hair_SimpleParted", 1.15, 0.17),
    "hair_swept": ("Hair_SimpleParted", 1.85, 0.17),
    "hair_bob": ("Hair_Long", 1.05, -0.03),
    "hair_mid": ("Hair_Long", 1.5, -0.03),
    "hair_long": ("Hair_Long", 2.05, -0.03),
}
DEFAULT_LOOK = {
    "male": ["skin", "shirt", "top_long", "bottom_slim", "belt", "shoes_boots", "hair_parted"],
    "female": ["skin", "shirt", "top_long", "bottom_slim", "belt", "shoes_boots", "hair_mid"],
}


def snap_hem(ob, z, band=0.14):
    """Barra reta: alinha ao plano z os vertices de borda perto dele (roupa limpa, sem dentes da malha base)."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for v in bm.verts:
        if v.is_boundary and abs(v.co.z - z) < band:
            v.co.z = z
    bm.to_mesh(ob.data)
    bm.free()


def clean_shell(body, name, keep, off, cuts=(), split=(), drop=None, drop_face=None, tris=None, **kw):
    """Casca de roupa com bordas retas: gera a malha folgada, corta por planos (pontos, normal para o lado removido)
    e so depois reduz os triangulos. `split` corta sem remover (para depois descartar faixas via `drop`)."""
    ob = bc.make_shell(body, name, keep, off, drop_face=drop_face, target_tris=None, **kw)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for co, no, clear in [(c[0], c[1], True) for c in cuts] + [(c[0], c[1], False) for c in split]:
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=co, plane_no=no, clear_outer=clear)
    if drop is not None:
        for f in list(bm.faces):
            if drop(f.calc_center_median()):
                bm.faces.remove(f)
        for v in list(bm.verts):
            if not v.link_faces:
                bm.verts.remove(v)
    bm.to_mesh(ob.data)
    bm.free()
    if tris:
        bc.decimate_to_tris(ob, tris, preserve_uv=False)
    ob.data.shade_smooth()
    return ob


def straighten_opening(ob, z_lo, z_hi, half=0.05):
    """Abertura frontal reta: encosta os vertices da borda central em x = +-half."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for v in bm.verts:
        if v.is_boundary and v.co.y < 0.0 and abs(v.co.x) < 0.09 and z_lo < v.co.z < z_hi:
            v.co.x = half if v.co.x > 0 else -half
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.shade_smooth()


def import_hair(file, name, arm, stretch, pivot, head_z, tris, scale=1.05):
    objs = bc.import_gltf(os.path.join(bc.SRC, "hair", file + ".gltf"))
    ob = next(o for o in objs if o.type == "MESH" and not o.name.startswith("Icosphere"))
    for o in [o for o in objs if o is not ob]:
        bpy.data.objects.remove(o, do_unlink=True)
    ob.parent = None
    ob.name = name
    piv = head_z + pivot
    hc = Vector((0.0, 0.025, head_z + 0.11))
    for v in ob.data.vertices:
        if v.co.z < piv:
            v.co.z = piv - (piv - v.co.z) * stretch
        d = v.co - hc
        v.co = hc + Vector((d.x * scale, d.y * scale, d.z * 1.02))
    bc.weld_mesh(ob, 1e-4)
    bc.decimate_to_tris(ob, tris, preserve_uv=False)
    ob.data.shade_smooth()
    bc.rigid_to_bone(ob, arm, "Head")
    return ob


def make_skirt(body, arm, z_top, z_hem, rings=7, sides=20, name="bottom_skirt", off0=0.046, flare=0.115):
    """Saia em anel: cada anel segue a largura e a profundidade do corpo naquela altura e abre para baixo."""
    verts = [v.co for v in body.data.vertices]
    prof = []
    for k in range(rings):
        t = k / (rings - 1)
        z = z_top + (z_hem - z_top) * t
        band = [c for c in verts if abs(c.z - z) < 0.045 and abs(c.x) < 0.30]
        xe = max(abs(c.x) for c in band)
        y0, y1 = min(c.y for c in band), max(c.y for c in band)
        prof.append([z, xe, (y0 + y1) * 0.5, (y1 - y0) * 0.5])
    for col in (1, 2, 3):  # suaviza para nao copiar o ruido da malha
        vals = [p[col] for p in prof]
        for k in range(1, rings - 1):
            prof[k][col] = (vals[k - 1] + vals[k] * 2 + vals[k + 1]) / 4
    bm = bmesh.new()
    grid = []
    for k, (z, xe, cy, ry) in enumerate(prof):
        t = k / (rings - 1)
        off = off0 + flare * t ** 1.3
        ring = []
        for j in range(sides):
            a = 2 * math.pi * j / sides
            ring.append(bm.verts.new((math.cos(a) * (xe + off), cy + math.sin(a) * (ry + off), z)))
        grid.append(ring)
    for k in range(rings - 1):
        for j in range(sides):
            a, b = grid[k][j], grid[k][(j + 1) % sides]
            c, d = grid[k + 1][(j + 1) % sides], grid[k + 1][j]
            bm.faces.new((a, b, c, d))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    n = len(me.vertices)
    wl, wr, wp = np.zeros(n), np.zeros(n), np.zeros(n)
    for i, v in enumerate(me.vertices):
        t = min(1.0, max(0.0, (z_top - v.co.z) / (z_top - z_hem)))
        thigh = min(0.9, bc.smoothstep(0.0, 0.85, t) * 1.1)
        side = min(1.0, max(0.0, 0.5 + v.co.x / 0.09))  # 1 = lado esquerdo do corpo
        wl[i], wr[i], wp[i] = thigh * side, thigh * (1 - side), 1.0 - thigh
    bc.rigid_to_bone(ob, arm, "pelvis", weights=[("pelvis", wp), ("thigh_l", wl), ("thigh_r", wr)])
    for p in me.polygons:
        p.use_smooth = True
    return ob


def import_animations():
    actions = {}
    for lib, table in (("anim/UAL1_Standard.glb", bc.ANIMS), ("anim2/UAL2_Standard.glb", bc.ANIMS2)):
        objs = bc.import_gltf(os.path.join(bc.SRC, lib))
        for out_name, src_name in table.items():
            act = bpy.data.actions[src_name]
            act.name = out_name
            act.use_fake_user = True
            actions[out_name] = act
        for o in objs:
            bpy.data.objects.remove(o, do_unlink=True)
    return actions


def show_look(parts, names):
    for ob, _ in parts:
        hide = ob.name not in names
        ob.hide_render = hide
        ob.hide_viewport = hide


def build_kit(sex, preview_dir=None, checker_dir=None):
    P = SEX[sex]
    key = "npc_kit_" + sex
    bc.reset_scene()
    bpy.context.scene.render.fps = 30
    seed = P["seed"]
    actions = import_animations()

    objs = bc.import_gltf(os.path.join(bc.SRC, "base", P["base"]))
    arm = next(o for o in objs if o.type == "ARMATURE")
    arm.name = key + "_rig"
    arm.data.name = key + "_rig"
    body = next(o for o in objs if o.type == "MESH" and len(o.data.vertices) > 3000)
    for o in list(objs):
        if o.type == "MESH" and o is not body:
            bpy.data.objects.remove(o, do_unlink=True)
    for pb in arm.pose.bones:
        pb.custom_shape = None

    pelvis_z = bc.bone_pos(arm, "pelvis").z
    neck_z = bc.bone_pos(arm, "neck_01").z
    head_z = bc.bone_pos(arm, "Head").z
    arm_z = bc.bone_pos(arm, "upperarm_l").z
    knee_z = bc.bone_pos(arm, "calf_l").z
    foot_x = abs(bc.bone_pos(arm, "foot_l").x)
    eye_z = head_z + 0.098
    head_top = max(v.co.z for v in body.data.vertices)
    ss = bc.smoothstep
    hem_z = pelvis_z - P["hem_drop"]
    parts = []  # (objeto, id de pintura)

    def add(ob, pid):
        parts.append((ob, pid))
        return ob

    def surf_y(obj, x0, z0, front=True, dx=0.05, dz=0.05):
        ys = [v.co.y for v in obj.data.vertices if abs(v.co.x - x0) < dx and abs(v.co.z - z0) < dz]
        return (min(ys) if front else max(ys)) if ys else (0.12 if not front else -0.12)

    def surf_x(obj, z0, side, dz=0.05):
        xs = [v.co.x for v in obj.data.vertices if abs(v.co.z - z0) < dz and v.co.x * side > 0.04 and abs(v.co.x) < 0.30]
        return max(xs, key=lambda q: abs(q)) if xs else side * 0.18

    # ---- camisa de baixo (aparece sob jaquetas abertas e coletes)
    shirt = clean_shell(
        body, "shirt",
        lambda v: pelvis_z - 0.05 < v.co.z < neck_z + 0.075 and abs(v.co.x) < 0.215 and (v.co.y < 0.08 or v.co.z > neck_z - 0.09),
        lambda v: 0.010, cuts=[((0, 0, pelvis_z + 0.01), (0, 0, -1)), ((0, 0, neck_z + 0.055), (0, 0, 1))],
        noise_amp=0.002, seed=seed, tris=240,
    )
    add(shirt, bc.PART_SHIRT)

    # ---- roupas de cima (bordas cortadas por plano: barra, gola e mangas retas)
    for i, (name, (pid, sleeve, rise, opened, extra, tris)) in enumerate(TOPS.items()):
        if name == "top_dress" and not P["skirt"]:
            continue
        sx = sleeve or P["sleeve"]
        hz = pelvis_z + rise

        def keep(v, sx=sx, hz=hz):
            x, z = abs(v.co.x), v.co.z
            if z > neck_z + 0.075 or z < hz - 0.06 or x > sx + 0.05:
                return False
            return x < 0.23 or abs(z - arm_z) < 0.22

        def gapf(f, hz=hz):
            c = f.calc_center_median()
            return abs(c.x) < 0.042 + 0.008 * max(0.0, (c.z - hz) / 0.55) and c.y < 0.0 and f.normal.y < -0.08 and c.z < neck_z - 0.04

        def off(v, extra=extra):
            return (0.036 if abs(v.co.x) < 0.20 else 0.030) + extra

        ob = clean_shell(
            body, name, keep, off,
            cuts=[((0, 0, hz), (0, 0, -1)), ((0, 0, neck_z + 0.045), (0, 0, 1)), ((sx, 0, 0), (1, 0, 0)), ((-sx, 0, 0), (-1, 0, 0))],
            drop_face=gapf if opened else None, tris=tris, noise_amp=0.004, seed=seed + 3 + i, smooth=8, min_off=0.022 + min(extra, 0.0),
        )
        if opened:
            straighten_opening(ob, hz + 0.04, neck_z - 0.02)
        if name == "top_labcoat":
            bc.attach_to_rig(ob, arm)
            tail = make_skirt(body, arm, pelvis_z + 0.03, pelvis_z - 0.36, rings=6, name="coat_tail", off0=0.056, flare=0.035)
            ob = bc.join_objects([ob, tail], "top_labcoat")
        add(ob, pid)

    # ---- roupas de baixo
    pants_ref = None
    for i, (name, (cuff, off0, off1, tris, pockets)) in enumerate(BOTTOMS.items()):
        cz = knee_z + 0.10 if cuff == "knee" else (knee_z - 0.12 if cuff == "calf" else cuff)
        ob = clean_shell(
            body, name,
            lambda v, cz=cz: cz - 0.05 < v.co.z < pelvis_z + 0.13 and abs(v.co.x) < 0.30,
            lambda v, cz=cz, off0=off0, off1=off1: off0 + off1 * ss(cz + 0.22, cz, v.co.z),
            cuts=[((0, 0, cz), (0, 0, -1)), ((0, 0, pelvis_z + 0.105), (0, 0, 1))],
            noise_amp=0.004, seed=seed + 7 + i, smooth=4, min_off=0.014, tris=tris,
        )
        if name == "bottom_slim":
            pants_ref = ob
        if pockets:
            pk = []
            for side in (-1, 1):
                ox = surf_x(ob, 0.68, side)
                b = bc.box_mesh(f"cargo_{side}", (ox + side * 0.010, bc.bone_pos(arm, "thigh_l").y + 0.005, 0.68), (0.042, 0.135, 0.175), bevel=0.010, segments=1)
                bc.rigid_to_bone(b, arm, "thigh_l" if side > 0 else "thigh_r")
                pk.append(b)
            bc.attach_to_rig(ob, arm)
            ob = bc.join_objects([ob] + pk, name)
        add(ob, bc.PART_PANTS)

    # ---- saia (so no corpo feminino): aneis seguindo o quadril, abre em sino, pesos nas coxas
    if P["skirt"]:
        add(make_skirt(body, arm, pelvis_z + 0.08, knee_z + 0.10, flare=0.085), bc.PART_PANTS)

    belt = clean_shell(
        body, "belt", lambda v: pelvis_z + 0.01 < v.co.z < pelvis_z + 0.10 and abs(v.co.x) < 0.26, lambda v: 0.054,
        cuts=[((0, 0, pelvis_z + 0.022), (0, 0, -1)), ((0, 0, pelvis_z + 0.082), (0, 0, 1))], tris=220, min_off=0.04, smooth=3,
    )
    add(belt, bc.PART_BELT)

    # ---- calcados
    for i, (name, (top, off0, tris)) in enumerate(SHOES.items()):
        ob = clean_shell(
            body, name, lambda v, top=top: v.co.z < top + 0.05 and abs(v.co.x) > 0.02,
            lambda v, top=top, off0=off0: off0 - 0.006 * ss(top - 0.18, top, v.co.z),
            cuts=[((0, 0, top), (0, 0, 1))], noise_amp=0.003, seed=seed + 9 + i, smooth=5, min_off=0.011, tris=tris,
        )
        add(ob, bc.PART_BOOTS)

    # ---- cabelos, barba e volumes de cabeca (feitos antes de recortar o corpo)
    for name, (file, stretch, pivot) in HAIRS.items():
        hob = import_hair(file, name, arm, stretch, pivot, head_z, 520)
        if file == "Hair_Long" and not P["skirt"]:
            # na cabeca masculina o cabelo longo deixa o topo careca: junta um couro cabeludo
            cap = import_hair("Hair_SimpleParted", name + "_cap", arm, 1.15, 0.17, head_z, 240)
            hob = bc.join_objects([hob, cap], name)
            hob.data.shade_smooth()
        add(hob, bc.PART_HAIR)
    if P["beard"]:
        add(import_hair("Hair_Beard", "beard", arm, 1.0, 0.0, head_z, 260, scale=1.0), bc.PART_HAIR)
    puff = clean_shell(body, "hair_puff", lambda v: v.co.z > eye_z + 0.005 and abs(v.co.x) < 0.17, lambda v: 0.048,
                       cuts=[((0, 0, eye_z + 0.035), (0, 0, -1))], noise_amp=0.012, seed=seed + 21, smooth=8, min_off=0.03, tris=320)
    add(puff, bc.PART_HAIR)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.055, location=(0.0, 0.105, head_z + 0.16))
    bun = bpy.context.active_object
    bun.name = "hair_bun"
    bun.scale = (1.0, 0.9, 0.85)
    bpy.ops.object.transform_apply(scale=True)
    bun.data.shade_smooth()
    bc.rigid_to_bone(bun, arm, "Head")
    add(bun, bc.PART_HAIR)

    # cabelo cacheado: nuvem de bolas sobre a cabeca, sem cobrir o rosto
    hcc = Vector((0.0, 0.025, head_z + 0.11))
    balls = []
    n_pts = 46
    for i in range(n_pts):
        zf = 1.0 - 2.0 * (i + 0.5) / n_pts
        r_xy = math.sqrt(max(0.0, 1.0 - zf * zf))
        a = i * 2.399963
        d = Vector((math.cos(a) * r_xy, math.sin(a) * r_xy, zf))
        if d.z < -0.25:
            continue
        if d.y < -0.35 and d.z < 0.55:
            continue  # testa e rosto livres
        c = hcc + d * 0.088
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.050 + 0.006 * math.sin(i * 1.7), location=c)
        balls.append(bpy.context.active_object)
    curly = bc.join_objects(balls, "hair_curly")
    curly.data.shade_smooth()
    bc.rigid_to_bone(curly, arm, "Head")
    add(curly, bc.PART_HAIR)

    def cap_keep(z0):
        return lambda v: v.co.z > eye_z + z0 - 0.04 and abs(v.co.x) < 0.17

    cap = clean_shell(body, "acc_cap", cap_keep(0.045), lambda v: 0.030 if v.co.y > -0.04 else 0.022,
                      cuts=[((0, 0, eye_z + 0.045), (0, 0, -1))], smooth=6, min_off=0.018, tris=200)
    visor = bc.box_mesh("visor", (0.0, -0.118, eye_z + 0.060), (0.150, 0.100, 0.012), bevel=0.005, segments=1)
    bc.rigid_to_bone(visor, arm, "Head")
    bc.attach_to_rig(cap, arm)
    add(bc.join_objects([cap, visor], "acc_cap"), bc.PART_HOOD)
    beanie = clean_shell(body, "acc_beanie", cap_keep(0.040), lambda v: 0.036 if v.co.y > -0.04 else 0.028,
                         cuts=[((0, 0, eye_z + 0.040), (0, 0, -1))], smooth=6, min_off=0.02, tris=240)
    add(beanie, bc.PART_HOOD)

    # chapeu de aba larga e capacete de obra
    hat_dome = clean_shell(body, "hat_dome", cap_keep(0.042), lambda v: 0.040 if v.co.y > -0.04 else 0.032,
                           cuts=[((0, 0, eye_z + 0.042), (0, 0, -1))], smooth=6, min_off=0.024, tris=180)
    bc.attach_to_rig(hat_dome, arm)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.175, depth=0.010, location=(0.0, hcc.y - 0.004, eye_z + 0.044))
    brim = bpy.context.active_object
    brim.name = "hat_brim"
    brim.data.shade_smooth()
    bc.rigid_to_bone(brim, arm, "Head")
    add(bc.join_objects([hat_dome, brim], "acc_hat"), bc.PART_HOOD)
    hard = clean_shell(body, "hard_dome", cap_keep(0.034), lambda v: 0.050 if v.co.y > -0.04 else 0.042,
                       cuts=[((0, 0, eye_z + 0.034), (0, 0, -1))], smooth=6, min_off=0.030, tris=170)
    bc.attach_to_rig(hard, arm)
    peak = bc.box_mesh("hard_peak", (0.0, -0.125, eye_z + 0.048), (0.140, 0.080, 0.010), bevel=0.004, segments=1)
    ridge = bc.box_mesh("hard_ridge", (0.0, hcc.y, head_top + 0.034), (0.026, 0.170, 0.016), bevel=0.006, segments=1)
    bc.rigid_to_bone(peak, arm, "Head")
    bc.rigid_to_bone(ridge, arm, "Head")
    add(bc.join_objects([hard, peak, ridge], "acc_hardhat"), bc.PART_HOOD)

    # ---- mochilas (alcas moldadas nos ombros + caixas), superficie de referencia: top_long
    long_top = next(o for o, _ in parts if o.name == "top_long")
    back_y = surf_y(long_top, 0.0, 1.30, front=False, dx=0.10, dz=0.10)
    torso_z = (hem_z + neck_z) * 0.5 + 0.08
    pack_top = torso_z
    for name, (w, d, h) in (("acc_backpack_small", (0.25, 0.13, 0.34)), ("acc_backpack_large", (0.32, 0.17, 0.46))):
        straps = clean_shell(
            body, name + "_straps", lambda v: 0.07 < abs(v.co.x) < 0.15 and hem_z + 0.15 < v.co.z < neck_z + 0.06,
            lambda v: 0.052,
            cuts=[((0, 0, hem_z + 0.18), (0, 0, -1)), ((0, 0, neck_z + 0.035), (0, 0, 1))],
            split=[((0.088, 0, 0), (1, 0, 0)), ((0.136, 0, 0), (1, 0, 0)), ((-0.088, 0, 0), (1, 0, 0)), ((-0.136, 0, 0), (1, 0, 0))],
            drop=lambda c: abs(c.x) < 0.088 or abs(c.x) > 0.136, tris=100,
        )
        bc.attach_to_rig(straps, arm)
        py = back_y + d * 0.34
        top = torso_z + 0.02 + h * 0.5
        box = [
            bc.box_mesh("pack_main", (0.0, py, torso_z + 0.02), (w, d, h), bevel=0.045, segments=1),
            bc.box_mesh("pack_pocket", (0.0, py + d * 0.50 + 0.02, torso_z - 0.08), (w * 0.80, 0.065, h * 0.44), bevel=0.018, segments=1),
            bc.box_mesh("pack_top_cap", (0.0, py - 0.005, top - 0.015), (w * 0.86, d * 0.92, 0.075), bevel=0.028, segments=1),
        ]
        pk = bc.join_objects(box, "pack_boxes")
        bc.rigid_to_bone(pk, arm, "spine_03")
        add(bc.join_objects([straps, pk], name), bc.PART_PACK)
        pack_top = top

    # trança longa nas costas, com couro cabeludo preso
    scalp = import_hair("Hair_SimpleParted", "hair_braid", arm, 1.15, 0.17, head_z, 380)
    braid_pts = []
    for k in range(8):
        t = k / 7.0
        zb = head_z + 0.045 - t * (head_z + 0.045 - (neck_z - 0.24))
        yb = surf_y(long_top, 0.0, zb, front=False, dx=0.10, dz=0.05) + 0.020 if zb < neck_z + 0.02 else hcc.y + 0.108
        braid_pts.append((0.0, yb + 0.008 * math.sin(k * 1.9), zb))
    bparts = [scalp, bc.tube_mesh("braid_core", braid_pts, 0.016, sides=5)]
    for k, (bx, by, bz) in enumerate(braid_pts[1:], 1):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.024 - 0.0012 * k, location=(bx + (0.004 if k % 2 else -0.004), by, bz))
        bparts.append(bpy.context.active_object)
    for o in bparts[1:]:
        bc.rigid_to_bone(o, arm, "Head")
    braid = bc.join_objects(bparts, "hair_braid")
    braid.data.shade_smooth()
    add(braid, bc.PART_HAIR)

    # ---- bolsa a tiracolo, pochete de cinto, cachecol, fone, oculos
    z0, z1 = neck_z - 0.02, hem_z + 0.13
    fr, bk = [], []
    for t in np.linspace(0.0, 1.0, 5):
        x, z = 0.13 - 0.33 * t, z0 + (z1 - z0) * t
        fr.append((x, surf_y(long_top, x, z, True) - 0.014, z))
        bk.append((x, surf_y(long_top, x, z, False) + 0.014, z))
    strap = bc.join_objects([bc.tube_mesh("sf", fr, 0.016, sides=6), bc.tube_mesh("sb", bk, 0.016, sides=6)], "bag_strap")
    ox = surf_x(pants_ref, z1 - 0.02, -1)
    ty = bc.bone_pos(arm, "thigh_r").y
    bag = bc.join_objects([
        bc.box_mesh("bag_body", (ox - 0.045, ty, z1 - 0.05), (0.085, 0.21, 0.17), bevel=0.018, segments=1),
        bc.box_mesh("bag_flap", (ox - 0.051, ty, z1 + 0.03), (0.090, 0.215, 0.05), bevel=0.012, segments=1),
    ], "bag_body")
    bc.rigid_to_bone(strap, arm, "spine_03")
    bc.rigid_to_bone(bag, arm, "pelvis")
    add(bc.join_objects([strap, bag], "acc_shoulder_bag"), bc.PART_POUCH)

    py = surf_y(pants_ref, -0.13, pelvis_z + 0.03, True) - 0.026
    pouch = bc.join_objects([
        bc.box_mesh("pouch_a", (-0.13, py, pelvis_z - 0.005), (0.10, 0.055, 0.09), bevel=0.014, segments=1),
        bc.box_mesh("pouch_b", (-0.13, py - 0.005, pelvis_z + 0.045), (0.105, 0.06, 0.03), bevel=0.01, segments=1),
    ], "acc_belt_pouch")
    bc.rigid_to_bone(pouch, arm, "pelvis")
    add(pouch, bc.PART_POUCH)

    ny = bc.bone_pos(arm, "neck_01").y
    ring = [(0.078 * math.cos(a), ny + 0.078 * math.sin(a), neck_z + 0.025) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
    fy = surf_y(long_top, 0.045, neck_z - 0.05, True) - 0.014
    scarf = bc.join_objects([bc.tube_mesh("scarf_ring", ring, 0.030, sides=6, closed=True),
                             bc.box_mesh("scarf_tail", (0.045, fy, neck_z - 0.10), (0.06, 0.03, 0.20), bevel=0.01, segments=1)], "acc_scarf")
    bc.rigid_to_bone(scarf, arm, "spine_03")
    add(scarf, bc.PART_SHIRT)

    hc = Vector((0.0, 0.025, head_z + 0.11))
    arc = [(0.097 * math.cos(a), hc.y, hc.z + 0.097 * math.sin(a)) for a in np.linspace(0.0, math.pi, 9)]
    headset = bc.join_objects([bc.tube_mesh("band", arc, 0.007, sides=5),
                               bc.box_mesh("cup_l", (0.097, hc.y, hc.z), (0.030, 0.052, 0.062), bevel=0.012, segments=1),
                               bc.box_mesh("cup_r", (-0.097, hc.y, hc.z), (0.030, 0.052, 0.062), bevel=0.012, segments=1)], "acc_headset")
    bc.rigid_to_bone(headset, arm, "Head")
    add(headset, bc.PART_PLATE)

    ey = surf_y(body, 0.03, eye_z, True, dx=0.04, dz=0.03) - 0.010
    rings, sq = [], []
    for sx in (-0.031, 0.031):
        rings.append(bc.tube_mesh("lr", [(sx + 0.023 * math.cos(a), ey, eye_z + 0.020 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 10, endpoint=False)], 0.0042, sides=5, closed=True))
        sq.append(bc.tube_mesh("ls", [(sx - 0.022, ey, eye_z + 0.016), (sx + 0.022, ey, eye_z + 0.016), (sx + 0.022, ey, eye_z - 0.016), (sx - 0.022, ey, eye_z - 0.016)], 0.0042, sides=5, closed=True))
    for lst, nm in ((rings, "acc_glasses_round"), (sq, "acc_glasses_square")):
        lst.append(bc.tube_mesh("bridge", [(-0.008, ey, eye_z + 0.006), (0.008, ey, eye_z + 0.006)], 0.004, sides=4))
        g = bc.join_objects(lst, nm)
        bc.rigid_to_bone(g, arm, "Head")
        add(g, bc.PART_GLASSES)

    # ---- rosto: sobrancelhas e narizes (as sobrancelhas pintadas foram retiradas do atlas)
    def brow(name, radius, arch, tilt):
        pts = []
        for k, x in enumerate(np.linspace(0.013, 0.052, 5)):
            u = k / 4.0
            z = eye_z + 0.023 + arch * math.sin(u * math.pi) + tilt * (1.0 - u)
            yy = surf_y(body, x, z, True, dx=0.012, dz=0.012) - radius * 0.7
            pts.append((x, yy, z))
        pl = [(-x, y_, z_) for (x, y_, z_) in pts]
        ob = bc.join_objects([bc.tube_mesh(name + "_l", pl, radius, sides=4), bc.tube_mesh(name + "_r", pts, radius, sides=4)], name)
        bc.rigid_to_bone(ob, arm, "Head")
        return ob

    for nm, rad, arch, tilt in (("brows_thin", 0.0030, 0.002, 0.0), ("brows_thick", 0.0055, 0.001, 0.0),
                                ("brows_arched", 0.0038, 0.007, 0.0), ("brows_angry", 0.0045, 0.0, -0.009)):
        add(brow(nm, rad, arch, tilt), bc.PART_HOOD)

    nose_z = eye_z - 0.036
    ny0 = surf_y(body, 0.0, nose_z, True, dx=0.012, dz=0.02)
    for nm, sc, zoff in (("nose_small", (0.9, 0.9, 1.0), 0.0), ("nose_long", (0.9, 1.6, 2.4), 0.004),
                         ("nose_wide", (2.0, 1.0, 1.1), -0.004)):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.0165, location=(0.0, ny0 + 0.004, nose_z + zoff))
        nb = bpy.context.active_object
        nb.name = nm
        nb.scale = sc
        bpy.ops.object.transform_apply(scale=True)
        nb.data.shade_smooth()
        bc.rigid_to_bone(nb, arm, "Head")
        add(nb, bc.PART_HOOD)

    # ---- pele: cabeca, bracos inteiros e panturrilhas (o resto fica sempre coberto)
    def keep_skin(v):
        z, ax = v.co.z, abs(v.co.x)
        return (z > neck_z - 0.12 and ax < 0.20) or (ax > 0.12 and abs(z - arm_z) < 0.24) or z < knee_z + 0.14

    bm = bmesh.new()
    bm.from_mesh(body.data)
    for f in list(bm.faces):
        if not any(keep_skin(v) for v in f.verts):
            bm.faces.remove(f)
    for v in list(bm.verts):
        if not v.link_faces:
            bm.verts.remove(v)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(body.data)
    bm.free()
    body.name = "skin"
    bc.decimate_to_tris(body, 1250, preserve_uv=True)
    body.data.shade_smooth()
    parts.insert(0, (body, bc.PART_SKIN))

    for ob, _ in parts:
        bc.attach_to_rig(ob, arm)  # todas as pecas usam o mesmo esqueleto

    # ---- UV a 64 px/m num atlas unico, pintura neutra (a cor vem do motor)
    for ob, pid in parts:
        if pid == bc.PART_SKIN and ob.data.uv_layers:
            continue
        bc.unwrap_object_64ppm(ob, mode="cube" if pid in (bc.PART_PACK, bc.PART_POUCH, bc.PART_PLATE, bc.PART_HOOD) else "smart")
    bc.pack_all_parts_64ppm(parts, ATLAS, bc.TEXELS_PER_METER, pad_px=2.0)
    pos, nrm, pid_buf, _ = bc.bake_atlas_buffers(parts, ATLAS)
    cfg = dict(
        seed=seed, rolled_sleeves=False, sleeve_end_x=P["sleeve"], grime=0.0, stubble=None,
        skin=NEUTRAL, hair_col=NEUTRAL, hair_hi=(0.72, 0.72, 0.72), jacket=NEUTRAL, jacket_hi=(0.72, 0.72, 0.72),
        shirt=NEUTRAL, pants=NEUTRAL, pants_hi=(0.72, 0.72, 0.72), belt=NEUTRAL, boots=NEUTRAL, pack=NEUTRAL,
        pack_dark=(0.50, 0.50, 0.50), pouch=NEUTRAL, plate=NEUTRAL,
    )
    lm = dict(eye_z=eye_z, neck_z=neck_z, head_top=head_top, hem_z=hem_z, knee_z=knee_z, foot_x=foot_x, pack_top=pack_top)
    col = bc.paint_hibit_atlas(key, cfg, pos, nrm, pid_buf, lm)
    # sobrancelhas escuras (a pintura base usa a cor do cabelo, aqui neutra)
    face = (pid_buf == bc.PART_SKIN) & (pos[..., 1] < -0.02) & (pos[..., 2] > neck_z + 0.02)
    ax = np.abs(pos[..., 0])
    brows = face & (np.abs(pos[..., 2] - (eye_z + 0.023)) < 0.0075) & (ax > 0.013) & (ax < 0.052)
    fore = face & (np.abs(ax) < 0.04) & (pos[..., 2] > eye_z + 0.040) & (pos[..., 2] < eye_z + 0.070)
    col[brows] = col[fore].mean(axis=0) if fore.any() else col[face & ~brows].mean(axis=0)
    hood = pid_buf == bc.PART_HOOD  # a receita base pinta o capuz escuro; aqui fica neutro para receber a tinta
    shade = 0.86 + 0.24 * np.clip(nrm[..., 2] * 0.5 + 0.5, 0.0, 1.0)
    col[hood] = (0.66 * shade)[hood, None] * np.ones(3, np.float32)
    atlas_img = bc.image_from_array(key + "_atlas", col)
    atlas_mat = bc.new_material(key + "_mat", atlas_img, rough=0.88)
    meshes = [o for o, _ in parts]
    for ob in meshes:
        ob.data.materials.clear()
        ob.data.materials.append(atlas_mat)
        ob.data.name = ob.name
        for att in list(ob.data.color_attributes):
            ob.data.color_attributes.remove(att)

    # ---- chao em z = 0 e relatorio
    zmin = min(min((o.matrix_world @ v.co).z for v in o.data.vertices) for o in meshes)
    zmax = max(max((o.matrix_world @ v.co).z for v in o.data.vertices) for o in meshes)
    arm.location.z -= zmin
    print(f"KIT {sex}: pecas={len(parts)} altura_total={zmax - zmin:.3f}m")
    for o in meshes:
        print(f"PART {sex} {o.name} {bc.tri_count(o)}")

    if checker_dir:
        chk = bc.make_checker_image("checker_64ppm", ATLAS)
        cm = bc.new_material("checker_mat", chk, rough=0.9)
        for o in meshes:
            o.data.materials.clear()
            o.data.materials.append(cm)
        show_look(parts, DEFAULT_LOOK[sex])
        bc.render_turnaround(key + "_checker", arm, actions, checker_dir, pose_clip="idle")
        for o in meshes:
            o.data.materials.clear()
            o.data.materials.append(atlas_mat)
        show_look(parts, [o.name for o in meshes])

    ad = arm.animation_data_create()
    ad.action = None
    for name, act in actions.items():
        tr = ad.nla_tracks.new()
        tr.name = name
        st = tr.strips.new(name, 1, act)
        if hasattr(st, "action_slot") and len(act.slots):
            st.action_slot = act.slots[0]

    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, key + ".glb")
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    for o in meshes:
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", export_yup=True, use_selection=True, export_apply=False,
        export_skins=True, export_animations=True, export_animation_mode="NLA_TRACKS", export_image_format="AUTO",
        export_materials="EXPORT", export_cameras=False, export_lights=False, export_extras=False,
    )
    print(f"EXPORTADO {path} ({os.path.getsize(path)} bytes)")

    if preview_dir:
        show_look(parts, DEFAULT_LOOK[sex])
        bc.render_turnaround(key + "_clay", arm, actions, preview_dir, pose_clip="idle")
        atlas_img.filepath_raw = os.path.join(preview_dir, key + "_atlas.png")
        atlas_img.file_format = "PNG"
        atlas_img.save()


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    preview = checker = None
    sexes = []
    i = 0
    while i < len(argv):
        if argv[i] == "--preview":
            preview, i = argv[i + 1], i + 2
        elif argv[i] == "--checker":
            checker, i = argv[i + 1], i + 2
        else:
            sexes.append(argv[i])
            i += 1
    for sex in sexes or list(SEX):
        build_kit(sex, preview, checker)


main()

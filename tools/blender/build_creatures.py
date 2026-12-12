# Gera as 3 criaturas definitivas em low-poly (3 a 5 mil tris para zumbis; ate 6 mil para brutamontes)
# com mesma hierarquia humanoide (65 ossos, compativel com BoneMap + SkeletonProfileHumanoid),
# UV a 64 px/m exatos e pintura hi-bit fiel a docs/refs/char_sheet_criaturas_apose.jpg.
#
# - Base zumbi compartilhada: zombie_thin.glb e zombie_electric.glb (mudando so a textura + emissivo)
# - Brutamontes: brute.glb (proporcoes proprias enormes + animacoes pesadas proprias)
#
# Uso:
#   blender -b --python tools/blender/build_creatures.py -- [zombie_thin] [zombie_electric] [brute] [--preview DIR]
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "sources", "quaternius")
OUT = os.path.abspath(os.path.join(HERE, "..", "..", "assets", "models"))

ATLAS_SIZE = 256
TEXELS_PER_METER = 64.0

ANIMS = {
    "idle": "Idle_Loop",
    "walk": "Walk_Loop",
    "run": "Jog_Fwd_Loop",
    "attack": "Sword_Attack",
    "hit": "Hit_Chest",
    "death": "Death01",
}

PART_SKIN = 1
PART_SHORTS = 2


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def hash3(ix, iy, iz, seed):
    h = (
        ix.astype(np.int64) * 374761393
        + iy.astype(np.int64) * 668265263
        + iz.astype(np.int64) * 2147483647
        + seed * 1274126177
    ) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = h ^ (h >> 16)
    return (h & 0xFFFF).astype(np.float32) / 65535.0


def vnoise(p, freq, seed):
    q = p * freq
    i = np.floor(q)
    f = q - i
    f = f * f * (3.0 - 2.0 * f)
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (
                    (f[..., 0] if dx else 1.0 - f[..., 0])
                    * (f[..., 1] if dy else 1.0 - f[..., 1])
                    * (f[..., 2] if dz else 1.0 - f[..., 2])
                )
                out = out + w * hash3(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz, seed)
    return out


def fbm(p, freq, seed, octaves=3):
    total, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        total = total + amp * vnoise(p, freq * (2 ** o), seed + o * 17)
        norm += amp
        amp *= 0.5
    return total / norm


def image_from_array(name, rgb):
    h, w = rgb.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=False)
    rgba = np.dstack([np.clip(rgb, 0.0, 1.0), np.ones((h, w), np.float32)]).astype(np.float32)
    img.pixels.foreach_set(rgba.ravel())
    img.pack()
    return img


def new_material(name, img, emit_img=None, emit_strength=0.0, rough=0.88):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Closest"
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if emit_img is not None:
        etex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        etex.image = emit_img
        etex.interpolation = "Closest"
        mat.node_tree.links.new(etex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


def import_gltf(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before]


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def bone_pos(arm, name, tail=False):
    b = arm.data.bones[name]
    return Vector(b.tail_local if tail else b.head_local)


def attach_to_rig(ob, arm):
    ob.parent = arm
    for m in list(ob.modifiers):
        if m.type == "ARMATURE":
            ob.modifiers.remove(m)
    md = ob.modifiers.new("Armature", "ARMATURE")
    md.object = arm


def tri_count(ob):
    ob.data.calc_loop_triangles()
    return len(ob.data.loop_triangles)


def decimate_to_tris(ob, target_tris, preserve_uv=False):
    cur = tri_count(ob)
    if cur <= target_tris:
        return
    ratio = max(0.05, min(0.99, float(target_tris) / float(cur)))
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    md = ob.modifiers.new("DecimateLow", "DECIMATE")
    md.decimate_type = "COLLAPSE"
    md.ratio = ratio
    md.use_collapse_triangulate = True
    if preserve_uv:
        md.delimit = {"UV"}
    bpy.ops.object.modifier_apply(modifier=md.name)
    ob.select_set(False)


def join_objects(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    ob.data.name = name
    ob.select_set(False)
    return ob


def unwrap_smart(ob, angle=60.0):
    if not ob.data.uv_layers:
        ob.data.uv_layers.new(name="UVMap")
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=0.02, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    ob.select_set(False)


def pack_parts_64ppm(part_entries, atlas_size=ATLAS_SIZE, ppm=TEXELS_PER_METER, pad_px=2.0):
    pad = pad_px / float(atlas_size)
    uv_per_m = ppm / float(atlas_size)
    records = []
    bms = []
    for ob, _ in part_entries:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        uv_layer = bm.loops.layers.uv.verify()
        bm.faces.ensure_lookup_table()
        visited = set()
        islands = []
        for f in bm.faces:
            if f.index in visited:
                continue
            stack = [f]
            visited.add(f.index)
            comp = []
            while stack:
                cur = stack.pop()
                comp.append(cur)
                for l in cur.loops:
                    e = l.edge
                    u0, u1 = l[uv_layer].uv, l.link_loop_next[uv_layer].uv
                    for nf in e.link_faces:
                        if nf.index in visited:
                            continue
                        shared = False
                        for nl in nf.loops:
                            if nl.edge == e:
                                nu0, nu1 = nl[uv_layer].uv, nl.link_loop_next[uv_layer].uv
                                if ((u0 - nu0).length < 1e-4 and (u1 - nu1).length < 1e-4) or (
                                    (u0 - nu1).length < 1e-4 and (u1 - nu0).length < 1e-4
                                ):
                                    shared = True
                                    break
                        if shared:
                            visited.add(nf.index)
                            stack.append(nf)
            islands.append(comp)
        bms.append((ob, bm, uv_layer))
        for comp in islands:
            a3 = sum(f.calc_area() for f in comp)
            auv = 0.0
            for f in comp:
                uvs = [l[uv_layer].uv for l in f.loops]
                for i in range(1, len(uvs) - 1):
                    a, b, c = uvs[0], uvs[i], uvs[i + 1]
                    auv += 0.5 * abs((b.x - a.x) * (c.y - a.y) - (c.x - a.x) * (b.y - a.y))
            scale = math.sqrt((a3 * (uv_per_m ** 2)) / auv) if (a3 > 1e-8 and auv > 1e-10) else 1.0
            us, vs = [], []
            for f in comp:
                for l in f.loops:
                    l[uv_layer].uv *= scale
                    us.append(l[uv_layer].uv.x)
                    vs.append(l[uv_layer].uv.y)
            umin, umax, vmin, vmax = min(us), max(us), min(vs), max(vs)
            w, h = max(umax - umin, 1e-5), max(vmax - vmin, 1e-5)
            rot = h > w * 1.15
            for f in comp:
                for l in f.loops:
                    xx = l[uv_layer].uv.x - umin
                    yy = l[uv_layer].uv.y - vmin
                    if rot:
                        l[uv_layer].uv.x = yy
                        l[uv_layer].uv.y = w - xx
                    else:
                        l[uv_layer].uv.x = xx
                        l[uv_layer].uv.y = yy
            if rot:
                w, h = h, w
            records.append(dict(uv_layer=uv_layer, comp=comp, w=w, h=h))

    records.sort(key=lambda r: r["h"], reverse=True)
    x, y, shelf_h, max_y = pad, pad, 0.0, 0.0
    for r in records:
        if x + r["w"] + pad > 1.0:
            x = pad
            y += shelf_h + pad
            shelf_h = 0.0
        for f in r["comp"]:
            for l in f.loops:
                l[r["uv_layer"]].uv.x += x
                l[r["uv_layer"]].uv.y += y
        x += r["w"] + pad
        shelf_h = max(shelf_h, r["h"])
        max_y = max(max_y, y + shelf_h)
    if max_y > 1.0:
        raise RuntimeError(f"Atlas {atlas_size}x{atlas_size} estourou ({max_y:.3f})")

    for ob, bm, _ in bms:
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.update()
    print(f"UV PACK 64px/m: {len(records)} ilhas, uso vertical={max_y*100:.1f}% de {atlas_size}x{atlas_size}")


def bake_buffers(part_entries, size=ATLAS_SIZE):
    pos = np.zeros((size, size, 3), np.float32)
    nrm = np.zeros((size, size, 3), np.float32)
    pid = np.zeros((size, size), np.int32)
    mask = np.zeros((size, size), bool)
    for ob, part_id in part_entries:
        me = ob.data
        me.calc_loop_triangles()
        nt = len(me.loop_triangles)
        tl = np.empty(nt * 3, np.int32)
        tv = np.empty(nt * 3, np.int32)
        me.loop_triangles.foreach_get("loops", tl)
        me.loop_triangles.foreach_get("vertices", tv)
        uv = np.empty(len(me.loops) * 2, np.float32)
        me.uv_layers.active.data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2)
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        vn = np.empty(len(me.vertices) * 3, np.float32)
        me.vertex_normals.foreach_get("vector", vn)
        vn = vn.reshape(-1, 3)
        for t in range(nt):
            uvs = uv[tl[t * 3 : t * 3 + 3]] * size
            vs = tv[t * 3 : t * 3 + 3]
            x0, y0 = max(int(math.floor(uvs[:, 0].min())), 0), max(int(math.floor(uvs[:, 1].min())), 0)
            x1, y1 = min(int(math.ceil(uvs[:, 0].max())), size - 1), min(int(math.ceil(uvs[:, 1].max())), size - 1)
            if x1 < x0 or y1 < y0:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            a, b, c = uvs
            den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(den) < 1e-9:
                continue
            w0 = ((b[1] - c[1]) * (gx - c[0]) + (c[0] - b[0]) * (gy - c[1])) / den
            w1 = ((c[1] - a[1]) * (gx - c[0]) + (a[0] - c[0]) * (gy - c[1])) / den
            w2 = 1.0 - w0 - w1
            inside = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
            if not inside.any():
                continue
            sl = (slice(y0, y1 + 1), slice(x0, x1 + 1))
            pos[sl][inside] = (w0[..., None] * co[vs[0]] + w1[..., None] * co[vs[1]] + w2[..., None] * co[vs[2]])[inside]
            nrm[sl][inside] = (w0[..., None] * vn[vs[0]] + w1[..., None] * vn[vs[1]] + w2[..., None] * vn[vs[2]])[inside]
            pid[sl][inside] = part_id
            mask[sl] |= inside
    for _ in range(3):
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            m2 = np.roll(mask, (dy, dx), (0, 1))
            fill = (~mask) & m2
            if not fill.any():
                continue
            pos[fill] = np.roll(pos, (dy, dx), (0, 1))[fill]
            nrm[fill] = np.roll(nrm, (dy, dx), (0, 1))[fill]
            pid[fill] = np.roll(pid, (dy, dx), (0, 1))[fill]
            mask |= fill
    nlen = np.linalg.norm(nrm, axis=-1, keepdims=True)
    nrm = np.where(nlen > 1e-5, nrm / np.maximum(nlen, 1e-5), np.array([0.0, 0.0, 1.0], np.float32))
    return pos, nrm, pid


def deform_zombie_mesh(body, arm):
    """Deforma a base humana para a silhueta magra de costelas marcadas (base compartilhada zumbi)."""
    pelvis_z = bone_pos(arm, "pelvis").z
    neck_z = bone_pos(arm, "neck_01").z
    arm_z = bone_pos(arm, "upperarm_l").z
    for v in body.data.vertices:
        p = v.co
        ax = abs(p.x)
        # Tronco magro e cintura afundada + relevo de costelas
        if pelvis_z - 0.05 < p.z < neck_z and ax < 0.21:
            waist = math.exp(-((p.z - (pelvis_z + 0.14)) / 0.12) ** 2)
            p.x *= 1.0 - 0.18 * waist - 0.08
            p.y *= 1.0 - 0.22 * waist - 0.08
            # Costelas visiveis no peito e laterais
            if pelvis_z + 0.16 < p.z < neck_z - 0.10 and p.y < 0.05:
                rib = math.sin((p.z - pelvis_z) * 155.0) * 0.0085 * smoothstep(0.03, 0.09, ax)
                p.y -= rib
        # Bracos e pernas finos
        elif ax >= 0.21 and abs(p.z - arm_z) < 0.20:
            dy = p.y - 0.07
            dz = p.z - arm_z
            p.y = 0.07 + dy * 0.80
            p.z = arm_z + dz * 0.80
        elif p.z < pelvis_z - 0.05:
            leg_x = 0.114 if p.x > 0 else -0.114
            p.x = leg_x + (p.x - leg_x) * 0.82
            p.y = 0.036 + (p.y - 0.036) * 0.82
    body.data.update()


def deform_brute_mesh_and_rig(body, arm):
    """Proporcoes proprias do Brutamontes (~2.15 m, ombros e bracos enormes, mesma hierarquia de ossos)."""
    # Escala o esqueleto inteiro para 1.18x em Z e alarga ombros/bracos na malha
    arm_scale = 1.18
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for eb in arm.data.edit_bones:
        eb.head *= arm_scale
        eb.tail *= arm_scale
        # Alarga ombros e bracos para comportar a silhueta gigante sem clipping
        if any(k in eb.name for k in ("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")):
            sx = 1.0 if eb.name.endswith("_l") else -1.0
            eb.head.x += sx * 0.095
            eb.tail.x += sx * 0.115
        elif "clavicle" in eb.name:
            sx = 1.0 if eb.name.endswith("_l") else -1.0
            eb.tail.x += sx * 0.095
    bpy.ops.object.mode_set(mode="OBJECT")
    arm.select_set(False)

    pelvis_z = bone_pos(arm, "pelvis").z
    neck_z = bone_pos(arm, "neck_01").z
    arm_z = bone_pos(arm, "upperarm_l").z

    for v in body.data.vertices:
        p = v.co * arm_scale
        ax = abs(p.x)
        # Tronco enorme com transicao suave do trapezio para os deltoides
        arm_blend = smoothstep(0.20, 0.36, ax) * smoothstep(arm_z - 0.28, arm_z - 0.12, p.z)
        if p.z > pelvis_z - 0.08 and p.z < neck_z + 0.06:
            upper = smoothstep(pelvis_z - 0.05, neck_z - 0.04, p.z)
            torso_w = 1.0 - arm_blend
            p.x *= 1.0 + (0.24 + 0.30 * upper) * torso_w
            p.y *= 1.0 + (0.24 + 0.26 * upper) * torso_w
            # Trapezio suave subindo para o pescoco sem degrau nos ombros
            trap = math.exp(-((ax - 0.16) / 0.11) ** 2) * smoothstep(neck_z - 0.16, neck_z - 0.02, p.z)
            p.z += 0.055 * trap
        if arm_blend > 0.01:
            sx = 1.0 if p.x > 0 else -1.0
            p.x += sx * 0.095 * arm_blend
            dy = p.y - 0.075
            dz = p.z - arm_z
            bulge = 1.0 + (0.46 if ax < 0.80 else 0.36) * arm_blend
            p.y = 0.075 + dy * bulge
            p.z = arm_z + dz * bulge
        if p.z <= pelvis_z - 0.08:
            leg_x = 0.135 if p.x > 0 else -0.135
            p.x = leg_x + (p.x - leg_x) * 1.32
            p.y = 0.04 + (p.y - 0.04) * 1.30
        elif p.z >= neck_z + 0.06:
            p.x *= 1.12
            p.y *= 1.12
        v.co = p
    body.data.update()


def make_shorts_shell(body, pelvis_z, knee_z, is_brute=False):
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bm.normal_update()
    z_lo = knee_z - (0.14 if is_brute else -0.12)
    z_hi = pelvis_z + (0.06 if is_brute else 0.04)
    for f in list(bm.faces):
        c = f.calc_center_median()
        # Barra irregular rasgada na parte baixa do short
        jag = 0.038 * math.sin(c.x * 38.0 + c.y * 24.0)
        if c.z < z_lo + jag or c.z > z_hi or abs(c.x) > (0.48 if is_brute else 0.30):
            bm.faces.remove(f)
    for v in list(bm.verts):
        if not v.link_faces:
            bm.verts.remove(v)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * (0.022 if is_brute else 0.014)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("shorts")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("shorts", me)
    bpy.context.scene.collection.objects.link(ob)
    for vg in body.vertex_groups:
        ob.vertex_groups.new(name=vg.name)
    decimate_to_tris(ob, 460 if is_brute else 360)
    ob.data.shade_smooth()
    return ob


def paint_creature(kind, pos, nrm, pid, landmarks):
    h, w = pid.shape
    x, y, z = pos[..., 0], pos[..., 1], pos[..., 2]
    ax = np.abs(x)
    nz = np.clip(nrm[..., 2], -1.0, 1.0)
    ny = np.clip(nrm[..., 1], -1.0, 1.0)
    seed = {"zombie_thin": 61, "zombie_electric": 73, "brute": 89}[kind]
    n_big = fbm(pos, 5.0, seed, 3)
    n_fine = fbm(pos, 16.0, seed + 11, 2)
    top_light = 0.82 + 0.28 * np.clip(nz * 0.5 + 0.5, 0.0, 1.0)

    col = np.zeros((h, w, 3), np.float32)
    emit = np.zeros((h, w, 3), np.float32)

    m_skin = pid == PART_SKIN
    m_shorts = pid == PART_SHORTS

    eye_z = landmarks["eye_z"]
    pelvis_z = landmarks["pelvis_z"]
    neck_z = landmarks["neck_z"]

    if kind == "zombie_thin":
        base = np.array([0.56, 0.50, 0.46], np.float32)
        dark = np.array([0.28, 0.24, 0.23], np.float32)
        c = base * (0.85 + 0.28 * n_big[..., None]) * top_light[..., None]
        # Costelas sombreadas para ler de longe
        ribs = smoothstep(pelvis_z + 0.14, pelvis_z + 0.22, z) * (1.0 - smoothstep(neck_z - 0.16, neck_z - 0.08, z))
        rib_band = np.clip(np.sin((z - pelvis_z) * 155.0) * 0.5 + 0.5, 0.0, 1.0)
        c = c * (1.0 - 0.36 * ribs[..., None] * rib_band[..., None]) + dark * (0.36 * ribs[..., None] * rib_band[..., None])
        # Olheiras fundas e boca escura
        face = m_skin & (y < -0.02) & (z > neck_z)
        sockets = face & (np.abs(z - eye_z) < 0.015) & (ax > 0.014) & (ax < 0.048)
        col[m_skin] = c[m_skin]
        col[sockets] = np.array([0.10, 0.09, 0.09], np.float32)
        mouth = face & (np.abs(z - (eye_z - 0.056)) < 0.010) & (ax < 0.028)
        col[mouth] = np.array([0.16, 0.11, 0.11], np.float32)
        # Short rasgado cinza-oliva sujo
        sh = np.array([0.21, 0.21, 0.19], np.float32) * (0.82 + 0.30 * n_big[..., None]) * top_light[..., None]
        col[m_shorts] = sh[m_shorts]

    elif kind == "zombie_electric":
        base = np.array([0.26, 0.30, 0.35], np.float32)
        c = base * (0.80 + 0.32 * n_big[..., None]) * top_light[..., None]
        col[m_skin] = c[m_skin]
        # Veias eletricas emissivas ciano / amarelo-branco irradiando do peito pelos bracos e pernas
        chest_c = np.sqrt((x * 1.1) ** 2 + (z - (pelvis_z + 0.34)) ** 2)
        vein_field = np.abs(fbm(pos * np.array([1.2, 1.2, 1.0], np.float32), 14.0, seed + 3, 3) - 0.5)
        vein_line = 1.0 - smoothstep(0.018, 0.052, vein_field)
        reach = smoothstep(0.95, 0.12, chest_c) * 0.9 + smoothstep(0.40, 0.72, ax) * 0.75
        vein_mask = np.clip(vein_line * reach, 0.0, 1.0)
        core = np.exp(-((chest_c / 0.14) ** 2)) * np.clip(-ny * 0.6 + 0.4, 0.0, 1.0) * vein_line
        cyan = np.array([0.16, 0.88, 1.0], np.float32)
        hot = np.array([1.0, 0.94, 0.65], np.float32)
        e_col = cyan * vein_mask[..., None] * 0.95 + hot * core[..., None] * 0.95
        emit[m_skin] = e_col[m_skin]
        col[m_skin] = np.clip(col[m_skin] + e_col[m_skin] * 0.45, 0.0, 0.72)
        # Olhos ciano brilhantes
        face = m_skin & (y < -0.02) & (z > neck_z)
        eyes = face & (np.abs(z - eye_z) < 0.010) & (ax > 0.018) & (ax < 0.044)
        emit[eyes] = cyan
        col[eyes] = np.array([0.55, 0.70, 0.72], np.float32)
        # Short rasgado escuro
        sh = np.array([0.17, 0.18, 0.19], np.float32) * (0.85 + 0.25 * n_big[..., None]) * top_light[..., None]
        col[m_shorts] = sh[m_shorts]

    elif kind == "brute":
        # Pele avermelhada-marrom musculosa com cicatrizes e veias sutis
        base = np.array([0.55, 0.36, 0.32], np.float32)
        shadow = np.array([0.32, 0.19, 0.17], np.float32)
        c = base * (0.84 + 0.30 * n_big[..., None]) * top_light[..., None]
        scars = smoothstep(0.68, 0.82, n_fine) * 0.22
        c = c * (1.0 - scars[..., None]) + shadow * scars[..., None]
        # Sombra suave sob peitoral
        pec = m_skin & (y < -0.08) & (np.abs(z - (pelvis_z + 0.36)) < 0.018) & (ax < 0.22)
        col[m_skin] = c[m_skin]
        col[pec] *= 0.88
        face = m_skin & (y < -0.04) & (z > neck_z)
        brow = face & (np.abs(z - (eye_z + 0.025)) < 0.016) & (ax < 0.068)
        col[brow] *= 0.68
        eyes = face & (np.abs(z - eye_z) < 0.012) & (ax > 0.020) & (ax < 0.054)
        col[eyes] = np.array([0.12, 0.08, 0.08], np.float32)
        # Bermudao rasgado sujo
        sh = np.array([0.23, 0.21, 0.17], np.float32) * (0.80 + 0.32 * n_big[..., None]) * top_light[..., None]
        col[m_shorts] = sh[m_shorts]

    col = np.round(np.clip(col, 0.04, 0.72) * 32.0) / 32.0
    emit = np.clip(emit, 0.0, 1.0)
    return col, emit


def adjust_brute_actions(arm, actions):
    """Ajusta as animacoes no Brutamontes para postura pesada (bracos afastados do tronco largo)."""
    sc = bpy.context.scene
    ad = arm.animation_data_create()
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    for name in ("idle", "walk", "run", "attack"):
        if name not in actions:
            continue
        act = actions[name]
        ad.action = act
        if hasattr(ad, "action_slot") and len(act.slots):
            ad.action_slot = act.slots[0]
        # Escala a duracao para andar mais pesado
        f0 = int(round(act.frame_range[0]))
        f1 = int(round(act.frame_range[1]))
        # Limita rotacao interna dos bracos com Limit Rotation ou offset suave no bake
        for side, sgn in (("upperarm_l", 1.0), ("upperarm_r", -1.0)):
            pb = arm.pose.bones[side]
            c = pb.constraints.new("LIMIT_ROTATION")
            c.owner_space = "LOCAL"
            c.use_limit_z = True
            c.min_z = math.radians(-15.0) if sgn > 0 else math.radians(-85.0)
            c.max_z = math.radians(85.0) if sgn > 0 else math.radians(15.0)
        bpy.ops.object.mode_set(mode="POSE")
        bpy.ops.pose.select_all(action="SELECT")
        bpy.ops.nla.bake(
            frame_start=f0,
            frame_end=f1,
            only_selected=True,
            visual_keying=True,
            clear_constraints=True,
            use_current_action=False,
            bake_types={"POSE"},
        )
        baked = ad.action
        baked.name = name
        baked.use_fake_user = True
        actions[name] = baked
        bpy.ops.object.mode_set(mode="OBJECT")


def render_preview(prefix, arm, actions, folder):
    os.makedirs(folder, exist_ok=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "TEXTURE"
    sc.display.shading.show_specular_highlight = False
    sc.render.resolution_x, sc.render.resolution_y = 360, 520
    w = bpy.data.worlds.new("w_c")
    w.color = (0.18, 0.20, 0.24)
    sc.world = w
    cam_d = bpy.data.cameras.new("c_c")
    cam = bpy.data.objects.new("c_c", cam_d)
    sc.collection.objects.link(cam)
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = 2.45 if prefix == "brute" else 2.05
    sc.camera = cam
    ad = arm.animation_data_create()
    ad.action = actions["idle"]
    if hasattr(ad, "action_slot") and len(actions["idle"].slots):
        ad.action_slot = actions["idle"].slots[0]
    sc.frame_set(5)
    bpy.context.view_layer.update()
    cz = 1.08 if prefix == "brute" else 0.92
    for label, loc, rot in (
        ("front", (0.0, -5.0, cz), (math.pi / 2, 0.0, 0.0)),
        ("iso", (3.6, -3.6, cz + 2.85), (math.radians(60.0), 0.0, math.radians(45.0))),
    ):
        cam.location = loc
        cam.rotation_euler = rot
        sc.render.filepath = os.path.join(folder, f"{prefix}_{label}.png")
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cam_d)
    bpy.data.worlds.remove(w)


def build_creature(kind, preview_dir=None):
    reset_scene()
    sc = bpy.context.scene
    sc.render.fps = 30
    is_brute = kind == "brute"

    ual = import_gltf(os.path.join(SRC, "anim", "UAL1_Standard.glb"))
    actions = {}
    for out_name, src_name in ANIMS.items():
        act = bpy.data.actions[src_name]
        act.name = out_name
        act.use_fake_user = True
        actions[out_name] = act
    for o in ual:
        bpy.data.objects.remove(o, do_unlink=True)

    objs = import_gltf(os.path.join(SRC, "base", "Superhero_Male_FullBody.gltf"))
    arm = next(o for o in objs if o.type == "ARMATURE")
    arm.name = kind + "_rig"
    arm.data.name = kind + "_rig"
    body = next(o for o in objs if o.type == "MESH" and len(o.data.vertices) > 3000)
    for o in list(objs):
        if o.type == "MESH" and o is not body:
            bpy.data.objects.remove(o, do_unlink=True)
    for pb in arm.pose.bones:
        pb.custom_shape = None

    if is_brute:
        deform_brute_mesh_and_rig(body, arm)
    else:
        deform_zombie_mesh(body, arm)

    pelvis_z = bone_pos(arm, "pelvis").z
    neck_z = bone_pos(arm, "neck_01").z
    head_z = bone_pos(arm, "Head").z
    knee_z = bone_pos(arm, "calf_l").z
    eye_z = head_z + (0.115 if is_brute else 0.098)

    shorts = make_shorts_shell(body, pelvis_z, knee_z, is_brute=is_brute)

    # Decima o corpo preservando a UV original limpa e os pesos do rig
    bm_b = bmesh.new()
    bm_b.from_mesh(body.data)
    bmesh.ops.remove_doubles(bm_b, verts=bm_b.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
    bm_b.to_mesh(body.data)
    bm_b.free()
    body.name = kind + "_body"
    decimate_to_tris(body, 4800 if is_brute else 3400, preserve_uv=True)
    body.data.shade_smooth()

    part_entries = [(body, PART_SKIN), (shorts, PART_SHORTS)]
    unwrap_smart(shorts, angle=60.0)
    pack_parts_64ppm(part_entries, ATLAS_SIZE, TEXELS_PER_METER, pad_px=2.0)

    pos_buf, nrm_buf, pid_buf = bake_buffers(part_entries, ATLAS_SIZE)
    col_rgb, emit_rgb = paint_creature(kind, pos_buf, nrm_buf, pid_buf, dict(eye_z=eye_z, pelvis_z=pelvis_z, neck_z=neck_z))
    atlas_img = image_from_array(kind + "_atlas", col_rgb)
    emit_img = image_from_array(kind + "_emit", emit_rgb) if kind == "zombie_electric" else None
    mat = new_material(kind + "_mat", atlas_img, emit_img=emit_img, emit_strength=1.4 if emit_img else 0.0, rough=0.86)

    for ob, _ in part_entries:
        ob.data.materials.clear()
        ob.data.materials.append(mat)
    mesh = join_objects([body, shorts], kind + "_mesh")
    attach_to_rig(mesh, arm)
    mesh.data.shade_smooth()

    zmin = min((mesh.matrix_world @ v.co).z for v in mesh.data.vertices)
    zmax = max((mesh.matrix_world @ v.co).z for v in mesh.data.vertices)
    arm.location.z -= zmin
    for att in list(mesh.data.color_attributes):
        mesh.data.color_attributes.remove(att)
    tris = tri_count(mesh)
    print(f"CREATURE {kind}: total_tris={tris} altura={zmax - zmin:.3f}m")

    if is_brute:
        adjust_brute_actions(arm, actions)

    ad = arm.animation_data_create()
    ad.action = None
    for name, act in actions.items():
        tr = ad.nla_tracks.new()
        tr.name = name
        st = tr.strips.new(name, 1, act)
        if hasattr(st, "action_slot") and len(act.slots):
            st.action_slot = act.slots[0]
    for tr in ad.nla_tracks:
        tr.mute = False

    os.makedirs(OUT, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    mesh.select_set(True)
    out_path = os.path.join(OUT, f"{kind}.glb")
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        export_yup=True,
        use_selection=True,
        export_apply=False,
        export_skins=True,
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_image_format="AUTO",
        export_materials="EXPORT",
        export_cameras=False,
        export_lights=False,
        export_extras=False,
    )
    print(f"EXPORTADO {out_path} ({os.path.getsize(out_path)} bytes, {tris} tris)")
    if preview_dir:
        render_preview(kind, arm, actions, preview_dir)


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    preview = None
    names = []
    i = 0
    while i < len(argv):
        if argv[i] == "--preview":
            preview = argv[i + 1]
            i += 2
        else:
            names.append(argv[i])
            i += 1
    for kind in names or ["zombie_thin", "zombie_electric", "brute"]:
        build_creature(kind, preview_dir=preview)


main()

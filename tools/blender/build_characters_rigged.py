# Gera personagens definitivos low-poly (3 a 5 mil triangulos) com UV unificada a 64 px/m,
# pintura hi-bit a partir das folhas oficiais em docs/refs/ e rig humanoide comum (65 ossos)
# com animacoes da Universal Animation Library + variantes assadas da lanterna (lantern_*).
#
# Uso:
#   blender -b --python tools/blender/build_characters_rigged.py -- roderick [--preview DIR] [--checker DIR]
#   blender -b --python tools/blender/build_characters_rigged.py -- roderick loren acid_suit
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "sources", "quaternius")
OUT = os.path.abspath(os.path.join(HERE, "..", "..", "assets", "models"))

ATLAS_SIZE = 256
TEXELS_PER_METER = 64.0  # regra oficial: 64 px/m (personagem 1.75m -> ~112 px, rosto 12-16 px)

# Animacoes exportadas: nome no glb -> acao na Universal Animation Library
ANIMS = {
    "idle": "Idle_Loop",
    "walk": "Walk_Loop",
    "run": "Jog_Fwd_Loop",
    "sprint": "Sprint_Loop",
    "attack": "Sword_Attack",
    "hit": "Hit_Chest",
    "death": "Death01",
    "jump_start": "Jump_Start",
    "jump_loop": "Jump_Loop",
    "jump_land": "Jump_Land",
    "roll": "Roll",
    "crouch_idle": "Crouch_Idle_Loop",
    "crouch_walk": "Crouch_Fwd_Loop",
}
# Travessia: clipes da Universal Animation Library 2 (mesmo rig de 65 ossos)
ANIMS2 = {
    "climb_up": "ClimbUp_1m",
    "slide_start": "Slide_Start",
    "slide_loop": "Slide_Loop",
    "slide_exit": "Slide_Exit",
}

CHARS = {
    "roderick": dict(
        out="roderick_v4.glb",
        base="Superhero_Male_FullBody.gltf",
        hair="Hair_SimpleParted",
        hair_stretch=1.85,
        hair_pivot=0.17,
        rolled_sleeves=True,
        sleeve_end_x=0.545,
        hem_drop=0.10,
        # Paleta fiel a docs/refs/char_sheet_roderick.jpg (albedos <= 0.70, separacao clara na noite)
        skin=(0.68, 0.51, 0.41),
        stubble=(0.48, 0.35, 0.28),
        hair_col=(0.24, 0.16, 0.11),
        hair_hi=(0.38, 0.27, 0.19),
        jacket=(0.27, 0.28, 0.27),
        jacket_hi=(0.39, 0.40, 0.38),
        shirt=(0.17, 0.18, 0.19),
        pants=(0.23, 0.24, 0.24),
        pants_hi=(0.32, 0.30, 0.26),
        belt=(0.14, 0.14, 0.14),
        boots=(0.28, 0.22, 0.18),
        pack=(0.32, 0.30, 0.24),
        pack_dark=(0.17, 0.16, 0.14),
        pouch=(0.30, 0.28, 0.22),
        plate=(0.22, 0.23, 0.24),
        seed=11,
    ),
    "loren": dict(
        out="loren.glb",
        base="Superhero_Female_FullBody.gltf",
        hair="Hair_Long",
        hair_stretch=2.05,
        hair_pivot=-0.03,
        rolled_sleeves=False,
        sleeve_end_x=0.665,
        hem_drop=0.075,
        # Paleta fiel a docs/refs/char_sheet_loren.jpg
        skin=(0.70, 0.55, 0.46),
        stubble=None,
        hair_col=(0.22, 0.14, 0.09),
        hair_hi=(0.46, 0.34, 0.22),  # ombre claro nas pontas
        jacket=(0.24, 0.27, 0.21),
        jacket_hi=(0.33, 0.36, 0.28),
        shirt=(0.14, 0.15, 0.15),
        pants=(0.21, 0.24, 0.19),
        pants_hi=(0.29, 0.31, 0.25),
        belt=(0.23, 0.19, 0.14),
        boots=(0.19, 0.16, 0.13),
        pack=(0.18, 0.19, 0.18),
        pack_dark=(0.12, 0.13, 0.12),
        pouch=(0.26, 0.18, 0.13),  # bolsa lateral marrom
        plate=(0.14, 0.15, 0.15),
        seed=29,
    ),
    "acid_suit": dict(
        out="acid_suit.glb",
        base="Superhero_Male_FullBody.gltf",
        hair=None,
        hair_stretch=1.0,
        hair_pivot=0.0,
        rolled_sleeves=False,
        sleeve_end_x=0.695,
        hem_drop=0.14,
        # Paleta fiel a docs/refs/char_sheet_traje_acido.jpg (paineis amarelos contra preto)
        skin=(0.64, 0.49, 0.40),
        stubble=None,
        hair_col=(0.16, 0.17, 0.17),
        hair_hi=(0.24, 0.25, 0.25),
        jacket=(0.56, 0.43, 0.17),  # paineis amarelo-ocre
        jacket_hi=(0.66, 0.53, 0.23),
        shirt=(0.15, 0.16, 0.16),
        pants=(0.17, 0.18, 0.17),
        pants_hi=(0.25, 0.25, 0.23),
        belt=(0.12, 0.12, 0.12),
        boots=(0.15, 0.15, 0.14),
        pack=(0.16, 0.17, 0.17),
        pack_dark=(0.10, 0.11, 0.11),
        pouch=(0.16, 0.17, 0.17),
        plate=(0.15, 0.16, 0.16),
        seed=47,
    ),
}

# IDs de parte gravados por pixel durante o bake do atlas 256x256
PART_SKIN = 1
PART_HAIR = 2
PART_JACKET = 3
PART_SHIRT = 4
PART_PANTS = 5
PART_BELT = 6
PART_BOOTS = 7
PART_PACK = 8
PART_STRAPS = 9
PART_POUCH = 10
PART_PLATE = 11
PART_HOOD = 12
PART_GLOVE = 13
PART_GLASSES = 14


# ---------------------------------------------------------------- utilidades matematicas e ruido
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


def new_material(name, img=None, color=(0.5, 0.5, 0.5), rough=0.88, metal=0.0, emit=None, emit_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if img is not None:
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.interpolation = "Closest"
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        mat.diffuse_color = (*color, 1.0)
    if emit is not None:
        bsdf.inputs["Emission Color"].default_value = (*emit, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


def image_from_array(name, rgb):
    h, w = rgb.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=False)
    rgba = np.dstack([np.clip(rgb, 0.0, 1.0), np.ones((h, w), np.float32)]).astype(np.float32)
    img.pixels.foreach_set(rgba.ravel())
    img.pack()
    return img


def make_checker_image(name="checker_64ppm", size=ATLAS_SIZE):
    """Textura xadrez para validar 64 px/m: quadrados grandes de 8x8 px (12.5 cm) e grade fina 4x4 px."""
    yy, xx = np.mgrid[0:size, 0:size]
    big = ((xx // 8) + (yy // 8)) % 2
    sub = ((xx // 4) + (yy // 4)) % 2
    col = np.zeros((size, size, 3), np.float32)
    col[big == 0] = (0.18, 0.22, 0.28)
    col[big == 1] = (0.66, 0.68, 0.64)
    col[(big == 0) & (sub == 1)] = (0.24, 0.29, 0.36)
    col[(big == 1) & (sub == 0)] = (0.58, 0.60, 0.56)
    # Linhas guia de 64 px (= 1 metro) em laranja suave
    col[(xx % 64 == 0) | (yy % 64 == 0)] = (0.72, 0.36, 0.14)
    return image_from_array(name, col)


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


def rigid_to_bone(ob, arm, bone, weights=None):
    if weights is None:
        vg = ob.vertex_groups.new(name=bone)
        vg.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
    else:
        for bname, arr in weights:
            vg = ob.vertex_groups.new(name=bname)
            for i, wgt in enumerate(arr):
                if wgt > 0.001:
                    vg.add([i], float(wgt), "REPLACE")
    attach_to_rig(ob, arm)


def tri_count(ob):
    ob.data.calc_loop_triangles()
    return len(ob.data.loop_triangles)


def decimate_to_tris(ob, target_tris, preserve_uv=False):
    """Reduz malha preservando grupos de vertices (pesos do rig) ate o orcamento low-poly."""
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


def weld_mesh(ob, dist=1e-4):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


def make_shell(body, name, keep_vert, offset_fn, drop_face=None, noise_amp=0.0, seed=1, smooth=0, min_off=0.0, target_tris=None):
    """Extrai casca limpa da malha base (lado unico sem solidify pesado) herdando pesos do rig."""
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bm.verts.ensure_lookup_table()
    bm.normal_update()
    for f in list(bm.faces):
        if not all(keep_vert(v) for v in f.verts) or (drop_face and drop_face(f)):
            bm.faces.remove(f)
    for v in list(bm.verts):
        if not v.link_faces:
            bm.verts.remove(v)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.normal_update()
    verts = list(bm.verts)
    noise = np.zeros(len(verts), np.float32)
    if noise_amp and verts:
        q = np.array([[v.co.x, v.co.y, v.co.z] for v in verts], np.float32)
        noise = noise_amp * (fbm(q, 12.0, seed) - 0.5)
    orig = [(v.co.copy(), v.normal.copy()) for v in verts]
    for v, nz in zip(verts, noise):
        v.co += v.normal * (offset_fn(v) + float(nz))
    for _ in range(smooth):
        avg = []
        for v in verts:
            nb = [e.other_vert(v).co for e in v.link_edges]
            avg.append(sum(nb, Vector()) / len(nb) if nb else v.co.copy())
        for v, a, (c0, n0) in zip(verts, avg, orig):
            nc = v.co.lerp(a, 0.55)
            d = (nc - c0).dot(n0)
            if d < min_off:
                nc += n0 * (min_off - d)
            v.co = nc
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    new_me = bpy.data.meshes.new(name)
    bm.to_mesh(new_me)
    bm.free()
    ob = bpy.data.objects.new(name, new_me)
    bpy.context.scene.collection.objects.link(ob)
    for vg in body.vertex_groups:
        ob.vertex_groups.new(name=vg.name)
    if target_tris is not None:
        decimate_to_tris(ob, target_tris, preserve_uv=False)
    ob.data.shade_smooth()
    return ob


def box_mesh(name, center, size, bevel=0.006, segments=1, rot=(0, 0, 0), mat=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segments, affect="EDGES")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.rotation_euler = rot
    ob.location = center
    bpy.context.scene.collection.objects.link(ob)
    if mat:
        me.materials.append(mat)
    # Aplica transformacoes na geometria para que coordenadas 3D fiquem no espaco do rig
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    ob.select_set(False)
    return ob


def tube_mesh(name, pts, radius, mat=None, sides=8, closed=False, cap=True):
    pts = [Vector(p) for p in pts]
    bm = bmesh.new()
    rings = []
    n = len(pts)
    for i, p in enumerate(pts):
        if closed:
            t = (pts[(i + 1) % n] - pts[i - 1]).normalized()
        else:
            t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        a = t.cross(ref).normalized()
        b = t.cross(a).normalized()
        r = radius[i] if isinstance(radius, (list, tuple)) else radius
        rings.append([
            bm.verts.new(p + (a * math.cos(2 * math.pi * k / sides) + b * math.sin(2 * math.pi * k / sides)) * r)
            for k in range(sides)
        ])
    for i in range(n if closed else n - 1):
        r0, r1 = rings[i], rings[(i + 1) % n]
        for k in range(sides):
            bm.faces.new((r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k]))
    if cap and not closed:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if mat:
        me.materials.append(mat)
    me.shade_smooth()
    return ob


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


# ---------------------------------------------------------------- UV a 64 px/m exatos + empacotamento
def unwrap_object_64ppm(ob, mode="smart", angle_limit=58.0):
    """Abre UV limpa para uma peca antes de escalar todas as ilhas para 64 px/m."""
    me = ob.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    if mode == "cube":
        bpy.ops.uv.cube_project(cube_size=1.0)
    elif mode == "smart":
        bpy.ops.uv.smart_project(angle_limit=math.radians(angle_limit), island_margin=0.02, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    ob.select_set(False)


def extract_islands_and_scale_64ppm(ob, atlas_size=ATLAS_SIZE, ppm=TEXELS_PER_METER):
    """Encontra ilhas UV conectadas, escala cada ilha para exatamente `ppm` px/m e retorna lista de ilhas."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    uv_layer = bm.loops.layers.uv.verify()
    bm.faces.ensure_lookup_table()

    # Agrupa faces em ilhas UV conectadas (arestas com mesma coordenada UV)
    visited = set()
    islands = []
    # Mapa de aresta -> faces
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
                u0 = l[uv_layer].uv
                u1 = l.link_loop_next[uv_layer].uv
                for nf in e.link_faces:
                    if nf.index in visited:
                        continue
                    # Confere se compartilha UV nessa aresta
                    shared = False
                    for nl in nf.loops:
                        if nl.edge == e:
                            nu0 = nl[uv_layer].uv
                            nu1 = nl.link_loop_next[uv_layer].uv
                            if ((u0 - nu0).length < 1e-4 and (u1 - nu1).length < 1e-4) or (
                                (u0 - nu1).length < 1e-4 and (u1 - nu0).length < 1e-4
                            ):
                                shared = True
                                break
                    if shared:
                        visited.add(nf.index)
                        stack.append(nf)
        islands.append(comp)

    # Escala cada ilha para densidade exata `ppm` pixels por metro no atlas
    uv_per_m = ppm / float(atlas_size)
    island_boxes = []
    for comp in islands:
        area_3d = sum(f.calc_area() for f in comp)
        area_uv = 0.0
        for f in comp:
            uvs = [l[uv_layer].uv for l in f.loops]
            for i in range(1, len(uvs) - 1):
                a, b, c = uvs[0], uvs[i], uvs[i + 1]
                area_uv += 0.5 * abs((b.x - a.x) * (c.y - a.y) - (c.x - a.x) * (b.y - a.y))
        if area_3d < 1e-8 or area_uv < 1e-10:
            scale = 1.0
        else:
            target_uv_area = area_3d * (uv_per_m ** 2)
            scale = math.sqrt(target_uv_area / area_uv)
        us = []
        vs = []
        for f in comp:
            for l in f.loops:
                l[uv_layer].uv *= scale
                us.append(l[uv_layer].uv.x)
                vs.append(l[uv_layer].uv.y)
        umin, umax = min(us), max(us)
        vmin, vmax = min(vs), max(vs)
        w = max(umax - umin, 1e-5)
        h = max(vmax - vmin, 1e-5)
        # Normaliza origem da ilha para (0, 0) e gira se altura > largura para empacotar melhor
        rot = h > w * 1.15
        for f in comp:
            for l in f.loops:
                x = l[uv_layer].uv.x - umin
                y = l[uv_layer].uv.y - vmin
                if rot:
                    l[uv_layer].uv.x = y
                    l[uv_layer].uv.y = w - x
                else:
                    l[uv_layer].uv.x = x
                    l[uv_layer].uv.y = y
        if rot:
            w, h = h, w
        island_boxes.append((comp, w, h))

    return bm, uv_layer, island_boxes


def pack_all_parts_64ppm(part_entries, atlas_size=ATLAS_SIZE, ppm=TEXELS_PER_METER, pad_px=2.0):
    """Empacota todas as pecas do personagem no mesmo atlas 256x256 mantendo 64.0 px/m exatos."""
    pad = pad_px / float(atlas_size)
    records = []
    bms = []
    for ob, part_id in part_entries:
        bm, uv_layer, boxes = extract_islands_and_scale_64ppm(ob, atlas_size, ppm)
        bms.append((ob, bm, uv_layer))
        for comp, w, h in boxes:
            records.append(dict(ob=ob, uv_layer=uv_layer, comp=comp, w=w, h=h))

    # Shelf packer ordenado por altura decrescente (sem alterar escala das ilhas!)
    records.sort(key=lambda r: r["h"], reverse=True)
    x = pad
    y = pad
    shelf_h = 0.0
    max_y_used = 0.0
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
        max_y_used = max(max_y_used, y + shelf_h)

    if max_y_used > 1.0:
        raise RuntimeError(f"Atlas {atlas_size}x{atlas_size} estourou ({max_y_used:.3f}); aumente ATLAS_SIZE.")

    # Grava de volta nas malhas e mede densidade real (px/m)
    densities = []
    for ob, bm, uv_layer in bms:
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.update()
        me = ob.data
        me.calc_loop_triangles()
        uvs = me.uv_layers.active.data
        a3_tot, auv_tot = 0.0, 0.0
        for t in me.loop_triangles:
            v0, v1, v2 = (me.vertices[i].co for i in t.vertices)
            a3 = 0.5 * (v1 - v0).cross(v2 - v0).length
            u0, u1, u2 = (uvs[i].uv for i in t.loops)
            auv = 0.5 * abs((u1.x - u0.x) * (u2.y - u0.y) - (u2.x - u0.x) * (u1.y - u0.y))
            a3_tot += a3
            auv_tot += auv
        if a3_tot > 1e-6:
            d = math.sqrt((auv_tot * atlas_size * atlas_size) / a3_tot)
            densities.append((ob.name, d, a3_tot))
    print(f"UV PACK 64px/m: {len(records)} ilhas, uso vertical={max_y_used*100:.1f}% do atlas {atlas_size}x{atlas_size}")
    for name, d, area in densities:
        print(f"  TEXEL {name:20s}: {d:5.1f} px/m (area={area:.3f} m2)")


# ---------------------------------------------------------------- rasterizacao e pintura hi-bit
def bake_atlas_buffers(part_entries, size=ATLAS_SIZE):
    """Rasteriza posicao 3D, normal e ID de parte de todas as malhas no atlas 256x256."""
    pos = np.zeros((size, size, 3), np.float32)
    nrm = np.zeros((size, size, 3), np.float32)
    pid = np.zeros((size, size), np.int32)
    mask = np.zeros((size, size), bool)

    for ob, part_id in part_entries:
        me = ob.data
        me.calc_loop_triangles()
        nt = len(me.loop_triangles)
        if nt == 0:
            continue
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
            x0, y0 = np.floor(uvs.min(0)).astype(int)
            x1, y1 = np.ceil(uvs.max(0)).astype(int)
            x0, y0 = max(x0, 0), max(y0, 0)
            x1, y1 = min(x1, size - 1), min(y1, size - 1)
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
            p = w0[..., None] * co[vs[0]] + w1[..., None] * co[vs[1]] + w2[..., None] * co[vs[2]]
            n = w0[..., None] * vn[vs[0]] + w1[..., None] * vn[vs[1]] + w2[..., None] * vn[vs[2]]
            pos[sl][inside] = p[inside]
            nrm[sl][inside] = n[inside]
            pid[sl][inside] = part_id
            mask[sl] |= inside

    # Padding de 3 pixels contra sangramento em mipmaps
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

    # Normaliza normais
    nlen = np.linalg.norm(nrm, axis=-1, keepdims=True)
    nrm = np.where(nlen > 1e-5, nrm / np.maximum(nlen, 1e-5), np.array([0.0, 0.0, 1.0], np.float32))
    return pos, nrm, pid, mask


def paint_hibit_atlas(key, cfg, pos, nrm, pid, landmarks):
    """Pinta atlas hi-bit em 3D: cores chapadas, gradientes suaves, desgaste pintado e tracos fortes."""
    h, w = pid.shape
    seed = cfg["seed"]
    col = np.zeros((h, w, 3), np.float32) + np.array([0.16, 0.17, 0.17], np.float32)

    x = pos[..., 0]
    y = pos[..., 1]
    z = pos[..., 2]
    ax = np.abs(x)
    nz = np.clip(nrm[..., 2], -1.0, 1.0)
    ny = np.clip(nrm[..., 1], -1.0, 1.0)

    # Ruido suave organico (sem granulado ruidoso estilo Minecraft)
    n_big = fbm(pos, 4.5, seed, octaves=3)
    n_med = fbm(pos, 11.0, seed + 7, octaves=2)
    wear = smoothstep(0.52, 0.78, n_big * 0.65 + n_med * 0.35)
    top_light = 0.86 + 0.24 * np.clip(nz * 0.5 + 0.5, 0.0, 1.0)

    def fill_part(part_id, base_c, hi_c=None, dark_c=None, wear_amt=0.18, top_amt=1.0):
        m = pid == part_id
        if not m.any():
            return
        b = np.array(base_c, np.float32)
        c = np.broadcast_to(b, (h, w, 3)).copy()
        if hi_c is not None:
            hi = np.array(hi_c, np.float32)
            t = np.clip((nz * 0.5 + 0.5) * 0.55 + n_big * 0.45, 0.0, 1.0)
            c = c * (1.0 - t[..., None] * 0.55) + hi * (t[..., None] * 0.55)
        if dark_c is not None:
            dk = np.array(dark_c, np.float32)
            t = np.clip((-nz * 0.5 + 0.5) * 0.5 + (1.0 - n_big) * 0.3, 0.0, 1.0)
            c = c * (1.0 - t[..., None] * 0.35) + dk * (t[..., None] * 0.35)
        # Sombra suave e desgaste pintado
        c *= 1.0 - wear_amt * (1.0 - n_big[..., None]) * 0.45
        c *= (1.0 - top_amt) + top_amt * top_light[..., None]
        col[m] = c[m]

    # 1. PELE E ROSTO HI-BIT (12 a 16 pixels no rosto, leitura clara)
    fill_part(PART_SKIN, cfg["skin"], hi_c=tuple(min(0.72, v * 1.12) for v in cfg["skin"]), wear_amt=0.06, top_amt=0.7)
    m_skin = pid == PART_SKIN
    if m_skin.any():
        eye_z = landmarks["eye_z"]
        neck_z = landmarks["neck_z"]
        # Sombra no pescoco sob o queixo
        chin_ao = smoothstep(eye_z - 0.075, neck_z + 0.01, z) * smoothstep(neck_z - 0.06, neck_z + 0.01, z)
        col[m_skin] *= (1.0 - 0.24 * chin_ao[m_skin, None])
        # Rosto frontal (-Y)
        face_front = m_skin & (y < -0.02) & (z > neck_z + 0.02)
        if face_front.any():
            # Barba rala / sombra de mandibula no Roderick
            if cfg["stubble"] is not None:
                jaw = face_front & (z < eye_z - 0.045) & (z > neck_z + 0.035) & (ax < 0.072)
                st_c = np.array(cfg["stubble"], np.float32)
                col[jaw] = col[jaw] * 0.58 + st_c * 0.42
            # Sobrancelhas e olhos nitidos (1-2 px hi-bit)
            brows = face_front & (np.abs(z - (eye_z + 0.023)) < 0.0075) & (ax > 0.013) & (ax < 0.052)
            col[brows] = np.array(cfg["hair_col"], np.float32) * 0.78
            eyes_m = face_front & (np.abs(z - (eye_z + 0.002)) < 0.0068) & (ax > 0.019) & (ax < 0.042)
            col[eyes_m] = np.array([0.10, 0.08, 0.08], np.float32)
            # Sombra sutil sob o nariz e boca
            nose_sh = face_front & (np.abs(z - (eye_z - 0.032)) < 0.007) & (ax < 0.016)
            col[nose_sh] *= 0.80
            mouth = face_front & (np.abs(z - (eye_z - 0.058)) < 0.006) & (ax < 0.024)
            col[mouth] = col[mouth] * 0.65 + np.array([0.36, 0.20, 0.18], np.float32) * 0.35
            # Oculos da Loren pintados tambem na pele como reforco (2-3 px escuros)
            if key == "loren":
                ring_l = np.sqrt((ax - 0.031) ** 2 + (z - eye_z) ** 2)
                g_ring = face_front & (np.abs(ring_l - 0.022) < 0.0055)
                col[g_ring] = np.array([0.07, 0.06, 0.06], np.float32)
        # Sombra leve nos antebracos/maos expostos
        arms = m_skin & (ax > 0.48)
        col[arms] *= (0.90 + 0.14 * np.clip(nz[arms, None] * 0.5 + 0.5, 0.0, 1.0))

    # 2. CABELO (topo iluminado na isometrica, nuca mais escura; ombre na Loren)
    fill_part(PART_HAIR, cfg["hair_col"], hi_c=cfg["hair_hi"], dark_c=(0.09, 0.06, 0.04), wear_amt=0.08, top_amt=1.0)
    m_hair = pid == PART_HAIR
    if m_hair.any():
        head_top = landmarks["head_top"]
        crown = smoothstep(head_top - 0.16, head_top, z)
        if key == "loren":
            # Ombre claro nas pontas (parte baixa do cabelo)
            ombre = smoothstep(head_top - 0.18, head_top - 0.42, z)
            hi = np.array(cfg["hair_hi"], np.float32)
            col[m_hair] = col[m_hair] * (1.0 - ombre[m_hair, None] * 0.72) + hi * (ombre[m_hair, None] * 0.72)
        else:
            # Reflexo quente no topo da cabeca para ler bem de cima
            hi = np.array(cfg["hair_hi"], np.float32)
            col[m_hair] = col[m_hair] * (1.0 - crown[m_hair, None] * 0.35) + hi * (crown[m_hair, None] * 0.35)
        # Risco sutil de divisao do cabelo
        part_line = m_hair & (z > head_top - 0.06) & (np.abs(x - 0.015) < 0.014)
        col[part_line] *= 0.72

    # 3. JAQUETA (costuras, bolsos no peito, punhos dobrados, desgaste nas bordas)
    fill_part(PART_JACKET, cfg["jacket"], hi_c=cfg["jacket_hi"], dark_c=(0.10, 0.11, 0.11), wear_amt=0.20, top_amt=0.95)
    m_jac = pid == PART_JACKET
    if m_jac.any():
        hem_z = landmarks["hem_z"]
        neck_z = landmarks["neck_z"]
        if key == "acid_suit":
            # Traje acido: ombros, peito superior, carcela central, bolsos baixos e cotovelos em preto fosco
            dark_panel = np.array([0.14, 0.15, 0.15], np.float32)
            shoulders = m_jac & (z > neck_z - 0.13)
            placket = m_jac & (y < 0.0) & (ax < 0.042)
            low_pockets = m_jac & (y < 0.0) & (z > hem_z + 0.03) & (z < hem_z + 0.21) & (ax > 0.06) & (ax < 0.185)
            elbows = m_jac & (ax > 0.38) & (ax < 0.56)
            black_m = shoulders | placket | low_pockets | elbows
            col[black_m] = dark_panel * top_light[black_m, None] * (0.90 + 0.15 * n_big[black_m, None])
            # Borda escura da jaqueta e sujeira leve na barra
            dirt_j = smoothstep(hem_z + 0.22, hem_z, z) * 0.28 * wear
            col[m_jac] *= (1.0 - dirt_j[m_jac, None])
        else:
            # Gola e borda frontal da jaqueta aberta levemente destacadas
            collar = m_jac & (z > neck_z - 0.05)
            col[collar] *= 1.12
            # Bolsos no peito (frente)
            chest_p = m_jac & (y < -0.04) & (ax > 0.065) & (ax < 0.165) & (np.abs(z - (neck_z - 0.17)) < 0.015)
            col[chest_p] *= 0.72
            # Punhos dobrados nas mangas arregaçadas do Roderick
            if cfg["rolled_sleeves"]:
                cuff = m_jac & (ax > cfg["sleeve_end_x"] - 0.055)
                col[cuff] *= 1.16
                cuff_line = m_jac & (np.abs(ax - (cfg["sleeve_end_x"] - 0.05)) < 0.012)
                col[cuff_line] *= 0.68
            # Desgaste/poeira na barra inferior
            dirt_j = smoothstep(hem_z + 0.20, hem_z, z) * 0.25 * wear
            col[m_jac] = col[m_jac] * (1.0 - dirt_j[m_jac, None]) + np.array([0.14, 0.12, 0.10], np.float32) * dirt_j[m_jac, None]

    # 4. CAMISA POLO / CAMISETA
    fill_part(PART_SHIRT, cfg["shirt"], dark_c=(0.08, 0.09, 0.09), wear_amt=0.10, top_amt=0.75)

    # 5. CALCA CARGO (poeira nos joelhos/canelas, sombra nas costuras)
    fill_part(PART_PANTS, cfg["pants"], hi_c=cfg["pants_hi"], dark_c=(0.09, 0.10, 0.10), wear_amt=0.22, top_amt=0.85)
    m_pan = pid == PART_PANTS
    if m_pan.any():
        knee_z = landmarks["knee_z"]
        grime = cfg.get("grime", 1.0)
        knee_dust = np.exp(-((z - knee_z) / 0.11) ** 2) * np.clip(-ny, 0.0, 1.0) * 0.24 * grime
        mud = smoothstep(0.42, 0.15, z) * 0.34 * (0.5 + 0.5 * wear) * grime
        dust_c = np.array([0.24, 0.20, 0.16], np.float32)
        mud_c = np.array([0.11, 0.09, 0.07], np.float32)
        col[m_pan] = col[m_pan] * (1.0 - knee_dust[m_pan, None]) + dust_c * knee_dust[m_pan, None]
        col[m_pan] = col[m_pan] * (1.0 - mud[m_pan, None]) + mud_c * mud[m_pan, None]

    # 6. CINTO E FIVELA
    fill_part(PART_BELT, cfg["belt"], wear_amt=0.10, top_amt=0.75)
    m_belt = pid == PART_BELT
    if m_belt.any():
        buckle = m_belt & (y < -0.05) & (ax < 0.042)
        col[buckle] = np.array([0.30, 0.31, 0.33], np.float32)

    # 7. BOTAS (sola escura + desgaste de lama)
    fill_part(PART_BOOTS, cfg["boots"], hi_c=tuple(v * 1.25 for v in cfg["boots"]), dark_c=(0.08, 0.07, 0.06), wear_amt=0.25, top_amt=0.85)
    m_boot = pid == PART_BOOTS
    if m_boot.any():
        sole = m_boot & (z < 0.042)
        col[sole] = np.array([0.08, 0.08, 0.08], np.float32)
        laces = m_boot & (y < -0.02) & (z > 0.06) & (z < 0.20) & (np.abs(ax - landmarks["foot_x"]) < 0.022)
        col[laces] *= 0.72

    # 8. MOCHILA TATICA MOLLE (grande destaque na isometrica)
    fill_part(PART_PACK, cfg["pack"], hi_c=tuple(min(0.50, v * 1.28) for v in cfg["pack"]), dark_c=cfg["pack_dark"], wear_amt=0.24, top_amt=1.0)
    m_pack = pid == PART_PACK
    if m_pack.any():
        # Faixas horizontais MOLLE na face traseira da mochila
        molle = m_pack & (y > 0.24) & (np.sin(z * 115.0) > 0.35) & (z < landmarks["pack_top"] - 0.14)
        col[molle] *= 0.72
        # Patch de velcro escuro na parte superior traseira da mochila do Roderick
        if key == "roderick":
            velcro = m_pack & (y > 0.22) & (ax < 0.075) & (z > landmarks["pack_top"] - 0.13) & (z < landmarks["pack_top"] - 0.05)
            col[velcro] = np.array(cfg["pack_dark"], np.float32) * 0.92
        # Topo iluminado para leitura isometrica
        top_p = m_pack & (nz > 0.45)
        col[top_p] *= 1.16

    # 9. ALCAS DA MOCHILA (com fivela clara no peito esquerdo do Roderick)
    fill_part(PART_STRAPS, tuple(v * 0.85 for v in cfg["pack"]), hi_c=cfg["pack"], wear_amt=0.14, top_amt=0.95)
    m_str = pid == PART_STRAPS
    if m_str.any():
        if key == "roderick":
            chest_b = m_str & (y < -0.05) & (x > 0.055) & (x < 0.15) & (np.abs(z - (landmarks["neck_z"] - 0.12)) < 0.025)
            col[chest_b] = np.array([0.44, 0.45, 0.46], np.float32)

    # 10. BOLSA DE COXA / BOLSA LATERAL
    fill_part(PART_POUCH, cfg["pouch"], hi_c=tuple(min(0.55, v * 1.25) for v in cfg["pouch"]), dark_c=cfg["pack_dark"], wear_amt=0.22, top_amt=0.95)

    # 11. CARCACA DO SCANNER / LANTERNA / METAL
    fill_part(PART_PLATE, cfg["plate"], hi_c=(0.30, 0.32, 0.34), dark_c=(0.09, 0.10, 0.11), wear_amt=0.15, top_amt=0.90)

    # 12. CAPUZ / LUVAS / OCULOS (Loren e Traje Acido)
    fill_part(PART_HOOD, (0.16, 0.17, 0.17), hi_c=(0.26, 0.27, 0.27), dark_c=(0.09, 0.10, 0.10), wear_amt=0.18, top_amt=1.0)
    fill_part(PART_GLOVE, (0.13, 0.14, 0.14), hi_c=(0.21, 0.22, 0.22), dark_c=(0.07, 0.08, 0.08), wear_amt=0.12, top_amt=0.85)
    fill_part(PART_GLASSES, (0.06, 0.06, 0.07), wear_amt=0.0, top_amt=0.4)

    # Limite de albedo claro (~70%) e quantizacao suave hi-bit (sem dithering)
    col = np.clip(col, 0.04, 0.72)
    col = np.round(col * 32.0) / 32.0
    return col


# ---------------------------------------------------------------- construcao de um personagem
def build_character(key, cfg, preview_dir=None, checker_dir=None):
    reset_scene()
    sc = bpy.context.scene
    sc.render.fps = 30
    rng_seed = cfg["seed"]

    # 1. Importa animacoes da Universal Animation Library
    ual = import_gltf(os.path.join(SRC, "anim", "UAL1_Standard.glb"))
    actions = {}
    for out_name, src_name in ANIMS.items():
        act = bpy.data.actions[src_name]
        act.name = out_name
        act.use_fake_user = True
        actions[out_name] = act
    for o in ual:
        bpy.data.objects.remove(o, do_unlink=True)
    ual2 = import_gltf(os.path.join(SRC, "anim2", "UAL2_Standard.glb"))
    for out_name, src_name in ANIMS2.items():
        act = bpy.data.actions[src_name]
        act.name = out_name
        act.use_fake_user = True
        actions[out_name] = act
    for o in ual2:
        bpy.data.objects.remove(o, do_unlink=True)

    # 2. Importa base humana e remove malhas micro (sobrancelhas 984 tris, olhos 768 tris -> pintados no rosto hi-bit)
    objs = import_gltf(os.path.join(SRC, "base", cfg["base"]))
    arm = next(o for o in objs if o.type == "ARMATURE")
    arm.name = key + "_rig"
    arm.data.name = key + "_rig"
    body = next(o for o in objs if o.type == "MESH" and len(o.data.vertices) > 3000)
    for o in list(objs):
        if o.type == "MESH" and o is not body:
            bpy.data.objects.remove(o, do_unlink=True)
    for pb in arm.pose.bones:
        pb.custom_shape = None

    pelvis_z = bone_pos(arm, "pelvis").z
    neck_z = bone_pos(arm, "neck_01").z
    head_z = bone_pos(arm, "Head").z
    wrist_x = abs(bone_pos(arm, "hand_l").x)
    arm_z = bone_pos(arm, "upperarm_l").z
    hem_z = pelvis_z - cfg["hem_drop"]
    knee_z = bone_pos(arm, "calf_l").z
    thigh_x = abs(bone_pos(arm, "thigh_l").x)
    foot_x = abs(bone_pos(arm, "foot_l").x)
    sleeve_x = cfg["sleeve_end_x"]

    head_top = max(v.co.z for v in body.data.vertices)
    eye_z = head_z + 0.098

    # 3. Extrai cascas de roupa ANTES de recortar o corpo oculto
    # Camisa cobre peito, pescoco e ombros superiores para nunca abrir fresta na gola
    shirt = make_shell(
        body,
        key + "_shirt",
        lambda v: hem_z - 0.03 < v.co.z < neck_z + 0.055 and abs(v.co.x) < 0.215 and (v.co.y < 0.08 or v.co.z > neck_z - 0.09),
        lambda v: 0.010,
        noise_amp=0.002,
        seed=rng_seed,
        target_tris=240,
    )

    # Jaqueta aberta com mangas dobradas (Roderick) ou inteiras (Loren / Traje Acido)
    def jacket_keep(v):
        x, z = abs(v.co.x), v.co.z
        if z > neck_z + 0.045 or z < hem_z - 0.015 or x > sleeve_x:
            return False
        return x < 0.23 or abs(z - arm_z) < 0.22

    def jacket_gap(f):
        if key == "acid_suit":
            return False  # jaqueta impermeavel fechada
        c = f.calc_center_median()
        return abs(c.x) < 0.042 + 0.008 * max(0.0, (c.z - hem_z) / 0.55) and c.y < 0.0 and f.normal.y < -0.08 and c.z < neck_z - 0.04

    def jacket_off(v):
        base_off = 0.030 if abs(v.co.x) < 0.20 else 0.025
        if cfg["rolled_sleeves"] and abs(v.co.x) > sleeve_x - 0.055:
            base_off += 0.012  # volume da manga dobrada no antebraco
        if key == "acid_suit":
            base_off += 0.008  # casaco impermeavel mais largo
        return base_off

    jacket = make_shell(
        body,
        key + "_jacket",
        jacket_keep,
        jacket_off,
        drop_face=jacket_gap,
        noise_amp=0.007,
        seed=rng_seed + 3,
        smooth=8,
        min_off=0.018,
        target_tris=960,
    )

    # Alcas da mochila sobre os ombros (faixas estreitas e limpas acima da jaqueta)
    straps = make_shell(
        body,
        key + "_straps",
        lambda v: 0.088 < abs(v.co.x) < 0.136 and hem_z + 0.18 < v.co.z < neck_z + 0.035,
        lambda v: 0.045 if key == "acid_suit" else 0.042,
        target_tris=120,
    )

    # Calca cargo, cinto e botas (calca sobrepoe o cano da bota para nunca abrir fresta no tornozelo!)
    cuff_z = 0.135
    pants = make_shell(
        body,
        key + "_pants",
        lambda v: cuff_z < v.co.z < pelvis_z + 0.105 and abs(v.co.x) < 0.30,
        lambda v: 0.020 + 0.014 * smoothstep(0.36, cuff_z, v.co.z),
        noise_amp=0.007,
        seed=rng_seed + 7,
        smooth=4,
        min_off=0.014,
        target_tris=780,
    )
    belt = make_shell(
        body,
        key + "_belt",
        lambda v: pelvis_z + 0.022 < v.co.z < pelvis_z + 0.082 and abs(v.co.x) < 0.26,
        lambda v: 0.027,
        target_tris=90,
    )
    boots = make_shell(
        body,
        key + "_boots",
        lambda v: v.co.z < 0.295 and abs(v.co.x) > 0.02,
        lambda v: 0.018 - 0.006 * smoothstep(0.11, 0.295, v.co.z),
        noise_amp=0.003,
        seed=rng_seed + 9,
        smooth=5,
        min_off=0.011,
        target_tris=460,
    )

    # 4. Recorta o corpo base para manter SOMENTE pele visivel (cabeca, pescoco/ombro interno, antebracos expostos e maos)
    def keep_visible_skin(v):
        z, ax = v.co.z, abs(v.co.x)
        if z > neck_z - 0.12 and ax < 0.20:
            return True  # cabeca, pescoco e base da gola sem buracos
        if ax > sleeve_x - 0.065 and abs(z - arm_z) < 0.21:
            return True  # antebracos expostos sob a manga dobrada + maos
        return False

    skin_part_id = PART_GLOVE if key == "acid_suit" else PART_SKIN
    bm_b = bmesh.new()
    bm_b.from_mesh(body.data)
    for f in list(bm_b.faces):
        if not any(keep_visible_skin(v) for v in f.verts):
            bm_b.faces.remove(f)
    for v in list(bm_b.verts):
        if not v.link_faces:
            bm_b.verts.remove(v)
    bmesh.ops.remove_doubles(bm_b, verts=bm_b.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
    bm_b.to_mesh(body.data)
    bm_b.free()
    body.name = key + "_skin"
    decimate_to_tris(body, 960 if key != "acid_suit" else 520, preserve_uv=True)
    body.data.shade_smooth()

    part_entries = [
        (body, skin_part_id),
        (shirt, PART_SHIRT),
        (jacket, PART_JACKET),
        (straps, PART_STRAPS),
        (pants, PART_PANTS),
        (belt, PART_BELT),
        (boots, PART_BOOTS),
    ]
    for ob, _ in part_entries:
        attach_to_rig(ob, arm)

    # 5. Cabelo (Roderick / Loren) ou Capuz + Mascara de Gas (Traje Acido)
    if cfg["hair"] is not None:
        hobjs = import_gltf(os.path.join(SRC, "hair", cfg["hair"] + ".gltf"))
        hair = next(o for o in hobjs if o.type == "MESH" and not o.name.startswith("Icosphere"))
        for o in [o for o in hobjs if o is not hair]:
            bpy.data.objects.remove(o, do_unlink=True)
        hair.parent = None
        hair.name = key + "_hair"
        pivot = head_z + cfg["hair_pivot"]
        hc = Vector((0.0, 0.025, head_z + 0.11))
        for v in hair.data.vertices:
            if v.co.z < pivot:
                v.co.z = pivot - (pivot - v.co.z) * cfg["hair_stretch"]
            # Leve volume extra no cabelo para cobrir bem a nuca e ler forte de cima
            dv = v.co - hc
            v.co = hc + Vector((dv.x * 1.05, dv.y * 1.05, dv.z * 1.02))
        weld_mesh(hair, 1e-4)
        decimate_to_tris(hair, 540, preserve_uv=False)
        hair.data.shade_smooth()
        attach_to_rig(hair, arm)
        part_entries.append((hair, PART_HAIR))
    else:
        # Capuz arredondado moldado na propria cabeca + oculos claros + mascara de gas 2 filtros (Traje Acido)
        hood_shell = make_shell(
            body,
            key + "_hood_shell",
            lambda v: v.co.z > neck_z - 0.03 and abs(v.co.x) < 0.16,
            lambda v: 0.028 if v.co.y > -0.04 else 0.012,
            drop_face=lambda f: f.calc_center_median().y < -0.065 and f.calc_center_median().z > head_z + 0.01 and f.calc_center_median().z < head_z + 0.145 and abs(f.calc_center_median().x) < 0.068,
            smooth=6,
            min_off=0.014,
            target_tris=280,
        )
        attach_to_rig(hood_shell, arm)
        part_entries.append((hood_shell, PART_HOOD))
        mask_parts = [
            box_mesh("mask_snout", (0.0, -0.105, head_z + 0.048), (0.075, 0.075, 0.078), bevel=0.022, segments=1),
            tube_mesh("filter_l", [(0.042, -0.098, head_z + 0.036), (0.078, -0.125, head_z + 0.022)], 0.029, sides=8),
            tube_mesh("filter_r", [(-0.042, -0.098, head_z + 0.036), (-0.078, -0.125, head_z + 0.022)], 0.029, sides=8),
        ]
        mask_ob = join_objects(mask_parts, key + "_mask")
        mask_ob.data.shade_smooth()
        rigid_to_bone(mask_ob, arm, "Head")
        part_entries.append((mask_ob, PART_PLATE))
        goggle_mat = new_material(key + "_goggles", color=(0.45, 0.54, 0.56), rough=0.25)
        goggle_ob = box_mesh(key + "_goggles", (0.0, -0.095, eye_z + 0.002), (0.125, 0.032, 0.052), bevel=0.012, segments=1, mat=goggle_mat)
        rigid_to_bone(goggle_ob, arm, "Head")

    # 6. Acessorios de silhueta (cabeca, ombros, mochila, bolsos, aparelho de pulso)
    def surf_y(obj, x0, z0, front=True, dx=0.05, dz=0.05):
        ys = [v.co.y for v in obj.data.vertices if abs(v.co.x - x0) < dx and abs(v.co.z - z0) < dz]
        return (min(ys) if front else max(ys)) if ys else (0.12 if not front else -0.12)

    def surf_x(obj, z0, side, dz=0.05):
        xs = [v.co.x for v in obj.data.vertices if abs(v.co.z - z0) < dz and v.co.x * side > 0.04 and abs(v.co.x) < 0.30]
        return max(xs, key=lambda q: abs(q)) if xs else side * 0.18

    back_y = surf_y(jacket, 0.0, 1.30, front=False, dx=0.10, dz=0.10)
    torso_z = (hem_z + neck_z) * 0.5 + 0.08
    if key == "roderick":
        pack_w, pack_d, pack_h = 0.32, 0.17, 0.43
    elif key == "acid_suit":
        pack_w, pack_d, pack_h = 0.30, 0.16, 0.44
    else:
        pack_w, pack_d, pack_h = 0.25, 0.13, 0.34  # mochila mais compacta da Loren

    pack_top = torso_z + 0.02 + pack_h * 0.5
    pack_y = back_y + pack_d * 0.34  # mais colada nas costas como na folha lateral
    pack_parts = [
        box_mesh("pack_main", (0.0, pack_y, torso_z + 0.02), (pack_w, pack_d, pack_h), bevel=0.045, segments=1),
        box_mesh("pack_pocket", (0.0, pack_y + pack_d * 0.50 + 0.02, torso_z - 0.08), (pack_w * 0.80, 0.065, pack_h * 0.44), bevel=0.018, segments=1),
        box_mesh("pack_top_cap", (0.0, pack_y - 0.005, pack_top - 0.015), (pack_w * 0.86, pack_d * 0.92, 0.075), bevel=0.028, segments=1),
    ]
    pack_ob = join_objects(pack_parts, key + "_pack")
    pack_ob.data.shade_smooth()
    rigid_to_bone(pack_ob, arm, "spine_03")
    part_entries.append((pack_ob, PART_PACK))

    # Bolsos cargo nas duas coxas
    for side in (-1, 1):
        ox = surf_x(pants, 0.68, side)
        pk = box_mesh(
            f"cargo_{side}",
            (ox + side * 0.010, bone_pos(arm, "thigh_l").y + 0.005, 0.68),
            (0.042, 0.135, 0.175),
            bevel=0.010,
            segments=1,
        )
        pk.data.shade_smooth()
        rigid_to_bone(pk, arm, "thigh_l" if side > 0 else "thigh_r")
        part_entries.append((pk, PART_PANTS))

    # Materiais emissivos separados (aparelho de pulso + lente da lanterna)
    glow_cyan = (0.14, 0.90, 1.0)
    glow_mat = new_material(key + "_glow", color=glow_cyan, rough=0.25, emit=glow_cyan, emit_strength=1.2)
    lens_mat = new_material(key + "_lens", color=(1.0, 0.92, 0.70), rough=0.25, emit=(1.0, 0.90, 0.65), emit_strength=0.8)
    emissive_objs = []

    if key == "roderick":
        # Bolsa tatica na COXA DIREITA (-X), conforme char_sheet_roderick.jpg (frente e costas)
        ox_r = surf_x(pants, 0.84, -1)
        ty = bone_pos(arm, "thigh_r").y
        pouch_parts = [
            box_mesh("thigh_pouch", (ox_r - 0.022, ty, 0.83), (0.070, 0.125, 0.145), bevel=0.014, segments=1),
            box_mesh("thigh_flap", (ox_r - 0.028, ty, 0.89), (0.074, 0.130, 0.036), bevel=0.008, segments=1),
            tube_mesh(
                "thigh_strap",
                [
                    (ox_r + 0.07 + 0.095 * math.cos(a), ty + 0.095 * math.sin(a), 0.80)
                    for a in np.linspace(0, 2 * math.pi, 10, endpoint=False)
                ],
                0.011,
                sides=5,
                closed=True,
            ),
        ]
        pouch_ob = join_objects(pouch_parts, key + "_thigh_pouch")
        pouch_ob.data.shade_smooth()
        rigid_to_bone(pouch_ob, arm, "thigh_r")
        part_entries.append((pouch_ob, PART_POUCH))

        # Aparelho de pulso no ANTEBRACO ESQUERDO (+X, osso lowerarm_l), fiel a char_sheet_roderick.jpg
        la_h, la_t = bone_pos(arm, "lowerarm_l"), bone_pos(arm, "lowerarm_l", tail=True)
        mid = la_h.lerp(la_t, 0.64)  # entre manga dobrada e pulso
        r_forearm = 0.048
        sc_body = box_mesh("scanner_body", (mid.x, mid.y, mid.z + r_forearm + 0.014), (0.135, 0.072, 0.028), bevel=0.007, segments=1)
        sc_strap_a = box_mesh("scanner_strap_a", (mid.x - 0.042, mid.y, mid.z), (0.024, 0.106, 0.106), bevel=0.008, segments=1)
        sc_strap_b = box_mesh("scanner_strap_b", (mid.x + 0.042, mid.y, mid.z), (0.024, 0.106, 0.106), bevel=0.008, segments=1)
        scanner_case = join_objects([sc_body, sc_strap_a, sc_strap_b], key + "_scanner_case")
        scanner_case.data.shade_smooth()
        rigid_to_bone(scanner_case, arm, "lowerarm_l")
        part_entries.append((scanner_case, PART_PLATE))

        # Tela emissiva do aparelho de pulso (pixel ciano brilhante visivel de longe)
        sc_screen = box_mesh(
            key + "_scanner_screen",
            (mid.x - 0.006, mid.y, mid.z + r_forearm + 0.030),
            (0.088, 0.048, 0.007),
            bevel=0.002,
            segments=1,
            mat=glow_mat,
        )
        rigid_to_bone(sc_screen, arm, "lowerarm_l")
        emissive_objs.append(sc_screen)

        # Lanterna compacta na mao esquerda (eixo +Z local de hand_l = -Y mundo na T-pose)
        hand_l = bone_pos(arm, "hand_l")
        gl = Vector((hand_l.x + 0.046, hand_l.y, hand_l.z - 0.010))
        dl = Vector((0.0, -1.0, 0.0))
        body_l = tube_mesh("torch_body", [gl - dl * 0.072, gl + dl * 0.072], 0.020, sides=8)
        head_l = tube_mesh("torch_head", [gl + dl * 0.068, gl + dl * 0.115], [0.027, 0.033], sides=8)
        torch_case = join_objects([body_l, head_l], key + "_flashlight_case")
        rigid_to_bone(torch_case, arm, "hand_l")
        part_entries.append((torch_case, PART_PLATE))

        lens_ob = tube_mesh(key + "_flashlight_lens", [gl + dl * 0.115, gl + dl * 0.123], 0.027, mat=lens_mat, sides=8)
        rigid_to_bone(lens_ob, arm, "hand_l")
        emissive_objs.append(lens_ob)

    elif key == "loren":
        # Oculos escuros (2-3 px marcados na isometrica)
        ey = surf_y(body, 0.03, eye_z, front=True, dx=0.04, dz=0.03) - 0.010
        g_parts = []
        for sx in (-0.031, 0.031):
            ring = [(sx + 0.023 * math.cos(a), ey, eye_z + 0.020 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 10, endpoint=False)]
            g_parts.append(tube_mesh("lens_ring", ring, 0.0042, sides=5, closed=True))
        g_parts.append(tube_mesh("bridge", [(-0.008, ey, eye_z + 0.006), (0.008, ey, eye_z + 0.006)], 0.004, sides=4))
        glasses = join_objects(g_parts, key + "_glasses")
        rigid_to_bone(glasses, arm, "Head")
        part_entries.append((glasses, PART_GLASSES))

        # Bolsa lateral marrom no QUADRIL ESQUERDO (+X), fiel a char_sheet_loren.jpg
        ox_l = surf_x(pants, 0.88, 1)
        ty = bone_pos(arm, "thigh_l").y
        bag_parts = [
            box_mesh("side_bag", (ox_l + 0.038, ty + 0.01, 0.87), (0.082, 0.21, 0.20), bevel=0.018, segments=1),
            box_mesh("side_bag_flap", (ox_l + 0.044, ty + 0.01, 0.94), (0.088, 0.215, 0.06), bevel=0.012, segments=1),
        ]
        bag = join_objects(bag_parts, key + "_side_bag")
        bag.data.shade_smooth()
        rigid_to_bone(bag, arm, "pelvis")
        part_entries.append((bag, PART_POUCH))

        # Dois frascos verdes no quadril direito (-X), fiel a char_sheet_loren.jpg
        vial_mat = new_material(key + "_vial", color=(0.25, 0.72, 0.36), rough=0.35, emit=(0.15, 0.55, 0.25), emit_strength=0.45)
        ox_r = surf_x(pants, 0.96, -1)
        v_parts = []
        for dy in (-0.025, 0.015):
            v_parts.append(tube_mesh("vial", [(ox_r - 0.02, ty + dy - 0.05, 0.92), (ox_r - 0.02, ty + dy - 0.05, 0.99)], 0.014, mat=vial_mat, sides=6))
        vials = join_objects(v_parts, key + "_vials")
        rigid_to_bone(vials, arm, "pelvis")
        emissive_objs.append(vials)

    # 7. Abre UV de todas as pecas (preservando a UV limpa original do rosto/pele!) e empacota a 64 px/m
    for ob, pid_val in part_entries:
        if pid_val == PART_SKIN and ob.data.uv_layers:
            continue
        mode = "cube" if pid_val in (PART_PACK, PART_POUCH, PART_PLATE, PART_HOOD) else "smart"
        unwrap_object_64ppm(ob, mode=mode)
    pack_all_parts_64ppm(part_entries, ATLAS_SIZE, TEXELS_PER_METER, pad_px=2.0)

    # 8. Pinta o atlas hi-bit 256x256 a partir das posicoes 3D e paleta da folha oficial
    pos_buf, nrm_buf, pid_buf, _ = bake_atlas_buffers(part_entries, ATLAS_SIZE)
    landmarks = dict(
        eye_z=eye_z,
        neck_z=neck_z,
        head_top=head_top,
        hem_z=hem_z,
        knee_z=knee_z,
        foot_x=foot_x,
        pack_top=pack_top,
    )
    atlas_rgb = paint_hibit_atlas(key, cfg, pos_buf, nrm_buf, pid_buf, landmarks)
    atlas_img = image_from_array(key + "_atlas", atlas_rgb)
    atlas_mat = new_material(key + "_mat", atlas_img, rough=0.88)

    for ob, _ in part_entries:
        ob.data.materials.clear()
        ob.data.materials.append(atlas_mat)

    # Junta todas as malhas do atlas em uma malha limpa por personagem (menos draw calls!)
    atlas_meshes = [ob for ob, _ in part_entries]
    main_mesh = join_objects(atlas_meshes, key + "_mesh")
    attach_to_rig(main_mesh, arm)
    main_mesh.data.shade_smooth()

    # 9. Assenta no chao (z = 0) e limpa atributos extras
    all_meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    zmin = min(min((o.matrix_world @ v.co).z for v in o.data.vertices) for o in all_meshes)
    zmax = max(max((o.matrix_world @ v.co).z for v in o.data.vertices) for o in all_meshes)
    arm.location.z -= zmin
    total_tris = sum(tri_count(o) for o in all_meshes)
    print(f"CHAR {key}: total_tris={total_tris} altura={zmax - zmin:.3f}m meshes={len(all_meshes)}")
    for o in all_meshes:
        for att in list(o.data.color_attributes):
            o.data.color_attributes.remove(att)

    # 10. Previa opcional com textura xadrez 64 px/m (antes do bake de lanterna, na T-pose/idle)
    if checker_dir:
        checker_img = make_checker_image("checker_64ppm", ATLAS_SIZE)
        checker_mat = new_material("checker_mat", checker_img, rough=0.9)
        orig_mats = list(main_mesh.data.materials)
        main_mesh.data.materials.clear()
        main_mesh.data.materials.append(checker_mat)
        render_turnaround(key + "_checker", arm, actions, checker_dir, pose_clip="idle")
        main_mesh.data.materials.clear()
        for m in orig_mats:
            main_mesh.data.materials.append(m)
        bpy.data.materials.remove(checker_mat)
        bpy.data.images.remove(checker_img)

    # 11. Assa variantes com braco esquerdo da lanterna travado (IK + Track To + Visual Keying)
    bake_lantern_actions(arm, actions)

    # 12. Monta faixas NLA para exportacao glTF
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

    # 13. Exporta .glb
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.select_set(True)
    out_path = os.path.join(OUT, cfg["out"])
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
    print(f"EXPORTADO {out_path} ({os.path.getsize(out_path)} bytes, {total_tris} tris)")

    if preview_dir:
        render_turnaround(key + "_final", arm, actions, preview_dir, pose_clip="lantern_idle")
        # Salva tambem o atlas 256x256 para inspecao
        atlas_path = os.path.join(preview_dir, f"{key}_atlas_256.png")
        atlas_img.filepath_raw = atlas_path
        atlas_img.file_format = "PNG"
        atlas_img.save()


# ---------------------------------------------------------------- bake da lanterna estavel
def bake_lantern_actions(arm, actions):
    """Gera variantes lantern_* a partir de idle/walk/run/sprint com IK no braco esquerdo e Track To no pulso."""
    sc = bpy.context.scene
    ad = arm.animation_data_create()
    specs = {
        "idle": dict(bob=0.35, sway_x=0.0, sway_z=0.0, aim_sway_x=0.0, aim_sway_z=0.0, fwd=0.28, drop=0.22, x_off=0.03),
        "walk": dict(bob=0.45, sway_x=0.008, sway_z=0.006, aim_sway_x=0.04, aim_sway_z=0.03, fwd=0.30, drop=0.21, x_off=0.03),
        "run": dict(bob=0.55, sway_x=0.014, sway_z=0.010, aim_sway_x=0.09, aim_sway_z=0.06, fwd=0.31, drop=0.20, x_off=0.03),
        "sprint": dict(bob=0.80, sway_x=0.032, sway_z=0.022, aim_sway_x=0.28, aim_sway_z=0.16, fwd=0.30, drop=0.18, x_off=0.04),
    }

    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm

    for src_name, scfg in specs.items():
        if src_name not in actions:
            continue
        src_act = actions[src_name]
        ad.action = src_act
        if hasattr(ad, "action_slot") and len(src_act.slots):
            ad.action_slot = src_act.slots[0]

        f0 = int(round(src_act.frame_range[0]))
        f1 = int(round(src_act.frame_range[1]))
        n_frames = max(f1 - f0, 1)

        sh_sum = Vector((0.0, 0.0, 0.0))
        pel_pts = []
        for f in range(f0, f1 + 1):
            sc.frame_set(f)
            bpy.context.view_layer.update()
            sh_sum += arm.matrix_world @ arm.pose.bones["upperarm_l"].head
            pel_pts.append((arm.matrix_world @ arm.pose.bones["pelvis"].head).copy())
        sh_mean = sh_sum / (n_frames + 1)
        pel_mean = sum(pel_pts, Vector((0.0, 0.0, 0.0))) / len(pel_pts)

        base_hand = Vector((sh_mean.x + scfg["x_off"], sh_mean.y - scfg["fwd"], sh_mean.z - scfg["drop"]))
        base_pole = Vector((sh_mean.x + 0.16, sh_mean.y + 0.24, sh_mean.z - 0.34))
        base_aim = Vector((base_hand.x, base_hand.y - 3.6, base_hand.z - 0.38))

        empties = []
        for ename, loc in (("lantern_hand_tgt", base_hand), ("lantern_pole_tgt", base_pole), ("lantern_aim_tgt", base_aim)):
            em = bpy.data.objects.new(ename, None)
            em.empty_display_size = 0.06
            sc.collection.objects.link(em)
            em.parent = arm
            em.parent_type = "BONE"
            em.parent_bone = "root"
            em.matrix_world.translation = loc
            empties.append(em)
        hand_em, pole_em, aim_em = empties

        for i, f in enumerate(range(f0, f1 + 1)):
            dp = pel_pts[i] - pel_mean
            phase = 2.0 * math.pi * (i / float(n_frames))
            hand_w = base_hand + Vector((
                dp.x * scfg["bob"] * 0.4 + math.sin(phase) * scfg["sway_x"],
                dp.y * scfg["bob"] * 0.35,
                dp.z * scfg["bob"] + math.sin(phase * 2.0) * scfg["sway_z"],
            ))
            aim_w = base_aim + Vector((
                math.sin(phase) * scfg["aim_sway_x"],
                0.0,
                dp.z * scfg["bob"] * 0.5 + math.sin(phase * 2.0) * scfg["aim_sway_z"],
            ))
            sc.frame_set(f)
            hand_em.matrix_world.translation = hand_w
            hand_em.keyframe_insert(data_path="location", frame=f)
            aim_em.matrix_world.translation = aim_w
            aim_em.keyframe_insert(data_path="location", frame=f)

        pb_low = arm.pose.bones["lowerarm_l"]
        pb_hand = arm.pose.bones["hand_l"]
        c_ik = pb_low.constraints.new("IK")
        c_ik.target = hand_em
        c_ik.chain_count = 2
        c_ik.pole_target = pole_em
        c_ik.pole_angle = math.radians(-90.0)

        c_tr = pb_hand.constraints.new("TRACK_TO")
        c_tr.target = aim_em
        c_tr.track_axis = "TRACK_Z"
        c_tr.up_axis = "UP_X"
        c_tr.use_target_z = False

        bpy.ops.object.mode_set(mode="POSE")
        bpy.ops.pose.select_all(action="SELECT")
        bpy.ops.nla.bake(
            frame_start=f0,
            frame_end=f1,
            only_selected=True,
            visual_keying=True,
            clear_constraints=False,
            use_current_action=False,
            bake_types={"POSE"},
        )
        baked = ad.action
        baked.name = "lantern_" + src_name
        baked.use_fake_user = True
        actions[baked.name] = baked

        pb_low.constraints.remove(c_ik)
        pb_hand.constraints.remove(c_tr)
        bpy.ops.object.mode_set(mode="OBJECT")
        for em in empties:
            if em.animation_data and em.animation_data.action:
                bpy.data.actions.remove(em.animation_data.action)
            bpy.data.objects.remove(em, do_unlink=True)

        ad.action = baked
        if hasattr(ad, "action_slot") and len(baked.slots):
            ad.action_slot = baked.slots[0]
        dirs = []
        for f in range(f0, f1 + 1):
            sc.frame_set(f)
            bpy.context.view_layer.update()
            m = arm.matrix_world @ arm.pose.bones["hand_l"].matrix
            dirs.append(m.to_3x3().col[2].normalized())
        mean_d = sum(dirs, Vector((0.0, 0.0, 0.0))).normalized()
        max_deg = max(math.degrees(mean_d.angle(d)) for d in dirs)
        print(f"BAKED {baked.name}: frames={f0}..{f1} max_dev={max_deg:.2f}deg")


# ---------------------------------------------------------------- render de conferencia (turnaround + isometrica)
def render_turnaround(prefix, arm, actions, folder, pose_clip="idle"):
    os.makedirs(folder, exist_ok=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "TEXTURE"
    sc.display.shading.show_specular_highlight = False
    sc.render.resolution_x, sc.render.resolution_y = 360, 520
    w = bpy.data.worlds.new("w_prev")
    w.color = (0.20, 0.22, 0.26)
    sc.world = w
    cam_data = bpy.data.cameras.new("cam_prev")
    cam = bpy.data.objects.new("cam_prev", cam_data)
    sc.collection.objects.link(cam)
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 2.05
    sc.camera = cam

    ad = arm.animation_data_create()
    if pose_clip in actions:
        ad.action = actions[pose_clip]
        if hasattr(ad, "action_slot") and len(actions[pose_clip].slots):
            ad.action_slot = actions[pose_clip].slots[0]
        sc.frame_set(int(round(actions[pose_clip].frame_range[0])) + 5)
    else:
        ad.action = None
        sc.frame_set(1)
    bpy.context.view_layer.update()

    views = [
        ("front", (0.0, -5.0, 0.92), (math.pi / 2, 0.0, 0.0)),
        ("side_l", (5.0, 0.0, 0.92), (math.pi / 2, 0.0, math.pi / 2)),
        ("back", (0.0, 5.0, 0.92), (math.pi / 2, 0.0, math.pi)),
        ("iso", (3.6, -3.6, 3.85), (math.radians(60.0), 0.0, math.radians(45.0))),
    ]
    paths = []
    for label, loc, rot in views:
        cam.location = loc
        cam.rotation_euler = rot
        p = os.path.join(folder, f"{prefix}_{label}.png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        paths.append(p)

    # Limpa camera/mundo temporarios para nao poluir exportacao
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cam_data)
    bpy.data.worlds.remove(w)

    # Monta tira horizontal 4 vistas (frente, lado, costas, isometrica)
    try:
        from PIL import Image
        imgs = [Image.open(p) for p in paths]
        strip = Image.new("RGBA", (sum(i.width for i in imgs), imgs[0].height))
        xoff = 0
        for im in imgs:
            strip.paste(im, (xoff, 0))
            xoff += im.width
        strip_path = os.path.join(folder, f"{prefix}_sheet.png")
        strip.save(strip_path)
        print("PREVIEW_SHEET", strip_path)
    except Exception:
        pass


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    preview = None
    checker = None
    names = []
    i = 0
    while i < len(argv):
        if argv[i] == "--preview":
            preview = argv[i + 1]
            i += 2
        elif argv[i] == "--checker":
            checker = argv[i + 1]
            i += 2
        else:
            names.append(argv[i])
            i += 1
    for key in names or ["roderick"]:
        build_character(key, CHARS[key], preview_dir=preview, checker_dir=checker)


if __name__ == "__main__":
    main()

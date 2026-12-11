# Remodela roderick_3d.glb com formas organicas fieis a roderick_front.png / roderick_back.png / roderick_action.png
# Uso: /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/build_roderick_v3.py
import math
import os
import bmesh
import bpy
import numpy as np
from mathutils import Vector

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "assets", "models"))
os.makedirs(OUT, exist_ok=True)


def reset_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    for col in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
        for block in list(col):
            col.remove(block)


def make_face_texture():
    # Textura de rosto pixel art 64x64 mapeada na frente da cabeca
    w, h = 64, 64
    skin = np.array([0.82, 0.62, 0.48], dtype=np.float32)
    shade = np.array([0.66, 0.46, 0.35], dtype=np.float32)
    brow = np.array([0.16, 0.10, 0.07], dtype=np.float32)
    eye_w = np.array([0.92, 0.90, 0.88], dtype=np.float32)
    iris = np.array([0.14, 0.10, 0.08], dtype=np.float32)
    mouth = np.array([0.52, 0.32, 0.25], dtype=np.float32)
    stubble = np.array([0.58, 0.44, 0.36], dtype=np.float32)

    img = np.ones((h, w, 3), dtype=np.float32) * skin[None, None, :]
    # Sombra suave nas laterais e queixo
    for y in range(h):
        for x in range(w):
            dx = abs(x - 31.5) / 32.0
            if dx > 0.55:
                img[y, x] = img[y, x] * 0.88 + shade * 0.12
            if y > 44 and abs(x - 31.5) < 12:
                img[y, x] = img[y, x] * 0.65 + stubble * 0.35
    # Sobrancelhas marcadas
    img[22:25, 20:28] = brow
    img[22:25, 36:44] = brow
    # Olhos expressivos (branco + iris escura)
    img[26:30, 21:27] = eye_w
    img[26:30, 37:43] = eye_w
    img[26:30, 23:26] = iris
    img[26:30, 38:41] = iris
    img[25:26, 21:27] = brow
    img[25:26, 37:43] = brow
    # Nariz (sombra discreta)
    img[31:38, 31:33] = shade
    img[37:39, 29:35] = shade
    # Boca seria
    img[42:44, 27:37] = mouth

    rgba = np.dstack([np.clip(img, 0.0, 1.0), np.ones((h, w), dtype=np.float32)])
    im = bpy.data.images.new("rod_face_tex", w, h)
    im.pixels.foreach_set(rgba[::-1].ravel())
    im.pack()
    return im


def make_fabric_tex(name, rgb, seed, grain=0.05):
    rng = np.random.default_rng(seed)
    n = 64
    img = np.ones((n, n, 3), dtype=np.float32) * np.array(rgb, dtype=np.float32)[None, None, :]
    img += rng.uniform(-grain, grain, (n, n, 1)).astype(np.float32)
    rgba = np.dstack([np.clip(img, 0.0, 1.0), np.ones((n, n), dtype=np.float32)])
    im = bpy.data.images.new(name, n, n)
    im.pixels.foreach_set(rgba[::-1].ravel())
    im.pack()
    return im


def make_mat(name, color, rough=0.84, metal=0.0, emit=0.0, tex=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit
    if tex is not None:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = tex
        t.interpolation = "Closest"
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def smooth_mesh(ob, subsurf=1):
    if subsurf > 0:
        mod = ob.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = subsurf
        mod.render_levels = subsurf
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.modifier_apply(modifier="Subsurf")
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))


def make_loft(name, rings, mat, segs=14, parent=None, cap=True, subsurf=1):
    # rings: lista de (cx, cy, cz, rx, ry) construindo tubo organico fechado
    bm = bmesh.new()
    ring_verts = []
    for cx, cy, cz, rx, ry in rings:
        rv = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            v = bm.verts.new((cx + math.cos(ang) * rx, cy + math.sin(ang) * ry, cz))
            rv.append(v)
        ring_verts.append(rv)
    for r in range(len(ring_verts) - 1):
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((ring_verts[r][i], ring_verts[r][j], ring_verts[r + 1][j], ring_verts[r + 1][i]))
    if cap:
        bm.faces.new(list(reversed(ring_verts[0])))
        bm.faces.new(ring_verts[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    if parent is not None:
        ob.parent = parent
    smooth_mesh(ob, subsurf=subsurf)
    return ob


def add_sphere(name, loc, scale, mat, rot=(0.0, 0.0, 0.0), parent=None, segs=14, rings=10):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=1.0, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    ob.data.materials.append(mat)
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    if parent is not None:
        ob.parent = parent
    return ob


def add_round_box(name, loc, size, mat, rot=(0.0, 0.0, 0.0), parent=None, bevel=0.03):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = size
    bpy.ops.object.transform_apply(scale=True)
    mod = ob.modifiers.new("Bevel", "BEVEL")
    mod.width = bevel
    mod.segments = 2
    bpy.ops.object.modifier_apply(modifier="Bevel")
    ob.data.materials.append(mat)
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    if parent is not None:
        ob.parent = parent
    return ob


def add_cyl(name, loc, radius, depth, mat, rot=(0.0, 0.0, 0.0), verts=12, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    ob.data.materials.append(mat)
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    if parent is not None:
        ob.parent = parent
    return ob


def map_front_face_uv(ob):
    # Mapeia UV planar frontal (+Y) na cabeca para encaixar olhos/sobrancelhas/boca certinhos
    mesh = ob.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv_layer = mesh.uv_layers.active.data
    xs = [v.co.x for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    min_x, max_x = min(xs), max(xs)
    min_z, max_z = min(zs), max(zs)
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            v = mesh.vertices[mesh.loops[li].vertex_index].co
            if v.y > 0.0:
                u = (v.x - min_x) / max(1e-5, max_x - min_x)
                w = (v.z - min_z) / max(1e-5, max_z - min_z)
                uv_layer[li].uv = (u, w)
            else:
                uv_layer[li].uv = (0.05, 0.05)


def make_empty(name, loc):
    em = bpy.data.objects.new(name, None)
    em.location = loc
    bpy.context.collection.objects.link(em)
    return em


def build_roderick():
    reset_scene()
    # Frente em +Y no Blender -> -Z no Godot (alinhado com player_3d.gd)
    m_jacket = make_mat("jacket", (0.17, 0.21, 0.25), 0.82, 0.0, 0.0, make_fabric_tex("j_tex", (0.17, 0.21, 0.25), 11, 0.03))
    m_shirt = make_mat("shirt", (0.10, 0.11, 0.13), 0.88)
    m_pants = make_mat("pants", (0.14, 0.16, 0.19), 0.88, 0.0, 0.0, make_fabric_tex("p_tex", (0.14, 0.16, 0.19), 12, 0.03))
    m_knee = make_mat("kneepad", (0.20, 0.22, 0.24), 0.78)
    m_boots = make_mat("boots", (0.20, 0.15, 0.11), 0.72)
    m_sole = make_mat("boot_sole", (0.07, 0.06, 0.06), 0.90)
    m_skin = make_mat("skin", (0.82, 0.62, 0.48), 0.78)
    m_face = make_mat("face", (1.0, 1.0, 1.0), 0.78, 0.0, 0.0, make_face_texture())
    m_hair = make_mat("hair", (0.24, 0.15, 0.10), 0.84, 0.0, 0.0, make_fabric_tex("h_tex", (0.24, 0.15, 0.10), 13, 0.04))
    m_pack = make_mat("backpack", (0.42, 0.34, 0.24), 0.86, 0.0, 0.0, make_fabric_tex("bp_tex", (0.42, 0.34, 0.24), 14, 0.04))
    m_strap = make_mat("strap", (0.22, 0.17, 0.12), 0.82)
    m_zip = make_mat("zipper", (0.58, 0.56, 0.50), 0.40, 0.65)
    m_scanner_case = make_mat("scanner_case", (0.14, 0.18, 0.21), 0.50, 0.45)
    m_scanner_glow = make_mat("scanner_glow", (0.28, 0.92, 1.0), 0.20, 0.0, 1.3)
    m_crowbar = make_mat("crowbar", (0.34, 0.21, 0.15), 0.62, 0.55)
    m_flash = make_mat("flashlight", (0.11, 0.12, 0.14), 0.45, 0.55)
    m_lens = make_mat("flash_lens", (0.88, 0.96, 1.0), 0.2, 0.0, 1.0)

    # 1) TORSO ORGANICO (cintura -> peito -> ombros)
    torso = make_empty("Torso", (0.0, 0.0, 0.84))
    make_loft("jaqueta_torso", [
        (0.0, 0.0, -0.02, 0.185, 0.115),
        (0.0, 0.0, 0.12, 0.195, 0.120),
        (0.0, 0.0, 0.30, 0.215, 0.130),
        (0.0, 0.0, 0.46, 0.235, 0.132),
        (0.0, 0.0, 0.52, 0.185, 0.110),
    ], m_jacket, segs=14, parent=torso, subsurf=1)
    # Camisa preta aparecendo na abertura da jaqueta + ziperes claros nas bordas
    add_round_box("camisa_abertura", (0.0, 0.105, 0.26), (0.12, 0.055, 0.46), m_shirt, parent=torso, bevel=0.015)
    for sx in (-0.062, 0.062):
        add_round_box(f"ziper_{sx}", (sx, 0.125, 0.25), (0.014, 0.02, 0.45), m_zip, parent=torso, bevel=0.004)
    # Gola aberta da jaqueta
    make_loft("gola", [
        (0.0, -0.01, 0.49, 0.11, 0.10),
        (0.0, -0.015, 0.56, 0.12, 0.105),
    ], m_jacket, segs=12, parent=torso, cap=False, subsurf=1)
    # Quadril + cinto + fivela
    make_loft("quadril", [
        (0.0, 0.0, -0.14, 0.175, 0.115),
        (0.0, 0.0, -0.02, 0.185, 0.118),
    ], m_pants, segs=14, parent=torso, subsurf=1)
    add_round_box("fivela", (0.0, 0.122, 0.0), (0.06, 0.025, 0.045), m_zip, parent=torso, bevel=0.006)

    # 2) MOCHILA ARREDONDADA CAQUI (fiel a roderick_back.png)
    add_round_box("mochila_corpo", (0.0, -0.19, 0.26), (0.31, 0.16, 0.39), m_pack, parent=torso, bevel=0.055)
    add_round_box("mochila_tampa", (0.0, -0.195, 0.42), (0.32, 0.17, 0.12), m_pack, rot=(-0.18, 0.0, 0.0), parent=torso, bevel=0.045)
    add_round_box("mochila_bolso_frente", (0.0, -0.27, 0.15), (0.23, 0.075, 0.16), m_pack, parent=torso, bevel=0.025)
    for sx in (-0.165, 0.165):
        add_round_box(f"mochila_bolso_lat_{sx}", (sx, -0.19, 0.16), (0.06, 0.11, 0.16), m_pack, parent=torso, bevel=0.02)
    for sx in (-0.07, 0.07):
        add_round_box(f"mochila_tira_{sx}", (sx, -0.275, 0.30), (0.032, 0.02, 0.22), m_strap, parent=torso, bevel=0.005)
    for sx in (-0.135, 0.135):
        add_round_box(f"alca_ombro_{sx}", (sx, 0.01, 0.30), (0.052, 0.27, 0.38), m_strap, parent=torso, bevel=0.018)

    # 3) CABECA ORGANICA + ROSTO PINTADO + CABELO MEDIO REPARTIDO AO MEIO
    head = make_empty("Head", (0.0, 0.0, 1.38))
    add_cyl("pescoco", (0.0, 0.0, 0.04), 0.058, 0.11, m_skin, verts=12, parent=head)
    cranio = add_sphere("cabeca", (0.0, 0.01, 0.195), (0.125, 0.135, 0.155), m_face, parent=head, segs=18, rings=14)
    map_front_face_uv(cranio)
    # Orelhas
    for sx in (-0.122, 0.122):
        add_sphere(f"orelha_{sx}", (sx, 0.0, 0.19), (0.022, 0.030, 0.042), m_skin, parent=head, segs=10, rings=8)
    # Cabelo castanho repartido ao meio caindo nas laterais e na nuca
    add_sphere("cabelo_topo_e", (-0.055, -0.01, 0.285), (0.095, 0.135, 0.088), m_hair, rot=(0.08, 0.18, 0.0), parent=head)
    add_sphere("cabelo_topo_d", (0.055, -0.01, 0.285), (0.095, 0.135, 0.088), m_hair, rot=(0.08, -0.18, 0.0), parent=head)
    add_sphere("cabelo_nuca", (0.0, -0.085, 0.19), (0.135, 0.085, 0.145), m_hair, parent=head)
    add_sphere("cabelo_nuca_base", (0.0, -0.095, 0.09), (0.120, 0.065, 0.065), m_hair, parent=head)
    for sx in (-1.0, 1.0):
        add_sphere(f"cabelo_lat_{sx}", (sx * 0.115, -0.03, 0.21), (0.048, 0.095, 0.105), m_hair, rot=(0.15, sx * 0.12, 0.0), parent=head)
        add_sphere(f"franja_{sx}", (sx * 0.085, 0.095, 0.265), (0.062, 0.055, 0.048), m_hair, rot=(0.25, -sx * 0.25, 0.0), parent=head)

    # 4) PERNAS ANATOMICAS (coxa -> joelho com joelheira -> canela -> bota arredondada)
    for side, name in ((-1.0, "LeftLeg"), (1.0, "RightLeg")):
        leg = make_empty(name, (side * 0.105, 0.0, 0.78))
        make_loft(f"perna_{name}", [
            (0.0, 0.0, -0.64, 0.064, 0.072),
            (0.0, 0.0, -0.40, 0.076, 0.082),
            (0.0, 0.0, -0.22, 0.084, 0.090),
            (0.0, 0.0, 0.0, 0.095, 0.098),
        ], m_pants, segs=12, parent=leg, subsurf=1)
        # Joelheira e bolso cargo lateral
        add_sphere(f"joelheira_{name}", (0.0, 0.078, -0.34), (0.052, 0.028, 0.062), m_knee, parent=leg, segs=10, rings=8)
        add_round_box(f"bolso_cargo_{name}", (side * 0.088, 0.0, -0.22), (0.032, 0.09, 0.12), m_pants, parent=leg, bevel=0.01)
        # Bota arredondada com cano e bico
        make_loft(f"cano_bota_{name}", [
            (0.0, 0.0, -0.74, 0.068, 0.075),
            (0.0, 0.0, -0.60, 0.072, 0.078),
        ], m_boots, segs=12, parent=leg, subsurf=1)
        add_sphere(f"pe_bota_{name}", (0.0, 0.055, -0.735), (0.070, 0.115, 0.052), m_boots, parent=leg, segs=12, rings=8)
        add_round_box(f"sola_{name}", (0.0, 0.035, -0.772), (0.13, 0.22, 0.032), m_sole, parent=leg, bevel=0.012)

    # 5) BRACO ESQUERDO (pivô no ombro) segurando lanterna
    left_arm = make_empty("LeftArm", (-0.255, 0.0, 1.28))
    add_sphere("ombro_e", (0.0, 0.0, 0.0), (0.078, 0.078, 0.078), m_jacket, parent=left_arm)
    make_loft("manga_e", [
        (0.0, 0.14, -0.40, 0.052, 0.052),
        (0.0, 0.07, -0.22, 0.064, 0.064),
        (0.0, 0.0, 0.0, 0.072, 0.072),
    ], m_jacket, segs=12, parent=left_arm, subsurf=1)
    add_sphere("mao_e", (0.0, 0.16, -0.44), (0.046, 0.052, 0.048), m_skin, parent=left_arm)
    add_cyl("lanterna_corpo", (0.0, 0.22, -0.44), 0.026, 0.18, m_flash, rot=(math.pi / 2.0, 0.0, 0.0), parent=left_arm)
    add_cyl("lanterna_lente", (0.0, 0.315, -0.44), 0.033, 0.025, m_lens, rot=(math.pi / 2.0, 0.0, 0.0), parent=left_arm)

    # 6) BRACO DIREITO (pivô no ombro) com SCANNER AZUL-CIANO no antebraco + PE-DE-CABRA na mao
    right_arm = make_empty("RightArm", (0.255, 0.0, 1.28))
    add_sphere("ombro_d", (0.0, 0.0, 0.0), (0.078, 0.078, 0.078), m_jacket, parent=right_arm)
    make_loft("manga_d", [
        (0.0, 0.05, -0.44, 0.054, 0.054),
        (0.0, 0.02, -0.23, 0.064, 0.064),
        (0.0, 0.0, 0.0, 0.072, 0.072),
    ], m_jacket, segs=12, parent=right_arm, subsurf=1)
    # Scanner de pulso ciano brilhante (marca registrada do Roderick!)
    add_round_box("scanner_base", (0.048, 0.042, -0.34), (0.042, 0.088, 0.115), m_scanner_case, parent=right_arm, bevel=0.012)
    add_round_box("scanner_tela", (0.068, 0.042, -0.34), (0.012, 0.064, 0.082), m_scanner_glow, parent=right_arm, bevel=0.004)
    add_sphere("mao_d", (0.0, 0.06, -0.48), (0.046, 0.052, 0.048), m_skin, parent=right_arm)
    # Pe-de-cabra enferrujado com gancho curvo
    add_cyl("pedecabra_haste", (0.0, 0.22, -0.50), 0.016, 0.58, m_crowbar, rot=(math.pi / 2.0 - 0.18, 0.0, 0.0), verts=10, parent=right_arm)
    add_round_box("pedecabra_gancho", (0.0, 0.50, -0.46), (0.026, 0.08, 0.075), m_crowbar, rot=(0.55, 0.0, 0.0), parent=right_arm, bevel=0.008)

    # Export GLB
    bpy.ops.object.select_all(action="DESELECT")
    for ob in bpy.context.scene.objects:
        ob.select_set(True)
    path = os.path.join(OUT, "roderick_3d.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True)
    print("EXPORTED:", path)


if __name__ == "__main__":
    build_roderick()

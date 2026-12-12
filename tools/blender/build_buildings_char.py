import bpy
import math
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(ROOT, "assets", "models")
os.makedirs(OUT_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, color, roughness=0.85, metallic=0.0, alpha=1.0, emission=None):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        mat.blend_method = "BLEND"
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = (emission[0], emission[1], emission[2], 1.0)
        bsdf.inputs["Emission Strength"].default_value = 1.4
    return mat


def add_box(name, size, loc, mat, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(scale=True)
    obj.data.materials.append(mat)
    return obj


def add_cyl(name, radius, depth, loc, mat, rot=(0.0, 0.0, 0.0), verts=10):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    return obj


def add_sphere(name, radius, loc, mat, scale=(1.0, 1.0, 1.0), sub=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=radius, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    obj.data.materials.append(mat)
    return obj


def export_all(filename):
    if filename in ("building_farmacia.glb", "building_mercado.glb"):
        sys.path.insert(0, os.path.dirname(__file__))
        from build_hollow_buildings import process_loaded_scene
        kind = "farmacia" if filename == "building_farmacia.glb" else "mercado"
        process_loaded_scene(kind, export=False, render=False)
    bpy.ops.object.select_all(action="SELECT")
    path = os.path.join(OUT_DIR, filename)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
    )
    print("Exported:", path)


def build_farmacia():
    clear_scene()
    m_wall = make_mat("ph_wall", (0.52, 0.56, 0.54), 0.90)
    m_base = make_mat("ph_base", (0.16, 0.30, 0.25), 0.88)
    m_dark = make_mat("ph_dark", (0.04, 0.05, 0.06), 0.95)
    m_zinc = make_mat("ph_zinc", (0.34, 0.36, 0.38), 0.60, 0.35)
    m_awning = make_mat("ph_awning", (0.16, 0.38, 0.28), 0.82)
    m_shutter = make_mat("ph_shutter", (0.38, 0.40, 0.42), 0.55, 0.4)
    m_sign_bg = make_mat("ph_sign_bg", (0.72, 0.75, 0.70), 0.80)
    m_frame = make_mat("ph_frame", (0.20, 0.22, 0.22), 0.75, 0.25)
    m_green = make_mat("ph_green", (0.15, 0.52, 0.30), 0.75)
    m_red = make_mat("ph_red", (0.68, 0.16, 0.16), 0.75)
    m_glass = make_mat("ph_glass", (0.22, 0.32, 0.36), 0.15, 0.2, 0.55)

    # Corpo principal (frente em -Y no Blender = +Z no Godot)
    add_box("body", (8.0, 5.8, 3.9), (0.0, 0.0, 1.95), m_wall)
    add_box("wainscot", (8.08, 5.88, 1.05), (0.0, 0.0, 0.525), m_base)

    # Platibanda + telhado ondulado de zinco
    add_box("parapet_l", (0.28, 6.1, 0.65), (-3.92, 0.0, 4.18), m_wall)
    add_box("parapet_r", (0.28, 6.1, 0.65), (3.92, 0.0, 4.18), m_wall)
    add_box("parapet_b", (8.1, 0.28, 0.65), (0.0, 2.92, 4.18), m_wall)
    add_box("parapet_f", (8.1, 0.28, 0.85), (0.0, -2.92, 4.25), m_wall)
    for i in range(15):
        rx = -3.5 + i * 0.5
        add_box(f"rib_{i}", (0.36, 5.6, 0.12), (rx, 0.0, 3.96), m_zinc, (0.04, 0.0, 0.0))

    # Recuo escuro da vitrine e porta de aco meio aberta
    add_box("interior_void", (5.4, 0.6, 2.3), (0.0, -2.65, 1.18), m_dark)
    add_box("shutter_top", (2.6, 0.14, 1.05), (1.3, -2.88, 1.80), m_shutter)
    for r in range(5):
        add_box(f"sh_rib_{r}", (2.64, 0.18, 0.05), (1.3, -2.90, 1.38 + r * 0.20), m_frame)
    add_box("window_frame", (2.5, 0.16, 2.15), (-1.45, -2.88, 1.15), m_frame)
    add_box("window_glass", (2.25, 0.08, 1.90), (-1.45, -2.86, 1.15), m_glass)

    # Toldo verde inclinado na frente
    add_box("awning", (5.8, 1.25, 0.14), (0.0, -3.45, 2.55), m_awning, (0.28, 0.0, 0.0))
    add_box("awning_lip", (5.8, 0.10, 0.24), (0.0, -4.02, 2.28), m_awning)

    # Placa da farmacia com cruz
    add_box("sign_frame", (5.6, 0.18, 0.88), (0.0, -3.02, 3.35), m_frame)
    add_box("sign_face", (5.4, 0.12, 0.72), (0.0, -3.08, 3.35), m_sign_bg)
    add_box("cross_v", (0.24, 0.14, 0.56), (-2.05, -3.12, 3.35), m_green)
    add_box("cross_h", (0.56, 0.14, 0.24), (-2.05, -3.12, 3.35), m_green)
    add_box("cross_dot", (0.20, 0.16, 0.20), (-2.05, -3.13, 3.35), m_red)
    for lx in range(6):
        add_box(f"let_{lx}", (0.42, 0.14, 0.36), (-1.2 + lx * 0.62, -3.12, 3.35), m_red)

    # Caixa de ar condicionado na lateral
    add_box("ac_unit", (0.55, 0.85, 0.55), (4.22, -1.2, 3.2), m_shutter)
    export_all("building_farmacia.glb")


def build_mercado():
    clear_scene()
    m_wall = make_mat("mk_wall", (0.58, 0.43, 0.40), 0.90)
    m_base = make_mat("mk_base", (0.44, 0.32, 0.25), 0.92)
    m_dark = make_mat("mk_dark", (0.03, 0.04, 0.05), 0.96)
    m_trim = make_mat("mk_trim", (0.28, 0.24, 0.24), 0.85)
    m_awning = make_mat("mk_awning", (0.24, 0.25, 0.28), 0.82)
    m_sign_bg = make_mat("mk_sign_bg", (0.76, 0.72, 0.62), 0.80)
    m_sign_txt = make_mat("mk_sign_txt", (0.14, 0.15, 0.18), 0.85)
    m_glass = make_mat("mk_glass", (0.24, 0.34, 0.38), 0.12, 0.25, 0.52)
    m_roof = make_mat("mk_roof", (0.30, 0.30, 0.32), 0.88)

    add_box("body", (9.0, 6.2, 4.5), (0.0, 0.0, 2.25), m_wall)
    add_box("base_band", (9.08, 6.28, 0.95), (0.0, 0.0, 0.475), m_base)
    add_box("cornice", (9.25, 6.4, 0.28), (0.0, 0.0, 4.55), m_trim)
    add_box("roof_slab", (8.7, 5.9, 0.20), (0.0, 0.0, 4.42), m_roof)

    # Interior escuro + vitrines laterais + porta de vidro aberta para fora (igual scene_04_cidade.png)
    add_box("interior_void", (6.8, 0.8, 2.5), (0.0, -2.75, 1.25), m_dark)
    add_box("win_l", (2.1, 0.10, 2.2), (-2.35, -3.05, 1.2), m_glass)
    add_box("win_r", (2.1, 0.10, 2.2), (2.35, -3.05, 1.2), m_glass)
    add_box("door_frame", (2.2, 0.16, 2.45), (0.0, -3.06, 1.25), m_trim)
    add_box("door_open", (0.95, 0.08, 2.25), (0.95, -3.55, 1.18), m_glass, (0.0, 0.0, -1.05))

    # Toldo escuro inclinado + nervuras
    add_box("awning", (7.2, 1.45, 0.14), (0.0, -3.72, 2.85), m_awning, (0.30, 0.0, 0.0))
    for i in range(6):
        add_box(f"aw_rib_{i}", (0.08, 1.48, 0.18), (-3.0 + i * 1.2, -3.72, 2.84), m_trim, (0.30, 0.0, 0.0))

    # Letreiro largo MINI MERCADO
    add_box("sign_frame", (6.8, 0.22, 0.95), (0.0, -3.14, 3.78), m_trim)
    add_box("sign_face", (6.5, 0.14, 0.76), (0.0, -3.20, 3.78), m_sign_bg)
    for lx in range(9):
        add_box(f"mk_let_{lx}", (0.42, 0.16, 0.42), (-2.6 + lx * 0.65, -3.23, 3.78), m_sign_txt)

    # Caixa d'agua / exaustor no teto
    add_cyl("tank", 0.55, 0.9, (2.6, 1.5, 4.95), m_trim, verts=10)
    export_all("building_mercado.glb")


def build_roderick():
    clear_scene()
    m_jacket = make_mat("rod_jacket", (0.15, 0.22, 0.28), 0.85)
    m_shirt = make_mat("rod_shirt", (0.58, 0.56, 0.48), 0.90)
    m_pants = make_mat("rod_pants", (0.12, 0.15, 0.20), 0.88)
    m_boots = make_mat("rod_boots", (0.16, 0.11, 0.09), 0.80)
    m_pack = make_mat("rod_pack", (0.32, 0.33, 0.21), 0.88)
    m_strap = make_mat("rod_strap", (0.20, 0.17, 0.12), 0.85)
    m_skin = make_mat("rod_skin", (0.76, 0.56, 0.44), 0.82)
    m_hair = make_mat("rod_hair", (0.16, 0.11, 0.08), 0.88)

    # Personagem olha para +Y no Blender (= -Z no Godot, frente padrao)
    # Botas e pernas
    add_box("boot_l", (0.15, 0.26, 0.14), (-0.12, 0.03, 0.07), m_boots)
    add_box("boot_r", (0.15, 0.26, 0.14), (0.12, 0.03, 0.07), m_boots)
    add_cyl("leg_l", 0.085, 0.66, (-0.12, 0.0, 0.45), m_pants, verts=8)
    add_cyl("leg_r", 0.085, 0.66, (0.12, 0.0, 0.45), m_pants, verts=8)

    # Quadril e torso (jaqueta + camisa na frente + gola)
    add_box("hips", (0.38, 0.24, 0.20), (0.0, 0.0, 0.82), m_pants)
    add_box("torso", (0.44, 0.26, 0.52), (0.0, 0.0, 1.15), m_jacket)
    add_box("shirt_front", (0.16, 0.06, 0.44), (0.0, 0.12, 1.16), m_shirt)
    add_cyl("collar", 0.15, 0.10, (0.0, 0.0, 1.42), m_jacket, verts=10)

    # Bracos + maos
    add_cyl("arm_l", 0.075, 0.50, (-0.28, 0.0, 1.12), m_jacket, (0.0, 0.12, 0.0), verts=8)
    add_cyl("arm_r", 0.075, 0.50, (0.28, 0.04, 1.12), m_jacket, (0.22, -0.12, 0.0), verts=8)
    add_sphere("hand_l", 0.065, (-0.31, 0.0, 0.84), m_skin, sub=1)
    add_sphere("hand_r", 0.065, (0.31, 0.10, 0.86), m_skin, sub=1)

    # Mochila tatica nas costas (-Y no Blender = +Z atras no Godot)
    add_box("pack_main", (0.34, 0.22, 0.44), (0.0, -0.22, 1.18), m_pack)
    add_box("pack_top", (0.32, 0.20, 0.12), (0.0, -0.22, 1.44), m_strap)
    add_box("pack_pouch", (0.24, 0.10, 0.18), (0.0, -0.34, 1.08), m_strap)
    add_box("strap_l", (0.06, 0.28, 0.46), (-0.14, 0.0, 1.18), m_strap)
    add_box("strap_r", (0.06, 0.28, 0.46), (0.14, 0.0, 1.18), m_strap)

    # Pescoco, cabeca e cabelo
    add_cyl("neck", 0.065, 0.12, (0.0, 0.0, 1.46), m_skin, verts=8)
    add_sphere("head", 0.145, (0.0, 0.01, 1.60), m_skin, (0.95, 1.0, 1.08), sub=2)
    add_sphere("hair_top", 0.155, (0.0, -0.02, 1.66), m_hair, (1.02, 1.05, 0.80), sub=2)
    add_box("hair_bangs", (0.22, 0.08, 0.08), (0.0, 0.11, 1.69), m_hair)

    export_all("roderick_3d.glb")


build_farmacia()
build_mercado()
build_roderick()

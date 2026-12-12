# Gera building_oficina.glb e roderick_3d.glb (v2 articulado) em assets/models/
# Uso: /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/blender/build_oficina_and_roderick.py
import math
import os
import bpy
import numpy as np
import sys

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "assets", "models"))
os.makedirs(OUT, exist_ok=True)


def reset_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    for block in list(bpy.data.meshes):
        bpy.data.meshes.remove(block)
    for block in list(bpy.data.materials):
        bpy.data.materials.remove(block)
    for block in list(bpy.data.images):
        bpy.data.images.remove(block)


def make_noise_tex(name, base_rgb, grime_rgb, seed, size=128, vertical_streaks=True):
    rng = np.random.default_rng(seed)
    n = size
    fine = rng.uniform(-0.08, 0.08, (n, n, 1))
    v = np.linspace(1.0, 0.0, n)[:, None, None]  # v=0 embaixo
    img = np.ones((n, n, 3)) * np.array(base_rgb)[None, None, :] + fine
    # Umidade/sujeira subindo da base
    damp = np.clip((0.32 - v) / 0.32, 0.0, 1.0) * 0.55
    img = img * (1.0 - damp) + np.array(grime_rgb)[None, None, :] * damp
    if vertical_streaks:
        cols = rng.uniform(0.0, 1.0, (1, n // 4, 1))
        cols = np.repeat(cols, 4, axis=1)
        streak = (cols > 0.72).astype(np.float32) * 0.22 * (v > 0.35)
        img = img * (1.0 - streak) + np.array(grime_rgb)[None, None, :] * streak
    rgba = np.dstack([np.clip(img, 0.0, 1.0), np.ones((n, n))]).astype(np.float32)
    im = bpy.data.images.new(name, n, n)
    im.pixels.foreach_set(rgba[::-1].ravel())
    im.pack()
    return im


def make_mat(name, color, rough=0.85, metal=0.0, emit=0.0, tex=None):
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


def add_box(name, loc, size, mat, rot=(0.0, 0.0, 0.0), parent=None, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0.0:
        mod = ob.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        bpy.ops.object.modifier_apply(modifier="Bevel")
    ob.data.materials.append(mat)
    if parent is not None:
        ob.parent = parent
    return ob


def add_cyl(name, loc, radius, depth, mat, rot=(0.0, 0.0, 0.0), verts=16, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    ob.data.materials.append(mat)
    if parent is not None:
        ob.parent = parent
    return ob


def cube_uv_all():
    for ob in bpy.context.scene.objects:
        if ob.type == "MESH":
            bpy.ops.object.select_all(action="DESELECT")
            bpy.context.view_layer.objects.active = ob
            ob.select_set(True)
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.cube_project(cube_size=2.0)
            bpy.ops.object.mode_set(mode="OBJECT")


def export_glb(filename):
    if filename == "building_oficina.glb":
        sys.path.insert(0, os.path.dirname(__file__))
        from build_hollow_buildings import process_loaded_scene
        process_loaded_scene("oficina", export=False, render=False)
    cube_uv_all()
    bpy.ops.object.select_all(action="DESELECT")
    for ob in bpy.context.scene.objects:
        ob.select_set(True)
    path = os.path.join(OUT, filename)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True)
    print("EXPORTED:", path)


def build_oficina():
    reset_scene()
    # Blender: X=largura (8.5), Y=profundidade (frente em -Y -> +Z no Godot), Z=altura (pivô em Z=0)
    tex_wall = make_noise_tex("oficina_wall_tex", (0.44, 0.30, 0.25), (0.16, 0.14, 0.12), 101)
    tex_plaster = make_noise_tex("oficina_plaster_tex", (0.46, 0.45, 0.41), (0.20, 0.19, 0.16), 102)
    tex_shutter = make_noise_tex("oficina_shutter_tex", (0.26, 0.31, 0.32), (0.34, 0.18, 0.10), 103)
    tex_zinc = make_noise_tex("oficina_zinc_tex", (0.32, 0.34, 0.36), (0.32, 0.20, 0.12), 104)

    m_brick = make_mat("brick_oficina", (0.44, 0.30, 0.25), 0.90, 0.0, 0.0, tex_wall)
    m_plaster = make_mat("plaster_oficina", (0.46, 0.45, 0.41), 0.88, 0.0, 0.0, tex_plaster)
    m_shutter = make_mat("shutter_metal", (0.26, 0.31, 0.32), 0.58, 0.35, 0.0, tex_shutter)
    m_zinc = make_mat("zinc_roof", (0.32, 0.34, 0.36), 0.52, 0.45, 0.0, tex_zinc)
    m_dark = make_mat("interior_dark", (0.04, 0.04, 0.05), 0.96)
    m_trim = make_mat("metal_trim", (0.14, 0.15, 0.16), 0.65, 0.35)
    m_tire = make_mat("tire_rubber", (0.06, 0.06, 0.07), 0.92)
    m_warm_lamp = make_mat("shop_lamp", (1.0, 0.78, 0.42), 0.3, 0.0, 1.2)
    m_glass = make_mat("dirty_glass", (0.12, 0.18, 0.20), 0.18, 0.25)

    # Corpo principal da oficina (parede traseira, laterais e topo) deixando vao frontal aberto
    add_box("parede_fundo", (0.0, 2.75, 2.3), (8.5, 0.5, 4.6), m_brick)
    add_box("parede_esq", (-4.0, 0.0, 2.3), (0.5, 6.0, 4.6), m_brick)
    add_box("parede_dir", (4.0, 0.0, 2.3), (0.5, 6.0, 4.6), m_brick)
    # Frente com pilares nas bordas e verga superior
    add_box("pilar_frente_esq", (-3.1, -2.85, 2.3), (2.3, 0.35, 4.6), m_plaster, bevel=0.03)
    add_box("pilar_frente_dir", (3.1, -2.85, 2.3), (2.3, 0.35, 4.6), m_plaster, bevel=0.03)
    add_box("faixa_superior", (0.0, -2.85, 3.85), (4.2, 0.38, 1.5), m_plaster, bevel=0.03)
    # Rodape escuro de oficina (graxa/umidade)
    add_box("rodape_esq", (-3.1, -3.02, 0.45), (2.32, 0.06, 0.9), m_trim)
    add_box("rodape_dir", (3.1, -3.02, 0.45), (2.32, 0.06, 0.9), m_trim)

    # Interior escuro recuado + luz interna no teto
    add_box("interior_fundo", (0.0, 0.6, 1.7), (4.2, 4.0, 3.4), m_dark)
    add_box("luminaria_interna", (0.0, -1.2, 3.05), (1.2, 0.25, 0.12), m_warm_lamp)

    # Portao de rolo metalico meio aberto (com ripas horizontais visiveis)
    add_box("caixa_rolo", (0.0, -3.02, 3.15), (4.1, 0.32, 0.36), m_trim, bevel=0.02)
    for i in range(6):
        z = 1.85 + i * 0.20
        add_box(f"ripa_portao_{i}", (0.0, -2.92, z), (3.95, 0.08, 0.17), m_shutter)

    # Marquise inclinada de zinco sobre a entrada
    add_box("marquise_topo", (0.0, -3.55, 3.35), (8.6, 1.35, 0.10), m_zinc, rot=(0.14, 0.0, 0.0))
    for mx in (-3.6, -1.2, 1.2, 3.6):
        add_box(f"mao_francesa_{mx}", (mx, -3.35, 3.10), (0.08, 0.95, 0.08), m_trim, rot=(-0.45, 0.0, 0.0))

    # Telhado de zinco ondulado com platibanda baixa
    add_box("laje_teto", (0.0, 0.0, 4.65), (8.7, 6.3, 0.25), m_trim)
    for rx in np.linspace(-3.9, 3.9, 14):
        add_box(f"telha_{rx:.2f}", (float(rx), 0.0, 4.86), (0.42, 6.2, 0.14), m_zinc, rot=(0.04, 0.0, 0.0))

    # Janela basculante gradeada na esquerda e porta lateral na direita
    add_box("moldura_janela", (-3.1, -3.04, 1.95), (1.35, 0.12, 1.05), m_trim)
    add_box("vidro_janela", (-3.1, -3.00, 1.95), (1.20, 0.06, 0.90), m_glass)
    for gx in (-3.45, -3.1, -2.75):
        add_box(f"grade_v_{gx}", (gx, -3.08, 1.95), (0.04, 0.04, 0.96), m_trim)
    add_box("porta_servico", (3.1, -3.02, 1.15), (0.95, 0.08, 2.2), m_shutter)

    # Pilha de 3 pneus velhos encostados na frente esquerda da oficina
    for i, (px, py, pz) in enumerate([(-2.45, -3.35, 0.13), (-2.42, -3.32, 0.39), (-2.48, -3.36, 0.65)]):
        add_cyl(f"pneu_pilha_{i}", (px, py, pz), 0.31, 0.24, m_tire, verts=14)
    add_cyl("pneu_encostado", (-1.85, -3.22, 0.31), 0.31, 0.22, m_tire, rot=(math.pi / 2.0 - 0.18, 0.0, 0.25), verts=14)

    export_glb("building_oficina.glb")


def build_roderick():
    reset_scene()
    # Pivô no chao (Z=0 no Blender -> Y=0 no Godot), frente voltada para -Y no Blender -> +Z?
    # Em player_3d.gd: target_yaw = atan2(-dir.x, -dir.z), entao frente do personagem e -Z no Godot (= +Y no Blender)!
    tex_jacket = make_noise_tex("rod_jacket_tex", (0.16, 0.24, 0.31), (0.08, 0.11, 0.14), 201, 64, False)
    tex_pants = make_noise_tex("rod_pants_tex", (0.14, 0.15, 0.18), (0.07, 0.07, 0.08), 202, 64, False)
    tex_pack = make_noise_tex("rod_pack_tex", (0.38, 0.35, 0.24), (0.18, 0.16, 0.11), 203, 64, False)

    m_jacket = make_mat("jacket", (0.16, 0.24, 0.31), 0.85, 0.0, 0.0, tex_jacket)
    m_shirt = make_mat("shirt", (0.28, 0.24, 0.22), 0.90)
    m_pants = make_mat("pants", (0.14, 0.15, 0.18), 0.92, 0.0, 0.0, tex_pants)
    m_boots = make_mat("boots", (0.08, 0.07, 0.07), 0.78)
    m_skin = make_mat("skin", (0.76, 0.56, 0.44), 0.82)
    m_hair = make_mat("hair", (0.20, 0.13, 0.09), 0.90)
    m_pack = make_mat("backpack", (0.38, 0.35, 0.24), 0.88, 0.0, 0.0, tex_pack)
    m_strap = make_mat("strap", (0.12, 0.11, 0.10), 0.85)
    m_metal = make_mat("crowbar_metal", (0.34, 0.36, 0.40), 0.42, 0.75)
    m_crow_tip = make_mat("crowbar_red", (0.48, 0.14, 0.12), 0.55, 0.4)
    m_flash = make_mat("flashlight_body", (0.10, 0.10, 0.12), 0.5, 0.5)
    m_lens = make_mat("flashlight_lens", (1.0, 0.94, 0.76), 0.2, 0.0, 1.4)

    def make_empty(name, loc):
        em = bpy.data.objects.new(name, None)
        em.location = loc
        bpy.context.collection.objects.link(em)
        return em

    # Torso + gola + cintura + mochila (costas em -Y, frente em +Y)
    torso = make_empty("Torso", (0.0, 0.0, 0.88))
    add_box("peito", (0.0, 0.0, 0.22), (0.42, 0.24, 0.48), m_jacket, parent=torso, bevel=0.03)
    add_box("camisa_frente", (0.0, 0.115, 0.22), (0.14, 0.03, 0.42), m_shirt, parent=torso)
    add_box("quadril", (0.0, 0.0, -0.05), (0.38, 0.22, 0.14), m_pants, parent=torso, bevel=0.02)
    add_box("cinto", (0.0, 0.0, 0.01), (0.40, 0.23, 0.05), m_boots, parent=torso)

    # Mochila de sobrevivencia detalhada nas costas (-Y)
    add_box("mochila_corpo", (0.0, -0.19, 0.24), (0.32, 0.17, 0.40), m_pack, parent=torso, bevel=0.03)
    add_box("mochila_bolso", (0.0, -0.28, 0.14), (0.24, 0.07, 0.16), m_pack, parent=torso, bevel=0.02)
    add_box("mochila_rolo", (0.0, -0.19, 0.46), (0.30, 0.11, 0.10), m_strap, parent=torso, bevel=0.02)
    for sx in (-0.13, 0.13):
        add_box(f"alca_{sx}", (sx, 0.02, 0.26), (0.05, 0.27, 0.36), m_strap, parent=torso)

    # Cabeca + cabelo castanho + pescoco
    head = make_empty("Head", (0.0, 0.0, 1.38))
    add_cyl("pescoco", (0.0, 0.0, 0.03), 0.065, 0.10, m_skin, verts=10, parent=head)
    add_box("rosto", (0.0, 0.01, 0.17), (0.24, 0.24, 0.25), m_skin, parent=head, bevel=0.04)
    add_box("cabelo_topo", (0.0, -0.01, 0.28), (0.27, 0.27, 0.11), m_hair, parent=head, bevel=0.03)
    add_box("cabelo_tras", (0.0, -0.10, 0.19), (0.26, 0.10, 0.20), m_hair, parent=head, bevel=0.02)

    # Perna esquerda (pivô no quadril Z=0.82)
    left_leg = make_empty("LeftLeg", (-0.11, 0.0, 0.82))
    add_box("coxa_e", (0.0, 0.0, -0.34), (0.15, 0.17, 0.68), m_pants, parent=left_leg, bevel=0.02)
    add_box("bota_e", (0.0, 0.03, -0.74), (0.16, 0.24, 0.16), m_boots, parent=left_leg, bevel=0.02)

    # Perna direita (pivô no quadril Z=0.82)
    right_leg = make_empty("RightLeg", (0.11, 0.0, 0.82))
    add_box("coxa_d", (0.0, 0.0, -0.34), (0.15, 0.17, 0.68), m_pants, parent=right_leg, bevel=0.02)
    add_box("bota_d", (0.0, 0.03, -0.74), (0.16, 0.24, 0.16), m_boots, parent=right_leg, bevel=0.02)

    # Braco esquerdo (pivô no ombro Z=1.28) segurando pe-de-cabra
    left_arm = make_empty("LeftArm", (-0.28, 0.0, 1.28))
    add_box("manga_e", (0.0, 0.0, -0.22), (0.13, 0.14, 0.46), m_jacket, parent=left_arm, bevel=0.02)
    add_box("mao_e", (0.0, 0.02, -0.49), (0.09, 0.10, 0.10), m_skin, parent=left_arm, bevel=0.02)
    add_cyl("pe_de_cabra_haste", (0.0, 0.18, -0.52), 0.018, 0.56, m_metal, rot=(math.pi / 2.0 - 0.15, 0.0, 0.0), verts=8, parent=left_arm)
    add_box("pe_de_cabra_gancho", (0.0, 0.44, -0.47), (0.03, 0.09, 0.07), m_crow_tip, parent=left_arm)

    # Braco direito (pivô no ombro Z=1.28) segurando lanterna apontada para frente (+Y)
    right_arm = make_empty("RightArm", (0.28, 0.0, 1.28))
    add_box("manga_d", (0.0, 0.06, -0.18), (0.13, 0.14, 0.42), m_jacket, rot=(0.45, 0.0, 0.0), parent=right_arm, bevel=0.02)
    add_box("mao_d", (0.0, 0.18, -0.37), (0.09, 0.10, 0.10), m_skin, parent=right_arm, bevel=0.02)
    add_cyl("lanterna_corpo", (0.0, 0.25, -0.37), 0.03, 0.20, m_flash, rot=(math.pi / 2.0, 0.0, 0.0), verts=10, parent=right_arm)
    add_cyl("lanterna_lente", (0.0, 0.36, -0.37), 0.038, 0.03, m_lens, rot=(math.pi / 2.0, 0.0, 0.0), verts=10, parent=right_arm)

    export_glb("roderick_3d.glb")


if __name__ == "__main__":
    build_oficina()
    build_roderick()

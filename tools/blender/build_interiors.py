"""Gera quatro interiores recortaveis para CITY HELL."""
import math
import os

import bpy
import numpy as np
from mathutils import Vector


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(ROOT, "assets", "models")
PREVIEW_DIR = "/tmp/cityhell_interiors_preview"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(PREVIEW_DIR, exist_ok=True)


def reset():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for blocks in (bpy.data.materials, bpy.data.meshes, bpy.data.images, bpy.data.cameras, bpy.data.lights):
        for block in list(blocks):
            if block.users == 0:
                blocks.remove(block)


def cluster_image(name, base, shadow, highlight, seed, size=64):
    """Textura de clusters pixelados com manchas localizadas, sem ruido fotografico."""
    rng = np.random.default_rng(seed)
    arr = np.zeros((size, size, 4), dtype=np.float32)
    base = np.array(base, dtype=np.float32)
    shadow = np.array(shadow, dtype=np.float32)
    highlight = np.array(highlight, dtype=np.float32)
    for y in range(0, size, 4):
        for x in range(0, size, 4):
            v = rng.random()
            color = base
            if v < 0.12:
                color = shadow
            elif v > 0.91:
                color = highlight
            arr[y:y + 4, x:x + 4, :3] = color
    # Streaks verticais de chuva e uma faixa de contato escura perto do rodape.
    for x in range(5, size, 17):
        ln = int(rng.integers(8, 28))
        y = int(rng.integers(0, size - ln))
        arr[y:y + ln, x:x + 2, :3] = shadow
    arr[size - 8:, :, :3] = arr[size - 8:, :, :3] * 0.58 + shadow * 0.42
    arr[:, :, 3] = 1.0
    image = bpy.data.images.new(name, size, size, alpha=True)
    image.pixels.foreach_set(arr[::-1].ravel())
    image.pack()
    return image


def make_material(name, color, texture=None, metallic=0.0, roughness=0.82, emission=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission
    if texture is not None:
        image_node = nodes.new("ShaderNodeTexImage")
        image_node.image = texture
        image_node.interpolation = "Closest"
        links.new(image_node.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def box(name, loc, dims, mat, bevel=0.018, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dims
    if rot is not None:
        obj.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    if bevel > 0:
        mod = obj.modifiers.new("borda_gasta", "BEVEL")
        mod.width = min(bevel, min(dims) * 0.4)
        mod.segments = 2
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return obj


def cylinder(name, loc, radius, depth, mat, axis="Z", vertices=16, bevel=0.006):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    obj = bpy.context.object
    obj.name = name
    if axis == "Y":
        obj.rotation_euler.x = math.pi / 2.0
    elif axis == "X":
        obj.rotation_euler.y = math.pi / 2.0
    obj.data.materials.append(mat)
    if bevel > 0:
        mod = obj.modifiers.new("borda", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return obj


def rod(name, start, end, radius, mat, vertices=10):
    a, b = Vector(start), Vector(end)
    vec = b - a
    obj = cylinder(name, (a + b) * 0.5, radius, vec.length, mat, vertices=vertices, bevel=min(0.004, radius * 0.2))
    obj.rotation_euler = vec.to_track_quat("Z", "Y").to_euler()
    return obj


def label_bar(name, loc, width, mat, height=0.012):
    return box(name, loc, (width, 0.012, height), mat, 0.002)


def cube_uv():
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        bpy.ops.object.select_all(action="DESELECT")
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.cube_project(cube_size=2.0)
        bpy.ops.object.mode_set(mode="OBJECT")


def export_glb(name):
    cube_uv()
    bpy.ops.object.select_all(action="SELECT")
    path = os.path.join(OUT_DIR, name)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_apply=True)
    print("EXPORTED:", path)


def look_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def render_preview(name, width, depth):
    sc = bpy.context.scene
    ground = make_material("preview_piso", (0.13, 0.15, 0.19))
    box("preview_ground", (0.0, 0.0, -0.055), (width + 1.2, depth + 1.2, 0.10), ground, 0.0)
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.studio_light = "paint.sl"
    sc.display.shading.color_type = "MATERIAL"
    sc.display.shading.show_shadows = True
    sc.display.shading.show_cavity = True
    sc.render.resolution_x, sc.render.resolution_y = 900, 650
    sc.render.resolution_percentage = 100
    bpy.ops.object.camera_add(location=(width * 1.25, -depth * 1.75, 9.2))
    camera = bpy.context.object
    look_at(camera, (0.0, 0.0, 0.95))
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = max(width * 1.55, depth * 2.18)
    sc.camera = camera
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = os.path.join(PREVIEW_DIR, name.replace(".glb", "_preview.png"))
    bpy.ops.render.render(write_still=True)
    print("PREVIEW:", sc.render.filepath)


def make_material_set():
    tex = {
        "plaster": cluster_image("reboco_frio_pixel", (0.36, 0.39, 0.43), (0.17, 0.19, 0.23), (0.51, 0.52, 0.51), 231),
        "concrete": cluster_image("concreto_manchado_pixel", (0.31, 0.33, 0.35), (0.14, 0.16, 0.18), (0.43, 0.43, 0.41), 232),
        "wood": cluster_image("madeira_gasta_pixel", (0.30, 0.20, 0.14), (0.12, 0.10, 0.09), (0.44, 0.31, 0.21), 233),
        "metal": cluster_image("aco_pintado_pixel", (0.25, 0.29, 0.33), (0.10, 0.12, 0.16), (0.42, 0.43, 0.42), 234),
        "tile": cluster_image("piso_ceramico_pixel", (0.35, 0.37, 0.39), (0.20, 0.22, 0.25), (0.47, 0.48, 0.47), 235),
    }
    return {
        "plaster": make_material("reboco_fria", (0.36, 0.39, 0.43), tex["plaster"]),
        "concrete": make_material("concreto_gasto", (0.31, 0.33, 0.35), tex["concrete"]),
        "wood": make_material("madeira_marcada", (0.30, 0.20, 0.14), tex["wood"]),
        "metal": make_material("aco_pintado", (0.25, 0.29, 0.33), tex["metal"], 0.35, 0.72),
        "darkmetal": make_material("ferro_escuro", (0.075, 0.09, 0.12), tex["metal"], 0.58, 0.6),
        "tile": make_material("ceramica_umida", (0.35, 0.37, 0.39), tex["tile"], 0.0, 0.92),
        "glass": make_material("vidro_escuro", (0.08, 0.16, 0.19), None, 0.22, 0.23),
        "rubber": make_material("borracha", (0.065, 0.07, 0.085), None, 0.0, 0.95),
        "paper": make_material("papel_envelhecido", (0.62, 0.57, 0.43), None, 0.0, 0.9),
        "navy": make_material("azul_dp", (0.08, 0.14, 0.27), None, 0.12, 0.72),
        "green": make_material("verde_farmacia", (0.15, 0.38, 0.28), None, 0.0, 0.7),
        "red": make_material("vermelho_ferramentas", (0.55, 0.12, 0.10), None, 0.15, 0.62),
        "blue": make_material("azul_produtos", (0.14, 0.35, 0.58), None, 0.0, 0.82),
        "yellow": make_material("rotulo_mostarda", (0.70, 0.49, 0.16), None, 0.0, 0.84),
        "screen": make_material("fosforo_crt", (0.08, 0.26, 0.19), None, 0.0, 0.28, 0.22),
        "lamp": make_material("lampada_quente", (0.92, 0.67, 0.34), None, 0.0, 0.3, 0.38),
        "chrome": make_material("metal_claro_gasto", (0.43, 0.45, 0.44), None, 0.62, 0.52),
    }


def add_cabinet(name, center, width, height, depth, mats, shelves=3):
    x, y, z = center
    mat = mats["metal"]
    box(name + "_corpo", center, (width, depth, height), mat, 0.03)
    front = y - depth * 0.5 - 0.025
    box(name + "_porta", (x, front, z), (width - 0.08, 0.045, height - 0.08), mats["darkmetal"], 0.01)
    for zz in np.linspace(z - height * 0.34, z + height * 0.34, shelves):
        box(name + "_dobra", (x, front - 0.028, float(zz)), (width - 0.16, 0.025, 0.018), mats["chrome"], 0.004)
    for sx in (x - width * 0.29, x + width * 0.29):
        box(name + "_puxador", (sx, front - 0.045, z), (0.025, 0.035, 0.16), mats["chrome"], 0.008)


def add_crt(name, center, mats):
    x, y, z = center
    box(name + "_base", (x, y, z - 0.09), (0.46, 0.34, 0.12), mats["darkmetal"], 0.03)
    box(name + "_pescoço", (x, y + 0.02, z + 0.01), (0.16, 0.14, 0.12), mats["metal"], 0.02)
    box(name + "_gabinete", (x, y, z + 0.20), (0.52, 0.48, 0.38), mats["metal"], 0.07)
    box(name + "_bezel", (x, y - 0.248, z + 0.21), (0.39, 0.025, 0.27), mats["darkmetal"], 0.025)
    box(name + "_tela", (x, y - 0.266, z + 0.22), (0.32, 0.012, 0.20), mats["screen"], 0.02)
    for dx in (-0.06, 0.06):
        cylinder(name + "_botao", (x + 0.20, y - 0.265, z + 0.16 + dx), 0.018, 0.014, mats["chrome"], axis="Y", vertices=10)
    box(name + "_teclado", (x + 0.03, y - 0.30, z - 0.015), (0.32, 0.19, 0.045), mats["darkmetal"], 0.015, (math.radians(-8), 0, 0))
    for i in range(8):
        box(name + "_tecla", (x - 0.09 + (i % 4) * 0.065, y - 0.345 + (i // 4) * 0.055, z + 0.01), (0.035, 0.024, 0.008), mats["paper"], 0.002)


def add_shelf_run(name, x, y_center, length, height, mats, product_kind="box", sparse=False):
    # Gondola axial no eixo Y, com prateleiras acessiveis pelos dois lados.
    width = 0.62
    for dx in (-width * 0.5 + 0.035, width * 0.5 - 0.035):
        box(name + "_montante", (x + dx, y_center, height * 0.5), (0.06, length, height), mats["metal"], 0.018)
    for level in range(4):
        z = 0.20 + level * (height - 0.3) / 3.0
        box(name + "_prateleira", (x, y_center, z), (width, length, 0.055), mats["chrome"], 0.012)
        box(name + "_borda", (x, y_center - length * 0.5, z + 0.045), (width, 0.045, 0.10), mats["metal"], 0.008)
    # Caixas/frascos em intervalos, deixando lacunas visiveis de estoque saqueado.
    count = int(length / 0.36)
    palette = [mats["paper"], mats["blue"], mats["green"], mats["yellow"], mats["red"]]
    for level in range(3):
        z = 0.30 + level * (height - 0.45) / 3.0
        for i in range(count):
            if sparse and (i + level * 2) % 4 == 1:
                continue
            yy = y_center - length * 0.5 + 0.18 + i * (length - 0.35) / max(1, count - 1)
            mat = palette[(i + 2 * level) % len(palette)]
            if product_kind == "bottle" and (i + level) % 3 == 0:
                cylinder(name + "_frasco", (x, yy, z + 0.105), 0.07, 0.21, mats["green"] if i % 2 else mats["blue"], vertices=12, bevel=0.005)
                cylinder(name + "_tampa", (x, yy, z + 0.225), 0.036, 0.045, mats["paper"], vertices=10, bevel=0.003)
                box(name + "_rotulo", (x, yy - 0.071, z + 0.10), (0.075, 0.008, 0.065), mats["paper"], 0.002)
            else:
                pw = 0.24 if product_kind == "box" else 0.20
                box(name + "_produto", (x, yy, z + 0.095), (pw, 0.24, 0.19), mat, 0.009)
                label_bar(name + "_rotulo", (x, yy - 0.126, z + 0.10), pw * 0.62, mats["darkmetal"], 0.018)


def build_delegacia():
    reset()
    m = make_material_set()
    # Divisoria em L da sala de armas ao fundo esquerdo. Porta de 0.85 m e corredor central livres.
    box("divisoria_armas_fundo", (-2.75, 1.05, 1.35), (3.1, 0.16, 2.7), m["plaster"], 0.02)
    box("divisoria_armas_lateral", (-4.42, 2.05, 1.35), (0.16, 2.1, 2.7), m["plaster"], 0.02)
    box("batente_armas", (-1.16, 1.05, 1.05), (0.08, 0.16, 2.1), m["darkmetal"])
    # Recepcao esquerda frontal, separada por grade baixa e sem invadir a abertura da porta.
    for x in (-3.7, -1.45):
        box("pe_balcao_recepcao", (x, -0.65, 0.48), (0.12, 0.12, 0.92), m["wood"], 0.025)
    box("balcao_recepcao", (-2.58, -0.65, 0.98), (2.45, 0.78, 0.18), m["wood"], 0.035)
    box("painel_balcao", (-2.58, -0.28, 0.65), (2.34, 0.08, 0.58), m["navy"], 0.015)
    box("grade_balcao_base", (-2.58, -0.13, 1.32), (2.3, 0.07, 0.07), m["darkmetal"])
    for x in np.linspace(-3.68, -1.48, 10):
        rod("grade_recepcao", (float(x), -0.13, 1.32), (float(x), -0.13, 1.88), 0.018, m["darkmetal"], 8)
    box("grade_balcao_top", (-2.58, -0.13, 1.88), (2.3, 0.07, 0.07), m["darkmetal"])
    add_crt("terminal_recepcao", (-2.35, -0.55, 1.18), m)
    # Gaveteiro e arquivo de fichas junto a parede esquerda.
    add_cabinet("arquivo_recepcao", (-4.05, 0.15, 1.12), 0.58, 2.20, 0.65, m, shelves=5)
    box("mesa_registro", (-1.55, -1.55, 0.76), (1.25, 0.62, 0.09), m["wood"], 0.022)
    for x in (-2.05, -1.05):
        for y in (-1.78, -1.32):
            box("perna_mesa", (x, y, 0.36), (0.055, 0.055, 0.72), m["darkmetal"], 0.01)
    for i in range(3):
        box("pasta_arquivo", (-1.84 + i * 0.27, -1.52, 0.85), (0.20, 0.23, 0.12), m["paper"], 0.01)

    # Arsenal realista: armario, rack de parede e longa espingarda/carabi​na com miras e coronhas.
    add_cabinet("armario_aco_armas", (-4.0, 2.35, 1.12), 0.72, 2.22, 0.72, m, shelves=4)
    box("rack_armas", (-2.85, 3.0, 1.95), (1.95, 0.10, 1.36), m["darkmetal"], 0.018)
    for x in (-3.55, -2.85, -2.15):
        rod("apoio_rack", (x, 2.88, 1.35), (x, 2.88, 2.55), 0.025, m["chrome"], 8)
    for z, stock_mat in ((2.12, m["wood"]), (1.58, m["navy"])):
        # Eixo comprido de cada arma paralelo a X, com coronha, guarda-mato e alca.
        box("cano_arma", (-2.75, 2.79, z), (1.30, 0.055, 0.055), m["darkmetal"], 0.014)
        box("coronha_arma", (-3.53, 2.79, z), (0.34, 0.09, 0.12), stock_mat, 0.025)
        box("guarda_mao", (-3.05, 2.79, z), (0.30, 0.09, 0.09), stock_mat, 0.018)
        rod("alca_arma", (-2.92, 2.79, z - 0.02), (-2.82, 2.79, z - 0.19), 0.024, m["darkmetal"], 8)
        rod("mira_arma", (-2.35, 2.79, z + 0.03), (-2.35, 2.79, z + 0.105), 0.016, m["chrome"], 8)
    # Cela em L no fundo direito, com gradil e porta articulada sugerida.
    box("parede_lateral_cela", (1.70, 2.18, 1.42), (0.16, 2.05, 2.84), m["plaster"], 0.02)
    for y in np.linspace(1.28, 3.04, 9):
        rod("barra_cela", (1.79, float(y), 0.12), (1.79, float(y), 2.63), 0.026, m["darkmetal"], 10)
    box("travessa_grade_cela_topo", (1.79, 2.18, 2.66), (0.10, 2.08, 0.07), m["darkmetal"])
    box("travessa_grade_cela_base", (1.79, 2.18, 0.13), (0.10, 2.08, 0.07), m["darkmetal"])
    box("porta_grade_cela", (1.80, 1.03, 1.28), (0.09, 0.28, 2.50), m["darkmetal"], 0.01)
    for z in np.linspace(0.15, 2.60, 8):
        rod("barra_porta_cela", (1.72, 0.91, float(z)), (1.72, 1.15, float(z)), 0.017, m["chrome"], 8)
    # Leito de concreto e cama/estrado de cela.
    box("banco_concreto_cela", (3.08, 2.45, 0.34), (1.85, 1.05, 0.58), m["concrete"], 0.055)
    box("colchon_cela", (3.08, 2.42, 0.68), (1.62, 0.72, 0.12), m["paper"], 0.035)
    box("travesseiro_cela", (3.08, 2.14, 0.78), (0.48, 0.28, 0.14), m["tile"], 0.035)
    # Mesa estreita de municao, ocupando a ala traseira sem bloquear a rota central.
    box("mesa_municao", (-2.7, 2.05, 0.76), (1.55, 0.72, 0.12), m["wood"], 0.025)
    for x in (-3.35, -2.05):
        for y in (1.77, 2.33):
            box("pe_mesa_municao", (x, y, 0.37), (0.055, 0.055, 0.74), m["darkmetal"])
    for i in range(4):
        box("caixa_municao", (-3.2 + i * 0.32, 2.02, 0.88), (0.24, 0.30, 0.22), m["green"], 0.012)

    export_glb("interior_delegacia.glb")
    render_preview("interior_delegacia.glb", 9.4, 6.4)


def build_farmacia():
    reset()
    m = make_material_set()
    # Balcao de atendimento no fundo, vitrine superior e armario controlado por tras.
    box("balcao_atendimento", (-0.45, 2.02, 0.58), (4.25, 0.70, 1.10), m["green"], 0.04)
    box("tampos_balcao", (-0.45, 1.99, 1.16), (4.38, 0.82, 0.10), m["chrome"], 0.025)
    box("vitrine_vidro_base", (-0.45, 1.66, 1.43), (4.04, 0.10, 0.46), m["glass"], 0.015)
    for x in (-2.43, 1.53):
        box("vitrine_montante", (x, 1.66, 1.68), (0.05, 0.08, 0.48), m["chrome"], 0.008)
    box("vitrine_vidro_tampo", (-0.45, 1.66, 1.91), (4.04, 0.08, 0.05), m["glass"], 0.008)
    for i in range(8):
        x = -2.13 + i * 0.48
        cylinder("frasco_na_vitrine", (x, 1.63, 1.63), 0.075, 0.23, m["blue"] if i % 2 == 0 else m["green"], vertices=12)
        cylinder("tampa_frasco_vitrine", (x, 1.63, 1.76), 0.038, 0.045, m["paper"], vertices=10)
    add_cabinet("armario_controlados", (-0.45, 2.90, 2.25), 4.65, 2.22, 0.48, m, shelves=4)
    for level in range(3):
        z = 1.62 + level * 0.52
        for i in range(9):
            x = -2.4 + i * 0.49
            if (i + level) % 5 == 2:
                continue
            box("caixa_farmaco_armario", (x, 2.59, z), (0.34, 0.26, 0.28), [m["paper"], m["blue"], m["green"], m["yellow"]][(i + level) % 4], 0.012)
            label_bar("rotulo_farmaco_armario", (x, 2.45, z), 0.20, m["darkmetal"], 0.026)
    # Duas gondolas centrais em linhas paralelas, alturas e prateleiras de varejo reais.
    add_shelf_run("gondola_farmacia_esquerda", -2.05, -0.15, 2.70, 1.63, m, "bottle")
    add_shelf_run("gondola_farmacia_central", 0.10, -0.15, 2.70, 1.63, m, "box")
    # Checkout pequeno, monitor e gaveteiro, deslocado do corredor de entrada em x=+1.3.
    box("caixa_registradora_farmacia", (-2.85, -1.78, 1.02), (0.48, 0.36, 0.30), m["darkmetal"], 0.035)
    box("visor_registradora_farmacia", (-2.85, -1.97, 1.17), (0.31, 0.025, 0.13), m["screen"], 0.015)
    box("gaveteiro_atendimento", (-2.80, -1.75, 0.48), (0.74, 0.62, 0.88), m["green"], 0.025)
    for z in (0.30, 0.50, 0.70):
        box("frente_gaveta", (-2.80, -2.07, z), (0.66, 0.025, 0.16), m["metal"], 0.008)
        box("puxador_gaveta", (-2.80, -2.092, z), (0.13, 0.025, 0.025), m["chrome"], 0.006)
    # Bancada de retorno e caixa de estoque encostadas na lateral, liberando corredor a porta.
    add_cabinet("armario_lateral_farmacia", (-3.47, 1.02, 1.05), 0.65, 2.10, 0.82, m, shelves=4)

    export_glb("interior_farmacia.glb")
    render_preview("interior_farmacia.glb", 8.0, 6.0)


def build_mercado():
    reset()
    m = make_material_set()
    # Checkout a esquerda, afastado do vao central e com detalhe de caixa registradora.
    box("balcao_caixa_mercado", (-3.05, -1.66, 0.58), (2.12, 0.80, 1.10), m["wood"], 0.04)
    box("tampo_caixa_mercado", (-3.05, -1.68, 1.16), (2.20, 0.86, 0.10), m["chrome"], 0.025)
    box("caixa_registradora", (-2.70, -1.69, 1.36), (0.50, 0.38, 0.30), m["darkmetal"], 0.035)
    box("visor_registradora", (-2.70, -1.90, 1.51), (0.34, 0.025, 0.14), m["screen"], 0.015)
    cylinder("bobina_registradora", (-3.13, -1.54, 1.42), 0.055, 0.16, m["paper"], axis="X", vertices=12)
    # Duas gondolas centrais, corredores laterais visiveis e espaco de 1.35 m na rota ao fundo.
    add_shelf_run("gondola_mercado_esquerda", -2.20, -0.32, 2.60, 1.72, m, "box", sparse=True)
    add_shelf_run("gondola_mercado_central", 0.05, -0.32, 2.60, 1.72, m, "box", sparse=True)
    # Latas de molho e bebidas com corpo metalico, aro e rótulo geométrico.
    for i, x in enumerate((-2.20, 0.05)):
        for row in range(2):
            for j in range(4):
                y = -1.20 + j * 0.55
                z = 1.88 + row * 0.28
                if (i + row + j) % 3 == 0:
                    continue
                cylinder("lata_mercado", (x + 0.12, y, z), 0.075, 0.22, m["yellow"] if j % 2 else m["red"], vertices=14)
                cylinder("aro_lata", (x + 0.12, y, z + 0.112), 0.066, 0.018, m["chrome"], vertices=14, bevel=0.002)
                box("rotulo_lata", (x + 0.12, y - 0.077, z), (0.06, 0.008, 0.07), m["paper"], 0.002)
    # Freezer duplo no fundo esquerdo, porta de vidro e puxadores, fora da faixa livre x>1.2.
    for cx in (-2.66, -1.05):
        box("freezer_bebidas_corpo", (cx, 2.63, 1.22), (1.48, 0.64, 2.42), m["metal"], 0.045)
        box("freezer_bebidas_painel", (cx, 2.28, 1.28), (1.32, 0.055, 1.78), m["glass"], 0.025)
        for z in (0.55, 1.05, 1.55, 2.02):
            box("prateleira_freezer", (cx, 2.24, z), (1.20, 0.045, 0.04), m["chrome"], 0.007)
        box("puxador_freezer", (cx + 0.57, 2.205, 1.32), (0.035, 0.035, 0.64), m["chrome"], 0.01)
        for k in range(3):
            z = 0.77 + k * 0.46
            cylinder("garrafa_freezer", (cx - 0.33 + (k % 2) * 0.38, 2.20, z), 0.075, 0.34, m["blue"] if k % 2 else m["green"], vertices=12)
            cylinder("tampa_garrafa_freezer", (cx - 0.33 + (k % 2) * 0.38, 2.20, z + 0.19), 0.035, 0.05, m["paper"], vertices=10)
    # Caixas abandonadas, uma tombada e outra parcialmente aberta junto a parede lateral.
    box("caixa_suprimentos", (3.28, -0.55, 0.27), (0.66, 0.62, 0.54), m["paper"], 0.025)
    for x in (2.97, 3.59):
        box("aba_caixa_aberta", (x, -0.55, 0.56), (0.30, 0.58, 0.035), m["wood"], 0.01, (0, math.radians(20 if x < 3 else -20), 0))
    box("engradado_bebida", (3.24, 1.18, 0.27), (0.74, 0.54, 0.48), m["blue"], 0.035)
    for x in (2.94, 3.18, 3.42, 3.66):
        box("garrafa_engradata", (x, 1.16, 0.57), (0.12, 0.14, 0.14), m["green"], 0.02)

    export_glb("interior_mercado.glb")
    render_preview("interior_mercado.glb", 9.0, 6.2)


def build_oficina():
    reset()
    m = make_material_set()
    # Bancada pesada dividida em duas secções no fundo, deixando passagem central de 1.2 m.
    for cx, w in ((-2.25, 3.2), (2.28, 3.0)):
        box("bancada_oficina_pes", (cx, 2.50, 0.48), (w - 0.10, 0.72, 0.90), m["darkmetal"], 0.025)
        box("bancada_oficina_tampo", (cx, 2.48, 0.98), (w, 0.84, 0.14), m["wood"], 0.035)
        for x in (cx - w * 0.42, cx + w * 0.42):
            box("gaveteiro_bancada", (x, 2.44, 0.66), (0.46, 0.68, 0.47), m["metal"], 0.025)
            for z in (0.52, 0.68, 0.84):
                box("gaveta_bancada", (x, 2.075, z), (0.39, 0.035, 0.11), m["darkmetal"], 0.008)
                box("puxador_bancada", (x, 2.052, z), (0.14, 0.025, 0.025), m["chrome"], 0.004)
    # Painel traseiro de ferramentas: chapa perfurada, contorno e chaves combinadas penduradas.
    box("painel_ferramentas", (-2.20, 3.09, 2.08), (3.22, 0.12, 1.72), m["navy"], 0.025)
    for x in (-3.76, -0.64):
        box("moldura_painel", (x, 3.00, 2.08), (0.035, 0.06, 1.74), m["chrome"], 0.008)
    for i in range(11):
        x = -3.55 + i * 0.27
        z0 = 1.58 + (i % 3) * 0.09
        rod("chave_boca_haste", (x, 2.97, z0), (x + 0.09, 2.97, z0 + 0.62), 0.018, m["chrome"], 8)
        cylinder("chave_boca_olhal", (x + 0.10, 2.97, z0 + 0.65), 0.055, 0.02, m["chrome"], axis="Y", vertices=12, bevel=0.004)
        box("gancho_painel", (x, 2.94, 1.52), (0.06, 0.035, 0.05), m["chrome"], 0.008)
    # Morsa pesada presa no tampo esquerdo.
    box("morsa_base", (-2.95, 2.30, 1.10), (0.38, 0.38, 0.09), m["darkmetal"], 0.015)
    box("morsa_corpo", (-2.95, 2.30, 1.22), (0.35, 0.20, 0.18), m["chrome"], 0.02)
    box("morsa_mordente_a", (-3.07, 2.26, 1.34), (0.055, 0.25, 0.15), m["darkmetal"])
    box("morsa_mordente_b", (-2.83, 2.26, 1.34), (0.055, 0.25, 0.15), m["darkmetal"])
    rod("morsa_fuso", (-3.16, 2.17, 1.18), (-2.75, 2.17, 1.18), 0.025, m["chrome"], 10)
    # Carrinho vermelho de ferramentas na lateral esquerda, com gavetas, alca e rodizios.
    box("carrinho_ferramentas", (-3.55, -0.35, 0.65), (0.74, 0.62, 1.06), m["red"], 0.045)
    box("tampo_carrinho", (-3.55, -0.35, 1.22), (0.82, 0.70, 0.10), m["darkmetal"], 0.025)
    for z in (0.40, 0.63, 0.86, 1.08):
        box("gaveta_carrinho", (-3.55, -0.675, z), (0.64, 0.035, 0.17), m["red"], 0.012)
        box("puxador_carrinho", (-3.55, -0.704, z), (0.18, 0.025, 0.035), m["chrome"], 0.008)
    for x in (-3.82, -3.28):
        for y in (-0.56, -0.14):
            cylinder("rodizio_carrinho", (x, y, 0.14), 0.085, 0.075, m["rubber"], axis="X", vertices=12)
    rod("alca_carrinho", (-3.82, -0.35, 1.20), (-3.82, -0.35, 1.49), 0.025, m["chrome"], 8)
    rod("alca_carrinho", (-3.82, -0.35, 1.49), (-3.38, -0.35, 1.49), 0.025, m["chrome"], 8)
    # Estante metalica de pecas a direita com prateleiras e pecas diversas.
    for x in (3.05, 3.82):
        box("montante_estante", (x, 0.25, 1.28), (0.055, 2.20, 2.56), m["darkmetal"], 0.012)
    for z in (0.20, 0.94, 1.68, 2.42):
        box("prateleira_pecas", (3.44, 0.25, z), (0.86, 2.25, 0.07), m["chrome"], 0.015)
    for level, z in enumerate((0.42, 1.16, 1.90)):
        for j in range(3):
            x = 3.18 + j * 0.25
            y = -0.43 + (j % 2) * 0.55
            if (level + j) % 2:
                cylinder("peca_estante", (x, y, z), 0.11, 0.20, m["metal"], axis="X", vertices=14)
            else:
                box("caixa_pecas", (x, y, z), (0.22, 0.28, 0.28), m["paper"], 0.012)
    # Pneus empilhados na ala direita, sem avançar sobre o eixo central de acesso.
    for i in range(3):
        for j in range(2):
            x = 2.75 + j * 0.68
            y = -1.85 + i * 0.68
            cylinder("pneu_pilha", (x, y, 0.32 + i * 0.62), 0.37, 0.22, m["rubber"], axis="Z", vertices=20, bevel=0.012)
            cylinder("furo_pneu", (x, y, 0.32 + i * 0.62), 0.19, 0.225, m["concrete"], axis="Z", vertices=16, bevel=0.0)
    # Cavaletes e macaco hidraulico ao lado da rota, com rosca e sapatas.
    for cx in (-2.2, 2.15):
        rod("cavalete_perna", (cx - 0.24, -1.45, 0.07), (cx, -1.45, 0.64), 0.033, m["red"], 8)
        rod("cavalete_perna", (cx + 0.24, -1.45, 0.07), (cx, -1.45, 0.64), 0.033, m["red"], 8)
        box("cavalete_sela", (cx, -1.45, 0.67), (0.38, 0.13, 0.075), m["darkmetal"], 0.018)
        box("base_cavalete", (cx, -1.45, 0.07), (0.58, 0.16, 0.07), m["darkmetal"], 0.018)
    box("macaco_hidraulico_base", (-1.38, -1.92, 0.18), (0.54, 0.34, 0.20), m["darkmetal"], 0.04)
    cylinder("macaco_coluna", (-1.38, -1.92, 0.37), 0.07, 0.31, m["red"], vertices=12)
    rod("macaco_alavanca", (-1.65, -1.92, 0.45), (-1.65, -1.92, 1.05), 0.018, m["chrome"], 8)
    # Lampada industrial pendente com refletor metalico e bulbo quente.
    rod("cabo_lampada", (0.0, 0.10, 4.10), (0.0, 0.10, 3.16), 0.018, m["darkmetal"], 8)
    cylinder("refletor_lampada", (0.0, 0.10, 3.10), 0.30, 0.16, m["chrome"], vertices=20)
    cylinder("bulbo_lampada", (0.0, 0.10, 3.00), 0.12, 0.12, m["lamp"], vertices=16)

    export_glb("interior_oficina.glb")
    render_preview("interior_oficina.glb", 8.5, 6.2)


if __name__ == "__main__":
    build_delegacia()
    build_farmacia()
    build_mercado()
    build_oficina()

"""Gera delegacia brasileira urbana e o letreiro pixel art do projeto."""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MODEL_DIR = os.path.join(ROOT, "assets", "models")
TEXTURE_DIR = os.path.join(ROOT, "assets", "textures")
PREVIEW = os.path.join(ROOT, "assets", "models", "building_delegacia_preview.png")
os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(TEXTURE_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.materials, bpy.data.meshes, bpy.data.images, bpy.data.cameras, bpy.data.lights):
        for block in list(datablocks):
            if block.users == 0:
                datablocks.remove(block)


def make_wall_image():
    """Textura em blocos largos de reboco, manchas de chuva e sujeira de base."""
    rng = np.random.default_rng(7402)
    h, w = 128, 128
    base = np.array([0.43, 0.45, 0.46], dtype=np.float32)
    grime = np.array([0.20, 0.22, 0.24], dtype=np.float32)
    arr = np.empty((h, w, 4), dtype=np.float32)
    arr[:, :, :3] = base
    arr[:, :, 3] = 1.0
    # Manchas em clusters, sem ruído de alta frequência.
    for _ in range(42):
        x = int(rng.integers(0, w))
        y = int(rng.integers(0, h))
        rw = int(rng.integers(3, 15))
        rh = int(rng.integers(2, 10))
        shade = float(rng.uniform(0.10, 0.32))
        x1, x2 = max(0, x - rw), min(w, x + rw)
        y1, y2 = max(0, y - rh), min(h, y + rh)
        arr[y1:y2, x1:x2, :3] = arr[y1:y2, x1:x2, :3] * (1.0 - shade) + grime * shade
    # Filetes verticais de chuva e escurecimento junto ao solo.
    for x in range(5, w, 17):
        width = int(rng.integers(1, 4))
        length = int(rng.integers(20, 74))
        top = int(rng.integers(0, h - length))
        arr[top:top + length, x:x + width, :3] *= 0.77
    arr[h - 24:, :, :3] = arr[h - 24:, :, :3] * 0.65 + grime * 0.35
    img = bpy.data.images.new("reboco_chuvoso_clusters", w, h, alpha=True)
    img.pixels.foreach_set(arr[::-1].ravel())
    img.filepath_raw = os.path.join(TEXTURE_DIR, "delegacia_plaster.png")
    img.file_format = "PNG"
    img.save()
    img.pack()
    return img


def make_sign():
    # Fonte 5x7 compacta, ampliada por nearest-neighbor para manter pixels nítidos.
    glyphs = {
        "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
        "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
        "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
        "G": ["01111", "10000", "10000", "10111", "10001", "10001", "01110"],
        "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
        "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
        "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    }
    low_w, low_h, scale = 115, 23, 4
    pixels = np.zeros((low_h, low_w, 3), dtype=np.uint8)
    pixels[:] = (18, 34, 59)
    # Filete exterior gasto e borda interna azul apagada.
    pixels[1:22, 1:114] = (28, 50, 77)
    pixels[2:21, 2:113] = (205, 202, 184)
    pixels[3:20, 3:112] = (23, 41, 67)
    text = "DELEGACIA"
    char_w, gap = 5, 1
    text_w = len(text) * (char_w + gap) - gap
    start_x = (low_w - text_w) // 2
    start_y = (low_h - 7) // 2
    for i, char in enumerate(text):
        for gy, row in enumerate(glyphs[char]):
            for gx, bit in enumerate(row):
                if bit == "1":
                    x = start_x + i * 6 + gx
                    y = start_y + gy
                    pixels[y, x] = (205, 202, 184)
                    if (gx + gy + i) % 13 == 0:
                        pixels[y, x] = (132, 143, 149)
    # Pequenos pontos de tinta descascada nas bordas, mantendo a leitura limpa.
    for x, y in ((8, 4), (20, 18), (96, 5), (106, 18), (54, 2)):
        pixels[y, x] = (94, 111, 125)
    enlarged = np.repeat(np.repeat(pixels, scale, axis=0), scale, axis=1)
    img = bpy.data.images.new("sign_delegacia_pixel", low_w * scale, low_h * scale, alpha=False)
    rgba = np.concatenate((enlarged.astype(np.float32) / 255.0, np.ones((low_h * scale, low_w * scale, 1), dtype=np.float32)), axis=2)
    img.pixels.foreach_set(rgba[::-1].ravel())
    img.filepath_raw = os.path.join(TEXTURE_DIR, "sign_delegacia.png")
    img.file_format = "PNG"
    img.save()
    img.pack()
    return img


def material(name, color, roughness=0.86, metallic=0.0, image=None, emission=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission
    if image:
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = image
        tex.interpolation = "Closest"
        links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def box(name, loc, dims, mat, bevel=0.0, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dims
    if rot:
        obj.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("quinas_gastas", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return obj


def cylinder(name, loc, radius, depth, mat, rot=None, vertices=16):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    obj = bpy.context.object
    obj.name = name
    if rot:
        obj.rotation_euler = rot
    obj.data.materials.append(mat)
    return obj


def rod_between(name, start, end, radius, mat, vertices=8):
    vec = np.array(end, dtype=np.float64) - np.array(start, dtype=np.float64)
    mid = (np.array(start, dtype=np.float64) + np.array(end, dtype=np.float64)) * 0.5
    obj = cylinder(name, mid.tolist(), radius, float(np.linalg.norm(vec)), mat, vertices=vertices)
    obj.rotation_euler = vec_to_euler(vec)
    return obj


def vec_to_euler(vec):
    direction = Vector(vec).normalized()
    return direction.to_track_quat("Z", "Y").to_euler()


def uv_project():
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


def build():
    clear_scene()
    wall_img = make_wall_image()
    sign_img = make_sign()
    plaster = material("reboco_cinza_azulado", (0.43, 0.45, 0.46), image=wall_img)
    white_worn = material("faixa_branca_desbotada", (0.61, 0.62, 0.58))
    navy = material("faixa_azul_marinho_gasta", (0.07, 0.12, 0.24))
    dark = material("metal_azul_quase_preto", (0.045, 0.065, 0.095), 0.68, 0.38)
    glass = material("vidro_escuro_chuvoso", (0.085, 0.14, 0.18), 0.25, 0.2)
    steel = material("aco_galvanizado_gasto", (0.31, 0.34, 0.35), 0.58, 0.58)
    concrete = material("concreto_umido", (0.31, 0.33, 0.34), 0.95)
    blue = material("giroflex_azul", (0.15, 0.38, 0.92), 0.28, emission=0.35)
    warm = material("luz_interna_quente", (0.92, 0.67, 0.35), 0.25, emission=0.22)
    sign_mat = material("placa_delegacia_face", (0.12, 0.18, 0.25), 0.75, image=sign_img)

    # Envelope com dimensoes maximas de 9.5 x 6.4 x 5.2 m, frente em -Y do Blender.
    box("volume_principal_reboco", (0.0, 0.0, 2.44), (9.5, 6.15, 4.88), plaster, 0.025)
    box("platibanda_superior", (0.0, 0.0, 4.91), (9.58, 6.28, 0.22), white_worn, 0.025)
    box("laje_telhado", (0.0, 0.0, 4.76), (9.42, 6.15, 0.12), concrete)

    # Faixas de identificacao civil gastas, abaixo das janelas.
    box("faixa_branca_fachada", (0.0, -3.085, 1.16), (9.52, 0.035, 0.25), white_worn)
    box("faixa_azul_fachada", (0.0, -3.105, 0.88), (9.54, 0.045, 0.31), navy)
    box("rodape_sujo", (0.0, -3.13, 0.25), (9.52, 0.06, 0.36), concrete)

    # Porta dupla recuada, com caixilho metalico e degraus de concreto.
    box("vao_escuro_entrada", (0.0, -3.102, 1.70), (2.08, 0.045, 2.68), dark)
    for x in (-1.02, 0.0, 1.02):
        box("montante_porta", (x, -3.17, 1.72), (0.075, 0.10, 2.50), steel)
    box("travessa_porta", (0.0, -3.18, 2.93), (2.10, 0.12, 0.08), steel)
    for x in (-0.51, 0.51):
        box("folha_vidro_escura", (x, -3.145, 1.70), (0.90, 0.055, 2.28), glass)
        box("puxador", (x + (0.36 if x < 0 else -0.36), -3.205, 1.58), (0.025, 0.035, 0.42), steel)
        box("reflexo_vidro", (x, -3.19, 2.14), (0.62, 0.014, 0.025), white_worn)
    box("degrau_entrada_inferior", (0.0, -3.48, 0.11), (2.85, 0.72, 0.22), concrete, 0.04)
    box("degrau_entrada_superior", (0.0, -3.29, 0.27), (2.48, 0.34, 0.18), white_worn, 0.025)

    # Marquise robusta, perfil metalico e pingadeira.
    box("marquise_concreto", (0.0, -3.52, 3.22), (4.55, 1.16, 0.22), concrete, 0.04, (math.radians(3.0), 0.0, 0.0))
    box("borda_marquee_azul", (0.0, -4.08, 3.14), (4.62, 0.08, 0.14), navy)
    for x in (-1.72, 1.72):
        rod_between("mao_francesa_marquee", (x, -3.18, 3.05), (x, -3.90, 2.80), 0.045, steel)
    for x in (-1.3, 0.0, 1.3):
        box("luminaria_marquee", (x, -3.45, 3.065), (0.46, 0.19, 0.055), warm, 0.02)

    # Janelas de atendimento em ambos os lados, com grades de vergalhao.
    for cx, width in ((-3.05, 1.72), (3.05, 1.72)):
        box("caixilho_janela", (cx, -3.11, 2.43), (width + 0.22, 0.105, 1.45), dark)
        box("vidro_janela", (cx, -3.17, 2.43), (width, 0.045, 1.23), glass)
        for offset in np.linspace(-width * 0.40, width * 0.40, 5):
            box("barra_grade_vertical", (cx + float(offset), -3.245, 2.43), (0.035, 0.055, 1.35), steel)
        for z in (1.92, 2.43, 2.94):
            box("barra_grade_horizontal", (cx, -3.248, z), (width + 0.08, 0.055, 0.035), steel)
        box("pingadeira_janela", (cx, -3.23, 1.67), (width + 0.36, 0.32, 0.09), concrete)

    # Placa fisica emoldurada, pronta para a textura separada adicionada pela cena.
    box("suporte_letreiro", (0.0, -3.14, 4.14), (4.82, 0.16, 1.02), dark, 0.035)
    box("fundo_letreiro", (0.0, -3.235, 4.14), (4.64, 0.045, 0.92), navy, 0.015)
    for x in (-2.25, 2.25):
        cylinder("parafuso_placa", (x, -3.27, 4.14), 0.035, 0.025, steel, (math.pi / 2, 0, 0), 12)

    # Giroflex azul ao lado da entrada, escala de luminaria de fachada.
    box("base_giroflex", (2.52, -3.20, 3.44), (0.42, 0.18, 0.11), dark, 0.025)
    cylinder("copo_giroflex", (2.52, -3.23, 3.61), 0.16, 0.27, blue, vertices=16)
    cylinder("tampa_giroflex", (2.52, -3.23, 3.75), 0.14, 0.035, blue, vertices=16)

    # Platibanda e antena metalica no telhado.
    for x in (-4.54, 4.54):
        box("platibanda_lateral", (x, 0.0, 5.02), (0.16, 6.35, 0.36), white_worn)
    box("platibanda_fundos", (0.0, 3.02, 5.02), (9.18, 0.18, 0.36), white_worn)
    rod_between("mastro_antena", (3.15, 1.50, 4.85), (3.15, 1.50, 5.18), 0.035, steel)
    for z, span in ((4.91, 0.68), (5.02, 0.49), (5.13, 0.29)):
        rod_between("elemento_antena", (3.15 - span / 2, 1.50, z), (3.15 + span / 2, 1.50, z), 0.022, steel)
    rod_between("estai_antena", (3.15, 1.50, 5.02), (2.78, 1.32, 4.85), 0.012, steel, 6)
    rod_between("estai_antena", (3.15, 1.50, 5.02), (3.52, 1.32, 4.85), 0.012, steel, 6)
    # Altura total aproximada de 5.2 m, contando a antena.

    sys.path.insert(0, os.path.dirname(__file__))
    from build_hollow_buildings import process_loaded_scene
    process_loaded_scene("delegacia", export=False, render=False)
    uv_project()
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.join(MODEL_DIR, "building_delegacia.glb"), export_format="GLB", use_selection=True, export_yup=True, export_apply=True)
    print("EXPORTED:", os.path.join(MODEL_DIR, "building_delegacia.glb"))


def render_preview():
    # Render de verificacao em Workbench para mostrar silhueta, materiais e escala.
    sc = bpy.context.scene
    # Letreiro de demonstracao so para o render, pois na cena ele e um quad 2D separado.
    sign_img = bpy.data.images.get("sign_delegacia_pixel")
    sign_mat = material("preview_letreiro", (0.12, 0.18, 0.25), image=sign_img)
    board = box("preview_sign_surface", (0.0, -3.275, 4.14), (4.60, 0.018, 0.90), sign_mat)
    bpy.ops.object.select_all(action="DESELECT")
    board.select_set(True)
    bpy.context.view_layer.objects.active = board
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(cube_size=2.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.studio_light = "paint.sl"
    sc.display.shading.color_type = "TEXTURE"
    sc.display.shading.show_shadows = True
    sc.display.shading.show_cavity = True
    sc.render.resolution_x, sc.render.resolution_y = 1100, 720
    sc.render.resolution_percentage = 100
    bpy.ops.object.camera_add(location=(10.8, -15.5, 9.4))
    camera = bpy.context.object
    direction = np.array([0.0, -0.1, 2.9]) - np.array(camera.location)
    camera.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 15.5
    sc.camera = camera
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = PREVIEW
    bpy.ops.render.render(write_still=True)
    print("PREVIEW:", PREVIEW)


if __name__ == "__main__":
    build()
    render_preview()

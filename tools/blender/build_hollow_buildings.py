"""Abre os quatro predios existentes sem reconstruir suas fachadas decoradas."""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MODEL_DIR = os.path.join(ROOT, "assets", "models")
PREVIEW_DIR = "/tmp/cityhell_hollow_buildings"
os.makedirs(PREVIEW_DIR, exist_ok=True)

CONFIG = {
    "delegacia": {
        "file": "building_delegacia.glb", "body": "volume_principal_reboco",
        "door": (0.0, 1.90, 2.45), "windows": [(-3.05, 1.72, 2.43, 1.45), (3.05, 1.72, 2.43, 1.45)],
        "band": "faixa_azul_marinho_gasta", "band2": "faixa_branca_desbotada", "base": "concreto_umido",
        "size": (9.4, 5.0, 6.4),
    },
    "farmacia": {
        "file": "building_farmacia.glb", "body": "body",
        "door": (1.30, 1.80, 2.45), "windows": [(-1.45, 2.25, 1.15, 1.90)],
        "band": "ph_base", "band2": None, "base": "ph_base",
        "size": (8.0, 4.2, 6.0),
    },
    "mercado": {
        "file": "building_mercado.glb", "body": "body",
        "door": (0.0, 1.90, 2.45), "windows": [(-2.35, 2.10, 1.20, 2.20), (2.35, 2.10, 1.20, 2.20)],
        "band": "mk_base", "band2": None, "base": "mk_base",
        "size": (9.0, 4.6, 6.2),
    },
    "oficina": {
        "file": "building_oficina.glb", "body": None,
        "door": (0.0, 3.00, 2.50), "windows": [(-3.10, 1.20, 1.95, 0.90)],
        "band": "metal_trim", "band2": None, "base": None,
        "size": (8.5, 4.6, 6.2),
    },
}


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for blocks in (bpy.data.materials, bpy.data.meshes, bpy.data.images, bpy.data.cameras, bpy.data.lights):
        for block in list(blocks):
            if block.users == 0:
                blocks.remove(block)


def box(name, loc, dims, mat=None, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat is not None:
        obj.data.materials.append(mat)
    if bevel > 0.0:
        mod = obj.modifiers.new("borda", "BEVEL")
        mod.width = min(bevel, min(dims) * 0.35)
        mod.segments = 2
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return obj


def bool_difference(target, cutter):
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    mod = target.modifiers.new("recorte_abertura", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cutter
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def face_cutaway(body, front_y, thickness, height):
    x0 = min(v[0] for v in body.bound_box) + body.location.x
    x1 = max(v[0] for v in body.bound_box) + body.location.x
    cutter = box("cutter_front_upper", ((x0 + x1) * 0.5, front_y + thickness * 0.5, (0.899 + height + 0.001) * 0.5),
                 (x1 - x0 + 0.04, thickness + 0.06, height - 0.899 + 0.001))
    bool_difference(body, cutter)


def make_upper_front_panels(kind, front_y, width, height, thickness, door, windows, wall_mat):
    d_x, d_w, d_h = door
    openings = [(d_x, d_w, 0.0, d_h)] + [(x, w, z - h * 0.5, z + h * 0.5) for x, w, z, h in windows]
    x_edges = {-width * 0.5, width * 0.5}
    z_edges = {0.90, height}
    for x, w, z0, z1 in openings:
        x_edges.add(max(-width * 0.5, x - w * 0.5))
        x_edges.add(min(width * 0.5, x + w * 0.5))
        z_edges.add(max(0.90, min(height, z0)))
        z_edges.add(max(0.90, min(height, z1)))
    xs = sorted(x_edges)
    zs = sorted(z for z in z_edges if 0.90 <= z <= height)
    panel_no = 0
    for xa, xb in zip(xs[:-1], xs[1:]):
        if xb - xa < 0.015:
            continue
        xc = (xa + xb) * 0.5
        for za, zb in zip(zs[:-1], zs[1:]):
            if zb - za < 0.015:
                continue
            zc = (za + zb) * 0.5
            if any(abs(xc - ox) < ow * 0.5 and oz0 < zc < oz1 for ox, ow, oz0, oz1 in openings):
                continue
            panel_no += 1
            box(f"Cutaway_FrontUpper_Wall_{kind}_{panel_no:02d}",
                ((xa + xb) * 0.5, front_y + thickness * 0.5, zc),
                (xb - xa, thickness, zb - za), wall_mat, 0.008)


def make_lower_front_panels(kind, front_y, width, thickness, door, windows, wall_mat):
    d_x, d_w, _ = door
    openings = [(d_x, d_w, 0.0, 0.90)] + [
        (x, w, max(0.0, z - h * 0.5), min(0.90, z + h * 0.5)) for x, w, z, h in windows
    ]
    x_edges = {-width * 0.5, width * 0.5}
    for x, w, _z0, _z1 in openings:
        x_edges.update((max(-width * 0.5, x - w * 0.5), min(width * 0.5, x + w * 0.5)))
    xs = sorted(x_edges)
    panel_no = 0
    for xa, xb in zip(xs[:-1], xs[1:]):
        if xb - xa < 0.015:
            continue
        xc = (xa + xb) * 0.5
        if any(abs(xc - ox) < ow * 0.5 and oz0 < 0.90 and oz1 > 0.0
               for ox, ow, oz0, oz1 in openings):
            continue
        panel_no += 1
        box(f"Always_FrontLower_Wall_{kind}_{panel_no:02d}",
            ((xa + xb) * 0.5, front_y + thickness * 0.5, 0.45),
            (xb - xa, thickness, 0.90), wall_mat, 0.008)


def add_front_trim(kind, front_y, door, trim_mat):
    dx, dw, dh = door
    for side, x in (("L", dx - dw * 0.5 - 0.055), ("R", dx + dw * 0.5 + 0.055)):
        box(f"Always_DoorJamb_{kind}_{side}", (x, front_y + 0.055, dh * 0.5), (0.11, 0.11, dh), trim_mat, 0.006)
    # O cabecote acompanha o cutaway superior para preservar a leitura da abertura em ambas as cameras.
    box(f"Cutaway_FrontUpper_DoorHead_{kind}", (dx, front_y + 0.055, dh + 0.055), (dw + 0.22, 0.11, 0.11), trim_mat, 0.006)


def add_lower_bands(kind, width, depth, front_y, door, windows, band_mat, second_mat=None, base_mat=None):
    dx, dw, _ = door
    # Rodape e faixa lateral mantidos ate 0.90 m, com quebras para portas e janelas.
    openings = [(dx, dw, 0.0, 0.90)] + [(x, w, max(0.0, z - h * 0.5), min(0.90, z + h * 0.5)) for x, w, z, h in windows]
    edges = {-width * 0.5, width * 0.5}
    for x, w, _z0, _z1 in openings:
        edges.add(max(-width * 0.5, x - w * 0.5))
        edges.add(min(width * 0.5, x + w * 0.5))
    xs = sorted(edges)
    for xa, xb in zip(xs[:-1], xs[1:]):
        if xb - xa < 0.04:
            continue
        xc = (xa + xb) * 0.5
        if any(abs(xc - ox) < ow * 0.5 and oz0 < 0.90 and oz1 > 0.0 for ox, ow, oz0, oz1 in openings):
            continue
        if base_mat is not None:
            box(f"Always_FrontWainscot_{kind}_{xa:.2f}", ((xa + xb) * 0.5, front_y + 0.012, 0.45), (xb - xa, 0.035, 0.90), base_mat, 0.004)
    # Faixas decorativas especificas da Delegacia, cortadas no vao da porta.
    if kind == "delegacia":
        for xa, xb in ((-width * 0.5, dx - dw * 0.5), (dx + dw * 0.5, width * 0.5)):
            box(f"Always_Faixa_Azul_Baixa_{xa:.2f}", ((xa + xb) * 0.5, front_y - 0.025, 0.8125), (xb - xa, 0.045, 0.175), band_mat, 0.002)
            box(f"Cutaway_FrontUpper_Faixa_Azul_Alta_{xa:.2f}", ((xa + xb) * 0.5, front_y - 0.027, 0.9675), (xb - xa, 0.047, 0.135), band_mat, 0.002)
            if second_mat is not None:
                box(f"Cutaway_FrontUpper_Faixa_Branca_{xa:.2f}", ((xa + xb) * 0.5, front_y - 0.023, 1.16), (xb - xa, 0.035, 0.25), second_mat, 0.002)


def remove_named_objects(kind):
    for obj in list(bpy.context.scene.objects):
        name = obj.name.lower()
        remove = False
        if kind == "delegacia":
            remove = (name.startswith("folha_vidro_escura") or name.startswith("vidro_janela")
                      or name.startswith("rodape_sujo") or name.startswith("faixa_branca_fachada")
                      or name.startswith("faixa_azul_fachada") or name.startswith("fundo_letreiro")
                      or name == "vao_escuro_entrada" or name.startswith("puxador"))
            if name.startswith("montante_porta") and abs(obj.location.x) < 0.12:
                remove = True
        elif kind == "farmacia":
            remove = (name == "interior_void" or name == "wainscot" or name.startswith("shutter_top")
                      or name.startswith("sh_rib_") or name.startswith("window_glass"))
        elif kind == "mercado":
            remove = (name == "interior_void" or name == "base_band" or name == "door_open"
                      or name == "door_frame" or name.startswith("win_l") or name.startswith("win_r"))
        elif kind == "oficina":
            remove = (name == "interior_fundo" or name.startswith("ripa_portao_")
                      or name.startswith("pilar_frente_esq") or name.startswith("pilar_frente_dir")
                      or name.startswith("vidro_janela"))
        if remove:
            bpy.data.objects.remove(obj, do_unlink=True)


def material_by_name(name, fallback=None):
    if name:
        mat = bpy.data.materials.get(name)
        if mat is not None:
            return mat
    return fallback


def bind_pixel_wall_texture(kind):
    choices = {
        "farmacia": ("ph_wall", (0.52, 0.56, 0.54), (0.25, 0.29, 0.29), (0.67, 0.68, 0.62), 441),
        "mercado": ("mk_wall", (0.58, 0.43, 0.40), (0.30, 0.24, 0.24), (0.70, 0.54, 0.46), 442),
    }
    if kind not in choices:
        return
    mat_name, base_rgb, shadow_rgb, light_rgb, seed = choices[kind]
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        return
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    if bsdf is None:
        return
    texture_node = next((node for node in nodes if node.type == "TEX_IMAGE" and node.name == "pixel_wall_closest"), None)
    if texture_node is None:
        rng = np.random.default_rng(seed)
        size, block = 64, 4
        arr = np.empty((size, size, 4), dtype=np.float32)
        base, shadow, light = (np.array(v, dtype=np.float32) for v in (base_rgb, shadow_rgb, light_rgb))
        for y in range(0, size, block):
            for x in range(0, size, block):
                pick = rng.random()
                color = shadow if pick < 0.12 else (light if pick > 0.91 else base)
                arr[y:y + block, x:x + block, :3] = color
        # Faixas de chuva e umidade junto ao rodape em blocos longos e bem legiveis.
        for x in range(7, size, 17):
            top = int(rng.integers(0, 30))
            arr[top:top + 30, x:x + 2, :3] = shadow
        arr[size - 8:, :, :3] = arr[size - 8:, :, :3] * 0.58 + shadow * 0.42
        arr[:, :, 3] = 1.0
        image = bpy.data.images.new(f"{kind}_reboco_pixel_clusters", size, size, alpha=True)
        image.pixels.foreach_set(arr[::-1].ravel())
        image.pack()
        texture_node = nodes.new("ShaderNodeTexImage")
        texture_node.name = "pixel_wall_closest"
        texture_node.label = "Reboco pixel clusters nearest"
        texture_node.image = image
    texture_node.interpolation = "Closest"
    for link in list(links):
        if link.to_node == bsdf and link.to_socket == bsdf.inputs["Base Color"]:
            links.remove(link)
    links.new(texture_node.outputs["Color"], bsdf.inputs["Base Color"])


def project_all_uvs():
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


def classify_existing_objects(kind, front_y, body_name):
    roof_words = ("roof", "roof_slab", "laje_telhado", "laje_teto", "platibanda", "parapet", "telha_", "rib_", "cornice", "tank", "mastro_antena", "elemento_antena", "estai_antena")
    front_words = ("awning", "awning_lip", "marquise", "borda_marquee", "suporte_letreiro", "sign_", "fundo_letreiro", "parafuso_placa", "let_", "mk_let_", "cross_", "giroflex", "barra_grade", "caixilho_janela", "window_frame", "window_glass", "moldura_janela", "grade_v_", "travessa_porta", "faixa_superior", "caixa_rolo")
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or obj.name == body_name or obj.name.startswith("Always_") or obj.name.startswith("Cutaway_"):
            continue
        name = obj.name.lower()
        if name.startswith(roof_words):
            obj.name = "Cutaway_Roof_" + obj.name
            continue
        bounds = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
        center = sum(bounds, Vector()) / 8.0
        at_front = center.y < front_y + 0.72
        if name.startswith(front_words) or (at_front and center.z > 0.90 and not name.startswith(("montante_porta", "puxador", "grade_v_"))):
            obj.name = "Cutaway_FrontUpper_" + obj.name


def hollow_body(kind, cfg, body):
    width, _height_target, depth = cfg["size"]
    door, windows = cfg["door"], cfg["windows"]
    wall_mat = body.data.materials[0] if body.data.materials else material_by_name("ph_wall")
    height = float(body.dimensions.z)
    front_y = -depth * 0.5
    thickness = 0.26

    # Paineis independentes mantem laterais e fundo inteiros e deixam o topo aberto.
    bpy.data.objects.remove(body, do_unlink=True)
    box(f"Always_Shell_Left_{kind}", (-width * 0.5 + thickness * 0.5, 0.0, height * 0.5),
        (thickness, depth, height), wall_mat)
    box(f"Always_Shell_Right_{kind}", (width * 0.5 - thickness * 0.5, 0.0, height * 0.5),
        (thickness, depth, height), wall_mat)
    box(f"Always_Shell_Back_{kind}", (0.0, depth * 0.5 - thickness * 0.5, height * 0.5),
        (width, thickness, height), wall_mat)
    box(f"Always_Shell_Floor_{kind}", (0.0, 0.0, 0.06), (width, depth, 0.12), wall_mat)
    make_lower_front_panels(kind, front_y, width, thickness, door, windows, wall_mat)
    make_upper_front_panels(kind, front_y, width, height, thickness, door, windows, wall_mat)

    frame_name = {"delegacia": "metal_azul_quase_preto", "farmacia": "ph_frame", "mercado": "mk_trim"}.get(kind)
    add_front_trim(kind, front_y, door, material_by_name(frame_name, wall_mat))
    base_mat = material_by_name(cfg["base"], None)
    low_mat = material_by_name(cfg["band"], wall_mat)
    second_mat = material_by_name(cfg["band2"], None)
    add_lower_bands(kind, width, depth, front_y, door, windows, low_mat, second_mat, base_mat)
    if kind == "mercado":
        trim = material_by_name("mk_trim", wall_mat)
        for index, (x, w, z, h) in enumerate(windows):
            front = front_y - 0.055
            for sx in (x - w * 0.5 - 0.035, x + w * 0.5 + 0.035):
                box(f"Cutaway_FrontUpper_WindowFrame_Mercado_{index}_Lateral", (sx, front, z), (0.07, 0.10, h + 0.12), trim, 0.006)
            for zz in (z - h * 0.5 - 0.035, z + h * 0.5 + 0.035):
                box(f"Cutaway_FrontUpper_WindowFrame_Mercado_{index}_Horizontal", (x, front, zz), (w + 0.14, 0.10, 0.07), trim, 0.006)

def hollow_oficina(cfg):
    width, height, depth = cfg["size"]
    door, windows = cfg["door"], cfg["windows"]
    # Afinamento das paredes laterais e do fundo mantendo as faces externas no mesmo plano.
    for name, axis in (("parede_esq", "x"), ("parede_dir", "x"), ("parede_fundo", "y")):
        obj = bpy.data.objects.get(name)
        if obj is None:
            continue
        if axis == "x":
            sign = -1.0 if "esq" in name else 1.0
            obj.dimensions.x = 0.26
            target_center = sign * (width * 0.5 - 0.13)
            axis_index = 0
        else:
            obj.dimensions.y = 0.26
            target_center = depth * 0.5 - 0.13
            axis_index = 1
        bpy.ops.object.select_all(action="DESELECT")
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        coords = [vertex.co[axis_index] for vertex in obj.data.vertices]
        center = (min(coords) + max(coords)) * 0.5
        offset = target_center - center
        for vertex in obj.data.vertices:
            vertex.co[axis_index] += offset
        obj.data.update()
        obj.name = "Always_Shell_" + name
    front_y = -depth * 0.5 + 0.10
    wall_mat = material_by_name("plaster_oficina", material_by_name("brick_oficina"))
    door_x, door_w, door_h = door
    # Painel inferior de fachada e segmentos Cutaway acima dele, ambos sem fechar o portal.
    add_lower_bands("oficina", width, depth, front_y, door, windows,
                    material_by_name("metal_trim", wall_mat), None, None)
    # Para a oficina os panos frontais sao montados ao redor do vao largo e da janela lateral.
    for xa, xb in ((-width * 0.5, door_x - door_w * 0.5), (door_x + door_w * 0.5, width * 0.5)):
        left_windows = [w for w in windows if w[0] < door_x]
        right_windows = [w for w in windows if w[0] > door_x]
        local_windows = left_windows if xb <= door_x - door_w * 0.5 else right_windows
        edges = {xa, xb}
        z_edges = {0.0, 0.90, height}
        for x, w, z, h in local_windows:
            edges.update((max(xa, x - w * 0.5), min(xb, x + w * 0.5)))
            z_edges.update((max(0.0, z - h * 0.5), min(height, z + h * 0.5)))
        xs, zs = sorted(edges), sorted(z_edges)
        for x0, x1 in zip(xs[:-1], xs[1:]):
            if x1 - x0 < 0.02:
                continue
            xc = (x0 + x1) * 0.5
            for z0, z1 in zip(zs[:-1], zs[1:]):
                if z1 - z0 < 0.02:
                    continue
                zc = (z0 + z1) * 0.5
                if any(abs(xc - ox) < ow * 0.5 and oz - oh * 0.5 < zc < oz + oh * 0.5 for ox, ow, oz, oh in local_windows):
                    continue
                prefix = "Always_FrontLower" if z1 <= 0.90 else "Cutaway_FrontUpper"
                box(f"{prefix}_oficina_{x0:.2f}_{z0:.2f}", ((x0 + x1) * 0.5, front_y + 0.13, zc),
                    (x1 - x0, 0.26, z1 - z0), wall_mat, 0.008)
    # Molduras e grade da janela da oficina sao parte do recorte superior.
    add_front_trim("oficina", front_y, door, material_by_name("metal_trim", wall_mat))
    # O portal exato de 3.0 m fica sem ripas, folha ou pilar atravessando a abertura.


def process_loaded_scene(kind, export=True, render=True):
    cfg = CONFIG[kind]
    remove_named_objects(kind)
    bind_pixel_wall_texture(kind)
    if kind == "oficina":
        if not any(obj.name.startswith("Always_Shell_parede_esq") for obj in bpy.context.scene.objects):
            hollow_oficina(cfg)
    else:
        body = bpy.data.objects.get(cfg["body"])
        if body is not None:
            hollow_body(kind, cfg, body)
        elif not any(obj.name == "Always_Shell_Sides_Back_Floor_" + kind for obj in bpy.context.scene.objects):
            raise RuntimeError(f"Objeto solido {cfg['body']} nao encontrado em {cfg['file']}")
    # Rotula explicitamente os detalhes existentes para o sistema de cutaway.
    body_name = "Always_Shell_Sides_Back_Floor_" + kind
    front_y = -cfg["size"][2] * 0.5 + (0.10 if kind == "oficina" else 0.0)
    classify_existing_objects(kind, front_y, body_name)
    # Mudancas de fachada que nao podem ser ocultadas na isometrica.
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH" and obj.name.startswith(("parede_esq", "parede_dir", "parede_fundo", "Always_")):
            if not obj.name.startswith("Cutaway_"):
                obj.name = "Always_" + obj.name if not obj.name.startswith("Always_") else obj.name
    # Mantem todas as imagens do GLB empacotadas e usa interpolacao nearest.
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "TEX_IMAGE":
                node.interpolation = "Closest"
                if node.image is not None and node.image.packed_file is None:
                    node.image.pack()
    project_all_uvs()
    if export:
        bpy.ops.object.select_all(action="SELECT")
        path = os.path.join(MODEL_DIR, cfg["file"])
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True,
                                  export_yup=True, export_apply=True)
        print("EXPORTED:", path)
    if render:
        render_scene(kind, cfg["size"][0], cfg["size"][2])


def render_scene(kind, width, depth):
    # Render frontal e render com as camadas superiores ocultas para comparar o cutaway.
    sc = bpy.context.scene
    floor_mat = bpy.data.materials.new("preview_floor")
    floor_mat.diffuse_color = (0.12, 0.14, 0.18, 1.0)
    box("preview_floor", (0.0, 0.0, -0.07), (width + 0.6, depth + 0.6, 0.12), floor_mat)
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.studio_light = "paint.sl"
    sc.display.shading.color_type = "MATERIAL"
    sc.display.shading.show_shadows = True
    sc.display.shading.show_cavity = True
    sc.render.resolution_x, sc.render.resolution_y = 900, 650
    sc.render.resolution_percentage = 100
    bpy.ops.object.camera_add(location=(width * 0.78, -depth * 1.75, 6.3))
    camera = bpy.context.object
    camera.rotation_euler = (Vector((0.0, 0.0, 1.7)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = max(width * 1.55, depth * 2.12)
    sc.camera = camera
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = os.path.join(PREVIEW_DIR, kind + "_facade.png")
    bpy.ops.render.render(write_still=True)
    print("PREVIEW:", sc.render.filepath)
    for obj in sc.objects:
        if obj.name.startswith("Cutaway_"):
            obj.hide_render = True
    camera.location = (width * 0.62, -depth * 1.55, 7.2)
    camera.rotation_euler = (Vector((0.0, 0.0, 0.55)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(PREVIEW_DIR, kind + "_cutaway.png")
    bpy.ops.render.render(write_still=True)
    print("PREVIEW:", sc.render.filepath)
    for obj in sc.objects:
        obj.hide_render = False


def process_file(kind):
    clear_scene()
    path = os.path.join(MODEL_DIR, CONFIG[kind]["file"])
    bpy.ops.import_scene.gltf(filepath=path)
    process_loaded_scene(kind)


if __name__ == "__main__":
    selected = [arg for arg in sys.argv[sys.argv.index("--") + 1:] if arg in CONFIG] if "--" in sys.argv else []
    for building in selected or list(CONFIG):
        process_file(building)

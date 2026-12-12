"""Gera nove itens compactos Hi-Bit para CITY HELL."""
import json
import math
import os
import random
import struct
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "models"
PREVIEW = Path("/tmp/cityhell_survival_items.png")
OUT.mkdir(parents=True, exist_ok=True)

EXPECTED = {
    "item_pilhas": (0.16, 0.10, 0.10),
    "item_garrafa_agua": (0.12, 0.30, 0.12),
    "item_remedios": (0.22, 0.14, 0.16),
    "item_gasolina": (0.34, 0.46, 0.26),
    "item_pecas_carro": (0.44, 0.28, 0.36),
    "item_pecas_moto": (0.40, 0.26, 0.30),
    "item_chave_boca": (0.36, 0.05, 0.10),
    "item_chave_roda": (0.40, 0.05, 0.40),
    "item_caixa_ferramentas": (0.50, 0.24, 0.24),
}

IMAGE = None
MATS = {}
PARTS = []
PREVIEW_DATA = []


def pixel_image():
    """Textura 128x128 com granulacao fina e desgaste suave (estilo PS1/PS2, sem blocos 16x16)."""
    size = 128
    image = bpy.data.images.new("survival_items_grime_atlas", width=size, height=size, alpha=True)
    rng = random.Random(92831)
    # Grade suave 8x8 interpolada para manchas organicas + grao fino
    grid = 8
    coarse = [[rng.uniform(0.84, 1.0) for _ in range(grid + 1)] for _ in range(grid + 1)]
    for i in range(grid + 1):
        coarse[grid][i] = coarse[0][i]
        coarse[i][grid] = coarse[i][0]
    values = []
    for y in range(size):
        fy = (y / size) * grid
        iy = int(fy)
        ty = fy - iy
        ty = ty * ty * (3.0 - 2.0 * ty)
        edge_grime = 0.08 * max(0.0, (y / size) - 0.72) / 0.28
        for x in range(size):
            fx = (x / size) * grid
            ix = int(fx)
            tx = fx - ix
            tx = tx * tx * (3.0 - 2.0 * tx)
            c0 = coarse[iy][ix] * (1.0 - tx) + coarse[iy][ix + 1] * tx
            c1 = coarse[iy + 1][ix] * (1.0 - tx) + coarse[iy + 1][ix + 1] * tx
            v = c0 * (1.0 - ty) + c1 * ty + rng.uniform(-0.025, 0.025) - edge_grime
            v = max(0.68, min(1.0, v))
            values.extend((v, v, v, 1.0))
    image.pixels = values
    image.pack()
    return image


def material(name, color, roughness=0.86, metallic=0.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1.0)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    shader = nodes.new("ShaderNodeBsdfPrincipled")
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    texture = nodes.new("ShaderNodeTexImage")
    texture.image = IMAGE
    texture.interpolation = "Closest"
    multiply = nodes.new("ShaderNodeMixRGB")
    multiply.blend_type = "MULTIPLY"
    multiply.inputs[0].default_value = 1.0
    multiply.inputs[1].default_value = (*color, 1.0)
    m.node_tree.links.new(texture.outputs["Color"], multiply.inputs[2])
    m.node_tree.links.new(multiply.outputs["Color"], shader.inputs["Base Color"])
    m.node_tree.links.new(shader.outputs["BSDF"], out.inputs["Surface"])
    MATS[name] = m
    return m


def add_box(name, loc, dims, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    if bevel > 0:
        mod = obj.modifiers.new("soft_worn_edges", "BEVEL")
        mod.width = min(bevel, min(dims) * 0.18)
        mod.segments = 1
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    PARTS.append(obj)
    return obj


def add_cylinder(name, loc, radius, depth, mat, vertices=12, axis="Z"):
    rot = (0.0, 0.0, 0.0)
    if axis == "X":
        rot = (0.0, math.pi / 2, 0.0)
    elif axis == "Y":
        rot = (math.pi / 2, 0.0, 0.0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth,
                                       location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = len(poly.vertices) == 4
    PARTS.append(obj)
    return obj


def add_mesh(name, verts, faces, mat):
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    PARTS.append(obj)
    return obj


def add_extruded_polygon(name, points_xz, depth, mat):
    count = len(points_xz)
    verts = [(x, -depth * 0.5, z) for x, z in points_xz]
    verts += [(x, depth * 0.5, z) for x, z in points_xz]
    faces = [tuple(range(count - 1, -1, -1)), tuple(range(count, 2 * count))]
    for i in range(count):
        j = (i + 1) % count
        faces.append((i, j, count + j, count + i))
    return add_mesh(name, verts, faces, mat)


def add_ring(name, loc, radius_outer, radius_inner, height, mat, steps=12):
    x0, y0, z0 = loc
    verts = []
    for z, r in ((z0, radius_outer), (z0 + height, radius_outer),
                 (z0, radius_inner), (z0 + height, radius_inner)):
        verts.extend((x0 + math.cos(math.tau * i / steps) * r,
                      y0 + math.sin(math.tau * i / steps) * r, z)
                     for i in range(steps))
    faces = []
    for i in range(steps):
        j = (i + 1) % steps
        faces.extend(((i, j, steps + j, steps + i),
                      (2 * steps + j, 2 * steps + i, 3 * steps + i, 3 * steps + j),
                      (steps + i, steps + j, 3 * steps + j, 3 * steps + i),
                      (j, i, 2 * steps + i, 2 * steps + j)))
    return add_mesh(name, verts, faces, mat)


def uv_if_missing(obj):
    mesh = obj.data
    if mesh.uv_layers:
        return
    uv = mesh.uv_layers.new(name="UVMap")
    bounds = [max(v.co[i] for v in mesh.vertices) - min(v.co[i] for v in mesh.vertices) for i in range(3)]
    axis_pairs = ((1, 2), (0, 2), (0, 1))
    for poly in mesh.polygons:
        n = poly.normal
        drop = max(range(3), key=lambda i: abs(n[i]))
        u_axis, v_axis = axis_pairs[drop]
        for loop_index in poly.loop_indices:
            vertex = mesh.vertices[mesh.loops[loop_index].vertex_index]
            uv.data[loop_index].uv = (vertex.co[u_axis] / max(bounds[u_axis], 1e-5),
                                      vertex.co[v_axis] / max(bounds[v_axis], 1e-5))


def join_and_normalize(name):
    for obj in PARTS:
        uv_if_missing(obj)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in PARTS:
        obj.select_set(True)
    active = PARTS[0]
    bpy.context.view_layer.objects.active = active
    bpy.ops.object.join()
    active = bpy.context.object
    active.name = name
    mesh = active.data
    lo = [min(v.co[i] for v in mesh.vertices) for i in range(3)]
    hi = [max(v.co[i] for v in mesh.vertices) for i in range(3)]
    dims = EXPECTED[name]
    actual = [hi[i] - lo[i] for i in range(3)]
    for v in mesh.vertices:
        v.co.x = (v.co.x - (lo[0] + hi[0]) * 0.5) * dims[0] / actual[0]
        v.co.y = (v.co.y - (lo[1] + hi[1]) * 0.5) * dims[2] / actual[1]
        v.co.z = (v.co.z - lo[2]) * dims[1] / actual[2]
    mesh.update()
    active.location = (0.0, 0.0, 0.0)
    count = len(mesh.vertices)
    lo = [min(v.co[i] for v in mesh.vertices) for i in range(3)]
    hi = [max(v.co[i] for v in mesh.vertices) for i in range(3)]
    measured = (hi[0] - lo[0], hi[2] - lo[2], hi[1] - lo[1])
    print("MODEL", name, "dims", tuple(round(v, 4) for v in measured),
          "pivot", tuple(round(v, 4) for v in lo), "vertices", count)
    if count > 600:
        raise RuntimeError(f"{name}: {count} vertices exceeds the 600-vertex budget")
    if any(abs(measured[i] - dims[i]) > 0.001 for i in range(3)) or abs(lo[2]) > 0.001:
        raise RuntimeError(f"{name}: invalid dimensions or base pivot")
    return active


def clear_scene_objects():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    PARTS.clear()


def build_batteries():
    card = material("battery_card", (0.20, 0.15, 0.09))
    yellow = material("battery_ochre", (0.72, 0.43, 0.07), roughness=0.62)
    black = material("battery_charcoal", (0.075, 0.085, 0.09), roughness=0.62)
    metal = material("battery_contact", (0.40, 0.39, 0.33), metallic=0.45)
    add_box("blister_card", (0, 0, 0.05), (0.16, 0.10, 0.10), card, 0.004)
    for i, m in enumerate((yellow, black)):
        x = (-0.040, 0.040)[i]
        add_cylinder("AA_cell", (x, 0, 0.052), 0.013, 0.076, m, 10, "Z")
        add_cylinder("positive_terminal", (x, 0, 0.092), 0.006, 0.004, metal, 8)
    add_box("hanging_tab", (0, 0.0, 0.092), (0.045, 0.035, 0.016), card)


def build_water_bottle():
    pet = material("water_pet", (0.20, 0.35, 0.34), roughness=0.45)
    water = material("water_tinted", (0.16, 0.28, 0.30), roughness=0.42)
    label = material("water_label", (0.68, 0.66, 0.52))
    blue = material("water_cap_blue", (0.08, 0.22, 0.34), roughness=0.65)
    # Corpo facetado com ombro e gargalo integrado.
    profile = [(0.043, 0.012), (0.050, 0.030), (0.050, 0.185), (0.047, 0.215),
               (0.025, 0.238), (0.018, 0.252), (0.018, 0.277), (0.021, 0.277)]
    verts = []
    for radius, z in profile:
        verts.extend((radius * math.cos(math.tau * i / 12),
                      radius * math.sin(math.tau * i / 12), z) for i in range(12))
    faces = []
    for j in range(len(profile) - 1):
        for i in range(12):
            ni = (i + 1) % 12
            faces.append((j * 12 + i, j * 12 + ni, (j + 1) * 12 + ni, (j + 1) * 12 + i))
    faces.append(tuple(range(12)))
    add_mesh("PET_bottle_body", verts, faces, pet)
    add_cylinder("bottle_water_fill", (0, 0, 0.095), 0.041, 0.155, water, 12)
    add_cylinder("pixel_label_band", (0, 0, 0.118), 0.051, 0.052, label, 12)
    add_cylinder("blue_screw_cap", (0, 0, 0.286), 0.022, 0.027, blue, 10)
    add_cylinder("cap_seal", (0, 0, 0.270), 0.020, 0.006, blue, 10)
    add_box("label_front_mark", (0, -0.051, 0.119), (0.028, 0.003, 0.012), blue)


def build_medicine_box():
    boxmat = material("analgesic_cardboard", (0.70, 0.63, 0.48))
    red = material("medicine_red_band", (0.46, 0.12, 0.10))
    glass = material("medicine_bottle_glass", (0.23, 0.28, 0.23), roughness=0.48)
    cap = material("medicine_cap", (0.63, 0.59, 0.48))
    add_box("medicine_carton", (-0.043, 0.012, 0.07), (0.125, 0.145, 0.14), boxmat, 0.003)
    add_box("carton_red_sash", (-0.043, -0.062, 0.074), (0.128, 0.004, 0.046), red)
    add_box("carton_side_mark", (-0.107, 0.012, 0.073), (0.003, 0.078, 0.040), red)
    add_cylinder("small_medicine_bottle", (0.071, 0.005, 0.050), 0.034, 0.10, glass, 10)
    add_cylinder("childproof_cap", (0.071, 0.005, 0.109), 0.020, 0.020, cap, 10)
    add_box("bottle_label", (0.071, -0.033, 0.051), (0.045, 0.003, 0.032), boxmat)


def build_gas_can():
    red = material("fuel_can_worn_red", (0.40, 0.065, 0.055), roughness=0.63, metallic=0.18)
    dark = material("fuel_can_black_steel", (0.12, 0.13, 0.12), roughness=0.65, metallic=0.55)
    cap = material("fuel_can_cap", (0.28, 0.24, 0.18), roughness=0.62, metallic=0.55)
    grime = material("oil_smear", (0.10, 0.085, 0.065), roughness=0.98)
    add_box("jerrycan_body", (0, 0, 0.205), (0.34, 0.26, 0.37), red, 0.014)
    rib_verts = []
    rib_faces = []
    for z in (0.095, 0.155, 0.215, 0.275, 0.335):
        i = len(rib_verts)
        rib_verts.extend(((-0.13, -0.132, z - 0.004), (0.13, -0.132, z - 0.004),
                          (0.13, -0.132, z + 0.004), (-0.13, -0.132, z + 0.004)))
        rib_faces.append((i, i + 1, i + 2, i + 3))
    add_mesh("pressed_body_ribs", rib_verts, rib_faces, dark)
    # Alca aberta feita por duas hastes e uma ponte superior.
    for x in (-0.072, 0.072):
        add_box("handle_riser", (x, 0.004, 0.405), (0.028, 0.045, 0.095), red, 0.005)
    add_box("handle_bridge", (0, 0.004, 0.438), (0.172, 0.045, 0.044), red, 0.005)
    add_cylinder("fuel_spout_neck", (0.112, 0.055, 0.407), 0.033, 0.032, dark, 10)
    add_cylinder("fuel_cap", (0.112, 0.055, 0.430), 0.028, 0.018, cap, 10)
    add_box("oil_stain_lower", (-0.105, -0.140, 0.060), (0.055, 0.004, 0.022), grime)
    add_box("oil_stain_corner", (0.110, -0.140, 0.115), (0.032, 0.004, 0.018), grime)


def build_car_parts():
    tray = material("parts_tray", (0.12, 0.14, 0.14), metallic=0.25)
    iron = material("oil_dark_iron", (0.18, 0.20, 0.19), roughness=0.72, metallic=0.55)
    aluminum = material("dirty_aluminum", (0.40, 0.40, 0.35), roughness=0.72, metallic=0.45)
    rubber = material("rubber_hose", (0.07, 0.075, 0.07), roughness=0.96)
    brass = material("old_brass", (0.34, 0.27, 0.14), roughness=0.64, metallic=0.48)
    add_box("parts_tray_base", (0, 0, 0.018), (0.44, 0.36, 0.036), tray, 0.004)
    rim_verts = []
    rim_faces = []
    for x in (-0.207, 0.207):
        i = len(rim_verts)
        rim_verts.extend(((x - 0.003, -0.17, 0.037), (x + 0.003, -0.17, 0.037),
                          (x + 0.003, 0.17, 0.037), (x - 0.003, 0.17, 0.037)))
        rim_faces.append((i, i + 1, i + 2, i + 3))
    for y in (-0.167, 0.167):
        i = len(rim_verts)
        rim_verts.extend(((-0.21, y - 0.003, 0.037), (0.21, y - 0.003, 0.037),
                          (0.21, y + 0.003, 0.037), (-0.21, y + 0.003, 0.037)))
        rim_faces.append((i, i + 1, i + 2, i + 3))
    add_mesh("tray_pixel_rim", rim_verts, rim_faces, tray)
    # Alternador antigo, polia e parafusos.
    add_cylinder("alternator_housing", (-0.095, -0.045, 0.105), 0.070, 0.115, aluminum, 12, "Y")
    add_cylinder("alternator_pulley", (-0.095, -0.108, 0.105), 0.045, 0.016, iron, 12, "Y")
    add_cylinder("alternator_hub", (-0.095, -0.120, 0.105), 0.017, 0.012, brass, 8, "Y")
    # Filtro usado e conjunto de engrenagens soltas.
    add_cylinder("oil_filter_can", (0.105, 0.065, 0.096), 0.048, 0.095, rubber, 10)
    add_ring("small_engine_gear", (0.110, -0.082, 0.049), 0.052, 0.020, 0.018, brass, 10)
    add_ring("second_engine_gear", (0.010, 0.105, 0.051), 0.040, 0.015, 0.016, iron, 10)
    add_box("short_oily_hose", (0.014, -0.072, 0.083), (0.12, 0.026, 0.024), rubber)
    add_box("flat_bracket", (0.04, 0.12, 0.078), (0.11, 0.025, 0.014), aluminum)


def build_moto_parts():
    tray = material("motorcycle_parts_tray", (0.12, 0.135, 0.13), metallic=0.24)
    steel = material("motorcycle_oily_steel", (0.16, 0.18, 0.18), roughness=0.72, metallic=0.58)
    chrome = material("dull_chrome", (0.40, 0.40, 0.36), roughness=0.60, metallic=0.58)
    ceramic = material("spark_plug_ceramic", (0.55, 0.51, 0.42), roughness=0.72)
    rust = material("chain_rust", (0.29, 0.15, 0.085), roughness=0.78, metallic=0.34)
    add_box("moto_parts_tray", (0, 0, 0.018), (0.40, 0.26, 0.036), tray, 0.003)
    add_ring("rear_sprocket", (-0.095, -0.020, 0.041), 0.075, 0.026, 0.014, steel, 12)
    add_cylinder("sprocket_hub", (-0.095, -0.020, 0.053), 0.022, 0.025, chrome, 10)
    # Corrente curta em elos simplificados, mantendo baixo o total de vertices.
    chain_verts = []
    chain_faces = []
    for i in range(8):
        x = -0.015 + i * 0.024
        j = len(chain_verts)
        chain_verts.extend(((x - 0.0105, -0.103, 0.052), (x + 0.0105, -0.103, 0.052),
                            (x + 0.0105, -0.087, 0.052), (x - 0.0105, -0.087, 0.052)))
        chain_faces.append((j, j + 1, j + 2, j + 3))
    add_mesh("chain_pixel_links", chain_verts, chain_faces, rust)
    add_cylinder("spark_plug_body", (0.085, 0.060, 0.080), 0.018, 0.083, ceramic, 8)
    add_cylinder("spark_plug_hex", (0.085, 0.060, 0.116), 0.023, 0.018, chrome, 6)
    add_box("ignition_coil", (0.135, -0.035, 0.074), (0.060, 0.040, 0.044), steel, 0.004)
    add_cylinder("short_exhaust", (0.070, 0.090, 0.072), 0.026, 0.145, steel, 10, "X")
    add_cylinder("exhaust_tip", (0.147, 0.090, 0.072), 0.023, 0.018, chrome, 10, "X")


def build_open_wrench():
    steel = material("wrench_greased_steel", (0.31, 0.32, 0.30), roughness=0.69, metallic=0.60)
    dark = material("wrench_dark_grip", (0.14, 0.15, 0.14), roughness=0.90, metallic=0.12)
    # Silhueta de chave fixa com boca aberta na ponta direita.
    outline = [(-0.180, -0.020), (0.112, -0.020), (0.135, -0.040), (0.180, -0.040),
               (0.180, -0.023), (0.151, -0.010), (0.139, 0.0), (0.151, 0.010),
               (0.180, 0.023), (0.180, 0.040), (0.135, 0.040), (0.112, 0.020),
               (-0.180, 0.020)]
    add_extruded_polygon("open_end_spanner", outline, 0.10, steel)
    add_box("wrench_handle_wear", (-0.055, -0.051, 0.025), (0.115, 0.002, 0.013), dark)
    add_cylinder("handle_end_round", (-0.163, 0, 0.025), 0.020, 0.10, steel, 12, "Y")


def build_cross_wrench():
    steel = material("cross_wrench_dark_steel", (0.27, 0.29, 0.28), roughness=0.68, metallic=0.65)
    worn = material("cross_wrench_worn_edges", (0.38, 0.38, 0.34), roughness=0.74, metallic=0.52)
    add_box("cross_wrench_arm_a", (0, 0, 0.025), (0.40, 0.038, 0.05), steel, 0.004)
    add_box("cross_wrench_arm_b", (0, 0, 0.025), (0.038, 0.40, 0.05), steel, 0.004)
    add_cylinder("cross_wrench_hub", (0, 0, 0.026), 0.042, 0.052, worn, 10)
    # Puntas de soquete rasas para sugerir encaixes de porcas.
    for x, y in ((0.166, 0), (-0.166, 0), (0, 0.166), (0, -0.166)):
        add_cylinder("socket_tip", (x, y, 0.026), 0.030, 0.048, steel, 8)


def build_toolbox():
    red = material("accordion_toolbox_faded_red", (0.40, 0.075, 0.055), roughness=0.67, metallic=0.23)
    dark = material("toolbox_dark_steel", (0.13, 0.14, 0.13), roughness=0.76, metallic=0.55)
    iron = material("toolbox_latch_metal", (0.39, 0.37, 0.31), roughness=0.64, metallic=0.55)
    add_box("toolbox_lower_body", (0, 0, 0.075), (0.50, 0.24, 0.15), red, 0.008)
    add_box("toolbox_lid", (0, 0, 0.164), (0.50, 0.24, 0.032), red, 0.006)
    # Frentes sanfonadas e gavetas sobrepostas.
    for z in (0.045, 0.083, 0.121):
        add_box("drawer_face", (0, -0.123, z), (0.455, 0.010, 0.031), red)
        add_box("drawer_pull", (0, -0.132, z), (0.075, 0.010, 0.009), iron)
    for x in (-0.19, 0.19):
        add_box("side_carry_handle_mount", (x, -0.132, 0.095), (0.035, 0.018, 0.048), dark)
    add_box("handle_left_post", (-0.072, 0.005, 0.211), (0.022, 0.025, 0.046), dark)
    add_box("handle_right_post", (0.072, 0.005, 0.211), (0.022, 0.025, 0.046), dark)
    add_box("top_handle", (0, 0.005, 0.232), (0.165, 0.025, 0.016), dark)
    add_box("front_latch", (0, -0.135, 0.159), (0.040, 0.016, 0.034), iron)


BUILDERS = {
    "item_pilhas": build_batteries,
    "item_garrafa_agua": build_water_bottle,
    "item_remedios": build_medicine_box,
    "item_gasolina": build_gas_can,
    "item_pecas_carro": build_car_parts,
    "item_pecas_moto": build_moto_parts,
    "item_chave_boca": build_open_wrench,
    "item_chave_roda": build_cross_wrench,
    "item_caixa_ferramentas": build_toolbox,
}


def export_item(name):
    clear_scene_objects()
    PARTS.clear()
    builder = BUILDERS[name]
    builder()
    obj = join_and_normalize(name)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    path = OUT / (name + ".glb")
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True,
                              export_yup=True, export_apply=True, export_image_format="AUTO")
    PREVIEW_DATA.append((name, obj.data.copy(), [slot.material for slot in obj.material_slots]))
    print("EXPORTED", path)


def preview_scene():
    clear_scene_objects()
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 24
    scene.render.resolution_x = 1500
    scene.render.resolution_y = 1100
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.render.filepath = str(PREVIEW)
    scene.world.color = (0.025, 0.035, 0.055)
    world_nodes = scene.world
    world_nodes.use_nodes = True
    world_nodes.node_tree.nodes["Background"].inputs["Color"].default_value = (0.018, 0.026, 0.045, 1.0)
    world_nodes.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.28
    floor_mat = material("preview_plinth_wet_concrete", (0.16, 0.19, 0.22), roughness=0.78)
    label_mat = material("preview_label_cream", (0.72, 0.67, 0.52), roughness=0.88)
    spacing = 1.18
    for i, (name, mesh, mats) in enumerate(PREVIEW_DATA):
        row, col = divmod(i, 3)
        x = (col - 1) * spacing
        y = (1 - row) * spacing
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, y, -0.07))
        plinth = bpy.context.object
        plinth.name = "preview_only_display_block"
        plinth.dimensions = (0.94, 0.88, 0.12)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        plinth.data.materials.append(floor_mat)
        item = bpy.data.objects.new(name + "_preview", mesh.copy())
        scene.collection.objects.link(item)
        for m in mats:
            item.data.materials.append(m)
        item.location = (x, y, 0.0)
        item.scale = (2.0, 2.0, 2.0)
        bpy.ops.object.text_add(location=(x, y - 0.38, 0.002))
        label = bpy.context.object
        label.name = "preview_only_item_label"
        label.data.body = name.replace("item_", "").replace("_", " ").upper()
        label.data.align_x = "CENTER"
        label.data.size = 0.075
        label.data.extrude = 0.0
        label.data.materials.append(label_mat)
    bpy.ops.object.light_add(type="AREA", location=(1.8, -3.2, 6.4))
    key = bpy.context.object
    key.data.energy = 900
    key.data.shape = "DISK"
    key.data.size = 5.0
    key.rotation_euler = (Vector((0.0, 0.0, 0.1)) - key.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.object.light_add(type="AREA", location=(-4.0, 2.8, 3.5))
    fill = bpy.context.object
    fill.data.energy = 430
    fill.data.color = (0.34, 0.48, 0.75)
    fill.data.size = 4.0
    fill.rotation_euler = (Vector((0.0, 0.0, 0.1)) - fill.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.object.camera_add(location=(6.7, -9.5, 10.2))
    camera = bpy.context.object
    camera.rotation_euler = (Vector((0.0, 0.0, 0.05)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 5.5
    scene.camera = camera
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", PREVIEW)


def audit_glb(name):
    path = OUT / (name + ".glb")
    data = path.read_bytes()
    json_length = struct.unpack_from("<I", data, 12)[0]
    gltf = json.loads(data[20:20 + json_length])
    vertex_count = sum(accessor.get("count", 0) for accessor in gltf.get("accessors", [])
                       if accessor.get("type") == "VEC3" and accessor.get("componentType") == 5126
                       and accessor.get("name", "").lower() == "position")
    if vertex_count == 0:
        # Exporters may omit accessor names. Sum unique POSITION accessors used by mesh primitives.
        indices = {primitive["attributes"]["POSITION"] for mesh in gltf.get("meshes", [])
                   for primitive in mesh.get("primitives", [])}
        vertex_count = sum(gltf["accessors"][idx]["count"] for idx in indices)
    images = gltf.get("images", [])
    samplers = gltf.get("samplers", [])
    embedded = sum("bufferView" in image for image in images)
    external = sum("uri" in image for image in images)
    nearest = bool(samplers) and all(s.get("magFilter", 9729) == 9728 and
                                     s.get("minFilter", 9987) in (9728, 9984)
                                     for s in samplers)
    print("AUDIT", name, "accessor_vertices", vertex_count, "images", embedded,
          "external_images", external, "nearest", nearest)
    if vertex_count > 600 or not nearest or embedded == 0 or external:
        raise RuntimeError(f"{name}: GLB texture embedding or vertex budget check failed")


if __name__ == "__main__":
    IMAGE = pixel_image()
    for item_name in BUILDERS:
        export_item(item_name)
    for item_name in BUILDERS:
        audit_glb(item_name)
    preview_scene()

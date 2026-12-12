#!/usr/bin/env python3
"""Otimiza modelos .glb gerados por IA (veiculos e personagens) para o padrao CITY HELL 2.5D Hi-Bit.

Uso:
  blender -b --python tools/blender/process_ai_assets.py -- [corsa|uno|moto|roderick|loren|crawler|all]
"""

import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.abspath(os.path.join(HERE, "..", "..", "assets", "raw", "sf3d"))
OUT_DIR = os.path.abspath(os.path.join(HERE, "..", "..", "assets", "models"))

VEHICLES = {
    "corsa": dict(raw="corsa_raw.glb", out="car_corsa.glb", length=3.74, target_tris=4800, tex_size=512, auto_front="low"),
    "uno": dict(raw="uno_raw.glb", out="car_uno.glb", length=3.64, target_tris=4800, tex_size=512, auto_front="low"),
    "moto": dict(raw="moto_raw.glb", out="motorcycle.glb", length=2.05, target_tris=3200, tex_size=512, auto_front="high"),
}

CHARACTERS = {
    "roderick": dict(raw="roderick_raw.glb", out="roderick_v4.glb", height=1.80, target_tris=6500, tex_size=512),
    "loren": dict(raw="loren_raw.glb", out="loren.glb", height=1.70, target_tris=6500, tex_size=512),
    "crawler": dict(raw="crawler_raw.glb", out="enemy_crawler.glb", height=1.78, target_tris=6000, tex_size=512),
}


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_mesh_objects():
    return [o for o in bpy.data.objects if o.type == "MESH"]


def world_bounds(objs):
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        for v in o.bound_box:
            p = o.matrix_world @ Vector(v)
            for i in range(3):
                mn[i] = min(mn[i], p[i])
                mx[i] = max(mx[i], p[i])
    return mn, mx


def join_and_clean(objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


def decimate_mesh(obj, target_tris):
    poly_count = len(obj.data.polygons)
    if poly_count <= target_tris:
        return
    ratio = max(0.05, min(1.0, float(target_tris) / float(poly_count)))
    mod = obj.modifiers.new("DecimateHiBit", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = ratio
    mod.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)


def prepare_textures(tex_size):
    for img in bpy.data.images:
        if img.size[0] > tex_size or img.size[1] > tex_size:
            img.scale(tex_size, tex_size)
        img.pack()
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "TEX_IMAGE":
                node.interpolation = "Closest"
            elif node.type == "BSDF_PRINCIPLED":
                # Evita brilho plastico PBR sob o shader hi-bit
                if not node.inputs["Roughness"].is_linked:
                    node.inputs["Roughness"].default_value = max(0.68, node.inputs["Roughness"].default_value)


def export_glb(out_path):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_animations=True,
    )


def process_vehicle(name, cfg):
    raw_path = os.path.join(RAW_DIR, cfg["raw"])
    if not os.path.exists(raw_path):
        print(f"[skip] {name}: {raw_path} nao encontrado")
        return False

    clear_scene()
    bpy.ops.import_scene.gltf(filepath=raw_path)
    meshes = get_mesh_objects()
    if not meshes:
        raise RuntimeError(f"Sem malhas em {raw_path}")

    obj = join_and_clean(meshes)
    obj.name = f"vehicle_{name}"

    # Alinha eixo principal ao eixo X via PCA
    obj.rotation_mode = "XYZ"
    pts = np.array([v.co[:] for v in obj.data.vertices])
    xy = pts[:, :2] - pts[:, :2].mean(axis=0)
    vals, vecs = np.linalg.eigh(np.cov(xy.T))
    major = vecs[:, np.argmax(vals)]
    angle = math.atan2(major[1], major[0])
    obj.rotation_euler = (0.0, 0.0, -angle)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)

    # Garante frente no +X (capo mais baixo nos carros; guidao mais alto na moto)
    pts2 = np.array([v.co[:] for v in obj.data.vertices])
    z_pos = pts2[pts2[:, 0] > np.percentile(pts2[:, 0], 80), 2].mean()
    z_neg = pts2[pts2[:, 0] < np.percentile(pts2[:, 0], 20), 2].mean()
    need_flip = (z_pos > z_neg) if cfg["auto_front"] == "low" else (z_pos < z_neg)
    if need_flip:
        obj.rotation_euler = (0.0, 0.0, math.pi)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)

    # Escala real e pivo no chao (z = 0)
    mn, mx = world_bounds([obj])
    cur_len = max(0.001, mx.x - mn.x)
    scale = cfg["length"] / cur_len
    obj.scale = (scale, scale, scale)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    mn, mx = world_bounds([obj])
    cx = (mn.x + mx.x) * 0.5
    cy = (mn.y + mx.y) * 0.5
    obj.location = (-cx, -cy, -mn.z)
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)

    decimate_mesh(obj, cfg["target_tris"])
    bpy.ops.object.shade_flat()
    prepare_textures(cfg["tex_size"])

    out_path = os.path.join(OUT_DIR, cfg["out"])
    export_glb(out_path)
    mn, mx = world_bounds([obj])
    print(f"[ok] {name} -> {out_path} | tris={len(obj.data.polygons)} | size=({mx.x-mn.x:.2f}, {mx.y-mn.y:.2f}, {mx.z-mn.z:.2f})")
    return True


def process_character(name, cfg):
    raw_path = os.path.join(RAW_DIR, cfg["raw"])
    if not os.path.exists(raw_path):
        print(f"[skip] {name}: {raw_path} nao encontrado")
        return False

    clear_scene()
    bpy.ops.import_scene.gltf(filepath=raw_path)
    meshes = get_mesh_objects()
    if not meshes:
        raise RuntimeError(f"Sem malhas em {raw_path}")

    armatures = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    if armatures:
        # Modelo ja rigado (ex.: Mixamo/Meshy): preserva esqueleto e animacoes, ajusta altura e pivo
        root = armatures[0]
        mn, mx = world_bounds(meshes)
        cur_h = max(0.001, mx.z - mn.z)
        s = cfg["height"] / cur_h
        root.scale = (root.scale.x * s, root.scale.y * s, root.scale.z * s)
        bpy.context.view_layer.update()
        mn, mx = world_bounds(meshes)
        cx = (mn.x + mx.x) * 0.5
        cy = (mn.y + mx.y) * 0.5
        root.location = (root.location.x - cx, root.location.y - cy, root.location.z - mn.z)
        prepare_textures(cfg["tex_size"])
    else:
        obj = join_and_clean(meshes)
        obj.name = f"char_{name}"
        mn, mx = world_bounds([obj])
        cur_h = max(0.001, mx.z - mn.z)
        s = cfg["height"] / cur_h
        obj.scale = (s, s, s)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        mn, mx = world_bounds([obj])
        obj.location = (-(mn.x + mx.x) * 0.5, -(mn.y + mx.y) * 0.5, -mn.z)
        bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
        decimate_mesh(obj, cfg["target_tris"])
        prepare_textures(cfg["tex_size"])

    out_path = os.path.join(OUT_DIR, cfg["out"])
    export_glb(out_path)
    print(f"[ok] {name} -> {out_path} | rigged={bool(armatures)}")
    return True


def main():
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else ["all"]
    targets = args if args else ["all"]
    if "all" in targets:
        targets = list(VEHICLES.keys()) + list(CHARACTERS.keys())
    for t in targets:
        if t in VEHICLES:
            process_vehicle(t, VEHICLES[t])
        elif t in CHARACTERS:
            process_character(t, CHARACTERS[t])
        else:
            print(f"[warn] alvo desconhecido: {t}")


if __name__ == "__main__":
    main()

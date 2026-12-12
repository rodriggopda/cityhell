"""Prévias do catalogo comercial por lado: frente, fundo, esquerda e direita.

Execucao: blender -b --factory-startup --python tools/blender/render_catalog_sides.py
Le os .glb base de assets/models/catalog_commercial/ (sem _lod1) e gera quatro imagens em
assets/models/catalog_commercial/preview_lados/.
"""
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / "assets" / "models" / "catalog_commercial"
OUT_DIR = MODEL_DIR / "preview_lados"
COLS = 6
SPACING_X = 6.0
SPACING_Y = 7.5
VIEWS = {
    "frente": Vector((0, -1, 0)),
    "fundo": Vector((0, 1, 0)),
    "esquerda": Vector((-1, 0, 0)),
    "direita": Vector((1, 0, 0)),
}


def import_models():
    models = []
    for path in sorted(MODEL_DIR.glob("*.glb")):
        if path.stem.endswith("_lod1"):
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(path))
        new = [o for o in bpy.data.objects if o not in before]
        meshes = [o for o in new if o.type == "MESH"]
        lo = Vector((1e9, 1e9, 1e9))
        hi = Vector((-1e9, -1e9, -1e9))
        for m in meshes:
            for corner in m.bound_box:
                w = m.matrix_world @ Vector(corner)
                lo = Vector([min(lo[i], w[i]) for i in range(3)])
                hi = Vector([max(hi[i], w[i]) for i in range(3)])
        size = max(hi[i] - lo[i] for i in range(3))
        center_xy = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
        empty = bpy.data.objects.new(path.stem + "_root", None)
        bpy.context.collection.objects.link(empty)
        for o in new:
            if o.parent is None:
                o.parent = empty
        empty["center"] = center_xy
        empty["fit"] = min(1.0, 4.2 / size)
        models.append((path.stem, empty, new))
        # chao: plano simples sob o modelo
        bpy.ops.mesh.primitive_plane_add(size=4.6, location=(0, 0, -0.045))
        tile = bpy.context.object
        tile.name = path.stem + "_tile"
        tile.parent = empty
        tile.matrix_parent_inverse = empty.matrix_world.inverted()
    return models


def place(models, fwd, right):
    rows = (len(models) - 1) // COLS + 1
    for i, (name, empty, parts) in enumerate(models):
        row, col = divmod(i, COLS)
        x_off = (col - (COLS - 1) / 2) * SPACING_X
        d_off = ((rows - 1) / 2 - row) * SPACING_Y
        pos = right * x_off + fwd * d_off
        empty.location = pos
        empty.scale = (empty["fit"],) * 3
        c = empty["center"]
        empty.location -= Vector((c[0], c[1], 0.0)) * empty["fit"]


def render_view(models, label, cam_dir):
    scene = bpy.context.scene
    fwd = -cam_dir
    right = fwd.cross(Vector((0, 0, 1))).normalized()
    place(models, fwd, right)
    bpy.ops.object.light_add(type="AREA", location=(4.0, -20.0, 30.0))
    key = bpy.context.object
    key.data.energy = 9000
    key.data.shape = "DISK"
    key.data.size = 18.0
    key.rotation_euler = (Vector((0, 0, 4)) - key.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.object.light_add(type="AREA", location=(-20, 10, 20))
    fill = bpy.context.object
    fill.data.energy = 4300
    fill.data.color = (0.42, 0.56, 0.78)
    fill.data.size = 14.0
    fill.rotation_euler = (Vector((0, 0, 3)) - fill.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.object.camera_add(location=cam_dir * 90 + Vector((0, 0, 45)))
    camera = bpy.context.object
    camera.rotation_euler = (Vector((0, 0, 3)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 46.0
    camera.data.clip_end = 500.0
    scene.camera = camera
    scene.render.filepath = str(OUT_DIR / f"preview_{label}.png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(key, do_unlink=True)
    bpy.data.objects.remove(fill, do_unlink=True)
    bpy.data.objects.remove(camera, do_unlink=True)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 24
    scene.render.resolution_x = 2400
    scene.render.resolution_y = 1600
    scene.render.image_settings.file_format = "PNG"
    world = bpy.data.worlds.new("preview_world")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.025, 0.038, 0.060, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.50
    models = import_models()
    for label, cam_dir in VIEWS.items():
        render_view(models, label, cam_dir)
        print("PREVIEW", label, OUT_DIR / f"preview_{label}.png")


if __name__ == "__main__":
    main()

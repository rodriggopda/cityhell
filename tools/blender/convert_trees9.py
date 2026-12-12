import bpy
import os
import math
import numpy as np
from mathutils import Vector

OBJ_PATH = "/home/rodrigo/Downloads/22-trees_9_obj/trees9.obj"
TEX_DIR = "/home/rodrigo/Downloads/22-trees_9_obj/Texture"
OUT_MODELS_DIR = "/home/rodrigo/Workstation/cityhell/assets/models"
WORK_TEX_DIR = "/tmp/cityhell_trees_rgba"
os.makedirs(WORK_TEX_DIR, exist_ok=True)

SPECS = [
    {
        "src_obj": "Walnut_L",
        "src_tex": "Walnut_L.jpg",
        "out_name": "tree_sibipiruna",
        "target_height": 5.8,
        "recolor_to_green": True,
        "fix_cyan_cell": False,
        "dist_soft": 0.16,
        "dist_hard": 0.10,
        "decimate_ratio": 1.0,
    },
    {
        "src_obj": "Bark___S",
        "src_tex": "Bark___S.jpg",
        "out_name": "tree_sibipiruna_small",
        "target_height": 4.6,
        "recolor_to_green": False,
        "fix_cyan_cell": True,
        "dist_soft": 0.13,
        "dist_hard": 0.08,
        "decimate_ratio": 1.0,
    },
    {
        "src_obj": "Bottom_T",
        "src_tex": "Bottom_T.jpg",
        "out_name": "tree_sibipiruna_tall",
        "target_height": 7.4,
        "recolor_to_green": False,
        "fix_cyan_cell": False,
        "dist_soft": 0.14,
        "dist_hard": 0.08,
        "decimate_ratio": 0.65,
    },
    {
        "src_obj": "Sonnerat",
        "src_tex": "Sonnerat.jpg",
        "out_name": "tree_sibipiruna_wide",
        "target_height": 5.6,
        "recolor_to_green": False,
        "fix_cyan_cell": False,
        "dist_soft": 0.06,
        "dist_hard": 0.035,
        "boost_leaf_green": False,
        "decimate_ratio": 1.0,
    },
]


def color_bleed_rgb(rgb, mask, passes=6):
    # Propaga a cor dos pixels opacos (mask=True) para vizinhos transparentes (elimina halos bege/preto!)
    out = rgb.copy()
    valid = mask.copy()
    for _ in range(passes):
        acc = np.zeros_like(out)
        cnt = np.zeros(valid.shape, dtype=np.float32)
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            shifted_v = np.roll(np.roll(valid, dy, axis=0), dx, axis=1)
            shifted_c = np.roll(np.roll(out, dy, axis=0), dx, axis=1)
            acc += shifted_c * shifted_v[:, :, None]
            cnt += shifted_v.astype(np.float32)
        fill = (~valid) & (cnt > 0.0)
        if not np.any(fill):
            break
        out[fill] = acc[fill] / cnt[fill, None]
        valid[fill] = True
    return out


def build_rgba_texture(spec):
    src_path = os.path.join(TEX_DIR, spec["src_tex"])
    dst_path = os.path.join(WORK_TEX_DIR, spec["out_name"] + "_tex.png")
    img = bpy.data.images.load(src_path, check_existing=False)
    w, h = img.size
    arr = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
    half_h = h // 2
    rgb_top = arr[half_h:, :, :3].copy()

    # Corrigir celula ciano anomala no topo do atlas Bark___S.jpg
    if spec.get("fix_cyan_cell"):
        cyan_mask = (rgb_top[:, :, 2] > 0.50) & (rgb_top[:, :, 0] < 0.48)
        rgb_top[cyan_mask, 0] = np.clip(rgb_top[cyan_mask, 0] * 0.75 + 0.16, 0.0, 1.0)
        rgb_top[cyan_mask, 1] = np.clip(rgb_top[cyan_mask, 1] * 0.85, 0.0, 1.0)
        rgb_top[cyan_mask, 2] = rgb_top[cyan_mask, 2] * 0.30

    gx = np.abs(np.diff(rgb_top, axis=1, prepend=rgb_top[:, :1, :])).sum(axis=2)
    gy = np.abs(np.diff(rgb_top, axis=0, prepend=rgb_top[:1, :, :])).sum(axis=2)
    grad = gx + gy
    flat = grad < 0.05
    is_black = rgb_top.max(axis=2) < 0.10

    alpha_top = np.ones((h - half_h, w), dtype=np.float32)
    alpha_top[is_black] = 0.0

    # Detectar cores de fundo dominantes nos pixels lisos (flat)
    flat_valid = flat & (~is_black)
    if flat_valid.sum() > 20:
        q = (rgb_top[flat_valid] * 18.0).round().astype(np.int32)
        codes = q[:, 0] * 400 + q[:, 1] * 20 + q[:, 2]
        vals, counts = np.unique(codes, return_counts=True)
        order = np.argsort(-counts)
        total_flat = float(flat_valid.sum())
        bg_colors = []
        for idx in order[:4]:
            if counts[idx] / total_flat > 0.06:
                c = vals[idx]
                r = (c // 400) / 18.0
                g = ((c // 20) % 20) / 18.0
                b = (c % 20) / 18.0
                bg_colors.append(np.array([r, g, b], dtype=np.float32))
        d_soft = spec["dist_soft"]
        d_hard = spec["dist_hard"]
        for bg in bg_colors:
            dist = np.linalg.norm(rgb_top - bg[None, None, :], axis=2)
            alpha_top[(dist < d_soft) & (grad < 0.18)] = 0.0
            alpha_top[dist < d_hard] = 0.0

    # Remover filetes escuros/pretos das bordas entre celulas do atlas (erosao leve de pixels escuros isolados)
    dark_edge = (rgb_top.max(axis=2) < 0.16) & (alpha_top > 0.5)
    alpha_top[dark_edge] = 0.0

    # Converter folhagem outonal (Walnut_L) para verde sibipiruna escuro e umido
    if spec.get("recolor_to_green"):
        r = rgb_top[:, :, 0]
        g = rgb_top[:, :, 1]
        b = rgb_top[:, :, 2]
        is_leaf = (r > b + 0.06) & (r > 0.20)
        new_r = np.where(is_leaf, np.clip(g * 0.44 + b * 0.14, 0.0, 1.0), r)
        new_g = np.where(is_leaf, np.clip(r * 0.54 + g * 0.30, 0.0, 1.0), g)
        new_b = np.where(is_leaf, np.clip(b * 0.52 + g * 0.16, 0.0, 1.0), b)
        rgb_top[:, :, 0] = new_r
        rgb_top[:, :, 1] = new_g
        rgb_top[:, :, 2] = new_b

    # Color bleed: preenche pixels transparentes com a cor da folha vizinha (zero franja bege ou preta!)
    opaque_mask = alpha_top > 0.5
    rgb_top = color_bleed_rgb(rgb_top, opaque_mask, passes=8)

    # Ajuste tonal Hi-Bit City Hell: desatura verde brilhante e baixa valor de folhas e casca
    # para responder claramente a luz e sombra sem parecer auto-iluminado
    luma_top = rgb_top[:, :, 0] * 0.299 + rgb_top[:, :, 1] * 0.587 + rgb_top[:, :, 2] * 0.114
    # Aproxima levemente do cinza-ardosia frio (desaturacao ~24%) e aprofunda contraste (gamma 1.35)
    rgb_top = rgb_top * 0.76 + luma_top[:, :, None] * 0.24
    rgb_top = np.power(np.clip(rgb_top, 0.0, 1.0), 1.35)
    # Tinge discretamente para verde urbano umido (evita amarelado/neon claro)
    rgb_top[:, :, 0] *= 0.50
    rgb_top[:, :, 1] *= 0.62
    rgb_top[:, :, 2] *= 0.58
    rgb_top = np.clip(rgb_top, 0.0, 0.42)

    bark_rgb = np.power(np.clip(arr[:half_h, :, :3], 0.0, 1.0), 1.30)
    bark_rgb[:, :, 0] *= 0.48
    bark_rgb[:, :, 1] *= 0.45
    bark_rgb[:, :, 2] *= 0.44
    arr[half_h:, :, :3] = rgb_top
    arr[half_h:, :, 3] = np.where(opaque_mask, 1.0, 0.0)
    arr[:half_h, :, :3] = np.clip(bark_rgb, 0.0, 0.40)
    arr[:half_h, :, 3] = 1.0

    # Garantir sRGB -> Blender salva PNG usando espaco da imagem (manter fiel ao original)
    out_img = bpy.data.images.new(spec["out_name"] + "_tex.png", width=w, height=h, alpha=True)
    out_img.pixels[:] = arr.flatten().tolist()
    out_img.filepath_raw = dst_path
    out_img.file_format = 'PNG'
    out_img.save()
    bpy.data.images.remove(img)
    opaque_pct = 100.0 * float(opaque_mask.sum()) / float(opaque_mask.size)
    print(f"TEX {spec['out_name']}: {w}x{h} leaf_opaque={opaque_pct:.1f}%")
    return dst_path


def apply_spherical_leaf_normals(mesh):
    # Suaviza normais das folhas (UV.y > 0.5) apontando para fora do centro da copa
    # Evita que cada card plano ganhe sombra preta dura ou risco de contorno 3D no meio da copa!
    uv = mesh.uv_layers.active.data
    leaf_verts = set()
    leaf_poly_idx = set()
    for p in mesh.polygons:
        avg_v = sum(uv[li].uv.y for li in p.loop_indices) / len(p.loop_indices)
        if avg_v > 0.5:
            leaf_poly_idx.add(p.index)
            for vi in p.vertices:
                leaf_verts.add(vi)
    if not leaf_verts:
        return
    center = Vector((0.0, 0.0, 0.0))
    for vi in leaf_verts:
        center += mesh.vertices[vi].co
    center /= float(len(leaf_verts))
    # Deslocamento minimo para manter lado sombreado e base da copa realmente escuros
    center.z -= 0.10

    # Definir smooth shading + custom split normals nos loops das folhas
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()
    loop_normals = []
    for p in mesh.polygons:
        is_leaf = p.index in leaf_poly_idx
        for li in p.loop_indices:
            v = mesh.vertices[mesh.loops[li].vertex_index]
            if is_leaf:
                d = (v.co - center)
                if d.length < 1e-4:
                    d = Vector((0.0, 0.0, 1.0))
                else:
                    d.normalize()
                # Normal radial fiel ao volume da copa (95% radial + 5% topo) para contraste forte luz/sombra
                n = (d * 0.95 + Vector((0.0, 0.0, 0.05))).normalized()
                loop_normals.append(n)
            else:
                loop_normals.append(v.normal.normalized())
    mesh.normals_split_custom_set(loop_normals)


def process_and_export():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.obj_import(filepath=OBJ_PATH)

    src_objs = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}

    for spec in SPECS:
        src = src_objs[spec["src_obj"]]
        tex_path = build_rgba_texture(spec)

        obj = src.copy()
        obj.data = src.data.copy()
        obj.name = spec["out_name"]
        bpy.context.scene.collection.objects.link(obj)

        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

        mesh = obj.data
        uv_layer = mesh.uv_layers.active.data
        for l in uv_layer:
            l.uv.y = 1.0 - l.uv.y

        zs = [v.co.z for v in mesh.vertices]
        min_z = min(zs)
        max_z = max(zs)
        h = max_z - min_z
        trunk_verts = [v.co for v in mesh.vertices if v.co.z < min_z + h * 0.12]
        if trunk_verts:
            cx = sum(v.x for v in trunk_verts) / len(trunk_verts)
            cy = sum(v.y for v in trunk_verts) / len(trunk_verts)
        else:
            cx = sum(v.co.x for v in mesh.vertices) / len(mesh.vertices)
            cy = sum(v.co.y for v in mesh.vertices) / len(mesh.vertices)

        scale = spec["target_height"] / max(h, 0.1)
        for v in mesh.vertices:
            v.co.x = (v.co.x - cx) * scale
            v.co.y = (v.co.y - cy) * scale
            v.co.z = (v.co.z - min_z) * scale - 0.08
        mesh.update()

        if spec["decimate_ratio"] < 0.99:
            mod = obj.modifiers.new("Decimate", 'DECIMATE')
            mod.ratio = spec["decimate_ratio"]
            bpy.ops.object.modifier_apply(modifier=mod.name)

        # Normais esfericas suaves nas folhas (estilo Breath of the Wild / toon limpo)
        apply_spherical_leaf_normals(obj.data)

        # Material glTF: ligacao DIRETA tex.Alpha -> bsdf.Alpha (obrigatorio para o glTF exportar o canal alpha!)
        mat = bpy.data.materials.new(spec["out_name"] + "_mat")
        mat.use_nodes = True
        mat.use_backface_culling = False
        nt = mat.node_tree
        nt.nodes.clear()
        out_n = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = 0.92
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.05
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(tex_path, check_existing=False)
        img.pack()
        tex_n.image = img
        tex_n.interpolation = 'Linear'
        nt.links.new(tex_n.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tex_n.outputs["Alpha"], bsdf.inputs["Alpha"])
        nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])

        obj.data.materials.clear()
        obj.data.materials.append(mat)

        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        out_glb = os.path.join(OUT_MODELS_DIR, spec["out_name"] + ".glb")
        bpy.ops.export_scene.gltf(
            filepath=out_glb,
            export_format='GLB',
            use_selection=True,
            export_apply=True,
            export_normals=True,
            export_materials='EXPORT',
            export_image_format='AUTO',
            export_yup=True,
        )
        print(f"EXPORTED {out_glb}: verts={len(obj.data.vertices)} polys={len(obj.data.polygons)}")


if __name__ == "__main__":
    process_and_export()

"""Build a small set of rain-soaked street trees matching the CITY HELL concept."""
import math
import random
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'assets' / 'models'
FOLIAGE_IMAGE = ROOT / 'assets' / 'textures' / 'foliage_pixel.png'


def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for material in list(bpy.data.materials):
        bpy.data.materials.remove(material)


def textured_material(name, color, image, roughness=0.9):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    output = nodes.new('ShaderNodeOutputMaterial')
    shader = nodes.new('ShaderNodeBsdfPrincipled')
    shader.inputs['Base Color'].default_value = (*color, 1.0)
    shader.inputs['Roughness'].default_value = roughness
    tex = nodes.new('ShaderNodeTexImage')
    tex.image = image
    tex.interpolation = 'Closest'
    mat.node_tree.links.new(tex.outputs['Color'], shader.inputs['Base Color'])
    mat.node_tree.links.new(shader.outputs['BSDF'], output.inputs['Surface'])
    return mat


def foliage_materials():
    source = bpy.data.images.load(str(FOLIAGE_IMAGE), check_existing=True)
    source.pack()
    shades = [(1.10, 1.28, 0.78), (1.30, 1.43, 0.86), (1.48, 1.48, 0.92),
              (0.95, 1.15, 0.68), (1.55, 1.40, 0.72)]
    result = []
    for i, tint in enumerate(shades):
        image = bpy.data.images.new('foliage tint %02d' % i,
                                    width=source.size[0], height=source.size[1], alpha=True)
        pixels = list(source.pixels[:])
        for p in range(0, len(pixels), 4):
            pixels[p] *= tint[0]
            pixels[p + 1] *= tint[1]
            pixels[p + 2] *= tint[2]
        image.pixels = pixels
        image.pack()
        result.append(textured_material('leaf clump pixel %02d' % i,
                                        (1, 1, 1), image))
    return result


def bark_materials():
    image = bpy.data.images.new('wet bark pixels', width=32, height=32, alpha=True)
    pixels = []
    random.seed(810)
    for y in range(32):
        for x in range(32):
            stripe = (x // 3 + random.randrange(3)) % 5
            grain = random.uniform(0.72, 1.0)
            palette = ((.10, .065, .040), (.18, .115, .065), (.23, .15, .085),
                       (.13, .085, .05), (.27, .18, .10))
            c = palette[stripe]
            pixels.extend((c[0] * grain, c[1] * grain, c[2] * grain, 1.0))
    image.pixels = pixels
    image.pack()
    return textured_material('rain-dark grooved bark', (0.75, 0.75, 0.75), image, 0.98)


def cone_between(name, start, end, radius_start, radius_end, material, vertices=12):
    a, b = Vector(start), Vector(end)
    direction = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=radius_start,
                                    radius2=radius_end, depth=direction.length,
                                    location=(a + b) * 0.5)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = direction.to_track_quat('Z', 'Y')
    obj.data.materials.append(material)
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj


def leaf_clump(name, position, scale, material, seed):
    random.seed(seed)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1,
                                         location=position)
    obj = bpy.context.object
    obj.name = name
    for vert in obj.data.vertices:
        perturb = random.uniform(0.91, 1.09)
        vert.co *= perturb
        vert.co.x += random.uniform(-0.025, 0.025)
        vert.co.y += random.uniform(-0.025, 0.025)
        vert.co.z += random.uniform(-0.025, 0.025)
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj


def build_tree(variant):
    clear_scene()
    seed = variant['seed']
    random.seed(seed)
    greens = foliage_materials()
    bark = bark_materials()
    height = variant['height']
    half_width = variant['half_width']
    half_depth = variant['half_depth']
    crown_z = variant['crown_z']
    branch_start = height * 0.43
    crown_bottom = crown_z - 0.27
    trunk_bend = variant.get('bend', 0.12)

    # Small open soil cutout sits at ground level and stays well inside the trunk.
    soil_image = bpy.data.images.new('wet soil pixel map', width=16, height=16, alpha=True)
    random.seed(seed + 900)
    soil_pixels = []
    for _ in range(16 * 16):
        shade = random.uniform(.45, .9)
        soil_pixels.extend((.10 * shade, .085 * shade, .045 * shade, 1.0))
    soil_image.pixels = soil_pixels
    soil_image.pack()
    soil = textured_material('damp earth in sidewalk cutout',
                             (0.18, 0.17, 0.10), soil_image, 1.0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.42, depth=0.022,
                                        location=(0, 0, 0.008))
    bpy.context.object.name = 'round rain-dark soil opening'
    bpy.context.object.data.materials.append(soil)

    trunk_top = (trunk_bend, 0.02, branch_start)
    cone_between('tapered trunk lower', (0, 0, 0.02), trunk_top, .145, .092, bark, 14)
    cone_between('tapered trunk crown', trunk_top, (trunk_bend * 1.25, .025, crown_bottom),
                 .092, .054, bark, 12)
    for i in range(5):
        a = 2 * math.pi * i / 5 + random.uniform(-.12, .12)
        end = (math.cos(a) * .46, math.sin(a) * .42, .035)
        cone_between('surface root %02d' % i, (.01, 0, .12), end, .060, .015, bark, 9)

    # Layered branches radiate to the irregular, flattened canopy.
    branch_count = variant.get('branches', 7)
    anchors = []
    for i in range(branch_count):
        angle = 2 * math.pi * i / branch_count + random.uniform(-.16, .16)
        edge_scale = random.uniform(.70, .88)
        x = math.cos(angle) * half_width * edge_scale
        y = math.sin(angle) * half_depth * edge_scale
        tip = (x, y, crown_z + random.uniform(-.20, -.11))
        mid = (x * .48 + trunk_top[0] * .52, y * .48, branch_start + .12)
        cone_between('main crown limb %02d' % i, trunk_top, mid, .060, .039, bark, 10)
        cone_between('outer crown limb %02d' % i, mid, tip, .039, .014, bark, 9)
        fork = (x * .86, y * .86, tip[2] + random.uniform(.025, .055))
        cone_between('fine branch fork %02d' % i, mid, fork, .025, .008, bark, 8)
        anchors.extend((tip, fork))

    # Larger foliage lobes merge into a broad crown, with finer textured masses
    # tucked between them instead of a crown made from isolated beads.
    for i in range(9):
        angle = math.tau * i / 9 + random.uniform(-.12, .12)
        radial = random.uniform(.52, .67)
        x = math.cos(angle) * half_width * radial
        y = math.sin(angle) * half_depth * radial
        z = crown_z + random.uniform(-.10, .02)
        sx = random.uniform(.72, .92)
        leaf_clump('broad canopy lobe %02d' % i, (x, y, z),
                   (sx, sx * random.uniform(.70, .88), sx * .22),
                   greens[random.choice((0, 1, 2, 3))], seed * 3000 + i)
    for i in range(4):
        x = random.uniform(-.35, .35) * half_width
        y = random.uniform(-.32, .32) * half_depth
        z = crown_z + random.uniform(.02, .13)
        sx = random.uniform(.72, .90)
        leaf_clump('upper canopy lobe %02d' % i, (x, y, z),
                   (sx, sx * .78, sx * .20), greens[(i + 1) % 4], seed * 4000 + i)

    # Mid-sized masses soften joins and fill canopy openings.
    count = variant.get('clumps', 58)
    for i in range(count):
        angle = random.random() * math.tau
        radial = math.sqrt(random.random())
        x = math.cos(angle) * half_width * 0.92 * radial
        y = math.sin(angle) * half_depth * 0.90 * radial
        z = crown_z - .06 + (1.0 - radial) * .10 + random.uniform(-.10, .10)
        edge = 1.0 - radial
        sx = random.uniform(.26, .40) * (0.82 + edge * .30)
        sy = sx * random.uniform(.74, 1.05)
        # Godot's street placement scales vertical 5x more than horizontal.
        # Compensate here so the individual foliage masses stay rounded in game.
        sz = sx * random.uniform(.17, .24)
        color_index = random.choices(range(5), weights=(22, 24, 20, 20, 14))[0]
        leaf_clump('foliage mass %03d' % i, (x, y, z), (sx, sy, sz),
                   greens[color_index], seed * 1000 + i)

    # Sunlit leaf tips in small groups echo the yellow green canopy in the concept.
    for i in range(64):
        angle = random.random() * math.tau
        radial = random.uniform(.45, .98)
        x = math.cos(angle) * half_width * radial
        y = math.sin(angle) * half_depth * radial
        z = crown_z + random.uniform(-.06, .08)
        mat = greens[4] if i % 4 == 0 else greens[2]
        size = random.uniform(.075, .12)
        leaf_clump('highlight leaf group %02d' % i, (x, y, z),
                   (size, size * .60, size * .14), mat, seed * 2000 + i)

    # Bake the intended street scale into each asset. The current Godot helper
    # uses this argument for collision bounds and leaves the imported scene unscaled.
    root = bpy.data.objects.new('tree scale root', None)
    bpy.context.collection.objects.link(root)
    children = [obj for obj in bpy.context.scene.objects if obj != root]
    for obj in children:
        world = obj.matrix_world.copy()
        obj.parent = root
        obj.matrix_world = world
    root.scale = (variant['xy_scale'], variant['xy_scale'], variant['z_scale'])

    bpy.ops.object.select_all(action='SELECT')
    bpy.context.view_layer.objects.active = root
    path = OUT / variant['file']
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB',
                              use_selection=True, export_yup=True,
                              export_image_format='AUTO')
    print('EXPORTED', path)


VARIANTS = [
    {'file': 'tree_sibipiruna.glb', 'height': 1.48, 'half_width': 2.70,
     'half_depth': 1.82, 'crown_z': 1.32, 'branches': 8, 'clumps': 66, 'seed': 31,
     'bend': .16, 'xy_scale': .80, 'z_scale': 2.90},
    {'file': 'tree_sibipiruna_small.glb', 'height': 1.30, 'half_width': 1.72,
     'half_depth': 1.35, 'crown_z': 1.16, 'branches': 6, 'clumps': 54, 'seed': 57,
     'bend': -.08, 'xy_scale': .80, 'z_scale': 2.55},
    {'file': 'tree_sibipiruna_tall.glb', 'height': 1.92, 'half_width': 1.82,
     'half_depth': 1.32, 'crown_z': 1.63, 'branches': 7, 'clumps': 62, 'seed': 83,
     'bend': .10, 'xy_scale': .94, 'z_scale': 2.98},
    {'file': 'tree_sibipiruna_wide.glb', 'height': 1.48, 'half_width': 3.10,
     'half_depth': 1.95, 'crown_z': 1.32, 'branches': 9, 'clumps': 74, 'seed': 109,
     'bend': -.12, 'xy_scale': .85, 'z_scale': 2.88},
]


OUT.mkdir(parents=True, exist_ok=True)
for variant in VARIANTS:
    build_tree(variant)

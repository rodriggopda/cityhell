import bpy
import math
import random
from mathutils import Vector
from pathlib import Path

ROOT = Path('/Users/rodrigo/.gemini/antigravity/scratch/city-hell-3d-pixel')
OUT = ROOT / 'assets' / 'models'
random.seed(43)


def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for block in bpy.data.materials:
        bpy.data.materials.remove(block)


def material(name, color, roughness=0.85, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    nodes = mat.node_tree.nodes
    bsdf = next((node for node in nodes if node.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is None:
        bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    output = next((node for node in nodes if node.type == 'OUTPUT_MATERIAL'), None)
    if output is None:
        output = nodes.new('ShaderNodeOutputMaterial')
    if not bsdf.outputs['BSDF'].is_linked:
        mat.node_tree.links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metallic
    return mat


def assign(obj, mat):
    obj.data.materials.append(mat)
    return obj


def cube(name, loc, dims, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign(obj, mat)
    if bevel:
        mod = obj.modifiers.new('small worn edges', 'BEVEL')
        mod.width = bevel
        mod.segments = 1
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return obj


def ico(name, loc, scale, mat, deform=0.12, subdivisions=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdivisions, radius=1, location=loc)
    obj = bpy.context.object
    obj.name = name
    for vert in obj.data.vertices:
        amount = random.uniform(1.0 - deform, 1.0 + deform)
        vert.co *= amount
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign(obj, mat)
    for face in obj.data.polygons:
        face.use_smooth = False
    return obj


def cylinder_between(name, start, end, radius, mat, verts=7, radius2=None):
    a, b = Vector(start), Vector(end)
    delta = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=radius, radius2=radius if radius2 is None else radius2,
                                    depth=delta.length, location=(a + b) * 0.5)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = delta.to_track_quat('Z', 'Y')
    assign(obj, mat)
    for face in obj.data.polygons:
        face.use_smooth = False
    return obj


def tube_path(name, points, mat, radius=0.025, resolution=1):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.resolution_u = 1
    curve.bevel_depth = radius
    curve.bevel_resolution = resolution
    spline = curve.splines.new('POLY')
    spline.points.add(len(points) - 1)
    for p, co in zip(spline.points, points):
        p.co = (*co, 1.0)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    assign(obj, mat)
    return obj


def export_model(filename):
    bpy.ops.object.select_all(action='SELECT')
    bpy.context.view_layer.objects.active = bpy.context.selected_objects[0]
    filepath = OUT / filename
    bpy.ops.export_scene.gltf(filepath=str(filepath), export_format='GLB', use_selection=True, export_yup=True)
    print('EXPORTED', filepath)


def build_tree():
    clear_scene()
    concrete = material('wet weathered concrete', (0.27, 0.30, 0.28))
    concrete_lit = material('concrete edge', (0.37, 0.39, 0.35))
    soil = material('dark damp soil', (0.12, 0.13, 0.10))
    bark = material('sibipiruna bark', (0.19, 0.14, 0.10))
    bark_lit = material('bark ridges', (0.30, 0.22, 0.14))
    greens = [material('olive foliage %d' % i, c) for i, c in enumerate(((0.15, 0.20, 0.11), (0.22, 0.27, 0.13), (0.29, 0.32, 0.15)))]
    yellow = material('subtle burnt yellow flowers', (0.53, 0.39, 0.13))
    cube('square concrete planter', (0, 0, 0.14), (1.25, 1.25, 0.28), concrete, 0.035)
    cube('planter top rim', (0, 0, 0.30), (1.29, 1.29, 0.06), concrete_lit, 0.025)
    cube('soil surface', (0, 0, 0.34), (1.13, 1.13, 0.035), soil, 0.01)
    # Low polygon trunk with a slight lean and visible root flares.
    cylinder_between('main trunk lower', (0, 0, .34), (.02, -.01, 1.35), .19, bark, 8, .15)
    cylinder_between('main trunk middle', (.02, -.01, 1.30), (.10, .02, 2.35), .15, bark, 8, .11)
    cylinder_between('main trunk crown', (.10, .02, 2.30), (.04, .02, 3.15), .11, bark, 7, .08)
    for i, angle in enumerate((0, math.pi / 2, math.pi, math.pi * 1.5)):
        dx, dy = math.cos(angle), math.sin(angle)
        cylinder_between('root flare %d' % i, (.0, .0, .38), (dx * .42, dy * .42, .32), .09, bark, 6, .025)
    # Three large split branches, plus short forks into the crown.
    branch_tips = [(-.78, -.10, 3.72), (.08, -.68, 3.84), (.76, .02, 3.75)]
    branch_starts = [(.05, .02, 2.36), (.08, .02, 2.58), (.10, .02, 2.48)]
    for i, (start, tip) in enumerate(zip(branch_starts, branch_tips)):
        cylinder_between('main branch %d' % i, start, tip, .085, bark, 7, .035)
        fork = (tip[0] + (-.25 if i == 0 else .25), tip[1] + .12, tip[2] + .36)
        cylinder_between('fork %d' % i, (tip[0] * .72 + start[0] * .28, tip[1] * .72 + start[1] * .28, tip[2] - .25), fork, .045, bark_lit, 6, .018)
    # Ten irregular ico-sphere leaf masses, deliberately organic rather than blocky.
    crowns = [
        (-.77, -.10, 3.55, (.58, .58, .53)), (-.37, -.42, 3.88, (.62, .55, .54)),
        (.22, -.48, 3.82, (.62, .58, .57)), (.74, -.15, 3.57, (.56, .60, .52)),
        (-.70, .40, 3.78, (.60, .56, .54)), (-.18, .42, 4.08, (.63, .58, .56)),
        (.42, .42, 3.88, (.60, .58, .54)), (.02, -.06, 4.28, (.65, .61, .54)),
        (-.45, .02, 3.39, (.55, .54, .49)), (.53, -.05, 3.43, (.55, .55, .48)),
    ]
    for i, (x, y, z, scale) in enumerate(crowns):
        ico('leaf cluster %02d' % i, (x, y, z), scale, greens[i % 3], .14, 2)
    # A few tiny warm flecks, sparse and integrated into the canopy.
    for i, (x, y, z) in enumerate(((-.71, -.48, 3.80), (.31, -.88, 3.96), (.86, .12, 3.81), (-.13, .72, 4.08), (.49, .57, 4.19))):
        ico('burnt yellow leaf fleck %d' % i, (x, y, z), (.10, .08, .07), yellow, .08, 1)
    export_model('tree_sibipiruna.glb')


def build_dumpster():
    clear_scene()
    body = material('petrol green grey metal', (0.16, 0.25, 0.24), 0.72, 0.45)
    edge = material('worn metal edges', (0.28, 0.34, 0.31), 0.7, 0.5)
    inside = material('dark bin interior', (0.08, 0.11, 0.11), 0.95, 0.1)
    rust = material('old rust', (0.31, 0.17, 0.10), 0.9, 0.12)
    rubber = material('wheel rubber', (0.045, 0.05, 0.05), 0.95, 0.0)
    bagmat = [material('dark trash bag', (0.075, 0.09, 0.085)), material('bag folds', (0.12, 0.14, 0.13))]
    # Body target: about 1.6 x 1.05 x 1.3 m, with its lowest tire at Z=0.
    cube('bin bottom', (0, 0, .27), (1.55, .98, .10), body, .02)
    cube('front wall', (0, -.47, .74), (1.55, .07, .95), body, .025)
    cube('back wall', (0, .47, .74), (1.55, .07, .95), body, .025)
    cube('left wall', (-.74, 0, .74), (.07, .90, .95), body, .025)
    cube('right wall', (.74, 0, .74), (.07, .90, .95), body, .025)
    cube('interior floor', (0, 0, .34), (1.38, .78, .035), inside)
    cube('front upper rim', (0, -.49, 1.23), (1.62, .07, .08), edge, .015)
    cube('back upper rim', (0, .49, 1.23), (1.62, .07, .08), edge, .015)
    cube('left upper rim', (-.77, 0, 1.23), (.07, .92, .08), edge, .015)
    cube('right upper rim', (.77, 0, 1.23), (.07, .92, .08), edge, .015)
    # Exterior ribs, hinges, handles and understated rust wear.
    for i, x in enumerate((-.59, -.30, 0, .30, .59)):
        cube('front reinforcing rib %d' % i, (x, -.516, .75), (.035, .025, .83), edge, .008)
        cube('back reinforcing rib %d' % i, (x, .516, .75), (.035, .025, .83), edge, .008)
    for x in (-.52, .52):
        cube('lid hinge', (x, .50, 1.18), (.14, .08, .12), rust, .01)
    cube('front hand grip', (0, -.56, .98), (.32, .035, .06), edge, .01)
    for i, (x, z) in enumerate(((-.66, .62), (-.35, .45), (.37, .91), (.64, .58), (.12, .54))):
        cube('rust streak %d' % i, (x, -.515, z), (.025, .012, .14 if i % 2 else .10), rust, .003)
    # Slanted, partly open lid.
    lid = cube('partly open slanted lid', (0, .14, 1.30), (1.65, .78, .055), edge, .02)
    lid.rotation_euler[0] = math.radians(-12)
    cube('lid edge lip', (0, -.24, 1.38), (1.62, .055, .04), edge, .01)
    # Four small wheels, one pair along each long side.
    for x in (-.58, .58):
        for y in (-.49, .49):
            bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=.105, depth=.065, location=(x, y, .105), rotation=(math.pi / 2, 0, 0))
            wheel = bpy.context.object
            wheel.name = 'small caster wheel'
            assign(wheel, rubber)
            bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=.035, depth=.07, location=(x, y, .105), rotation=(math.pi / 2, 0, 0))
            hub = bpy.context.object
            hub.name = 'wheel hub'
            assign(hub, edge)
    # Two crushed organic bags leaning against the bin side.
    for i, (loc, scale) in enumerate((((.94, -.22, .30), (.24, .22, .21)), ((1.02, .20, .30), (.25, .23, .21)))):
        bag = ico('crumpled trash bag %d' % i, loc, scale, bagmat[0], .28, 2)
        ico('bag fold %d' % i, (loc[0] - .06, loc[1] - .07, loc[2] + .09), (scale[0] * .45, scale[1] * .4, scale[2] * .27), bagmat[1], .22, 1)
        tube_path('tied bag top %d' % i, [(loc[0] - .04, loc[1], loc[2] + .20), (loc[0], loc[1] + .01, loc[2] + .28)], rust, .012, 1)
    export_model('dumpster.glb')


def build_bench():
    clear_scene()
    wood = [material('worn brown wood %d' % i, c, .92, 0.0) for i, c in enumerate(((.25, .16, .10), (.34, .23, .14), (.42, .30, .18)))]
    iron = material('dark cast iron', (.085, .095, .09), .76, .62)
    iron_edge = material('worn iron edges', (.18, .19, .17), .68, .55)
    rust = material('small rust marks', (.31, .16, .09), .88, .18)
    # Five timber slats total: three seat boards and two back boards.
    for i, y in enumerate((-.20, 0, .20)):
        board = cube('seat timber slat %d' % i, (0, y, .47), (1.72, .16, .055), wood[i % 3], .012)
        # Fine, low contrast wear lines on the top face.
        for j in range(3):
            x = -.55 + j * .48
            tube_path('seat grain %d %d' % (i, j), [(x, y - .03, .500), (x + .16, y - .025, .500)], wood[(i + 1) % 3], .0025, 1)
    for i, z in enumerate((.64, .78)):
        board = cube('back timber slat %d' % i, (0, .29, z), (1.72, .075, .12), wood[(i + 1) % 3], .012)
        board.rotation_euler[0] = math.radians(-11)
        tube_path('back grain %d' % i, [(-.50, .252, z + .02), (-.25, .252, z + .02)], wood[(i + 2) % 3], .0025, 1)
    # Ornate, compact cast iron side frames, mirrored at both ends.
    for side, x in enumerate((-.84, .84)):
        xname = 'left' if side == 0 else 'right'
        tube_path(xname + ' cast iron side frame', [
            (x, -.25, .035), (x, -.29, .16), (x, -.28, .43), (x, -.21, .49),
            (x, .19, .49), (x, .27, .54), (x, .28, .81),
        ], iron, .035, 2)
        tube_path(xname + ' rear iron leg', [(x, .28, .035), (x, .28, .38), (x, .25, .49)], iron, .032, 2)
        tube_path(xname + ' back support', [(x, .25, .48), (x, .29, .63), (x, .34, .81)], iron, .028, 2)
        tube_path(xname + ' front foot curl', [(x, -.28, .15), (x, -.30, .12), (x, -.29, .08), (x, -.29, .022)], iron_edge, .022, 2)
        cube(xname + ' front foot shoe', (x, -.25, .012), (.12, .12, .024), iron, .005)
        cube(xname + ' rear foot shoe', (x, .28, .012), (.12, .12, .024), iron, .005)
        # small decorative cast loops
        tube_path(xname + ' side loop', [(x, -.08, .21), (x, .10, .22), (x, .14, .34), (x, .02, .40), (x, -.08, .34), (x, -.08, .21)], iron_edge, .018, 2)
    # Crossbars under seat and back.
    cube('seat iron crossbar front', (0, -.23, .42), (1.52, .045, .045), iron)
    cube('seat iron crossbar rear', (0, .22, .42), (1.52, .045, .045), iron)
    cube('back iron crossbar', (0, .33, .58), (1.52, .045, .045), iron)
    for x in (-.80, .80):
        for y, z in ((-.20, .50), (0, .50), (.20, .50), (.29, .70), (.29, .84)):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=4, radius=.018, location=(x, y, z))
            bolt = bpy.context.object
            bolt.name = 'small iron rivet'
            assign(bolt, rust if random.random() < .25 else iron_edge)
    export_model('park_bench.glb')


OUT.mkdir(parents=True, exist_ok=True)
build_tree()
build_dumpster()
build_bench()

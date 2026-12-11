import bpy
import math
import random
from mathutils import Vector, Euler
from pathlib import Path

ROOT = Path('/Users/rodrigo/.gemini/antigravity/scratch/city-hell-3d-pixel')
OUT = ROOT / 'assets' / 'models'
random.seed(51)


def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for block in bpy.data.materials:
        bpy.data.materials.remove(block)


def material(name, color, roughness=0.88, metallic=0.0):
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


def cube(name, loc, dims, mat, bevel=0.0, rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dims
    obj.rotation_euler = rotation
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign(obj, mat)
    if bevel:
        mod = obj.modifiers.new('small worn corners', 'BEVEL')
        mod.width = bevel
        mod.segments = 1
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return obj


def ico(name, loc, scale, mat, deform=0.18, subdivisions=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdivisions, radius=1, location=loc)
    obj = bpy.context.object
    obj.name = name
    for vert in obj.data.vertices:
        vert.co *= random.uniform(1.0 - deform, 1.0 + deform)
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign(obj, mat)
    for face in obj.data.polygons:
        face.use_smooth = False
    return obj


def cylinder_between(name, start, end, radius, mat, verts=8, radius2=None):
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


def tube_path(name, points, mat, radius=0.012, resolution=1):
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


def face_mesh(name, vertices, faces, mat):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def export_model(filename):
    bpy.ops.object.select_all(action='SELECT')
    bpy.context.view_layer.objects.active = bpy.context.selected_objects[0]
    filepath = OUT / filename
    bpy.ops.export_scene.gltf(filepath=str(filepath), export_format='GLB', use_selection=True, export_yup=True)
    print('EXPORTED', filepath)


def make_bag_knot(name, x, y, z, mat):
    ico(name + ' tied neck', (x, y, z), (.035, .03, .035), mat, .08, 1)
    tube_path(name + ' twist', [(x, y, z + .012), (x + .018, y + .006, z + .032), (x + .028, y + .006, z + .045)], mat, .009, 1)


def build_trash_bags():
    clear_scene()
    bag_dark = material('damp black plastic', (.065, .075, .073), .95)
    bag_mid = material('creased grey plastic', (.12, .135, .13), .92)
    bag_lit = material('soft plastic fold', (.18, .19, .17), .88)
    carton = material('wet cardboard brown', (.29, .21, .14), .96)
    carton_edge = material('cardboard exposed edge', (.40, .29, .18), .95)
    carton_wet = material('dark wet carton stain', (.19, .16, .12), .98)
    ink = material('box interior shadow', (.12, .12, .10), .98)
    # Three soft, irregular bags. Their lowest faces touch the Z=0 ground plane.
    bags = [
        ('large bag', (-.19, -.08, .19), (.24, .23, .17), bag_dark),
        ('middle bag', (.03, .12, .17), (.225, .205, .15), bag_mid),
        ('small bag', (.24, -.10, .145), (.18, .18, .125), bag_dark),
    ]
    for name, loc, scale, mat in bags:
        ico(name, loc, scale, mat, .22, 2)
        make_bag_knot(name, loc[0] + .02, loc[1], loc[2] + scale[2] * .85, bag_mid)
        # A few low relief fold ridges, kept close to each bag surface.
        for i in range(2):
            x = loc[0] + random.uniform(-.12, .10)
            y = loc[1] - scale[1] * .82
            z = loc[2] + random.uniform(-.01, .055)
            tube_path(name + ' fold %d' % i, [(x - .025, y, z), (x, y - .006, z + .018), (x + .035, y, z + .012)], bag_lit, .006, 1)
    # A small battered open cardboard carton tipped on its side at the edge of the pile.
    pivot = Vector((.18, .20, .27))
    turn = Euler((math.radians(18), math.radians(-22), math.radians(16)), 'XYZ').to_matrix()
    group = []
    sx, sy, sz, thick = .30, .30, .34, .012
    def carton_piece(name, local_loc, dims, mat, local_rot=(0, 0, 0), bevel=0.0):
        loc = pivot + turn @ Vector(local_loc)
        rot = (turn @ Euler(local_rot, 'XYZ').to_matrix()).to_euler()
        obj = cube(name, loc, dims, mat, bevel, rot)
        group.append(obj)
        return obj
    # Bottom and four sides, leaving the top open.
    carton_piece('carton bottom', (0, 0, -sz/2), (sx, sy, thick), carton_wet, bevel=.003)
    carton_piece('carton left wall', (-sx/2 + thick/2, 0, 0), (thick, sy, sz), carton, bevel=.003)
    carton_piece('carton right wall', (sx/2 - thick/2, 0, 0), (thick, sy, sz), carton, bevel=.003)
    carton_piece('carton front wall', (0, -sy/2 + thick/2, 0), (sx, thick, sz), carton_edge, bevel=.003)
    carton_piece('carton rear wall', (0, sy/2 - thick/2, 0), (sx, thick, sz), carton, bevel=.003)
    # Torn, partly flattened flaps and dark damp patches.
    flap_rot = math.radians(18)
    carton_piece('creased carton flap A', (-.08, 0, sz/2), (.16, sy*.92, thick), carton_edge, (flap_rot, 0, math.radians(-8)), .002)
    carton_piece('creased carton flap B', (.09, .025, sz/2 - .015), (.16, sy*.76, thick), carton, (-flap_rot, 0, math.radians(13)), .002)
    carton_piece('wet carton patch', (0, -sy/2 - .003, -.025), (.09, .004, .09), carton_wet, bevel=.001)
    # Lift the carton group only enough to keep its corners at or just above the ground.
    bpy.context.view_layer.update()
    min_z = min((obj.matrix_world @ Vector(corner)).z for obj in group for corner in obj.bound_box)
    for obj in group:
        obj.location.z += max(0.0, -min_z)
    export_model('trash_bags.glb')


def build_ac_unit():
    clear_scene()
    shell = material('old petrol grey enamel', (.20, .27, .26), .82, .28)
    shell_edge = material('worn grey metal edges', (.31, .36, .33), .72, .4)
    grille = material('dark grille metal', (.075, .09, .085), .78, .55)
    fan = material('fan blades faded grey', (.20, .22, .20), .8, .42)
    rust = material('muted orange brown rust', (.30, .17, .105), .94, .12)
    dark = material('recessed fan shadow', (.035, .05, .048), .98, .08)
    # Body is 0.85 x 0.42 x 0.58 m. Blender Z=0 exports to glTF Y=0.
    cube('air conditioner cabinet', (0, 0, .29), (.85, .36, .58), shell, .025)
    # Front is Blender -Y, which becomes the visible +Z face in the Y-up GLB.
    cube('front face panel', (0, -.184, .29), (.79, .018, .52), shell_edge, .018)
    cube('fan dark recess', (0, -.201, .30), (.50, .012, .50), dark, .012)
    # Fan behind the protective grille, on the XZ plane.
    center_z = .30
    blade_shapes = [(.018, .00), (.18, .03), (.15, .085), (.07, .055)]
    for i, angle in enumerate((0, 2*math.pi/3, 4*math.pi/3)):
        pts=[]
        for x,z in blade_shapes:
            pts.append((x*math.cos(angle)-z*math.sin(angle), x*math.sin(angle)+z*math.cos(angle)))
        verts=[(x,-.211,center_z+z) for x,z in pts]
        face_mesh('fan blade %d' % i, verts, [(0,1,2,3)], fan)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=.034, depth=.025, location=(0, -.223, center_z), rotation=(math.pi/2,0,0))
    hub=bpy.context.object;hub.name='fan hub';assign(hub,shell_edge)
    # Circular outer guard plus narrow horizontal and vertical bars.
    bpy.ops.mesh.primitive_torus_add(major_radius=.225, minor_radius=.012, major_segments=16, minor_segments=4,
                                     location=(0,-.222,center_z), rotation=(math.pi/2,0,0))
    ring=bpy.context.object;ring.name='round fan guard rim';assign(ring,grille)
    radius=.205
    for i in range(-3,4):
        offset=i*radius/3
        chord=2*math.sqrt(max(0,radius*radius-offset*offset))
        if chord<.02: continue
        cube('fan horizontal guard bar %d' % i, (0,-.221,center_z+offset), (chord,.009,.009), grille)
        cube('fan vertical guard bar %d' % i, (offset,-.221,center_z), (.009,.009,chord), grille)
    # Muted rust spots and screw heads at the corners.
    for i,(x,z) in enumerate(((-.34,.48),(.31,.43),(-.30,.12),(.34,.16),(.22,.53))):
        cube('small front rust mark %d' % i, (x,-.198,z), (.035,.008,.055 if i%2 else .035), rust, .004)
    for x in (-.34,.34):
        for z in (.08,.50):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=4, radius=.018, location=(x,-.21,z))
            screw=bpy.context.object;screw.name='cabinet screw';assign(screw,grille)
    # Wall brackets sit on the Blender +Y rear face, mapped to glTF/Godot -Z.
    for x in (-.26,.26):
        cube('rear wall mounting rail', (x,.175,.31), (.075,.018,.46), shell_edge, .008)
        cube('rear bracket foot', (x,.13,.12), (.12,.12,.035), grille, .006)
        tube_path('rear diagonal bracket', [(x,.17,.16),(x,.135,.08),(x,.175,.055)], grille, .016, 1)
    cube('rear compressor access panel', (0,.187,.30), (.40,.012,.32), shell, .012)
    for i,z in enumerate((.20,.26,.34,.40)):
        cube('rear vent rib %d' % i, (0,.195,z), (.27,.008,.012), grille)
    export_model('ac_unit.glb')


def add_sign_text():
    bpy.ops.object.text_add(location=(0, -.055, 1.93), rotation=(math.pi/2,0,0))
    obj=bpy.context.object
    obj.name='worn PARE lettering'
    obj.data.body='PARE'
    obj.data.align_x='CENTER'
    obj.data.align_y='CENTER'
    obj.data.size=.092
    obj.data.extrude=.001
    obj.data.bevel_depth=.0005
    bpy.context.view_layer.objects.active=obj
    bpy.ops.object.convert(target='MESH')
    obj=bpy.context.object
    obj.name='worn PARE lettering mesh'
    return obj


def build_bent_sign():
    clear_scene()
    post=material('old painted iron post',(.16,.19,.18),.88,.42)
    rust=material('muted rust patches',(.34,.19,.11),.96,.10)
    sign_edge=material('dark sign edge',(.15,.16,.15),.82,.38)
    red=material('worn stop sign red',(.38,.13,.105),.92,.04)
    pale=material('aged off white lettering',(.65,.61,.51),.9,.0)
    # Slightly leaning, subtly bent post. Bottom is exactly Z=0.
    cylinder_between('bent sign post lower', (0,0,0), (0,0,.84), .032, post, 8, .029)
    cylinder_between('bent sign post middle', (0,0,.82), (.018,.012,1.48), .029, post, 8, .026)
    cylinder_between('bent sign post upper', (.018,.012,1.46), (.075,.026,2.26), .026, rust, 8, .022)
    # Octagonal PARE plate, thin metal, front facing Blender -Y and game-space +Z.
    sign_z=1.96
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=.30, depth=.055, location=(.04,0,sign_z), rotation=(math.pi/2,0,0))
    plate=bpy.context.object;plate.name='octagonal iron sign plate';assign(plate,sign_edge)
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=.276, depth=.012, location=(.04,-.035,sign_z), rotation=(math.pi/2,0,0))
    face=bpy.context.object;face.name='worn red PARE face';assign(face,red)
    bpy.ops.mesh.primitive_torus_add(major_radius=.255, minor_radius=.012, major_segments=8, minor_segments=4,
                                     location=(.04,-.047,sign_z), rotation=(math.pi/2,0,0))
    border=bpy.context.object;border.name='aged pale sign border';assign(border,pale)
    # The text uses a built-in Blender font and is converted to mesh before export.
    text=add_sign_text()
    assign(text,pale)
    # Scattered paint loss and rust chips keep the plate visibly weathered.
    for i,(x,z,w,h) in enumerate(((-.14,2.12,.045,.022),(.19,2.06,.035,.018),(-.18,1.83,.032,.024),(.16,1.80,.048,.018))):
        cube('sign rust chip %d' % i, (x,-.045,z), (w,.004,h), rust, .001)
    tube_path('faded diagonal face scratch', [(-.08,-.05,2.02),(-.03,-.05,1.99),(.025,-.05,1.985)], sign_edge, .003, 1)
    # Two rear straps attach the plate to the post.
    cube('rear sign strap upper', (.04,.035,2.12), (.34,.022,.035), post, .004)
    cube('rear sign strap lower', (.04,.035,1.80), (.34,.022,.035), post, .004)
    # Small rust slashes along the pole, no bright colors.
    for i,(x,z) in enumerate(((-.012,.35),(.01,.92),(.045,1.57),(.055,1.68))):
        cube('post rust streak %d' % i, (x,-.032,z), (.018,.008,.09), rust, .002)
    export_model('street_sign_bent.glb')


def build_leaf(name, base, angle, length, height, width, bend, mat):
    # A curled tapered blade with three cross sections, made as clean low-poly faces.
    dx,dy=math.cos(angle),math.sin(angle)
    sx,sy=-dy,dx
    stations=[(0.0,.18),(0.40,1.0),(0.78,.70),(1.0,0.0)]
    verts=[]
    for t,wf in stations:
        cx=base[0]+dx*length*t+sx*bend*t*t
        cy=base[1]+dy*length*t+sy*bend*t*t
        cz=base[2]+height*t
        half=width*wf*.5
        verts.extend(((cx-sx*half,cy-sy*half,cz),(cx,cy,cz+.012),(cx+sx*half,cy+sy*half,cz)))
    faces=[]
    for i in range(len(stations)-1):
        a=i*3;b=(i+1)*3
        faces.extend(((a,b,b+1,a+1),(a+1,b+1,b+2,a+2)))
    return face_mesh(name,verts,faces,mat)


def build_weeds():
    clear_scene()
    greens=[material('wet weed green %d'%i,c,.92,.0) for i,c in enumerate(((.10,.16,.10),(.15,.21,.12),(.21,.26,.14),(.27,.29,.16)))]
    dry=material('dull dry leaf tips',(.31,.26,.15),.95,.0)
    soil=material('dark damp root crown',(.11,.13,.095),.98,.0)
    ico('small root crown', (0,0,.055), (.11,.10,.035), soil, .08, 1)
    for i in range(16):
        angle=2*math.pi*i/16+random.uniform(-.22,.22)
        length=random.uniform(.16,.30)
        height=random.uniform(.12,.31)
        width=random.uniform(.035,.070)
        base=(random.uniform(-.035,.035),random.uniform(-.035,.035),.025)
        mat=dry if i in (2,11) else greens[i%len(greens)]
        build_leaf('individual weed blade %02d'%i,base,angle,length,height,width,random.uniform(-.035,.035),mat)
    # A few short shoots fill the center without creating a rigid ball.
    for i in range(4):
        angle=i*math.pi/2+.4
        build_leaf('short center shoot %d'%i,(0,0,.035),angle,.11,.18,.035,.01,greens[(i+1)%len(greens)])
    bpy.context.view_layer.update()
    min_z=min((obj.matrix_world @ Vector(corner)).z for obj in bpy.context.scene.objects if obj.type=='MESH' for corner in obj.bound_box)
    for obj in bpy.context.scene.objects:
        if obj.type=='MESH':
            obj.location.z-=min_z
    export_model('weed_tuft.glb')


OUT.mkdir(parents=True, exist_ok=True)
build_trash_bags()
build_ac_unit()
build_bent_sign()
build_weeds()

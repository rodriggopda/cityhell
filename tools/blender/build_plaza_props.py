import bpy
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'assets' / 'models'
random.seed(117)


def reset():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)


def mat(name, color, rough=.88, metal=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*color, 1)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    return m


def finish(o, material):
    o.data.materials.append(material)
    return o


def box(name, loc, size, material, bevel=.02):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    finish(o, material)
    if bevel:
        mod = o.modifiers.new('chipped rounded edges', 'BEVEL')
        mod.width = bevel
        mod.segments = 1
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return o


def cyl(name, loc, radius, depth, material, vertices=12, radius2=None):
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=radius,
                                    radius2=radius if radius2 is None else radius2,
                                    depth=depth, location=loc)
    o = bpy.context.object
    o.name = name
    return finish(o, material)


def between(name, a, b, radius, material, vertices=8):
    from mathutils import Vector
    a, b = Vector(a), Vector(b)
    d = b-a
    o = cyl(name, (a+b)*.5, radius, d.length, material, vertices)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    return o


def torus(name, loc, major, minor, material, rot=(math.pi/2, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
        major_segments=16, minor_segments=5, location=loc, rotation=rot)
    return finish(bpy.context.object, material)


def export(filename):
    bpy.ops.object.select_all(action='SELECT')
    bpy.context.view_layer.objects.active = bpy.context.selected_objects[0]
    bpy.ops.export_scene.gltf(filepath=str(OUT / filename), export_format='GLB',
                              use_selection=True, export_yup=True)
    print('EXPORTED', OUT / filename)


def fountain():
    reset()
    stone = mat('rain darkened concrete', (.30,.32,.30))
    edge = mat('worn pale concrete edges', (.42,.42,.38))
    water = mat('stagnant blue grey water', (.12,.23,.27), .24, .18)
    algae = mat('green algae stains', (.16,.21,.15), .98)
    bronze = mat('aged bronze nozzle', (.31,.24,.14), .57, .48)
    cyl('octagonal foundation', (0,0,.12), 1.18,.24,stone,8)
    cyl('lower stepped lip', (0,0,.27), 1.08,.09,edge,8)
    cyl('basin outer bowl', (0,0,.48), 1.02,.38,stone,12, .86)
    cyl('basin inner dark water', (0,0,.60), .80,.035,water,16)
    cyl('basin rim', (0,0,.69), .97,.10,edge,12,.90)
    cyl('central pedestal foot', (0,0,.89), .31,.34,stone,8,.24)
    cyl('pedestal shaft', (0,0,1.27), .20,.56,stone,8,.15)
    cyl('upper catch bowl', (0,0,1.62), .52,.18,edge,10,.34)
    cyl('upper water disk', (0,0,1.70), .33,.025,water,12)
    cyl('top finial', (0,0,1.87), .13,.20,bronze,8,.04)
    for i in range(8):
        a=2*math.pi*i/8
        # short drips are sculptural cues, not emissive water.
        between('rim runoff streak %02d'%i, (math.cos(a)*.88,math.sin(a)*.88,.49),
                (math.cos(a)*.88,math.sin(a)*.88,.38), .025, algae, 5)
    export('plaza_fountain.glb')


def plaza_bin():
    reset()
    metal=mat('oxidized municipal green metal',(.17,.25,.22),.75,.42)
    rim=mat('scraped edges',(.31,.34,.29),.72,.45)
    dark=mat('bin dark interior',(.045,.06,.055),.98)
    rust=mat('rust rain streaks',(.31,.16,.09),.94,.08)
    concrete=mat('cracked concrete base',(.28,.30,.28))
    box('small concrete plinth',(0,0,.06),(.70,.62,.12),concrete,.025)
    box('bin body',(0,0,.55),(.55,.46,.88),metal,.035)
    box('front inset panel',(0,-.239,.52),(.40,.014,.57),rim,.018)
    box('front dark opening',(0,-.251,.86),(.34,.012,.12),dark,.01)
    box('rain hood',(0,-.27,.95),(.48,.10,.06),rim,.018)
    box('top lid',(0,0,1.02),(.59,.50,.08),metal,.025)
    for x in (-.19,.19):
        box('vertical body rib',(x,-.248,.51),(.025,.018,.70),rim,.006)
    for i,(x,z) in enumerate(((-.20,.27),(.17,.39),(-.15,.62),(.20,.72))):
        box('rust streak %d'%i,(x,-.251,z),(.025,.008,.11),rust,.004)
    # Bolted feet and side handles make the prop legible at isometric scale.
    for x in (-.20,.20):
        box('mounting foot',(x,0,.14),(.10,.48,.06),rim,.012)
    export('plaza_bin.glb')


def motorcycle():
    reset()
    rubber=mat('wet black rubber',(.055,.065,.062),.94)
    wheelmetal=mat('worn wheel hubs',(.31,.34,.32),.58,.72)
    frame=mat('dark painted frame',(.10,.14,.14),.65,.48)
    paint=mat('faded oxblood red fuel tank',(.29,.10,.075),.62,.18)
    seat=mat('cracked black vinyl seat',(.09,.09,.08),.93)
    chrome=mat('dull chrome',(.39,.42,.40),.42,.78)
    lamp=mat('yellowed headlamp glass',(.62,.47,.24),.35,.12)
    rust=mat('exhaust rust',(.28,.15,.095),.78,.48)
    # Long axis is X. Wheel centers and every component sit above Z=0.
    for x,label in ((-.72,'rear'),(.72,'front')):
        torus(label+' tire',(x,0,.31),.255,.075,rubber)
        cyl(label+' hub',(x,0,.31),.115,.16,wheelmetal,12)
        cyl(label+' axle',(x,0,.31),.045,.22,chrome,10)
        for a in range(8):
            theta=2*math.pi*a/8
            between(label+' spoke',(x,0,.31),(x+math.cos(theta)*.245,0,.31+math.sin(theta)*.245),.008,chrome,5)
    between('lower frame rail',(-.65,0,.39),(.35,0,.68),.045,frame)
    between('upper frame rail',(-.55,0,.60),(.35,0,.70),.035,frame)
    between('front fork',(.66,0,.35),(.43,0,1.04),.035,chrome)
    between('rear shock',(-.55,0,.39),(-.30,0,.79),.035,rust)
    # Engine case and fins.
    cyl('engine block',(-.05,0,.53),.24,.32,frame,8)
    for z in (.43,.50,.57,.64):
        box('engine cooling fin',(-.05,-.18,z),(.30,.035,.025),chrome,.004)
    # Tank, saddle, rear mudguard and side covers.
    box('fuel tank',(.12,0,.91),(.55,.38,.32),paint,.12)
    box('seat',(-.39,0,.87),(.53,.34,.14),seat,.06)
    box('rear side panel',(-.45,-.20,.64),(.29,.025,.22),paint,.045)
    box('rear mudguard',(-.72,0,.64),(.48,.43,.07),frame,.025)
    between('exhaust pipe',(-.40,-.23,.43),(.35,-.23,.39),.045,rust,8)
    # Handlebar, mirrors and lamp.
    between('handlebar stem',(.42,0,.95),(.51,0,1.30),.025,chrome)
    between('handlebar',(.51,-.32,1.30),(.51,.32,1.30),.025,chrome)
    for y in (-.32,.32):
        between('rubber grip',(.51,y,1.30),(.51,y+(.10 if y>0 else -.10),1.30),.035,seat,6)
        between('mirror stalk',(.51,y,1.30),(.56,y,1.54),.012,chrome,6)
        box('small rear view mirror',(.56,y,1.56),(.12,.055,.08),chrome,.025)
    cyl('headlamp housing',(.56,0,1.08),.12,.13,chrome,12)
    cyl('headlamp lens',(.63,0,1.08),.09,.02,lamp,12)
    box('front mudguard',(.78,0,.56),(.42,.42,.06),frame,.025)
    box('taillight',(-.95,0,.70),(.08,.18,.10),lamp,.025)
    # Lowest rubber touches the ground; glTF export converts Z-up to Y-up.
    export('motorcycle.glb')


OUT.mkdir(parents=True, exist_ok=True)
fountain()
plaza_bin()
motorcycle()

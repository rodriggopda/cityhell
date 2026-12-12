"""Temporary rigging study for the CC0 crawling zombie source."""
import math
from pathlib import Path

import bpy
from mathutils import Euler, Vector

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'tools' / 'blender' / 'sources' / 'mint' / 'crawling_zombie_cc0.glb'
OUTPUT = ROOT / 'tools' / 'blender' / 'sources' / 'mint' / 'crawling_zombie_rig_draft.glb'
GROUND_OFFSET = 0.955


def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)


def import_source():
    bpy.ops.import_scene.gltf(filepath=str(SOURCE))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
    if len(meshes) != 1:
        raise RuntimeError('Expected one source mesh, got %d' % len(meshes))
    mesh = meshes[0]
    for vertex in mesh.data.vertices:
        vertex.co.z += GROUND_OFFSET
    return mesh


def create_rig():
    arm_data = bpy.data.armatures.new('Crawler skeleton')
    arm = bpy.data.objects.new('CrawlerRig', arm_data)
    bpy.context.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')

    bones = {}

    def bone(name, head, tail, parent=None):
        b = arm_data.edit_bones.new(name)
        b.head = (head[0], head[1], head[2] + GROUND_OFFSET)
        b.tail = (tail[0], tail[1], tail[2] + GROUND_OFFSET)
        b.use_connect = False
        if parent:
            b.parent = bones[parent]
        bones[name] = b
        return b

    # The source faces Blender -Y and rests in a hands-and-knees pose.
    bone('root', (0, 0, -.955), (0, 0, -.76))
    bones['root'].use_deform = False
    bone('pelvis', (0, .27, -.15), (0, .07, -.05), 'root')
    bone('spine_lower', (0, .07, -.05), (0, -.10, .16), 'pelvis')
    bone('spine_upper', (0, -.10, .16), (0, -.25, .36), 'spine_lower')
    bone('neck', (0, -.25, .36), (0, -.37, .51), 'spine_upper')
    bone('head', (0, -.37, .51), (0, -.46, .83), 'neck')

    for side, sign in (('R', -1), ('L', 1)):
        shoulder = (sign * .36, -.11, .27)
        elbow = (sign * .49, -.31, -.13)
        wrist = (sign * .68, -.61, -.67)
        palm = (sign * .70, -.77, -.84)
        clavicle = 'clavicle_' + side
        upper = 'upper_arm_' + side
        forearm = 'forearm_' + side
        hand = 'hand_' + side
        bone(clavicle, (0, -.12, .24), shoulder, 'spine_upper')
        bone(upper, shoulder, elbow, clavicle)
        bone(forearm, elbow, wrist, upper)
        bone(hand, wrist, palm, forearm)

        hip = (sign * .22, .24, -.15)
        knee = (sign * .24, -.06, -.56)
        ankle = (sign * .24, .60, -.79)
        toe = (sign * .24, .82, -.91)
        thigh = 'thigh_' + side
        shin = 'shin_' + side
        foot = 'foot_' + side
        bone(thigh, hip, knee, 'pelvis')
        bone(shin, knee, ankle, thigh)
        bone(foot, ankle, toe, shin)

    bpy.ops.object.mode_set(mode='OBJECT')
    arm.show_in_front = True
    arm_data.display_type = 'OCTAHEDRAL'
    return arm


def bind_mesh(mesh, arm):
    manual_bind(mesh, arm)


def segment_distance(point, a, b):
    direction = b - a
    denominator = direction.length_squared
    if denominator < 1e-9:
        return (point - a).length
    t = max(0.0, min(1.0, (point - a).dot(direction) / denominator))
    return (point - (a + direction * t)).length


def manual_bind(mesh, arm):
    mesh.parent = arm
    modifier = next((m for m in mesh.modifiers if m.type == 'ARMATURE'), None)
    if modifier is None:
        modifier = mesh.modifiers.new('Crawler skin', 'ARMATURE')
    modifier.object = arm
    for group in list(mesh.vertex_groups):
        mesh.vertex_groups.remove(group)
    groups = {b.name: mesh.vertex_groups.new(name=b.name)
              for b in arm.data.bones if b.use_deform}
    segments = []
    for b in arm.data.bones:
        if b.name in groups:
            segments.append((b.name, b.head_local.copy(), b.tail_local.copy()))
    for vertex in mesh.data.vertices:
        point = vertex.co.copy()
        nearest = sorted((segment_distance(point, head, tail), name)
                         for name, head, tail in segments)[:4]
        floor = nearest[0][0]
        weights = [(name, math.exp(-max(0.0, dist - floor) * 12.0))
                   for dist, name in nearest]
        total = sum(weight for _, weight in weights) or 1.0
        for name, weight in weights:
            groups[name].add([vertex.index], weight / total, 'REPLACE')


def make_action(arm, name, frames, motion):
    action = bpy.data.actions.new(name)
    bpy.context.scene.frame_set(frames[0])
    arm.animation_data_create()
    arm.animation_data.action = action
    for frame in frames:
        bpy.context.scene.frame_set(frame)
        values = motion(frame)
        for pose_bone in arm.pose.bones:
            pose_bone.rotation_mode = 'XYZ'
            pose_bone.rotation_euler = Euler(values.get(pose_bone.name, (0, 0, 0)), 'XYZ')
            pose_bone.keyframe_insert(data_path='rotation_euler', frame=frame,
                                      group=pose_bone.name)
    return action


def build_animations(arm):
    idle_frames = (1, 7, 13, 19, 25)

    def idle(frame):
        phase = math.sin((frame - 1) * math.tau / 24)
        return {
            'spine_upper': (0.018 * phase, 0, 0.012 * phase),
            'neck': (-0.025 * phase, 0.012 * phase, 0),
            'head': (0.025 * phase, 0, -0.018 * phase),
            'forearm_R': (0.018 * phase, 0, 0),
            'forearm_L': (-0.018 * phase, 0, 0),
        }

    crawl_frames = (1, 7, 13, 19, 25)

    def crawl(frame):
        phase = math.sin((frame - 1) * math.tau / 24)
        return {
            'spine_lower': (0.025 * phase, 0, 0),
            'spine_upper': (-0.05 * phase, 0, 0.025 * phase),
            'head': (0.045 * phase, 0, -0.018 * phase),
            'upper_arm_R': (0.12 * phase, 0, 0.06 * phase),
            'forearm_R': (-0.10 * phase, 0, 0.02 * phase),
            'hand_R': (0.035 * phase, 0, 0),
            'upper_arm_L': (-0.12 * phase, 0, -0.06 * phase),
            'forearm_L': (0.10 * phase, 0, -0.02 * phase),
            'hand_L': (-0.035 * phase, 0, 0),
            'thigh_R': (-0.07 * phase, 0, 0.025 * phase),
            'shin_R': (0.10 * phase, 0, 0),
            'foot_R': (-0.035 * phase, 0, 0),
            'thigh_L': (0.07 * phase, 0, -0.025 * phase),
            'shin_L': (-0.10 * phase, 0, 0),
            'foot_L': (0.035 * phase, 0, 0),
        }

    attack_frames = (1, 5, 9, 13, 17)
    attack_poses = {
        1: {},
        5: {'spine_upper': (-.16, 0, 0), 'neck': (.04, 0, 0),
            'upper_arm_R': (-.10, 0, -.04), 'forearm_R': (.08, 0, 0)},
        9: {'spine_lower': (-.10, 0, 0), 'spine_upper': (-.25, 0, 0),
            'neck': (.08, 0, 0), 'head': (.05, 0, 0),
            'upper_arm_R': (-.36, 0, -.13), 'forearm_R': (.30, 0, .04),
            'hand_R': (-.10, 0, 0)},
        13: {'spine_lower': (-.04, 0, 0), 'spine_upper': (-.12, 0, 0),
             'neck': (.04, 0, 0), 'upper_arm_R': (-.16, 0, -.07),
             'forearm_R': (.13, 0, .02)},
        17: {},
    }

    idle_action = make_action(arm, 'idle', idle_frames, idle)
    crawl_action = make_action(arm, 'crawl', crawl_frames, crawl)
    attack_action = make_action(arm, 'attack', attack_frames,
                                lambda frame: attack_poses[frame])

    arm.animation_data.action = None
    arm.animation_data.use_nla = True
    for name, action in (('idle', idle_action), ('crawl', crawl_action),
                         ('attack', attack_action)):
        track = arm.animation_data.nla_tracks.new()
        track.name = name
        strip = track.strips.new(name, 1, action)
        strip.action_frame_start = action.frame_range[0]
        strip.action_frame_end = action.frame_range[1]
        if hasattr(strip, 'action_slot') and len(action.slots):
            strip.action_slot = action.slots[0]
        track.mute = False
    return {'idle': idle_action, 'crawl': crawl_action, 'attack': attack_action}


def export_glb(arm, mesh):
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    arm.select_set(True)
    mesh.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.gltf(
        filepath=str(OUTPUT), export_format='GLB', export_yup=True,
        use_selection=True, export_apply=False, export_skins=True,
        export_animations=True, export_animation_mode='NLA_TRACKS',
        export_image_format='AUTO', export_materials='EXPORT',
        export_cameras=False, export_lights=False, export_extras=False)
    print('EXPORTED', OUTPUT)


def main():
    clear_scene()
    mesh = import_source()
    arm = create_rig()
    bind_mesh(mesh, arm)
    animations = build_animations(arm)
    export_glb(arm, mesh)
    print('RIG', len(arm.data.bones), 'bones; animations', ', '.join(animations))


main()

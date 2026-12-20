"""Hand-pose library for MC_01 v3.1 (hands), in the Stage 2 clip format (actions in a .blend + GLB + meta json),
plus hand_poses.json (bone-local quaternions per side) for engines and scripts.

    python3 -I make_hand_poses.py RIG.blend OUTDIR

Poses are written for the left hand as bone-local euler degrees (X = flex+, Z = sideways, Y = twist, order XZY);
for the four fingers Z means degrees away from the middle finger (+ spreads), for the thumb it is the raw bone Z.
The right hand is the exact mirror: bone frames mirror as local (x, y, z) -> (-x, y, z), so q_R = (w, x, -y, -z).
The rig file is opened read-only; the library blend is a separate copy holding only actions + the rig.
"""
import sys, json, math, os
import bpy
from mathutils import Euler, Quaternion

RIG, OUT = sys.argv[-2:]
os.makedirs(OUT, exist_ok=True)
F = ['Thumb', 'Index', 'Middle', 'Ring', 'Pinky']
FIST = {'Index': [(80, 0, 0), (100, 0, 0), (60, 0, 0)], 'Middle': [(82, 0, 0), (100, 0, 0), (60, 0, 0)],
        'Ring': [(84, 0, 0), (100, 0, 0), (60, 0, 0)], 'Pinky': [(86, 0, 0), (100, 0, 0), (60, 0, 0)]}
EXT = {f: [(-8, 0, 0), (-5, 0, 0), (-5, 0, 0)] for f in ('Index', 'Middle', 'Ring', 'Pinky')}
POSES = {
    'RELAXED': dict(intent='default hand: the approved sculpted rest pose (no finger data = this pose)', d={}),
    'FIST': dict(intent='closed fist, thumb across the middle phalanges', d=dict(FIST, Thumb=[(10, 0, -25), (30, 0, 0), (55, 0, 0)])),
    'POINT': dict(intent='index points, other fingers curled, thumb over the middle finger',
                  d=dict(FIST, Index=[(-4, 0, 0), (0, 0, 0), (0, 0, 0)], Thumb=[(10, 0, -22), (30, 0, 0), (45, 0, 0)])),
    'OPEN_PALM': dict(intent='flat open hand, fingers together and straight',
                      d=dict(EXT, Index=[(-8, 0, -5), (-5, 0, 0), (-5, 0, 0)], Ring=[(-8, 0, -4), (-5, 0, 0), (-5, 0, 0)],
                             Pinky=[(-8, 0, -8), (-5, 0, 0), (-5, 0, 0)], Thumb=[(-5, 0, 8), (0, 0, 0), (-5, 0, 0)])),
    'SPREAD': dict(intent='fingers straight and spread wide (jazz hand)', d='SPREAD'),
    'THUMBS_UP': dict(intent='fist with the thumb straight up', d=dict(FIST, Thumb=[(-12, 0, 18), (-8, 0, 0), (-12, 0, 0)])),
    'HANDLE_GRIP': dict(intent='closed on a ~25 mm handle (briefcase, mug handle)',
                        d={'Index': [(58, 0, 0), (88, 0, 0), (52, 0, 0)], 'Middle': [(60, 0, 0), (88, 0, 0), (52, 0, 0)],
                           'Ring': [(62, 0, 0), (88, 0, 0), (52, 0, 0)], 'Pinky': [(64, 0, 0), (88, 0, 0), (52, 0, 0)],
                           'Thumb': [(10, 0, -22), (25, 0, 0), (35, 0, 0)]}),
    'CONTROLLER_GRIP': dict(intent='fingers wrapped under a game controller, thumb resting on top',
                            d={'Index': [(30, 0, 0), (55, 0, 0), (35, 0, 0)], 'Middle': [(45, 0, 0), (70, 0, 0), (40, 0, 0)],
                               'Ring': [(50, 0, 0), (75, 0, 0), (40, 0, 0)], 'Pinky': [(55, 0, 0), (75, 0, 0), (40, 0, 0)],
                               'Thumb': [(0, 0, -12), (12, 0, 0), (12, 0, 0)]}),
}


def spread_pose(arm):
    """spread: extended fingers rotated away from the middle finger; sign found from the left bones' own axes."""
    d = {f: [list(v) for v in EXT[f]] for f in EXT}
    for f, deg in (('Index', 14), ('Middle', 2), ('Ring', 10), ('Pinky', 20)):
        d[f][0][2] = deg
    d['Thumb'] = [[-10, 0, 25], [-5, 0, 0], [-10, 0, 0]]
    return d


def away_sign(arm, f):
    """+1 if a +Z rotation of the left <f>1 bone moves its tip away from the middle finger (Middle: radial), else -1."""
    lat = (arm.data.bones['mixamorig:LeftHandIndex1'].head_local - arm.data.bones['mixamorig:LeftHandPinky1'].head_local).normalized()
    X = arm.data.bones[f'mixamorig:LeftHand{f}1'].matrix_local.to_3x3().col[0]
    radial = 1 if (-X).dot(lat) > 0 else -1                 # +Z rotation moves the tip towards -X
    return radial if f in ('Index', 'Middle') else -radial


def quat_L(x, y, z): return Quaternion(Euler((math.radians(x), math.radians(y), math.radians(z)), 'XZY').to_quaternion())


def main():
    bpy.ops.wm.open_mainfile(filepath=RIG)
    arm = bpy.data.objects['Joe_Rig']; ad = arm.animation_data or arm.animation_data_create()
    lib = dict(schema='reoddity_hand_poses/1', rig='MC_01 v3.1 (hands)', fps=30, convention=__doc__.strip().splitlines()[3:6], poses={})
    meta = dict(fps=30, stage='hands', skeleton='MC_01 v3.1 (hands): v3 22 mixamorig bones + 15 finger bones per hand', clips=[])
    fingers = [f'mixamorig:{s}Hand{f}{i}' for s in ('Left', 'Right') for f in F for i in (1, 2, 3)]
    for name, P in POSES.items():
        d = spread_pose(arm) if P['d'] == 'SPREAD' else P['d']
        bones = {'Left': {}, 'Right': {}}
        for f in F:
            for i in range(3):
                e = list(d.get(f, [(0, 0, 0)] * 3)[i])
                if f != 'Thumb': e[2] *= away_sign(arm, f)      # finger Z values are 'away from the middle finger' degrees
                q = quat_L(*e)
                bones['Left'][f'mixamorig:LeftHand{f}{i + 1}'] = [round(c, 6) for c in q]
                bones['Right'][f'mixamorig:RightHand{f}{i + 1}'] = [round(c, 6) for c in (q.w, q.x, -q.y, -q.z)]
        lib['poses'][name] = dict(intent=P['intent'], euler_left_deg={f: [list(v) for v in d.get(f, [(0, 0, 0)] * 3)] for f in F}, bones=bones)
        act = bpy.data.actions.new(f'HAND_{name}'); act.use_fake_user = True; ad.action = act
        for fr in (0, 1):
            for s in ('Left', 'Right'):
                for b, q in bones[s].items():
                    pb = arm.pose.bones[b]; pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = q
                    pb.keyframe_insert('rotation_quaternion', frame=fr, group=b)
        tr = ad.nla_tracks.new(); tr.name = f'HAND_{name}'; tr.strips.new(f'HAND_{name}', 0, act); tr.mute = True
        meta['clips'].append(dict(name=f'HAND_{name}', frames=2, seconds=round(2 / 30, 3), base='ANY', family='H_HANDS',
                                  layer='HANDS (finger bones only; absolute bone-local rotations; both hands, use one side by masking)',
                                  intent=P['intent'], mask_bones=fingers, walk_compatible=True,
                                  blend='play masked to mask_bones (or one side) over any body clip; hold the pose; '
                                        'change pose with a quaternion slerp over 3-6 frames; no finger keys = RELAXED (rest)'))
    ad.action = None
    for pb in arm.pose.bones: pb.rotation_quaternion = Quaternion()
    json.dump(lib, open(f'{OUT}/hand_poses.json', 'w'), indent=1)
    json.dump(meta, open(f'{OUT}/hand_poses_meta.json', 'w'), indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/MC01_v3_1_hand_poses.blend', copy=True, relative_remap=True)
    try:
        bpy.ops.export_scene.gltf(filepath=f'{OUT}/MC01_v3_1_hand_poses.glb', export_format='GLB', export_animations=True,
                                  export_animation_mode='NLA_TRACKS', export_force_sampling=True)
    except Exception as ex: print('GLB export failed:', ex)
    print('POSES', list(POSES))


main()

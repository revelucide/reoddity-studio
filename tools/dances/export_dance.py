"""Convert a rig-native dance (reoddity_motion/1 on a mapped rig) into the rig-agnostic studio format reoddity_dance/1.

    python3 -I export_dance.py RIG.blend BONE_MAP.json MOTION.json HAND_POSES.json OUT_dance.json [--id NAME]

Stores per frame: world-space rest-relative rotation of every canonical bone, root motion (hips offset from rest,
divided by the source hip height), foot-plant flags and the nearest library hand-pose name per hand. Also stores
the source rest directions, so a rig with a different rest pose (A-pose vs T-pose) is aligned at retarget time.
"""
import sys, os, json, math
import bpy
import numpy as np
from mathutils import Quaternion, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dance_common as DC

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
RIG, MAP, MOT, HP, OUT = a[:5]
DID = a[a.index('--id') + 1] if '--id' in a else None

M = DC.load(MAP); D = DC.load(MOT); HPL = DC.load(HP)['poses']
bpy.ops.wm.open_mainfile(filepath=RIG)
arm = bpy.data.objects[M['rig_object']]; P = arm.pose.bones; sc = bpy.context.scene
F = DC.facing_matrix(M['facing']) @ arm.matrix_world.to_3x3()          # rig armature space -> canonical
inv = {v: k for k, v in M['map'].items()}
for pb in P: pb.rotation_mode = 'QUATERNION'
N = int(D['frames']); col = {b: i for i, b in enumerate(D['bones'])}

hips = P[M['map']['hips']]; rest_hips = F @ hips.bone.head_local; hip_h = rest_hips.z
rest = {}
for c, b in M['map'].items():
    bn = P[b].bone; R = F @ bn.matrix_local.to_3x3()
    rest[c] = dict(R=R, dir=(F @ (bn.tail_local - bn.head_local)).normalized())
toe_rest = {s: (F @ P[M['map'][f'{s}_toes']].bone.head_local).z for s in ('left', 'right')}
ank_rest = {s: (F @ P[M['map'][f'{s}_foot']].bone.head_local).z for s in ('left', 'right')}

rot, root, feet, hands = [], [], {'left': [], 'right': []}, {'left': [], 'right': []}
prev = {}
for f in range(N):
    for b, i in col.items(): P[b].rotation_quaternion = D['rotation'][f][i]
    hips.location = D['hips_location'][f]
    for pb in P:
        if pb.name not in col: pb.rotation_quaternion = (1, 0, 0, 0)
    bpy.context.view_layer.update()
    row = []
    for c in DC.CANONICAL:
        if c not in M['map']: row.append(None); continue
        Rw = F @ P[M['map'][c]].matrix.to_3x3()
        q = (Rw @ rest[c]['R'].transposed()).to_quaternion()
        if c in prev and q.dot(prev[c]) < 0: q.negate()
        prev[c] = q; row.append([round(x, 7) for x in q])
    rot.append(row)
    off = (F @ hips.head) - rest_hips; root.append([round(x / hip_h, 6) for x in off])
    for s in ('left', 'right'):
        toe = F @ P[M['map'][f'{s}_toes']].head; ank = F @ P[M['map'][f'{s}_foot']].head
        feet[s].append((toe, ank))
        best, bd = None, 1e9
        side = 'Left' if s == 'left' else 'Right'
        for nm, pz in HPL.items():
            dd = [2 * math.degrees(math.acos(min(1, abs(Quaternion(q).dot(P[b].rotation_quaternion))))) for b, q in pz['bones'][side].items() if b in P]
            if dd and np.mean(dd) < bd: best, bd = nm, float(np.mean(dd))
        hands[s].append(dict(pose=best, deg=round(bd, 1)))

plants = {}
for s in ('left', 'right'):
    fl = []
    for f, (toe, ank) in enumerate(feet[s]):
        low = toe.z < toe_rest[s] + 0.012 and ank.z < ank_rest[s] + 0.015
        sp = 0 if f == 0 else max((toe - feet[s][f - 1][0]).length, (ank - feet[s][f - 1][1]).length)
        fl.append(bool(low and sp < 0.005))
    plants[s] = fl

out = dict(schema='reoddity_dance/1', id=DID or D.get('id'), fps=D['fps'], frames=N,
           canonical_frame=dict(units='m', up='+Z', facing='-Y', left='+X'),
           bones=DC.CANONICAL,
           rotation_mode='world-space rest-relative quaternion (w,x,y,z): D = R_pose_world @ R_rest_world^-1',
           rotation=rot,
           root=dict(about='hips head offset from its rest position, canonical frame, divided by the source hip height',
                     source_hip_height_m=round(hip_h, 4), offset=root),
           source=dict(character=M['character'], rig_version=M['rig_version'],
                       rest_dir={c: [round(x, 6) for x in rest[c]['dir']] for c in M['map']}),
           foot_plants=plants,
           hand_poses=dict(about='nearest library hand pose per frame (library/hand_poses/MC01_v3_1/hand_poses.json); deg = mean finger-joint distance',
                           left=hands['left'], right=hands['right']))
json.dump(out, open(OUT, 'w'), separators=(',', ':'))
print('wrote', OUT, N, 'frames;', 'plants L/R', sum(plants['left']), sum(plants['right']))

"""Blender-script input for import_qa.py: play SMOOTHED motion but keep each foot exactly where ORIGINAL had it.

Smoothing the hips and legs separately makes planted feet slide. This script records the original motion's foot
transforms frame by frame, then plays the smoothed motion with a 2-bone IK on each leg (target = original ankle) and
a world-space copy of the original foot and toe rotation, so the feet keep the original's planted contacts while the
body above them gets the smoothed motion. import_qa.py bakes the visual result and drops the helpers.

Set the two paths in the environment:  FOOTLOCK_ORIG=orig.motion.json FOOTLOCK_SMOOTH=smoothed.motion.json
"""
import os, json
from mathutils import Quaternion

ORIG, SMOOTH = os.environ['FOOTLOCK_ORIG'], os.environ['FOOTLOCK_SMOOTH']
P = arm.pose.bones; sc = bpy.context.scene


def make_action(path, name):
    D = json.load(open(path)); act = bpy.data.actions.new(name); arm.animation_data_create(); arm.animation_data.action = act
    for f in range(FRAMES):
        for i, b in enumerate(D['bones']):
            P[b].rotation_mode = 'QUATERNION'; P[b].rotation_quaternion = D['rotation'][f][i]; P[b].keyframe_insert('rotation_quaternion', frame=f + 1)
        P['mixamorig:Hips'].location = D['hips_location'][f]; P['mixamorig:Hips'].keyframe_insert('location', frame=f + 1)
    if act.slots: arm.animation_data.action_slot = act.slots[0]
    return act


make_action(ORIG, 'ORIG')
rec = {s: [] for s in ('Left', 'Right')}
for f in range(1, FRAMES + 1):
    sc.frame_set(f)
    for s in rec:
        rec[s].append((arm.matrix_world @ P[f'mixamorig:{s}Foot'].matrix.copy(), arm.matrix_world @ P[f'mixamorig:{s}ToeBase'].matrix.copy()))
make_action(SMOOTH, 'JOE_DANCE_REF_01')
for s in rec:
    for nm, idx in (('FOOT', 0), ('TOE', 1)):
        e = bpy.data.objects.new(f'FL_{s}_{nm}', None); sc.collection.objects.link(e)
        for f, mats in enumerate(rec[s], 1):
            e.matrix_world = mats[idx]; e.keyframe_insert('location', frame=f); e.rotation_mode = 'QUATERNION'; e.keyframe_insert('rotation_quaternion', frame=f)
            e.keyframe_insert('scale', frame=f)
    ik = P[f'mixamorig:{s}Leg'].constraints.new('IK'); ik.target = bpy.data.objects[f'FL_{s}_FOOT']; ik.chain_count = 2; ik.use_tail = True
    for bn, nm in ((f'mixamorig:{s}Foot', 'FOOT'), (f'mixamorig:{s}ToeBase', 'TOE')):
        c = P[bn].constraints.new('COPY_ROTATION'); c.target = bpy.data.objects[f'FL_{s}_{nm}']; c.target_space = c.owner_space = 'WORLD'

# optional: cap how far the head tips back (studio limit 8 deg past rest), eased over neighbouring frames
HEAD_MAX = float(os.environ.get('FOOTLOCK_HEAD_MAX', '0'))
if HEAD_MAX > 0:
    import math
    import numpy as np
    from mathutils import Matrix
    h = P['mixamorig:Head']

    def pitch():
        y = (arm.matrix_world.to_3x3() @ h.matrix.to_3x3()).col[1]; return math.degrees(math.atan2(y.y, y.z))

    sc.frame_set(1); keep_act = arm.animation_data.action; arm.animation_data.action = None
    for pb in P: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    bpy.context.view_layer.update(); rest = pitch(); arm.animation_data.action = keep_act
    if keep_act.slots: arm.animation_data.action_slot = keep_act.slots[0]
    ex = []
    for f in range(1, FRAMES + 1):
        sc.frame_set(f); ex.append(max(0.0, pitch() - rest - HEAD_MAX + 0.5))
    ex = np.array(ex); k = np.exp(-0.5 * (np.arange(-4, 5) / 1.5) ** 2)
    ex = np.maximum(ex, np.convolve(np.pad(ex, 4, mode='edge'), k / k.max(), 'valid') * 0.999)   # ease in/out, never below need
    for f in range(1, FRAMES + 1):
        if ex[f - 1] <= 0: continue
        sc.frame_set(f); M = h.matrix.copy(); loc = M.translation.copy()
        Mn = Matrix.Rotation(math.radians(ex[f - 1]), 4, 'X') @ M; Mn.translation = loc
        h.matrix = Mn; bpy.context.view_layer.update(); h.keyframe_insert('rotation_quaternion', frame=f)

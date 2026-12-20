"""Regression motion set for the finger-rig check: armature-space bone matrices per frame (mats[f][bone] = pose @ rest^-1,
the Stage 4.1 body-cache convention) for approved motions. Every source file is opened read-only, nothing is saved.

    python3 -I regress_bodies.py OUT.pkl POSE_HOLD_MODULE.py LIBRARY_POSES.json

Clips: WALK (Loco_IK, v3/final/v3_ik.blend), GESTURE (Stage 2 TALK_EXPLAIN_TWO_HAND), GESTURE2 (Stage 2 SARC_SHRUG_FULL),
IDLE (Stage 2 COMBO2_IDLE_SHRUG, first 60 frames), SOFA / BED (library held poses JOE_SIT_SOFA_GAMING / JOE_LIE_BED built by
stage6_pose_hold.apply from that idle, exactly as the engine does)."""
import sys, pickle, json, importlib.util
import bpy
from mathutils import Matrix
OUT, PH_PATH, LIB = sys.argv[-3:]
W = '/home/claude/work'
STEP = 2


def sample(blend, action, frames):
    bpy.ops.wm.open_mainfile(filepath=blend); arm = bpy.data.objects['Joe_Rig']
    ad = arm.animation_data or arm.animation_data_create(); act = bpy.data.actions[action]; ad.action = act
    if act.slots: ad.action_slot = act.slots[0]
    out = []
    for f in frames:
        bpy.context.scene.frame_set(f)
        out.append({pb.name: [list(r) for r in (pb.matrix @ pb.bone.matrix_local.inverted())] for pb in arm.pose.bones})
    return out, [list(r) for r in arm.matrix_world]


bodies = {}
bodies['WALK'] = dict(zip(('mats', 'M'), sample(f'{W}/v3/final/v3_ik.blend', 'Loco_IK', range(150, 270, STEP))))
S2 = f'{W}/s2/pkg/MC01_v3_UB_stage2.blend'
bodies['GESTURE'] = dict(zip(('mats', 'M'), sample(S2, 'TALK_EXPLAIN_TWO_HAND', range(0, 108, STEP))))
bodies['GESTURE2'] = dict(zip(('mats', 'M'), sample(S2, 'SARC_SHRUG_FULL', range(0, 90, STEP))))
idle, M = sample(S2, 'COMBO2_IDLE_SHRUG', range(0, 120, STEP))
bodies['IDLE'] = dict(mats=idle[:30], M=M)
spec_ = importlib.util.spec_from_file_location('stage6_pose_hold', PH_PATH); PH = importlib.util.module_from_spec(spec_); spec_.loader.exec_module(PH)
bpy.ops.wm.open_mainfile(filepath=f'{W}/s3b/cand/MC01_v3_FACE_CANDIDATE_s3b.blend')
rest = {b.name: dict(head=list(b.head_local), tail=list(b.tail_local), parent=b.parent.name if b.parent else None) for b in bpy.data.objects['Joe_Rig'].data.bones}
lib = json.load(open(LIB))['poses']
for key, pose in (('SOFA', 'JOE_SIT_SOFA_GAMING'), ('BED', 'JOE_LIE_BED')):
    spec = dict(lib[pose], pose=pose)
    body = dict(mats=idle[:30], states=[{} for _ in idle[:30]], key='idle')
    nb, pad, rep = PH.apply(body, spec, M, rest, fps=30 / STEP)
    bodies[key] = dict(mats=nb['mats'], M=M, pad=pad)
    print(key, rep)
pickle.dump(bodies, open(OUT, 'wb'))
print({k: len(v['mats']) for k, v in bodies.items()})

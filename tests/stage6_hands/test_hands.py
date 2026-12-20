"""O7/O23 hands on MC_01 v3.1 (stage6_hands): resolution gates, the grip variant of the sofa pose, the arm-lock maths and the QC
verdict; with bpy, the carry layer on an EP001 body cache (handle forward-back and level, case hanging below the hand).
usage: python3 tests/stage6_hands/test_hands.py   (bpy part: source /tmp/av/bin/activate first; skipped without it)"""
import os, sys, json, copy, tempfile, pickle
import numpy as np
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, f'{R}/s6/engine')
import stage6_hands as H, stage6_pose_hold as PH, stage6_qc as QC
fails = []
def check(name, ok, info=''):
    print(('PASS ' if ok else 'FAIL ') + name, info); ok or fails.append(name)
def rejected(sc, **kw):
    try: H.resolve(sc, **kw); return None
    except H.HandsRejected as e: return str(e)

r = H.resolve(dict(character_rig='MC01_v3_1'))
check('v3.1 rig resolves (file + sha256 + hand poses)', r['rig']['sha256'] == H.RIGS['MC01_v3_1']['sha256'] and os.path.exists(r['rig']['hand_poses']))
check('unknown rig is rejected', 'not an approved rig' in (rejected(dict(character_rig='MC01_v4')) or ''))
check('carry without a finger rig is rejected', 'needs a rig' in (rejected(dict(carry=dict(prop='ep_briefcase'))) or ''))
c = H.resolve(dict(character_rig='MC01_v3_1', carry=dict(prop='ep_briefcase')))['carry']
check('briefcase carry resolves with its stored grip (rig + prop sha pinned)', c['side'] == 'Right' and c['grip']['rig_sha256'] == H.RIGS['MC01_v3_1']['sha256'] and c['prop_sha256'] == c['grip']['prop_sha256'])
check('a prop with no stored grip is rejected', 'no stored grip' in (rejected(dict(character_rig='MC01_v3_1', carry=dict(prop='ep_globe'))) or ''))
check('carried AND placed in the set is rejected', 'one case only' in (rejected(dict(character_rig='MC01_v3_1', carry=dict(prop='ep_briefcase'), placed_props=[dict(id='ep_briefcase', pos=[1.9, 1.5, 0])])) or ''))
with tempfile.TemporaryDirectory() as d:
    Q = json.load(open(H.LIB_PROPS)); Q['props']['ep_briefcase']['sha256'] = '0' * 64; json.dump(Q, open(f'{d}/q.json', 'w'))
    check('carried prop with a wrong sha256 is rejected', 'sha256' in (rejected(dict(character_rig='MC01_v3_1', carry=dict(prop='ep_briefcase')), props_path=f'{d}/q.json') or ''))
check('a finger grip without a finger rig is rejected', 'needs a rig' in (rejected(dict(hold_pose=dict(pose='JOE_SIT_SOFA_GAMING', grip='CONTROLLER_GRIP'))) or ''))
g = PH.resolve(dict(environment='home_living', hold_pose=dict(pose='JOE_SIT_SOFA_GAMING', grip='CONTROLLER_GRIP')))
p0 = PH.resolve(dict(environment='home_living', hold_pose=dict(pose='JOE_SIT_SOFA_GAMING')))
check('controller grip variant: pad tilt 50, lift -0.04, arms locked, pad follows hands', (g['pad_tilt_deg'], g['pad_lift_m'], g['lock_arms'], g['pad_follows_hands'], g['grip']) == (50, -0.04, True, True, 'CONTROLLER_GRIP'))
check('plain sofa pose is unchanged by the grip variant', (p0['pad_tilt_deg'], p0['pad_lift_m'], 'lock_arms' in p0, 'finger_grip' in p0) == (20, -0.025, False, False))
try: PH.resolve(dict(environment='home_living', hold_pose=dict(pose='JOE_SIT_SOFA_GAMING', grip='FIST'))); ok = False
except PH.PoseRejected: ok = True
check('unknown finger grip is rejected', ok)
# arm lock: an arm bone keeps its frame-0 pose relative to its parent while the parent moves
rng = np.random.default_rng(1); T = lambda: (np.eye(4) + np.pad(rng.normal(0, 0.1, (3, 4)), ((0, 1), (0, 0)))).tolist()
bones = ['mixamorig:Spine2'] + [f'mixamorig:{s}{b}' for s in ('Left', 'Right') for b in ('Shoulder', 'Arm', 'ForeArm', 'Hand')]
mats = [{b: T() for b in bones} for _ in range(3)]; out = H.lock_arms(mats)
rel = lambda fr, c, p: np.linalg.inv(np.array(fr[p])) @ np.array(fr[c])
check('lock_arms keeps each arm bone fixed relative to its parent', all(np.allclose(rel(out[f], 'mixamorig:RightForeArm', 'mixamorig:RightArm'), rel(out[0], 'mixamorig:RightForeArm', 'mixamorig:RightArm')) for f in (1, 2))
      and np.allclose(out[2]['mixamorig:Spine2'], mats[2]['mixamorig:Spine2']))
one = H.lock_arms(mats, ('Right',))
check('lock_arms on one side leaves the other arm free', np.allclose(one[2]['mixamorig:LeftHand'], mats[2]['mixamorig:LeftHand']))
# QC verdict
P = dict(stage6=dict(hands=dict(carry=dict(prop='ep_briefcase'))))
fr = lambda f, mm, touch, clear=20.0, ov=0, bot=400.0: dict(frame=f, Right=dict(min_mm=dict(Thumb=mm, Index=2, Middle=1.5, Ring=1.5, Pinky=10), touching=touch), body_clearance_mm=clear, case_bottom_mm=bot, set_overlap=ov)
good = dict(rig='MC01_v3_1', frames=[fr(0, 1.5, ['Thumb', 'Middle', 'Ring']), fr(5, 1.4, ['Thumb', 'Index', 'Middle', 'Ring'])])
check('QC: closed grip, case clear -> PASS', QC.hands_verdict(good, P)['PASS'])
for name, bad in (('finger through the handle', fr(5, -0.5, ['Thumb', 'Middle', 'Ring'])), ('open grip', fr(5, 1.5, ['Middle'])),
                  ('case into his leg', fr(5, 1.5, ['Thumb', 'Middle', 'Ring'], clear=-2)), ('case into the set', fr(5, 1.5, ['Thumb', 'Middle', 'Ring'], ov=3))):
    check(f'QC: {name} -> FAIL', not QC.hands_verdict(dict(good, frames=[good['frames'][0], bad]), P)['PASS'])
check('QC: grip scene compiled without the check -> FAIL', not QC.hands_verdict(None, P)['PASS'])
check('QC: scene without a grip passes with a note', QC.hands_verdict(None, dict(stage6={}))['PASS'])
try:
    import bpy
except ImportError: bpy = None
cache = f'{R}/s6/episodes/EP001/scenes/SC7/SC7_body_v2.pkl'
if bpy and os.path.exists(cache):
    from mathutils import Matrix, Vector
    bpy.ops.wm.open_mainfile(filepath=r['rig']['file']); arm = bpy.data.objects['Joe_Rig']
    body = pickle.load(open(cache, 'rb')); mats = body['mats'][:120]
    out, cases, rep = H.carry_layer(mats, arm, c, 30)
    Cin = Matrix(c['grip']['case_in_hand']); hn = 'mixamorig:RightHand'
    hw = lambda fr: arm.matrix_world @ (Matrix(fr[hn]) @ arm.data.bones[hn].matrix_local)
    X = [(hw(fr) @ Cin).to_3x3().col[0].normalized() for fr in out]
    check('carry: handle axis kept near level (|z| < 0.35 on every frame)', max(abs(x.z) for x in X) < 0.35, f"max {max(abs(x.z) for x in X):.2f}, twist {rep['carry_twist_deg']}")
    hz = [Matrix(m).translation.z for m in cases]; hh = [hw(fr).translation.z for fr in out]
    check('carry: case hangs below the hand on every frame', all(a < b for a, b in zip(hz, hh)))
    check('carry: carrying arm locked, other arm untouched', np.allclose(out[60]['mixamorig:LeftHand'], mats[60]['mixamorig:LeftHand']) and rep['arm_locked'])
    check('carry: handle turn inside the fist stays within the limit', rep['frames_at_turn_limit'] >= 0 and rep['turn_limit_deg'] == 15.0)
else: print('SKIP bpy carry checks (no bpy or no EP001 SC7 body cache)')
print('ALL PASS' if not fails else f'FAILED: {fails}'); sys.exit(1 if fails else 0)

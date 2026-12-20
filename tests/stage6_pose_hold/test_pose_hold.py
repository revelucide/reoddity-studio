"""O13 held poses (stage6_pose_hold): library resolution gates, and with bpy + an EP001 body cache, the pose geometry.
usage: python3 tests/stage6_pose_hold/test_pose_hold.py   (bpy part: source /tmp/av/bin/activate first; skipped without it)"""
import os, sys, json, copy, math, pickle, tempfile
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, f'{R}/s6/engine')
import stage6_pose_hold as PH
POSES, PROPS = f'{R}/library/poses/library_poses.json', f'{R}/library/props/library_props.json'
fails = []
def check(name, ok, info=''):
    print(('PASS ' if ok else 'FAIL ') + name, info); ok or fails.append(name)
def rejected(sc, **kw):
    try: PH.resolve(sc, path=kw.get('path', POSES), props_path=kw.get('props_path', PROPS)); return None
    except PH.PoseRejected as e: return str(e)

sit = PH.resolve(dict(environment='home_living', hold_pose=dict(pose='JOE_SIT_SOFA_GAMING')), path=POSES, props_path=PROPS)
check('sit pose resolves with its held controller (file + sha256)', sit['kind'] == 'sit' and sit['prop_sha256'] and os.path.exists(sit['prop_file']))
lie = PH.resolve(dict(environment='home_bedroom', hold_pose=dict(pose='JOE_LIE_BED')), path=POSES, props_path=PROPS)
check('lie pose resolves without a held prop', lie['kind'] == 'lie' and 'prop_file' not in lie)
check('unknown pose is rejected', 'not an approved' in (rejected(dict(environment='home_living', hold_pose=dict(pose='JOE_HANDSTAND'))) or ''))
check('pose in the wrong set is rejected', 'made for' in (rejected(dict(environment='office', hold_pose=dict(pose='JOE_LIE_BED'))) or ''))
with tempfile.TemporaryDirectory() as d:
    P = json.load(open(POSES)); P['poses']['JOE_LIE_BED']['status'] = 'candidate'; json.dump(P, open(f'{d}/p.json', 'w'))
    check('candidate pose is rejected', 'not an approved' in (rejected(dict(environment='home_bedroom', hold_pose=dict(pose='JOE_LIE_BED')), path=f'{d}/p.json') or ''))
    Q = json.load(open(PROPS)); Q['props']['ep_game_controller']['sha256'] = '0' * 64; os.makedirs(f'{d}/lib/props', exist_ok=True)
    os.symlink(f'{R}/library/props/ep_game_controller', f'{d}/lib/props/ep_game_controller'); os.makedirs(f'{d}/lib/x', exist_ok=True); json.dump(Q, open(f'{d}/lib/x/q.json', 'w'))
    check('held prop with a wrong sha256 is rejected', 'sha256' in (rejected(dict(environment='home_living', hold_pose=dict(pose='JOE_SIT_SOFA_GAMING')), props_path=f'{d}/lib/x/q.json') or ''))
env = dict(props=[dict(id='bed', mounted='floor', height=1.1, footprint_world=[[-0.85, 0.0], [0.85, 0.0], [0.85, 2.18], [-0.85, 2.18]])])
E2 = PH.refine_host(env, lie)
check('lie: bed box becomes mattress + headboard for camera checks', sorted(p['height'] for p in E2['props']) == [0.64, 1.1] and all(p['id'] == 'bed' for p in E2['props']) and env['props'][0]['height'] == 1.1)
bad = dict(lie, host_profile=[dict(y=[0.0, 2.5], height=0.6)])
try: PH.refine_host(env, bad); ok = False
except PH.PoseRejected: ok = True
check('host profile outside the footprint is rejected', ok)
check('sit pose without a profile leaves the set as is', PH.refine_host(env, sit) is env)
import stage6_qc as QC
arms_side = [[(0.2, 1.2, 0.7), (0.2, 0.9, 0.7), (0.2, 0.65, 0.7), (0.2, 0.55, 0.7)], [(-0.2, 1.2, 0.7), (-0.2, 0.9, 0.7), (-0.2, 0.65, 0.7), (-0.2, 0.55, 0.7)]]
lying = dict(arms=arms_side, head=(0, 1.5, 0.72), hips=(0, 0.9, 0.64), hold_pose='JOE_LIE_BED')
standing = dict(arms=arms_side, head=(0, 1.2, 1.6), hips=(0, 1.2, 0.95))
check('QC: arms along his sides while lying are not raised', QC.upper_arm_from_down(arms_side, 0, QC.body_down(lying)) < 10)
check('QC: the same arms on a standing Joe still count as raised (world down unchanged)', QC.upper_arm_from_down(arms_side, 0, QC.body_down(standing)) > 80 and QC.body_down(standing) == [0.0, 0.0, -1.0])
import stage6_sleep as SLEEP
Pz = dict(frames=45, duration=1.5, face=dict(segments=[dict(expr='LIB_ASLEEP', t=0.0)]), stage6=dict(hold_pose=dict(kind='lie')))
fz = [dict(LID_DROOP_L=0.3, LID_DROOP_R=0.3, BLINK_L=0.0, BLINK_R=0.0) for _ in range(45)]; iz = [dict(blink=0.0) for _ in range(45)]
cl = SLEEP.apply(Pz, fz, iz, names={'LIB_ASLEEP'})
check('O17: asleep closes the eyes for the whole shot while lying', len(cl) == 45 and all(w['BLINK_L'] == 1.0 and w['LID_DROOP_L'] == 0.0 for w in fz) and all(i['asleep'] for i in iz))
try: SLEEP.windows(dict(Pz, stage6=dict(hold_pose=dict(kind='sit'))), names={'LIB_ASLEEP'}); ok = False
except SLEEP.SleepRejected: ok = True
check('O17: asleep is rejected unless Joe lies in a held pose', ok)
check('O17: no asleep segment, no closed frames', SLEEP.apply(dict(Pz, face=dict(segments=[dict(expr='EXP_01_NEUTRAL', t=0.0)]), stage6={}), fz, iz, names={'LIB_ASLEEP'}) == [])
lib = json.load(open(PROPS))['props']
check('held/duvet props are registered with LIB_ materials', all(lib[k]['material_prefix'] == 'LIB_' and lib[k]['status'] in ('approved', 'approved-delegated') for k in ('ep_game_controller', 'ep_duvet_single')))

try:
    import bpy
    from mathutils import Vector
except ImportError: bpy = None
cache = lambda s: f'/home/claude/work/s6/episodes/EP001/scenes/{s}/{s}_body_v2.pkl'
if bpy is None or not os.path.exists(cache('SC4')): print('SKIP geometry checks (needs bpy and the EP001 scene caches)')
else:
    bpy.ops.wm.open_mainfile(filepath='/home/claude/work/s3b/cand/MC01_v3_FACE_CANDIDATE_s3b.blend')   # Joe's approved face candidate (read only)
    arm = bpy.data.objects['Joe_Rig']
    rest = {b.name: dict(head=list(b.head_local), tail=list(b.tail_local), parent=b.parent.name if b.parent else None) for b in arm.data.bones}
    M = [list(r) for r in arm.matrix_world]
    def lengths(fr):
        return {b: (PH._tail(fr, rest, b) - PH._joint(fr, rest, b)).length for b in fr}
    for sid, spec in (('SC4', sit), ('SC5', lie)):
        body = pickle.load(open(cache(sid), 'rb')); nb, pad, rep = PH.apply(body, spec, M, rest)
        from mathutils import Matrix
        f0 = {b: Matrix(m) for b, m in body['mats'][0].items()}; f1 = {b: Matrix(m) for b, m in nb['mats'][0].items()}
        L0, L1 = lengths(f0), lengths(f1); worst = max(abs(L0[b] - L1[b]) for b in L0)
        check(f'{sid}: every bone keeps its length (rotations + one placement only)', worst < 1e-4, f'{worst:.2e} m')
        check(f'{sid}: frame count unchanged', len(nb['mats']) == len(body['mats']))
        if spec['kind'] == 'sit':
            h = nb['states'][0]['hips']; d = math.hypot(h[0] - spec['pos'][0], h[1] - spec['pos'][1])
            check('sit: hips on the seat mark', d < 0.02 and abs(h[2] - spec['pos'][2]) < 0.02, (h, spec['pos']))
            c = Matrix(pad[0]).translation; hands = [Vector(x) for x in nb['states'][0]['hands']]
            check('sit: controller between both hands', all((c - x).length < 0.16 for x in hands), [round((c - x).length, 3) for x in hands])
        else:
            hd = nb['states'][0]['head']; check('lie: head on the pillow mark', (Vector(hd) - Vector(spec['head_at'])).length < 0.07, hd)   # head_tuck lifts the head joint ~5 cm (chin to chest)
            check('lie: lying flat (head and hips within 0.15 m height)', abs(hd[2] - nb['states'][0]['hips'][2]) < 0.15)

# O20: sleep-only lid corrective keys only on lid_fix expressions; QC verdict on the measured data
import stage6_qc as QCZ
fz2 = [dict() for _ in range(45)]; iz2 = [dict(blink=0.0) for _ in range(45)]
SLEEP.apply(Pz, fz2, iz2, names={'LIB_ASLEEP'}, lid_names={'LIB_ASLEEP'})
check('O20: lid corrective keyed on asleep frames', all(w.get(SLEEP.LID_KEY) == 1.0 and w.get(SLEEP.EYE_KEY) == 1.0 for w in fz2))
fz3 = [dict() for _ in range(45)]; SLEEP.apply(Pz, fz3, [dict(blink=0.0) for _ in range(45)], names={'LIB_ASLEEP'})
check('O20: no lid corrective without lid_fix', all(SLEEP.LID_KEY not in w for w in fz3))
okd = dict(ray_grid=[1620, 2880], per_frame=[dict(frame=f, eye_px_L=0, eye_px_R=0, flipped=0, collapsed=0, min_area_ratio=0.3) for f in range(3)])
check('O20 QC: clean frames pass', QCZ.sleep_eyes(okd, 0.1)['PASS'])
bad = dict(okd, per_frame=okd['per_frame'][:2] + [dict(frame=2, eye_px_L=1, eye_px_R=0, flipped=0, collapsed=0, min_area_ratio=0.3)])
check('O20 QC: one eye pixel fails', not QCZ.sleep_eyes(bad, 0.1)['PASS'])
bad2 = dict(okd, per_frame=okd['per_frame'][:2] + [dict(frame=2, eye_px_L=0, eye_px_R=0, flipped=1, collapsed=0, min_area_ratio=0.3)])
check('O20 QC: one folded lid triangle fails', not QCZ.sleep_eyes(bad2, 0.1)['PASS'])
check('O20 QC: sleeping scene without data fails', not QCZ.sleep_eyes(None, 0.1)['PASS'])
check('O20 QC: no sleeping shot passes', QCZ.sleep_eyes(None, 0)['PASS'])

print('ALL PASS' if not fails else f'FAILED: {fails}'); sys.exit(1 if fails else 0)

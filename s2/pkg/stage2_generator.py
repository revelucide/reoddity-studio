# MC_01 Stage 2 generator (deterministic). usage:
#   stage2_generator.py LOCO_BASE.blend OUTDIR [FAMILIES|all]
# LOCO_BASE.blend = accepted locomotion on MC_01 v3 (action 'Loco_IK'); only read.
# Writes OUTDIR/stage2_stance.blend (action UB2_STANCE: isolated presets + combos on one timeline, legs IK to fixed feet),
#        OUTDIR/stage2_walk.blend (one action per walking clip, legs/pelvis untouched), OUTDIR/stage2_clips.json, OUTDIR/reject_tests.json.
# The stance leg/hip machinery is the approved Stage 1 ub_build.py procedure (same values), reused here without modifying that file.
import bpy, sys, math, json
from mathutils import Matrix, Vector
D = '/home/claude/work/s2'; sys.path.insert(0, D); sys.path.insert(0, '/home/claude/work/stage1_approved')
import s2_lib as S, s2_rig
from ub_lib import P, FPS, apply_rotations
BASE, OUTD, FAM = sys.argv[-3:]
PR = json.load(open(f'{D}/stage2_presets.json')); SEEDS = json.load(open(f'{D}/stage2_seeds.json'))['seeds']
G = 2.0
fams = None if FAM == 'all' else set(FAM.split(','))

# ---------------- clip list
stance, walk = [], []
for n in PR['presets']:
    p = S.resolve(PR, n)
    if fams and p['family'][0] not in fams: continue
    stance.append((n, p['length'], S.build_clip(PR, SEEDS[n], p['length'], [(n, 0.0)], isolated=True), p['family']))
if not fams:
    for n, c in PR['combos'].items():
        stance.append((n, c['length'], S.build_clip(PR, SEEDS[n], c['length'], c['place'], c['s1'], look_override=c.get('look_override', False)), 'COMBO'))
        stance.append(('_REF_' + n, c['length'], S.build_clip(PR, SEEDS[n], c['length'], [], c['s1']), 'REF'))   # QA reference: same base, no Stage 2
    for n, c in PR['walk'].items():
        a, b = c['loco_frames']; walk.append((n, a, b, S.build_clip(PR, SEEDS[n], (b - a) / FPS, c['place'], c['s1'], base='WALK')))
rej = {}
for n, c in PR['reject_tests'].items():
    try: S.build_clip(PR, 1, 5.0, c['place'], c.get('s1', []), base=c['base']); rej[n] = dict(expected=c['expect'], result='NOT REJECTED')
    except ValueError as e: rej[n] = dict(expected=c['expect'], result='rejected', reason=str(e))
json.dump(rej, open(f'{OUTD}/reject_tests.json', 'w'), indent=1, sort_keys=True)

# ---------------- stance: approved Stage 1 leg/hip procedure
bpy.ops.wm.open_mainfile(filepath=BASE); sc = bpy.context.scene; sc.render.fps = FPS
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; PB = arm.pose.bones; MW = arm.matrix_world; B = arm.data.bones
arm.animation_data.action = None
RIG = s2_rig.Rig(arm)
REST_W = {b.name: (MW @ b.matrix_local) for b in B}
L_LEG = B[P + 'LeftUpLeg'].length + B[P + 'LeftLeg'].length
HIP_OFF = {s: REST_W[P + nm + 'UpLeg'].translation - REST_W[P + 'Hips'].translation for s, nm in (('L', 'Left'), ('R', 'Right'))}
W_IDLE, TOE_OUT, ANKLE_Z = 0.13, math.radians(4), 0.091
FOOT = {'L': (Vector((W_IDLE, 0.0, ANKLE_Z)), TOE_OUT), 'R': (Vector((-W_IDLE, 0.0, ANKLE_Z)), -TOE_OUT)}
def fwd(y): return Vector((math.sin(y), -math.cos(y), 0))
def hips_rot(h): return Matrix.Rotation(math.radians(h['yaw']), 3, 'Z') @ Matrix.Rotation(math.radians(h['roll']), 3, 'Y') @ Matrix.Rotation(math.radians(h['pitch']), 3, 'X')
def hips_height(h):
    R = hips_rot(h); side = h['dx'] / 0.045 if h['dx'] else 0.0; lim = []
    for s in 'LR':
        sup = (side > 0 and s == 'L') or (side < 0 and s == 'R'); k = abs(side)
        reach = (0.993 + 0.002 * k) if sup else (0.993 - 0.008 * k)
        hj = R @ HIP_OFF[s]; an = FOOT[s][0]
        dh = Vector((h['dx'] + hj.x - an.x, h['dy'] + hj.y - an.y, 0)).length
        lim.append(an.z + math.sqrt(max(1e-6, (reach * L_LEG) ** 2 - dh * dh)) - hj.z)
    return min(lim)
def set_hips(h):
    hb = PB[P + 'Hips']; Rr = REST_W[P + 'Hips'].to_3x3()
    M = Matrix.Translation(Vector((h['dx'], h['dy'], hips_height(h)))) @ (hips_rot(h) @ Rr).to_4x4()
    m = MW.inverted() @ M; hb.matrix = Matrix.LocRotScale(m.translation, m.to_quaternion(), (1, 1, 1)); hb.scale = (1, 1, 1)

timeline = []; t0 = 0.0
for name, L, clip, fam in stance:
    timeline.append((name, int(round(t0 * FPS)), int(round(L * FPS)), S.Performer(clip), fam)); t0 += L + G
NF = timeline[-1][1] + timeline[-1][2] + 1
frames = {}
for name, f0, n, pf, _ in timeline:
    for i in range(n + 1): frames[f0 + i] = pf.frame(i)
neutral = S.Performer(S.build_clip(PR, 1, 1.0, [], isolated=True)).frame(0)
def pose_at(f):
    fr = frames.get(f, neutral); RIG.pose_upper(fr); set_hips(fr['hips']); bpy.context.view_layer.update()
def empty(n):
    e = bpy.data.objects.new(n, None); sc.collection.objects.link(e); e.rotation_mode = 'QUATERNION'; return e
cons = {}
for s, nm in (('L', 'Left'), ('R', 'Right')):
    an, fy = FOOT[s]; tg, po, fr_, tr_ = empty('IK_t' + s), empty('IK_p' + s), empty('FR' + s), empty('TR' + s)
    tg.location = an
    fr_.rotation_quaternion = (Matrix.Rotation(fy, 3, 'Z') @ REST_W[P + nm + 'Foot'].to_3x3()).to_quaternion()
    tr_.rotation_quaternion = (Matrix.Rotation(fy, 3, 'Z') @ REST_W[P + nm + 'ToeBase'].to_3x3()).to_quaternion()
    po.location = an + Vector((0, 0, 0.45)) + fwd(0.6 * fy) * 0.6
    c = PB[P + nm + 'Leg'].constraints.new('IK'); c.target = tg; c.pole_target = po; c.chain_count = 2; c.use_stretch = False; c.use_tail = True
    cr = PB[P + nm + 'Foot'].constraints.new('COPY_ROTATION'); cr.target = fr_
    ct = PB[P + nm + 'ToeBase'].constraints.new('COPY_ROTATION'); ct.target = tr_
    cons[s] = (c, cr, ct)
def knee_err(s, ang):
    cons[s][0].pole_angle = math.radians(ang); pose_at(-1); nm = 'Left' if s == 'L' else 'Right'
    k = MW @ PB[P + nm + 'Leg'].head; h = MW @ PB[P + nm + 'UpLeg'].head
    rk = REST_W[P + nm + 'Leg'].translation - REST_W[P + nm + 'UpLeg'].translation
    return ((k - h).normalized() - rk.normalized()).length
pole = {}
for s in 'LR':
    best = min(range(-180, 180, 5), key=lambda a: knee_err(s, a))
    pole[s] = min([best + d * 0.5 for d in range(-10, 11)], key=lambda a: knee_err(s, a)); cons[s][0].pole_angle = math.radians(pole[s])
clean = lambda m: Matrix.LocRotScale(m.translation, m.to_quaternion(), (1, 1, 1))
LEGB = ('UpLeg', 'Leg', 'Foot', 'ToeBase'); store = {}
for f in range(NF):
    sc.frame_set(f); pose_at(f)
    for s, nm in (('L', 'Left'), ('R', 'Right')): store[(s, f)] = [clean(PB[P + nm + b].matrix) for b in LEGB]
for s, nm in (('L', 'Left'), ('R', 'Right')):
    PB[P + nm + 'Leg'].constraints.remove(cons[s][0]); PB[P + nm + 'Foot'].constraints.remove(cons[s][1]); PB[P + nm + 'ToeBase'].constraints.remove(cons[s][2])
for o in list(bpy.data.objects):
    if o.name.startswith(('IK_', 'FR', 'TR')) and o.type == 'EMPTY': bpy.data.objects.remove(o)
act = bpy.data.actions.new('UB2_STANCE'); arm.animation_data.action = act
for f in range(NF):
    sc.frame_set(f); pose_at(f)
    for s, nm in (('L', 'Left'), ('R', 'Right')):
        for b, m in zip(LEGB, store[(s, f)]):
            bpy.context.view_layer.update(); PB[P + nm + b].matrix = m; PB[P + nm + b].scale = (1, 1, 1); PB[P + nm + b].location = (0, 0, 0)
    bpy.context.view_layer.update()
    for pb in PB: pb.keyframe_insert('rotation_quaternion', frame=f)
    PB[P + 'Hips'].keyframe_insert('location', frame=f)
RIG.reset(); sc.frame_start, sc.frame_end = 0, NF - 1
for a in list(bpy.data.actions):
    if a.name not in ('UB2_STANCE', 'Loco_IK'): bpy.data.actions.remove(a)
bpy.ops.wm.save_as_mainfile(filepath=f'{OUTD}/stage2_stance.blend')
def extrema(pf, n):
    mx = {}
    for i in range(n + 1):
        fr = pf.frame(i)
        for (b, c), v in fr['arms'].items():
            k = f'{b}.{c}'; lo, hi = mx.get(k, (v, v)); mx[k] = (min(lo, v), max(hi, v))
    return {k: [round(a, 2), round(b, 2)] for k, (a, b) in mx.items()}
meta = dict(fps=FPS, stance_frames=NF, pole_angle=pole,
            clips=[dict(name=n, start=f0, frames=k + 1, base='STANCE', family=fam, arm_channel_range=extrema(pf, k)) for n, f0, k, pf, fam in timeline])

# ---------------- walking: Stage 2 on top of the accepted locomotion (hips + legs untouched; arms taken over by envelope)
if walk:
    bpy.ops.wm.open_mainfile(filepath=BASE); sc = bpy.context.scene
    arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; PB = arm.pose.bones
    for pb in PB: pb.rotation_mode = 'QUATERNION'
    loco = bpy.data.actions['Loco_IK']; arm.animation_data.action = None
    RIG = s2_rig.Rig(arm)                                  # carry pose + arm axes from the same reference state
    for name, a, b, clip in walk:
        pf = S.Performer(clip, base='WALK'); vals = []
        for f in range(a, b + 1):
            arm.animation_data.action = loco; sc.frame_set(f); bpy.context.view_layer.update()
            hb = PB[P + 'Hips']; R = arm.matrix_world.to_3x3() @ hb.matrix.to_3x3() @ arm.data.bones[P + 'Hips'].matrix_local.to_3x3().inverted()
            fv = R @ Vector((0, -1, 0)); heading = math.atan2(fv.x, -fv.y)
            fr = pf.frame(f - a)
            for k in fr['rot']: assert 'Leg' not in k[0] and 'Foot' not in k[0] and k[0] != 'Hips'
            loco_q = {s + bb: PB[P + s + bb].rotation_quaternion.copy() for s in ('Left', 'Right') for bb in ('Arm', 'ForeArm', 'Hand')}
            w = S.side_weight(clip['env'], (f - a) / FPS)
            arm.animation_data.action = None                   # stop the action re-evaluating while we pose
            S.apply_arms(arm, RIG.carry_q, RIG.axes, fr['arms'], weight={s: w.get(s, 0.0) for s in ('Left', 'Right')}, loco_q=loco_q)
            bpy.context.view_layer.update(); apply_rotations(arm, fr['rot'], heading); bpy.context.view_layer.update()
            vals.append({pb.name: (pb.rotation_quaternion.copy(), pb.location.copy()) for pb in PB})
        na = bpy.data.actions.new(name); na.use_fake_user = True; arm.animation_data.action = na
        for i, v in enumerate(vals):
            for pb in PB:
                pb.rotation_quaternion, pb.location = v[pb.name]; pb.keyframe_insert('rotation_quaternion', frame=i); pb.keyframe_insert('location', frame=i)
        meta['clips'].append(dict(name=name, start=0, frames=len(vals), base='WALK', loco_frames=[a, b], family='WALK',
                                  arm_channel_range=extrema(pf, b - a)))
    arm.animation_data.action = None
    bpy.ops.wm.save_as_mainfile(filepath=f'{OUTD}/stage2_walk.blend')
json.dump(meta, open(f'{OUTD}/stage2_clips.json', 'w'), indent=1, sort_keys=True)
print('S2 BUILD DONE', NF, 'stance frames;', len(meta['clips']), 'clips; pole', pole)

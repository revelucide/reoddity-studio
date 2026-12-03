# Stage-1 QC per clip. usage: ub_qc.py STANCE_IK.blend WALK.blend LOCO_BASE.blend CLIPS.json OUT.json
import bpy, sys, json, math, numpy as np
from mathutils import Vector, Quaternion
from mathutils.bvhtree import BVHTree
sys.path.insert(0, '/home/claude/work/ub'); from ub_lib import LIMITS, SH_LIM, P
ST, WK, LB, CJ, OUT = sys.argv[-5:]
meta = json.load(open(CJ)); FPS = meta['fps']
OWNED = ['Spine', 'Spine1', 'Spine2', 'Neck', 'Head', 'LeftShoulder', 'RightShoulder']
ALLOW = {b: math.sqrt(LIMITS[b]['yaw'] ** 2 + max(LIMITS[b]['up'], LIMITS[b]['down']) ** 2 + LIMITS[b]['roll'] ** 2) for b in LIMITS}
ALLOW.update({'LeftShoulder': math.hypot(SH_LIM['elevate'], SH_LIM['retract']), 'RightShoulder': math.hypot(SH_LIM['elevate'], SH_LIM['retract'])})

def setup(fn, act):
    bpy.ops.wm.open_mainfile(filepath=fn); a = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
    if act: a.animation_data.action = bpy.data.actions[act]
    return a, bpy.context.scene
def wco(o):
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); c = np.empty(len(ev.data.vertices) * 3); ev.data.vertices.foreach_get('co', c)
    M = np.array(ev.matrix_world); return c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], ev
def local_q(arm, b):  # parent-relative world rotation of a pose bone
    pb = arm.pose.bones[P + b]; R = (arm.matrix_world.to_3x3() @ pb.matrix.to_3x3()).to_quaternion()
    if pb.parent: R = (arm.matrix_world.to_3x3() @ pb.parent.matrix.to_3x3()).to_quaternion().inverted() @ R
    return R
def ang(q): return math.degrees(2 * math.acos(min(1.0, abs(q.w))))

def deform_setup(arm, sc, f_ref):
    sc.frame_set(f_ref); M = {n: bpy.data.objects[n] for n in ('Face', 'TShirt', 'Arms', 'Shorts')}; ref = {}
    for n in ('Face', 'TShirt', 'Arms'):
        c, _ = wco(M[n]); e = np.empty(len(M[n].data.edges) * 2, dtype=np.int64); M[n].data.edges.foreach_get('vertices', e); e = e.reshape(-1, 2)
        L = np.linalg.norm(c[e[:, 0]] - c[e[:, 1]], axis=1); k = L > 5e-4; ref[n] = (e[k], L[k])
    # neck skin covered by the shirt at the neutral frame (for collar poke)
    cf, _ = wco(M['Face']); cs, es = wco(M['TShirt']); T = BVHTree.FromPolygons([Vector(p) for p in cs], [p.vertices[:] for p in es.data.polygons])
    a0 = arm.matrix_world @ arm.pose.bones[P + 'Spine'].head; u = ((arm.matrix_world @ arm.pose.bones[P + 'Neck'].head) - a0).normalized()
    cov = []
    for i, p in enumerate(cf):
        if not (1.30 < p[2] < 1.48): continue
        v = Vector(p); d = v - a0; r = d - u * d.dot(u)
        if r.length < 1e-4 or r.length > 0.22: continue
        r.normalize()
        if T.ray_cast(v + r * 1e-4, r, 0.06)[0] is not None: cov.append(i)
    return M, ref, cov
def deform(arm, M, ref, cov):
    out = {}
    for n in ('Face', 'TShirt', 'Arms'):
        c, _ = wco(M[n]); e, L0 = ref[n]; r = np.linalg.norm(c[e[:, 0]] - c[e[:, 1]], axis=1) / L0
        out[n] = int((np.abs(r - 1) > 0.30).sum())
    cf, _ = wco(M['Face']); cs, es = wco(M['TShirt']); T = BVHTree.FromPolygons([Vector(p) for p in cs], [p.vertices[:] for p in es.data.polygons])
    a0 = arm.matrix_world @ arm.pose.bones[P + 'Spine'].head; u = ((arm.matrix_world @ arm.pose.bones[P + 'Neck'].head) - a0).normalized(); poke = 0
    for i in cov:
        v = Vector(cf[i]); d = v - a0; r = d - u * d.dot(u)
        if r.length < 1e-4: continue
        r.normalize()
        if T.ray_cast(v + r * 1e-4, r, 0.06)[0] is not None: continue
        h = T.ray_cast(v - r * 1e-4, -r, 0.04)
        if h[0] is not None and h[3] > 0.002: poke += 1
    # shorts through shirt hem (v3 metric, compact): shorts verts near the hem outside the shirt where the shirt exists
    ch, eh = wco(M['Shorts']); hb = arm.matrix_world @ arm.pose.bones[P + 'Hips'].head; hp = 0
    for p in ch[(ch[:, 2] > 0.86) & (ch[:, 2] < 1.02)]:
        v = Vector(p); r = Vector((v.x - hb.x, v.y - hb.y, 0))
        if r.length < 1e-4: continue
        r.normalize()
        if T.ray_cast(v + r * 1e-4, r, 0.10)[0] is not None: continue
        h = T.ray_cast(v - r * 1e-4, -r, 0.06)
        if h[0] is not None and h[3] > 0.002: hp += 1
    out['collar_poke'] = poke; out['hem_poke'] = hp
    return out

def clip_series(arm, sc, f0, n, M=None, ref=None, cov=None, deform_step=3, base_def=None):
    shoes = bpy.data.objects['Shoes']; s0 = None; foot = 0.0; hips = []; knees = []; Q = {b: [] for b in OWNED}; D = []; flips = 0
    for i in range(n):
        f = f0 + i; sc.frame_set(f)
        c, _ = wco(shoes)
        if s0 is None: s0 = c; sole = np.where(c[:, 2] < 0.012)[0]          # sole / ground-contact vertices
        foot = max(foot, float(np.linalg.norm(c[sole] - s0[sole], axis=1).max()))
        hips.append(list(arm.matrix_world @ arm.pose.bones[P + 'Hips'].head))
        for s in ('Left', 'Right'):
            h = arm.matrix_world @ arm.pose.bones[P + s + 'UpLeg'].head; k = arm.matrix_world @ arm.pose.bones[P + s + 'Leg'].head; a = arm.matrix_world @ arm.pose.bones[P + s + 'Foot'].head
            knees.append(math.degrees((h - k).angle(a - k)))
            line = a - h; t = (k - h).dot(line) / line.length_squared; off = k - (h + line * t)
            if off.length > 0.005 and off.y > 0: flips += 1          # knee must point forward (-Y)
        for b in OWNED: Q[b].append(local_q(arm, b))
        if M and i % deform_step == 0: D.append(deform(arm, M, ref, cov))
    return dict(foot=foot, hips=np.array(hips), knees=np.array(knees), Q=Q, D=D, flips=flips)

def motion_stats(Q, ref_q):
    r = {}
    for b, qs in Q.items():
        a = np.array([ang(ref_q[b].inverted() @ q) for q in qs])              # rotation away from neutral
        w = np.array([ang(qs[i].inverted() @ qs[i + 1]) for i in range(len(qs) - 1)]) * FPS   # deg/s
        acc = np.abs(np.diff(w)) * FPS if len(w) > 1 else np.array([0.0])
        r[b] = dict(max_dev=round(float(a.max()), 2), allow=round(ALLOW[b], 1), vmax=round(float(w.max()), 1), amax=round(float(acc.max()), 0),
                    final=round(float(a[-1]), 2), peak=round(float(a.max()), 2))
    return r

R = {'clips': {}}
arm, sc = setup(ST, 'UB_STANCE_IK')
neutral_f = [c['start'] for c in meta['clips'] if c['name'] == 'SHIFT_LEFT'][0] + 2      # static neutral frame
sc.frame_set(neutral_f); ref_q = {b: local_q(arm, b) for b in OWNED}
M, ref, cov = deform_setup(arm, sc, neutral_f); base_def = deform(arm, M, ref, cov)
R['neutral_deform'] = base_def
for c in meta['clips']:
    if c['base'] != 'STANCE': continue
    s = clip_series(arm, sc, c['start'], c['frames'], M, ref, cov)
    ms = motion_stats(s['Q'], ref_q); h = s['hips']
    d = {k: max(x[k] for x in s['D']) for k in s['D'][0]}
    rec = dict(sole_motion_mm=round(s['foot'] * 1000, 2), pelvis_xy_range_mm=round(float(np.ptp(h[:, 0]) + np.ptp(h[:, 1])) * 1000, 1),
               pelvis_z_range_mm=round(float(np.ptp(h[:, 2])) * 1000, 1), knee_deg=[round(float(s['knees'].min()), 1), round(float(s['knees'].max()), 1)],
               knee_flips=s['flips'], deform_max=d,
               joint_within_limits=all(v['max_dev'] <= v['allow'] + 0.5 for v in ms.values()),
               max_ang_vel=max(v['vmax'] for v in ms.values()), max_ang_acc=max(v['amax'] for v in ms.values()), bones=ms)
    if c['name'].startswith(('LOOK_', 'HEAD_', 'TORSO_')) and c['name'] != 'LOOK_RETURN_NEUTRAL':
        rec['overshoot_pct'] = round(max((v['peak'] - v['final']) / max(v['final'], 0.5) * 100 for b, v in ms.items() if v['final'] > 1.0), 1)
    if c['name'].startswith('IDLE_'):
        sp = np.array([ang(ref_q['Spine2'].inverted() @ q) for q in s['Q']['Spine2']])
        x = sp - sp.mean(); F = np.abs(np.fft.rfft(x)) ** 2; fr = np.fft.rfftfreq(len(x), 1 / FPS)
        rec['breath_hf_energy_pct'] = round(float(F[fr > 2.0].sum() / max(F.sum(), 1e-12) * 100), 3)
        # cycles: peaks of the chest signal
        pk = [i for i in range(1, len(sp) - 1) if sp[i] >= sp[i - 1] and sp[i] > sp[i + 1] and sp[i] > np.percentile(sp, 60)]
        per = np.diff(pk) / FPS if len(pk) > 2 else np.array([0.0]); amps = sp[pk] if pk else np.array([0.0])
        rec['breath_cycles'] = len(pk); rec['breath_period_s'] = round(float(per.mean()), 2) if len(per) else 0
        rec['breath_period_cv_pct'] = round(float(per.std() / max(per.mean(), 1e-6) * 100), 1); rec['breath_amp_cv_pct'] = round(float(amps.std() / max(amps.mean(), 1e-6) * 100), 1)
    R['clips'][c['name']] = rec
    print(c['name'], {k: v for k, v in rec.items() if k != 'bones'})
# walking combos vs the accepted locomotion: feet + pelvis + legs must be bit-identical
arm_l, sc_l = setup(LB, 'Loco_IK'); loco = {}
for c in meta['clips']:
    if c['base'] != 'WALK': continue
    a0, a1 = c['loco_frames']; rows = []
    for f in range(a0, a1 + 1):
        sc_l.frame_set(f); rows.append(([list(arm_l.matrix_world @ arm_l.pose.bones[P + b].head) for b in ('Hips', 'LeftFoot', 'RightFoot', 'LeftToeBase', 'RightToeBase', 'LeftLeg', 'RightLeg')],
                                        wco(bpy.data.objects['Shoes'])[0]))
    loco[c['name']] = rows
arm, sc = setup(WK, None)
for c in meta['clips']:
    if c['base'] != 'WALK': continue
    arm.animation_data.action = bpy.data.actions[c['name']]; dj = 0; ds = 0
    sc.frame_set(0); ref_w = None
    for i, (joints, shoe) in enumerate(loco[c['name']]):
        sc.frame_set(i)
        jj = [list(arm.matrix_world @ arm.pose.bones[P + b].head) for b in ('Hips', 'LeftFoot', 'RightFoot', 'LeftToeBase', 'RightToeBase', 'LeftLeg', 'RightLeg')]
        dj = max(dj, float(np.abs(np.array(jj) - np.array(joints)).max())); ds = max(ds, float(np.abs(wco(bpy.data.objects['Shoes'])[0] - shoe).max()))
    s = clip_series(arm, sc, 0, c['frames'])
    # rotation of upper bones relative to the locomotion's own upper body is the additive layer: check vs limits
    R['clips'][c['name']] = dict(legs_pelvis_max_diff_vs_loco_mm=round(dj * 1000, 4), shoe_mesh_max_diff_vs_loco_mm=round(ds * 1000, 4),
                                 knee_flips=s['flips'], max_ang_vel=max(motion_stats(s['Q'], {b: s['Q'][b][0] for b in OWNED})[b]['vmax'] for b in OWNED))
    print(c['name'], R['clips'][c['name']])
json.dump(R, open(OUT, 'w'), indent=1); print('UB QC DONE')

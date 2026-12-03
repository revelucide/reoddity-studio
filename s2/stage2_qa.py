# MC_01 Stage 2 QC. usage: stage2_qa.py STANCE_IK.blend WALK.blend|- LOCO_BASE.blend CLIPS.json OUT.json
# Reuses the approved Stage 1 ub_qc.py measurement functions (executed from the read-only copy, unmodified) and adds arm checks.
import bpy, sys, json, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
D = '/home/claude/work/s2'; sys.path.insert(0, D); sys.path.insert(0, '/home/claude/work/stage1_approved')
src = open('/home/claude/work/stage1_approved/ub_qc.py').read().split("R = {'clips': {}}")[0]
exec(compile(src.replace("sys.path.insert(0, '/home/claude/work/ub')", "sys.path.insert(0, '/home/claude/work/stage1_approved')"), 'ub_qc.py', 'exec'))
import s2_lib as S
ARMB = S.ARM_BONES
OWNED = OWNED + ARMB                                       # motion stats now include the arms (clip_series reads OWNED globally)
for b in ARMB: ALLOW[b] = 180.0                            # arm limits are verified on the commanded channels (exact), see below

# ---------------- extra deformation checks
def groups(o, names, thr):
    gi = {o.vertex_groups[P + n].index for n in names}
    return np.array([v.index for v in o.data.vertices if any(g.group in gi and g.weight > thr for g in v.groups)])
def setup_extra(arm, sc, f_ref):
    global UPPER, HANDS, COVER_SL, BODY, E_ARMS, L_BIND, ARMS
    ARMS = bpy.data.objects['Arms']
    UPPER = {s: groups(ARMS, [s + 'Arm'], 0.5) for s in ('Left', 'Right')}
    HANDS = groups(ARMS, ['LeftHand', 'RightHand'], 0.5)
    BODY = [bpy.data.objects[n] for n in ('TShirt', 'Shorts', 'Legs')]
    e = np.empty(len(ARMS.data.edges) * 2, dtype=np.int64); ARMS.data.edges.foreach_get('vertices', e); E_ARMS = e.reshape(-1, 2)
    c = np.empty(len(ARMS.data.vertices) * 3); ARMS.data.vertices.foreach_get('co', c); c = c.reshape(-1, 3)     # bind-pose (rest) mesh
    L_BIND = np.linalg.norm(c[E_ARMS[:, 0]] - c[E_ARMS[:, 1]], axis=1); k = L_BIND > 5e-4; E_ARMS = E_ARMS[k]; L_BIND = L_BIND[k]
    sc.frame_set(f_ref); ca, _ = wco(ARMS); T = shirt_bvh(); COVER_SL = {}
    for s in ('Left', 'Right'):
        h, t = bone_axis(arm, s); ids = []
        for i in UPPER[s]:
            r = radial(Vector(ca[i]), h, t)
            if r is not None and T.ray_cast(Vector(ca[i]) + r * 1e-4, r, 0.05)[0] is not None: ids.append(i)
        COVER_SL[s] = ids
    global BASE_PEN
    BASE_PEN = set(); BASE_PEN = extra(arm)['_flagged']
def bone_axis(arm, s):
    pb = arm.pose.bones[P + s + 'Arm']; return arm.matrix_world @ pb.head, arm.matrix_world @ pb.tail
def radial(v, h, t):
    u = (t - h).normalized(); d = v - h; r = d - u * d.dot(u)
    return r.normalized() if r.length > 1e-4 else None
def shirt_bvh():
    cs, es = wco(bpy.data.objects['TShirt']); return BVHTree.FromPolygons([Vector(p) for p in cs], [p.vertices[:] for p in es.data.polygons])
def extra(arm):
    ca, _ = wco(ARMS); T = shirt_bvh(); out = {}
    poke = 0
    for s in ('Left', 'Right'):
        h, t = bone_axis(arm, s)
        for i in COVER_SL[s]:
            v = Vector(ca[i]); r = radial(v, h, t)
            if r is None or T.ray_cast(v + r * 1e-4, r, 0.05)[0] is not None: continue
            hit = T.ray_cast(v - r * 1e-4, -r, 0.04)
            if hit[0] is not None and hit[3] > 0.002: poke += 1
    out['sleeve_poke'] = poke
    flagged = {}
    axes = {'TShirt': [('Spine', 'Neck')], 'Shorts': [('LeftUpLeg', 'LeftLeg'), ('RightUpLeg', 'RightLeg')], 'Legs': [('LeftUpLeg', 'LeftLeg'), ('RightUpLeg', 'RightLeg')]}
    for o in BODY:
        cb, ev = wco(o); Tb = BVHTree.FromPolygons([Vector(p) for p in cb], [p.vertices[:] for p in ev.data.polygons])
        zmin = float(cb[:, 2].min())
        segs = [(arm.matrix_world @ arm.pose.bones[P + a].head, arm.matrix_world @ arm.pose.bones[P + b].head) for a, b in axes[o.name]]
        for i in HANDS:
            v = Vector(ca[i]); loc, nrm, idx, dist = Tb.find_nearest(v, 0.03)
            if loc is None: continue
            if o.name == 'TShirt' and loc.z < zmin + 0.05: continue          # open hem: inside/outside undefined there
            a, b = min(segs, key=lambda sg: (loc - (sg[0] + (sg[1] - sg[0]) * max(0, min(1, (loc - sg[0]).dot(sg[1] - sg[0]) / (sg[1] - sg[0]).length_squared)))).length)
            def rad(p):
                u = (b - a); t = (p - a).dot(u) / u.length_squared
                if o.name != 'TShirt': t = max(0.0, min(1.0, t))          # torso: infinite spine line; legs: thigh segment
                return (p - (a + u * t)).length
            dep = rad(loc) - rad(v)
            if dep > 0.004: flagged[(o.name, i)] = max(flagged.get((o.name, i), 0.0), dep)
    new = {k: d for k, d in flagged.items() if k not in BASE_PEN}
    out['hand_pen_new'] = len(new); out['hand_pen_new_max_mm'] = round(max(new.values(), default=0.0) * 1000, 1)
    out['_flagged'] = set(flagged)
    import collections; out['_by_obj'] = dict(collections.Counter(k[0] for k in new))
    L = np.linalg.norm(ca[E_ARMS[:, 0]] - ca[E_ARMS[:, 1]], axis=1) / L_BIND
    cf, evf = wco(bpy.data.objects['Face']); Tf = BVHTree.FromPolygons([Vector(p) for p in cf], [p.vertices[:] for p in evf.data.polygons])
    hz = ca[HANDS]; near = [Tf.find_nearest(Vector(p), 0.25) for p in hz[::4]]
    out['hand_face_min_mm'] = round(min([n[3] for n in near if n[0] is not None], default=0.25) * 1000, 1)
    out['arm_stretch40_vs_bind'] = int((L > 1.40).sum())
    out['shoe_min_z_mm'] = round(float(wco(bpy.data.objects['Shoes'])[0][:, 2].min()) * 1000, 2)
    return out
def bone_validity(arm):
    bad = 0
    for pb in arm.pose.bones:
        s = pb.matrix.to_scale(); q = pb.rotation_quaternion
        if max(abs(x - 1) for x in s) > 1e-4 or not all(math.isfinite(x) for x in q) or abs(q.magnitude - 1) > 1e-3: bad += 1
    return bad
def snaps(Q):
    """per bone: max angular speed (deg/s) and max frame-to-frame change of angular speed (deg/s per frame). Snap = a speed jump."""
    r = {}
    for b, qs in Q.items():
        w = np.array([ang(qs[i].inverted() @ qs[i + 1]) for i in range(len(qs) - 1)]) * FPS
        r[b] = (float(w.max()) if len(w) else 0.0, float(np.abs(np.diff(w)).max()) if len(w) > 1 else 0.0)
    return r

R = {'clips': {}}; XS = {}
arm, sc = setup(ST, 'UB2_STANCE_IK')
first = meta['clips'][0]['start']; neutral_f = 0 if first > 0 else None
stance_clips = [c for c in meta['clips'] if c['base'] == 'STANCE']
gap_f = stance_clips[0]['start'] + stance_clips[0]['frames'] + 10          # a frame inside the neutral gap after the first clip
sc.frame_set(gap_f); ref_q = {b: local_q(arm, b) for b in OWNED}
M, ref, cov = deform_setup(arm, sc, gap_f); base_def = deform(arm, M, ref, cov); setup_extra(arm, sc, gap_f); base_x = extra(arm)
base_x.pop('_flagged'); base_x.pop('_by_obj'); base_x['baseline_hand_contact_verts'] = len(BASE_PEN)
R['neutral'] = dict(frame=gap_f, deform=base_def, extra=base_x)
print('neutral', base_def, base_x)
for c in stance_clips:
    s = clip_series(arm, sc, c['start'], c['frames'], M, ref, cov, deform_step=3)
    X = []; bad = 0
    for i in range(0, c['frames'], 3):
        sc.frame_set(c['start'] + i); X.append(extra(arm)); bad += bone_validity(arm)
    ms = motion_stats(s['Q'], ref_q); sn = snaps(s['Q']); h = s['hips']
    d = {k: max(x[k] for x in s['D']) for k in s['D'][0]}; x = {k: (min if k in ('shoe_min_z_mm', 'hand_face_min_mm') else max)(e[k] for e in X) for k in X[0] if not k.startswith('_')}
    lim_viol, caution = [], []
    for k, (lo, hi) in c['arm_channel_range'].items():
        b, ch = k.split('.'); bb = b.replace('Left', '').replace('Right', ''); L0, L1 = S.ARM_LIM[(bb, ch)]
        if lo < L0 - 1e-6 or hi > L1 + 1e-6: lim_viol.append(k)
        if (bb, ch) in S.ARM_CLEAN and hi > S.ARM_CLEAN[(bb, ch)]: caution.append(f'{k}={hi}')
    rec = dict(family=c.get('family'), sole_motion_mm=round(s['foot'] * 1000, 2), pelvis_xy_range_mm=round(float(np.ptp(h[:, 0]) + np.ptp(h[:, 1])) * 1000, 1),
               knee_deg=[round(float(s['knees'].min()), 1), round(float(s['knees'].max()), 1)], knee_flips=s['flips'],
               deform_max=d, extra_max=x, invalid_bone_samples=bad,
               body_within_stage1_limits=all(v['max_dev'] <= v['allow'] + 0.5 for b, v in ms.items() if b not in ARMB),
               arm_channel_limit_violations=lim_viol, arm_caution_band=caution,
               max_ang_vel=round(max(v[0] for v in sn.values()), 1), max_speed_jump=round(max(v[1] for v in sn.values()), 1),
               worst_bone=max(sn, key=lambda b: sn[b][1]),
               end_dev_deg=round(max(ang(ref_q[b].inverted() @ s['Q'][b][-1]) for b in OWNED), 2),
               start_dev_deg=round(max(ang(ref_q[b].inverted() @ s['Q'][b][0]) for b in OWNED), 2))
    R['clips'][c['name']] = rec; XS[c['name']] = X
    print(c['name'], {k: v for k, v in rec.items() if k not in ('family',)})
DK = ('sleeve_poke', 'hand_pen_new', 'hand_pen_new_max_mm')
def deltas(X, Y):
    return {k: round(max(a[k] - b[k] for a, b in zip(X, Y)), 2) for k in DK}
for c in stance_clips:
    if c.get('family') == 'COMBO' and '_REF_' + c['name'] in XS:
        R['clips'][c['name']]['delta_vs_approved_base'] = deltas(XS[c['name']], XS['_REF_' + c['name']])
        print('delta', c['name'], R['clips'][c['name']]['delta_vs_approved_base'])
for k in [k for k in R['clips'] if k.startswith('_REF_')]: R['clips'].pop(k)

if WK != '-':
    arm_l, sc_l = setup(LB, 'Loco_IK'); loco = {}
    for c in meta['clips']:
        if c['base'] != 'WALK': continue
        a0, a1 = c['loco_frames']; rows = []
        for f in range(a0, a1 + 1):
            sc_l.frame_set(f); rows.append(([list(arm_l.matrix_world @ arm_l.pose.bones[P + b].head) for b in ('Hips', 'LeftFoot', 'RightFoot', 'LeftToeBase', 'RightToeBase', 'LeftLeg', 'RightLeg')],
                                            wco(bpy.data.objects['Shoes'])[0]))
        loco[c['name']] = rows
        setup_extra(arm_l, sc_l, a0); LX = []
        for f in range(a0, a1 + 1, 3): sc_l.frame_set(f); LX.append(extra(arm_l))
        XS['loco_' + c['name']] = LX
    arm, sc = setup(WK, None)
    for c in meta['clips']:
        if c['base'] != 'WALK': continue
        arm.animation_data.action = bpy.data.actions[c['name']]; dj = ds = 0.0
        setup_extra(arm, sc, 0); X = []; bad = 0
        for i, (joints, shoe) in enumerate(loco[c['name']]):
            sc.frame_set(i)
            jj = [list(arm.matrix_world @ arm.pose.bones[P + b].head) for b in ('Hips', 'LeftFoot', 'RightFoot', 'LeftToeBase', 'RightToeBase', 'LeftLeg', 'RightLeg')]
            dj = max(dj, float(np.abs(np.array(jj) - np.array(joints)).max())); ds = max(ds, float(np.abs(wco(bpy.data.objects['Shoes'])[0] - shoe).max()))
            if i % 3 == 0: X.append(extra(arm)); bad += bone_validity(arm)
        s = clip_series(arm, sc, 0, c['frames']); sn = snaps(s['Q'])
        x = {k: (min if k in ('shoe_min_z_mm', 'hand_face_min_mm') else max)(e[k] for e in X) for k in X[0] if not k.startswith('_')}
        R['clips'][c['name']] = dict(family='WALK', legs_pelvis_max_diff_vs_loco_mm=round(dj * 1000, 4), shoe_mesh_max_diff_vs_loco_mm=round(ds * 1000, 4),
                                     knee_flips=s['flips'], extra_max=x, invalid_bone_samples=bad,
                                     max_ang_vel=round(max(v[0] for v in sn.values()), 1), max_speed_jump=round(max(v[1] for v in sn.values()), 1),
                                     worst_bone=max(sn, key=lambda b: sn[b][1]))
        R['clips'][c['name']]['delta_vs_approved_base'] = deltas(X, XS['loco_' + c['name']])
        print(c['name'], R['clips'][c['name']])
json.dump(R, open(OUT, 'w'), indent=1); print('S2 QA DONE')

# Locomotion QA per segment: slip, penetration, stance float, knees, ankle twist, foot spacing, stop stance,
# speed tracking, hip smoothness, mesh stretch, lock correction, asset fingerprint vs approved GLB.
import bpy, sys, json, math, numpy as np
from mathutils import Vector
BL, PLAN, LOCK_LOG, APPROVED_GLB, REPORT = sys.argv[-5:]
exec(open('/home/claude/work/fp_lib.py').read())
plan = json.load(open(PLAN)); NF = plan['frames']; P = 'mixamorig:'
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 30
bpy.ops.import_scene.gltf(filepath=APPROVED_GLB); approved = asset_fingerprint()
bpy.ops.wm.open_mainfile(filepath=BL); current = asset_fingerprint()
arm = bpy.data.objects['Joe_Rig']; PB = arm.pose.bones; MW = arm.matrix_world; sc = bpy.context.scene
shoes = bpy.data.objects['Shoes']; L_LEG = plan['leg_length']
R = {'asset_unchanged_vs_approved': approved == current, 'lock': json.load(open(LOCK_LOG)), 'segments': {}}

def world(o):
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg)
    c = np.empty(len(ev.data.vertices) * 3); ev.data.vertices.foreach_get('co', c)
    M = np.array(ev.matrix_world); return c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
# rest data for stretch
arm.data.pose_position = 'REST'; bpy.context.view_layer.update()
deform = [bpy.data.objects[n] for n in ('Legs', 'Shorts', 'Shoes', 'Arms', 'TShirt')]
REST = {o.name: world(o) for o in deform}
EDG = {}
for o in deform:
    e = np.empty(len(o.data.edges) * 2, dtype=np.int64); o.data.edges.foreach_get('vertices', e); e = e.reshape(-1, 2)
    ln = np.linalg.norm(REST[o.name][e[:, 0]] - REST[o.name][e[:, 1]], axis=1); EDG[o.name] = (e[ln > 5e-4], ln[ln > 5e-4])
arm.data.pose_position = 'POSE'; bpy.context.view_layer.update()
sc.frame_set(0); Lm = world(shoes)[:, 0] > 0

def seg_of(f):
    for n, t0, t1 in plan['segments']:
        if t0 * 30 <= f <= t1 * 30: return n + f' [{int(t0*30)}-{int(t1*30)}]'
def analyse(action):
    arm.animation_data.action = bpy.data.actions[action]
    S = {}; prev = None; hips_z = []; ank = []
    for f in range(NF):
        sc.frame_set(f); key = seg_of(f); s = S.setdefault(key, dict(slip=[], minz=9, float_mm=0, knee=[], twist=0, hip=0, reach=0, flips=0, stretch=0, smesh={}))
        c = world(shoes)
        for side, m, nm in (('L', Lm, 'Left'), ('R', ~Lm, 'Right')):
            cs = c[m]; on = np.where(cs[:, 2] < 0.004)[0]
            if prev is not None:
                both = np.intersect1d(on, prev[side][0])
                if len(both) >= 3: s['slip'].append(float(np.linalg.norm(cs[both, :2] - prev[side][1][both, :2], axis=1).mean()) * 1000)
            s['minz'] = min(s['minz'], float(cs[:, 2].min()) * 1000)
            if plan['per_frame'][f]['stance'][side]: s['float_mm'] = max(s['float_mm'], float(cs[:, 2].min()) * 1000)
            hp = MW @ PB[P + nm + 'UpLeg'].head; kn = MW @ PB[P + nm + 'Leg'].head; an = MW @ PB[P + nm + 'Foot'].head
            s['knee'].append(math.degrees((hp - kn).angle(an - kn))); s['reach'] = max(s['reach'], (an - hp).length / L_LEG)
            # knee must point roughly where the foot points
            line = an - hp; t = (kn - hp).dot(line) / line.length_squared; off = kn - (hp + line * t)
            fy = math.radians(plan['per_frame'][f]['foot_yaw'][side]); ff = Vector((math.sin(fy), -math.cos(fy), 0))
            if off.length > 0.01 and off.normalized().dot(ff) < 0.0: s['flips'] += 1
            # ankle twist: shin forward vs foot forward around vertical
            shin_fwd = (MW.to_3x3() @ PB[P + nm + 'Leg'].matrix.to_3x3() @ arm.data.bones[P + nm + 'Leg'].matrix_local.to_3x3().inverted()) @ Vector((0, -1, 0))
            a1 = math.atan2(shin_fwd.x, -shin_fwd.y); d = math.degrees((fy - a1 + math.pi) % (2 * math.pi) - math.pi)
            s['twist'] = max(s['twist'], abs(d))
            # hip twist: thigh forward vs pelvis forward
            th = (MW.to_3x3() @ PB[P + nm + 'UpLeg'].matrix.to_3x3() @ arm.data.bones[P + nm + 'UpLeg'].matrix_local.to_3x3().inverted()) @ Vector((0, -1, 0))
            pv = (MW.to_3x3() @ PB[P + 'Hips'].matrix.to_3x3() @ arm.data.bones[P + 'Hips'].matrix_local.to_3x3().inverted()) @ Vector((0, -1, 0))
            dh = math.degrees((math.atan2(th.x, -th.y) - math.atan2(pv.x, -pv.y) + math.pi) % (2 * math.pi) - math.pi)
            s['hip'] = max(s['hip'], abs(dh))
        prev = {'L': (np.where(c[Lm][:, 2] < 0.004)[0], c[Lm]), 'R': (np.where(c[~Lm][:, 2] < 0.004)[0], c[~Lm])}
        hips_z.append((MW @ PB[P + 'Hips'].head).z)
        if f % 2 == 0:
            for o in deform:
                e, ln = EDG[o.name]; w = world(o); r = np.linalg.norm(w[e[:, 0]] - w[e[:, 1]], axis=1) / ln
                v_ = float(np.percentile(np.abs(r - 1), 99.9)) * 100; s['stretch'] = max(s['stretch'], v_)
                s['smesh'][o.name] = round(max(s['smesh'].get(o.name, 0), v_), 1)
    out = {}
    for k, s in S.items():
        kn = np.array(s['knee']); sl = np.array(s['slip']) if s['slip'] else np.array([0.0])
        out[k] = {'slip_mean_mm': round(float(sl.mean()), 2), 'slip_max_mm': round(float(sl.max()), 2),
                  'ground_pen_mm': round(min(0, s['minz']), 1), 'stance_float_max_mm': round(s['float_mm'], 1),
                  'knee_deg': [round(float(kn.min()), 1), round(float(kn.max()), 1)], 'reach_max_pct': round(s['reach'] * 100, 1),
                  'knee_flip_frames': s['flips'], 'ankle_twist_max_deg': round(s['twist'], 1), 'hip_twist_max_deg': round(s['hip'], 1), 'stretch_p999_pct': round(s['stretch'], 1), 'stretch_by_mesh': s['smesh']}
    hz = np.array(hips_z); acc = np.abs(np.diff(hz, 2)) * 900
    return out, round(float(acc.max()), 2)
import os
ACT = os.environ.get('QA_ACTION', 'Loco_IK')
R['segments'][ACT], R['hips_vert_accel_max_m_s2'] = analyse(ACT)
# spacing / crossing / stop stance / speed (from plan + evaluated)
pf = plan['per_frame']; m = 9
for p in pf:
    y = math.radians(p['body_yaw']); left = (math.cos(y), math.sin(y)); L, Rr = p['ankle']['L'], p['ankle']['R']
    m = min(m, (L[0] - Rr[0]) * left[0] + (L[1] - Rr[1]) * left[1])
R['min_lateral_foot_separation_cm'] = round(m * 100, 1)
def stance_at(f):
    L, Rr = pf[f]['ankle']['L'], pf[f]['ankle']['R']; y = pf[f]['yaw']
    return {'width_cm': round(math.dist(L[:2], Rr[:2]) * 100, 1), 'foot_yaw_vs_body_deg': [round(pf[f]['foot_yaw']['L'] - y, 1), round(pf[f]['foot_yaw']['R'] - y, 1)],
            'fore_aft_offset_cm': round(abs((L[0] - Rr[0]) * math.sin(math.radians(y)) - (L[1] - Rr[1]) * math.cos(math.radians(y))) * 100, 1)}
R['stance_after_stop_f425'] = stance_at(425); R['stance_after_turn_in_place_f522'] = stance_at(522)
sp = {}
for n, t0, t1 in plan['segments']:
    f0, f1 = int(t0 * 30), int(t1 * 30)
    d = math.dist(pf[f0]['root'], pf[f1]['root']); cmd = np.mean([pf[i]['v'] for i in range(f0, f1 + 1)])
    sp[n + f' [{f0}-{f1}]'] = {'cmd_m_s': round(float(cmd), 2), 'achieved_m_s': round(d / (t1 - t0), 2)}
R['speed'] = sp
R['steps'] = len(plan['events']); R['stride_max_m'] = round(max(e['step_len'] for e in plan['events']), 2)
json.dump(R, open(REPORT, 'w'), indent=1); print('CHECKS DONE')

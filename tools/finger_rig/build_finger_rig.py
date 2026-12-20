"""Build MC_01 v3.1 (hands): Joe with 15 finger bones per hand, from the approved face candidate, which is opened read-only and never saved.

    python3 -I build_finger_rig.py SRC.blend joints_L.json OUT.blend

What changes vs the source: 30 new deform bones (mixamorig:<Side>Hand<Finger>1..3), new finger vertex groups on the Arms mesh,
the Arms 'mixamorig:<Side>Hand' weights split between the hand and finger bones (per-vertex sum unchanged), per-bone rotation
limits, curl/spread sliders (object custom properties driving Action constraints). Geometry, materials, shape keys, the 22
original bones and every other weight are untouched, so the rest pose (= the relaxed hand) deforms exactly as before.
"""
import sys, json, math
import bpy, numpy as np
from mathutils import Vector, Matrix, Quaternion
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

SRC, JFILE, OUT = sys.argv[-3:]
FINGERS = ['Thumb', 'Index', 'Middle', 'Ring', 'Pinky']
KEYS = {f: (['CMC', 'MCP', 'IP', 'TIP'] if f == 'Thumb' else ['MCP', 'PIP', 'DIP', 'TIP']) for f in FINGERS}
# blend widths (m) of the weight transition across each joint (proximal -> distal)
WIDTH = {'Thumb': [0.030, 0.016, 0.011], 'Index': [0.016, 0.011, 0.009], 'Middle': [0.016, 0.011, 0.009],
         'Ring': [0.016, 0.011, 0.009], 'Pinky': [0.014, 0.010, 0.008]}
# capsule falloff (inner, outer radius as multiples of the finger radius) per bone; thumb base covers the thenar pad
CAPS = {'Thumb': [(2.6, 4.2), (1.5, 2.4), (1.5, 2.4)]}
CAPS_DEF = [(1.5, 2.4), (1.5, 2.4), (1.5, 2.4)]
SIGMA = 0.004            # geodesic membership softness (m)
# rotation limits (deg) in bone-local euler: X = flex(+)/extend(-), Z = spread, Y = twist
LIM = {'Thumb': [dict(x=(-25, 45), y=(-30, 30), z=(-35, 35)), dict(x=(-10, 60), y=(0, 0), z=(-10, 10)), dict(x=(-15, 80), y=(0, 0), z=(0, 0))],
       'Finger': [dict(x=(-20, 90), y=(0, 0), z=(-22, 22)), dict(x=(-10, 105), y=(0, 0), z=(0, 0)), dict(x=(-10, 80), y=(0, 0), z=(0, 0))]}
# slider ranges: full curl per joint (deg about X); spread per finger at +1 (deg, + = away from the middle finger)
CURL = {'Thumb': [25, 40, 65], 'Index': [80, 100, 70], 'Middle': [82, 100, 70], 'Ring': [84, 100, 70], 'Pinky': [86, 100, 70]}
SPREAD = {'Thumb': 25, 'Index': 14, 'Middle': 3, 'Ring': -10, 'Pinky': -18}


def bname(side, f, i): return f'mixamorig:{side}Hand{f}{i}'


def joints(side):
    J = json.load(open(JFILE)); s = 1 if side == 'Left' else -1
    out = {f: [Vector((s * J[f][k][0], J[f][k][1], J[f][k][2])) for k in KEYS[f]] for f in FINGERS}
    pal = J['_palm']; mir = lambda v: Vector((s * v[0], v[1], v[2]))
    # lat points pinky -> index (radial); nrm = palmar. Mirroring keeps both as directions in the mirrored hand.
    return out, {f: J[f]['radius'] for f in FINGERS}, dict(lat=mir(pal['lat']), nrm=mir(pal['nrm']), fwd=mir(pal['fwd']))


def build():
    bpy.ops.wm.open_mainfile(filepath=SRC)
    arm = bpy.data.objects['Joe_Rig']; assert arm.matrix_world == Matrix.Identity(4)
    assert len(arm.data.bones) == 22
    bpy.context.view_layer.objects.active = arm; arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); eb = arm.data.edit_bones
    info = {}
    for side in ('Left', 'Right'):
        P, rad, pal = joints(side); info[side] = (P, rad, pal)
        for f in FINGERS:
            pts = P[f]; prev = eb[f'mixamorig:{side}Hand']
            if f == 'Thumb':   # thumb pad faces the palm centre: between palmar and ulnar (towards the pinky)
                zdir = (pal['nrm'] * 0.6 - pal['lat'] * 0.8).normalized()
            else:
                zdir = pal['nrm']
            for i in range(3):
                b = eb.new(bname(side, f, i + 1)); b.head = pts[i]
                tail = pts[i + 1] if i < 2 else pts[3] - (pts[3] - pts[2]).normalized() * 0.4 * rad[f]
                b.tail = tail; b.parent = prev; b.use_connect = i > 0; b.use_deform = True
                b.use_inherit_rotation = True; b.inherit_scale = 'FULL'
                b.align_roll(zdir); prev = b
    bpy.ops.object.mode_set(mode='OBJECT')
    weights(arm, info)
    controls(arm, info)
    for pb in arm.pose.bones:
        if 'Hand' in pb.name and pb.name[-1].isdigit(): pb.rotation_mode = 'QUATERNION'
    arm.data['rig_version'] = 'MC_01 v3.1 (hands)'
    arm.data['rig_note'] = 'v3 face candidate + 30 finger bones; relaxed hand = rest pose; status candidate (pending owner review)'
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, relative_remap=True)
    print('saved', OUT, 'bones', len(arm.data.bones))


def smooth01(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def weights(arm, info):
    o = bpy.data.objects['Arms']; me = o.data; mw = np.array(o.matrix_world)
    V = np.array([v.co[:] for v in me.vertices]); V = (np.c_[V, np.ones(len(V))] @ mw.T)[:, :3]
    n = len(V); Ed = np.array([e.vertices[:] for e in me.edges]); L = np.linalg.norm(V[Ed[:, 0]] - V[Ed[:, 1]], axis=1)
    G = coo_matrix((np.r_[L, L], (np.r_[Ed[:, 0], Ed[:, 1]], np.r_[Ed[:, 1], Ed[:, 0]])), shape=(n, n)).tocsr()
    nbr = [[] for _ in range(n)]
    for a, c in Ed: nbr[a].append(c); nbr[c].append(a)
    report = {}
    for side in ('Left', 'Right'):
        P, rad, pal = info[side]
        gH = o.vertex_groups[f'mixamorig:{side}Hand']
        wH = np.zeros(n)
        for v in me.vertices:
            for g in v.groups:
                if g.group == gH.index: wH[v.index] = g.weight
        idx = np.where(wH > 0)[0]
        tips = [int(np.argmin(np.linalg.norm(V - np.array(P[f][3]), axis=1))) for f in FINGERS]
        D = dijkstra(G, indices=tips, limit=0.35)                       # geodesic distance from each fingertip
        Dm = D[:, idx]; m = np.exp(-(Dm - Dm.min(0)) / SIGMA); m[~np.isfinite(Dm)] = 0; m /= np.maximum(m.sum(0), 1e-12)
        Wb = {}; Itot = np.zeros(len(idx))
        X = V[idx]
        for fi, f in enumerate(FINGERS):
            pts = [np.array(p) for p in P[f]]; seg = [(pts[k], pts[k + 1]) for k in range(3)]
            lens = [np.linalg.norm(b - a) for a, b in seg]; s0 = np.cumsum([0] + lens)
            best_d = np.full(len(idx), np.inf); s = np.zeros(len(idx)); kk = np.zeros(len(idx), int)
            for k, (a, b) in enumerate(seg):
                u = (b - a) / lens[k]; t = (X - a) @ u
                lo = -np.inf if k == 0 else 0; hi = np.inf if k == 2 else lens[k]
                tc = np.clip(t, lo, hi); dd = np.linalg.norm(X - (a + np.outer(tc, u)), axis=1)
                better = dd < best_d; best_d[better] = dd[better]; s[better] = s0[k] + tc[better]; kk[better] = k
            r = rad[f]; caps = CAPS.get(f, CAPS_DEF)
            ci, co = caps[0] if f == 'Thumb' else caps[1]
            # capsule falloff: generous near the base segment for the thumb (thenar), tube-tight otherwise
            cin = np.array([caps[k][0] for k in kk]) * r; cout = np.array([caps[k][1] for k in kk]) * r
            c = 1 - smooth01((best_d - cin) / (cout - cin))
            a = [smooth01((s - s0[j]) / WIDTH[f][j] + 0.5) for j in range(3)]
            infl = m[fi] * c
            Wb[bname(side, f, 1)] = infl * (a[0] - a[1]); Wb[bname(side, f, 2)] = infl * (a[1] - a[2]); Wb[bname(side, f, 3)] = infl * a[2]
            Itot += infl * a[0]
        Wb['hand'] = 1 - Itot
        # light Laplacian smoothing of the partition (restricted to hand-weighted vertices), then renormalise to 1
        pos = {v: i for i, v in enumerate(idx)}
        nb = [[pos[c] for c in nbr[v] if c in pos] for v in idx]
        for _ in range(3):
            for k in Wb:
                w = Wb[k]; avg = np.array([w[q].mean() if q else w[i] for i, q in enumerate(nb)]); Wb[k] = 0.5 * w + 0.5 * avg
        tot = sum(Wb.values());
        for k in Wb: Wb[k] = np.clip(Wb[k] / tot, 0, 1)
        # finger-tube vertices beyond the web keep their finger only (no bleed between neighbouring fingers)
        for k, w in Wb.items():
            full = w * wH[idx]
            if k == 'hand':
                gH.add(idx.tolist(), 0.0, 'REPLACE')
                for v, x in zip(idx, full): gH.add([int(v)], float(x), 'REPLACE')
            else:
                g = o.vertex_groups.get(k) or o.vertex_groups.new(name=k)
                for v, x in zip(idx, full):
                    if x > 1e-4: g.add([int(v)], float(x), 'REPLACE')
        report[side] = {k: int((Wb[k] > 0.01).sum()) for k in Wb}
    print('weights', json.dumps(report))


def key_action(arm, name, poses):
    """poses: {frame: {bone: Quaternion}}; keys every listed bone at every frame (identity where not given)."""
    ad = arm.animation_data or arm.animation_data_create(); old = ad.action
    act = bpy.data.actions.new(name); act.use_fake_user = True; ad.action = act
    bones = sorted({b for p in poses.values() for b in p})
    for fr, p in sorted(poses.items()):
        for b in bones:
            pb = arm.pose.bones[b]; pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = p.get(b, Quaternion())
            pb.keyframe_insert('rotation_quaternion', frame=fr, group=b)
    for b in bones: arm.pose.bones[b].rotation_quaternion = Quaternion()
    ad.action = old
    return act


def flex(deg): return Quaternion((1, 0, 0), math.radians(deg))


def spread_q(arm, side, f, deg):
    """rotation about the bone's Z (palm normal) that moves the tip away from the middle finger by deg (sign per hand)."""
    b = arm.data.bones[bname(side, f, 1)]; X = b.matrix_local.to_3x3().col[0]
    _, _, pal = joints(side)
    # +angle about Z moves the tip towards -X; radial (index side) is +lat
    sgn = 1 if (-X).dot(pal['lat']) > 0 else -1
    return Quaternion((0, 0, 1), math.radians(sgn * deg))


def controls(arm, info):
    for side in ('Left', 'Right'):
        S = side[0]
        for f in FINGERS:
            prop = f'curl_{S}_{f.lower()}'; arm[prop] = 0.0
            arm.id_properties_ui(prop).update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, description=f'{side} {f.lower()} curl (0 = relaxed, 1 = full)')
            act = key_action(arm, f'HANDCTL_{S}_{f}_curl', {0: {}, 10: {bname(side, f, i + 1): flex(CURL[f][i]) for i in range(3)}} | {0: {bname(side, f, i + 1): Quaternion() for i in range(3)}})
            for i in range(3): add_action_con(arm, bname(side, f, i + 1), act, prop, f'curl')
        prop = f'spread_{S}'; arm[prop] = 0.0
        arm.id_properties_ui(prop).update(min=-1.0, max=1.0, soft_min=-1.0, soft_max=1.0, description=f'{side} hand spread (-1 together, 0 relaxed, +1 spread)')
        act = key_action(arm, f'HANDCTL_{S}_spread', {0: {bname(side, f, 1): spread_q(arm, side, f, -SPREAD[f] * 0.6) for f in FINGERS},
                                                      5: {bname(side, f, 1): Quaternion() for f in FINGERS},
                                                      10: {bname(side, f, 1): spread_q(arm, side, f, SPREAD[f]) for f in FINGERS}})
        for f in FINGERS: add_action_con(arm, bname(side, f, 1), act, prop, 'spread', spread=True)
        for f in FINGERS:
            lim = LIM['Thumb'] if f == 'Thumb' else LIM['Finger']
            for i in range(3):
                pb = arm.pose.bones[bname(side, f, i + 1)]; c = pb.constraints.new('LIMIT_ROTATION'); c.name = 'limits'
                c.owner_space = 'LOCAL'; c.euler_order = 'XZY'
                for ax in 'xyz':
                    lo, hi = lim[i][ax]; setattr(c, f'use_limit_{ax}', True); setattr(c, f'min_{ax}', math.radians(lo)); setattr(c, f'max_{ax}', math.radians(hi))


def add_action_con(arm, bone, act, prop, label, spread=False):
    pb = arm.pose.bones[bone]; c = pb.constraints.new('ACTION'); c.name = f'slider_{label}'
    c.use_eval_time = True; c.action = act
    if act.slots: c.action_slot = act.slots[0]
    c.frame_start, c.frame_end = 0, 10; c.mix_mode = 'AFTER_FULL'
    d = c.driver_add('eval_time').driver; d.type = 'SCRIPTED'
    v = d.variables.new(); v.name = 'p'; v.type = 'SINGLE_PROP'; v.targets[0].id = arm; v.targets[0].data_path = f'["{prop}"]'
    d.expression = '(p + 1) * 0.5' if spread else 'p'


if __name__ == '__main__':
    build()

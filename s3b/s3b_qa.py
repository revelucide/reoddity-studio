# Stage 3B deformation QA over every clip. usage: s3b_qa.py LIBRARY.blend CLIPS.json OUT.json
import bpy, sys, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
BL, CJ, OUT = sys.argv[-3:]
C = json.load(open(CJ)); LM = json.load(open('/home/claude/work/s3b/cand/landmarks.json'))
bpy.ops.wm.open_mainfile(filepath=BL); sc = bpy.context.scene
M = {n: bpy.data.objects[n] for n in ('Face', 'Eyes', 'Mouth')}; arm = bpy.data.objects['Joe_Rig']
for o in M.values():
    for t in o.data.shape_keys.animation_data.nla_tracks: t.mute = True
    o.data.shape_keys.animation_data.action = None
for t in arm.animation_data.nla_tracks: t.mute = True
def setw(w):
    for o in M.values():
        for kb in o.data.shape_keys.key_blocks[1:]: kb.value = float(w.get(kb.name, 0.0))
    bpy.context.view_layer.update()
def ev(n):
    o = M[n].evaluated_get(bpy.context.evaluated_depsgraph_get()); return np.array([list(o.matrix_world @ v.co) for v in o.data.vertices]), o
setw({}); F0, f0o = ev('Face'); f0o.data.calc_loop_triangles(); tri = np.array([lt.vertices[:] for lt in f0o.data.loop_triangles])
E = np.array([e.vertices[:] for e in f0o.data.edges]); L0 = np.linalg.norm(F0[E[:, 0]] - F0[E[:, 1]], axis=1)
N0 = np.cross(F0[tri[:, 1]] - F0[tri[:, 0]], F0[tri[:, 2]] - F0[tri[:, 0]])
mc = np.array(LM['mouth_center'])
inner = (np.abs(F0[:, 0]) < 0.032) & (np.abs(F0[:, 2] - mc[2]) < 0.025) & (F0[:, 1] > mc[1] + 0.002)       # inside the lips (hidden)
tri_inner = inner[tri].any(1); e_inner = inner[E].any(1); neck = F0[E[:, 0], 2] < 1.47
def eye_vis(Tf, Te):
    out = {}
    for s, e in LM['eyes'].items():
        c = e['center']; n = vis = 0
        for dx in np.linspace(-0.011, 0.011, 15):
            for dz in np.linspace(-0.011, 0.011, 15):
                if dx * dx + dz * dz > 0.011 ** 2: continue
                o = Vector((c[0] + dx, -0.3, c[2] + dz)); hf = Tf.ray_cast(o, Vector((0, 1, 0)), 1); he = Te.ray_cast(o, Vector((0, 1, 0)), 1)
                n += 1; vis += int(he[0] is not None and (hf[0] is None or he[0].y < hf[0].y - 1e-5))
        out[s] = vis / n
    return out
def measure(w):
    setw(w); P, fo = ev('Face'); Q, eo = ev('Eyes'); Mm, mo = ev('Mouth')
    L = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1) / L0
    Nn = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]]); fl = (Nn * N0).sum(1) < 0
    Tf = BVHTree.FromPolygons([Vector(p) for p in P], tri.tolist()); Te = BVHTree.FromPolygons([Vector(p) for p in Q], [p.vertices[:] for p in eo.data.polygons])
    lid = 0
    for s, e in LM['eyes'].items():
        c = np.array(e['center']); r = e['radius_mm'] / 1000; d = np.linalg.norm(P - c, axis=1); d0 = np.linalg.norm(F0 - c, axis=1)
        lid += int(((np.linalg.norm(P - F0, axis=1) > 1e-5) & (d < r - 0.0003) & (d0 >= r - 0.0003)).sum())
    poke = 0
    for p in Mm[::3]:
        o = Vector(p); hf = Tf.ray_cast(o + Vector((0, -1e-4, 0)), Vector((0, -1, 0)), 0.05)
        if hf[0] is None and Tf.ray_cast(o + Vector((0, 1e-4, 0)), Vector((0, 1, 0)), 0.05)[0] is not None and abs(p[2] - mc[2]) > 0.02: poke += 1
    return dict(flips_visible=int((fl & ~tri_inner).sum()), flips_inner_mouth=int((fl & tri_inner).sum()),
                stretch30_visible=int(((np.abs(L - 1) > 0.3) & ~e_inner).sum()), neck15=int((np.abs(L[neck] - 1) > 0.15).sum()),
                lid_in_eye=lid, teeth_poke=poke, eye_vis=eye_vis(Tf, Te))
R = {}
for n, c in C.items():
    rows = []; W = c['weights']
    for f in range(0, c['frames'], 3):
        m = measure(W[f]); m['f'] = f; m['blink'] = c['info'][f]['blink']; m['jaw'] = W[f]['JAW_OPEN']; rows.append(m)
    nb = [r for r in rows if r['blink'] < 0.3]
    rec = dict(kind=c['kind'], frames=c['frames'],
               max_flips_visible=max(r['flips_visible'] for r in rows), max_flips_visible_outside_blinks=max([r['flips_visible'] for r in nb] or [0]),
               max_flips_inner_mouth=max(r['flips_inner_mouth'] for r in rows), max_stretch30_visible=max(r['stretch30_visible'] for r in nb or rows),
               max_neck15=max(r['neck15'] for r in rows), max_neck15_sustained=max([r['neck15'] for r in rows if r['jaw'] <= 0.6 + 1e-6] or [0]),
               max_lid_in_eye=max(r['lid_in_eye'] for r in rows), max_lid_in_eye_outside_blinks=max([r['lid_in_eye'] for r in nb] or [0]), teeth_poke=max(r['teeth_poke'] for r in rows),
               min_eye_visible_open=round(min(min(r['eye_vis'].values()) for r in nb), 3) if nb else None)
    if c['kind'] == 'BODY_COMBO':                             # jaw/neck seam with approved body motion: face adds, does not amplify
        arm.animation_data.action = bpy.data.actions[n]; seam = (F0[E[:, 0], 2] > 1.42) & (F0[E[:, 0], 2] < 1.53) & ~e_inner
        body = face = both = 0; arm.animation_data.action = None
        for pb in arm.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
        for f in range(0, c['frames'], 6):
            setw(W[f]); P, _ = ev('Face'); Lf = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1) / L0; face = max(face, int((np.abs(Lf[seam] - 1) > 0.3).sum()))
        arm.animation_data.action = bpy.data.actions[n]
        for f in range(0, c['frames'], 6):
            sc.frame_set(f); setw({}); P, _ = ev('Face'); Lb = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1) / L0; b = int((np.abs(Lb[seam] - 1) > 0.3).sum())
            setw(W[f]); P, _ = ev('Face'); Lc = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1) / L0; cc = int((np.abs(Lc[seam] - 1) > 0.3).sum())
            body = max(body, b); both = max(both, cc)
        arm.animation_data.action = None; sc.frame_set(0)
        for pb in arm.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
        rec.update(seam_body_only=body, seam_face_only=face, seam_body_plus_face=both)
    R[n] = rec; print(n, rec)
json.dump(R, open(OUT, 'w'), indent=1); print('S3B QA DONE')

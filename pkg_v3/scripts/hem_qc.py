# Hem QC with radial rays from the pelvis axis (independent of mesh normals).
#  shorts_poke : Shorts vertex outside the shirt where the shirt exists (inward ray hits shirt, outward ray misses)
#  shirt_under : TShirt hem vertex buried under the shorts (outward ray hits shorts)
#  hand_in_shirt / hand_in_shorts : hand/forearm vertex inside clothing (outward ray hits the cloth)
#  hem_stretch : TShirt hem-band edge stretch/compression vs rest (p99.9 and max), face-area collapse
import bpy, sys, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
BL, ACT, PLAN, OUT = sys.argv[-4:]
STEP = 2; P = 'mixamorig:'
bpy.ops.wm.open_mainfile(filepath=BL); sc = bpy.context.scene
arm = bpy.data.objects['Joe_Rig']; arm.animation_data.action = bpy.data.actions[ACT]; MW = arm.matrix_world
plan = json.load(open(PLAN)); NF = plan['frames']
S, H, A = bpy.data.objects['TShirt'], bpy.data.objects['Shorts'], bpy.data.objects['Arms']
def co(o, dg):
    ev = o.evaluated_get(dg); c = np.empty(len(ev.data.vertices) * 3); ev.data.vertices.foreach_get('co', c)
    M = np.array(ev.matrix_world); return c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], ev
def tree(c, ev): return BVHTree.FromPolygons([Vector(p) for p in c], [p.vertices[:] for p in ev.data.polygons])
# rest selections
arm.data.pose_position = 'REST'; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
cs0, evs = co(S, dg); ch0, _ = co(H, dg); ca0, _ = co(A, dg)
zmin = cs0[:, 2].min(); BAND = zmin + 0.09
hem_ids = np.where(cs0[:, 2] < BAND)[0]
shorts_ids = np.where((ch0[:, 2] > zmin - 0.03) & (ch0[:, 2] < BAND + 0.05))[0]
hand_ids = np.where(ca0[:, 2] < 1.10)[0]
e = np.empty(len(S.data.edges) * 2, dtype=np.int64); S.data.edges.foreach_get('vertices', e); e = e.reshape(-1, 2)
hem_e = e[np.isin(e[:, 0], hem_ids) & np.isin(e[:, 1], hem_ids)]
L0 = np.linalg.norm(cs0[hem_e[:, 0]] - cs0[hem_e[:, 1]], axis=1); keep = L0 > 5e-4; hem_e, L0 = hem_e[keep], L0[keep]
hem_f = [p.vertices[:] for p in S.data.polygons if all(v in set(hem_ids) for v in p.vertices)]
def area(c):
    out = []
    for f in hem_f:
        v = [Vector(c[i]) for i in f]; a = 0
        for k in range(1, len(v) - 1): a += ((v[k] - v[0]).cross(v[k + 1] - v[0])).length / 2
        out.append(a)
    return np.array(out)
A0 = area(cs0); A0[A0 < 1e-8] = 1e-8
arm.data.pose_position = 'POSE'; bpy.context.view_layer.update()

def seg(f):
    for n, t0, t1 in plan['segments']:
        if t0 * 30 <= f <= t1 * 30: return f'{n} [{int(t0*30)}-{int(t1*30)}]'
res = {}; worst_frames = []
for f in range(0, NF, STEP):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    cs, evs = co(S, dg); ch, evh = co(H, dg); ca, _ = co(A, dg)
    tS, tH = tree(cs, evs), tree(ch, evh)
    hb = arm.pose.bones[P + 'Hips']; ax0 = MW @ hb.head
    up = (MW.to_3x3() @ hb.matrix.to_3x3() @ arm.data.bones[P + 'Hips'].matrix_local.to_3x3().inverted()) @ Vector((0, 0, 1))
    def radial(p):
        d = Vector(p) - ax0; r = d - up * d.dot(up)
        return r.normalized() if r.length > 1e-4 else None
    poke = []; under = 0; hin_s = 0; hin_h = 0
    for i in shorts_ids:
        p = Vector(ch[i]); r = radial(p)
        if r is None: continue
        out = tS.ray_cast(p + r * 1e-4, r, 0.10)[0]
        if out is not None: continue
        hit = tS.ray_cast(p - r * 1e-4, -r, 0.06)
        if hit[0] is not None: poke.append(hit[3])
    for i in hem_ids:
        p = Vector(cs[i]); r = radial(p)
        if r is None: continue
        h = tH.ray_cast(p + r * 1e-4, r, 0.04)
        if h[0] is not None and h[3] > 0.002: under += 1
    for i in hand_ids[::3]:
        p = Vector(ca[i]); r = radial(p)
        if r is None: continue
        h = tS.ray_cast(p + r * 1e-4, r, 0.03)
        if h[0] is not None and h[3] > 0.002: hin_s += 1
        h = tH.ray_cast(p + r * 1e-4, r, 0.03)
        if h[0] is not None and h[3] > 0.002: hin_h += 1
    Lr = np.linalg.norm(cs[hem_e[:, 0]] - cs[hem_e[:, 1]], axis=1) / L0
    ar = area(cs) / A0
    k = seg(f); s = res.setdefault(k, dict(poke_frames=0, poke_max_verts=0, poke_max_mm=0.0, shirt_under_max=0, hand_in_shirt_max=0,
                                           hand_in_shorts_max=0, hem_stretch_p999=0.0, hem_compress_p999=0.0, hem_min_area_ratio=9.0, frames=0))
    s['frames'] += 1
    vis = [d for d in poke if d > 0.002]
    if vis: s['poke_frames'] += 1; worst_frames.append((round(max(vis) * 1000, 1), f, len(vis)))
    s['poke_max_verts'] = max(s['poke_max_verts'], len(vis)); s['poke_max_mm'] = max(s['poke_max_mm'], round(max(vis) * 1000, 1) if vis else 0)
    s['shirt_under_max'] = max(s['shirt_under_max'], under); s['hand_in_shirt_max'] = max(s['hand_in_shirt_max'], hin_s)
    s['hand_in_shorts_max'] = max(s['hand_in_shorts_max'], hin_h)
    s['hem_stretch_p999'] = max(s['hem_stretch_p999'], round(float(np.percentile(Lr - 1, 99.9)) * 100, 1))
    s['hem_compress_p999'] = max(s['hem_compress_p999'], round(float(np.percentile(1 - Lr, 99.9)) * 100, 1))
    s['hem_min_area_ratio'] = min(s['hem_min_area_ratio'], round(float(ar.min()), 3))
worst_frames.sort(reverse=True)
json.dump({'blend': BL, 'hem_band_z': [round(float(zmin), 3), round(float(BAND), 3)], 'segments': res, 'worst_poke_frames': worst_frames[:12]}, open(OUT, 'w'), indent=1)
print('HEMQC DONE', OUT)

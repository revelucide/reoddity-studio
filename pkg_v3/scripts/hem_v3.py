# MC_01 v3 hem correction, developed from hem_candidate.py (which stays frozen).
# Changes ONLY TShirt skin weights for vertices in the bottom 9 cm of the shirt; v2 master is only read.
# usage: hem_v3.py V2_MASTER.blend OUT.blend OUT.glb MAXF SHAPE SMOOTH_ITERS
#   MAXF  = max share of the shorts' weights at the very bottom of the hem
#   SHAPE = exponent of the ramp from the band top (0) to the hem bottom (MAXF); 1 = smoothstep
#   SMOOTH_ITERS = Laplacian smoothing passes on the blended weights, inside the band only (band top stays pinned)
import bpy, sys, numpy as np
from mathutils import kdtree, Vector
from mathutils.bvhtree import BVHTree
IN, OUT_BLEND, OUT_GLB, MAXF, SHAPE, SMOOTH = sys.argv[-6:]
MAXF, SHAPE, SMOOTH = float(MAXF), float(SHAPE), int(SMOOTH)
BAND = 0.09
import os
LINEAR = os.environ.get('HEM_RAMP', 'smooth') == 'linear'
UPLEG_SHARE = float(os.environ.get('HEM_UPLEG', '1.0'))
SIDE_SHAPE = float(os.environ.get('HEM_SIDE_SHAPE', '-1'))   # -1 = same as SHAPE (no side emphasis)
SIDE_X = float(os.environ.get('HEM_SIDE_X', '0.17'))   # |x| at which a hem point counts fully as 'side'
_SS = None
BACK_K = float(os.environ.get('HEM_BACK_K', '1.0'))      # 1.0 = no back attenuation
BACK_Y0 = float(os.environ.get('HEM_BACK_Y0', '0.03'))
SIDE_BACK_FADE = os.environ.get('HEM_SIDE_BACK_FADE', '0') == '1'   # 1.0 = candidate behaviour (pure shorts weights)
bpy.ops.wm.open_mainfile(filepath=IN)
S = bpy.data.objects['TShirt']; H = bpy.data.objects['Shorts']
hn = {g.index: g.name for g in H.vertex_groups}
kd = kdtree.KDTree(len(H.data.vertices))
for v in H.data.vertices: kd.insert(H.matrix_world @ v.co, v.index)
kd.balance()
bvh = BVHTree.FromPolygons([H.matrix_world @ v.co for v in H.data.vertices], [p.vertices[:] for p in H.data.polygons])
if SIDE_SHAPE < 0: SIDE_SHAPE = SHAPE
co = np.array([(S.matrix_world @ v.co)[:] for v in S.data.vertices]); zmin = co[:, 2].min(); TOP = zmin + BAND
band = np.where(co[:, 2] < TOP)[0]; inband = np.zeros(len(co), bool); inband[band] = True
# current weights as a dense matrix over bone groups (shirt groups + any group the shorts use)
names = sorted(set(g.name for g in S.vertex_groups) | set(hn.values()))
for n in names:
    if S.vertex_groups.get(n) is None: S.vertex_groups.new(name=n)
gi = {n: i for i, n in enumerate(names)}; sname = {g.index: g.name for g in S.vertex_groups}
W = np.zeros((len(co), len(names)))
for v in S.data.vertices:
    for g in v.groups: W[v.index, gi[sname[g.group]]] = g.weight
W0 = W.copy()
# 1. blend toward the shorts' weights (as hem_candidate.py, with a tunable ramp)
for i in band:
    t = (TOP - co[i, 2]) / BAND
    if not LINEAR: t = t * t * (3 - 2 * t)                    # candidate: smoothstep ramp
    side = min(1.0, abs(co[i, 0]) / SIDE_X)                   # 0 at centre front/back, 1 at the hip sides
    side = side * side * (3 - 2 * side)
    back = min(1.0, max(0.0, (co[i, 1] - BACK_Y0) / 0.06))     # 0 at the sides/front, 1 at the back (character faces -Y)
    back = back * back * (3 - 2 * back)
    side_eff = side * (1 - back) if SIDE_BACK_FADE else side   # optional: no side emphasis on the back corner (tested, not shipped)
    f = MAXF * t ** (SHAPE * (1 - side_eff) + SIDE_SHAPE * side_eff)   # sides follow the thigh higher up the band
    f *= 1 - (1 - BACK_K) * back                               # back hem follows the glutes less (no wrap-under)
    acc = np.zeros(len(names))
    loc, nrm, fidx, dist = bvh.find_nearest(Vector(co[i]))          # nearest point on the shorts surface
    poly = H.data.polygons[fidx]; vs = [H.matrix_world @ H.data.vertices[j].co for j in poly.vertices]
    # barycentric-style weights over the polygon (inverse distance on its corners, exact at the corners)
    ds = np.array([(loc - v).length for v in vs]); kk = 1 / (ds + 1e-6); kk /= kk.sum()
    for j, k in zip(poly.vertices, kk):
        for g in H.data.vertices[j].groups: acc[gi[hn[g.group]]] += g.weight * k
    acc /= max(acc.sum(), 1e-9)
    # target = pelvis-led blend: UPLEG_SHARE of the shorts' weights, the rest pure pelvis (Hips)
    hipsv = np.zeros(len(names)); hipsv[gi['mixamorig:Hips']] = 1.0
    acc = UPLEG_SHARE * acc + (1 - UPLEG_SHARE) * hipsv
    W[i] = W[i] * (1 - f) + acc * f
# 2. smooth inside the band only (keeps the hem-to-torso transition smooth; vertices above the band are untouched)
E = np.empty(len(S.data.edges) * 2, dtype=np.int64); S.data.edges.foreach_get('vertices', E); E = E.reshape(-1, 2)
nbr = [[] for _ in range(len(co))]
for a, b in E: nbr[a].append(b); nbr[b].append(a)
for _ in range(SMOOTH):
    Wn = W.copy()
    for i in band:
        if nbr[i]: Wn[i] = 0.5 * W[i] + 0.5 * W[nbr[i]].mean(0)
    W = Wn
# 3. limit to 4 influences, normalize, write back band vertices only
changed = 0
for i in band:
    w = W[i].copy(); top = np.argsort(-w)[:4]; m = np.zeros_like(w); m[top] = w[top]; m /= m.sum()
    v = S.data.vertices[int(i)]
    for g in list(v.groups): S.vertex_groups[g.group].remove([v.index])
    for j in top:
        if m[j] > 1e-5: S.vertex_groups[names[j]].add([v.index], float(m[j]), 'REPLACE')
    changed += 1
# drop groups that ended up empty (keeps the group list identical to v2 where possible)
used = {g.group for v in S.data.vertices for g in v.groups}
for g in list(S.vertex_groups):
    if g.index not in used: S.vertex_groups.remove(g)
SIDE_SHAPE_EFF = SIDE_SHAPE
print(f'HEM V3 side_shape {SIDE_SHAPE} band z {zmin:.3f}-{TOP:.3f} verts {changed} MAXF {MAXF} SHAPE {SHAPE} SMOOTH {SMOOTH}')
for o in bpy.data.objects: o.select_set(o.type in ('MESH', 'ARMATURE'))
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format='GLB', export_image_format='WEBP', export_image_quality=90,
                          export_animations=False, export_skins=True, export_yup=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print('V3 BUILD DONE')

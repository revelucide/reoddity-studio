# Measure safe rotation ranges per bone/axis on MC_01 v3 (GLB import = pipeline rig). Nothing is saved.
# Base pose: arms relaxed (36 deg down from A-pose, forearm twist 60) like the locomotion upper body.
# Metrics vs base: p99.9 edge strain on Face(neck)/TShirt/Arms, and NEW triangle-triangle intersections between mesh pairs.
import bpy, sys, json, math, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
GLB, OUT = sys.argv[-2:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=GLB)
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; PB = arm.pose.bones; MW = arm.matrix_world; P = 'mixamorig:'
for pb in PB: pb.rotation_mode = 'QUATERNION'
def rot(n, ax, d):
    if abs(d) < 1e-6: return
    bpy.context.view_layer.update(); pb = PB[P + n]; h = MW @ pb.head
    if ax == 'TWIST': ax = (MW.to_3x3() @ (pb.tail - pb.head)).normalized()
    R = Matrix.Translation(h) @ Matrix.Rotation(math.radians(d), 4, ax) @ Matrix.Translation(-h)
    m = MW.inverted() @ R @ MW @ pb.matrix; pb.matrix = Matrix.LocRotScale(m.translation, m.to_quaternion(), (1, 1, 1))
def reset():
    for pb in PB: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
def base():
    reset()
    for n, ax, d in [('LeftForeArm', 'TWIST', 60), ('RightForeArm', 'TWIST', -60), ('LeftArm', 'Y', 36), ('RightArm', 'Y', -36),
                     ('LeftForeArm', 'X', -12), ('RightForeArm', 'X', -12)]: rot(n, ax, d)
M = {n: bpy.data.objects[n] for n in ('Face', 'TShirt', 'Arms', 'Hair')}
def world(o):
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg)
    c = np.empty(len(ev.data.vertices) * 3); ev.data.vertices.foreach_get('co', c); Mx = np.array(ev.matrix_world)
    return c.reshape(-1, 3) @ Mx[:3, :3].T + Mx[:3, 3]
EDG = {}
for n, o in M.items():
    e = np.empty(len(o.data.edges) * 2, dtype=np.int64); o.data.edges.foreach_get('vertices', e); EDG[n] = e.reshape(-1, 2)
POLY = {n: [p.vertices[:] for p in o.data.polygons] for n, o in M.items()}
def state():
    W = {n: world(o) for n, o in M.items()}
    T = {n: BVHTree.FromPolygons([Vector(p) for p in W[n]], POLY[n]) for n in M}
    return W, T
PAIRS = [('Face', 'TShirt'), ('Hair', 'TShirt'), ('Arms', 'TShirt'), ('Face', 'Arms'), ('Hair', 'Arms')]
base(); bpy.context.view_layer.update(); W0, T0 = state()
L0 = {n: np.linalg.norm(W0[n][EDG[n][:, 0]] - W0[n][EDG[n][:, 1]], axis=1) for n in M}
for n in M:
    k = L0[n] > 5e-4; EDG[n] = EDG[n][k]; L0[n] = L0[n][k]
OV0 = {f'{a}-{b}': len(T0[a].overlap(T0[b])) for a, b in PAIRS}
COVER = {}
def axis():
    a = MW @ PB[P + 'Spine'].head; b = MW @ PB[P + 'Neck'].head; return a, (b - a).normalized()
def covered_set():
    W, T = state(); a, u = axis(); out = {}
    for n in ('Face', 'Arms'):
        ids = []
        for i, p in enumerate(W[n]):
            if not (1.30 < p[2] < 1.48): continue
            v = Vector(p); d = v - a; r = d - u * d.dot(u)
            if r.length < 1e-4 or r.length > 0.22: continue
            r.normalize()
            if T['TShirt'].ray_cast(v + r * 1e-4, r, 0.06)[0] is not None: ids.append(i)
        out[n] = ids
    return out
def measure():
    bpy.context.view_layer.update(); W, T = state(); r = {}; a, u = axis()
    for n in ('Face', 'TShirt', 'Arms'):
        L = np.linalg.norm(W[n][EDG[n][:, 0]] - W[n][EDG[n][:, 1]], axis=1) / L0[n]
        r[n] = int((np.abs(L - 1) > 0.30).sum())                      # edges strained > 30 %
    poke = 0
    for n in ('Face', 'Arms'):
        for i in COVER[n]:
            v = Vector(W[n][i]); d = v - a; rr = d - u * d.dot(u)
            if rr.length < 1e-4: continue
            rr.normalize()
            if T['TShirt'].ray_cast(v + rr * 1e-4, rr, 0.06)[0] is not None: continue
            h = T['TShirt'].ray_cast(v - rr * 1e-4, -rr, 0.04)
            if h[0] is not None and h[3] > 0.002: poke += 1
    r['skin_poke'] = poke
    r['new_ix'] = {}
    return r
# body-frame axes: yaw = world Z (+ = turn to character's left), pitch = world X (+ = forward/down), roll = world Y (+ = tilt to character's left)
TESTS = [('Head', 'yaw', 'Z', range(0, 75, 5)), ('Head', 'pitch_down', 'X', range(0, 55, 5)), ('Head', 'pitch_up', 'X', range(0, -45, -5)),
         ('Head', 'roll', 'Y', range(0, 40, 5)), ('Neck', 'yaw', 'Z', range(0, 55, 5)), ('Neck', 'pitch_down', 'X', range(0, 45, 5)),
         ('Neck', 'pitch_up', 'X', range(0, -40, -5)), ('Neck', 'roll', 'Y', range(0, 35, 5)),
         ('Spine2', 'yaw', 'Z', range(0, 40, 5)), ('Spine1', 'yaw', 'Z', range(0, 40, 5)), ('Spine', 'yaw', 'Z', range(0, 40, 5)),
         ('Spine2', 'flex', 'X', range(0, 30, 5)), ('Spine2', 'extend', 'X', range(0, -30, -5)), ('Spine1', 'flex', 'X', range(0, 30, 5)),
         ('Spine1', 'side', 'Y', range(0, 30, 5)), ('LeftShoulder', 'elevate', 'Y', range(0, -30, -5)), ('LeftShoulder', 'protract', 'Z', range(0, 30, 5)),
         ('LeftShoulder', 'retract', 'Z', range(0, -30, -5))]
base(); COVER = covered_set(); B0 = measure()
print('baseline (strained edges F/T/A | skin poke):', B0['Face'], B0['TShirt'], B0['Arms'], '|', B0['skin_poke'], '| covered skin verts', {k: len(v) for k, v in COVER.items()})
res = {'baseline_intersections': OV0, 'baseline': B0, 'tests': {}}
for bone, name, ax, angles in TESTS:
    rows = []
    for a in angles:
        base(); rot(bone, ax, a); r = measure(); r['deg'] = a; rows.append(r)
    res['tests'][f'{bone}.{name}'] = rows
    s = ' '.join(f"{r['deg']}:{r['Face']}/{r['TShirt']}/{r['Arms']}|{r['skin_poke']}" for r in rows)
    print(f'{bone}.{name}: {s}')
json.dump(res, open(OUT, 'w'), indent=1); print('SWEEP DONE')

# Automated rig QA: asset checks, per-frame deformation, ground/foot-slip, cloth poke-through, glTF round-trip
import bpy, sys, json, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
BL, GLB_OUT, REPORT = sys.argv[-3:]
bpy.ops.wm.open_mainfile(filepath=BL)
sc = bpy.context.scene
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
meshes = [o for o in bpy.data.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
R = {'asset': {}, 'sections': {}, 'walk': {}, 'roundtrip': {}}
SECT = {'A_turn': (0, 89), 'B_arms': (90, 179), 'C_legs': (180, 269), 'D_walk': (270, 389)}

# ---------- 1. asset checks
bones = [b.name for b in arm.data.bones]
R['asset']['bones'] = len(bones)
R['asset']['mixamo_names'] = all(b.startswith('mixamorig:') for b in bones)
R['asset']['root'] = [b.name for b in arm.data.bones if b.parent is None]
inf = []; sums = []; unweighted = 0
for o in meshes:
    names = {g.index: g.name for g in o.vertex_groups}
    for v in o.data.vertices:
        gs = [g for g in v.groups if g.weight > 1e-5 and names.get(g.group) in bones]
        inf.append(len(gs)); sums.append(sum(g.weight for g in gs))
        if not gs: unweighted += 1
R['asset']['max_influences'] = int(max(inf)); R['asset']['unweighted_verts'] = unweighted
R['asset']['weight_sum_min_max'] = [round(min(sums), 4), round(max(sums), 4)]
R['asset']['verts'] = len(inf)

# ---------- rest data
def coords(o, ev=None):
    m = (ev or o).data; a = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', a)
    a = a.reshape(-1, 3); M = np.array((ev or o).matrix_world)
    return a @ M[:3, :3].T + M[:3, 3]
def edges(o):
    e = np.empty(len(o.data.edges) * 2, dtype=np.int64); o.data.edges.foreach_get('vertices', e); return e.reshape(-1, 2)
sc.frame_set(0)
for pb in arm.pose.bones: pass
# true bind pose = armature in rest position
arm.data.pose_position = 'REST'; bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
REST = {o.name: coords(o, o.evaluated_get(dg)) for o in meshes}
EDG = {o.name: edges(o) for o in meshes}
RLEN = {n: np.linalg.norm(REST[n][EDG[n][:, 0]] - REST[n][EDG[n][:, 1]], axis=1) for n in REST}
for n in list(RLEN):
    keep = RLEN[n] > 0.0005; EDG[n] = EDG[n][keep]; RLEN[n] = RLEN[n][keep]
def bvh(o, ev):
    m = ev.data; return BVHTree.FromPolygons([ev.matrix_world @ v.co for v in m.vertices], [p.vertices[:] for p in m.polygons])
# skin verts that sit INSIDE clothing at rest (should stay inside)
pairs = [('Arms', 'TShirt'), ('Legs', 'Shorts'), ('Face', 'TShirt')]
inside = {}
for skin, cloth in pairs:
    co = bpy.data.objects[cloth]; t = bvh(co, co.evaluated_get(dg)); ids = []
    for i, p in enumerate(REST[skin]):
        hit = t.find_nearest(Vector(p), 0.04)
        if hit[0] is not None and (Vector(p) - hit[0]).dot(hit[1]) < -0.001: ids.append(i)
    inside[(skin, cloth)] = np.array(ids, dtype=np.int64)
arm.data.pose_position = 'POSE'; bpy.context.view_layer.update()

# ---------- 2. per-frame deformation
stats = {s: {'stretch_max': 0, 'compress_max': 0, 'edges_over_30pct': 0, 'poke': {}, 'ground_min_z': 9, 'worst': ''} for s in SECT}
shoes = bpy.data.objects['Shoes']; prev = None; slip = []
heads = {}
for f in range(sc.frame_start, sc.frame_end + 1):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    s = next(k for k, (a, b) in SECT.items() if a <= f <= b); st = stats[s]
    CO = {}
    for o in meshes:
        ev = o.evaluated_get(dg); c = coords(o, ev); CO[o.name] = c
        if o.name in ('Hair', 'Eyes', 'Mouth'): continue
        e = EDG[o.name]; r = np.linalg.norm(c[e[:, 0]] - c[e[:, 1]], axis=1) / RLEN[o.name]
        mx, mn = np.percentile(r, 99.9), np.percentile(r, 0.1)
        if mx - 1 > st['stretch_max']: st['stretch_max'] = float(mx - 1); st['worst'] = f'{o.name} stretch @f{f}'
        st['compress_max'] = max(st['compress_max'], float(1 - mn))
        st['edges_over_30pct'] = max(st['edges_over_30pct'], int(((r > 1.3) | (r < 0.7)).sum()))
        st['ground_min_z'] = min(st['ground_min_z'], float(c[:, 2].min()))
    for (skin, cloth), ids in inside.items():
        if not len(ids): continue
        co = bpy.data.objects[cloth]; t = bvh(co, co.evaluated_get(dg)); n = 0
        for p in CO[skin][ids]:
            hit = t.find_nearest(Vector(p), 0.05)
            if hit[0] is not None and (Vector(p) - hit[0]).dot(hit[1]) > 0.003: n += 1
        k = f'{skin}->{cloth}'; st['poke'][k] = max(st['poke'].get(k, (0, 0))[0], n), len(ids)
    # foot slip in walk: horizontal motion of planted foot's contact verts
    if f >= 270:
        c = CO['Shoes']; contact = np.where(c[:, 2] < 0.004)[0]
        if prev is not None:
            both = np.intersect1d(contact, prev[0])
            if len(both) >= 5: slip.append(float(np.linalg.norm(c[both, :2] - prev[1][both, :2], axis=1).mean()))
        prev = (contact, c)
    if f % 10 == 0:
        heads[f] = {b.name: list(arm.matrix_world @ b.head) for b in arm.pose.bones}
for s, st in stats.items():
    st['stretch_max'] = f"{st['stretch_max']*100:.1f}%"; st['compress_max'] = f"{st['compress_max']*100:.1f}%"
    st['ground_min_z_mm'] = round(st.pop('ground_min_z') * 1000, 1)
    st['poke'] = {k: f'{v[0]}/{v[1]} verts' for k, v in st['poke'].items()}
R['sections'] = stats
sl = np.array(slip) * 1000
R['walk']['planted_foot_slip_mm_per_frame'] = {'mean': round(float(sl.mean()), 2), 'p95': round(float(np.percentile(sl, 95)), 2), 'max': round(float(sl.max()), 2), 'samples': len(sl)}
hy = [arm.matrix_world @ arm.pose.bones['mixamorig:Hips'].head for _ in [0]]
sc.frame_set(270); y0 = (arm.matrix_world @ arm.pose.bones['mixamorig:Hips'].head).y
sc.frame_set(389); y1 = (arm.matrix_world @ arm.pose.bones['mixamorig:Hips'].head).y
R['walk']['distance_m'] = round(abs(y1 - y0), 2); R['walk']['speed_m_s'] = round(abs(y1 - y0) / (119 / 30), 2)

# ---------- 3. glTF round-trip of the animation
for o in bpy.data.objects:
    o.select_set(o in meshes or o == arm)
bpy.ops.export_scene.gltf(filepath=GLB_OUT, export_format='GLB', use_selection=True, export_animations=True,
                          export_image_format='WEBP', export_image_quality=90, export_force_sampling=True,
                          export_frame_range=True, export_anim_single_armature=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps = 30
bpy.ops.import_scene.gltf(filepath=GLB_OUT)
a2 = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
s2 = bpy.context.scene; err = 0
act = a2.animation_data.action if a2.animation_data else None
R['roundtrip']['action'] = act.name if act else None
R['roundtrip']['frames'] = [int(x) for x in act.frame_range] if act else None
for f, hd in heads.items():
    s2.frame_set(f)
    for b, p in hd.items():
        q = a2.matrix_world @ a2.pose.bones[b].head; err = max(err, (q - Vector(p)).length)
R['roundtrip']['max_joint_error_mm'] = round(err * 1000, 2)
import os; R['roundtrip']['glb_mb'] = round(os.path.getsize(GLB_OUT) / 1e6, 2)
json.dump(R, open(REPORT, 'w'), indent=1)
print(json.dumps(R, indent=1))

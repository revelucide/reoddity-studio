# Compare FK walk vs IK walk + verify asset (mesh/weights/materials) untouched vs the approved GLB
import bpy, sys, json, math, hashlib, numpy as np
from mathutils import Vector
BL, APPROVED_GLB, GLB_OUT, REPORT = sys.argv[-4:]
F0, F1 = 270, 389; P = 'mixamorig:'

def asset_fingerprint():
    h = {}
    for o in sorted([o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('Icosphere')], key=lambda o: o.name):
        m = o.data; a = np.empty(len(m.vertices) * 3, dtype=np.float32); m.vertices.foreach_get('co', a)
        names = {g.index: g.name for g in o.vertex_groups}
        w = sorted((v.index, names[g.group], round(g.weight, 5)) for v in m.vertices for g in v.groups if g.weight > 1e-6)
        mats = []
        for s in o.material_slots:
            nt = s.material.node_tree
            mats.append((s.material.name, sorted((n.name, tuple(round(x, 5) if isinstance(x, float) else 0 for x in
                         [getattr(i, 'default_value', 0) if not hasattr(getattr(i, 'default_value', 0), '__len__') else 0 for i in n.inputs]))
                         for n in nt.nodes),
                         sorted(n.image.name for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image)))
        polys = np.empty(len(m.polygons), dtype=np.int32); m.polygons.foreach_get('material_index', polys)
        h[o.name] = {'verts': hashlib.sha1(a.tobytes()).hexdigest()[:12], 'weights': hashlib.sha1(repr(w).encode()).hexdigest()[:12],
                     'materials': hashlib.sha1(repr(mats).encode()).hexdigest()[:12], 'mat_idx': hashlib.sha1(polys.tobytes()).hexdigest()[:12]}
    return h

bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 30
bpy.ops.import_scene.gltf(filepath=APPROVED_GLB); approved = asset_fingerprint()
bpy.ops.wm.open_mainfile(filepath=BL); current = asset_fingerprint()
arm = bpy.data.objects['Joe_Rig']; PB = arm.pose.bones; sc = bpy.context.scene; MW = arm.matrix_world
shoes = bpy.data.objects['Shoes']
R = {'asset_unchanged': approved == current,
     'asset_diff': {k: [f for f in approved[k] if approved[k][f] != current.get(k, {}).get(f)] for k in approved if approved[k] != current.get(k)}}

def shoe_world():
    dg = bpy.context.evaluated_depsgraph_get(); ev = shoes.evaluated_get(dg)
    c = np.empty(len(ev.data.vertices) * 3); ev.data.vertices.foreach_get('co', c)
    M = np.array(ev.matrix_world); return c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]

def measure(action):
    arm.animation_data.action = bpy.data.actions[action]
    out = {}; prev = None; slip = {'L': [], 'R': []}; drift = {'L': 0.0, 'R': 0.0}
    knee = {'L': [], 'R': []}; flip = 0; minz = 9; series = []
    for f in range(F0, F1 + 1):
        sc.frame_set(f); c = shoe_world(); L = c[:, 0] > 0; minz = min(minz, c[:, 2].min())
        row = {'f': f}
        for s, m in (('L', L), ('R', ~L)):
            on = np.where(m & (c[:, 2] < 0.004))[0]
            if prev is not None:
                both = np.intersect1d(on, prev[s][0])
                if len(both) >= 3:
                    d = float(np.linalg.norm(c[both, :2] - prev[s][1][both, :2], axis=1).mean())
                    slip[s].append(d); drift[s] += d; row[s] = d * 1000
            nm = 'Left' if s == 'L' else 'Right'
            hp = MW @ PB[P + nm + 'UpLeg'].head; kn = MW @ PB[P + nm + 'Leg'].head; an = MW @ PB[P + nm + 'Foot'].head
            ang = math.degrees((hp - kn).angle(an - kn)); knee[s].append(ang)
            # knee must sit in front of the hip-ankle line (character faces -Y)
            line = an - hp; t = (kn - hp).dot(line) / line.length_squared; off = kn - (hp + line * t)
            hips = PB[P + 'Hips']; fwd = (MW.to_3x3() @ hips.matrix.to_3x3() @ arm.data.bones[P + 'Hips'].matrix_local.to_3x3().inverted()) @ Vector((0, -1, 0))
            if off.length > 0.005 and off.dot(fwd) < 0: flip += 1
        prev = {'L': (np.where(L & (c[:, 2] < 0.004))[0], c), 'R': (np.where(~L & (c[:, 2] < 0.004))[0], c)}
        series.append(row)
    allslip = np.array(slip['L'] + slip['R']) * 1000
    pops = max(max(abs(np.diff(knee[s]))) for s in knee)
    out['planted_slip_mm_per_frame'] = {'mean': round(float(allslip.mean()), 2), 'p95': round(float(np.percentile(allslip, 95)), 2), 'max': round(float(allslip.max()), 2), 'samples': len(allslip)}
    out['total_stance_drift_mm'] = {s: round(v * 1000, 1) for s, v in drift.items()}
    out['ground_min_z_mm'] = round(float(minz) * 1000, 2)
    out['knee_angle_deg'] = {s: [round(min(v), 1), round(max(v), 1)] for s, v in knee.items()}
    out['max_knee_change_per_frame_deg'] = round(float(pops), 2)
    out['knee_flip_frames'] = flip
    return out, series

R['FK'], sFK = measure('RigTest')
R['IK'], sIK = measure('RigTest_IK')
json.dump({'FK': sFK, 'IK': sIK}, open(REPORT.replace('.json', '_series.json'), 'w'))
# glTF round-trip of the IK walk
arm.animation_data.action = bpy.data.actions['RigTest_IK']
heads = {}
for f in range(F0, F1 + 1, 7):
    sc.frame_set(f); heads[f] = {b.name: (MW @ b.head).copy() for b in PB}
for o in bpy.data.objects: o.select_set(o.type in ('MESH', 'ARMATURE'))
bpy.ops.export_scene.gltf(filepath=GLB_OUT, export_format='GLB', use_selection=True, export_animations=True,
                          export_animation_mode='ACTIVE_ACTIONS', export_image_format='WEBP', export_image_quality=90,
                          export_force_sampling=True, export_frame_range=True)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 30
bpy.ops.import_scene.gltf(filepath=GLB_OUT)
a2 = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; s2 = bpy.context.scene; err = 0
for f, hd in heads.items():
    s2.frame_set(f)
    for b, p in hd.items(): err = max(err, ((a2.matrix_world @ a2.pose.bones[b].head) - p).length)
R['roundtrip_max_joint_error_mm'] = round(err * 1000, 3)
R['roundtrip_asset_unchanged'] = asset_fingerprint() == approved
import os; R['glb_mb'] = round(os.path.getsize(GLB_OUT) / 1e6, 2)
json.dump(R, open(REPORT, 'w'), indent=1); print(json.dumps(R, indent=1))

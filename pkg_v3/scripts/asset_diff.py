# Strict v2 -> v3 asset comparison. Works on .glb (imported) or .blend.
# Checks per mesh: vertex/face counts, topology, rest positions, UVs, material assignment, materials (nodes + images),
# skin weights; armature rest pose; and for TShirt lists every changed vertex with its rest height.
import bpy, sys, json, hashlib, numpy as np
A, B, OUT = sys.argv[-3:]
def h(x): return hashlib.sha256(x if isinstance(x, bytes) else repr(x).encode()).hexdigest()[:16]
def load(fn):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fn.endswith('.glb'): bpy.ops.import_scene.gltf(filepath=fn)
    else: bpy.ops.wm.open_mainfile(filepath=fn)
    out = {'meshes': {}, 'armature': None}; weights = {}
    for o in sorted([o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('Icosphere')], key=lambda o: o.name):
        m = o.data
        co = np.empty(len(m.vertices) * 3, dtype=np.float32); m.vertices.foreach_get('co', co)
        lv = np.empty(len(m.loops), dtype=np.int64); m.loops.foreach_get('vertex_index', lv)
        ps = np.empty(len(m.polygons), dtype=np.int64); m.polygons.foreach_get('loop_start', ps)
        mi = np.empty(len(m.polygons), dtype=np.int64); m.polygons.foreach_get('material_index', mi)
        uvs = []
        for uv in m.uv_layers:
            a = np.empty(len(m.loops) * 2, dtype=np.float32); uv.data.foreach_get('uv', a); uvs.append(np.round(a, 6).tobytes())
        mats = []
        for s in o.material_slots:
            mt = s.material; nodes = []
            for n in sorted(mt.node_tree.nodes, key=lambda n: n.name):
                vals = []
                for i in n.inputs:
                    dv = getattr(i, 'default_value', None)
                    if dv is None: continue
                    try: vals.append(tuple(round(float(x), 5) for x in dv))
                    except TypeError: vals.append(round(float(dv), 5) if isinstance(dv, (int, float)) else str(dv))
                img = n.image.name if n.type == 'TEX_IMAGE' and n.image else None
                nodes.append((n.type, img, vals))
            links = sorted((l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name) for l in mt.node_tree.links)
            mats.append((mt.name, nodes, links))
        names = {g.index: g.name for g in o.vertex_groups}
        W = [sorted((names[g.group], round(g.weight, 5)) for g in v.groups if g.weight > 1e-6) for v in m.vertices]
        weights[o.name] = (W, co.reshape(-1, 3), o.matrix_world.copy())
        out['meshes'][o.name] = {'verts': len(m.vertices), 'faces': len(m.polygons),
                                 'topology': h(lv.tobytes() + ps.tobytes()), 'positions': h(co.tobytes()),
                                 'uvs': h(b''.join(uvs)), 'material_index': h(mi.tobytes()), 'materials': h(mats), 'weights': h(W)}
    arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
    out['armature'] = {'bones': len(arm.data.bones), 'rest': h([(b.name, [round(x, 5) for r in b.matrix_local for x in r]) for b in arm.data.bones])}
    imgs = {}
    for im in bpy.data.images:
        try:
            px = np.empty(len(im.pixels), dtype=np.float32); im.pixels.foreach_get(px); imgs[im.name] = h(np.round(px, 4).tobytes())
        except Exception: imgs[im.name] = 'n/a'
    out['images'] = imgs
    return out, weights
a, wa = load(A); b, wb = load(B)
R = {'A': A, 'B': B, 'per_mesh': {}, 'armature_identical': a['armature'] == b['armature'], 'images_identical': a['images'] == b['images']}
for n in a['meshes']:
    d = {k: (a['meshes'][n][k] == b['meshes'][n][k]) for k in a['meshes'][n]}
    R['per_mesh'][n] = d
# TShirt weight changes in detail
Wa, coa, Ma = wa['TShirt']; Wb, _, _ = wb['TShirt']
z = (np.array(Ma)[:3, :3] @ coa.T).T[:, 2] + np.array(Ma)[2, 3]
changed = [i for i in range(len(Wa)) if Wa[i] != Wb[i]]
zmin = float(z.min())
R['tshirt_changed_vertices'] = len(changed)
R['tshirt_changed_rest_height_above_hem_bottom_cm'] = [round((float(z[changed].min()) - zmin) * 100, 2), round((float(z[changed].max()) - zmin) * 100, 2)] if changed else None
R['tshirt_changed_all_within_bottom_9cm'] = bool(changed) and float(z[changed].max()) < zmin + 0.09
R['tshirt_vertices_total'] = len(Wa)
others = [n for n in R['per_mesh'] if n != 'TShirt']
R['only_tshirt_weights_changed'] = all(all(R['per_mesh'][n].values()) for n in others) and all(v for k, v in R['per_mesh']['TShirt'].items() if k != 'weights')
json.dump(R, open(OUT, 'w'), indent=1); print(json.dumps(R, indent=1))

import bpy, hashlib, numpy as np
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


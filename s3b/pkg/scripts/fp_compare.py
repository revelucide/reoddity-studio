# Master vs candidate identity using the approved fp_lib fingerprint (unmodified). Imported morph-animated meshes get a wrapper
# empty and a '.001' object name, so objects are matched by mesh-data name. usage: fp_compare.py MASTER.glb CANDIDATE.glb OUT.json
import bpy, sys, json, numpy as np
exec(open('/home/claude/work/fp_lib.py').read())
def load(p):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 30; bpy.ops.import_scene.gltf(filepath=p)
    for o in [o for o in bpy.data.objects if o.type == 'EMPTY' and o.parent and o.parent.type == 'ARMATURE']: bpy.data.objects.remove(o)
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name != o.data.name: o.name = o.data.name
    sk = {o.name: [k.name for k in o.data.shape_keys.key_blocks[1:]] if o.data.shape_keys else [] for o in bpy.data.objects if o.type == 'MESH'}
    arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
    skel = sorted((b.name, b.parent.name if b.parent else None, tuple(round(x, 5) for x in b.head_local), tuple(round(x, 5) for x in b.tail_local)) for b in arm.data.bones)
    return asset_fingerprint(), {o.name: np.array([v.co[:] for v in o.data.vertices]) for o in bpy.data.objects if o.type == 'MESH'}, sk, skel
a, A, ska, sa = load(sys.argv[-3]); b, B, skb, sb = load(sys.argv[-2])
R = dict(same_objects=sorted(a) == sorted(b), skeleton_identical=sa == sb, per_mesh={})
for k in a:
    d = [f for f in a[k] if a[k][f] != b.get(k, {}).get(f)]
    R['per_mesh'][k] = dict(identical=not d, differing=d, shape_keys_added=skb.get(k, []))
json.dump(R, open(sys.argv[-1], 'w'), indent=1)
print('FP', R['same_objects'], R['skeleton_identical'], {k: (v['identical'], len(v['shape_keys_added'])) for k, v in R['per_mesh'].items()})

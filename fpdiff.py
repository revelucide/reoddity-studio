import bpy, sys, numpy as np
exec(open('/home/claude/work/fp_lib.py').read())
def load(p):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps=30
    bpy.ops.import_scene.gltf(filepath=p); return asset_fingerprint(), {o.name:np.array([v.co[:] for v in o.data.vertices]) for o in bpy.data.objects if o.type=='MESH'}
(a,A)=load(sys.argv[-2]); (b,B)=load(sys.argv[-1])
print('keys same',sorted(a)==sorted(b), sorted(set(a)^set(b)))
for k in a:
    d=[f for f in a[k] if a[k][f]!=b.get(k,{}).get(f)]
    if d: print('DIFF',k,d, 'maxvert mm', round(float(np.abs(A[k]-B[k]).max())*1000,4) if k in B and A[k].shape==B[k].shape else 'shape')

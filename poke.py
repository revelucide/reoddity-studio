import bpy, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
sc=bpy.context.scene; arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
A=bpy.data.objects['Arms']; S=bpy.data.objects['TShirt']
def co(o,dg): ev=o.evaluated_get(dg); return [ev.matrix_world@v.co for v in ev.data.vertices], ev
def tree(o,dg):
    c,ev=co(o,dg); return BVHTree.FromPolygons(c,[p.vertices[:] for p in ev.data.polygons])
arm.data.pose_position='REST'; bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
rc,_=co(A,dg); t=tree(S,dg); ids=[]
for i,p in enumerate(rc):
    h=t.find_nearest(p,0.04)
    if h[0] is not None and (p-h[0]).dot(h[1])< -0.001: ids.append(i)
arm.data.pose_position='POSE'
for f in (15,290,150,250):
    sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); c,_=co(A,dg); t=tree(S,dg); out=[]
    for i in ids:
        h=t.find_nearest(c[i],0.05)
        if h[0] is not None:
            d=(c[i]-h[0]).dot(h[1])
            if d>0.003: out.append((i,d))
    if out:
        d=np.array([x[1] for x in out])*1000; P=np.array([rc[i] for i,_ in out])
        print(f"f{f}: {len(out)} poke, depth mm mean {d.mean():.1f} max {d.max():.1f}; rest pos x[{P[:,0].min():.2f},{P[:,0].max():.2f}] z[{P[:,2].min():.2f},{P[:,2].max():.2f}] y[{P[:,1].min():.2f},{P[:,1].max():.2f}]")
    else: print(f"f{f}: 0")

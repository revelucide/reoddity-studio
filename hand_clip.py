import bpy, sys, numpy as np
from mathutils.bvhtree import BVHTree
BL, ACT = sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=BL); sc=bpy.context.scene; a=bpy.data.objects['Joe_Rig']; a.animation_data.action=bpy.data.actions[ACT]
A=bpy.data.objects['Arms']; S=bpy.data.objects['TShirt']; H=bpy.data.objects['Shorts']
# hand/forearm verts = Arms verts below the elbow in rest (z < 1.10)
rest=[A.matrix_world@v.co for v in A.data.vertices]; ids=[i for i,p in enumerate(rest) if p.z<1.10]
def inside(f):
    sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); out={}
    for cl in (S,H):
        ec=cl.evaluated_get(dg); t=BVHTree.FromPolygons([ec.matrix_world@v.co for v in ec.data.vertices],[p.vertices[:] for p in ec.data.polygons])
        ea=A.evaluated_get(dg); n=0; d=0
        for i in ids:
            p=ea.matrix_world@ea.data.vertices[i].co; h=t.find_nearest(p,0.04)
            if h[0] is not None:
                s=(p-h[0]).dot(h[1])
                if s<-0.002: n+=1; d=max(d,-s)
        out[cl.name]=(n,round(d*1000,1))
    return out
worst={}
for f in range(0,523,6):
    r=inside(f)
    for k,(n,d) in r.items():
        if d>worst.get(k,(0,0,0))[1]: worst[k]=(n,d,f)
print('HAND/FOREARM inside clothing (verts, max depth mm, frame):',worst)
print('idle f15:',inside(15))

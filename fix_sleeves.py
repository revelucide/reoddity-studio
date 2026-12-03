import bpy, sys, numpy as np
from mathutils import kdtree, Vector
IN, OUT = sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=IN)
A=bpy.data.objects['Arms']; S=bpy.data.objects['TShirt']
an={g.index:g.name for g in A.vertex_groups}
kd=kdtree.KDTree(len(A.data.vertices))
for v in A.data.vertices: kd.insert(A.matrix_world@v.co,v.index)
kd.balance()
sl_mat=[i for i,s in enumerate(S.material_slots) if s.material and s.material.name.startswith('T-shirt') and s.material.name!='T-shirt'][0]
sleeve=set(i for p in S.data.polygons if p.material_index==sl_mat for i in p.vertices)
# blend factor: 0 at the armhole (|x|<=0.17), 1 from |x|>=0.21
n=0
for vi in sleeve:
    v=S.data.vertices[vi]; p=S.matrix_world@v.co
    f=max(0,min(1,(abs(p.x)-0.17)/0.04)); f=f*f*(3-2*f)
    if f<=0: continue
    # average the 6 nearest arm verts for smooth weights
    acc={}
    near=kd.find_n(p,6); wsum=0
    for co,idx,d in near:
        k=1/(d+1e-3); wsum+=k
        for g in A.data.vertices[idx].groups: acc[an[g.group]]=acc.get(an[g.group],0)+g.weight*k
    acc={k:w/wsum for k,w in acc.items()}
    old={S.vertex_groups[g.group].name:g.weight for g in v.groups}
    new={k:old.get(k,0)*(1-f)+acc.get(k,0)*f for k in set(old)|set(acc)}
    top=sorted(new.items(),key=lambda x:-x[1])[:4]; tot=sum(w for _,w in top)
    for g in list(v.groups): S.vertex_groups[g.group].remove([vi])
    for k,w in top:
        vg=S.vertex_groups.get(k) or S.vertex_groups.new(name=k); vg.add([vi],w/tot,'REPLACE')
    n+=1
print("sleeve verts reweighted",n,"of",len(sleeve))
bpy.ops.wm.save_as_mainfile(filepath=OUT)

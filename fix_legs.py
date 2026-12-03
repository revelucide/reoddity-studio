import bpy, sys, numpy as np
from mathutils import kdtree
IN, OUT = sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=IN)
Lg=bpy.data.objects['Legs']; Sh=bpy.data.objects['Shorts']
P='mixamorig:'
# --- 1. soften knee transition on Legs (Laplacian smoothing of UpLeg/Leg weights near knees)
me=Lg.data; nv=len(me.vertices)
E=np.empty(len(me.edges)*2,dtype=np.int64); me.edges.foreach_get('vertices',E); E=E.reshape(-1,2)
nbr=[[] for _ in range(nv)]
for a,b in E: nbr[a].append(b); nbr[b].append(a)
co=np.array([v.co[:] for v in me.vertices])
names=[g.name for g in Lg.vertex_groups]; W=np.zeros((nv,len(names)))
for v in me.vertices:
    for g in v.groups: W[v.index,g.group]=g.weight
for side,sx in (('Left',1),('Right',-1)):
    knee=np.array((0.11*sx,-0.005,0.49))
    d=np.linalg.norm(co-knee,axis=1); mask=np.where(d<0.09)[0]
    cols=[names.index(P+side+'UpLeg'),names.index(P+side+'Leg')]
    for _ in range(12):
        Wn=W.copy()
        for i in mask:
            Wn[i,cols]=0.5*W[i,cols]+0.5*W[nbr[i]][:,cols].mean(0)
        W=Wn
W/=W.sum(1,keepdims=True)
for gi,g in enumerate(Lg.vertex_groups):
    for i in range(nv):
        if W[i,gi]>1e-4: g.add([i],float(W[i,gi]),'REPLACE')
        else: g.remove([i])
# --- 2. shorts legs follow leg skin (blend: full below z=0.64, none above z=0.76)
an={g.index:g.name for g in Lg.vertex_groups}
kd=kdtree.KDTree(nv)
for v in me.vertices: kd.insert(Lg.matrix_world@v.co,v.index)
kd.balance(); n=0
for v in Sh.data.vertices:
    p=Sh.matrix_world@v.co; f=max(0,min(1,(0.76-p.z)/0.12)); f=f*f*(3-2*f)
    if f<=0: continue
    acc={}; ws=0
    for c,idx,d in kd.find_n(p,6):
        k=1/(d+1e-3); ws+=k
        for g in me.vertices[idx].groups: acc[an[g.group]]=acc.get(an[g.group],0)+g.weight*k
    acc={k:w/ws for k,w in acc.items()}
    old={Sh.vertex_groups[g.group].name:g.weight for g in v.groups}
    new={k:old.get(k,0)*(1-f)+acc.get(k,0)*f for k in set(old)|set(acc)}
    top=sorted(new.items(),key=lambda x:-x[1])[:4]; tot=sum(w for _,w in top)
    for g in list(v.groups): Sh.vertex_groups[g.group].remove([v.index])
    for k,w in top:
        vg=Sh.vertex_groups.get(k) or Sh.vertex_groups.new(name=k); vg.add([v.index],w/tot,'REPLACE')
    n+=1
print('shorts reweighted',n)
bpy.ops.wm.save_as_mainfile(filepath=OUT)

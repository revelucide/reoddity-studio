import sys, bpy, bmesh, json, numpy as np
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
for o in bpy.data.objects:
    if o.type=='MESH': print('MESH',o.name,len(o.data.vertices),[m.type for m in o.modifiers])
arm=bpy.data.objects['Joe_Rig']
o=bpy.data.objects['Arms']
b=arm.data.bones['mixamorig:LeftHand']
H=np.array(arm.matrix_world@b.head_local); T=np.array(arm.matrix_world@b.tail_local)
print('hand head',H.round(3),'tail',T.round(3),'len',np.linalg.norm(T-H).round(3))
for bb in ['mixamorig:LeftForeArm']:
    x=arm.data.bones[bb]; print(bb,np.array(arm.matrix_world@x.head_local).round(3),np.array(arm.matrix_world@x.tail_local).round(3))
mw=np.array(o.matrix_world)
V=np.array([v.co for v in o.data.vertices]); V=(np.c_[V,np.ones(len(V))]@mw.T)[:,:3]
gi=o.vertex_groups['mixamorig:LeftHand'].index
w=np.zeros(len(V))
for v in o.data.vertices:
    for g in v.groups:
        if g.group==gi: w[v.index]=g.weight
E=np.array([e.vertices[:] for e in o.data.edges])
ax=(T-H)/np.linalg.norm(T-H)
d=(V-H)@ax
sel=(w>0.01)
print('verts w>0.01',sel.sum(),'d range',d[sel].min().round(3),d[sel].max().round(3))
# islands among hand verts
import collections
def comps(mask):
    adj=collections.defaultdict(list)
    for a,c in E:
        if mask[a] and mask[c]: adj[a].append(c); adj[c].append(a)
    seen=set(); out=[]
    for s in np.where(mask)[0]:
        if s in seen: continue
        st=[s]; seen.add(s); cc=[]
        while st:
            x=st.pop(); cc.append(x)
            for y in adj[x]:
                if y not in seen: seen.add(y); st.append(y)
        out.append(cc)
    return out
L=d[sel].max()
for frac in [0.0,0.2,0.4,0.5,0.6,0.7,0.8,0.9]:
    m=sel&(d>frac*L)
    cs=comps(m); print('beyond %.2f L: %d comps sizes %s'%(frac,len(cs),sorted([len(c) for c in cs],reverse=True)[:8]))
np.savez('/home/user/fr/handL.npz',V=V,E=E,w=w,H=H,T=T,d=d)
# all mesh islands for whole Arms
cs=comps(np.ones(len(V),bool)); print('Arms islands',len(cs),sorted([len(c) for c in cs],reverse=True)[:12])

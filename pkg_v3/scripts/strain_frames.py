import bpy, sys, numpy as np
BL = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=BL); sc=bpy.context.scene; a=bpy.data.objects['Joe_Rig']; a.animation_data.action=bpy.data.actions['Loco_IK']; S=bpy.data.objects['TShirt']
def co():
    dg=bpy.context.evaluated_depsgraph_get(); ev=S.evaluated_get(dg); c=np.empty(len(ev.data.vertices)*3); ev.data.vertices.foreach_get('co',c); M=np.array(ev.matrix_world); return c.reshape(-1,3)@M[:3,:3].T+M[:3,3]
a.data.pose_position='REST'; bpy.context.view_layer.update(); c0=co(); a.data.pose_position='POSE'
zmin=c0[:,2].min(); band=np.where(c0[:,2]<zmin+0.09)[0]; bs=set(band)
e=np.empty(len(S.data.edges)*2,dtype=np.int64); S.data.edges.foreach_get('vertices',e); e=e.reshape(-1,2)
e=np.array([x for x in e if x[0] in bs and x[1] in bs]); L0=np.linalg.norm(c0[e[:,0]]-c0[e[:,1]],axis=1); k=L0>5e-4; e,L0=e[k],L0[k]
res=[]
for f in range(0,532,2):
    sc.frame_set(f); c=co(); r=np.linalg.norm(c[e[:,0]]-c[e[:,1]],axis=1)/L0-1
    res.append((float(np.abs(r).max()),f,float(np.median(np.abs(r))),int((np.abs(r)>0.25).sum())))
res.sort(reverse=True)
print(BL.split('/')[-2],'worst strain frames (max |strain|, frame, median, edges>25%):',[(round(a*100,1),f,round(m*100,1),n) for a,f,m,n in res[:6]])
idle=[x for x in res if x[1] in (14,16,430,520)]; print('  idle:',[(round(a*100,1),f,round(m*100,1),n) for a,f,m,n in idle])

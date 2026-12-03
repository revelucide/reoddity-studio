import bpy, sys, math, numpy as np
from mathutils import Matrix
GLB, BONE, AX, DEG = sys.argv[-4:]; DEG=float(DEG)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=GLB)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; PB=arm.pose.bones; MW=arm.matrix_world; P='mixamorig:'
F=bpy.data.objects['Face']
def w():
    dg=bpy.context.evaluated_depsgraph_get(); ev=F.evaluated_get(dg); c=np.empty(len(ev.data.vertices)*3); ev.data.vertices.foreach_get('co',c); M=np.array(ev.matrix_world); return c.reshape(-1,3)@M[:3,:3].T+M[:3,3]
e=np.empty(len(F.data.edges)*2,dtype=np.int64); F.data.edges.foreach_get('vertices',e); e=e.reshape(-1,2)
bpy.context.view_layer.update(); c0=w(); L0=np.linalg.norm(c0[e[:,0]]-c0[e[:,1]],axis=1); k=L0>5e-4; e,L0=e[k],L0[k]
pb=PB[P+BONE]; h=MW@pb.head; R=Matrix.Translation(h)@Matrix.Rotation(math.radians(DEG),4,AX)@Matrix.Translation(-h); pb.matrix=MW.inverted()@R@MW@pb.matrix
bpy.context.view_layer.update(); c=w(); r=np.linalg.norm(c[e[:,0]]-c[e[:,1]],axis=1)/L0-1
gname={g.index:g.name.replace('mixamorig:','') for g in F.vertex_groups}
def wt(i): return {gname[g.group]:round(g.weight,2) for g in F.data.vertices[i].groups}
print(f'{BONE} {AX} {DEG}: Face edges {len(r)} | p50 {np.percentile(abs(r),50)*100:.1f}% p99 {np.percentile(abs(r),99)*100:.1f}% p99.9 {np.percentile(abs(r),99.9)*100:.1f}% | edges>20%: {(abs(r)>0.2).sum()}')
for j in np.argsort(-abs(r))[:5]:
    m=(c0[e[j,0]]+c0[e[j,1]])/2; print(f'   {r[j]*100:+.0f}%  rest len {L0[j]*1000:.1f}mm at x{m[0]:+.3f} y{m[1]:+.3f} z{m[2]:.3f}  w0 {wt(e[j,0])}  w1 {wt(e[j,1])}')

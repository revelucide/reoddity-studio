# CANDIDATE ONLY (not applied to approved MC_01): shirt hem blends toward the shorts' weights underneath it.
import bpy, sys
from mathutils import kdtree
IN, OUT_BLEND, OUT_GLB = sys.argv[-3:]
bpy.ops.wm.open_mainfile(filepath=IN)
S=bpy.data.objects['TShirt']; H=bpy.data.objects['Shorts']
hn={g.index:g.name for g in H.vertex_groups}
kd=kdtree.KDTree(len(H.data.vertices))
for v in H.data.vertices: kd.insert(H.matrix_world@v.co,v.index)
kd.balance(); zs=[(S.matrix_world@v.co).z for v in S.data.vertices]; zmin=min(zs)
TOP=zmin+0.09; n=0
for v in S.data.vertices:
    p=S.matrix_world@v.co
    f=max(0,min(1,(TOP-p.z)/0.09)); f=f*f*(3-2*f)*0.6        # at most 60% shorts influence at the very hem
    if f<=0: continue
    acc={}; ws=0
    for c,idx,d in kd.find_n(p,6):
        k=1/(d+1e-3); ws+=k
        for g in H.data.vertices[idx].groups: acc[hn[g.group]]=acc.get(hn[g.group],0)+g.weight*k
    acc={k:w/ws for k,w in acc.items()}
    old={S.vertex_groups[g.group].name:g.weight for g in v.groups}
    new={k:old.get(k,0)*(1-f)+acc.get(k,0)*f for k in set(old)|set(acc)}
    top=sorted(new.items(),key=lambda x:-x[1])[:4]; tot=sum(w for _,w in top)
    for g in list(v.groups): S.vertex_groups[g.group].remove([v.index])
    for k,w in top:
        vg=S.vertex_groups.get(k) or S.vertex_groups.new(name=k); vg.add([v.index],w/tot,'REPLACE')
    n+=1
print('hem verts blended',n,'hem band',round(zmin,3),'-',round(TOP,3))
for o in bpy.data.objects: o.select_set(o.type in ('MESH','ARMATURE'))
bpy.ops.export_scene.gltf(filepath=OUT_GLB,export_format='GLB',export_image_format='WEBP',export_image_quality=90,export_animations=False,export_skins=True,export_yup=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print('CAND DONE')

import bpy, sys
from mathutils import Vector
IN, OUT = sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=IN)
sc=bpy.context.scene
# --- flatten hierarchy, apply transforms
root=bpy.data.objects['Joe']
meshes=[o for o in bpy.data.objects if o.type=='MESH']
for o in meshes:
    mw=o.matrix_world.copy(); o.parent=None; o.matrix_world=mw
bpy.data.objects.remove(root)
bpy.ops.object.select_all(action='DESELECT')
for o in meshes: o.select_set(True)
bpy.context.view_layer.objects.active=meshes[0]
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
# --- skeleton (Mixamo names, +X = character's left)
J={
 'Hips':((0,0.01,0.93),(0,0.01,1.02)),
 'Spine':((0,0.01,1.02),(0,0.005,1.14)),
 'Spine1':((0,0.005,1.14),(0,0.0,1.27)),
 'Spine2':((0,0.0,1.27),(0,0.0,1.43)),
 'Neck':((0,0.0,1.43),(0,-0.01,1.54)),
 'Head':((0,-0.01,1.54),(0,-0.02,1.73)),
}
side={
 'Shoulder':((0.03,0.0,1.40),(0.165,0.01,1.355)),
 'Arm':((0.165,0.01,1.355),(0.285,0.02,1.175)),
 'ForeArm':((0.285,0.02,1.175),(0.378,-0.045,1.04)),
 'Hand':((0.378,-0.045,1.04),(0.43,-0.13,0.93)),
 'UpLeg':((0.09,0.01,0.90),(0.11,-0.005,0.49)),
 'Leg':((0.11,-0.005,0.49),(0.14,0.045,0.09)),
 'Foot':((0.14,0.045,0.09),(0.143,-0.08,0.02)),
 'ToeBase':((0.143,-0.08,0.02),(0.143,-0.16,0.02)),
}
par={'Spine':'Hips','Spine1':'Spine','Spine2':'Spine1','Neck':'Spine2','Head':'Neck',
     'Shoulder':'Spine2','Arm':'Shoulder','ForeArm':'Arm','Hand':'ForeArm','UpLeg':'Hips','Leg':'UpLeg','Foot':'Leg','ToeBase':'Foot'}
arm=bpy.data.armatures.new('JoeRig'); ao=bpy.data.objects.new('JoeRig',arm); sc.collection.objects.link(ao)
arm.display_type='STICK'
bpy.context.view_layer.objects.active=ao; bpy.ops.object.select_all(action='DESELECT'); ao.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
eb=arm.edit_bones
P='mixamorig:'
for n,(h,t) in J.items():
    b=eb.new(P+n); b.head=h; b.tail=t; b.roll=0
for s,sx in (('Left',1),('Right',-1)):
    for n,(h,t) in side.items():
        b=eb.new(P+s+n); b.head=(h[0]*sx,h[1],h[2]); b.tail=(t[0]*sx,t[1],t[2])
for n,b in [(n,eb[P+n]) for n in J]:
    if n in par: b.parent=eb[P+par[n]]; b.use_connect=True
for s in ('Left','Right'):
    for n in side:
        b=eb[P+s+n]; pn=par[n]; b.parent=eb[P+(pn if pn in J else s+pn)]
        b.use_connect = n not in ('Shoulder','UpLeg')
# rolls: legs/arms consistent
bpy.ops.armature.select_all(action='SELECT'); bpy.ops.armature.calculate_roll(type='GLOBAL_POS_Y')
for s in ('Left','Right'):
    for n in ('Shoulder','Arm','ForeArm','Hand'):
        eb[P+s+n].select=True
bpy.ops.armature.select_all(action='DESELECT')
for s in ('Left','Right'):
    for n in ('Shoulder','Arm','ForeArm','Hand'): eb[P+s+n].select=True
bpy.ops.armature.calculate_roll(type='GLOBAL_NEG_Z')
bpy.ops.object.mode_set(mode='OBJECT')
# --- weighting: join copies of deforming meshes, heat-weight once, transfer to originals
rigid_head=['Hair']
face_follow=['Eyes','Mouth']
skin=[o for o in meshes if o.name not in rigid_head+face_follow]
bpy.ops.object.select_all(action='DESELECT')
copies=[]
for o in skin:
    c=o.copy(); c.data=o.data.copy(); sc.collection.objects.link(c); copies.append(c); c.select_set(True)
bpy.context.view_layer.objects.active=copies[0]; bpy.ops.object.join()
proxy=bpy.context.active_object; proxy.name='WeightProxy'
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=0.0005); bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.select_all(action='DESELECT'); proxy.select_set(True); ao.select_set(True); bpy.context.view_layer.objects.active=ao
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
empty=sum(1 for v in proxy.data.vertices if not v.groups)
print("PROXY verts",len(proxy.data.vertices),"unweighted",empty)
# smooth proxy weights lightly
bpy.context.view_layer.objects.active=proxy; bpy.ops.object.mode_set(mode='WEIGHT_PAINT')
bpy.ops.object.vertex_group_smooth(group_select_mode='ALL',factor=0.5,repeat=2)
bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
bpy.ops.object.vertex_group_normalize_all(lock_active=False)
bpy.ops.object.mode_set(mode='OBJECT')
from mathutils import kdtree
pv=proxy.data.vertices; kd=kdtree.KDTree(len(pv))
for v in pv: kd.insert(proxy.matrix_world@v.co,v.index)
kd.balance()
gname={g.index:g.name for g in proxy.vertex_groups}
for o in skin:
    groups={}
    for v in o.data.vertices:
        co,idx,d=kd.find(o.matrix_world@v.co)
        for g in pv[idx].groups:
            if g.weight>1e-4:
                n=gname[g.group]
                if n not in groups: groups[n]=o.vertex_groups.new(name=n)
                groups[n].add([v.index],g.weight,'REPLACE')

# --- face: lock skull/jaw to Head, keep throat on Neck
face=bpy.data.objects['Face']
gh=face.vertex_groups.get(P+'Head') or face.vertex_groups.new(name=P+'Head')
for v in face.data.vertices:
    z=v.co.z; y=v.co.y
    if z>=1.50: f=1.0
    elif z>=1.44 and y<-0.02: f=(z-1.44)/0.06
    else: continue
    f=f*f*(3-2*f)
    for g in v.groups:
        if g.group!=gh.index: g.weight*= (1-f)
    cur=sum(g.weight for g in v.groups if g.group==gh.index)
    gh.add([v.index],cur*(1-f)+f,'REPLACE')
    tot=sum(g.weight for g in v.groups)
    for g in v.groups: g.weight/=tot
# eyes & teeth copy weights from nearest face vertex
fkd=kdtree.KDTree(len(face.data.vertices))
for v in face.data.vertices: fkd.insert(v.co,v.index)
fkd.balance(); fn={g.index:g.name for g in face.vertex_groups}
for nm in face_follow:
    o=bpy.data.objects[nm]
    for v in o.data.vertices:
        co,idx,d=fkd.find(v.co)
        for g in face.data.vertices[idx].groups:
            if g.weight>1e-4:
                vg=o.vertex_groups.get(fn[g.group]) or o.vertex_groups.new(name=fn[g.group])
                vg.add([v.index],g.weight,'REPLACE')
for o in meshes:
    if o.name in rigid_head:
        g=o.vertex_groups.new(name=P+'Head'); g.add(range(len(o.data.vertices)),1.0,'REPLACE')
    o.parent=ao; mod=o.modifiers.new('Armature','ARMATURE'); mod.object=ao
    # drop empty groups
    used={g.group for v in o.data.vertices for g in v.groups if g.weight>1e-4}
    for g in list(o.vertex_groups):
        if g.index not in used: o.vertex_groups.remove(g)
bpy.data.objects.remove(proxy)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("DONE")

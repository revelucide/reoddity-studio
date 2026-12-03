import bpy, sys, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath='/home/claude/work/out3/Joe_rigged.glb')
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; sc=bpy.context.scene; PB=arm.pose.bones; P='mixamorig:'
for pb in PB: pb.rotation_mode='QUATERNION'
S=bpy.data.objects['TShirt']; A=bpy.data.objects['Arms']; Hs=bpy.data.objects['Shorts']
def poke(skin):
    dg=bpy.context.evaluated_depsgraph_get(); es=S.evaluated_get(dg); ek=skin.evaluated_get(dg)
    t=BVHTree.FromPolygons([es.matrix_world@v.co for v in es.data.vertices],[p.vertices[:] for p in es.data.polygons])
    n=0; d=0; zs=[]
    for v in ek.data.vertices:
        p=ek.matrix_world@v.co
        if not (0.86<p.z<1.10) or abs(p.x)>0.25: continue
        h=t.find_nearest(p,0.03)
        if h[0] is not None:
            s=(p-h[0]).dot(h[1])
            if s>0.002: n+=1; d=max(d,s); zs.append(round(p.z,2))
    return n, round(d*1000,1), sorted(set(zs))[:4]
print('REST A-pose      Arms(torso skin) thru shirt:',poke(A),' Shorts thru shirt:',poke(Hs))
def rot(n,ax,deg):
    bpy.context.view_layer.update(); pb=PB[P+n]; h=arm.matrix_world@pb.head
    R=Matrix.Translation(h)@Matrix.Rotation(math.radians(deg),4,ax)@Matrix.Translation(-h)
    m=arm.matrix_world.inverted()@R@arm.matrix_world@pb.matrix; pb.matrix=Matrix.LocRotScale(m.translation,m.to_quaternion(),(1,1,1))
rot('LeftArm','Y',40); rot('RightArm','Y',-40); bpy.context.view_layer.update()
print('ARMS DOWN only   Arms(torso skin) thru shirt:',poke(A),' Shorts thru shirt:',poke(Hs))

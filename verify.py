import bpy, sys, math
from mathutils import Matrix
GLB, OUT = sys.argv[-2:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
ms=[o for o in bpy.data.objects if o.type=='MESH']
print("bones",len(arm.data.bones),"meshes",len(ms),"tris",sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in ms))
print("skinned",all(any(m.type=='ARMATURE' for m in o.modifiers) for o in ms))
bpy.ops.wm.save_as_mainfile(filepath=OUT+'_rest.blend')
P='mixamorig:'
def rot(n,ax,d):
    bpy.context.view_layer.update(); pb=arm.pose.bones[P+n]; h=arm.matrix_world@pb.head
    R=Matrix.Translation(h)@Matrix.Rotation(math.radians(d),4,ax)@Matrix.Translation(-h)
    pb.matrix=arm.matrix_world.inverted()@R@arm.matrix_world@pb.matrix
rot('LeftArm','Y',40); rot('RightArm','Y',-40); rot('RightForeArm','X',-60); rot('Head','Z',15); rot('Spine1','Z',-6)
bpy.ops.wm.save_as_mainfile(filepath=OUT+'_pose.blend')

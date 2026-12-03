import bpy, sys, math
from mathutils import Matrix, Vector
BL, OUT, POSE = sys.argv[-3:]
bpy.ops.wm.open_mainfile(filepath=BL)
ao=bpy.data.objects['JoeRig']; P='mixamorig:'
def rot(name, axis, deg):
    bpy.context.view_layer.update()
    pb=ao.pose.bones[P+name]; h=(ao.matrix_world@pb.head)
    R=Matrix.Translation(h)@Matrix.Rotation(math.radians(deg),4,axis)@Matrix.Translation(-h)
    pb.matrix=ao.matrix_world.inverted()@R@ao.matrix_world@pb.matrix
if POSE=='action':
    rot('LeftArm','Y',38); rot('RightArm','Y',-38)        # arms down to sides
    rot('LeftForeArm','X',-80)                              # left elbow bend forward-up
    rot('RightArm','X',-25); rot('RightForeArm','X',-25)    # right arm swing forward
    rot('LeftUpLeg','X',-30); rot('LeftLeg','X',45)        # left thigh forward, knee bend
    rot('RightUpLeg','X',15); rot('RightLeg','X',10)
    rot('Spine1','Z',10); rot('Head','Z',-25); rot('Neck','X',-8)
bpy.ops.wm.save_as_mainfile(filepath=OUT+'.blend')

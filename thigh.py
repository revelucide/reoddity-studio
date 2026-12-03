import bpy, sys, math
from mathutils import Vector
BL, ACT, F0, F1 = sys.argv[-4:]
bpy.ops.wm.open_mainfile(filepath=BL); a=bpy.data.objects['Joe_Rig']; a.animation_data.action=bpy.data.actions[ACT]; sc=bpy.context.scene; PB=a.pose.bones; M=a.matrix_world; P='mixamorig:'
mx=0; at=None; hz=[]
for f in range(int(F0),int(F1)):
    sc.frame_set(f)
    hq=M.to_3x3()@PB[P+'Hips'].matrix.to_3x3()@a.data.bones[P+'Hips'].matrix_local.to_3x3().inverted(); fw=hq@Vector((0,-1,0)); fw.z=0; fw.normalize()
    hz.append((M@PB[P+'Hips'].head).z)
    for s in ('Left','Right'):
        h=M@PB[P+s+'UpLeg'].head; k=M@PB[P+s+'Leg'].head; d=k-h
        ang=math.degrees(math.atan2(d.dot(fw), -d.z))   # forward thigh flexion from vertical
        if ang>mx: mx=ang; at=(f,s)
print(f'{BL.split("/")[-1]:22s} {ACT:10s} max thigh flexion {mx:5.1f} deg at {at}   hips z mean {1000*sum(hz)/len(hz):6.1f} mm')

import bpy, json, sys, numpy as np
bpy.ops.wm.open_mainfile(filepath=sys.argv[-2]); plan=json.load(open(sys.argv[-1]))
a=bpy.data.objects['Joe_Rig']; P=a.pose.bones; sc=bpy.context.scene; D=[]
for act in ('Loco','Loco_IK'):
    a.animation_data.action=bpy.data.actions[act]; row=[]
    for f in range(plan['frames']):
        sc.frame_set(f); row.append([list(a.matrix_world@P['mixamorig:LeftFoot'].head),list(a.matrix_world@P['mixamorig:RightFoot'].head)])
    D.append(np.array(row))
c=np.linalg.norm(D[1]-D[0],axis=2)*1000
for n,t0,t1 in plan['segments']:
    f0,f1=int(t0*30),int(t1*30); print(f'{n:24s} max lock correction {c[f0:f1+1].max():6.1f} mm')
i=np.unravel_index(c.argmax(),c.shape); print('OVERALL max',round(float(c.max()),1),'mm at frame',int(i[0]),'foot','LR'[i[1]])

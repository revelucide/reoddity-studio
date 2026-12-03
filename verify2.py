import bpy, numpy as np
def shoe(f0,f1):
    sc=bpy.context.scene; o=bpy.data.objects['Shoes']; out={}
    for f in range(f0,f1,3):
        sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); ev=o.evaluated_get(dg)
        c=np.empty(len(ev.data.vertices)*3); ev.data.vertices.foreach_get('co',c); M=np.array(ev.matrix_world); out[f]=c.reshape(-1,3)@M[:3,:3].T+M[:3,3]
    return out
bpy.ops.wm.open_mainfile(filepath='/home/claude/work/test_anim_ik.blend'); a=bpy.data.objects['Joe_Rig']; ref={}
for act in ('RigTest','RigTest_IK'):
    a.animation_data.action=bpy.data.actions[act]; ref[act]=shoe(0,390)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps=30
bpy.ops.import_scene.gltf(filepath='/home/claude/work/Joe_rigtest_FK_IK.glb')
a2=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
print('GLB clips',sorted(x.name for x in bpy.data.actions))
for act,clip in (('RigTest','JoeRigTest_FK'),('RigTest_IK','JoeRigTest_IK')):
    A=[x for x in bpy.data.actions if x.name.startswith(clip)][0]
    a2.animation_data.action=A; s=shoe(0,390)
    print(clip,'shoe mesh max diff mm vs source',round(max(float(np.abs(s[f]-ref[act][f]).max()) for f in s)*1000,4))

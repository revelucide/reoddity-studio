# Copy the baked test animation (with IK walk) onto the approved master .blend via roll-independent deltas, export GLB
import bpy, sys, json
from mathutils import Matrix
SRC, MASTER, OUT_GLB, OUT_BLEND = sys.argv[-4:]
bpy.ops.wm.open_mainfile(filepath=SRC)
a=bpy.data.objects['Joe_Rig']; a.animation_data.action=bpy.data.actions['RigTest_IK']; sc=bpy.context.scene
D={}
for f in range(0,390):
    sc.frame_set(f)
    D[f]={b.name:(b.matrix @ a.data.bones[b.name].matrix_local.inverted()) for b in a.pose.bones}
bpy.ops.wm.open_mainfile(filepath=MASTER)
sc=bpy.context.scene; sc.render.fps=30; sc.frame_start=0; sc.frame_end=389
a=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
act=bpy.data.actions.new('RigTest_IK'); a.animation_data_create(); a.animation_data.action=act
order=sorted(a.pose.bones,key=lambda b:len(b.parent_recursive))
for pb in a.pose.bones: pb.rotation_mode='QUATERNION'
for f in range(0,390):
    sc.frame_set(f)
    for pb in order:
        pb.matrix = D[f][pb.name] @ a.data.bones[pb.name].matrix_local
        bpy.context.view_layer.update()
    for pb in a.pose.bones:
        pb.keyframe_insert('rotation_quaternion',frame=f)
        pb.keyframe_insert('location',frame=f)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
for o in bpy.data.objects: o.select_set(o.type in ('MESH','ARMATURE'))
bpy.ops.export_scene.gltf(filepath=OUT_GLB,export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='ACTIVE_ACTIONS',
    export_image_format='WEBP',export_image_quality=90,export_force_sampling=True,export_frame_range=True,export_yup=True)
print('TRANSFER DONE')

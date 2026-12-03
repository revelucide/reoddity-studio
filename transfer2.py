# Copy baked actions (FK + IK) onto the approved master .blend via roll-independent deltas; export one GLB with 2 named clips
import bpy, sys
SRC, MASTER, OUT_GLB, OUT_BLEND = sys.argv[-4:]
CLIPS = [('RigTest', 'JoeRigTest_FK'), ('RigTest_IK', 'JoeRigTest_IK')]
bpy.ops.wm.open_mainfile(filepath=SRC)
a = bpy.data.objects['Joe_Rig']; sc = bpy.context.scene; D = {}
for src, _ in CLIPS:
    a.animation_data.action = bpy.data.actions[src]; D[src] = {}
    for f in range(0, 390):
        sc.frame_set(f); D[src][f] = {b.name: (b.matrix @ a.data.bones[b.name].matrix_local.inverted()) for b in a.pose.bones}
bpy.ops.wm.open_mainfile(filepath=MASTER)
sc = bpy.context.scene; sc.render.fps = 30; sc.frame_start = 0; sc.frame_end = 389
a = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; a.animation_data_create()
order = sorted(a.pose.bones, key=lambda b: len(b.parent_recursive))
for pb in a.pose.bones: pb.rotation_mode = 'QUATERNION'
for src, name in CLIPS:
    act = bpy.data.actions.new(name); act.use_fake_user = True; a.animation_data.action = act
    for f in range(0, 390):
        sc.frame_set(f)
        for pb in order:
            pb.matrix = D[src][f][pb.name] @ a.data.bones[pb.name].matrix_local
            pb.scale = (1, 1, 1); bpy.context.view_layer.update()
        for pb in a.pose.bones:
            pb.keyframe_insert('rotation_quaternion', frame=f); pb.keyframe_insert('location', frame=f)
    a.animation_data.action = None
    tr = a.animation_data.nla_tracks.new(); tr.name = name; st = tr.strips.new(name, 0, act); st.name = name
for pb in a.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
for o in bpy.data.objects: o.select_set(o.type in ('MESH', 'ARMATURE'))
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format='GLB', use_selection=True, export_animations=True,
    export_animation_mode='NLA_TRACKS', export_image_format='WEBP', export_image_quality=90, export_force_sampling=True, export_yup=True)
print('TRANSFER DONE')

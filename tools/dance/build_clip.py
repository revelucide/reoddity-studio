"""Write the retargeted dance as a Blender action on a COPY of Joe (the approved file is opened read-only and saved
under a new name), then export GLB + FBX of the clip.
usage: python -I build_clip.py JOE_BLEND RETARGET.npz OUT_DIR CLIP_ID"""
import bpy, sys, os, numpy as np
src, rt, out, cid = sys.argv[-4:]
bpy.ops.wm.open_mainfile(filepath=src)
d = np.load(rt); Q = d['quat']; HL = d['hips_loc']; ORDER = list(d['order']); N = Q.shape[0]
sc = bpy.context.scene; sc.render.fps = 30; sc.render.fps_base = 1.0; sc.frame_start = 1; sc.frame_end = N
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
arm.animation_data_create(); act = bpy.data.actions.new(cid); act.use_fake_user = True; arm.animation_data.action = act
for b in ORDER:
    pb = arm.pose.bones['mixamorig:' + b]; pb.rotation_mode = 'QUATERNION'
for t in range(N):
    for i, b in enumerate(ORDER):
        pb = arm.pose.bones['mixamorig:' + b]; pb.rotation_quaternion = [float(v) for v in Q[t, i]]
        pb.keyframe_insert('rotation_quaternion', frame=t + 1)
    hb = arm.pose.bones['mixamorig:Hips']; hb.location = [float(v) for v in HL[t]]; hb.keyframe_insert('location', frame=t + 1)
for fc in (act.fcurves if hasattr(act, 'fcurves') else [c for l in act.layers for s in l.strips for cb in s.channelbags for c in cb.fcurves]):
    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
os.makedirs(out, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=f'{out}/{cid}.blend', copy=True)
bpy.ops.export_scene.gltf(filepath=f'{out}/{cid}.glb', export_format='GLB', export_animations=True, export_animation_mode='ACTIONS', export_force_sampling=True)
bpy.ops.export_scene.fbx(filepath=f'{out}/{cid}.fbx', bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, add_leaf_bones=False)
print('WROTE', out, N, 'frames')

# Stage 5 GLB export: character (body + morph animation), camera and the environment meshes. Opens the compiled blend; never saves it.
import bpy, sys, json
BL, GLB, SJ = sys.argv[-3:]
bpy.ops.wm.open_mainfile(filepath=BL); sc = bpy.context.scene; arm = bpy.data.objects['Joe_Rig']
for o in bpy.data.objects: o.select_set(o.type in ('MESH', 'ARMATURE', 'CAMERA'))
bpy.ops.export_scene.gltf(filepath=GLB, export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='SCENE', export_morph=True, export_morph_animation=True,
                          export_force_sampling=True, export_cameras=True, export_image_format='WEBP', export_image_quality=88, export_yup=True, export_frame_range=True)
S = {}
for f in (0, 120, 300, 450, 600, 800):
    sc.frame_set(f)
    S[f] = dict(morph={o.name: {kb.name: round(kb.value, 5) for kb in o.data.shape_keys.key_blocks[1:]} for o in bpy.data.objects if o.type == 'MESH' and o.data.shape_keys and o.parent == arm},
                hips_q=list(arm.pose.bones['mixamorig:Hips'].rotation_quaternion), head_q=list(arm.pose.bones['mixamorig:Head'].rotation_quaternion))
json.dump(S, open(SJ, 'w'), indent=1); print('GLB EXPORTED', GLB)

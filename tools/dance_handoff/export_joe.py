"""Export Joe v3.1 for an outside animator (handoff pack). Opens the approved rig read-only and writes NEW files only.

    python3 -I export_joe.py RIG.blend OUT_DIR
Writes OUT_DIR/Joe_v3_1.blend (Joe only: rig, meshes, materials with packed textures, finger controls; face morphs at 0
= neutral; no other studio assets) and OUT_DIR/Joe_v3_1.fbx (rig + meshes, rest pose, metres, Z-up, no animation),
plus OUT_DIR/rig_dump.json (every bone's name, parent, rest head/tail/roll, rest matrix, limits) for RIG_SPEC.md.
"""
import sys, os, json, math
import bpy
from mathutils import Matrix

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
RIG, OUT = a[:2]
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=RIG)
arm = bpy.data.objects['Joe_Rig']
keep = {arm.name} | {c.name for c in arm.children}
for o in list(bpy.data.objects):
    if o.name not in keep: bpy.data.objects.remove(o, do_unlink=True)
for o in bpy.data.objects:                                   # neutral face: morphs stored at 1.0 in the studio file
    k = o.data.shape_keys if o.type == 'MESH' else None
    if k:
        for kb in k.key_blocks[1:]: kb.value = 0.0
for pb in arm.pose.bones:
    pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
for k in [k for k in arm.keys() if k.startswith(('curl_', 'spread_'))]: arm[k] = 0.0
if arm.animation_data: arm.animation_data.action = None
sc = bpy.context.scene; sc.render.fps = 30; sc.render.fps_base = 1; sc.frame_start, sc.frame_end = 1, 158
sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 1.0
bpy.ops.file.pack_all()
bpy.ops.outliner.orphans_purge(do_recursive=True) if hasattr(bpy.ops.outliner, 'orphans_purge') else None
bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/Joe_v3_1.blend', copy=True, compress=True)

# FBX: rest pose, metres, Z-up (as in Blender), armature + meshes, no animation, no leaf bones
for o in bpy.data.objects: o.select_set(o.name in keep)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.fbx(filepath=f'{OUT}/Joe_v3_1.fbx', use_selection=True, object_types={'ARMATURE', 'MESH'},
                         apply_unit_scale=True, global_scale=1.0, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
                         add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=False, mesh_smooth_type='FACE',
                         use_armature_deform_only=False, path_mode='COPY', embed_textures=True, use_custom_props=True)

dump = dict(rig_version=arm.data.get('rig_version', ''), object_matrix_world=[list(r) for r in arm.matrix_world], bones=[])
for b in arm.data.bones:
    pb = arm.pose.bones[b.name]; lim = None
    for c in pb.constraints:
        if c.type == 'LIMIT_ROTATION':
            lim = dict(space=c.owner_space, x=[round(math.degrees(c.min_x), 1), round(math.degrees(c.max_x), 1)] if c.use_limit_x else None,
                       y=[round(math.degrees(c.min_y), 1), round(math.degrees(c.max_y), 1)] if c.use_limit_y else None,
                       z=[round(math.degrees(c.min_z), 1), round(math.degrees(c.max_z), 1)] if c.use_limit_z else None, euler_order=getattr(c, 'euler_order', ''))
    rest = b.matrix_local
    dump['bones'].append(dict(name=b.name, parent=b.parent.name if b.parent else None,
                              head=[round(v, 5) for v in b.head_local], tail=[round(v, 5) for v in b.tail_local],
                              roll_deg=round(math.degrees(b.AxisRollFromMatrix(rest.to_3x3())[1]), 3),
                              rest_quat_wxyz=[round(v, 6) for v in rest.to_quaternion()], length=round(b.length, 5),
                              deform=b.use_deform, limits=lim,
                              constraints=[c.type for c in pb.constraints]))
dump['controls'] = sorted(k for k in arm.keys() if k.startswith(('curl_', 'spread_')))
json.dump(dump, open(f'{OUT}/rig_dump.json', 'w'), indent=1)
print('EXPORTED', OUT, len(dump['bones']), 'bones')

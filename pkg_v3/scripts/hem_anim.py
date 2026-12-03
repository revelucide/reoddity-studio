# Render the hem close-up views as animations (camera follows the pelvis). usage: hem_anim.py BLEND ACTION OUTDIR NF
import bpy, sys, math
from mathutils import Vector
BL, ACT, OUTD, NF = sys.argv[-4:]; NF = int(NF)
bpy.ops.wm.open_mainfile(filepath=BL); sc = bpy.context.scene
arm = bpy.data.objects['Joe_Rig']; arm.animation_data.action = bpy.data.actions[ACT]; MW = arm.matrix_world; P = 'mixamorig:'
sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x = 540; sc.render.resolution_y = 240
sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'BOTH'
sh.background_type = 'VIEWPORT'; sh.background_color = (0.16, 0.17, 0.19); sc.display.render_aa = '8'
col = {'Hand': (0.78, 0.58, 0.48), 'Torso': (0.78, 0.58, 0.48), 'Legs': (0.78, 0.58, 0.48), 'Shorts': (0.66, 0.55, 0.38),
       'T-shirt': (0.95, 0.95, 0.95), 'T-shirt_Sleeves': (0.95, 0.95, 0.95), 'Shoes': (0.45, 0.46, 0.45), 'Face': (0.78, 0.58, 0.48)}
for m in bpy.data.materials:
    if m.name in col: m.diffuse_color = (*col[m.name], 1)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 40
sc.frame_start, sc.frame_end = 0, NF - 1
for name, deg in (('front', 0), ('q34', 40), ('sideL', 90), ('sideR', -90)):
    for f in range(NF):
        sc.frame_set(f); hb = arm.pose.bones[P + 'Hips']; c = MW @ hb.head
        R = MW.to_3x3() @ hb.matrix.to_3x3() @ arm.data.bones[P + 'Hips'].matrix_local.to_3x3().inverted()
        fw = R @ Vector((0, -1, 0)); fw.z = 0; fw.normalize(); a = math.atan2(fw.x, -fw.y) + math.radians(deg)
        d = Vector((math.sin(a), -math.cos(a), 0)); tgt = c + Vector((0, 0, -0.03))
        cam.location = tgt + d * 1.0 + Vector((0, 0, 0.04)); cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
    sc.render.filepath = f'{OUTD}/{name}_'; bpy.ops.render.render(animation=True)
    if cam.animation_data: cam.animation_data_clear()
print('HEM ANIM DONE')

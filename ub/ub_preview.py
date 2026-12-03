import bpy, sys, json, math
from mathutils import Vector
BL, ACT, OUT, ITEMS = sys.argv[-4:]   # ITEMS = "label@frame;label@frame"
bpy.ops.wm.open_mainfile(filepath=BL); sc = bpy.context.scene
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; arm.animation_data.action = bpy.data.actions[ACT]
sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x = 300; sc.render.resolution_y = 420
sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.background_type = 'VIEWPORT'; sh.background_color = (0.86, 0.87, 0.89)
col = {'Face': (0.78, 0.58, 0.48), 'Hand': (0.78, 0.58, 0.48), 'Torso': (0.78, 0.58, 0.48), 'Legs': (0.78, 0.58, 0.48), 'Hair': (0.12, 0.1, 0.09),
       'Shoes': (0.45, 0.46, 0.45), 'Shorts': (0.72, 0.6, 0.42), 'T-shirt': (0.93, 0.93, 0.93), 'T-shirt_Sleeves': (0.93, 0.93, 0.93), 'Eyes': (0.9, 0.9, 0.9)}
for m in bpy.data.materials:
    if m.name in col: m.diffuse_color = (*col[m.name], 1)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 45
from PIL import Image, ImageDraw
items = [x.split('@') for x in ITEMS.split(';')]
S = Image.new('RGB', (300 * len(items), 444), (240, 240, 240)); d = ImageDraw.Draw(S)
for i, (lab, f) in enumerate(items):
    sc.frame_set(int(f)); hb = arm.pose.bones['mixamorig:Hips']; c = arm.matrix_world @ hb.head
    tgt = Vector((c.x, c.y, 1.2)); cam.location = tgt + Vector((1.25, -2.0, 0.25)); cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    p = f'{OUT}_{i}.png'; sc.render.filepath = p; bpy.ops.render.render(write_still=True); S.paste(Image.open(p), (300 * i, 24)); d.text((300 * i + 6, 5), lab, fill=(0, 0, 0))
S.save(OUT + '_sheet.png'); print('PREVIEW DONE')

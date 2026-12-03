# Hem close-ups: front / side / three-quarter views that follow the pelvis. Workbench, flat clothing colours.
# usage: hem_views.py BLEND ACTION OUT_PREFIX "f1,f2,..." [label]
import bpy, sys, math
from mathutils import Vector
BL, ACT, OUT, FR, LABEL = sys.argv[-5:]
bpy.ops.wm.open_mainfile(filepath=BL); sc = bpy.context.scene
arm = bpy.data.objects['Joe_Rig']; arm.animation_data.action = bpy.data.actions[ACT]; MW = arm.matrix_world; P = 'mixamorig:'
sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x = 420; sc.render.resolution_y = 420
sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'BOTH'
sh.background_type = 'VIEWPORT'; sh.background_color = (0.16, 0.17, 0.19); sc.display.render_aa = '8'
col = {'Hand': (0.78, 0.58, 0.48), 'Torso': (0.78, 0.58, 0.48), 'Legs': (0.78, 0.58, 0.48), 'Shorts': (0.66, 0.55, 0.38),
       'T-shirt': (0.95, 0.95, 0.95), 'T-shirt_Sleeves': (0.95, 0.95, 0.95), 'Shoes': (0.45, 0.46, 0.45), 'Face': (0.78, 0.58, 0.48)}
for m in bpy.data.materials:
    if m.name in col: m.diffuse_color = (*col[m.name], 1)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
VIEWS = [('front', 0), ('3/4', 40), ('side L', 90), ('side R', -90)]
from PIL import Image, ImageDraw
frames = [int(x) for x in FR.split(',')]; tiles = []
for f in frames:
    sc.frame_set(f); hb = arm.pose.bones[P + 'Hips']; c = MW @ hb.head
    R = MW.to_3x3() @ hb.matrix.to_3x3() @ arm.data.bones[P + 'Hips'].matrix_local.to_3x3().inverted()
    fw = R @ Vector((0, -1, 0)); fw.z = 0; fw.normalize(); yaw = math.atan2(fw.x, -fw.y)
    row = []
    for name, deg in VIEWS:
        a = yaw + math.radians(deg); d = Vector((math.sin(a), -math.cos(a), 0))
        tgt = c + Vector((0, 0, -0.02)); cam.location = tgt + d * 1.15 + Vector((0, 0, 0.05))
        cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
        p = f'{OUT}_{f}_{name.replace('/', '').replace(' ', '')}.png'; sc.render.filepath = p; bpy.ops.render.render(write_still=True); row.append(p)
    tiles.append((f, row))
W = 420; S = Image.new('RGB', (W * len(VIEWS), (W + 26) * len(tiles) + 30), (24, 25, 28)); d = ImageDraw.Draw(S)
d.text((8, 8), LABEL, fill=(235, 235, 235))
for r, (f, row) in enumerate(tiles):
    for k, p in enumerate(row):
        S.paste(Image.open(p), (k * W, 30 + r * (W + 26) + 26)); d.text((k * W + 8, 30 + r * (W + 26) + 6), f'f{f}  {VIEWS[k][0]}', fill=(200, 200, 200))
S.save(OUT + '_sheet.png'); print('VIEWS DONE', OUT + '_sheet.png')

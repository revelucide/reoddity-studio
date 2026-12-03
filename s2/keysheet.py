# Render key-pose stills on the real MC_01 rig. usage: keysheet.py BLEND ACTION CLIPS.json OUTPNG "NAME,NAME" [closeup]
# Frames: 3 per clip at fractions of its length (+ optional shoulder close-up at the middle one).
import bpy, sys, json
from mathutils import Vector
BL, ACT, CJ, OUT, NAMES, MODE = sys.argv[-6:]
meta = {c['name']: c for c in json.load(open(CJ))['clips']}
bpy.ops.wm.open_mainfile(filepath=BL); sc = bpy.context.scene
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True
sh.background_type = 'VIEWPORT'; sh.background_color = (0.86, 0.87, 0.89); sc.display.render_aa = '8'
col = {'T-shirt': (0.93, 0.93, 0.93), 'T-shirt_Sleeves': (0.93, 0.93, 0.93), 'Shorts': (0.72, 0.6, 0.42), 'Hair': (0.12, 0.1, 0.09), 'Shoes': (0.45, 0.46, 0.45)}
for m in bpy.data.materials: m.diffuse_color = (*col.get(m.name, (0.78, 0.58, 0.48)), 1)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
import os; tmp = '/tmp/ks'; os.makedirs(tmp, exist_ok=True); files = []
for n in NAMES.split(','):
    c = meta[n]; a = bpy.data.actions[ACT if c['base'] == 'STANCE' else n]; arm.animation_data.action = a
    f0 = c['start'] if c['base'] == 'STANCE' else 0
    for j, fr in enumerate((0.2, 0.4, 0.62)):
        f = f0 + int(c['frames'] * fr); sc.frame_set(f)
        h = arm.matrix_world @ arm.pose.bones['mixamorig:Hips'].head
        close = MODE == 'closeup' and j == 1
        tgt = Vector((h.x, h.y, 1.32 if close else 0.98)); cam.data.lens = 50
        cam.location = tgt + (Vector((0.55, -0.95, 0.12)) if close else Vector((1.55, -2.75, 0.32)))
        cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.resolution_x, sc.render.resolution_y = (300, 300) if close else (270, 480)
        p = f'{tmp}/{n}_{j}.png'; sc.render.filepath = p; bpy.ops.render.render(write_still=True); files.append((n, j, p, f))
json.dump(files, open(OUT + '.json', 'w'))
print('KEYSHEET DONE')

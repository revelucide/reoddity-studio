# Render setup for locomotion: clay workbench, grid, footprint decals at planned plants, smoothed tracking camera.
import bpy, sys, math, json
from mathutils import Vector, Matrix
BL, PLAN, OUT, FRAMES, ACTION = sys.argv[-5:]
bpy.ops.wm.open_mainfile(filepath=BL)
plan = json.load(open(PLAN)); sc = bpy.context.scene
arm = bpy.data.objects['Joe_Rig']; arm.animation_data.action = bpy.data.actions[ACTION]
sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x = 540; sc.render.resolution_y = 960
sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'BOTH'
sh.show_shadows = True; sh.shadow_intensity = 0.35; sh.background_type = 'VIEWPORT'; sh.background_color = (0.86, 0.87, 0.89)
sc.display.render_aa = '8'
col = {'Face': (0.78, 0.58, 0.48), 'Hand': (0.78, 0.58, 0.48), 'Torso': (0.78, 0.58, 0.48), 'Legs': (0.78, 0.58, 0.48),
       'Feet': (0.78, 0.58, 0.48), 'Hair': (0.12, 0.1, 0.09), 'Eyes': (0.9, 0.9, 0.9), 'Mouth': (0.85, 0.8, 0.75),
       'Shoes': (0.45, 0.46, 0.45), 'Shorts': (0.72, 0.6, 0.42), 'T-shirt': (0.93, 0.93, 0.93), 'T-shirt_Sleeves': (0.93, 0.93, 0.93)}
for m in bpy.data.materials:
    if m.name in col: m.diffuse_color = (*col[m.name], 1)
def mat(n, c): m = bpy.data.materials.new(n); m.diffuse_color = (*c, 1); return m
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, -4, 0)); bpy.context.active_object.data.materials.append(mat('ground', (0.74, 0.75, 0.77)))
lm = mat('grid', (0.47, 0.49, 0.52))
for i in range(-20, 21):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(i * 0.5, -4, 0.001)); o = bpy.context.active_object; o.scale = (0.008, 40, 0.001); o.data.materials.append(lm)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -4 + i * 0.5, 0.001)); o = bpy.context.active_object; o.scale = (40, 0.008, 0.001); o.data.materials.append(lm)
# footprint decals: sole outline centred ~3 cm ahead of the ankle, appear at landing frame
fm = {'L': mat('fpL', (0.12, 0.35, 0.70)), 'R': mat('fpR', (0.78, 0.33, 0.14))}
for e in plan['events']:
    yaw = math.radians(e['to_yaw']); f = Vector((math.sin(yaw), -math.cos(yaw), 0))
    c = Vector((e['to'][0], e['to'][1], 0.0015)) + f * 0.03
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.5, depth=0.001, location=c); o = bpy.context.active_object
    o.scale = (0.10, 0.28, 1); o.rotation_euler = (0, 0, yaw); o.data.materials.append(fm[e['foot']])
    land = int(math.ceil(e['land']))
    o.hide_render = True; o.keyframe_insert('hide_render', frame=0)
    o.hide_render = False; o.keyframe_insert('hide_render', frame=land)
# camera: follows the smoothed root from a fixed world direction
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 38
roots = [Vector((p['root'][0], p['root'][1], 0)) for p in plan['per_frame']]
sm = [roots[0]];
for r in roots[1:]: sm.append(sm[-1].lerp(r, 0.08))
off = Vector((3.0, -3.4, 1.15))
for fi, c in enumerate(sm):
    tgt = c + Vector((0, 0, 0.8)); cam.location = c + off
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.keyframe_insert('location', frame=fi); cam.keyframe_insert('rotation_euler', frame=fi)
sc.frame_start = 0; sc.frame_end = plan['frames'] - 1
if FRAMES == 'all':
    sc.render.filepath = OUT + '/f_'; bpy.ops.render.render(animation=True)
else:
    for f in [int(x) for x in FRAMES.split(',')]:
        sc.frame_set(f); sc.render.filepath = f'{OUT}/p_{f:04d}.png'; bpy.ops.render.render(write_still=True)
print('RENDER DONE')

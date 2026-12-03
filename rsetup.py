# Render setup for the rig test: clay workbench, ground grid, tracking camera.
import bpy, sys, math
from mathutils import Vector
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[-3:]
BL, OUT, FRAMES = args
bpy.ops.wm.open_mainfile(filepath=BL)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.resolution_x = 540; sc.render.resolution_y = 960
sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'BOTH'
sh.cavity_ridge_factor = 1.0; sh.cavity_valley_factor = 1.0
sh.show_shadows = True; sh.shadow_intensity = 0.35; sh.show_specular_highlight = True
sh.background_type = 'VIEWPORT'; sh.background_color = (0.86, 0.87, 0.89)
sc.display.render_aa = '8'
col = {'Face': (0.78, 0.58, 0.48), 'Hand': (0.78, 0.58, 0.48), 'Torso': (0.78, 0.58, 0.48), 'Legs': (0.78, 0.58, 0.48),
       'Feet': (0.78, 0.58, 0.48), 'Hair': (0.12, 0.1, 0.09), 'Eyes': (0.9, 0.9, 0.9), 'Mouth': (0.85, 0.8, 0.75),
       'Shoes': (0.45, 0.46, 0.45), 'Shorts': (0.72, 0.6, 0.42), 'T-shirt': (0.93, 0.93, 0.93), 'T-shirt_Sleeves': (0.93, 0.93, 0.93)}
for m in bpy.data.materials:
    if m.name in col: m.diffuse_color = (*col[m.name], 1)
# ground + grid lines every 0.5 m
def mat(name, c):
    m = bpy.data.materials.new(name); m.diffuse_color = (*c, 1); return m
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, -4, 0)); g = bpy.context.active_object
g.data.materials.append(mat('ground', (0.74, 0.75, 0.77)))
lm = mat('grid', (0.45, 0.47, 0.5))
for i in range(-6, 7):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(i * 0.5, -4, 0.001)); o = bpy.context.active_object
    o.scale = (0.008, 30, 0.001); o.data.materials.append(lm)
for j in range(-14, 22):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -j * 0.5, 0.001)); o = bpy.context.active_object
    o.scale = (6, 0.008, 0.001); o.data.materials.append(lm)
# camera: 3/4 front for A-C, tracking 3/4 side for walk
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 42
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
hips = arm.pose.bones['mixamorig:Hips']
def place(f):
    sc.frame_set(f)
    hy = (arm.matrix_world @ hips.head).y if f >= 270 else 0.0
    if f < 270:
        pos = Vector((2.3, -3.6, 1.05)); tgt = Vector((0, 0, 0.88))
    else:
        pos = Vector((3.4, hy - 2.6, 1.05)); tgt = Vector((0, hy - 0.3, 0.85))
    cam.location = pos; cam.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler()
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
for f in range(sc.frame_start, sc.frame_end + 1): place(f)
sc.render.image_settings.file_format = 'PNG'
if FRAMES == 'all':
    sc.render.filepath = OUT + '/f_'
    bpy.ops.render.render(animation=True)
else:
    for f in [int(x) for x in FRAMES.split(',')]:
        sc.frame_set(f); sc.render.filepath = f'{OUT}/p_{f:04d}.png'; bpy.ops.render.render(write_still=True)
print('RENDER DONE')

# close-up of hands/hips. usage: hand_view.py BLEND ACTION OUTPREFIX FRAMES
import bpy, sys
from mathutils import Vector
BL, ACT, OUT, FR = sys.argv[-4:]
bpy.ops.wm.open_mainfile(filepath=BL); sc = bpy.context.scene; arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
arm.animation_data.action = bpy.data.actions[ACT]
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True
sh.background_type = 'VIEWPORT'; sh.background_color = (0.86, 0.87, 0.89); sc.render.resolution_x = sc.render.resolution_y = 360
for m in bpy.data.materials: m.diffuse_color = ((0.72, 0.6, 0.42, 1) if 'short' in m.name.lower() else (0.95, 0.95, 0.95, 1) if 'shirt' in m.name.lower() else (0.85, 0.45, 0.35, 1))
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 40
for f in FR.split(','):
    sc.frame_set(int(f)); h = arm.matrix_world @ arm.pose.bones['mixamorig:Hips'].head
    for side, off in (('front', Vector((0.35, -0.85, 0.0))), ('side', Vector((-0.9, -0.15, 0.0)))):
        t = Vector((h.x, h.y, 0.9)); cam.location = t + off; cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = f'{OUT}_{f}_{side}.png'; bpy.ops.render.render(write_still=True)

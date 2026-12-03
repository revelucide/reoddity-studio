# Render stage-2 feasibility poses on MC_01 v3 (Workbench). Reuses approved sweep_limits.py helpers. Nothing saved to masters.
import sys, math
src = open('/home/claude/work/stage1_approved/sweep_limits.py').read().split('M = {n:')[0]
sys.argv = sys.argv[:-1] + [sys.argv[-1]]; exec(compile(src, 'sweep_limits.py', 'exec'))
OUTD = OUT
POSES = {
 'shrug':      [('LeftShoulder','Y',-6),('RightShoulder','Y',6),('LeftArm','Y',-20),('RightArm','Y',20),('LeftForeArm','X',-85),('RightForeArm','X',-85),('LeftForeArm','TWIST',-30),('RightForeArm','TWIST',30)],
 'point_fwd':  [('RightArm','X',-80),('RightForeArm','X',-10),('RightForeArm','TWIST',20)],
 'hands_up':   [('LeftArm','Y',-55),('RightArm','Y',55),('LeftForeArm','X',-110),('RightForeArm','X',-110)],
 'arms_cross': [('LeftArm','X',-35),('RightArm','X',-35),('LeftArm','Z',-40),('RightArm','Z',40),('LeftForeArm','X',-115),('RightForeArm','X',-115)],
 'hand_face':  [('RightArm','X',-45),('RightArm','Z',35),('RightForeArm','X',-135),('RightForeArm','TWIST',40)],
 'hip_hands':  [('LeftArm','Y',-25),('RightArm','Y',25),('LeftForeArm','X',-70),('RightForeArm','X',-70),('LeftArm','Z',-20),('RightArm','Z',20)],
}
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x = 480; sc.render.resolution_y = 640
sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.background_type = 'VIEWPORT'; sh.background_color = (0.86, 0.87, 0.89)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
from mathutils import Vector
tgt = Vector((0, 0, 1.25)); cam.location = tgt + Vector((0.9, -2.0, 0.15)); cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
for name, ops in POSES.items():
    base()
    for b, ax, d in ops: rot(b, ax, d)
    bpy.context.view_layer.update(); sc.render.filepath = f'{OUTD}/{name}.png'; bpy.ops.render.render(write_still=True); print('POSE', name)

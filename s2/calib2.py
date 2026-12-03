import bpy, sys, math
sys.path.insert(0, '/home/claude/work/s2'); sys.path.insert(0, '/home/claude/work/stage1_approved')
from mathutils import Vector
import s2_rig
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath='/home/claude/work/MC01_v3/MC01_v3_Joe_rigged.glb')
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; R = s2_rig.Rig(arm)
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x = 400; sc.render.resolution_y = 400
sh = sc.display.shading; sh.light = 'STUDIO'; sh.show_cavity = True; sh.background_type = 'VIEWPORT'; sh.background_color = (0.86, 0.87, 0.89)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
t = Vector((-0.2, -0.35, 1.05)); cam.location = t + Vector((0.15, -0.9, 0.35)); cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
B = {('RightForeArm', 'bend'): 80, ('RightArm','side'):15}
P = {'sup-30': {('RightForeArm','sup'):-30}, 'sup0': {}, 'sup+30': {('RightForeArm','sup'):30}, 'ext-15': {('RightHand','ext'):-15}, 'ext+15': {('RightHand','ext'):15}, 'dev+20': {('RightHand','dev'):20}}
for n, d in P.items():
    R.pose_upper(dict(arms={**B, **d}, rot={})); bpy.context.view_layer.update()
    sc.render.filepath = f'/tmp/cal_{n}.png'; bpy.ops.render.render(write_still=True)

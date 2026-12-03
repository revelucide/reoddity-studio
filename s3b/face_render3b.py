# Render the actual MC_01 face (textured Workbench, consistent studio light) for shape-key states.
# usage: face_render.py CANDIDATE.blend OUTDIR SPEC.json   SPEC = [{"name":..., "keys":{key:value}}, ...] or {"timeline": [...frames...]}
import bpy, sys, json
from mathutils import Vector
BL, OUTD, SPEC = sys.argv[-3:]
spec = json.load(open(SPEC))
bpy.ops.wm.open_mainfile(filepath=BL); sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x, sc.render.resolution_y = 480, 600; sc.display.render_aa = '8'
sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_cavity = False; sh.show_specular_highlight = False
sh.background_type = 'VIEWPORT'; sh.background_color = (0.82, 0.83, 0.85)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 85
T = Vector((0.0, -0.09, 1.56))
VIEWS = {'rv_front': Vector((0.0, -0.66, 0.02)), 'rv_34': Vector((0.42, -0.50, 0.02)), 'rv_body': Vector((0.35, -2.2, 0.05)), 'mcu': Vector((0.0, -0.95, 0.03)), 'medium': Vector((0.0, -1.55, 0.05)), 'chin_low': Vector((0.25, -0.30, -0.16)), 'eyes_front': Vector((0.0, -0.32, 0.03)), 'eyes_34': Vector((0.2, -0.26, 0.03)), 'mouth_front': Vector((0.0, -0.32, -0.05)), 'mouth_34': Vector((0.2, -0.26, -0.05)), 'front': Vector((0.0, -0.62, 0.02)), 'threequarter': Vector((0.40, -0.47, 0.02)), 'side': Vector((0.62, -0.03, 0.02))}
OBJ = {o.name: o for o in bpy.data.objects if o.type == 'MESH' and o.data.shape_keys}
def set_keys(vals):
    for o in OBJ.values():
        for k in o.data.shape_keys.key_blocks[1:]: k.value = float(vals.get(k.name, 0.0))
frames = spec if isinstance(spec, list) else spec['timeline']
ARM = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
if ARM.animation_data is None: ARM.animation_data_create()
for t in ARM.animation_data.nla_tracks: t.mute = True
views = spec.get('views', list(VIEWS)) if isinstance(spec, dict) else list(VIEWS)
for i, fr in enumerate(frames):
    if fr.get('body'):
        ARM.animation_data.action = bpy.data.actions[fr['body'][0]]; sc.frame_set(fr['body'][1])
    elif ARM.animation_data.action is not None:
        ARM.animation_data.action = None
        for pb in ARM.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    set_keys(fr['keys']); bpy.context.view_layer.update()
    for v in fr.get('views', views):
        sc.render.resolution_x, sc.render.resolution_y = (540, 960) if v in ('medium', 'mcu') else (540, 700) if v in ('rv_front', 'rv_34', 'rv_body') else (480, 600)
        t = (Vector((0.0, -0.02, 1.22)) if v == 'rv_body' else Vector((0.0, -0.05, 1.42)) if v == 'medium' else Vector((0.0, -0.07, 1.50)) if v == 'mcu' else None) or T + (Vector((0, -0.02, 0.02)) if v.startswith('eyes') else Vector((0, -0.03, -0.045)) if v.startswith(('mouth', 'chin')) else Vector((0, 0, 0)))
        cam.location = t + VIEWS[v]; cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = f"{OUTD}/{fr.get('name', f'{i:04d}')}_{v}.png"; bpy.ops.render.render(write_still=True)
print('FACE RENDER DONE', len(frames))

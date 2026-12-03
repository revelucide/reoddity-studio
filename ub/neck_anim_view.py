import bpy, sys, json
from mathutils import Vector
BL, ACT, OUT, ITEMS = sys.argv[-4:]
bpy.ops.wm.open_mainfile(filepath=BL); sc=bpy.context.scene; a=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; a.animation_data.action=bpy.data.actions[ACT]
sc.render.engine='BLENDER_WORKBENCH'; sc.render.resolution_x=340; sc.render.resolution_y=340
sh=sc.display.shading; sh.light='STUDIO'; sh.color_type='MATERIAL'; sh.show_cavity=True; sh.background_type='VIEWPORT'; sh.background_color=(0.16,0.17,0.19)
for m in bpy.data.materials:
    if m.name in ('Face','Hand','Torso'): m.diffuse_color=(0.78,0.58,0.48,1)
    if m.name.startswith('T-shirt'): m.diffuse_color=(0.95,0.95,0.95,1)
    if m.name=='Hair': m.diffuse_color=(0.12,0.1,0.09,1)
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.lens=60
from PIL import Image, ImageDraw
items=[x.split('@') for x in ITEMS.split(';')]; S=Image.new('RGB',(340*len(items),364),(24,25,28)); d=ImageDraw.Draw(S)
for i,(lab,f,side) in enumerate(items):
    sc.frame_set(int(f)); n=a.matrix_world@a.pose.bones['mixamorig:Neck'].head; t=n+Vector((0,0,0.06))
    off={'L':Vector((0.55,-0.35,0.05)),'R':Vector((-0.55,-0.35,0.05)),'F':Vector((0.15,-0.65,0.05))}[side]
    cam.location=t+off; cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    p=f'{OUT}_{i}.png'; sc.render.filepath=p; bpy.ops.render.render(write_still=True); S.paste(Image.open(p),(340*i,24)); d.text((340*i+6,5),lab,fill=(230,230,230))
S.save(OUT+'_sheet.png')

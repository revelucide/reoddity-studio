import bpy, sys
from mathutils import Vector
BL, OUT = sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=BL)
sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'; sc.render.resolution_x=500; sc.render.resolution_y=500
sh=sc.display.shading; sh.light='STUDIO'; sh.color_type='MATERIAL'; sh.show_cavity=True
col={'Hand':(0.78,0.58,0.48),'Torso':(0.55,0.75,0.9),'Shorts':(0.72,0.6,0.42),'T-shirt':(0.93,0.93,0.93),'T-shirt_Sleeves':(0.93,0.93,0.93),'Legs':(0.78,0.58,0.48)}
for m in bpy.data.materials:
    if m.name in col: m.diffuse_color=(*col[m.name],1)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.lens=55
from PIL import Image; ims=[]
for f,off in ((290,Vector((-0.75,-0.55,0.05))),(300,Vector((-0.75,-0.55,0.05))),(310,Vector((-0.75,-0.55,0.05))),(320,Vector((-0.75,-0.55,0.05)))):
    sc.frame_set(f); t=arm.matrix_world@arm.pose.bones['mixamorig:Hips'].head
    hq=arm.matrix_world.to_3x3()@arm.pose.bones['mixamorig:Hips'].matrix.to_3x3()@arm.data.bones['mixamorig:Hips'].matrix_local.to_3x3().inverted()
    cam.location=t+hq@off; cam.rotation_euler=(t+Vector((0,0,0.05))-cam.location).to_track_quat('-Z','Y').to_euler()
    p=f'{OUT}_{f}_{len(ims)}.png'; sc.render.filepath=p; bpy.ops.render.render(write_still=True); ims.append(p)
S=Image.new('RGB',(500*len(ims),500))
for i,p in enumerate(ims): S.paste(Image.open(p),(500*i,0))
S.resize((360*len(ims),360)).save(OUT+'_sheet.png')

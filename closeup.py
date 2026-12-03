import bpy, sys
from mathutils import Vector
BL, OUT, FR = sys.argv[-3:]
bpy.ops.wm.open_mainfile(filepath=BL)
sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'; sc.render.resolution_x=600; sc.render.resolution_y=600
sh=sc.display.shading; sh.light='STUDIO'; sh.color_type='TEXTURE'; sh.show_cavity=True
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.lens=60
# shirt shows normal map in TEXTURE mode; give it a flat color instead
for m in bpy.data.materials:
    if m.name.startswith('T-shirt'):
        for n in list(m.node_tree.nodes):
            if n.type=='TEX_IMAGE': m.node_tree.nodes.remove(n)
from PIL import Image
ims=[]
for f in [int(x) for x in FR.split(',')]:
    sc.frame_set(f)
    sh_=arm.matrix_world@arm.pose.bones['mixamorig:LeftArm'].head
    for side,off in (('front',Vector((0.25,-0.75,0.0))),('back',Vector((0.45,0.55,0.0)))):
        cam.location=sh_+off; d=(sh_+Vector((0.04,0,-0.08)))-cam.location; cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
        p=f'{OUT}_{f}_{side}.png'; sc.render.filepath=p; bpy.ops.render.render(write_still=True); ims.append(p)
S=Image.new('RGB',(600*len(ims),600))
for i,p in enumerate(ims): S.paste(Image.open(p),(600*i,0))
S.resize((300*len(ims),300)).save(OUT+'_sheet.png')

import bpy, sys
from mathutils import Vector
BL, OUT = sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=BL)
sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'; sc.render.resolution_x=600; sc.render.resolution_y=600
sh=sc.display.shading; sh.light='STUDIO'; sh.color_type='TEXTURE'; sh.show_cavity=True
for m in bpy.data.materials:
    if m.name.startswith('T-shirt'):
        for n in list(m.node_tree.nodes):
            if n.type=='TEX_IMAGE': m.node_tree.nodes.remove(n)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.lens=45
from PIL import Image; ims=[]
shots=[(112,'mixamorig:Spine2',Vector((0.9,-1.1,0.1))),(112,'mixamorig:Spine2',Vector((1.3,0.2,-0.1))),
       (197,'mixamorig:LeftUpLeg',Vector((0.9,-1.2,0.1))),(250,'mixamorig:Hips',Vector((1.2,-1.3,0.2))),
       (158,'mixamorig:LeftArm',Vector((0.6,-1.0,0.1)))]
for f,b,off in shots:
    sc.frame_set(f); t=arm.matrix_world@arm.pose.bones[b].head
    cam.location=t+off; cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    p=f'{OUT}_{f}_{len(ims)}.png'; sc.render.filepath=p; bpy.ops.render.render(write_still=True); ims.append(p)
S=Image.new('RGB',(600*len(ims),600))
for i,p in enumerate(ims): S.paste(Image.open(p),(600*i,0))
S.resize((360*len(ims),360)).save(OUT+'_sheet.png')

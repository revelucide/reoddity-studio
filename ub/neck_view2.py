import bpy, sys, math
from mathutils import Matrix, Vector
GLB, OUT = sys.argv[-2:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=GLB)
for o in list(bpy.data.objects):
    if o.type=='MESH' and o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
sc=bpy.context.scene; arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; PB=arm.pose.bones; MW=arm.matrix_world; P='mixamorig:'
sc.render.engine='BLENDER_WORKBENCH'; sc.render.resolution_x=360; sc.render.resolution_y=360
sh=sc.display.shading; sh.light='STUDIO'; sh.color_type='MATERIAL'; sh.show_cavity=True; sh.background_type='VIEWPORT'; sh.background_color=(0.16,0.17,0.19)
for m in bpy.data.materials:
    if m.name in ('Face','Hand','Torso'): m.diffuse_color=(0.78,0.58,0.48,1)
    if m.name.startswith('T-shirt'): m.diffuse_color=(0.95,0.95,0.95,1)
    if m.name=='Hair': m.diffuse_color=(0.12,0.1,0.09,1)
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.lens=70
def pose(bone,ax,d):
    for pb in PB: pb.rotation_quaternion=(1,0,0,0); pb.location=(0,0,0)
    bpy.context.view_layer.update()
    if d:
        pb=PB[P+bone]; h=MW@pb.head; R=Matrix.Translation(h)@Matrix.Rotation(math.radians(d),4,ax)@Matrix.Translation(-h); pb.matrix=MW.inverted()@R@MW@pb.matrix
    bpy.context.view_layer.update()
from PIL import Image, ImageDraw
shots=[('rest',None,'Z',0),('Neck look up 15','Neck','X',-15),('Spine2 flex 10','Spine2','X',10),('L shoulder lift 10','LeftShoulder','Y',-10),('Head down 25','Head','X',25)]
S=Image.new('RGB',(360*len(shots),384),(24,25,28)); d=ImageDraw.Draw(S)
for i,(lbl,b,ax,deg) in enumerate(shots):
    pose(b or 'Head',ax,deg); t=Vector((0.03,-0.0,1.44)); cam.location=t+Vector((0.42,-0.42,0.08)); cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    p=f'{OUT}_{i}.png'; sc.render.filepath=p; bpy.ops.render.render(write_still=True); S.paste(Image.open(p),(i*360,24)); d.text((i*360+8,6),lbl,fill=(235,235,235))
S.save(OUT+'_sheet.png')

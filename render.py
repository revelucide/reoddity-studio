# render front / 3-4 / side / face close-up contact sheet
import bpy, sys, math
from mathutils import Vector
BL, OUT = sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=BL)
sc=bpy.context.scene
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=24; sc.cycles.use_denoising=True
sc.render.resolution_x=540; sc.render.resolution_y=960
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.35,0.35,0.38,1); w.node_tree.nodes['Background'].inputs[1].default_value=0.6
def light(name,loc,energy,size=2):
    ld=bpy.data.lights.new(name,'AREA'); ld.energy=energy; ld.size=size
    o=bpy.data.objects.new(name,ld); sc.collection.objects.link(o); o.location=loc
    d=Vector((0,0,1.1))-Vector(loc); o.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
light('key',(2,-3,2.5),400); light('fill',(-3,-2,1.5),150); light('rim',(0,3,2.5),250)
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam
import os
shots=[('front',0,0.9,4.2,50),('34',35,0.9,4.2,50),('side',90,0.9,4.2,50),('face',15,1.55,0.9,50)]
if len(sys.argv)>3 and False: pass
paths=[]
for nm,ang,tz,dist,lens in shots:
    a=math.radians(ang); cam.location=(dist*math.sin(a),-dist*math.cos(a),tz+ (0.1 if nm!='face' else 0.03))
    cam.data.lens=lens; d=Vector((0,0,tz))-cam.location; cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    p=f"{OUT}_{nm}.png"; sc.render.filepath=p; bpy.ops.render.render(write_still=True); paths.append(p)
from PIL import Image
ims=[Image.open(p) for p in paths]; S=Image.new('RGB',(540*4,960))
for i,im in enumerate(ims): S.paste(im,(540*i,0))
S.save(OUT+'_sheet.png')

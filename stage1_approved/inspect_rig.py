# Rig inspection: hierarchy, rest positions, local axes in world (character faces -Y), roll, lengths, locks, constraints.
import bpy, json, math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='/home/claude/work/MC01_v3/MC01_v3_Joe_rigged.blend')
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; MW=arm.matrix_world
names=['Hips','Spine','Spine1','Spine2','Neck','Head','LeftShoulder','RightShoulder','LeftArm','RightArm','LeftForeArm','LeftHand']
def lab(v):
    ax={'+X(char L)':Vector((1,0,0)),'-X(char R)':Vector((-1,0,0)),'+Y(back)':Vector((0,1,0)),'-Y(fwd)':Vector((0,-1,0)),'+Z(up)':Vector((0,0,1)),'-Z(down)':Vector((0,0,-1))}
    best=max(ax,key=lambda k:v.dot(ax[k])); return f"{best} ({v.dot(ax[best]):.2f})"
out={}
for n in names:
    b=arm.data.bones['mixamorig:'+n]; M=(MW@b.matrix_local); R=M.to_3x3()
    pb=arm.pose.bones['mixamorig:'+n]
    out[n]=dict(parent=b.parent.name.replace('mixamorig:','') if b.parent else None, head=[round(x,3) for x in M.translation], length=round(b.length,3),
               x_axis=lab(R.col[0]), y_axis=lab(R.col[1]), z_axis=lab(R.col[2]), rot_mode=pb.rotation_mode,
               locks=[pb.lock_rotation[:], pb.lock_location[:]], constraints=[c.type for c in pb.constraints], connect=b.use_connect)
for n,d in out.items(): print(f"{n:13s} parent {str(d['parent']):12s} head {d['head']} len {d['length']}  X {d['x_axis']:22s} Y {d['y_axis']:22s} Z {d['z_axis']:22s} mode {d['rot_mode']} cons {d['constraints']}")
print('bones total',len(arm.data.bones),'| meshes',[(o.name,len(o.data.vertices)) for o in bpy.data.objects if o.type=='MESH'])
json.dump(out,open('/home/claude/work/ub/rig_axes.json','w'),indent=1)

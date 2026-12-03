import bpy, sys
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
def W(n): o=bpy.data.objects[n]; return [o.matrix_world@v.co for v in o.data.vertices]
arms=W('Arms'); legs=W('Legs'); face=W('Face'); torso=W('TShirt')
print("ARM centerline (left side x>0):")
for x in [0.12,0.16,0.2,0.24,0.28,0.32,0.36,0.40,0.44,0.48]:
    s=[v for v in arms if abs(v.x-x)<0.01]
    if s: c=sum(s,Vector())/len(s); print(f" x={x:.2f} n={len(s)} y={c.y:.3f} z={c.z:.3f} zr=({min(v.z for v in s):.3f},{max(v.z for v in s):.3f})")
print("LEG centerline left x>0:")
for z in [0.06,0.1,0.15,0.3,0.4,0.45,0.5,0.55,0.6,0.65]:
    s=[v for v in legs if abs(v.z-z)<0.01 and v.x>0.0]
    if s: c=sum(s,Vector())/len(s); print(f" z={z:.2f} x={c.x:.3f} y={c.y:.3f} w={max(v.x for v in s)-min(v.x for v in s):.3f}")
print("NECK/face:")
for z in [1.36,1.40,1.45,1.5,1.55]:
    s=[v for v in face if abs(v.z-z)<0.01]
    if s: c=sum(s,Vector())/len(s); print(f" z={z:.2f} y={c.y:.3f} w={max(v.x for v in s)-min(v.x for v in s):.3f}")
print("arm verts min x near body", min(abs(v.x) for v in arms))
for z in [1.0,1.2,1.3,1.4,1.45]:
    s=[v for v in arms if abs(v.z-z)<0.01 and abs(v.x)<0.2]
    if s: print(" armsmesh at z",z,"xr",min(v.x for v in s),max(v.x for v in s),"yr",min(v.y for v in s),max(v.y for v in s))

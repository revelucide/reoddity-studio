import bpy, sys
def load(p):
    bpy.ops.wm.open_mainfile(filepath=p); out={}
    for n in ('Legs','Shorts'):
        o=bpy.data.objects[n]; nm={g.index:g.name for g in o.vertex_groups}
        out[n]=[{nm[g.group]:round(g.weight,3) for g in v.groups} for v in o.data.vertices]
    return out
a=load(sys.argv[-2]); b=load(sys.argv[-1])
for n in a: print(n,'changed verts',sum(1 for x,y in zip(a[n],b[n]) if x!=y),'/',len(a[n]))

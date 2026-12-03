import bpy,sys
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
for o in bpy.data.objects:
    if o.type=='MESH':
        w=sum(1 for v in o.data.vertices if v.groups)
        print(o.name,len(o.data.vertices),"weighted",w,"groups",len(o.vertex_groups),[m.type for m in o.modifiers],o.parent.name if o.parent else None, o.parent_type)

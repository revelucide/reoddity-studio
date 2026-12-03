import bpy, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=sys.argv[1])
tot=0
for o in bpy.data.objects:
    if o.type=='MESH':
        m=o.data; tris=sum(len(p.vertices)-2 for p in m.polygons); tot+=tris
        print(f"MESH {o.name:30s} v={len(m.vertices):7d} tris={tris:7d} mats={[s.material.name if s.material else None for s in o.material_slots]} mods={[md.type for md in o.modifiers]} vg={len(o.vertex_groups)} sk={len(m.shape_keys.key_blocks) if m.shape_keys else 0} uv={len(m.uv_layers)} parent={o.parent.name if o.parent else None}")
    else:
        print(o.type,o.name, len(o.data.bones) if o.type=='ARMATURE' else '')
print("total tris",tot)
for a in bpy.data.actions: print("ACTION",a.name,a.frame_range[:])
for mat in bpy.data.materials:
    imgs=[n.image.name for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image] if mat.use_nodes else []
    print("MAT",mat.name,imgs)
for i in bpy.data.images: print("IMG",i.name,i.size[:],i.filepath)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE']
if arm: print([b.name for b in arm[0].data.bones][:80])
print("dims",[ (o.name,tuple(round(x,3) for x in o.dimensions)) for o in bpy.data.objects if o.type in('MESH','ARMATURE')][:5])

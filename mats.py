import bpy, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=sys.argv[1])
for m in bpy.data.materials:
    print("==",m.name, m.blend_method if hasattr(m,'blend_method') else '')
    for n in m.node_tree.nodes:
        extra=''
        if n.type=='TEX_IMAGE': extra=f"img={n.image.name if n.image else None} cs={n.image.colorspace_settings.name if n.image else ''}"
        if n.type=='BSDF_PRINCIPLED':
            extra=f"base={tuple(round(x,2) for x in n.inputs['Base Color'].default_value)} rough={n.inputs['Roughness'].default_value:.2f} metal={n.inputs['Metallic'].default_value:.2f} alpha={n.inputs['Alpha'].default_value}"
        print("  ",n.type,n.name,extra)
    for l in m.node_tree.links: print("   L",l.from_node.name,l.from_socket.name,"->",l.to_node.name,l.to_socket.name)

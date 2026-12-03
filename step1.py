# Import, relink textures, clean materials (look-preserving), save blend
import bpy, sys, os
SRC, TEX, OUT = sys.argv[-3:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=SRC)
# drop C4D camera
for o in list(bpy.data.objects):
    if o.type=='CAMERA': bpy.data.objects.remove(o)
# relink + dedupe images
canon={}
for img in list(bpy.data.images):
    base=os.path.basename(img.filepath).replace('.tga','.png')
    key=base
    if key in canon:
        img.user_remap(canon[key]); bpy.data.images.remove(img); continue
    img.filepath=os.path.join(TEX,base); img.reload(); img.name=base; canon[key]=img
for m in bpy.data.materials:
    nt=m.node_tree; N=nt.nodes; L=nt.links
    bsdf=N['Principled BSDF']
    # remove the fake alpha inputs (all textures are opaque except hair)
    for l in list(L):
        if l.to_socket==bsdf.inputs['Alpha'] and m.name!='Hair': L.remove(l)
    # remove orphan nodes (dup texture, normal-map node with no input)
    for n in list(N):
        if n.type=='TEX_IMAGE' and not n.outputs['Color'].links and not n.outputs['Alpha'].links: N.remove(n)
    nm=N.get('Normal Map')
    if nm and not nm.inputs['Color'].links: N.remove(nm)
    for n in list(N):
        if n.type=='MAPPING' and not n.outputs[0].links: N.remove(n)
    for n in N:
        if n.type=='TEX_IMAGE' and n.outputs['Color'].links and n.outputs['Color'].links[0].to_node.type=='NORMAL_MAP':
            n.image.colorspace_settings.name='Non-Color'
    if m.name=='Hair':
        m.surface_render_method='DITHERED' if hasattr(m,'surface_render_method') else None
        m.use_backface_culling=False
    else:
        m.surface_render_method='DITHERED'  # opaque in EEVEE Next ('DITHERED' = opaque path)
        if hasattr(m,'blend_method'): m.blend_method='OPAQUE'
bpy.ops.wm.save_as_mainfile(filepath=OUT)

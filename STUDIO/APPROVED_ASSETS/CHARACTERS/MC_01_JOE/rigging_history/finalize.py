import bpy, sys, os
IN, OUTDIR, TEXDIR = sys.argv[-3:]
bpy.ops.wm.open_mainfile(filepath=IN)
skin={'Face':0.48,'Hand':0.55,'Torso':0.55,'Legs':0.55,'Feet':0.55}
for m in bpy.data.materials:
    b=m.node_tree.nodes['Principled BSDF']
    if m.name in skin:
        b.inputs['Roughness'].default_value=skin[m.name]
        b.inputs['Specular IOR Level'].default_value=0.35
        b.inputs['Subsurface Weight'].default_value=0.06
        b.inputs['Subsurface Radius'].default_value=(1.0,0.35,0.2)
        b.inputs['Subsurface Scale'].default_value=0.01
    if m.name=='Hair':
        b.inputs['Roughness'].default_value=0.55; b.inputs['Specular IOR Level'].default_value=0.3
    if m.name=='Mouth': b.inputs['Roughness'].default_value=0.4
    if m.name=='Eyes': b.inputs['Roughness'].default_value=0.08
    if m.name=='Shorts': b.inputs['Roughness'].default_value=0.75
    if m.name=='Shoes': b.inputs['Roughness'].default_value=0.7
    if m.name.startswith('T-shirt'): b.inputs['Roughness'].default_value=0.8
    m.use_backface_culling = False
# cleanup
bpy.data.materials['T-shirt.001'].name='T-shirt_Sleeves'
for o in bpy.data.objects:
    if o.type=='MESH': o.data.name=o.name
bpy.data.objects['JoeRig'].name='Joe_Rig'
for img in bpy.data.images:
    if img.packed_file: img.unpack(method='REMOVE')  # use external copies
    img.filepath=bpy.path.relpath(os.path.join(TEXDIR,img.name)) if False else os.path.join(TEXDIR,img.name); img.reload()
bpy.ops.outliner.orphans_purge(do_recursive=True) if False else None
for blk in (bpy.data.images,bpy.data.meshes,bpy.data.materials):
    for d in list(blk):
        if d.users==0: blk.remove(d)
sc=bpy.context.scene; sc.render.fps=30
# blend with relative paths
os.makedirs(OUTDIR,exist_ok=True)
for img in bpy.data.images: img.filepath='//textures/'+img.name
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUTDIR,'Joe_rigged.blend'),relative_remap=False)
for img in bpy.data.images: img.filepath=os.path.join(OUTDIR,'textures',img.name); img.reload()
bpy.ops.export_scene.fbx(filepath=os.path.join(OUTDIR,'Joe_rigged.fbx'),use_selection=False,object_types={'ARMATURE','MESH'},
    add_leaf_bones=False,path_mode='COPY',embed_textures=True,bake_anim=False,armature_nodetype='NULL',primary_bone_axis='Y',secondary_bone_axis='X')
bpy.ops.export_scene.gltf(filepath=os.path.join(OUTDIR,'Joe_rigged.glb'),export_format='GLB',export_image_format='WEBP',
    export_image_quality=90, export_animations=False, export_skins=True, export_yup=True)
print("EXPORTED")

import bpy, sys, bmesh
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=sys.argv[1])
for o in bpy.data.objects:
    print(o.name,o.type,tuple(round(x,3) for x in o.location),tuple(round(x,3) for x in o.rotation_euler),tuple(round(x,3) for x in o.scale))
for o in bpy.data.objects:
    if o.type!='MESH': continue
    bm=bmesh.new(); bm.from_mesh(o.data)
    ws=[o.matrix_world@v.co for v in bm.verts]
    mn=Vector((min(v.x for v in ws),min(v.y for v in ws),min(v.z for v in ws)));mx=Vector((max(v.x for v in ws),max(v.y for v in ws),max(v.z for v in ws)))
    loose=sum(1 for v in bm.verts if not v.link_edges)
    nonman=sum(1 for e in bm.edges if not e.is_manifold)
    import collections
    # doubles
    d=bmesh.ops.find_doubles(bm,verts=bm.verts,dist=1e-5)['targetmap']
    smooth=sum(1 for f in bm.faces if f.smooth)
    ngons=sum(1 for f in bm.faces if len(f.verts)>4)
    print(f"{o.name:8s} min={tuple(round(x,3) for x in mn)} max={tuple(round(x,3) for x in mx)} loose={loose} nonmanifold_e={nonman} doubles={len(d)} smooth={smooth}/{len(bm.faces)} ngons={ngons} customnormals={o.data.has_custom_normals}")

"""light a built room with the studio's locked lighting code, then write the package files: scene, room JSON, asset registry, style profile"""
from envkit import *
import envkit as kit, sys, copy, re
def finish(P,WARM,OUT):
    """P: name, pkg, pre, coll, room, height, walkable, camera_space, marks, cameras, lighting (name, profile), haze, dz, seats"""
    sys.path[:0]=[f'{WARM}/code']; import stage5_1_lighting_profiles as LP
    for d in('scenes','env','registry','style'): os.makedirs(f'{OUT}/{d}',exist_ok=True)
    G=merge(P.get('dz',0.)); base=json.load(open(f'{WARM}/style/environment_style_profile.json')); st=copy.deepcopy(base)
    st['name']=f'Warm Studio / {P["name"]}'; st['_derived_from']=dict(file='releases/ENV_WARM_STUDIO_v1.0/style/environment_style_profile.json',sha256=__import__('hashlib').sha256(open(f'{WARM}/style/environment_style_profile.json','rb').read()).hexdigest()); st['_note']='Warm Studio palette, look and painterly filter; lighting profile added for this room.'
    st['lighting_profiles'][P['lighting'][0]]=P['lighting'][1]; st['atmosphere']['depth_haze'].update(P.get('haze',{})); st['environments']={P['key']:dict(lighting=P['lighting'][0],**({'exterior_light':None}))}
    json.dump(st,open(f'{OUT}/style/{P["key"]}_style_profile.json','w'),indent=1)
    assets,props,obst={},[],[]
    for g in G:
        if not hasattr(g,'obj'): continue
        lo,hi=[[round(float(v),3) for v in q] for q in(g.lo,g.hi)]; f=g.foot or [[lo[0],lo[1]],[hi[0],lo[1]],[hi[0],hi[1]],[lo[0],hi[1]]]; polys=f if isinstance(f[0][0],(list,tuple)) else [f]
        assets[g.id]=dict(type=g.type,version='1.0.0',approval_status='candidate',object=g.name,params=dict(width=round(hi[0]-lo[0],3),depth=round(hi[1]-lo[1],3),height=round(hi[2]-lo[2],3)),collision=dict(footprint=polys,height=hi[2],mounted=g.mounted),anchors=g.anchors,triangles=g.tris)
        if g.type=='shell' or g.type=='exterior': 
            for i,q in enumerate(polys):
                if g.solid: obst.append(dict(id=f'{g.id}_{i}' if len(polys)>1 else g.id,poly=q))
            continue
        for i,q in enumerate(polys):
            cx=sum(a[0] for a in q)/len(q); cy=sum(a[1] for a in q)/len(q); pid=g.id if len(polys)==1 else f'{g.id}_{i}'
            props.append(dict(id=pid,asset=g.id,asset_version='1.0.0',approval_status='candidate',pos=[round(cx,3),round(cy,3),lo[2] if g.mounted!='floor' else 0.0],rot_deg=0.0,footprint_world=q,height=hi[2],mounted=g.mounted,anchors=dict({'look_at':[round(cx,3),round(cy,3),round((lo[2]+hi[2])/2,3)]},**(g.anchors if len(polys)==1 else {})),on=None))
            if g.solid and g.mounted=='floor': obst.append(dict(id=pid,poly=q))
    json.dump(dict(schema='env_package_assets/1',package=P['pkg'],assets=assets),open(f'{OUT}/registry/assets.json','w'),indent=1)
    E=dict(name=P['key'],builder='envkit 1.0.0',room=dict(bounds=P['room'],height=P['height']),walkable=P['walkable'],camera_space=P['camera_space'],obstacles=obst,props=props,marks=P['marks'],lighting=P['lighting'][0],cameras=P['cameras'],viewpoints=P['viewpoints'],cast_spots=P.get('cast_spots',[]))
    json.dump(E,open(f'{OUT}/env/ENV_{P["key"]}.json','w'),indent=1)
    sc=bpy.context.scene; sc.name=P['key']; sc.render.fps=30; sc.render.fps_base=1.; x=P['room']
    LP.apply(sc,copy.deepcopy(st),P['lighting'][0],tuple(x),list(kit.C.all_objects),painterly=True,char_names=())
    for col in(bpy.data.objects,bpy.data.lights,bpy.data.worlds,bpy.data.node_groups):
        for i in col:
            if i.name.startswith('S51_') and (col is not bpy.data.objects or i.type=='LIGHT'): i.name=P['pre']+i.name[4:]
    c=P['cameras']['wide']; d=bpy.data.cameras.new(P['pre']+'preview_cam'); d.sensor_fit='VERTICAL'; d.sensor_height=36; d.clip_start=.05; d.clip_end=600; o=bpy.data.objects.new(P['pre']+'preview_cam',d); sc.collection.objects.link(o); sc.camera=o; o.location=c['loc']; o.rotation_euler=(Vector(c['target'])-Vector(c['loc'])).to_track_quat('-Z','Y').to_euler(); d.lens=c['lens']
    bpy.data.orphans_purge(do_recursive=True)
    for im in bpy.data.images:
        if im.filepath: im.filepath='//../textures/'+os.path.basename(im.filepath)
    p=f'{OUT}/scenes/{P["key"].upper()}.blend'; bpy.ops.wm.save_as_mainfile(filepath=p,relative_remap=False,compress=True)
    print('BUILT',P['key'],len(kit.C.all_objects),'objects',sum(a['triangles'] for a in assets.values()),'tris',len(props),'props',len(obst),'obstacles',sum(o.type=='LIGHT' for o in kit.C.all_objects),'practicals',os.path.getsize(p)//1024,'KB')

"""Reoddity set-building kit: materials, shapes and props for the street, train and store environments (Blender 5.3, EEVEE)."""
import bpy,bmesh,math,random,os,json
import numpy as np
from mathutils import Vector,Matrix,Quaternion,Euler
P=dict(cream="#E2D3BE",cream_d="#D6C6AF",teal="#5E8C86",teal_d="#3F6762",sage="#8FA68E",terra="#C8643B",terra_s="#D98B63",mustard="#E9B949",red="#B3261E",char="#30353A",graph="#454B52",steel="#B6BCC2",rubber="#26292D",slate="#463F39",oak="#B98A5E",oak_d="#7E5A3C",leaf="#6E9F6B",leaf_d="#4C7A52",ink="#1E2226",sky="#CFDDE6",ceil="#F1EADF",white="#F4F1EA",blue="#4F7CA3",navy="#2B3A55",plum="#6B3B4E",pink="#D9A09A")
def lin(h):
    h=P.get(h,h).lstrip('#'); c=[int(h[i:i+2],16)/255 for i in(0,2,4)]; return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in c)
C=None; _m={}; _me={}; PRE='XX_'; GROUPS=[]
def reset(pre,name):
    global C,PRE; PRE=pre; GROUPS.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True); _m.clear(); _me.clear(); C=bpy.data.collections.new(name); bpy.context.scene.collection.children.link(C)
def M(c,rough=.7,metal=0.,emit=0.,var=.05,scale=3.,bump=0.,glass=False,spec=.35,coat=0.,glow=0.):
    k=(c,rough,metal,emit,var,scale,bump,glass,coat,glow)
    if k in _m: return _m[k]
    m=bpy.data.materials.new(f'{PRE}{c.lstrip(chr(35))}_{len(_m)}'); m.use_nodes=True; nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); col=lin(c); I=b.inputs
    I['Roughness'].default_value=rough; I['Metallic'].default_value=metal; I['Specular IOR Level'].default_value=spec; I['Coat Weight'].default_value=coat
    if glass:   # thin architectural glass: mostly see-through, a little reflection, casts no shadow
        o=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'); t=nt.nodes.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value=(*[.6+.4*x for x in col],1); g=nt.nodes.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.03; f=nt.nodes.new('ShaderNodeFresnel'); f.inputs[0].default_value=1.09; x=nt.nodes.new('ShaderNodeMixShader'); ge=nt.nodes.new('ShaderNodeNewGeometry'); sb=nt.nodes.new('ShaderNodeMath'); sb.operation='SUBTRACT'; sb.inputs[0].default_value=1; nt.links.new(ge.outputs['Backfacing'],sb.inputs[1]); mu=nt.nodes.new('ShaderNodeMath'); mu.operation='MULTIPLY'; nt.links.new(f.outputs[0],mu.inputs[0]); nt.links.new(sb.outputs[0],mu.inputs[1]); nt.links.new(mu.outputs[0],x.inputs[0]); nt.links.new(t.outputs[0],x.inputs[1]); nt.links.new(g.outputs[0],x.inputs[2]); nt.links.new(x.outputs[0],o.inputs[0]); m.surface_render_method='BLENDED'; m.use_transparency_overlap=False; _m[k]=m; return m
    if glow: I['Emission Color'].default_value=(*col,1); I['Emission Strength'].default_value=glow   # stands in for bounced light, as on the Warm Studio ceiling
    if emit: I['Emission Color'].default_value=(*col,1); I['Emission Strength'].default_value=emit; I['Base Color'].default_value=(*col,1)
    elif var:
        tc=nt.nodes.new('ShaderNodeTexCoord'); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=5; nt.links.new(tc.outputs['Object'],n.inputs['Vector'])
        r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.3; r.color_ramp.elements[1].position=.7; r.color_ramp.elements[0].color=(*[x*(1-var*2.2) for x in col],1); r.color_ramp.elements[1].color=(*[min(1,x*(1+var*1.6)) for x in col],1); nt.links.new(n.outputs[0],r.inputs[0]); nt.links.new(r.outputs[0],I['Base Color'])
        if bump: bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.01; n2=nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=scale*30; nt.links.new(tc.outputs['Object'],n2.inputs['Vector']); nt.links.new(n2.outputs[0],bp.inputs['Height']); nt.links.new(bp.outputs[0],I['Normal'])
    else: I['Base Color'].default_value=(*col,1)
    _m[k]=m; return m
def Tiles(c1,c2,grout,size=.4,ratio=1.,rough=.35,g=.008,checker=False,offset=0.,rot=0.,plane='xy'):
    k=('tile',c1,c2,grout,size,ratio,rough,g,checker,offset,rot,plane)
    if k in _m: return _m[k]
    m=bpy.data.materials.new(f'{PRE}tile_{len(_m)}'); m.use_nodes=True; nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); L=nt.links.new
    ge=nt.nodes.new('ShaderNodeNewGeometry'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value={'xy':(0,0,rot),'xz':(math.radians(-90),0,0),'yz':(math.radians(-90),math.radians(0),math.radians(-90))}[plane]; L(ge.outputs['Position'],mp.inputs[0])
    if plane=='yz':
        s=nt.nodes.new('ShaderNodeSeparateXYZ'); cb=nt.nodes.new('ShaderNodeCombineXYZ'); L(ge.outputs['Position'],s.inputs[0]); L(s.outputs[1],cb.inputs[0]); L(s.outputs[2],cb.inputs[1]); src=cb.outputs[0]
    elif plane=='xz':
        s=nt.nodes.new('ShaderNodeSeparateXYZ'); cb=nt.nodes.new('ShaderNodeCombineXYZ'); L(ge.outputs['Position'],s.inputs[0]); L(s.outputs[0],cb.inputs[0]); L(s.outputs[2],cb.inputs[1]); src=cb.outputs[0]
    else: src=mp.outputs[0]
    br=nt.nodes.new('ShaderNodeTexBrick'); br.offset=offset; br.squash=1; I=br.inputs; I['Scale'].default_value=1; I['Mortar Size'].default_value=g/2; I['Brick Width'].default_value=size*ratio; I['Row Height'].default_value=size; I['Color1'].default_value=(*lin(c1),1); I['Color2'].default_value=(*lin(c2),1); I['Mortar'].default_value=(*lin(grout),1); I['Mortar Smooth'].default_value=.1; I['Bias'].default_value=0; L(src,I['Vector'])
    if checker:
        ck=nt.nodes.new('ShaderNodeTexChecker'); ck.inputs['Scale'].default_value=1/size; ck.inputs['Color1'].default_value=(*lin(c1),1); ck.inputs['Color2'].default_value=(*lin(c2),1); L(src,ck.inputs['Vector']); mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; L(br.outputs['Fac'],mx.inputs[0]); L(ck.outputs[0],mx.inputs[6]); mx.inputs[7].default_value=(*lin(grout),1); out=mx.outputs[2]
    else: out=br.outputs[0]
    n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.7; n.inputs['Detail'].default_value=6; L(ge.outputs['Position'],n.inputs['Vector']); mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs[3].default_value=.86; mr.inputs[4].default_value=1.1; L(n.outputs[0],mr.inputs[0]); vm=nt.nodes.new('ShaderNodeVectorMath'); vm.operation='SCALE'; L(out,vm.inputs[0]); L(mr.outputs[0],vm.inputs['Scale']); L(vm.outputs[0],b.inputs['Base Color'])
    rr=nt.nodes.new('ShaderNodeMapRange'); rr.inputs[3].default_value=rough*.75; rr.inputs[4].default_value=min(1,rough*1.35); L(n.outputs[0],rr.inputs[0]); L(rr.outputs[0],b.inputs['Roughness'])
    bp=nt.nodes.new('ShaderNodeBump'); bp.invert=True; bp.inputs['Strength'].default_value=.35; bp.inputs['Distance'].default_value=.004; L(br.outputs['Fac'],bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal']); _m[k]=m; return m
def Img(path,emit=0.,rough=.6):
    k=('img',path,emit,rough)
    if k in _m: return _m[k]
    m=bpy.data.materials.new(f'{PRE}img_{os.path.basename(path)[:-4]}'); m.use_nodes=True; nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(os.path.abspath(path)); nt.links.new(t.outputs[0],b.inputs['Base Color']); b.inputs['Roughness'].default_value=rough
    if emit: nt.links.new(t.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=emit
    _m[k]=m; return m
def O(me,loc=(0,0,0),rot=(0,0,0),mat=None,scale=(1,1,1),name='o'):
    if mat is not None and (len(me.materials)==0): me.materials.append(mat)
    elif mat is not None and me.materials[0] is not mat: me=me.copy(); me.materials[0]=mat
    o=bpy.data.objects.new(name,me); o.location=loc; o.rotation_euler=[math.radians(a) for a in rot]; o.scale=scale; C.objects.link(o); return o
def _fin(bm,k,smooth=True):
    me=bpy.data.meshes.new(str(k[0])); bm.normal_update(); bm.to_mesh(me); bm.free()
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(38))
    _me[k]=me; return me
def box(size,loc,mat,rot=(0,0,0),bev=.008,name='box'):
    k=('box',tuple(round(s,4) for s in size),bev,mat.name); me=_me.get(k)
    if not me:
        bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); bmesh.ops.scale(bm,vec=size,verts=bm.verts); b=min(bev,min(size)*.45)
        if b>.0004: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=b,segments=2 if b<.03 else 4,profile=.5,affect='EDGES')
        me=_fin(bm,k)
    return O(me,loc,rot,mat,name=name)
def cyl(r,h,loc,mat,rot=(0,0,0),r2=None,seg=32,bev=.004,name='cyl'):
    k=('cyl',round(r,4),round(h,4),r2,seg,bev,mat.name); me=_me.get(k)
    if not me:
        bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=seg,radius1=r,radius2=r if r2 is None else r2,depth=h); b=min(bev,r*.4,h*.4)
        if b>.0004: bmesh.ops.bevel(bm,geom=[e for e in bm.edges if len(e.link_faces)==2 and any(len(f.verts)>4 for f in e.link_faces)],offset=b,segments=2,profile=.5,affect='EDGES')
        me=_fin(bm,k)
    return O(me,loc,rot,mat,name=name)
def lathe(prof,loc,mat,rot=(0,0,0),seg=28,name='lathe',scale=(1,1,1)):
    k=('lathe',tuple(prof),seg,mat.name); me=_me.get(k)
    if not me:
        bm=bmesh.new(); rings=[[bm.verts.new((r*math.cos(2*math.pi*i/seg),r*math.sin(2*math.pi*i/seg),z)) for i in range(seg)] if r>1e-5 else [bm.verts.new((0,0,z))] for r,z in prof]
        for a,b in zip(rings,rings[1:]):
            for i in range(seg):
                j=(i+1)%seg
                if len(a)==1 and len(b)>1: bm.faces.new((a[0],b[i],b[j])) if False else bm.faces.new((a[0],b[j],b[i]))
                elif len(b)==1 and len(a)>1: bm.faces.new((a[i],a[j],b[0]))
                elif len(a)>1: bm.faces.new((a[i],a[j],b[j],b[i]))
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=_fin(bm,k)
    return O(me,loc,rot,mat,name=name,scale=scale)
def tube(pts,r,mat,name='tube',cyclic=False,smooth=True):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=4; s=cu.splines.new('BEZIER' if smooth else 'POLY')
    if smooth:
        s.bezier_points.add(len(pts)-1)
        for b,p in zip(s.bezier_points,pts): b.co=p; b.handle_left_type=b.handle_right_type='AUTO'
    else:
        s.points.add(len(pts)-1)
        for b,p in zip(s.points,pts): b.co=(*p,1)
    s.use_cyclic_u=cyclic; cu.use_fill_caps=True; cu.materials.append(mat); o=bpy.data.objects.new(name,cu); C.objects.link(o); return o
def plane(w,h,loc,mat,rot=(90,0,0),name='plane'):
    """w x h, default facing -Y, image upright"""
    me=bpy.data.meshes.new(name); me.from_pydata([(-w/2,-h/2,0),(w/2,-h/2,0),(w/2,h/2,0),(-w/2,h/2,0)],[],[(0,1,2,3)]); u=me.uv_layers.new(name='UVMap'); 
    for i,c in enumerate(((0,0),(1,0),(1,1),(0,1))): u.data[i].uv=c
    return O(me,loc,rot,mat,name=name)
def text(s,h,loc,mat,rot=(90,0,0),name='text',font='/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'):
    cu=bpy.data.curves.new(name,'FONT'); cu.body=s; cu.font=bpy.data.fonts.load(font,check_existing=True); cu.size=h/.727; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.materials.append(mat); o=bpy.data.objects.new(name,cu); o.location=loc; o.rotation_euler=[math.radians(a) for a in rot]; C.objects.link(o); return o
def mark(h,loc,rot=(90,0,0)): o=text('REODDITY',h,loc,M('#FFFFFF',.6,var=0),rot,PRE+'REODDITY_mark'); o.data.space_character=1.16; o['brand']='REODDITY'; return o
def area(loc,tgt,size,w,c='#FFF2DE',shape='RECTANGLE',size_y=None,spread=180):
    d=bpy.data.lights.new(PRE+'practical','AREA'); d.shape=shape if size_y or shape!='RECTANGLE' else 'SQUARE'; d.size=size
    if size_y: d.shape='RECTANGLE'; d.size_y=size_y
    d.energy=w; d.color=lin(c); d.spread=math.radians(spread); o=bpy.data.objects.new(PRE+'practical',d); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; o.visible_glossy=False; C.objects.link(o); return o
def point(loc,w,c='#FFD9A0',r=.05):
    d=bpy.data.lights.new(PRE+'practical','POINT'); d.energy=w; d.color=lin(c); d.shadow_soft_size=r; o=bpy.data.objects.new(PRE+'practical',d); o.location=loc; o.visible_glossy=False; C.objects.link(o); return o
def sun(az,el,w,c='#FFE2BE',ang=2.):
    d=bpy.data.lights.new('S','SUN'); d.energy=w; d.color=lin(c); d.angle=math.radians(ang); o=bpy.data.objects.new('S',d); a,e=math.radians(az),math.radians(el); v=Vector((math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e))); o.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler(); C.objects.link(o); return o
def world(c,s):
    w=bpy.data.worlds.new('W'); w.use_nodes=True; b=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND'); b.inputs[0].default_value=(*lin(c),1); b.inputs[1].default_value=s; bpy.context.scene.world=w; return w
def skygrad(stops,s=1.,cam=1.):
    """vertical gradient sky: stops [(elevation -1..1, colour)]"""
    w=world(stops[-1][1],s); nt=w.node_tree; b=next(n for n in nt.nodes if n.type=='BACKGROUND'); tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value=-1; r=nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(tc.outputs['Generated'],sp.inputs[0]); nt.links.new(sp.outputs[2],mr.inputs[0]); nt.links.new(mr.outputs[0],r.inputs[0]); nt.links.new(r.outputs[0],b.inputs[0]); e=r.color_ramp.elements
    while len(e)<len(stops): e.new(.5)
    for x,(z,c) in zip(e,stops): x.position=(z+1)/2; x.color=(*lin(c),1)
    return w
def cam(loc,tgt,lens=32,fstop=None,focus=None,shift=0.):
    d=bpy.data.cameras.new('CAM'); d.sensor_fit='VERTICAL'; d.sensor_height=36; d.lens=lens; d.shift_y=shift; d.clip_start=.03; d.clip_end=600; o=bpy.data.objects.new('CAM',d); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); C.objects.link(o); bpy.context.scene.camera=o
    if fstop: d.dof.use_dof=True; d.dof.aperture_fstop=fstop; d.dof.focus_distance=focus or (Vector(tgt)-Vector(loc)).length
    return o

# ---------- props: everything built inside a Prop becomes one object with a footprint, height, anchors and a registry entry
class Prop:
    def __init__(s,id,type,mounted='floor',solid=True,foot=None,anchors=None,name=None,parts=False): s.__dict__.update(id=id,type=type,mounted=mounted,solid=solid,foot=foot,anchors=anchors or {},name=name or (PRE+id),parts=parts)
    def __enter__(s): s.before=set(o.name for o in C.objects); return s
    def __exit__(s,*a):
        if a[0]: return False
        s.objs=[o for o in C.objects if o.name not in s.before and o.type!='LIGHT' and not o.get('brand')]; s.lights=[o for o in C.objects if o.name not in s.before and o.type=='LIGHT']; s.marks=[o for o in C.objects if o.name not in s.before and o.get('brand')]; GROUPS.append(s)
def _tomesh(o):
    dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg); n=bpy.data.objects.new(o.name+'_m',me); n.matrix_world=o.matrix_world.copy(); C.objects.link(n)
    for kk in o.keys(): n[kk]=o[kk]
    nm=o.name; bpy.data.objects.remove(o); n.name=nm; return n
def merge(dz=0.):
    """join every prop into a single mesh object in room coordinates (static set: nothing is animated)"""
    bpy.context.view_layer.update(); out=[]
    for g in GROUPS:
        ob=[_tomesh(o) if o.type in('CURVE','FONT') else o for o in g.objs]; bpy.context.view_layer.update()
        if ob:
            hidden={x:all(getattr(o,x) is False for o in ob) for x in('visible_shadow',)}
            base=bpy.data.objects.new('b',bpy.data.meshes.new(g.name)); base.data.uv_layers.new(name='UVMap'); C.objects.link(base); bpy.context.view_layer.update()
            with bpy.context.temp_override(active_object=base,object=base,selected_objects=[base]+ob,selected_editable_objects=[base]+ob): bpy.ops.object.join()
            base.name=g.name; base.data.name=g.name; base.location.z=dz; base.visible_shadow=not hidden['visible_shadow']; V=np.empty(len(base.data.vertices)*3,'f'); base.data.vertices.foreach_get('co',V); V=V.reshape(-1,3)+[0,0,dz]; g.lo,g.hi=V.min(0),V.max(0); g.tris=sum(len(q.vertices)-2 for q in base.data.polygons); g.obj=base
        out.append(g)
    for o in [o for o in C.objects if o.get('brand')]: m=_tomesh(o) if o.type=='FONT' else o; m.location.z+=dz
    for o in C.objects:
        if o.type=='LIGHT': o.location.z+=dz
    for m in [m for m in bpy.data.meshes if not m.users]: bpy.data.meshes.remove(m)
    bpy.context.view_layer.update(); return out
def sky(stops,r=150.,em=1.,name='ext_backdrop_sky',clouds=0.):
    """gradient sky dome (the studio lighting code only supports a flat world colour)"""
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=48,v_segments=24,radius=r); bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z<-r*.25],context='VERTS'); bmesh.ops.reverse_faces(bm,faces=bm.faces[:]); me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    m=bpy.data.materials.new(PRE+'sky'); m.use_nodes=True; nt=m.node_tree; o=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'); e=nt.nodes.new('ShaderNodeEmission'); e.inputs[1].default_value=em; ge=nt.nodes.new('ShaderNodeNewGeometry'); s=nt.nodes.new('ShaderNodeSeparateXYZ'); mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value=-r*.25; mr.inputs[2].default_value=r; rp=nt.nodes.new('ShaderNodeValToRGB'); L=nt.links.new; L(ge.outputs['Position'],s.inputs[0]); L(s.outputs[2],mr.inputs[0]); L(mr.outputs[0],rp.inputs[0]); L(rp.outputs[0],e.inputs[0]); L(e.outputs[0],o.inputs[0])
    if clouds:   # soft painted cloud banks, stretched along the horizon
        mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1/r*2.6,1/r*2.6,1/r*9.5); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.; n.inputs['Detail'].default_value=3.; cr=nt.nodes.new('ShaderNodeMapRange'); cr.interpolation_type='SMOOTHSTEP'; cr.inputs[1].default_value=.46; cr.inputs[2].default_value=.62; cr.inputs[4].default_value=clouds; mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs[7].default_value=(*lin('#FFEAD2'),1); L(ge.outputs['Position'],mp.inputs[0]); L(mp.outputs[0],n.inputs['Vector']); L(n.outputs[0],cr.inputs[0]); L(cr.outputs[0],mx.inputs[0]); L(rp.outputs[0],mx.inputs[6]); L(mx.outputs[2],e.inputs[0])
    E=rp.color_ramp.elements
    while len(E)<len(stops): E.new(.5)
    for x,(z,c) in zip(E,stops): x.position=(z+.25)/1.25; x.color=(*lin(c),1)
    ob=O(me,mat=m,name=name); return noshadow(ob)
def noshadow(o): o.visible_shadow=False; return o

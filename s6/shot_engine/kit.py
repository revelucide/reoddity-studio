"""Reoddity shot engine: scene kit. A shot file defines build() and pose(t); this kit loads sets and characters, poses them and renders.
Made for EP003 and the standard for new episodes (owner, 2026-12-26). Episode files (sets, shots, textures, outfits) live in the episode's shot folder,
private characters in the folder REODDITY_PRIVATE: neither is ever committed.
Units are metres, Z up. Every character faces -Y at heading 0; + heading turns counter-clockwise from above. L/R are the CHARACTER's own left/right (+x is his left)."""
import bpy,sys,os,math,json,time,argparse
import numpy as np
from mathutils import Vector,Matrix,Quaternion
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); K=os.environ.get('REODDITY_SHOTS',os.getcwd()); LIB=R+'/library/characters'; AP=os.environ.get('REODDITY_PRIVATE',K+'/characters_approved'); D2=math.radians
sc=None; _STATE={}; FIT=int(os.environ.get('REODDITY_FIT','60'))     # how far (degrees) an elbow may leave its wanted side to keep the wrist healthy; 0 = off
# ------------------------------------------------------------------ small helpers
def ss(a,b,x): t=min(1,max(0,(x-a)/(b-a))) if b!=a else float(x>=a); return t*t*(3-2*t)      # smooth step 0..1 while x goes a..b
def lerp(a,b,t): return a+(b-a)*t if not isinstance(a,(tuple,list,Vector)) else Vector(a).lerp(Vector(b),t)
def keys(t,*kv):
    """eased value through (time,value) pairs; values may be numbers or tuples."""
    if t<=kv[0][0]: return kv[0][1]
    for (a,x),(b,y) in zip(kv,kv[1:]):
        if t<=b: return lerp(x,y,ss(a,b,t))
    return kv[-1][1]
def spring(t,t0,amp=1,freq=5,damp=6): return 0 if t<t0 else amp*math.exp(-damp*(t-t0))*math.sin(2*math.pi*freq*(t-t0))
def guide(mm): return mm*.5625                                                               # guide lens -> camera lens (36 mm vertical fit)
def lin(h): return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in (1,3,5))+(1,)
def mat(name,color,rough=.7,metal=0,emit=0,alpha=1,sheen=0,spec=.25):
    m=bpy.data.materials.new('EP3_'+name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=lin(color); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; b.inputs['Alpha'].default_value=alpha; b.inputs['Sheen Weight'].default_value=sheen; b.inputs['Specular IOR Level'].default_value=spec
    if emit: b.inputs['Emission Color'].default_value=lin(color); b.inputs['Emission Strength'].default_value=emit
    return m
def image_mat(name,path,emit=0,rough=.5,alpha=False):
    """picture material. emit>0 = glowing screen (about 0.9 reads as a phone in a lit room). The picture can be swapped per frame with set_image()."""
    m=mat(name,'#000000' if emit else '#ffffff',rough); nt=m.node_tree; b=nt.nodes['Principled BSDF']; t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(path,check_existing=True)
    if emit: nt.links.new(t.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=emit
    else: nt.links.new(t.outputs[0],b.inputs['Base Color'])
    if alpha: nt.links.new(t.outputs[1],b.inputs['Alpha'])
    return m
def set_image(m,path): next(n for n in m.node_tree.nodes if n.type=='TEX_IMAGE').image=bpy.data.images.load(path,check_existing=True)
def link(o): sc.collection.objects.link(o); return o
def card(name,w,h,m,both=False):
    """flat w x h picture in the XZ plane facing -Y, upright, centred on its origin."""
    q=bpy.data.meshes.new(name); q.from_pydata([(-w/2,0,-h/2),(w/2,0,-h/2),(w/2,0,h/2),(-w/2,0,h/2)],[],[(0,1,2,3)]); q.uv_layers.new(name='UVMap').data.foreach_set('uv',[0,0,1,0,1,1,0,1]); q.materials.append(m); return link(bpy.data.objects.new(name,q))
def box(name,size,m,loc=(0,0,0),r=.004,seg=2):
    import bmesh; b=bmesh.new(); bmesh.ops.create_cube(b,size=1); bmesh.ops.scale(b,vec=size,verts=b.verts)
    if r: bmesh.ops.bevel(b,geom=list(b.edges),offset=min(r,min(size)*.45),segments=seg,profile=.5,affect='EDGES')
    q=bpy.data.meshes.new(name); b.to_mesh(q); b.free(); q.materials.append(m); q.polygons.foreach_set('use_smooth',[True]*len(q.polygons)); o=link(bpy.data.objects.new(name,q)); o.location=loc; return o
def area(name,loc,target,energy,size,color=(1,.9,.78),size_y=None):
    l=bpy.data.lights.new(name,'AREA'); l.energy=energy; l.size=size; l.color=color
    if size_y: l.shape='RECTANGLE'; l.size_y=size_y
    o=link(bpy.data.objects.new(name,l)); o.location=loc; o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
def sun(name,direction,energy,color=(1,.8,.58),angle=2):
    l=bpy.data.lights.new(name,'SUN'); l.energy=energy; l.color=color; l.angle=D2(angle); o=link(bpy.data.objects.new(name,l)); o.rotation_euler=Vector(direction).to_track_quat('-Z','Y').to_euler(); return o
def world(color=(.77,.72,.64),strength=.45):
    w=sc.world or bpy.data.worlds.new('EP3_world'); sc.world=w; w.use_nodes=True; b=w.node_tree.nodes['Background']; b.inputs[0].default_value=(*color,1); b.inputs[1].default_value=strength; return b
def start(exposure=-.6):
    """empty scene with the studio's locked picture settings (AgX, Medium High Contrast)."""
    global sc; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; v=sc.view_settings; sc.display_settings.display_device='sRGB'; v.view_transform='AgX'; v.look='AgX - Medium High Contrast'; v.exposure=exposure; sc.render.fps=30; world(); return sc
def _load(path,colls=None,objs=None):
    with bpy.data.libraries.load(path,link=False) as (s,d):
        d.collections=[c for c in (colls or [])]; d.objects=[o for o in s.objects if objs and o in objs]
        if colls and set(colls)-set(s.collections): raise RuntimeError(f'{path}: has {s.collections}')
    for c in d.collections: sc.collection.children.link(c)
    for o in d.objects: link(o)
    return list(d.collections),list(d.objects)
def load_set(name):
    """collection SET_<name> from kit/sets/<name>.blend (geometry + its lights). Returns {object name: object}."""
    c=_load(f'{K}/sets/{name}.blend',[f'SET_{name}'])[0][0]; return {o.name:o for o in c.all_objects}
def load_room(room):
    """approved studio room with its own locked lights and world: office | gym | home_living | home_kitchen | home_bedroom | home_office. Never edit it, only add to the scene."""
    E=json.load(open(R+'/s6/engine/stage6_environment_registry.json'))['environments'][room]; p=f"{R}/{E['release_dir']}/{E['scene']}"
    with bpy.data.libraries.load(p) as (s,d): d.collections=[E['collection']]; d.worlds=s.worlds; d.objects=[o for o in s.objects if o.startswith(E['light_prefix'])]
    c=d.collections[0]; sc.collection.children.link(c); have={o.name for o in c.all_objects}
    for o in d.objects:
        if o and o.name not in have and o.type=='LIGHT': link(o)
    if d.worlds: sc.world=d.worlds[0]
    sc.view_settings.exposure=-.55 if room=='gym' else -.6
    for i in bpy.data.images:
        if i.filepath and not i.packed_file and not os.path.exists(bpy.path.abspath(i.filepath)):
            for dd in E['texture_dirs']:
                q=f"{R}/{E['release_dir']}/{dd}/{os.path.basename(i.filepath)}"
                if os.path.exists(q): i.filepath=q; i.reload(); break
    return {o.name:o for o in c.all_objects}
def load_prop(pid):
    """approved library prop (library/props/library_props.json id). Returns an empty that carries it: move the empty."""
    P=json.load(open(R+'/library/props/library_props.json'))['props'][pid]; c=_load(f"{R}/library/{P['file']}",[P['collection']])[0][0]; e=link(bpy.data.objects.new(pid,None))
    for o in c.objects:
        if o.parent is None: o.parent=e
    return e
# ------------------------------------------------------------------ characters
MIX={'hips':'Hips','spine':'Spine','spine1':'Spine1','chest':'Spine2','neck':'Neck','head':'Head'}
MIX.update({s+a:w+b for s,w in (('L','Left'),('R','Right')) for a,b in (('sho','Shoulder'),('arm','Arm'),('fore','ForeArm'),('hand','Hand'),('thigh','UpLeg'),('shin','Leg'),('foot','Foot'),('toe','ToeBase'))}); MIX={k:'mixamorig:'+v for k,v in MIX.items()}
YUN={'hips':'DEF-spine','spine':'DEF-spine.001','spine1':'DEF-spine.002','chest':'DEF-spine.003','neck':'DEF-spine.004','neck2':'DEF-spine.005','head':'DEF-spine.006'}
YUN.update({s+a:f'DEF-{b}.{s}' for s in 'LR' for a,b in (('sho','shoulder'),('arm','upper_arm'),('fore','forearm'),('hand','hand'),('thigh','thigh'),('shin','shin'),('foot','foot'),('toe','toe'))})
FG=('Thumb','Index','Middle','Ring','Pinky')
class Actor:
    def __init__(s,rig,meshes,kind):
        s.rig=rig; s.meshes=meshes; s.kind=kind; s.n=YUN if kind=='yuna' else MIX; s.loc=Vector((0,0,0)); s.heading=0.0; s.scale=1.0
        rig.animation_data_clear(); s.B={b.name:b for b in rig.data.bones}; s.rest={n:b.matrix_local.to_3x3() for n,b in s.B.items()}; s.H={n:b.head_local.copy() for n,b in s.B.items()}; s.T={n:b.tail_local.copy() for n,b in s.B.items()}
        s.par={n:(b.parent.name if b.parent else None) for n,b in s.B.items()}; s.order=[b.name for b in rig.data.bones]; s.rel={n:(s.B[s.par[n]].matrix_local.inverted()@s.B[n].matrix_local if s.par[n] else s.B[n].matrix_local.copy()) for n in s.order}
        for p in rig.pose.bones: p.rotation_mode='QUATERNION'; [p.constraints.remove(c) for c in list(p.constraints)]
        s.face_objs=[o for o in meshes if o.type=='MESH' and o.data.shape_keys]; s.F={}; s.Q={}; s.hipoff=Vector((0,0,0))
        for sd in 'LR':                                        # the way each hand is modelled: finger direction and palm normal, in body space
            w=s.H[s.n[sd+'hand']]; m=s.H[s.fb(sd,'Middle',1)]; i,p=s.H[s.fb(sd,'Index',1)],s.H[s.fb(sd,'Pinky',1)]; f=(m-w).normalized(); pn=f.cross(i-p).normalized(); pn=pn if pn.x*(1 if sd=='L' else -1)<0 else -pn; setattr(s,'hf'+sd,f); setattr(s,'hp'+sd,pn)
        s.base=None; s.reset()
    def fb(s,sd,f,k):
        if s.kind=='yuna': return f"DEF-{'thumb' if f=='Thumb' else 'f_'+f.lower()}.0{k}.{sd}"
        return f"mixamorig:{'Left' if sd=='L' else 'Right'}Hand{f}{k}"
    def nm(s,b): return s.n.get(b,b)
    # ---- state: basis rotation per bone + hips offset, everything in body space (before loc/heading)
    def reset(s): s.Q={n:Quaternion() for n in s.order} if s.base is None else dict(s.base[0]); s.hipoff=Vector((0,0,0)) if s.base is None else s.base[1].copy(); s.F={}; s._c={}; s._foot={}
    def place(s,x,y,heading=0,z=0): s.loc=Vector((x,y,z)); s.heading=heading
    def root(s): return Matrix.Translation(s.loc)@Matrix.Rotation(D2(s.heading),4,'Z')@Matrix.Scale(s.scale,4)
    def body(s,p): return s.root().inverted()@Vector(p)            # world point -> body space
    def bodyd(s,v): return Matrix.Rotation(-D2(s.heading),3,'Z')@Vector(v)
    def M(s,b):                                                    # posed matrix of a bone, body space
        b=s.nm(b)
        if b in s._c: return s._c[b]
        l=s.rel[b]@s.Q[b].to_matrix().to_4x4(); p=s.par[b]; m=(s.M(p)@l) if p else (Matrix.Translation(s.hipoff)@l); s._c[b]=m; return m
    def head(s,b): return s.root()@s.M(b).translation               # joint position in the world
    def mw(s,b): return s.root()@s.M(b)
    def set3(s,b,R3):                                              # give a bone an absolute orientation (body space)
        b=s.nm(b); p=s.par[b]; base=((s.M(p)@s.rel[b]).to_3x3() if p else s.rel[b].to_3x3()).normalized(); s.Q[b]=(base.inverted()@R3.normalized()).to_quaternion(); s._c={}
    def delta(s,b): return s.M(b).to_3x3().normalized()@s.rest[s.nm(b)].inverted()     # how far a bone is turned from its rest, body space
    def turn(s,b,pitch=0,yaw=0,roll=0):
        """turn a bone (and all below it) in BODY space: +pitch = bow forward / nod down, +yaw = to HIS left, +roll = tip to HIS left."""
        R3=Matrix.Rotation(D2(yaw),3,'Z')@Matrix.Rotation(D2(roll),3,'Y')@Matrix.Rotation(D2(pitch),3,'X'); s.set3(b,R3@s.M(b).to_3x3())
    def twist_spine(s,pitch=0,yaw=0,roll=0):
        for b in ('spine','spine1','chest'): s.turn(b,pitch/3,yaw/3,roll/3)
    def hips(s,dx=0,dy=0,dz=0,pitch=0,yaw=0,roll=0):
        """move the pelvis in body space (dy<0 = forward). Feet stay planted if you call plant() afterwards."""
        s.hipoff=s.hipoff+Vector((dx,dy,dz)); s._c={}
        if pitch or yaw or roll: s.turn('hips',pitch,yaw,roll)
    def _limb(s,a,b,c,tgt,pole,n0=None):
        a,b,c=s.nm(a),s.nm(b),s.nm(c); A=s.M(a).translation; l1=(s.H[b]-s.H[a]).length; l2=(s.H[c]-s.H[b]).length; v=tgt-A; d=min(max(v.length,abs(l1-l2)+.002),(l1+l2)*.9985); u=v.normalized(); x=(l1*l1-l2*l2+d*d)/(2*d); h=math.sqrt(max(l1*l1-x*x,0)); p=pole-u*pole.dot(u); p=p.normalized() if p.length>1e-5 else u.orthogonal().normalized()
        E=A+u*x+p*h; C=A+u*d; f=lambda d_,n_: Matrix((d_.normalized(),n_.normalized(),d_.normalized().cross(n_.normalized()))).transposed()
        r1,r2=s.H[b]-s.H[a],s.H[c]-s.H[b]; n0=n0 or r1.cross(r2); n1=u.cross(p)                 # hinge: rest and now
        n1=-n1 if False else n1; e1,e2=E-A,C-E; na=n0-r1*(n0.dot(r1)/r1.length_squared); nb=n0-r2*(n0.dot(r2)/r2.length_squared); nn=e1.cross(e2); nn=nn if nn.length>1e-6 else -n1
        s.set3(a,f(e1,nn)@f(r1,na).inverted()@s.rest[a]); s.set3(b,f(e2,nn)@f(r2,nb).inverted()@s.rest[b]); return E,C
    def arm(s,sd,wrist,elbow=(0,.4,-1),fwd=None,palm=None,clav=0):
        """put a WRIST at a world point. elbow = body-space direction the elbow points to (x is flipped for the right arm so + is always outward).
        fwd / palm = world directions of the fingers and of the palm. Without them the hand keeps the line of the forearm."""
        k=1 if sd=='L' else -1; s._arm=getattr(s,'_arm',{}); s._arm[sd]=(Vector(wrist),elbow,fwd,palm,0)
        if clav: s.turn(sd+'sho',0,0,-k*clav)
        hr=(s.M(sd+'fore').to_3x3().inverted()@s.M(sd+'hand').to_3x3()); pole=Vector((elbow[0]*k,elbow[1],elbow[2])); go=lambda p: s._limb(sd+'arm',sd+'fore',sd+'hand',s.body(wrist),p)
        if FIT and fwd is not None and palm is not None:
            # turn the elbow round the shoulder-wrist line to where the wrist is most comfortable, staying near the wanted side
            u=(s.body(wrist)-s.M(sd+'arm').translation).normalized(); best=None
            def cost(a):
                go(Matrix.Rotation(D2(a),3,u)@pole); s.hand(sd,fwd,palm); b,tw=s.wrist(sd); return max(0,b-35)**2+.8*max(0,abs(tw)-85)**2+.02*max(0,abs(tw)-40)**2+.10*a*a
            best=min((cost(a),a) for a in range(-FIT,FIT+1,10))[1]; best=min((cost(a),a) for a in (best-6,best-3,best,best+3,best+6))[1]; pole=Matrix.Rotation(D2(best),3,u)@pole
        go(pole)
        if fwd is not None: s.hand(sd,fwd,palm)
        else: s.set3(sd+'hand',s.M(sd+'fore').to_3x3()@hr)
    def wrist(s,sd):
        """(bend, twist) of the hand against the forearm in degrees, measured from the rest pose"""
        q=(s.rel[s.nm(sd+'hand')].to_3x3().normalized().inverted()@(s.M(sd+'fore').to_3x3().normalized().inverted()@s.M(sd+'hand').to_3x3().normalized())).to_quaternion() if s.par[s.nm(sd+'hand')]==s.nm(sd+'fore') else (s.rest[s.nm(sd+'hand')].inverted()@s.rest[s.nm(sd+'fore')]@s.M(sd+'fore').to_3x3().normalized().inverted()@s.M(sd+'hand').to_3x3().normalized()).to_quaternion()
        y=q@Vector((0,1,0)); tw=(2*math.degrees(math.atan2(q.y,q.w))+180)%360-180; return math.degrees(y.angle(Vector((0,1,0)))),tw
    def share_twist(s,sd,free=40,keep=.35):
        """a real forearm turns along its whole length: everything past `free` degrees goes mostly into the forearm, the hand stays exactly where it is"""
        b,tw=s.wrist(sd); ex=abs(tw)-free
        if ex<=0: return
        H=s.M(sd+'hand').to_3x3().normalized(); kids=None; F=s.M(sd+'fore').to_3x3().normalized(); ax=(s.M(sd+'hand').translation-s.M(sd+'fore').translation).normalized(); s.set3(sd+'fore',Matrix.Rotation(D2(math.copysign(ex*(1-keep),tw)),3,ax)@F); s.set3(sd+'hand',H)
    def hand(s,sd,fwd,palm=None):
        f=s.bodyd(fwd).normalized(); f0,p0=getattr(s,'hf'+sd),getattr(s,'hp'+sd)
        if palm is None: s.set3(sd+'hand',f0.rotation_difference(f).to_matrix()@s.rest[s.nm(sd+'hand')]); return
        p=s.bodyd(palm); p=(p-f*p.dot(f)).normalized(); fr=lambda a,b: Matrix((a,b,a.cross(b))).transposed(); s.set3(sd+'hand',fr(f,p)@fr(f0,p0).inverted()@s.rest[s.nm(sd+'hand')])
    def palm_point(s,sd,along=.085,off=.03):
        """world point in front of the palm: `along` from the wrist toward the fingers, `off` out of the palm. Put held props here."""
        D=s.delta(sd+'hand'); return s.root()@(s.M(sd+'hand').translation+D@getattr(s,'hf'+sd)*along+D@getattr(s,'hp'+sd)*off)
    def hand_frame(s,sd,along=.085,off=.03):
        """world matrix for a held prop: X = toward the thumb side, Y = out of the palm, Z = along the fingers."""
        D=s.delta(sd+'hand'); W3=s.root().to_3x3().normalized(); z=(W3@D@getattr(s,'hf'+sd)).normalized(); y=(W3@D@getattr(s,'hp'+sd)).normalized(); x=y.cross(z); m=Matrix((x,y,z)).transposed().to_4x4(); m.translation=s.palm_point(sd,along,off); return m
    def fingers(s,sd,curl=.2,thumb=None,spread=0,each=None):
        """curl 0 = straight .. 1 = fist. each={'Index':.1,...} overrides single fingers."""
        k=1 if sd=='L' else -1; D=s.delta(sd+'hand'); f,p=D@getattr(s,'hf'+sd),D@getattr(s,'hp'+sd)
        for i,n in enumerate(FG[1:]):
            c=(each or {}).get(n,curl)*(1+.06*(i-1)); axb=f.cross(p).normalized()
            for j,g in enumerate((62,88,58)):
                b=s.fb(sd,n,j+1)
                if b in s.B: s.Q[b]=Quaternion(); s._c={}; s.set3(b,Matrix.Rotation(D2(g*c),3,axb)@s.M(b).to_3x3())
        c=curl if thumb is None else thumb
        for j,g in enumerate((14,34,46)):
            b=s.fb(sd,'Thumb',j+1)
            if b in s.B:
                s.Q[b]=Quaternion(); s._c={}; d=(s.M(b).to_3x3()@Vector((0,1,0))).normalized(); q=(f*.35+p*.8).normalized(); ax=d.cross(q);
                if ax.length>1e-4: s.set3(b,Matrix.Rotation(D2(g*c),3,ax.normalized())@s.M(b).to_3x3())
    def leg(s,sd,ankle,knee=(0,-1,0),pitch=0,yaw=0):
        """put an ANKLE at a world point; knee = body-space direction of the knee; the foot stays level (pitch>0 = toes down, yaw = toes outward)."""
        k=1 if sd=='L' else -1; s._limb(sd+'thigh',sd+'shin',sd+'foot',s.body(ankle),Vector((knee[0]*k,knee[1],knee[2])),Vector((1,0,0))); s.set3(sd+'foot',Matrix.Rotation(D2(k*yaw),3,'Z')@Matrix.Rotation(D2(pitch),3,'X')@s.rest[s.nm(sd+'foot')]); s.set3(sd+'toe',Matrix.Rotation(D2(k*yaw),3,'Z')@Matrix.Rotation(D2(min(pitch,0)),3,'X')@s.rest[s.nm(sd+'toe')])
    def ankle0(s,sd,out=0,fwd=0,up=0):
        """world point of the ankle at rest height (out = sideways, fwd = forward)."""
        k=1 if sd=='L' else -1; h=s.H[s.nm(sd+'foot')]; return s.root()@Vector((h.x+k*out,h.y-fwd,h.z+up))
    def plant(s,out=-.02,fwdL=.03,fwdR=-.03,yaw=8):
        for sd,f in (('L',fwdL),('R',fwdR)): s.leg(sd,s.ankle0(sd,out,f),yaw=yaw)
    def sit(s,hip_h,knee_deg=90,apart=.10,fwd=None,pitch=0):
        """sit with the hip JOINTS at height hip_h (world z above loc), feet flat on the floor; torso upright."""
        s.hips(0,0,hip_h-s.H[s.nm('Lthigh')].z,pitch)
        th=(s.H[s.nm('Lshin')]-s.H[s.nm('Lthigh')]).length
        for sd in 'LR': s.leg(sd,s.ankle0(sd,apart-.02,(fwd if fwd is not None else th*.98)),knee=(.15,-1,.4),yaw=10)
    def aim(s,b,d,roll=0):
        """point a limb bone along a body-space direction."""
        b=s.nm(b); y=(s.M(b).to_3x3()@Vector((0,1,0))).normalized(); v=Vector(d).normalized(); s.set3(b,Matrix.Rotation(D2(roll),3,v)@y.rotation_difference(v).to_matrix()@s.M(b).to_3x3())
    def look(s,target,amount=1,neck=.35,eyes=True,max_yaw=62,max_pitch=28):
        """turn neck + head toward a world point (or an Actor's face). The eyes take what is left."""
        if isinstance(target,Actor): target=target.eye()
        e=s.root().inverted()@s.eye(); v=s.body(target)-e; f=(s.delta('chest')@Vector((0,-1,0))); y0=math.degrees(math.atan2(f.x,-f.y)); yaw=math.degrees(math.atan2(v.x,-v.y))-y0; yaw=(yaw+180)%360-180; pit=-math.degrees(math.atan2(v.z,math.hypot(v.x,v.y))); hy=max(-max_yaw,min(max_yaw,yaw*amount)); hp=max(-max_pitch,min(max_pitch,pit*amount))
        cur=s.delta('head')@Vector((0,-1,0)); cy=math.degrees(math.atan2(cur.x,-cur.y))-y0; cp=-math.degrees(math.asin(max(-1,min(1,cur.z)))); s.turn('neck',(hp-cp)*neck,(hy-cy)*neck); s.turn('head',(hp-cp)*(1-neck),(hy-cy)*(1-neck))
        if eyes: s.gaze(max(-16,min(16,yaw-hy)),max(-12,min(10,pit-hp)))
    def eye(s): h=s.M('head').translation; D=s.delta('head'); e=(Vector((0,-.10,1.58))-Vector((0,-.01,1.54)) if s.kind!='yuna' else Vector((0,-.09,.055))); return s.root()@(h+D@e)
    def gaze(s,yaw=0,pitch=0):
        """eyes only: +yaw to HIS left, +pitch down (degrees, up to 16 / 12)."""
        s.F.update(EYES_LOOK_LEFT=max(0,yaw)/16,EYES_LOOK_RIGHT=max(0,-yaw)/16,EYES_LOOK_DOWN=max(0,pitch)/12,EYES_LOOK_UP=max(0,-pitch)/12); s.F['_gaze']=(yaw,pitch)
    def face(s,**k): s.F.update(k)
    def blink(s,t,*times,dur=.22):
        v=max([0]+[ss(a-dur*.4,a,t)*(1-ss(a+dur*.12,a+dur*.7,t)) for a in times])
        if v: s.F.update({'blink.L':v,'blink.R':v} if s.kind=='yuna' else dict(BLINK_L=v,BLINK_R=v))
    def breathe(s,t,amp=1,per=3.8): s.turn('chest',-.9*amp*math.sin(2*math.pi*t/per)); s.turn('neck',.7*amp*math.sin(2*math.pi*t/per+.3))
    def apply(s):
        if FIT: s.share_twist('L'); s.share_twist('R')
        s.rig.matrix_world=s.root()
        for n in s.order: p=s.rig.pose.bones[n]; p.rotation_quaternion=s.Q[n]; p.location=(0,0,0)
        r=s.nm('hips'); s.rig.pose.bones[r].location=s.rest[r].inverted()@s.hipoff
        for o in s.face_objs:
            for kb in o.data.shape_keys.key_blocks[1:]:
                v=s.F.get(kb.name,0)
                if kb.name=='JAW_OPEN_TEETH': v=s.F.get('JAW_OPEN',0)
                m=OVER if kb.name.startswith(('BROW','MOUTH_SHIFT','MOUTH_FROWN','MOUTH_CROOK','SMILE','SNEER')) else 1; kb.slider_max=max(kb.slider_max,m); kb.value=min(m,max(0,v))
    def show(s,on=True):
        for o in s.meshes:
            if o.type!='ARMATURE': o.hide_render=not on or o.get('ep3_hidden',False)
def _hide(o): o['ep3_hidden']=True; o.hide_render=True
JOE_IDLE=None
def joe(outfit='casual',new_face=False):
    """Joe. outfit: casual | office | gym | suit_black | wedding | gown | beach | hospital | tee_black. new_face=True = the approved transformed Joe."""
    src=f'{AP}/joe_transformed_v4.blend' if new_face else f'{R}/rigs/MC01_v3_1/MC01_v3_1_Joe_hands.blend'; before=set(bpy.data.objects); obs=_load(src,objs=('Joe_Rig','Arms','Face','Hair','Eyes','Mouth','Legs','TShirt','Shorts','Shoes'))[1]
    for i in bpy.data.images:
        if i.filepath and not i.packed_file and 'MC01' in i.filepath+bpy.data.filepath+src and not os.path.exists(bpy.path.abspath(i.filepath)):
            q=f"{R}/MC01_v3/textures/"+i.filepath.replace('\\','/').split('/')[-1]
            if os.path.exists(q): i.filepath=q; i.reload()
    N={o.name.split('.')[0]:o for o in obs}; rig=N['Joe_Rig']; ms=[o for o in obs if o is not rig]; own=('TShirt','Shorts','Shoes')
    def wear(objs):
        for o in objs:
            o.parent=rig; o.matrix_parent_inverse=Matrix(); o.matrix_basis=Matrix()
            for m in o.modifiers:
                if m.type=='ARMATURE': m.object=rig
            ms.append(o)
    def lib(p,c,keep=None):
        q=_load(p,[c])[0][0]; L=[o for o in q.all_objects if o.type=='MESH']; [bpy.data.objects.remove(o) for o in list(q.all_objects) if o.type=='ARMATURE']; wear(L)
    if outfit!='casual':
        for n in own: _hide(N[n])
        if outfit=='office': lib(f'{LIB}/MC01_outfit_office_v3/MC01_outfit_office_v3.blend','OUTFIT_office_v3'); _hide(N['Legs'])
        elif outfit=='gym':
            E=json.load(open(LIB+'/library_characters.json'))['entries']['MC01_tee_gym_brand']; lib(f"{LIB}/{E['file']}",E['collection']); [N[n].pop('ep3_hidden',None) for n in own if n not in E['hides']]
            for n in own:
                if n not in E['hides']: N[n].hide_render=False
        else:
            lib(f'{K}/chars/joe_outfits.blend','EP3_'+outfit)
            if outfit in('suit_black','wedding','hospital'): _hide(N['Legs'])
            if outfit=='tee_black': N['Shoes'].pop('ep3_hidden',None); N['Shoes'].hide_render=False
    for o in list(set(bpy.data.objects)-before-set(ms)-{rig}):
        if o.type in('ARMATURE',): bpy.data.objects.remove(o)
    a=Actor(rig,ms,'joe'); global JOE_IDLE
    if JOE_IDLE is None: JOE_IDLE=json.load(open(R+'/library/motions/idles/JOE_IDLE_RELAXED_V2/JOE_IDLE_RELAXED_V2.motion.json'))
    a.base=({n:Quaternion() for n in a.order},Vector(JOE_IDLE['hips_location'][0]));
    for n,q in zip(JOE_IDLE['bones'],JOE_IDLE['rotation'][0]): a.base[0][n]=Quaternion(q)
    a.reset(); return a
def _clip(act,rig):
    return act
def npc(i,shirt=None):
    """background character REO_NPC_<i>. Has clips 'idle' and 'walk' (use a.clip('walk',t)). No face controls: keep it medium or wide."""
    n=f'REO_NPC_{i:02d}'; p=f'{LIB}/{n}/{n}.blend'
    with bpy.data.libraries.load(p) as (s,d): d.collections=[n]; d.actions=[a for a in s.actions]
    c=d.collections[0]; sc.collection.children.link(c); rig=next(o for o in c.all_objects if o.type=='ARMATURE'); sl=None; acts={('walk' if 'Walk' in a.name else 'idle'):a for a in d.actions}
    a=Actor(rig,[o for o in c.all_objects if o.type=='MESH'],'npc'); a.clips={}
    for k,act in acts.items():
        f0,f1=act.frame_range; rig.animation_data_create(); rig.animation_data.action=act
        if hasattr(rig.animation_data,'action_slot') and act.slots: rig.animation_data.action_slot=act.slots[0]
        L=[]
        for f in range(int(f0),int(f1)+1): sc.frame_set(f); L.append(({b.name:b.matrix_basis.to_quaternion() for b in rig.pose.bones},rig.pose.bones[a.nm('hips')].location.copy()))
        a.clips[k]=L
    rig.animation_data_clear(); rs=a.rest[a.nm('hips')]; a.clips={k:[(q,rs@l) for q,l in L] for k,L in a.clips.items()}
    def clip(k,t,speed=1): L=a.clips[k]; x=(t*30*speed)%(len(L)-1); i0=int(x); u=x-i0; a.Q={n:L[i0][0][n].slerp(L[i0+1][0][n],u) for n in a.order}; a.hipoff=L[i0][1].lerp(L[i0+1][1],u); a._c={}; a._foot={}
    a.clip=clip; a.base=(dict(a.clips['idle'][0][0]),a.clips['idle'][0][1].copy()) if 'idle' in a.clips else None; a.reset(); return a
WALK=None
def walk(a,t,speed=1.0,like=13):
    """walking cycle for Joe or Yuna, borrowed from the approved background walk (about 1.05 m/s at speed 1). Move him yourself with place()."""
    global WALK
    if WALK is None: w=npc(like); w.show(False); w.rig.hide_render=True; WALK=w
    w=WALK; w.clip('walk',t,speed); a.reset()
    a.hipoff=w.hipoff.copy(); a._c={}
    for b in ('hips','spine','spine1','chest','neck','head')+tuple(s+x for s in 'LR' for x in ('sho','arm','fore','hand','thigh','shin','foot','toe')):
        if a.kind=='yuna' and ('arm' in b or 'fore' in b or 'hand' in b or 'sho' in b):
            if 'sho' in b or 'hand' in b: continue
            a.aim(b,(w.M(b).to_3x3()@Vector((0,1,0)))); continue
        a.set3(b,w.delta(b)@a.rest[a.nm(b)])
def yuna(outfit='lace'):
    """Yuna. outfit: lace (with bag on her left forearm; call y.bag(False) to hide it) | gown. Face keys: smile.L/R cheek.L/R blink.L/R brow_up.L/R squint.L/R lip_seal lip_round mouth_neutral lip_lower_down lip_upper_up …"""
    c=_load(f'{K}/chars/yuna_{outfit}_fk.blend',['YUNA'])[0][0]; rig=next(o for o in c.all_objects if o.type=='ARMATURE'); a=Actor(rig,[o for o in c.all_objects if o.type=='MESH'],'yuna')
    for o in a.meshes:
        if o.name.startswith('Yuna_Face') or 'Eye_' in o.name or 'Teeth' in o.name or 'Tongue' in o.name: o.hide_render=False
    a.reset()
    for sd,k in (('L',1),('R',-1)): a.aim(sd+'arm',(k*.20,.04,-1)); a.aim(sd+'fore',(k*.10,-.22,-1)); a.aim(sd+'hand',(k*.02,-.15,-1)); a.fingers(sd,.18)
    if outfit=='lace' or True:                                     # flat shoes: feet were modelled for heels
        z=.045 if outfit=='lace' else .045
    a.base=(dict(a.Q),a.hipoff.copy())
    def bag(on):
        for o in a.meshes:
            if o.name.startswith('Bag_'): o['ep3_hidden']=not on; o.hide_render=not on
    a.bag=bag; a.reset(); return a
def newborn():
    """the approved newborn (swaddled, hood). Origin = point under the bundle's middle; he lies/stands along +Z with his face to -Y at this scale 1 = Joe's head size. Returns Baby: .place(matrix, scale) .face(...)"""
    obs=_load(f'{AP}/newborn_v3.blend',objs=('Baby_Collar','Baby_FlapA','Baby_FlapB','Baby_Hood','Baby_Wrap','Eyes','Face','Hair','Mouth','Joe_Rig'))[1]; e=link(bpy.data.objects.new('Newborn',None)); ms=[]
    for o in obs:
        if o.type=='ARMATURE': continue
        for m in list(o.modifiers):
            if m.type=='ARMATURE': o.modifiers.remove(m)
        w=o.matrix_world.copy(); o.parent=e; o.matrix_parent_inverse=Matrix(); o.matrix_basis=Matrix.Translation((0,0,-1.30))@w; ms.append(o)
    class Baby: pass
    b=Baby(); b.meshes=ms; b.empty=e; b.F={}
    def place(m,scale=.52): e.matrix_world=(m if isinstance(m,Matrix) else Matrix.Translation(m))@Matrix.Scale(scale,4)
    def face(**k): b.F.update(k)
    def apply():
        for o in ms:
            if o.type=='MESH' and o.data.shape_keys:
                for kb in o.data.shape_keys.key_blocks[1:]: v=b.F.get(kb.name,0); m=OVER if kb.name.startswith(('BROW','MOUTH_','SMILE','SNEER')) else 1; kb.slider_max=max(kb.slider_max,m); kb.value=min(m,max(0,b.F.get('JAW_OPEN',0) if kb.name=='JAW_OPEN_TEETH' else v))
    b.place=place; b.face=face; b.apply=apply; b.reset=lambda: b.F.clear(); b.show=lambda on=True:[setattr(o,'hide_render',not on) for o in ms]; return b
OVER=2.2     # brow and mouth-shift keys may go past 1 for comedy
# expressions everyone must use, so the callback reads
SIGNATURE=dict(BROW_INNER_UP_L=1.15,BROW_UP_L=1.0,BROW_DOWN_R=1.4,SQUINT_R=.8,MOUTH_SHIFT_R=1.9,MOUTH_FROWN_R=.85,LIP_PRESS=.6)     # shot 02, 29 (baby: add MOUTH_CROOK=1), 30
if os.environ.get('EP3_SIG'): SIGNATURE=json.loads(os.environ['EP3_SIG'])
SMIRK=dict(BROW_INNER_UP_L=.8,BROW_UP_L=.9,BROW_DOWN_R=.8,SQUINT_R=.6,SQUINT_L=.4,SMILE_R=1,SMILE_L=.1)                            # shot 22, 23
SMILE=dict(SMILE_L=.8,SMILE_R=.8,SQUINT_L=.3,SQUINT_R=.3); LAUGH=dict(SMILE_L=1,SMILE_R=1,JAW_OPEN=.38,LIPS_PART=.5,SQUINT_L=.7,SQUINT_R=.7,BROW_UP_L=.3,BROW_UP_R=.3)
CLENCH=dict(LIP_PRESS=.9,BROW_DOWN_L=.55,BROW_DOWN_R=.55,SQUINT_L=.45,SQUINT_R=.45); WORRY=dict(BROW_INNER_UP_L=.9,BROW_INNER_UP_R=.9,MOUTH_FROWN_L=.5,MOUTH_FROWN_R=.5); YUNA_SMILE={'smile.L':.75,'smile.R':.75,'cheek.L':.5,'cheek.R':.5,'squint.L':.15,'squint.R':.15,'lip_seal':1}
YUNA_LAUGH={'smile.L':1,'smile.R':1,'cheek.L':.8,'cheek.R':.8,'squint.L':.45,'squint.R':.45,'lip_upper_up':.35,'lip_lower_down':.45}
def mix(a,b,t): return {k:a.get(k,0)*(1-t)+b.get(k,0)*t for k in set(a)|set(b)}
# ------------------------------------------------------------------ camera
def camera():
    c=bpy.data.cameras.new('cam'); c.sensor_fit='VERTICAL'; c.sensor_height=36; c.clip_start=.02; c.clip_end=400; o=link(bpy.data.objects.new('cam',c)); sc.camera=o; return o
def cam(pos,aim,mm,roll=0,focus=None,fstop=None):
    """mm = GUIDE lens from the camera plan. focus = world point, fstop e.g. 1.2 for a visible blur."""
    o=sc.camera or camera(); o.location=pos; q=(Vector(aim)-Vector(pos)).to_track_quat('-Z','Y'); o.rotation_mode='QUATERNION'; o.rotation_quaternion=q@Quaternion((0,0,1),D2(roll)); c=o.data; c.lens=guide(mm); c.dof.use_dof=bool(focus is not None and fstop)
    if c.dof.use_dof: c.dof.focus_distance=max(.05,(o.matrix_basis.inverted()@Vector(focus)).length if False else abs((q.inverted()@(Vector(focus)-Vector(pos))).z)); c.dof.aperture_fstop=fstop
def dist_for(height,mm): return height*guide(mm)/36                                            # camera distance that shows `height` metres top to bottom
# ------------------------------------------------------------------ render
def setup(w,samples,threads=2):
    r=sc.render; c=sc.cycles; r.engine='CYCLES'; r.resolution_x=w; r.resolution_y=w*16//9; r.resolution_percentage=100; c.samples=samples; c.use_adaptive_sampling=False; c.use_denoising=True; c.denoising_quality='FAST'; c.max_bounces=c.diffuse_bounces=c.glossy_bounces=c.transmission_bounces=_STATE.get('bounces',1); c.transparent_max_bounces=8; c.caustics_reflective=c.caustics_refractive=False; c.use_light_tree=False
    r.use_persistent_data=True; r.threads_mode='FIXED'; r.threads=threads; r.use_compositing=False; r.film_transparent=False; r.image_settings.file_format='PNG'; r.image_settings.compression=15
def main(shot,seconds,build,pose):
    """python shot_X.py                      -> 3 test stills (first, middle, last), 270 px wide
       python shot_X.py --at 0,.5,1.2       -> stills at those seconds      --w 360 --s 8
       python shot_X.py --range 0-45 --step 1 --out DIR --w 540 --s 6      -> numbered frames (resumes)"""
    p=argparse.ArgumentParser(); p.add_argument('--at'); p.add_argument('--range'); p.add_argument('--step',type=int,default=1); p.add_argument('--out',default=f'{K}/shots/out/{shot}'); p.add_argument('--w',type=int,default=270); p.add_argument('--s',type=int,default=6); p.add_argument('--threads',type=int,default=2); a=p.parse_args()
    N=int(round(seconds*30)); os.makedirs(a.out,exist_ok=True); build(); setup(a.w,a.s,a.threads)
    if a.range: x,y=map(int,a.range.split('-')); F=[f for f in range(x,min(y,N-1)+1) if f%a.step==0]; nm=lambda f:f'{a.out}/f{f:04d}.png'
    else: T=[float(v) for v in a.at.split(',')] if a.at else [0,seconds/2,seconds-1/30]; F=[v*30 for v in T]; nm=lambda f:f'{a.out}/t{f/30:05.2f}.png'
    for f in F:
        if a.range and os.path.exists(nm(f)): continue
        t0=time.time(); pose(f/30); bpy.context.view_layer.update(); tmp=f'{a.out}/.tmp{os.getpid()}.png'; sc.render.filepath=tmp; bpy.ops.render.render(write_still=True); os.replace(tmp,nm(f)); print('F',shot,round(f/30,2),round(time.time()-t0,1),nm(f),flush=True)
    if not a.range:
        from PIL import Image
        im=[Image.open(nm(f)).convert('RGB') for f in F]; W=Image.new('RGB',(sum(i.width for i in im)+6*(len(im)-1),im[0].height)); x=0
        for i in im: W.paste(i,(x,0)); x+=i.width+6
        W.save(f'{a.out}/strip.png'); print('STRIP',f'{a.out}/strip.png')

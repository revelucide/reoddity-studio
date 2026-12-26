"""Anatomy and visual consistency checks on the real, posed scene (Blender). Works for any scene with rigged characters:
the Stage 6 engine's compiled scenes and hand-directed shots. It measures what the camera sees, not what the plan says.
  A=Inspector(scene, bodies)      bodies = [Body(name, rig, meshes)] or find_bodies(scene)
  A.pose_frame(f)                 cheap, every frame: joint limits, jumps, sliding feet
  A.look_frame(f)                 mesh level, sampled frames: grips, limbs through things, skin through clothes, cut hands and faces, caption over face
  A.report()                      findings joined over frames, worst first
Levels: FAIL blocks a release, LOOK must be seen by a person or by Claude at full size."""
import math,re
import bpy
import numpy as np
from mathutils import Vector,Matrix,Quaternion
from mathutils.bvhtree import BVHTree
import os
DEBUG=os.environ.get('ANAT_DEBUG')
VERSION='1.1.1'
LIM=dict(wrist_bend=85,wrist_twist=78,total_twist=115,elbow_max=152,hinge_back=9,hinge_side=24,knee_max=158,neck_yaw=78,neck_pitch=62,finger_max=112,finger_back=28,finger_side=30,
         jump_deg=24,jump_ratio=3.2,slide_m=.006,foot_gap=.03,foot_sink=.02,grip_touch=.007,grip_far=.016,palm_near=.034,through=.006,through_limb=.012,min_px=.0012,skin_px=.0009,skin_cover=.03)
FIN=('Thumb','Index','Middle','Ring','Pinky')
def _maps():
    m={'hips':'Hips','chest':'Spine2','neck':'Neck','head':'Head'}
    for s,w in (('L','Left'),('R','Right')):
        for a,b in (('sho','Shoulder'),('arm','Arm'),('fore','ForeArm'),('hand','Hand'),('thigh','UpLeg'),('shin','Leg'),('foot','Foot'),('toe','ToeBase')): m[s+a]=w+b
        for f in FIN:
            for k in (1,2,3): m[f'{s}{f}{k}']=f'{w}Hand{f}{k}'
    mix={k:'mixamorig:'+v for k,v in m.items()}
    y={'hips':'DEF-spine','chest':'DEF-spine.003','neck':'DEF-spine.004','head':'DEF-spine.006'}
    for s in 'LR':
        for a,b in (('sho','shoulder'),('arm','upper_arm'),('fore','forearm'),('hand','hand'),('thigh','thigh'),('shin','shin'),('foot','foot'),('toe','toe')): y[s+a]=f'DEF-{b}.{s}'
        for f in FIN:
            for k in (1,2,3): y[f'{s}{f}{k}']=f"DEF-{'thumb' if f=='Thumb' else 'f_'+f.lower()}.0{k}.{s}"
    return [mix,m,y]
MAPS=_maps()
def ang(a,b): return math.degrees(a.angle(b)) if a.length>1e-9 and b.length>1e-9 else 0.
class Body:
    def __init__(s,name,rig,meshes):
        s.name=name; s.rig=rig; s.meshes=[o for o in meshes if o.type=='MESH']; B=rig.data.bones
        s.n=next((m for m in MAPS if m['Lhand'] in B and m['Lthigh'] in B),None)
        if s.n is None: raise ValueError(f'{name}: unknown skeleton')
        s.n={k:v for k,v in s.n.items() if v in B}; s.rest={k:B[v].matrix_local.copy() for k,v in s.n.items()}
        s.group={}                                                    # mesh -> body part per vertex (-1 none). parts below
        inv={v:k for k,v in s.n.items()}
        for o in s.meshes:
            g=[inv.get(v.name) or s._near(v.name) for v in o.vertex_groups]; a=np.full(len(o.data.vertices),-1,int)
            for i,v in enumerate(o.data.vertices):
                b=max(v.groups,key=lambda e:e.weight,default=None)
                if b is not None and b.group<len(g) and g[b.group]: a[i]=PART.get(g[b.group],-1)
            s.group[o.name]=a
        h=[(o,int((s.group[o.name]>=PART['LThumb1']).sum())) for o in s.meshes]; s.skin=[o for o,k in h if k>60]
        s.face=[o for o in s.meshes if o.data.shape_keys and len(o.data.shape_keys.key_blocks)>12 and (s.group[o.name]==PART['head']).mean()>.5]
        s.cover={}
    def _near(s,n):
        """twist and helper bones count for the limb they sit on"""
        q=n.lower(); sd='L' if re.search(r'(left|\.l\b|_l\b|\.l\.)',q) else 'R' if re.search(r'(right|\.r\b|_r\b|\.r\.)',q) else None
        if sd:
            for k,v in (('forearm','fore'),('upper_arm','arm'),('hand','hand'),('palm','hand'),('thigh','thigh'),('upleg','thigh'),('shin','shin'),('foot','foot'),('toe','toe'),('shoulder','sho')):
                if k in q: return sd+v
        if any(k in q for k in ('head','face','jaw','lip','brow','lid','cheek','nose','eye','ear','chin','teeth','tongue')): return 'head'
        if 'neck' in q: return 'neck'
        if 'spine' in q or 'breast' in q or 'chest' in q: return 'chest'
        if 'hip' in q or 'pelvis' in q: return 'hips'
PN=['hips','chest','neck','head']+[s+b for s in 'LR' for b in ('sho','arm','fore','hand','thigh','shin','foot','toe')]
PN+=[f'{s}{f}{k}' for s in 'LR' for f in FIN for k in (1,2,3)]; PART={n:i for i,n in enumerate(PN)}
HAND={s:np.array([PART[s+'hand']]+[PART[f'{s}{f}{k}'] for f in FIN for k in (1,2,3)]) for s in 'LR'}
def find_bodies(scene):
    out=[]
    for r in scene.objects:
        if r.type!='ARMATURE': continue
        ms=[o for o in scene.objects if o.type=='MESH' and any(m.type=='ARMATURE' and m.object==r for m in o.modifiers)]
        try: b=Body(r.name,r,ms)
        except ValueError: continue
        if ms: out.append(b)
    return out
class Inspector:
    def __init__(s,scene,bodies,grid=108,captions=None,waive=()):
        s.sc=scene; s.bodies=bodies; s.W=grid; s.H=round(grid*scene.render.resolution_y/scene.render.resolution_x); s.F=[]; s.P={b.name:[] for b in bodies}; s.captions=captions or []; s.waive=waive; s.own={o.name:b for b in bodies for o in b.meshes}; s.crops=[]; s.seen_hands={}
        s.vis={}; s._side={}; s.on={}; s.cams={}; s.where={}
    # ---------------------------------------------------------------- every frame
    def add(s,f,level,kind,who,value,text): s.F.append(dict(frame=f,level=level,kind=kind,who=who,value=round(float(value),4),text=text))
    def joints(s,b):
        """relative rotation of each joint against its rest: (bend degrees, twist degrees, direction of the bent child axis in the parent's rest frame)"""
        M={k:b.rig.pose.bones[v].matrix for k,v in b.n.items()}; J={}
        def rel(p,c):
            A=(b.rest[p].to_3x3().inverted()@b.rest[c].to_3x3()); Bm=(M[p].to_3x3().normalized().inverted()@M[c].to_3x3().normalized()); q=(A.normalized().inverted()@Bm).to_quaternion(); y=q@Vector((0,1,0)); bend=ang(Vector((0,1,0)),y); tw=2*math.degrees(math.atan2(q.y,q.w)); tw=(tw+180)%360-180; return bend,tw,y,A
        return M,rel
    def pose_frame(s,f):
        c=s.sc.camera; s.cams[f]=(c.matrix_world.translation.copy(),c.matrix_world.to_quaternion(),c.data.lens); fr=c.data.view_frame(scene=s.sc); I=c.matrix_world.normalized().inverted(); z=-fr[0].z; hw,hh=max(abs(v.x) for v in fr),max(abs(v.y) for v in fr)
        for b in s.bodies:
            for sd in 'LR': q=I@(b.rig.matrix_world@b.rig.pose.bones[b.n[sd+'hand']].matrix.translation); s.on[(b.name,sd,f)]=q.z<0 and abs(q.x/q.z*z)<hw*.98 and abs(q.y/q.z*z)<hh*.98
        for b in s.bodies:
            if all(o.hide_render for o in b.meshes): s.P[b.name].append(None); continue
            M,rel=s.joints(b); W=b.rig.matrix_world; k0=W.to_scale().x
            for sd in 'LR':
                bend,tw,y,_=rel(sd+'fore',sd+'hand')
                if bend>LIM['wrist_bend']: s.add(f,'FAIL','wrist bent too far',f'{b.name} {sd}',bend,f'{bend:.0f} deg (limit {LIM["wrist_bend"]})')
                if abs(tw)>LIM['wrist_twist']: s.add(f,'FAIL','wrist twisted too far',f'{b.name} {sd}',abs(tw),f'{abs(tw):.0f} deg between forearm and hand (limit {LIM["wrist_twist"]})')
                tf=rel(sd+'arm',sd+'fore')[1]
                if abs(tw+tf)>LIM['total_twist']: s.add(f,'FAIL','wrist turned further than an arm can',f'{b.name} {sd}',abs(tw+tf),f'{abs(tw+tf):.0f} deg from elbow to hand (limit {LIM["total_twist"]})')
                for a,c,e,mx,nm in ((sd+'arm',sd+'fore',sd+'hand',LIM['elbow_max'],'elbow'),(sd+'thigh',sd+'shin',sd+'foot',LIM['knee_max'],'knee')):
                    A,B,C=[M[x].translation for x in (a,c,e)]; u,v=(B-A).normalized(),(C-B).normalized(); d=ang(u,v)
                    if d>mx: s.add(f,'FAIL',f'{nm} folded too far',f'{b.name} {sd}',d,f'{d:.0f} deg (limit {mx})')
                    # which way does it bend? front of the limb from the upper bone's own turned rest frame
                    R=M[a].to_3x3().normalized()@b.rest[a].to_3x3().normalized().inverted(); fr=R@Vector((0,-1,0)); bk=v-u*v.dot(u); w=bk.dot(fr)*(1 if nm=='elbow' else -1)
                    if nm=='knee' and d>LIM['hinge_back'] and w<-math.sin(math.radians(LIM['hinge_back'])): s.add(f,'FAIL','knee bends backwards',f'{b.name} {sd}',d,f'{d:.0f} deg the wrong way')
                for j,mx in ((1,72),(2,62),(3,88)):
                    c=f'{sd}Thumb{j}'; p=sd+'hand' if j==1 else f'{sd}Thumb{j-1}'
                    if c in b.n:
                        bend=rel(p,c)[0]
                        if bend>mx: s.add(f,'FAIL','thumb bent too far',f'{b.name} {sd} Thumb',bend,f'joint {j}: {bend:.0f} deg (limit {mx})')
                for fn in FIN[1:]:
                    for j in (1,2,3):
                        c=f'{sd}{fn}{j}'; p=sd+'hand' if j==1 else f'{sd}{fn}{j-1}'
                        if c not in b.n or p not in b.n: continue
                        bend,tw,y,A=rel(p,c)
                        if bend<LIM['finger_back']: continue
                        ax=s.curl_axis(b,sd,c); n=(b.rest[c].to_3x3().normalized()@y); y0=b.rest[c].to_3x3().normalized()@Vector((0,1,0)); cr=y0.cross(n); flex=cr.normalized().dot(ax) if cr.length>1e-6 else 1
                        if flex<-.6: s.add(f,'FAIL','finger bends backwards',f'{b.name} {sd} {fn}',bend,f'{bend:.0f} deg')
                        elif bend>LIM['finger_max']: s.add(f,'FAIL','finger folded too far',f'{b.name} {sd} {fn}',bend,f'{bend:.0f} deg')
                        elif abs(flex)<.6 and bend*math.sqrt(1-flex*flex)>LIM['finger_side']: s.add(f,'FAIL','finger bends sideways',f'{b.name} {sd} {fn}',bend,f'{bend:.0f} deg')
            C=M['chest'].to_3x3().normalized()@b.rest['chest'].to_3x3().normalized().inverted(); Hh=M['head'].to_3x3().normalized()@b.rest['head'].to_3x3().normalized().inverted(); d=C.inverted()@Hh@Vector((0,-1,0)); yw=math.degrees(math.atan2(d.x,-d.y)); pt=math.degrees(math.asin(max(-1,min(1,d.z))))
            if abs(yw)>LIM['neck_yaw']: s.add(f,'FAIL','head turned too far',b.name,abs(yw),f'{abs(yw):.0f} deg against the chest (limit {LIM["neck_yaw"]})')
            if abs(pt)>LIM['neck_pitch']: s.add(f,'FAIL','head tipped too far',b.name,abs(pt),f'{abs(pt):.0f} deg')
            s.P[b.name].append(dict(f=f,q={k:M[k].to_quaternion() for k in ('hips','chest','head','Larm','Lfore','Lhand','Rarm','Rfore','Rhand','Lthigh','Lshin','Rthigh','Rshin') if k in M},p={k:W@M[k].translation for k in ('hips','head','Lhand','Rhand','Lfoot','Rfoot','Ltoe','Rtoe') if k in M}))
    def curl_axis(s,b,sd,c):
        """axis that closes this finger into the palm (rest space)"""
        w=b.rest[sd+'hand'].translation; m=b.rest[sd+'Middle1'].translation; i=b.rest[sd+'Index1'].translation; p=b.rest[sd+'Pinky1'].translation; f=(m-w).normalized(); pn=f.cross(i-p).normalized(); pn=pn if pn.x*(1 if sd=='L' else -1)<0 else -pn; return f.cross(pn).normalized()
    def motion(s):
        for b in s.bodies:
            L=s.P[b.name]
            for k in ('head','Larm','Lfore','Lhand','Rarm','Rfore','Rhand','Lthigh','Lshin','Rthigh','Rshin','chest','hips'):
                D=[None if not (x and y and k in x['q'] and y['f']-x['f']==1) else math.degrees(x['q'][k].rotation_difference(y['q'][k]).angle) for x,y in zip(L,L[1:])]; D=[None if d is None else min(d,360-d) for d in D]
                for i,d in enumerate(D):
                    if d is None or d<LIM['jump_deg']: continue
                    nb=[D[j] for j in (i-2,i-1,i+1,i+2) if 0<=j<len(D) and D[j] is not None]
                    if len(nb)>1 and d>LIM['jump_ratio']*max(1.5,sorted(nb)[-1]): s.add(L[i+1]['f'],'LOOK','body part jumps in one frame',f'{b.name} {k}',d,f'{d:.0f} deg in one frame')
            for sd in 'LR':
                run=0;tot=0
                for x,y in zip(L,L[1:]):
                    if not(x and y and y['f']-x['f']==1): run=tot=0; continue
                    a,c=x['p'][sd+'foot'],y['p'][sd+'foot']; ta,tc=x['p'].get(sd+'toe',a),y['p'].get(sd+'toe',c); d=min(math.hypot(a.x-c.x,a.y-c.y),math.hypot(ta.x-tc.x,ta.y-tc.y)); flat=abs(a.z-c.z)<.0015 and abs(ta.z-tc.z)<.0015
                    if flat and d>LIM['slide_m']/2: run+=1; tot+=d
                    else: run=tot=0
                    if run>=4 and tot>.05: s.add(y['f'],'LOOK','foot slides on the floor',f'{b.name} {sd}',tot,f'{tot*100:.0f} cm'); run=tot=0
    # ---------------------------------------------------------------- sampled frames
    def begin(s):
        """viewport visibility follows render visibility, so rays see what the renderer sees"""
        for o in s.sc.objects:
            o.hide_viewport=o.hide_render
            if o.hide_get(): o.hide_set(False)
        s.clear={m.name for m in bpy.data.materials if s._clear(m)}
    def _clear(s,m):
        if not m.node_tree: return False
        b=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if b is None: return any(n.type in('BSDF_TRANSPARENT',) for n in m.node_tree.nodes) and not any(n.type=='EMISSION' for n in m.node_tree.nodes)
        a=b.inputs['Alpha']; return (a.is_linked and 'hair' not in m.name.lower() and 'face' not in m.name.lower() and 'skin' not in m.name.lower()) or a.default_value<.5 or b.inputs['Transmission Weight'].default_value>.5
    def rays(s,dg,x0,x1,y0,y1,nx,ny):
        """first solid thing under each point of a screen window (0..1, y down): (object, face, distance) or None"""
        c=s.sc.camera; ce=c.evaluated_get(dg); M=ce.matrix_world.normalized(); fr=[v for v in ce.data.view_frame(scene=s.sc)]; xs=[v.x for v in fr]; ys=[v.y for v in fr]; z=fr[0].z; O=M.translation; R3=M.to_3x3(); out=[None]*(nx*ny); cs=c.data.clip_start
        for j in range(ny):
            v=y0+(y1-y0)*(j+.5)/ny
            for i in range(nx):
                u=x0+(x1-x0)*(i+.5)/nx; d=(R3@Vector((min(xs)+(max(xs)-min(xs))*u,max(ys)-(max(ys)-min(ys))*v,z))).normalized(); o=O+d*cs; far=0
                for _ in range(6):
                    h,p,n,fi,ob,mx=s.sc.ray_cast(dg,o,d)
                    if not h: break
                    far=(p-O).length; ms=ob.data.materials if ob.type=='MESH' else (); mi=ob.data.polygons[fi].material_index if ob.type=='MESH' and fi<len(ob.data.polygons) else 0
                    if ms and mi<len(ms) and ms[mi] and ms[mi].name in s.clear: o=p+d*1e-4; continue
                    out[j*nx+i]=(ob.name,fi,far); break
        return out
    def project(s,dg,P):
        c=s.sc.camera.evaluated_get(dg); M=np.array(c.matrix_world.normalized().inverted()); fr=c.data.view_frame(scene=s.sc); z=-fr[0].z; hw=max(abs(v.x) for v in fr); hh=max(abs(v.y) for v in fr); Q=P@M[:3,:3].T+M[:3,3]; d=np.maximum(-Q[:,2],1e-6); return np.stack([.5+Q[:,0]/d*z/(2*hw),.5-Q[:,1]/d*z/(2*hh),-Q[:,2]],1)
    def geo(s,dg,o):
        """evaluated world vertices, part per vertex (only when the topology is unchanged), triangle tree in world space"""
        if o.name in s._g: return s._g[o.name]
        e=o.evaluated_get(dg); m=e.to_mesh(); n=len(m.vertices); v=np.empty(n*3,'f'); m.vertices.foreach_get('co',v); v=v.reshape(-1,3); W=np.array(e.matrix_world); w=v@W[:3,:3].T+W[:3,3]; b=s.own.get(o.name); g=b.group[o.name] if b and len(b.group[o.name])==n else None
        if b and g is None: g=s.parts_eval(b,o,m)
        t=BVHTree.FromObject(o,dg); r=dict(s=s.side(o.name,v,t),v=w,g=g,t=t,W=e.matrix_world.copy(),I=e.matrix_world.inverted(),lo=w.min(0) if n else np.zeros(3),hi=w.max(0) if n else np.zeros(3),pv=[tuple(p.vertices) for p in m.polygons] if b else None,k=e.matrix_world.to_scale().x); e.to_mesh_clear(); s._g[o.name]=r; return r
    def side(s,name,v,t):
        """-1 when a mesh has its faces pointing inwards"""
        if name not in s._side:
            k=0
            if len(v):
                a,b=v.min(0),v.max(0); c=(a+b)/2
                for x in (0,1):
                    for y in (0,1):
                        for z in (0,1):
                            q=Vector(c+(np.array([a,b])[[x,y,z],[0,1,2]]-c)*4+1e-4); loc,n,i,d=t.find_nearest(q)
                            if loc is not None: k+=1 if (q-loc).dot(n)>=0 else -1
            s._side[name]=1 if k>=0 else -1
        return s._side[name]
    def parts_eval(s,b,o,m):
        """a modifier changed the vertex count (mask, subdivision): read the part from the evaluated deform layer"""
        inv={v:k for k,v in b.n.items()}; g=[inv.get(v.name) or b._near(v.name) for v in o.vertex_groups]; a=np.full(len(m.vertices),-1,int)
        for i,v in enumerate(m.vertices):
            q=max(v.groups,key=lambda e:e.weight,default=None)
            if q is not None and q.group<len(g) and g[q.group]: a[i]=PART.get(g[q.group],-1)
        return a
    def near(s,g,p,lim):
        """signed distance of a world point to a mesh: negative = behind the nearest surface"""
        q=g['I']@Vector(p); loc,n,i,d=g['t'].find_nearest(q,lim/g['k'])
        if loc is None: return None
        w=g['W']@loc; v=Vector(p)-w; d=v.length; return -d if (q-loc).dot(n)*g['s']<0 else d
    def inside(s,g,p):
        """odd number of walls in at least 4 of 5 directions = really inside a closed shape"""
        q=g['I']@Vector(p); k=0
        for d in ((.31,.52,.80),(-.71,.23,.66),(.12,-.88,-.46),(.9,-.1,.42),(-.35,-.41,-.84)):
            d=Vector(d).normalized(); o=q.copy(); n=0
            for _ in range(24):
                h,_n,_i,_d=g['t'].ray_cast(o,d)
                if h is None: break
                n+=1; o=h+d*1e-5
            k+=n&1
        return k>=4
    def learn_cover(s,dg_get):
        """which skin is under clothes when the body stands in its rest pose"""
        for b in s.bodies:
            keep=b.rig.data.pose_position; b.rig.data.pose_position='REST'; bpy.context.view_layer.update(); dg=dg_get(); s._g={}; cl=[o for o in b.meshes if o not in b.skin and o not in b.face and not o.hide_render and not re.search('hair|eye|teeth|tongue|mouth|lash|brow|bag',o.name,re.I)]; T=[s.geo(dg,o) for o in cl]
            for o in b.meshes:
                if o.hide_render or not (o in b.skin or o in b.face or re.search('leg|body|skin',o.name,re.I)) or o in cl and o not in b.skin: continue
                g=s.geo(dg,o); e=o.evaluated_get(dg); m=e.to_mesh(); N=np.empty(len(m.vertices)*3,'f'); m.vertices.foreach_get('normal',N); N=N.reshape(-1,3); R=np.array(e.matrix_world.to_3x3().normalized()); N=N@R.T; e.to_mesh_clear(); cov=np.zeros(len(g['v']),bool)
                for i,(p,n) in enumerate(zip(g['v'],N)):
                    if g['g'] is not None and (g['g'][i]>=PART['LThumb1'] or PN[g['g'][i]] in('Lhand','Rhand','head')): continue
                    for t in T:
                        if (p<t['lo']-.03).any() or (p>t['hi']+.03).any(): continue
                        I=t['I']; q=I@Vector(p); d=(I.to_3x3()@Vector(n)).normalized(); h=t['t'].ray_cast(q,d,LIM['skin_cover']/t['k'])
                        if h[0] is not None: cov[i]=True; break
                # stay clear of hems: a vertex counts only if all its neighbours are covered too
                edge=np.zeros(len(cov),bool)
                for _ in range(3):
                    edge[:]=False
                    for pv in g['pv']:
                        c=[cov[i] for i in pv]
                        if not all(c): edge[list(pv)]=True
                    cov&=~edge
                b.cover[o.name]=cov
            b.rig.data.pose_position=keep
        bpy.context.view_layer.update(); s._g={}
    def look_frame(s,f):
        bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); s._g={}; G=s.rays(dg,0,1,0,1,s.W,s.H); n=len(G); px={}
        for i,h in enumerate(G):
            if h: px.setdefault(h[0],[]).append(i)
        s.last=dict(px={k:len(v)/n for k,v in px.items()}); s.pops(f)
        obs={o.name:o for o in s.sc.objects if o.type in('MESH','CURVE','SURFACE','FONT') and not o.hide_render}
        for b in s.bodies:
            vis=[o for o in b.meshes if o.name in px]
            if not vis: continue
            part=np.zeros(len(PN)); s.vis[(b.name,f)]=part; poke={}; facepx=[]; cap_hit=0; pp={}
            for o in vis:
                g=s.geo(dg,o); cov=b.cover.get(o.name)
                for i in px[o.name]:
                    pv=g['pv'][G[i][1]] if G[i][1]<len(g['pv']) else None
                    if pv is None or g['g'] is None: continue
                    k=g['g'][pv[0]]
                    if k>=0: part[k]+=1                                       # clothes count too: a trousered knee is still a visible knee
                    if o in b.skin or o in b.face or o.name in b.cover:
                        if k>=0: pp.setdefault(k,[]).append(i)
                        if cov is not None and len(cov)==len(g['v']) and all(cov[j] for j in pv): poke.setdefault(PN[k] if k>=0 else '?',[]).append(i)
                    if o in b.face and k==PART['head']: facepx.append(i)
            part/=n
            for k,L in poke.items():
                if len(L)/n>LIM['skin_px']: s.add(f,'LOOK','skin shows through clothes',f'{b.name} {k}',len(L)/n,f'{100*len(L)/n:.2f}% of the picture'); s.crop(f,'skin',b.name,L)
            # face: caption and frame edge
            c=next((c for c in s.captions if c[0]<=f<c[1]),None)
            if facepx and b.face:
                g=s.geo(dg,b.face[0]); hd=np.isin(g['g'],[PART['head']]); Q=s.project(dg,g['v'][hd]); y=np.array([i//s.W for i in facepx])/s.H; ff=len(facepx)/n
                if c is not None:
                    x=np.array([i%s.W for i in facepx])/s.W; k=((y>c[2][1])&(y<c[2][3])&(x>c[2][0])&(x<c[2][2])).sum()/n
                    if k>.0006: s.add(f,'FAIL','caption over a face',b.name,k,f'{100*k:.1f}% of the picture')
                out=((Q[:,0]<0)|(Q[:,0]>1)|(Q[:,1]<0)|(Q[:,1]>1)).mean()
                if .12<out<.9 and ff>.01: s.add(f,'LOOK','face cut by the frame',b.name,out,f'{100*out:.0f}% outside')
            s.feet(dg,f,b,part)
            for sd in 'LR':
                hp=part[HAND[sd]].sum()
                if hp<LIM['min_px']: continue
                L=[i for k in HAND[sd] for i in pp.get(k,[])]
                if not L: continue                                                # only the cuff is in view, no skin
                s.hand(dg,f,b,sd,hp,L,obs)
    def pops(s,f):
        """a thing that fills a good part of the picture in one look and is switched off (not covered, not left) in the next"""
        now=s.last['px']; old=getattr(s,'_old',None); s._old=(f,now)
        if not old or f-old[0]>20: return
        a,c=s.cams.get(old[0]),s.cams.get(f)
        if a and c and (a[0]-c[0]).length>.6: return
        for k,v in old[1].items():
            o=s.sc.objects.get(k)
            if v>.004 and o and o.hide_render: s.add(f,'LOOK','object vanishes during the shot',k,v,f'{100*v:.1f}% of the picture at frame {old[0]}')
    def feet(s,dg,f,b,part):
        """standing in the air or sunk into the floor: distance from the lowest point of each visible foot to the first surface under it"""
        G={}
        for sd in 'LR':
            if part[PART[sd+'foot']]+part[PART[sd+'toe']]<.0015: continue
            P=[g['v'][np.isin(g['g'],[PART[sd+'foot'],PART[sd+'toe']])] for o in b.meshes if not o.hide_render and (g:=s.geo(dg,o))['g'] is not None and len(g['g'])==len(g['v'])]; P=np.concatenate(P) if P else np.zeros((0,3))
            if not len(P): continue
            z=P[:,2].min(); low=P[P[:,2]<z+.004]; c=Vector(low.mean(0)); o=Vector((c.x,c.y,z+.12)); gap=None
            for _ in range(12):
                h,p,n,i,ob,m=s.sc.ray_cast(dg,o,Vector((0,0,-1)))
                if not h: break
                if s.own.get(ob.name) is b: o=p-Vector((0,0,1e-4)); continue
                gap=z-p.z; break
            if gap is not None: G[sd]=gap
        if len(G)==2 and min(G.values())>LIM['foot_gap']: s.add(f,'LOOK','both feet off the ground',b.name,min(G.values()),f'{min(G.values())*100:.0f} cm')
        for sd,g in G.items():
            if g<-LIM['foot_sink']: s.add(f,'LOOK','foot sinks into the ground',f'{b.name} {sd}',-g,f'{-g*100:.1f} cm')
    def crop(s,f,kind,who,L):
        x=[i%s.W for i in L]; y=[i//s.W for i in L]; s.crops.append(dict(frame=f,kind=kind,who=who,box=[min(x)/s.W,min(y)/s.H,(max(x)+1)/s.W,(max(y)+1)/s.H],px=len(L)))
    def hand(s,dg,f,b,sd,hp,L,obs):
        who=f'{b.name} {sd}'; s.crop(f,'hand',who,L); V=[];Gp=[]
        for o in b.skin:
            if o.hide_render: continue
            g=s.geo(dg,o); k=np.isin(g['g'],HAND[sd]); V.append(g['v'][k]); Gp.append(g['g'][k])
        if not V: return
        V=np.concatenate(V); Gp=np.concatenate(Gp); Q=s.project(dg,V); out=((Q[:,0]<0)|(Q[:,0]>1)|(Q[:,1]<0)|(Q[:,1]>1)).mean()
        if .15<out<.9 and hp>.004: s.add(f,'LOOK','hand cut by the frame',who,out,f'{100*out:.0f}% outside')
        lo,hi=V.min(0)-.03,V.max(0)+.03; M=b.rig.matrix_world@b.rig.pose.bones[b.n[sd+'hand']].matrix; R=(M.to_3x3().normalized()@b.rest[sd+'hand'].to_3x3().normalized().inverted())
        w=b.rest[sd+'hand'].translation; m=b.rest[sd+'Middle1'].translation; ff=(m-w).normalized(); pn=ff.cross(b.rest[sd+'Index1'].translation-b.rest[sd+'Pinky1'].translation).normalized(); pn=pn if pn.x*(1 if sd=='L' else -1)<0 else -pn; k0=b.rig.matrix_world.to_scale().x; palm=M.translation+R@ff*(m-w).length*.62*k0+R@pn*.012*k0; pn=R@pn
        W4=b.rig.matrix_world; PB=b.rig.pose.bones; bones={}
        for k in [sd+'fore',sd+'hand']+[f'{sd}{fn}{j}' for fn in FIN for j in (1,2,3)]:
            if k in b.n:
                q=PB[b.n[k]]; m1=b.n.get(sd+'Middle1'); tl=PB[m1].head-q.head if k==sd+'hand' and m1 else (q.tail-q.head)*(.55 if k.endswith('3') else 1);      # an imported hand bone's own tail points anywhere: use wrist to middle knuckle
                bones[k]=(W4@q.head,W4@(q.head+tl))
        S=np.linspace(0,len(V)-1,min(len(V),900)).astype(int); held={}
        for nme,o in obs.items():
            if o in b.skin or re.search('hair|lash|shadow|smoke|glow|beam|confetti|wall|floor|ceil',nme,re.I): continue
            q=o.evaluated_get(dg); bb=np.array([q.matrix_world@Vector(c) for c in q.bound_box]); l2,h2=bb.min(0),bb.max(0)
            if (l2>hi).any() or (h2<lo).any(): continue
            if s.own.get(nme) is b and re.search('sleeve|cuff|shirt|jacket|blazer|coat|gown|dress|band|watch|top',nme,re.I) and False: continue
            g=s.geo(dg,o); size=float(np.max(h2-l2))
            if not len(g['v']): continue
            D=np.array([d if (d:=s.near(g,V[i],.05)) is not None else 1. for i in S]); deep=[(D[j],S[j]) for j in np.where(D<-LIM['through'])[0]]
            worn=s.own.get(nme) is b; deep=[x for x in deep if not (worn and Gp[x[1]]==PART[sd+'hand'] and x[0]>-.012)]; deep.sort(); real=[x for x in deep[:60] if s.inside(g,V[x[1]])]
            if s.own.get(nme) not in (None,b): real=[x for x in real if x[0]<-LIM['through_limb']]
            if len(real)>=4:
                vis=s.seen(dg,[V[x[1]] for x in real[:12]]); s.add(f,'LOOK' if (worn or vis==0) else 'FAIL','hand goes through '+('own clothes or body' if worn else 'an object'),f'{who} / {nme}',-real[0][0],f'{-real[0][0]*1000:.0f} mm deep')
            if (not worn and s.own.get(nme) is None) or o in b.face or re.search('leg|short|trouser|pant|torso|body',nme,re.I):      # a finger bone that crosses a surface is a finger through a thing, however thin it is
                for k,(p0,p1) in bones.items():
                    q0,q1=g['I']@p0,g['I']@p1; dv=q1-q0; h=g['t'].ray_cast(q0,dv.normalized(),dv.length)
                    if h[0] is not None and not re.search('sleeve|cuff|shirt|blazer|jacket|coat|gown|dress|lace',nme,re.I): s.add(f,'FAIL','finger or arm bone passes through an object',f'{who} / {nme}',1,f'{k}')
            if s.own.get(nme) is None and size<.75 and not re.search('band|watch|ring|bracelet|cuff',nme,re.I):
                root=o
                while root.parent and root.parent.type!='ARMATURE': root=root.parent
                e=held.setdefault(root.name,[np.full(len(S),1.),1.,0.]); e[2]=max(e[2],size); s.where.setdefault(root.name,{})[f]=g['v'].mean(0); e[0]=np.minimum(e[0],np.abs(D)); d=s.near(g,palm,.12); e[1]=min(e[1],abs(d) if d is not None else 1.)
        C=[]
        for r,(D,pd,size) in held.items():
            t={fn:float(min([D[j] for j in range(len(S)) if Gp[S[j]] in [PART[f'{sd}{fn}{k}'] for k in (2,3)]] or [1.])) for fn in FIN}; touch=[k for k,v in t.items() if v<LIM['grip_touch']]; off=[k for k,v in t.items() if v>LIM['grip_far']]
            if DEBUG: print('grip',f,who,r,round(pd,3),{k:round(v,3) for k,v in t.items()})
            if not(pd<LIM['palm_near'] or len(touch)>=2 or (size<.35 and pd<.10 and min(t.values())<.05)): continue
            pinch=t['Thumb']<.012 and min(t['Index'],t['Middle'])<.012; rests=len(touch)>=3 or (pd<LIM['palm_near'] and len(off)<2)
            C.append((pinch or (rests and 'Thumb' not in off) or len(touch)>=4,len(touch),-pd,r,t,off))
        for ok,n,_,r,t,off in C: s.seen_hands.setdefault((who,r),[]).append((f,t))
        if C and not any(c[0] for c in C):                                    # one good hold is enough: things lying beside it do not count
            _,n,_,r,t,off=max(C,key=lambda c:c[1:3]); s.add(f,'GRIP','hand does not hold what it carries',f'{who} / {r}',len(off),'not touching: '+', '.join(f'{k} {min(99,v*1000):.0f} mm' for k,v in t.items() if k in off))
    def seen(s,dg,P):
        c=s.sc.camera.evaluated_get(dg).matrix_world.translation; k=0
        for p in P:
            d=Vector(p)-c; h=s.sc.ray_cast(dg,c+d.normalized()*s.sc.camera.data.clip_start,d.normalized(),distance=d.length); k+= (not h[0]) or (h[1]-c).length>d.length-.03
        return k
    # ----------------------------------------------------------------
    def seen_part(s,body,parts,f):
        L=[k for k in s.vis if k[0]==body]; best=min(L,key=lambda k:abs(k[1]-f),default=None)
        if best is None: return 0
        m=abs(best[1]-f); return max(sum(s.vis[k][PART[p]] for p in parts) for k in L if abs(k[1]-f)<=m)
    def keep(s,x):
        """joint findings count only when the camera sees that part; one-frame jumps do not count on a camera cut"""
        k=x['kind']; w=x['who']; b=next((b.name for b in s.bodies if w.startswith(b.name)),None); rest=w[len(b):].split() if b else []; f=x['frame']
        if k.startswith('body part jumps'):
            a,c=s.cams.get(f-1),s.cams.get(f)
            if a and c and ((a[0]-c[0]).length>.25 or abs(a[2]/c[2]-1)>.12 or math.degrees(a[1].rotation_difference(c[1]).angle)>12): return False
            return s.seen_part(b,rest,f)>.0008
        if k.startswith('wrist'): sd=rest[0]; h=s.seen_part(b,[PN[i] for i in HAND[sd]],f); return h>.0008 and s.on.get((b,sd,f),True) and ('bent' in k or s.seen_part(b,[sd+'fore'],f)>.0004)
        if k.startswith('elbow'): return s.seen_part(b,[rest[0]+'fore',rest[0]+'arm'],f)>.001 or s.seen_part(b,[rest[0]+'hand'],f)>.001
        if k.startswith('knee'): return s.seen_part(b,[rest[0]+'shin',rest[0]+'thigh'],f)>.001
        if k.startswith('finger bends') or k.startswith('finger folded') or k.startswith('thumb'): return s.seen_part(b,[f'{rest[0]}{rest[1]}{i}' for i in (1,2,3)],f)>.0003
        if k.startswith('foot'): return s.seen_part(b,[rest[0]+'foot',rest[0]+'toe'],f)>.0005
        if k.startswith('head'): return s.seen_part(b,['head','neck'],f)>.001
        return True
    def report(s,gap=8):
        s.motion(); R={}; s.F=[x for x in s.F if s.keep(x)]
        for x in s.F:
            if x['level']=='GRIP':
                p=s.where.get(x['who'].split(' / ')[1],{}); v=list(p.values()); x['level']='FAIL' if len(v)>1 and max(np.linalg.norm(q-v[0]) for q in v)>.012 else 'LOOK'
        for x in s.F: R.setdefault((x['level'],x['kind'],x['who']),[]).append(x)
        out=[]
        for (l,k,w),L in R.items():
            L.sort(key=lambda x:x['frame']); m=max(L,key=lambda x:x['value']); wv=next((r for a,c,r in s.waive if re.search(a,k) and re.search(c,w)),None); out.append(dict(level=l if not wv else 'WAIVED',kind=k,who=w,frames=[L[0]['frame'],L[-1]['frame']],hits=len(L),worst_frame=m['frame'],worst=m['value'],text=m['text'],reason=wv))
        o={'FAIL':0,'LOOK':1,'WAIVED':2}; out.sort(key=lambda x:(o[x['level']],-x['hits'])); return out

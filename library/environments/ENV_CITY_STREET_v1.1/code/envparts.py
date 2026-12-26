from envkit import *
import envkit as kit
from PIL import Image,ImageDraw,ImageFilter
rnd=random.Random(7); TEX='.'
def hx(c): return tuple(int(P.get(c,c).lstrip('#')[i:i+2],16) for i in(0,2,4))
COL=['terra','mustard','teal','cream','red','blue','sage','plum','terra_s','teal_d','white','pink']
def can(l,c,c2,s=1.): cyl(.033*s,.12*s,(l[0],l[1],l[2]+.06*s),M(c,.35,0,0,0),seg=16,bev=0,name='can'); cyl(.0335*s,.045*s,(l[0],l[1],l[2]+.062*s),M(c2,.4,0,0,0),bev=0,seg=16,name='label'); cyl(.028*s,.004,(l[0],l[1],l[2]+.121*s),M('steel',.3,.9,0,0),seg=16,bev=0,name='lid')
def bottle(l,c,c2,s=1.):
    lathe([(0,0),(.034*s,0),(.036*s,.01*s),(.036*s,.15*s),(.03*s,.18*s),(.014*s,.215*s),(.014*s,.24*s),(0,.24*s)],l,M(c,.15,0,0,0,spec=.5,coat=.5),seg=16,name='bottle'); cyl(.0368*s,.06*s,(l[0],l[1],l[2]+.09*s),M(c2,.5,0,0,0),bev=0,seg=16,name='label'); cyl(.016*s,.022*s,(l[0],l[1],l[2]+.248*s),M(c2,.4,0,0,0),seg=12,bev=0,name='cap')
def jar(l,c,c2,s=1.): lathe([(0,0),(.038*s,0),(.042*s,.008*s),(.042*s,.085*s),(.036*s,.1*s),(0,.1*s)],l,M(c,.2,0,0,0,coat=.4),seg=16,name='jar'); cyl(.039*s,.022*s,(l[0],l[1],l[2]+.11*s),M(c2,.45,0,0,0),seg=16,bev=0,name='lid'); cyl(.0426*s,.045*s,(l[0],l[1],l[2]+.048*s),M('white',.5,0,0,0),seg=16,bev=0)
def carton(l,c,c2,w=.13,d=.05,h=.19,rz=0): box((w,d,h),(l[0],l[1],l[2]+h/2),M(c,.55,0,0,0),(0,0,rz),0,'carton'); o=box((w*1.004,d*1.01,h*.34),(l[0],l[1],l[2]+h*.52),M(c2,.55,0,0,0),(0,0,rz),0,'band'); cyl(h*.13,d*1.02,(l[0],l[1],l[2]+h*.52),M('white' if c2!='white' else c,.55,0,0,0),(90,0,rz),seg=16,bev=0,name='dot')
def bag(l,c,c2,rz=0,s=1.):
    k=('bag',c); me=kit._me.get(k)
    if not me:
        bm=bmesh.new(); bmesh.ops.create_grid(bm,x_segments=7,y_segments=8,size=.5); 
        ex=bmesh.ops.duplicate(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:]); top=[v for v in ex['geom'] if isinstance(v,bmesh.types.BMVert)]; ts=set(top)
        for v in bm.verts:
            x,y=v.co.x*2,v.co.y*2; z=max(0,(1-abs(x)**2.6)*(1-abs(y)**3.2))**.6*.045+.004*math.sin(x*9+y*4)*(1-abs(y)); v.co=(v.co.x*.15*(1-.06*(abs(y)>.99)),-z if v in ts else z,v.co.y*.21+.105)
        bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.0015); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=kit._fin(bm,k,True)
    O(me,l,(rnd.uniform(-6,2),0,rz),M(c,.3,0,0,0,coat=.3),(s,s,s),'bag'); cyl(.042*s,.093*s,(l[0],l[1],l[2]+.115*s),M(c2,.4,0,0,0),(90,0,rz),bev=0,seg=16,name='badge')
def fill(x0,x1,z,place_,kinds,seed=0,depth=2,gap=.012,pal=None):
    """fill a shelf from x0 to x1 with facings; place_(u,v)->world xy, v = depth step"""
    r=random.Random(seed); u=x0; pal=pal or COL
    while u<x1-.05:
        k=r.choice(kinds); c,c2=r.sample(pal,2); n=r.randint(2,5); w={'can':.07,'bottle':.077,'jar':.09,'carton':.135,'bag':.155}[k]
        for i in range(n):
            if u+w>x1: break
            for v in range(depth):
                if r.random()<.04 and v==0: continue
                x,y,rz=place_(u+w/2,v*(w if k in('can','bottle','jar') else .06)); q=rz+r.uniform(-3,3)
                {'can':lambda:can((x,y,z),c,c2),'bottle':lambda:bottle((x,y,z),c,c2),'jar':lambda:jar((x,y,z),c,c2),'carton':lambda:carton((x,y,z),c,c2,rz=q,h=.19),'bag':lambda:bag((x,y,z),c,c2,q)}[k]()
            u+=w+gap*.4
        u+=gap
def plant(l,h=1.1,pot='terra_s',n=16,seed=1,spread=.35,leaf='leaf'):
    r=random.Random(seed); lathe([(0,0),(.13,0),(.17,.26),(.18,.28),(.165,.28),(.155,.25),(0,.24)],l,M(pot,.8),name='pot',scale=(h/1.1,)*3)
    for i in range(n):
        a=i*2.4+r.random()*.5; ln=h*r.uniform(.55,.95); s=spread*r.uniform(.6,1.2); w=.05*h*r.uniform(.8,1.3); m=M(leaf if r.random()<.6 else 'leaf_d',.5,0,0,.08); bm=bmesh.new(); N=9; prev=None
        for j in range(N+1):
            t=j/N; rad=s*t**1.6; z=.24*h/1.1+ln*(t-.35*t*t*(s*2)); wd=w*math.sin(math.pi*min(1,.12+t*.88))**.8; c=Vector((l[0]+rad*math.cos(a),l[1]+rad*math.sin(a),l[2]+z)); si=Vector((-math.sin(a),math.cos(a),0))*wd; cur=(bm.verts.new(c+si),bm.verts.new(c-Vector((0,0,wd*.35))),bm.verts.new(c-si))
            if prev: bm.faces.new((prev[0],prev[1],cur[1],cur[0])); bm.faces.new((prev[1],prev[2],cur[2],cur[1]))
            prev=cur
        me=kit._fin(bm,('leaf',id(bm),i,seed,l)); O(me,mat=m,name='leaf')
def cup(l,c='white',s=1.,saucer=True,coffee=True):
    lathe([(0,0),(.022*s,0),(.03*s,.01*s),(.04*s,.06*s),(.037*s,.06*s),(.028*s,.012*s),(0,.012*s)],l,M(c,.25,0,0,0,coat=.6),name='cup')
    if coffee: cyl(.036*s,.002,(l[0],l[1],l[2]+.05*s),M('oak_d',.15,0,0,0),bev=0)
    if saucer: lathe([(0,0),(.04*s,0),(.07*s,.008*s),(.07*s,.011*s),(.04*s,.004*s),(0,.004*s)],(l[0],l[1],l[2]-.003),M(c,.25,0,0,0,coat=.6))
def takeaway(l,c='white',band='terra',s=1.): lathe([(0,0),(.028*s,0),(.04*s,.1*s),(0,.1*s)],l,M(c,.6,0,0,0),name='cup'); lathe([(.0315*s,.03*s),(.0385*s,.075*s)],l,M(band,.7,0,0,0)); lathe([(0,.112*s),(.034*s,.112*s),(.036*s,.103*s),(.042*s,.102*s),(.042*s,.096*s)],l,M('char',.4,0,0,0))
def pendant(l,ztop,c='teal_d',r=.17,w=45,col='#FFD29A'):
    lathe([(.03,.2),(.05,.19),(r*.7,.1),(r,0),(r-.008,0),(r*.68,.09),(.03,.18)],l,M(c,.4,.0,0,0,coat=.3),name='pendant'); cyl(.006,ztop-l[2]-.19,(l[0],l[1],(ztop+l[2]+.19)/2),M('ink',.5,0,0,0),bev=0); lathe([(0,-.045),(.035,-.02),(.042,.02),(.02,.07),(0,.075)],(l[0],l[1],l[2]+.045),M(col,.3,0,14,0),name='bulb'); w and point((l[0],l[1],l[2]-.07),w,col,.06)
def chair(l,rz,c='terra',legs='char'):
    a=math.radians(rz); f=lambda x,y:(l[0]+x*math.cos(a)-y*math.sin(a),l[1]+x*math.sin(a)+y*math.cos(a)); m=M(c,.55); k=M(legs,.4,.4,0,0)
    x,y=f(0,0); box((.42,.42,.045),(x,y,l[2]+.44),m,(0,0,rz),.02,'seat'); x,y=f(0,.21); box((.42,.035,.32),(x,y+0,l[2]+.74),m,(-8,0,rz),.016,'back')
    for sx in(-.17,.17):
        for sy in(-.17,.17): x,y=f(sx*1.08,sy*1.08); cyl(.013,.43,(x,y,l[2]+.215),k)
        x,y=f(sx,.205); cyl(.011,.32,(x,y,l[2]+.58),k)
def table(l,r=.36,h=.74,c='oak',leg='char'): cyl(r,.03,(l[0],l[1],l[2]+h),M(c,.45,0,0,.09,6),bev=.008,seg=64); cyl(.028,h-.04,(l[0],l[1],l[2]+h/2),M(leg,.4,.5,0,0)); cyl(.21,.02,(l[0],l[1],l[2]+.012),M(leg,.4,.5,0,0),bev=.006,seg=48)
def cityimg(path,mode='night',w=1600,h=900,seed=3,horizon=.62):
    r=random.Random(seed); top,bot,b1,b2,win={'night':('#141B2E','#3A3F63','#1B2236','#252D45',('#FFD28A','#FFB866','#CFE2F2')),'dusk':('#3A4672','#F2A072','#4A4668','#5E5273',('#FFD28A','#FFC070','#FFE4B8')),'day':('#A9C9DD','#E9EDE6','#9DB2BE','#B4C3C8',('#DDE9EC','#C9DBE2','#EAF1EE'))}[mode]
    im=Image.new('RGB',(w,h)); d=ImageDraw.Draw(im); a,b=hx(top),hx(bot)
    for y in range(h): t=min(1,y/(h*horizon*1.25)); d.line([(0,y),(w,y)],fill=tuple(int(a[i]+(b[i]-a[i])*t) for i in range(3)))
    for layer,(c,sc) in enumerate(((b2,.75),(b1,1.))):
        x=-20
        while x<w:
            bw=r.randint(60,150); bh=int(h*r.uniform(.22,.55)*sc)+layer*20; y0=h-bh; d.rectangle([x,y0,x+bw,h],fill=hx(c))
            for wy in range(y0+14,h-6,20):
                for wx in range(x+9,x+bw-10,17):
                    if r.random()<(.42 if mode!='day' else .8): d.rectangle([wx,wy,wx+8,wy+11],fill=hx(r.choice(win)))
            x+=bw+r.randint(-8,14)
    im.save(path); return path
def icon(path,kind,bg,fg,ac,w=600,h=800):
    im=Image.new('RGB',(w*2,h*2),hx(bg)); d=ImageDraw.Draw(im); W,H=w*2,h*2; f,a=hx(fg),hx(ac); cx,cy=W//2,H//2
    if kind=='heart':
        s=W*.3; pts=[(cx+s*(16*math.sin(t)**3)/16,cy-s*(13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t))/16) for t in np.linspace(0,2*math.pi,200)]; d.polygon(pts,fill=a); d.line([(W*.1,cy),(cx-s*.5,cy),(cx-s*.25,cy-s*.5),(cx,cy+s*.45),(cx+s*.2,cy-s*.15),(cx+s*.35,cy),(W*.9,cy)],fill=f,width=26,joint='curve')
    if kind=='tooth':
        s=W*.26; pts=[(cx+s*(math.cos(t)*(1+.12*math.cos(4*t)))*(1 if math.sin(t)<.2 else .8),cy-s*.1+s*1.15*math.sin(t)-(s*.75*max(0,1-abs(math.cos(t))*3.2) if math.sin(t)>0 else 0)+(s*.18*max(0,1-abs(math.cos(t))*3) if math.sin(t)<0 else 0)) for t in np.linspace(0,2*math.pi,300)]; d.polygon(pts,fill=f)
    if kind=='sun': 
        for i in range(12): t=i*math.pi/6; d.line([(cx+W*.24*math.cos(t),cy+W*.24*math.sin(t)),(cx+W*.33*math.cos(t),cy+W*.33*math.sin(t))],fill=a,width=34)
        d.ellipse([cx-W*.19,cy-W*.19,cx+W*.19,cy+W*.19],fill=a)
    if kind=='hills': d.ellipse([W*.52,H*.2,W*.8,H*.2+W*.28],fill=a); d.polygon([(0,H),(0,H*.68),(W*.35,H*.45),(W*.7,H*.72),(W,H*.55),(W,H)],fill=f); d.polygon([(0,H),(0,H*.85),(W*.5,H*.7),(W,H*.88),(W,H)],fill=tuple(int(x*.75) for x in f))
    if kind=='cup': d.rounded_rectangle([W*.28,H*.42,W*.64,H*.68],60,fill=f); d.arc([W*.56,H*.46,W*.78,H*.62],-90,90,fill=f,width=34); [d.line([(W*(.38+.08*i)+18*math.sin(k*.5),H*(.38-k*.008)) for k in range(14)],fill=a,width=16) for i in range(3)]
    if kind=='burger': d.pieslice([W*.2,H*.3,W*.8,H*.62],180,360,fill=a); d.rectangle([W*.2,H*.47,W*.8,H*.5],fill=hx('leaf')); d.rounded_rectangle([W*.18,H*.505,W*.82,H*.56],20,fill=hx('oak_d')); d.rounded_rectangle([W*.2,H*.57,W*.8,H*.64],30,fill=a)
    if kind=='waves':
        for i in range(7): d.line([(x,H*(.25+.09*i)+36*math.sin(x/95+i)) for x in range(0,W,10)],fill=a if i%2 else f,width=38,joint='curve')
    im.resize((w,h),Image.LANCZOS).save(path); return path

def bush(l,w=.3,d=.5,h=.34,seed=1,n=420,c=('leaf','leaf_d','#94A85A'),bloom=None):
    """leafy planter filling: a mound of small leaves, with a few blooms if a colour is given"""
    r=random.Random(seed); bm=bmesh.new()
    for i in range(n):
        a=r.uniform(0,6.283); b=math.acos(r.uniform(0,1)); q=r.uniform(.72,1.05)*(1+.12*math.sin(4*a+seed)); p=Vector((l[0]+w/2*q*math.sin(b)*math.cos(a),l[1]+d/2*q*math.sin(b)*math.sin(a),l[2]+h*q*math.cos(b))); e=Euler((r.uniform(-.9,.9),r.uniform(-.9,.9),a)).to_matrix(); s=r.uniform(.03,.05); f=bm.faces.new([bm.verts.new(p+e@Vector(v)*s) for v in((-1,0,0),(-.35,.55,.12),(.5,.45,.1),(1.2,0,0),(.5,-.45,.1),(-.35,-.55,.12))]); f.material_index=r.choice((0,0,1,1,2))
    me=bpy.data.meshes.new('bush'); bm.to_mesh(me); bm.free(); [me.materials.append(M(x,.6,0,0,.1,2)) for x in c]; O(me,name='bush'); lathe([(0,0),(.42,0),(.36,.55),(0,.8)],l,M('leaf_d',.9,0,0,.1,6),seg=14,name='bush_core',scale=(w,d,h))
    if bloom: [lathe([(0,-.02),(.028,0),(0,.02)],(l[0]+w/2*.95*math.cos(a)*q,l[1]+d/2*.95*math.sin(a)*q,l[2]+h*(1-q*q*.75)),M(bloom,.6,0,0,0),seg=8,name='bloom') for a,q in((r.uniform(0,6.283),r.uniform(.1,.95)) for _ in range(9))]
def shopicon(path,kind,bg,fg,ac,s=320):
    """round hanging-sign picture, no words"""
    im=Image.new('RGB',(s*2,s*2),hx(bg)); d=ImageDraw.Draw(im); S=s*2; q=lambda *a:[S*x for x in a]; f,a=hx(fg),hx(ac)
    if kind=='cafe': d.rounded_rectangle(q(.27,.42,.63,.70),40,fill=f); d.arc(q(.54,.46,.76,.64),-90,90,fill=f,width=24); [d.line([(S*(.37+.08*i)+10*math.sin(k*.6),S*(.36-k*.012)) for k in range(12)],fill=a,width=13) for i in range(3)]
    if kind=='books': d.rounded_rectangle(q(.27,.28,.40,.72),10,fill=f); d.rounded_rectangle(q(.42,.34,.54,.72),10,fill=a); d.polygon(q(.57,.36,.68,.32,.79,.69,.68,.73),fill=f)
    if kind=='fruit': d.ellipse(q(.25,.36,.58,.76),fill=f); d.ellipse(q(.42,.36,.75,.76),fill=f); d.line(q(.50,.42,.54,.24),fill=a,width=18); d.ellipse(q(.55,.22,.74,.33),fill=a)
    if kind=='clothes': d.polygon(q(.36,.28,.44,.28,.50,.35,.56,.28,.64,.28,.82,.42,.73,.53,.66,.48,.66,.75,.34,.75,.34,.48,.27,.53,.18,.42),fill=f); d.rectangle(q(.34,.56,.66,.62),fill=a)
    im.resize((s,s),Image.LANCZOS).save(path); return path
def disc(r,loc,mat,rot=(90,0,0),seg=40,name='disc'):
    """picture on a round plate, image upright"""
    me=bpy.data.meshes.new(name); p=[(r*math.cos(2*math.pi*i/seg),r*math.sin(2*math.pi*i/seg),0) for i in range(seg)]; me.from_pydata(p,[],[tuple(range(seg))]); u=me.uv_layers.new(name='UVMap')
    for i,c in enumerate(p): u.data[i].uv=(c[0]/r/2+.5,c[1]/r/2+.5)
    return O(me,loc,rot,mat,name=name)
def awning(x,y0,y1,z,c1,c2,n=10,out=1.0):
    w=(y1-y0)/n
    for i in range(n):
        m=M(c1 if i%2 else c2,.8,0,0,.04); y=y0+(i+.5)*w; box((out*1.05,w,.02),(x+out/2,y,z-.17),m,(0,20,0),0); box((.015,w,.17),(x+out*.985,y,z-.44),m,bev=0); cyl(w/2,.015,(x+out*.985,y,z-.52),m,(0,90,0),bev=0,seg=20)
def tree(l,h=3.4,seed=1,c=('#7E9A55','#94A85A','#B08A3E')):
    r=random.Random(seed); tube([(l[0],l[1],0),(l[0]+.04,l[1],h*.35),(l[0]-.03,l[1]+.04,h*.72)],.075,M('oak_d',.9,0,0,.12,8)); [tube([(l[0]-.01,l[1],h*.55),(l[0]+d*.35,l[1]+e*.3,h*.72),(l[0]+d*.6,l[1]+e*.5,h*.9)],.03,M('oak_d',.9,0,0,.12,8)) for d,e in((1,.3),(-1,.4),(.2,-1))]
    bm=bmesh.new(); 
    for i in range(1500):
        a=r.uniform(0,6.283); b=math.acos(r.uniform(-1,1)); q=r.random()**.4*(1+.18*math.sin(3*a+seed)); p=Vector((l[0]+1.05*q*math.sin(b)*math.cos(a),l[1]+1.05*q*math.sin(b)*math.sin(a),h+.8*q*math.cos(b))); e=Euler((r.uniform(0,3),r.uniform(0,3),r.uniform(0,3))).to_matrix(); s=r.uniform(.05,.085); vs=[bm.verts.new(p+e@Vector(v)*s) for v in((-1,0,0),(-.35,.55,.12),(.5,.45,.1),(1.2,0,0),(.5,-.45,.1),(-.35,-.55,.12))]; f=bm.faces.new(vs); f.material_index=r.choice((0,0,0,1,1,2))
    me=bpy.data.meshes.new('crown'); bm.to_mesh(me); bm.free(); [me.materials.append(M(x,.6,0,0,.1,2)) for x in c]; O(me,name='crown'); box((.8,.8,.02),(l[0],l[1],.135),M('#4A3A2C',.95,0,0,.2,20)); 
def lamp(x,y,s=-1): 
    m=M('ink',.4,.3,0,0); lathe([(0,0),(.12,0),(.11,.1),(.06,.16),(.05,.7),(.035,.75),(.032,3.4),(0,3.4)],(x,y,.12),m); tube([(x,y,3.45),(x,y,3.8),(x+s*.25,y,3.95),(x+s*.55,y,3.9)],.024,m); lathe([(.03,.12),(.14,.03),(.15,0),(0,0)],(x+s*.55,y,3.78),m); lathe([(0,-.05),(.07,-.03),(.09,.0),(0,.0)],(x+s*.55,y,3.78),M('#FFD29A',.3,0,9,0))

def tower(x,y,w,d,h,c,z0=-30,seed=0,lit=.35,wall='#2A3148',wins=None,em=1.1):
    p=f'{TEX}/'+kit.PRE.lower()+f'win_{seed%5}_{int(lit*100)}_{wall[1:]}.png'
    if not os.path.exists(p):
        r=random.Random(seed%5); im=Image.new('RGB',(512,768),hx(wall)); q=ImageDraw.Draw(im)
        for i in range(8):
            for k in range(12): q.rectangle([i*64+14,k*64+12,i*64+50,k*64+50],fill=hx(r.choice(['#FFD28A','#FFBE70','#FFE7BC','#BFD8EA'])) if r.random()<lit else hx(wins[0] if wins else '#1B2135'))
        im.save(p)
    box((w,d,h-z0),(x,y,(h+z0)/2),M(c,.9,0,0,.04),bev=0); H=22; u=w/4.6; v=H/6.9
    for (cx,cy,ww,rz) in((x,y-d/2-.02,w,0),(x+(w/2+.02)*(1 if x<0 else -1),y,d,90 if x<0 else -90)):
        o=plane(ww-.3,H,(cx,cy,h-H/2-.5),Img(p,em),(90,0,rz)); uv=o.data.uv_layers[0].data; uu=round(ww/3.4*8)/8; v=H/5.1; off=(seed*3%8)/8
        for i,cc in enumerate(((0,0),(uu,0),(uu,v),(0,v))): uv[i].uv=(cc[0]+off,cc[1])
    if seed%3==0: box((w*.4,d*.4,1.6),(x,y,h+.8),M(c,.9,0,0,.04),bev=0); cyl(.05,3.4,(x+.3,y,h+2.6),M('ink')); lathe([(0,-.1),(.1,0),(0,.1)],(x+.3,y,h+4.3),M('red',.3,0,14,0))

def car(x,y,c,flip=False,rz=0):
    """parked city car, 4.1 m, built from a side profile"""
    s=-1 if flip else 1; g=lambda px:y+s*px; body=M(c,.28,0,0,0,coat=.7); gl=M('#1D2A33',.08,0,0,0,coat=1); dk=M('rubber',.7,0,0,0)
    def ext(pts,w,mat,bev=.05):
        bm=bmesh.new(); f=bm.faces.new([bm.verts.new((-w/2,g(a),b)) for a,b in pts]); r_=bmesh.ops.extrude_face_region(bm,geom=[f]); bmesh.ops.translate(bm,vec=(w,0,0),verts=[v for v in r_['geom'] if isinstance(v,bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bev,segments=3,profile=.6,affect='EDGES'); me=kit._fin(bm,('car',c,len(pts),w,flip,y)); O(me,(x,0,.02),mat=mat,name='car')
    ext([(-2.05,.30),(-2.02,.62),(-1.85,.78),(-.95,.90),(1.55,.93),(1.98,.86),(2.05,.55),(2.03,.30)],1.72,body,.07)
    ext([(-1.0,.86),(-.42,1.36),(-.15,1.43),(.95,1.43),(1.25,1.36),(1.72,.88)],1.44,body,.06); ext([(-.86,.92),(-.37,1.33),(-.12,1.38),(.32,1.38),(.32,.92)],1.475,gl,.012); ext([(.42,.92),(.42,1.38),(.93,1.38),(1.18,1.31),(1.5,.92)],1.475,gl,.012)
    a=math.degrees(math.atan2(.5,.58)); box((1.24,.7,.012),(x,g(-.735),1.135),gl,(s*a*1.0,0,0),.004); b_=math.degrees(math.atan2(.48,.47)); box((1.2,.6,.012),(x,g(1.525),1.15),gl,(-s*b_,0,0),.004)
    for wy in(-1.3,1.25):
        for wx in(-.78,.78): cyl(.32,.2,(x+wx,g(wy),.33),dk,(0,90,0),bev=.03,seg=40); cyl(.2,.21,(x+wx,g(wy),.33),M('steel',.3,.8,0,0),(0,90,0),bev=.02,seg=24)
    for wx in(-.6,.6): box((.32,.05,.13),(x+wx,g(-2.05),.68),M('#FFF3D8',.2,0,1.2,0),bev=.02); box((.3,.05,.12),(x+wx,g(2.03),.74),M('red',.3,0,.6,0),bev=.02)
    box((1.5,.04,.14),(x,g(-2.07),.42),M('ink',.5,0,0,0),bev=.02); box((.46,.03,.11),(x,g(2.085),.56),M('white',.5,0,0,0),bev=.01)

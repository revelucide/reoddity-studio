import sys,envparts as ep
from envparts import *
from finish import finish
WARM,OUT=sys.argv[1:3]; ep.TEX=f'{OUT}/textures'; os.makedirs(ep.TEX,exist_ok=True); T=ep.TEX+'/tc_'
reset('TC_','ENV_train_carriage'); H=2.35; Y0,Y1=-6.3,6.3; Lm=Y1-Y0; W=1.42; R4=lambda a,b,c,d:[[a,b],[c,b],[c,d],[a,d]]
pan=M('cream',.4,0,0,.02,coat=.25,glow=.10); st=M('#C4C8CB',.3,.15,0,0,coat=.3); dk=M('ink',.4,0,0,0); tl=M('teal',.4,0,0,0,coat=.3); BAY=[(-6.3,-4.35,'s'),(-4.35,-2.85,'d'),(-2.85,-.75,'s'),(-.75,.75,'d'),(.75,2.85,'s'),(2.85,4.35,'d'),(4.35,6.3,'s')]
with Prop('floor','shell',solid=False): box((2*W,Lm,.08),(0,0,-.04),Tiles('#7C8486','#70787B','#666E71',.9,rough=.4,g=.004),bev=0); box((.5,Lm,.003),(0,0,.0005),M('#5C6467',.45,0,0,.04),bev=0); [box((.04,Lm,.004),(x,0,.001),M('mustard',.5,0,0,0),bev=0) for x in(-.27,.27)]
for s,nm in((-1,'wall_W'),(1,'wall_E')):
    with Prop(nm,'shell',foot=R4(s*W,Y0,s*(W+.15),Y1)):
        box((.08,Lm,.2),(s*(W+.0),0,.10),pan,bev=0); box((.08,Lm,.42),(s*W,0,2.14),pan,bev=0)
        for a,b,k in BAY:
            m,w=(a+b)/2,b-a
            if k=='s': [box((.02,w-.16,.022),(s*(W-.046),m,z),dk,bev=.004) for z in(.872,1.918)]; box((.08,w,.82),(s*W,m,.45),pan,bev=0); box((.03,w,.06),(s*(W-.045),m,.83),M('terra',.45,0,0,0)); [box((.09,.16,1.14),(s*W,y,1.4),pan,bev=.02) for y in(a+.08,m,b-.08)]
            else:
                box((.06,w-.1,.72),(s*(W-.05),m,.42),tl,bev=.02); [box((.06,.13,1.98),(s*(W-.05),m+d,1.02),tl,bev=.02) for d in(-.67,0,.67)]; box((.06,w-.1,.2),(s*(W-.05),m,1.95),tl,bev=.02); box((.03,.012,1.95),(s*(W-.09),m,1.02),dk,bev=0); [box((.02,.03,.3),(s*(W-.09),m+d,1.1),st) for d in(-.09,.09)]
                box((.02,1.16,.12),(s*(W-.088),m,1.95),M('white',.5,0,0,0,glow=.15),bev=.006); box((.024,1.0,.014),(s*(W-.09),m,1.95),M('terra',.5,0,0,0),bev=0); [cyl(.017 if j!=3 else .026,.03,(s*(W-.09),m-.48+j*.16,1.95),M('teal_d' if j!=3 else 'red',.5,0,0,0),(0,90,0),seg=20,bev=0) for j in range(7)]   # line map, no words
                box((.10,1.32,.006),(s*(W-.16),m,.002),M('#C4C8CB',.4,.2,0,0),bev=0); box((.09,1.32,.005),(s*(W-.27),m,.002),M('mustard',.5,0,0,0),bev=0)
    with Prop('ext_backdrop_'+nm[-1],'exterior',solid=False):
        o=noshadow(plane(264,9,(s*10,0,1.9),Img(cityimg(T+'dusk.png','dusk',2600,760,seed=8),.95),(90,0,90 if s<0 else -90)))   # long enough that no window looks past its end
        for i,u in enumerate(((0,0),(6,0),(6,1),(0,1))): o.data.uv_layers[0].data[i].uv=u
    with Prop('cove_'+nm[-1],'light','ceiling',solid=False):
        box((.34,Lm,.02),(s*(W-.1),0,2.2),pan,(0,s*38,0),bev=0); box((.05,Lm,.05),(s*(W-.36),0,H-.045),M('#FFF4E0',.5,0,5,0),bev=.01)
    with Prop('ad_cards_'+nm[-1],'poster','wall',solid=False):
        r=random.Random(5+s)
        for i,y in enumerate(np.arange(Y0+.75,Y1-.4,1.08)):
            kd=['sun','hills','waves','cup','burger','heart'][(i*5+(s>0)*2)%6]; bg,fg,ac=[('teal_d','cream','mustard'),('terra','cream','mustard'),('cream','teal','terra'),('mustard','ink','terra'),('navy','cream','terra_s')][(i*3+(s>0))%5]
            o=plane(.92,.27,(s*(W-.13),y,2.16),Img(icon(f'{T}ad_{kd}_{bg}.png',kd,bg,fg,ac,920,270))); o.rotation_euler=(math.radians(124),0,math.radians(90 if s<0 else -90))
    seats=[(a,b) for a,b,k in BAY if k=='s']
    with Prop('seats_'+nm[-1],'seat',foot=[R4(min(s*.90,s*W),a,max(s*.90,s*W),b) for a,b in seats]):
        for q,(a,b) in enumerate(seats):
            n_=int((b-a-.06)/.48); y0=(a+b)/2-(n_-1)*.24
            for i in range(n_):
                y=y0+i*.48; m=M('mustard' if (i+q+(s>0))%4==0 else 'terra',.4,0,0,0,coat=.4); box((.44,.44,.05),(s*(W-.28),y,.44),m,(0,-s*3,0),.022); box((.05,.44,.46),(s*(W-.09),y,.70),m,(0,s*7,0),.022)
            box((.34,b-a-.1,.05),(s*(W-.24),(a+b)/2,.385),M('graph',.5,.2,0,0)); [box((.05,.05,.36),(s*(W-.2),y,.2),M('graph',.5,.2,0,0)) for y in(a+.3,b-.3)]; 
            for y in(a+.03,b-.03): box((.42,.02,.75),(s*(W-.24),y,.62),pan,bev=.008)
with Prop('ceiling','shell','ceiling',solid=False): box((2*W+.16,Lm,.06),(0,0,H+.03),M('#E9E2D6',.6,0,0,.02,glow=.36),bev=0); gv=M('#A39B8D',.6,0,0,0,glow=.12); [box((.36,.018,.012),(0,y+d,H-.004),gv,bev=0) for y in np.arange(Y0+.7,Y1,1.4) for d in(-.06,-.02,.02,.06)]; [box((.012,Lm,.008),(x,0,H-.003),M('#BDB4A5',.6,0,0,0,glow=.2),bev=0) for x in(-.42,.42)]; [box((1.9,.012,.008),(0,y,H-.003),M('#BDB4A5',.6,0,0,0,glow=.2),bev=0) for y in np.arange(Y0+1.4,Y1,1.4)]; [box((.09,1.1,.02),(0,y,H-.01),M('#FFF1D8',.5,0,4,0),bev=.004) for y in np.arange(Y0+1.4,Y1-.5,1.4)]
for s,nm in((-1,'wall_S'),(1,'wall_N')):
    with Prop(nm,'shell',foot=R4(-W,min(s*Y1,s*(Y1+.15)),W,max(s*Y1,s*(Y1+.15)))): box((2*W+.16,.08,H),(0,s*(Y1+.04),H/2),pan,bev=0); box((.86,.04,1.98),(0,s*(Y1-.01),.99),M('graph',.45,0,0,0)); box((.8,.05,1.94),(0,s*(Y1-.02),.97),M('teal_d',.45,0,0,0)); box((.5,.02,.75),(0,s*(Y1-.05),1.42),M('navy',.15,0,.12,0)); box((.04,.06,.3),(.3,s*(Y1-.07),1.02),st); box((.3,.05,.42),(-.95,s*(Y1-.02),1.45),M('red',.45,0,0,0),bev=.03); cyl(.05,.05,(-.95,s*(Y1-.055),1.45),M('white',.4,0,0,0),(90,0,0))
# grab poles, rails and straps
PY=[(-.78,-4.35),(.78,-4.35),(-.78,-2.85),(.78,-2.85),(-.78,-.75),(.78,-.75),(-.78,.75),(.78,.75),(-.78,2.85),(.78,2.85),(-.78,4.35),(.78,4.35)]
with Prop('poles','pole',foot=[R4(x-.03,y-.03,x+.03,y+.03) for x,y in PY],anchors=dict(grip=[.78,.75,1.2])): [cyl(.017,H,(x,y,H/2),st,bev=0) for x,y in PY]
with Prop('straps','strap','ceiling',solid=False,anchors=dict(grip=[.62,0.,1.74])):
    r=random.Random(3)
    for x in(-.62,.62):
        tube([(x,Y0,2.02),(x,Y1,2.02)],.016,st,smooth=False); [cyl(.01,.3,(x,y,2.18),st,bev=0) for y in np.arange(Y0+.5,Y1,1.9)]
        for y in np.arange(Y0+.25,Y1-.2,.42): box((.03,.008,.17),(x,y,1.92),M('char',.6,0,0,0),(0,r.uniform(-5,5),0),.002); tube([(x+.055*math.cos(a),y,1.79+.055*math.sin(a)) for a in np.linspace(0,2*math.pi,9)[:-1]],.0095,M('white',.35,0,0,0),cyclic=True)
with Prop('tote_bag','bag',mounted='seat',solid=False,anchors=dict(look_at=[-1.1,1.35,.68])):
    bx,by=-(W-.27),1.32; bg=M('navy',.85,0,0,.06,8); box((.14,.36,.36),(bx+.02,by,.655),bg,(0,-6,0),.05); [tube([(bx+.03+d,by-.09,.82),(bx+.03+d,by-.07,.98),(bx+.03+d,by+.07,.98),(bx+.03+d,by+.09,.82)],.008,bg) for d in(-.03,.05)]; mark(.052,(bx+.0985,by,.66),(90,6,90))
with Prop('newspaper','paper',mounted='seat',solid=False): box((.24,.32,.012),(1.13,-1.9,.48),M('white',.8,0,0,.03,20),(0,3,14),.002); box((.2,.12,.002),(1.13,-1.84,.4875),M('char',.8,0,0,0),(0,3,14),0)
prof=dict(world_color='#C9BFC0',world_strength=.55,sun=dict(color='#FFB98A',strength=.5,angle_deg=8,elevation_deg=14,azimuth_deg=100),area_keys=dict(color='#FFF0DA',power_w=88,size_m=1.6,height=2.2,grid_m=3.1),rim=dict(color='#D6E4EF',power_w=26,size_m=1.5),architecture_casts_shadow=False,exposure=-.5,view_transform='AgX',look='AgX - Medium High Contrast',gamma=1.0,eevee=dict(samples=6,shadow_rays=1,shadow_steps=6,fast_gi=True))
finish(dict(name='Train Carriage',key='train_carriage',pkg='ENV_TRAIN_CARRIAGE_v1.1',pre='TC_',coll='ENV_train_carriage',room=[-W,Y0,W,Y1],height=H,walkable=[R4(-.88,Y0+.05,.88,Y1-.05)]+[R4(-1.32,a+.05,1.32,b-.05) for a,b,k in BAY if k=='d'],camera_space=[R4(-W+.03,Y0+.03,W-.03,Y1-.03)],
 marks=dict(aisle_south=[0.,-3.6],aisle_mid=[0.,0.],aisle_north=[0.,3.6],door_west=[-.85,0.],door_east=[.85,0.],strap_east=[.3,-1.6]),cast_spots=[dict(id='standing_north',pos=[.35,4.6],heading=-20),dict(id='standing_door',pos=[-.95,3.6],heading=70),dict(id='standing_south',pos=[-.35,-4.9],heading=160)],
 viewpoints=dict(tc_south=[.35,-5.6,1.5],tc_north=[-.35,5.6,1.5]),
 cameras=dict(wide=dict(loc=[.16,-4.6,1.4],target=[-.03,0.,1.12],lens=26),medium=dict(loc=[-.2,-2.7,1.45],target=[.05,1.5,1.25],lens=32),reverse=dict(loc=[-.2,4.7,1.45],target=[.03,-.2,1.12],lens=26),window=dict(loc=[.75,-.1,1.45],target=[-1.4,1.9,1.2],lens=22)),
 lighting=('train_evening',prof),haze=dict(max=.05)),WARM,OUT)

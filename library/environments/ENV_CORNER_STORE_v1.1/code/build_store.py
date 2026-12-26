import sys,envparts as ep
from envparts import *
from finish import finish
WARM,OUT=sys.argv[1:3]; ep.TEX=f'{OUT}/textures'; os.makedirs(ep.TEX,exist_ok=True); T=ep.TEX+'/sr_'
reset('SR_','ENV_corner_store'); H=2.95; wall=M('#D9CDBB',.85)
R4=lambda a,b,c,d:[[a,b],[c,b],[c,d],[a,d]]
with Prop('floor','shell',solid=False): box((5.6,12.5,.1),(-.3,.65,-.05),Tiles('cream','#DDD2C2','#B9AD9C',.6,rough=.3),bev=0)
with Prop('wall_N','shell',foot=R4(-3.1,6.9,2.5,7.05)): box((5.9,.15,H),(-.3,6.975,H/2),wall,bev=0); box((5.6,.02,.1),(-.3,6.89,.05),M('char',.5,0,0,0)); box((5.6,.025,.05),(-.3,6.885,1.5),M('terra',.5,0,0,0))
with Prop('wall_W','shell',foot=R4(-3.25,-5.6,-3.1,6.9)): box((.15,12.5,H),(-3.175,.65,H/2),M('sage',.85),bev=0)
with Prop('wall_E','shell',foot=R4(2.5,-5.6,2.65,6.9)): box((.15,12.5,H),(2.575,.65,H/2),wall,bev=0); box((.02,12.5,.1),(2.49,.65,.05),M('char',.5,0,0,0))
with Prop('ceiling','shell','ceiling',solid=False):
    box((5.9,12.8,.1),(-.3,.65,H+.05),M('#EFE6D6',.9,glow=.52),bev=0); g=M('#C2B8A6',.8,0,0,0,glow=.3); [box((5.6,.016,.012),(-.3,y,H-.004),g,bev=0) for y in np.arange(-5.0,6.8,1.2)]; [box((.016,12.5,.012),(x,.65,H-.004),g,bev=0) for x in(-2.7,-1.5,-.65,.55,1.3)]
    for y in(-.45,4.55): box((.56,.56,.02),(.95,y,H-.012),M('#D9CFBE',.6,0,0,0,glow=.25),bev=.004); [box((.46,.03,.012),(.95,y-.18+.09*i,H-.026),M('#8F8778',.6,0,0,0),bev=0) for i in range(5)]
    lathe([(0,-.09),(.05,-.075),(.075,-.03),(.078,0),(0,0)],(-.62,4.3,H),M('ink',.15,0,0,0,coat=1),name='dome_camera'); cyl(.1,.02,(-.62,4.3,H-.006),M('white',.5,0,0,0))
with Prop('ceiling_lights','light','ceiling',solid=False):
    [box((.16,1.9,.05),(x,y,H-.03),M('#FFF6E6',.5,0,5,0),bev=.01) for x in(-2.1,-.05,1.9) for y in(-4.2,-1.7,.8,3.3,5.8)]
# shop front
with Prop('wall_S','shell',foot=R4(-3.1,-5.75,2.5,-5.6)):
    box((5.6,.15,.45),(-.3,-5.675,.225),M('teal_d',.6),bev=0); box((5.6,.15,.42),(-.3,-5.675,H-.21),M('teal_d',.6),bev=0); [box((w,.16,H),(x,-5.675,H/2),wall,bev=0) for x,w in((-3.0,.2),(2.35,.3))]; ink=M('ink',.4,0,0,0); [box((.06,.08,2.1),(x,-5.675,1.49),ink) for x in(-2.88,-1.62,-.36,.9,2.18)]; box((5.1,.08,.06),(-.35,-5.675,2.52),ink); box((5.1,.08,.06),(-.35,-5.675,.47),ink)
with Prop('entrance','entrance','opening',solid=False,anchors=dict(inside=[1.54,-4.8,0.],threshold=[1.54,-5.6,0.])):
    ink=M('ink',.4,0,0,0); box((1.2,.06,.1),(1.54,-5.66,.05),ink); box((1.2,.06,.08),(1.54,-5.66,2.45),ink); [box((.08,.06,2.45),(1.54+d,-5.66,1.22),ink) for d in(-.6,.6)]; cyl(.014,.6,(1.06,-5.58,1.15),M('#C9CDD0',.35,.2,0,0)); box((1.05,.7,.012),(1.54,-5.1,.006),M('char',.95,0,0,.1,20)); box((1.12,.05,.4),(1.54,-5.69,.25),M('teal_d',.6))
with Prop('ext_backdrop_street','exterior',solid=False):
    noshadow(plane(26,11,(-.3,-17,4.2),Img(cityimg(T+'dusk.png','dusk',1800,760,seed=14),1.0),(90,0,180)))
with Prop('ext_side_pavement','exterior',solid=False): box((26,3,.08),(-.3,-7.3,-.05),M('#A79C8F',.8),bev=0); box((26,9,.05),(-.3,-13,-.1),M('#4A4748',.8,0,0,.1,1.2),bev=0)
with Prop('ext_side_car','exterior',solid=False): car(-1.2,-10.5,'mustard'); 
for o in GROUPS[-1].objs: pass
# left gondola
fr=M('char',.45,.2,0,0); sh=M('#E9E4DA',.5,0,0,0); X=-1.42
with Prop('shelf_gondola','shelf',foot=R4(-1.70,-2.32,-1.12,4.12),anchors=dict(front=[-.55,.9,0.],eye_level=[-1.2,.9,1.3])):
    box((.05,6.4,1.62),(X-.24,.9,.81),fr); box((.52,6.4,.14),(X,.9,.07),fr); [box((.52,.03,1.62),(X,y,.81),fr) for y in(-2.31,4.11)]
    for i,z in enumerate((.16,.52,.86,1.19)):
        w=.46-.04*i; box((w,6.4,.025),(X-.2+w/2,.9,z),sh,bev=.004); box((.012,6.4,.045),(X-.2+w+.006,.9,z),M('terra' if i%2 else 'mustard',.5,0,0,0),bev=.002)
        fill(-2.25,4.05,z+.014,lambda u,v,w=w:(X-.2+w-.055-v,u,90),[['carton','jar'],['bag','can'],['jar','can','carton'],['bag','bottle']][i],seed=11+i,depth=2)
        [box((.004,.06,.03),(X-.2+w+.015,y,z),M('white',.6,0,0,0),bev=0) for y in np.arange(-2.1,4,.31)]
    fill(-2.2,4,1.625,lambda u,v:(X-.24,u,90),['carton'],seed=31,depth=1)
with Prop('shelf_endcap','shelf',foot=R4(-1.72,-2.78,-1.1,-2.34),anchors=dict(front=[-1.4,-3.4,0.])):
    box((.6,.04,1.5),(-1.41,-2.36,.75),fr)
    for i,z in enumerate((.12,.5,.88,1.24)): box((.6,.36,.025),(-1.41,-2.55,z),sh); box((.6,.012,.05),(-1.41,-2.735,z),M('mustard',.5,0,0,0)); fill(-1.7,-1.12,z+.014,lambda u,v:(u,-2.68+v,0),[['bag'],['can'],['bottle'],['jar']][i],seed=90+i,depth=2)
with Prop('shelf_wall_W','shelf',foot=R4(-3.1,-2.4,-2.6,6.3)):
    [box((.04,.04,2.3),(-3.04,y,1.15),fr) for y in np.arange(-2.3,6.4,1.42)]
    for z in(.3,.75,1.2,1.65,2.1): box((.4,8.6,.03),(-2.87,1.95,z),sh,bev=.004); fill(-2.25,6.2,z+.015,lambda u,v:(-2.74,u,90),['bag','carton'],seed=int(z*100),depth=1)
# fridges
fx=1.42; n=9; W=7.6/n
with Prop('fridge_wall','fridge',foot=R4(1.40,-2.68,2.5,4.98),anchors=dict(front=[.75,1.15,0.],eye_level=[1.4,1.15,1.4])):
    box((.78,7.6,.16),(fx+.44,1.15,.08),M('char',.5)); box((.78,7.6,.34),(fx+.44,1.15,2.33),M('teal_d',.45,0,0,0)); box((.05,7.6,2.1),(fx+.82,1.15,1.2),M('#E6F0EF',.6,0,.8,0),bev=0); box((.25,7.6,.46),(fx+.96,1.15,2.27),M('teal_d',.6,0,0,0),bev=0)
    for i in range(n+1):
        y=-2.65+i*W; box((.70,.05,2.0),(fx+.46,y,1.16),M('#AEBDBD',.5,0,0,0,glow=.3)); box((.03,.06,2.0),(fx+.095,y,1.16),M('graph',.4,0,0,0))
        if i<n: cyl(.013,.5,(fx+.02,y+.1,1.2),M('#C9CDD0',.35,.2,0,0)); box((.02,.018,1.85),(fx+.12,y+.045,1.18),M('#F4FBFF',.4,0,5,0),bev=0)
    for j,z in enumerate((.18,.57,.95,1.33,1.71)): box((.58,7.5,.015),(fx+.5,1.15,z),M('#DDE4E4',.4,.3,0,0),bev=.002); fill(-2.6,4.9,z+.01,lambda u,v:(fx+.26+v,u,90),['bottle','can','bottle'],seed=50+j,depth=2,pal=['terra','mustard','teal','red','blue','leaf','plum','white','sage'])
    box((.012,7.6,.03),(fx+.045,1.15,2.18),M('mustard',.45,0,0,0),bev=.002); mark(.17,(fx+.0445,1.15,2.345),(90,0,-90))
for y in(-1.4,1.15,3.7): area((fx+.3,y,2.12),(fx+.4,y,.6),.5,16,'#EAF6FF',size_y=2.2)
# counter
with Prop('counter','counter',foot=R4(-1.32,4.88,1.42,5.72),anchors=dict(front=[.05,4.25,0.],top=[.05,5.3,1.0],cashier=[.1,6.1,0.])):
    box((2.6,.7,.95),(.05,5.3,.475),M('teal',.5)); box((2.7,.8,.05),(.05,5.3,.975),M('oak',.4,0,0,.09,6)); box((2.6,.02,.05),(.05,4.94,.7),M('terra',.5,0,0,0)); box((2.6,.02,.1),(.05,4.945,.05),M('ink'))
    box((.42,.32,.05),(.62,5.2,1.03),M('char')); box((.36,.03,.26),(.62,5.32,1.24),M('char'),(-14,0,0)); plane(.32,.21,(.62,5.302,1.245),M('#9FD0E0',.3,0,1.0,0),(76,0,0))
    for i in range(5): cyl(.045,.16,(-.25+i*.11,5.12,1.08),M(COL[i],.25,0,0,0,coat=.5))
    [box((.44,.34,.012),(-.95,5.3,z),M('steel',.3,.8,0,0)) for z in(1.02,1.2,1.42)]; [box((.012,.012,.42),(-.95+a,5.3+b,1.21),M('ink')) for a in(-.21,.21) for b in(-.16,.16)]; [lathe([(0,0),(.05,0),(.055,.02),(.035,.045),(0,.05)],(-1.1+.11*i,5.25+.08*(i%2),z),M('terra_s',.5,0,0,.1,20)) for z in(1.03,1.21) for i in range(4)]
    for i in range(6): box((.03,.1,.16),(1.0+i*.05,5.05,1.08),M(COL[(i*3)%12],.5,0,0,0),(0,0,8),.002)
with Prop('shelf_back','shelf',mounted='wall',solid=False):
    box((2.6,.012,1.02),(.05,6.888,1.5),M('teal',.7,0,0,.04)); [box((2.5,.03,.014),(.05,6.80,z-.023),M('#FFD9A0',.4,0,4,0),bev=0) for z in(1.1,1.5,1.85)]
    for z in(1.1,1.5,1.85): box((2.6,.25,.03),(.05,6.77,z),M('oak',.5)); fill(-1.2,1.3,z+.015,lambda u,v:(u,6.74,0),['carton','jar','bottle'],seed=int(z*77),depth=1)
with Prop('menu_boards','sign',mounted='wall',solid=False,anchors=dict(look_at=[.04,6.85,2.25])):
    for i,(k,a,b,c) in enumerate((('burger','cream','terra','mustard'),('cup','teal_d','cream','mustard'),('waves','terra','cream','mustard'))): plane(.78,.5,(-.8+i*.84,6.83,2.3),Img(icon(f'{T}menu_{k}.png',k,a,b,c,780,500),.7)); box((.82,.05,.54),(-.8+i*.84,6.86,2.3),M('ink'))
# loose props
with Prop('floor_sign','floor_sign',anchors=dict(look_at=[-.72,1.4,.36])):
    for s in(-1,1): box((.3,.018,.62),(-.72,1.62+.1*s,.3),M('mustard',.45,0,0,0),(17*s,0,0),.03); box((.24,.021,.05),(-.72,1.62+.145*s,.15),M('ink',.5,0,0,0),(17*s,0,0),.004)
    box((.12,.05,.03),(-.72,1.62,.595),M('ink',.5,0,0,0),bev=.01); [box((.012,.2,.012),(-.72+d,1.62,.2),M('ink',.5,0,0,0)) for d in(-.135,.135)]; text('!',.2,(-.72,1.519,.36),M('ink',.5,var=0),(73,0,0))
with Prop('baskets','baskets',anchors=dict(front=[.6,-.1,0.])):
    bx,by=1.08,-3.15; rd=M('red',.45,0,0,0); box((.36,.24,.5),(bx,by,.25),M('#8E1D17',.55,0,0,0),(0,0,8),.02)
    for i in range(6): box((.44,.32,.028),(bx,by,.2+i*.062),rd,(0,0,8),.012)
    t=.2+5*.062; [box((a,b,.1),(bx+math.cos(.14)*dx-math.sin(.14)*dy,by+math.sin(.14)*dx+math.cos(.14)*dy,t+.04),rd,(0,0,8),.008) for a,b,dx,dy in((.44,.025,0,.148),(.44,.025,0,-.148),(.025,.3,.208,0),(.025,.3,-.208,0))]
    [tube([(bx-.17,by+q*.05-.02,t+.09),(bx-.1,by+q*.05-.01,t+.2),(bx+.1,by+q*.05+.01,t+.2),(bx+.17,by+q*.05+.02,t+.09)],.009,M('ink',.5,0,0,0)) for q in(-1,1)]
with Prop('ice_cream_freezer','freezer',foot=R4(1.72,-4.5,2.5,-3.1),anchors=dict(front=[1.2,-3.8,0.])):
    box((.76,1.36,.8),(2.1,-3.8,.42),M('blue',.4,0,0,0,coat=.3),bev=.04); box((.77,1.37,.16),(2.1,-3.8,.55),M('cream',.4,0,0,0),bev=.02); box((.7,1.3,.02),(2.1,-3.8,.83),M('#DDEBF0',.08,0,.25,0,coat=1),bev=.01); [box((.72,.03,.04),(2.1,-3.8+d,.845),M('steel',.3,.8,0,0)) for d in(-.66,0,.66)]; [cyl(.09,.012,(1.713,-4.2+i*.4,.55),M(c,.4,0,0,0),(0,90,0)) for i,c in enumerate(('terra','mustard','pink'))]
with Prop('magazine_rack','rack',foot=R4(-2.8,-5.35,-1.5,-4.9),anchors=dict(front=[-2.1,-4.3,0.])):
    box((1.3,.03,1.35),(-2.15,-5.3,.68),fr); r=random.Random(5)
    for j,z in enumerate((.25,.62,.98)): box((1.28,.16,.02),(-2.15,-5.2+.0*j,z),fr); [box((.2,.012,.27),(-2.67+i*.21,-5.21,z+.15),M(r.choice(COL),.4,0,0,0),(-12,0,0),.001) for i in range(6)]; [cyl(.055,.013,(-2.67+i*.21,-5.202,z+.17),M(r.choice(['white','cream','mustard']),.4,0,0,0),(78,0,0),bev=0) for i in range(6)]
with Prop('floor_band','floor_marking',solid=False):   # inlaid tile bands along the shelves and fridges
    [box((w,7.5,.003),(x,.95,.0008),M(c,.35,0,0,.04),bev=0) for x,w,c in((-1.02,.1,'teal'),(1.30,.1,'teal'),(-.93,.03,'terra'),(1.21,.03,'terra'))]; box((1.9,.6,.012),(.05,4.5,.006),M('teal_d',.95,0,0,.1,20)); box((1.94,.64,.008),(.05,4.5,.004),M('ink',.9,0,0,0))
with Prop('aisle_signs','sign',mounted='ceiling',solid=False):
    for i,(yy,k,bg,ac) in enumerate(((-1.5,'fruit','terra','leaf'),(2.9,'cafe','teal_d','mustard'))):
        cyl(.235,.03,(-1.42,yy,2.35),M('ink',.45,0,0,0),(90,0,0),seg=40); p=shopicon(f'{T}sign_{k}.png',k,bg,'cream',ac); disc(.215,(-1.42,yy-.017,2.35),Img(p,.25),(90,0,0)); disc(.215,(-1.42,yy+.017,2.35),Img(p,.25),(90,0,180)); [cyl(.005,H-2.55,(-1.42+d,yy,(H+2.55)/2),M('ink',.5,0,0,0),bev=0) for d in(-.1,.1)]
with Prop('plant_door','plant'): plant((.45,-5.2,0),1.15,'terra_s',n=16,seed=4,spread=.3)
prof=dict(world_color='#E3E0D8',world_strength=.42,sun=dict(color='#FFE0B8',strength=.6,angle_deg=8,elevation_deg=30,azimuth_deg=175),area_keys=dict(color='#FFF3E0',power_w=150,size_m=2.4,height=2.8,grid_m=4.1),rim=dict(color='#D6E4EF',power_w=45,size_m=2.0),architecture_casts_shadow=False,exposure=-.55,view_transform='AgX',look='AgX - Medium High Contrast',gamma=1.0,eevee=dict(samples=6,shadow_rays=1,shadow_steps=6,fast_gi=True))
point((.05,6.3,2.1),14,'#FFD29A',.25)
finish(dict(name='Corner Store',key='corner_store',pkg='ENV_CORNER_STORE_v1.1',pre='SR_',coll='ENV_corner_store',room=[-3.1,-5.6,2.5,6.9],height=2.95,
 walkable=[R4(-1.08,-5.55,1.38,4.86),R4(-3.0,-4.88,1.7,-2.8),R4(-1.3,5.74,2.45,6.6)],camera_space=[R4(-3.08,-5.58,2.48,6.88)],
 marks=dict(aisle_front=[.1,-1.9],aisle_mid=[.1,.3],aisle_back=[.1,2.9],counter_front=[.1,4.1],fridge_front=[.75,1.15],shelf_front=[-.55,.3],entrance_inside=[1.0,-4.6]),cast_spots=[dict(id='cashier',pos=[.1,6.1],heading=0),dict(id='queue',pos=[-.55,3.6],heading=175),dict(id='browser',pos=[-.6,-1.0],heading=-90)],
 viewpoints=dict(cs_front=[-.45,-4.6,1.55],cs_back=[.4,4.4,1.6],cs_mid=[-.6,-3.4,1.5]),
 cameras=dict(wide=dict(loc=[-.35,-4.0,1.45],target=[.05,.6,1.12],lens=26),medium=dict(loc=[-.35,-1.6,1.5],target=[.1,3.5,1.25],lens=32),fridges=dict(loc=[-.85,-1.6,1.5],target=[1.9,2.2,1.2],lens=26),reverse=dict(loc=[.2,4.3,1.55],target=[-.1,-2.0,1.1],lens=24),entrance=dict(loc=[-.75,-1.2,1.5],target=[1.0,-5.6,1.15],lens=24)),
 lighting=('store_evening',prof),haze=dict(max=.06)),WARM,OUT)

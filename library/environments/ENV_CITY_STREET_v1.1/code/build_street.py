import sys,envkit,envparts as ep
from envparts import *
from finish import finish
WARM,OUT=sys.argv[1:3]; ep.TEX=f'{OUT}/textures'; os.makedirs(ep.TEX,exist_ok=True); T=ep.TEX+'/cs_'; R4=lambda a,b,c,d:[[a,b],[c,b],[c,d],[a,d]]
reset('CS_','ENV_city_street'); ink=M('ink',.4,0,0,0); Y0,Y1=-18.6,29.4; X=-2.25
with Prop('floor_pavement','shell',solid=False): box((3.6,66,.12),(-.45,5.5,.06),Tiles('#B9AEA0','#AFA496','#8D8377',.5,1,.7,.008),bev=0); box((.2,66,.12),(1.42,5.5,.062),M('#A79C8F',.75,0,0,.08,4),bev=.01)
with Prop('floor_road','shell',solid=False): box((9.2,80,.04),(6.05,5.5,0),M('#56524F',.85,0,0,.10,1.2),bev=0); [box((.12,1.6,.004),(4.9,y,.023),M('#E8DDCB',.7,0,0,.1,6),bev=0) for y in np.arange(-26,40,3.2)]; box((.1,66,.004),(1.95,5.5,.023),M('mustard',.7,0,0,.1,6),bev=0); box((3.2,80,.14),(12.1,5.5,.07),M('#B4A99B',.85),bev=0)
with Prop('ext_backdrop_sky','exterior',solid=False): sky([(-.25,'#F2B27A'),(0,'#FFC68A'),(.12,'#FFD9A8'),(.32,'#9CC9E8'),(1,'#4F92D0')],150,1.15,clouds=.85)
# shop fronts: each unit is one prop
units=[('teal','mustard','cream','books',8.6),('cream','terra','cream','cafe',10.2),('#A9745A','teal_d','cream','clothes',9.0),('sage','navy','cream','fruit',8.0),('teal_d','terra','cream','cafe',9.2),('cream','teal','cream','books',7.6),('terra_s','mustard','cream','fruit',10.4),('sage','red','cream','clothes',8.3),('cream_d','teal_d','cream','books',11),('#A9745A','navy','cream','cafe',8.8),('teal','terra','cream','fruit',10),('cream','mustard','ink','books',9)]
y=Y0
for ui,(wc,a1,a2,k,Ht) in enumerate(units):
    L=4.0; y0,y1=y,y+L; wm=M(wc,.85,0,0,.05,1.5,glow=.05); r=random.Random(ui)
    with Prop(f'wall_shop_{ui:02d}','shell',foot=R4(X-3,y0,X+.08,y1)):
        box((3,L,Ht-2.95),(X-1.5,y0+L/2,2.95+(Ht-2.95)/2),wm,bev=.01); [box((.2,.28,2.95),(X-.1,yy,1.475),wm) for yy in(y0+.14,y1-.14)]; box((.24,L-.5,.45),(X-.1,y0+L/2,2.72),M(a1,.6,0,0,.03)); box((.22,2.1,.5),(X-.1,y0+1.4,.37),M(a1,.6,0,0,.03))
        [box((.07,.05,2.1),(X-.08,yy,1.55),ink) for yy in(y0+.36,y0+1.4,y0+2.46)]; box((.07,2.15,.05),(X-.08,y0+1.4,2.42),ink); box((.06,.95,2.3),(X-.14,y0+3.08,1.27),M(a1,.5,0,0,.03)); box((.075,.62,1.4),(X-.13,y0+3.08,1.55),M('#7F979B',.18,0,0,0,glow=.22)); [box((.079,w,1.36),(X-.13,y0+q,1.55),M('#A9BDBE',.18,0,0,0,glow=.28),bev=0) for q,w in((2.93,.10),(3.12,.05))]; cyl(.013,.4,(X-.08,y0+2.75,1.2),M('mustard',.3,.3,0,0))
        box((.05,L,2.9),(X-1.6,y0+L/2,1.5),M('#EBC68C',.7,0,.55,0),bev=0); box((1.5,L,.05),(X-.85,y0+L/2,.14),M('oak',glow=.1),bev=0); [box((1.45,.04,2.8),(X-.88,yy,1.5),M('#E2C79C',.8,0,0,0,glow=.4),bev=0) for yy in(y0+.03,y1-.03)]; box((1.5,L,.04),(X-.85,y0+L/2,2.93),M('#EBD3A8',.8,0,0,0,glow=.45),bev=0)
        bk=X-1.55
        if k in('cafe','fruit'):
            for z in(1.35,1.8,2.25):
                box((.22,2.3,.035),(bk+.1,y0+1.35,z),M('oak',glow=.12)); yy=y0+.35
                while yy<y0+2.4: w=r.uniform(.07,.16); h=r.uniform(.12,.3); box((.12,w,h),(bk+.12,yy+w/2,z+.02+h/2),M(r.choice(COL),.6,0,0,0,glow=.12),bev=0); yy+=w+r.uniform(.015,.07)
        if k=='fruit': box((.5,2.2,.8),(X-.75,y0+1.35,.55),M(a1,.7,0,0,0,glow=.1)); [box((.45,.5,.14),(X-.75,y0+.6+i*.55,1.02),M(c,.7,0,0,0,glow=.12)) for i,c in enumerate(('red','mustard','leaf','terra'))]
        if k in('clothes','books'): box((.05,1.0,.75),(bk+.03,y0+1.1,2.0),M(a1,.6,0,0,0,glow=.12)); cyl(.2,.06,(bk+.06,y0+1.1,2.0),M(a2,.6,0,0,0,glow=.15),(0,90,0)); box((.4,1.9,.75),(X-1.2,y0+1.4,.52),M('teal_d',.7,0,0,0,glow=.12))
        if k=='cafe': [pendant((X-.7,y0+.8+i*.6,2.0),2.9,a1,.13,0) for i in range(3)]; [cup((X-.4,y0+.7+i*.22,1.02),r.choice(['white','terra','teal']),1.5,False,False) for i in range(7)]; box((.5,2,.05),(X-.42,y0+1.4,.98),M('oak'))
        if k=='books': [box((.18,.035+r.random()*.03,.2+r.random()*.09),(X-.45,y0+.5+i*.062,z+.13),M(r.choice(COL),.6,0,0,0),bev=0) for z in(.75,1.2,1.65) for i in range(29)]; [box((.3,2,.03),(X-.45,y0+1.4,z),M('oak')) for z in(.75,1.2,1.65,2.1)]
        if k=='clothes':
            tube([(bk+.22,y0+.3,1.62),(bk+.22,y0+2.5,1.62)],.014,ink,smooth=False); yy=y0+.42
            while yy<y0+2.4: h=r.uniform(.5,.75); box((.26,.05,h),(bk+.22,yy,1.58-h/2),M(r.choice(COL),.8,0,0,0,glow=.12),(0,0,r.uniform(-5,5)),.015); yy+=r.uniform(.07,.12)
        if k in('clothes','fruit'): [pendant((X-.7,y0+.8+i*1.1,2.2),2.9,a1,.13,0) for i in range(2)]
        if k=='clothes': [lathe([(0,0),(.13,0),(.16,.25),(.12,.42),(.17,.66),(.06,.74),(0,.75)],(X-.55,y0+.8+i*.62,1.05),M(c,.8,0,0,0,glow=.1),scale=(.7,1,1)) for i,c in enumerate(('terra','cream','teal_d'))]; [cyl(.02,.95,(X-.55,y0+.8+i*.62,.6),ink) for i in range(3)]
        for fl in range(int((Ht-3.6)/1.75)):
            z=4.35+fl*1.75
            for yy in(y0+.95,y0+3.05): box((.08,.98,1.3),(X+.01,yy,z),M('white',.6,0,0,0)); box((.05,.82,1.14),(X+.04,yy,z),M('#8FA3AC',.2,0,0,0,glow=.15) if r.random()<.62 else M('#FFD59A',.3,0,.55,0)); box((.04,.84,.04),(X+.075,yy,z),M('white',.6,0,0,0)); box((.2,1.12,.07),(X+.08,yy,z-.69),M('cream_d',.7,0,0,0))
            if (ui+fl)%3==0: box((.16,.9,.16),(X+.13,y0+.95,z-.56),M('terra',.8)); [lathe([(0,-.09),(.09,0),(0,.1)],(X+.15+r.uniform(-.04,.04),y0+.58+i*.09,z-.43),M(['leaf','red','leaf_d'][i%3],.8),seg=10) for i in range(9)]
        box((.35,L+.02,.18),(X+.05,y0+L/2,Ht-.1),M('cream_d',.7))
    with Prop(f'blade_sign_{ui:02d}','sign','wall',solid=False):   # round picture sign above each awning, no words
        sy=y0+3.72; zs=3.46; p=shopicon(f'{T}sign_{k}_{a1}.png',k,a1,'cream' if a1!='cream' else 'ink','mustard' if a1!='mustard' else 'terra'); cyl(.285,.035,(X+.42,sy,zs),ink,(90,0,0),seg=40); disc(.26,(X+.42,sy-.02,zs),Img(p,.15),(90,0,0)); disc(.26,(X+.42,sy+.02,zs),Img(p,.15),(90,0,180)); box((.62,.025,.025),(X+.33,sy,zs+.27),ink); box((.03,.09,.16),(X+.05,sy,zs+.27),ink)
    with Prop(f'awning_{ui:02d}','awning','wall',solid=False): awning(X,y0+.2,y1-.15,2.95,a1,a2,11)
    if k=='fruit':
        with Prop(f'fruit_stand_{ui:02d}','stand',foot=R4(X+.02,y0+.4,X+.62,y0+2.42),anchors=dict(front=[X+1.2,y0+1.4,0.],look_at=[X+.3,y0+1.4,.8])):
            for j in range(3):
                yy=y0+.72+j*.68; box((.6,.62,.2),(X+.3,yy,.72),M('oak',.7,0,0,.12,6),(0,14,0),.01); [cyl(.02,.6,(X+.1+q*.42,yy+e,.42),M('oak_d')) for q in(0,1) for e in(-.27,.27)]
                [lathe([(0,-.045),(.03,-.036),(.046,0),(.03,.036),(0,.042)],(X+.08+q*.105,yy-.25+i*.1,.86-q*.026+r.uniform(-.01,.015)),M(['#D9622B','red','#8DA04A'][j],.4,0,0,0),seg=12) for i in range(6) for q in range(5)]
    y=y1
# far side of the road
y=-26; far=[('terra_s',9),('cream',11),('teal',8),('cream_d',12),('#A9745A',10),('sage',9),('cream',12),('terra_s',10),('teal',11),('cream_d',9),('#A9745A',12),('cream',10),('sage',11)]
with Prop('ext_side_buildings','exterior',solid=False):
    r=random.Random(7)
    for i,(c,h) in enumerate(far):
        L=[5,4.2,5.6,4.8,5,4.4,6][i%7]; box((3,L-.05,h),(15.2,y+L/2,h/2),M(c,.85,0,0,.05,1.5)); box((.1,L-.5,2.0),(13.72,y+L/2,1.3),M('#F0D2A0',.5,0,.5,0),bev=.02); box((.7,L-.4,.1),(13.4,y+L/2,2.6),M(['terra','teal_d','mustard'][i%3],.7),(0,-14,0)); [box((.06,.8,1.1),(13.68,y+.9+q*1.25,4.0+f*1.8),M('#8FA3AC',.2,0,0,0,glow=.15) if r.random()<.6 else M('#FFD59A',.3,0,.6,0)) for q in range(int((L-.8)/1.25)) for f in range(int((h-4.4)/1.8)+1)]; y+=L
with Prop('ext_backdrop_towers','exterior',solid=False):
    for q,(tx,ty,tw,th,c) in enumerate(((-9,62,9,19,'#C99A86'),(1,70,8,27,'#C4968C'),(9.5,64,7,17,'#CFA48C'),(17,72,9,31,'#BF938F'),(26,66,9,22,'#C99A86'),(-19,70,9,25,'#BF938F'))):
        n0=set(envkit.C.objects); tower(tx,ty,tw,6,th,c,0,q,.2,'#D9B09A',('#B88A82','#FFE0A8'),.5); [setattr(o,'visible_shadow',False) for o in set(envkit.C.objects)-n0]
        n0=set(envkit.C.objects); tower(tx*.9+2,-ty+6,tw,6,th*.9,c,0,q+2,.2,'#D9B09A',('#B88A82','#FFE0A8'),.5); 
        for o in set(envkit.C.objects)-n0:
            o.visible_shadow=False
            if o.name.startswith('plane') and abs(o.rotation_euler[2])<.01: o.location.y+=6.04; o.rotation_euler[2]=math.pi
# street furniture
sx=.62
with Prop('bus_shelter','bus_shelter',foot=R4(.55,2.80,1.40,6.3),anchors=dict(front=[-.1,4.6,0.],look_at=[.8,4.6,1.2])):
    [box((.06,.06,2.35),(sx,yy,1.3),ink) for yy in(3.0,4.6,6.2)]; box((1.25,3.5,.07),(sx+.38,4.6,2.5),M('teal_d',.45,0,0,0)); box((1.27,3.52,.03),(sx+.38,4.6,2.45),M('terra',.5,0,0,0)); box((.03,3.2,.05),(sx,4.6,.62),ink); box((.03,3.2,.05),(sx,4.6,2.2),ink); box((.38,2.3,.05),(sx+.32,4.9,.6),M('oak',.5)); [box((.3,.05,.45),(sx+.32,yy,.36),ink) for yy in(4.0,5.8)]
    box((.82,.13,1.75),(sx+.36,2.9,1.2),ink,bev=.02); plane(.7,1.5,(sx+.36,2.83,1.25),Img(icon(f'{T}bus_ad.png','hills','navy','teal','mustard',700,1500),.75)); mark(.088,(sx+.36,2.822,.68)); plane(.7,1.5,(sx+.36,2.97,1.25),Img(icon(f'{T}bus_ad2.png','cup','terra','cream','mustard',700,1500),.75),(90,0,180))
with Prop('bus_stop_sign','sign',foot=R4(1.10,1.87,1.26,2.03),anchors=dict(look_at=[1.18,1.93,2.53])): box((.05,.05,2.6),(1.18,1.95,1.42),M('#B9BDC0',.4,.1,0,0)); cyl(.21,.03,(1.18,1.93,2.65),M('teal_d',.45,0,0,0),(90,0,0),seg=48); box((.2,.012,.14),(1.18,1.905,2.67),M('white',.5,0,0,0),bev=.02); box((.17,.014,.05),(1.18,1.903,2.69),M('teal_d',.5,0,0,0),bev=.006); [cyl(.02,.015,(1.18+d,1.905,2.59),M('white',.5,0,0,0),(90,0,0)) for d in(-.06,.06)]
for i,yy in enumerate((-14.5,-7.2,8.4,14.5,21)):
    with Prop(f'tree_{i}','tree',foot=R4(.55,yy-.4,1.35,yy+.4)): tree((.95,yy,0),3.3+.2*(i%2),3+i*3)
for i,yy in enumerate((-10.8,-3.4,.75,11.3,18)):
    with Prop(f'lamp_{i}','lamp',foot=R4(1.02,yy-.13,1.28,yy+.13)): lamp(1.15,yy)
for i,yy in enumerate((1.9,-5.0,9.9)):
    with Prop(f'planter_{i}','planter',foot=R4(-1.97,yy-.56,-1.53,yy+.56)): box((.42,1.1,.45),(-1.75,yy,.345),M('oak_d',.8,0,0,.12,5)); [box((.44,1.12,.03),(-1.75,yy,z),M('oak',.7,0,0,.1,6)) for z in(.2,.55)]; box((.36,1.04,.02),(-1.75,yy,.575),M('#4A3A2C',.95,0,0,.2,20)); [bush((-1.75,yy+d,.56),.42,.44,.3+.05*((i+q)%2),i*5+q,bloom=('red','mustard','pink')[(i+q)%3]) for q,d in enumerate((-.34,0,.34))]
for i,yy in enumerate((3.35,-9.0)):
    with Prop(f'bin_{i}','bin'): lathe([(0,0),(.17,0),(.21,.7),(.215,.72),(.2,.74),(.17,.7),(.15,.3),(0,.3)],(-1.72,yy,.12),M('char',.5,.1,0,0)); [cyl(.2135,.02,(-1.72,yy,.12+z),M('mustard' if z>.5 else '#4A5157',.45,0,0,0),bev=0,r2=.2135) for z in(.64,)]
with Prop('ext_side_bus','exterior',solid=False):
    bx,by=3.35,11.0; box((2.3,7,2.5),(bx,by+3.5,1.65),M('terra',.35,0,0,0,coat=.5),bev=.14); box((2.32,7.02,.35),(bx,by+3.5,.75),M('cream',.4,0,0,0),bev=.05); box((2.0,.06,1.15),(bx,by-.005,1.95),M('#26343C',.1,0,0,0,coat=1),bev=.05); box((1.5,.05,.22),(bx,by,2.68),M('#FFB45A',.4,0,1.8,0)); [cyl(.11,.05,(bx+d,by-.01,.82),M('#FFF0D0',.3,0,5,0),(90,0,0)) for d in(-.85,.85)]; [cyl(.45,.3,(bx+d,yy,.45),M('rubber',.8),(0,90,0)) for d in(-1.02,1.02) for yy in(by+1.3,by+5.4)]; [box((.03,.95,.85),(bx-1.16,by+.9+i*1.1,2.0),M('#FFDDA6',.2,0,.8,0),bev=.04) for i in range(6)]; box((2.0,.05,.09),(bx,by-.02,1.28),ink)
with Prop('ext_side_cars','exterior',solid=False): car(2.95,-6.2,'teal'); car(9.4,-1.5,'mustard',True); car(9.4,5.6,'cream',True); car(9.4,-13,'red',True); car(9.4,17,'blue',True)
prof=dict(world_color='#D9CDBF',world_strength=.95,sun=dict(color='#FFC182',strength=5.2,angle_deg=2,elevation_deg=21,azimuth_deg=339),area_keys=dict(color='#FFE9D0',power_w=640,size_m=4.0,height=5.2,grid_m=12.0),rim=dict(color='#FFD2A0',power_w=20,size_m=2.0),architecture_casts_shadow=True,exposure=-.28,view_transform='AgX',look='AgX - Medium High Contrast',gamma=1.0,eevee=dict(samples=6,shadow_rays=1,shadow_steps=6,fast_gi=True))
finish(dict(name='City Street',key='city_street',pkg='ENV_CITY_STREET_v1.1',pre='CS_',coll='ENV_city_street',dz=-.12,room=[-2.2,Y0+.2,1.5,Y1-.2],height=6.0,
 walkable=[R4(-2.1,Y0+.4,1.3,Y1-.4)],camera_space=[R4(-2.12,Y0+.2,1.6,Y1-.2),R4(1.2,Y0+.2,9.8,Y1-.2)],
 marks=dict(pavement_start=[-.35,-4.5],pavement_mid=[-.35,0.],pavement_far=[-.35,7.5],bus_stop=[-.05,4.6],shop_front=[-1.0,.6],crossing_view=[.3,-1.6]),cast_spots=[dict(id='at_shelter',pos=[.1,5.6],heading=-80),dict(id='passer_north',pos=[-1.2,8.6],heading=5),dict(id='passer_south',pos=[-1.1,-6.6],heading=175)],
 viewpoints=dict(ct_south=[-.6,-7.0,1.5],ct_north=[-.6,8.8,1.5],ct_road=[4.4,-3.2,1.6]),
 cameras=dict(wide=dict(loc=[-.6,-4.2,1.4],target=[-.15,.8,1.45],lens=26),medium=dict(loc=[-.75,-1.4,1.45],target=[.3,4.0,1.3],lens=34),road=dict(loc=[5.2,-3.6,1.5],target=[-.8,1.8,1.5],lens=26),reverse=dict(loc=[-.6,7.4,1.45],target=[-.2,1.0,1.5],lens=26),shops=dict(loc=[1.0,-1.6,1.5],target=[-2.2,3.2,1.5],lens=22)),
 lighting=('street_golden_hour',prof),haze=dict(color='#F0CFB0',start_m=10.,depth_m=60.,max=.30)),WARM,OUT)

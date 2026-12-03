import json, math, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse
from matplotlib import font_manager as fm
for f in ('/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf','/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf'): fm.fontManager.addfont(f)
plt.rcParams.update({'font.family':'Inter Display','font.size':10,'axes.edgecolor':'#c9c8c3','axes.labelcolor':'#52514e','xtick.color':'#52514e','ytick.color':'#52514e'})
P=json.load(open('loco_plan.json')); R=json.load(open('loco_report.json'))
SURF,INK,INK2,GRID='#fcfcfb','#0b0b0b','#52514e','#e6e5e1'; C={'L':'#2a78d6','R':'#eb6834'}
fig=plt.figure(figsize=(13,8.5),facecolor=SURF)
ax=fig.add_axes([0.06,0.42,0.9,0.46],facecolor=SURF)
root=np.array([p['root'] for p in P['per_frame']])
ax.plot(-root[:,1],root[:,0],color='#a3a29d',lw=2,zorder=1,solid_capstyle='round')
for e in P['events']:
    y=math.radians(e['to_yaw']); fx,fy=math.sin(y),-math.cos(y)
    cx,cy=e['to'][0]+fx*0.03,e['to'][1]+fy*0.03
    ax.add_patch(Ellipse((-cy,cx),0.26,0.09,angle=math.degrees(y),facecolor=C[e['foot']],edgecolor=SURF,lw=2,zorder=3))
# start footprints
p0=P['per_frame'][0]
for s in 'LR':
    a=p0['ankle'][s]; ax.add_patch(Ellipse((-(a[1]-0.03),a[0]),0.26,0.09,facecolor='none',edgecolor=C[s],lw=2,zorder=3))
def lab(f,text,dx,dy,ha='left'):
    x,y=-root[f][1],root[f][0]; ax.annotate(text,(x,y),(x+dx,y+dy),color=INK,fontsize=10,ha=ha,va='center',
        arrowprops=dict(arrowstyle='-',color='#a3a29d',lw=1),zorder=4)
lab(0,'Idle → start',0.5,0.45); lab(140,'Accelerate to 1.6 m/s',0.0,0.55,'center'); lab(225,'Curve turn 90° L',-1.6,0.9,'center')
lab(298,'Direction change 120° R',-1.5,0.25,'right'); lab(405,'Stop',0.7,-0.5); lab(500,'Turn in place 90° L',-0.2,1.0,'center')
ax.set_aspect('equal'); ax.grid(color=GRID,lw=0.8); ax.set_axisbelow(True)
for sp in ax.spines.values(): sp.set_visible(False)
ax.set_xlabel('forward distance (m)'); ax.set_ylabel('sideways (m)')
ax.margins(x=0.04,y=0.2)
from matplotlib.lines import Line2D
ax.legend(handles=[Line2D([],[],marker='o',ls='',markersize=9,markerfacecolor=C['L'],markeredgecolor=SURF,label='Left foot plant'),
                   Line2D([],[],marker='o',ls='',markersize=9,markerfacecolor=C['R'],markeredgecolor=SURF,label='Right foot plant'),
                   Line2D([],[],color='#a3a29d',lw=2,label='Pelvis path')],loc='upper left',frameon=False,labelcolor=INK,ncol=3,bbox_to_anchor=(0.0,1.02))
fig.text(0.06,0.955,'Joe locomotion transitions: planned footsteps (top view)',fontsize=15,fontweight='bold',color=INK)
fig.text(0.06,0.925,f"{R['steps']} steps over 17.4 s · worst foot-lock correction {max(R['lock']['max_correction_mm'].values())} mm (was 101 mm)",fontsize=10.5,color=INK2)
# speed timeline
bx=fig.add_axes([0.06,0.08,0.9,0.22],facecolor=SURF)
t=np.arange(len(root))/30; v=np.array([p['v'] for p in P['per_frame']])
for i,(n,t0,t1) in enumerate(P['segments']):
    if i%2==0: bx.axvspan(t0,t1,color='#f1f0ec',lw=0,zorder=0)
bx.plot(t,v,color=C['L'],lw=2,zorder=3)
for n,t0,t1 in P['segments']:
    if n in ('Settle','Cruise','Idle','Slow down','Re-accelerate','Fast cruise','Decelerate'): continue
    bx.text((t0+t1)/2,1.78,n.replace(' 90 L',' 90° L').replace(' 120 R',' 120° R'),ha='center',va='bottom',fontsize=8,color=INK2,rotation=0 if t1-t0>1.6 else 0,wrap=True)
bx.set_ylim(0,2.05); bx.set_xlim(0,17.4); bx.set_yticks([0,0.5,1.0,1.5]); bx.grid(axis='y',color=GRID,lw=0.8); bx.set_axisbelow(True)
for sp in ('top','right','left'): bx.spines[sp].set_visible(False)
bx.set_xlabel('time (s)'); bx.set_ylabel('speed (m/s)')
fig.text(0.06,0.325,'Commanded pelvis speed',fontsize=11,fontweight='bold',color=INK)
fig.savefig('Joe_footstep_map.png',dpi=150,facecolor=SURF)

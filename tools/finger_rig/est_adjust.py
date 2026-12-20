import numpy as np, json
z=np.load('handL.npz'); H=z['H']
J=json.load(open('jointsL.json'))
M=np.array([J[f]['MCP'] for f in ['Index','Middle','Ring','Pinky']])
fwd=M.mean(0)-H; fwd/=np.linalg.norm(fwd); lat=M[0]-M[3]; lat-=lat@fwd*fwd; lat/=np.linalg.norm(lat); nrm=np.cross(fwd,lat)
B=np.stack([lat,fwd,nrm])
def to(p): return (np.array(p)-H)@B.T
def frm(q): return (H+np.array(q)@B).tolist()
# MCP arc: target fwd heights
tgt={'Index':0.150,'Middle':0.156,'Ring':0.147,'Pinky':0.134}
for f,t in tgt.items():
    q=to(J[f]['MCP']); P=to(J[f]['PIP']); u=(q-P)/np.linalg.norm(q-P)
    q=P+u*((t-P[1])/u[1]); J[f]['MCP']=frm(q)
q=to(J['Thumb']['CMC']); q=np.array([0.024,0.066,q[2]+0.002]); J['Thumb']['CMC']=frm(q)
J['_palm']=dict(H=H.tolist(),lat=lat.tolist(),fwd=fwd.tolist(),nrm=nrm.tolist())
json.dump(J,open('jointsL_final.json','w'),indent=1)
for f in ['Thumb','Index','Middle','Ring','Pinky']:
    ks=['CMC','MCP','IP','TIP'] if f=='Thumb' else ['MCP','PIP','DIP','TIP']
    P=[to(J[f][k]) for k in ks]; print(f,[round(np.linalg.norm(P[i+1]-P[i])*1000,1) for i in range(3)])

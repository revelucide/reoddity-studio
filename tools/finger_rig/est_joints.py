import numpy as np, json
z=np.load('handL.npz'); V,E,w,H,T,d=[z[k] for k in 'V E w H T d'.split()]
R=json.load(open('fprof.json'))
# identify: thumb = tip with largest z (highest); others sorted by y (most negative = index)
tipz=[r['tipP'][2] for r in R]; ti=int(np.argmax(tipz))
others=sorted([i for i in range(5) if i!=ti], key=lambda i:R[i]['tipP'][1])
names={ti:'Thumb'}; 
for n,i in zip(['Index','Middle','Ring','Pinky'],others): names[i]=n
out={}
for i,r in enumerate(R):
    p=np.array(r['prof']); g=p[:,0]; C=p[:,1:4]; rad=p[:,4]
    # merge = first g where median radius > 1.45 * median radius of 10..40mm
    base=np.median(rad[(g>0.01)&(g<0.04)])
    gm=g[np.where((rad>1.45*base)&(g>0.04))[0][0]]
    nm=names[i]
    # fit line to centroids in 12mm..gm-5mm for direction of proximal part
    m=(g>gm*0.45)&(g<gm-0.004); A=C[m]; c0=A.mean(0); u=np.linalg.svd(A-c0)[2][0]
    if (C[m][-1]-C[m][0])@u<0: u=-u            # u points tip->base
    def at(s):  # point at arc-length s from tip: along centroid polyline if s<gm-4mm else extrapolate
        if s<=gm-0.004: return np.array([np.interp(s,g,C[:,k]) for k in range(3)])
        pe=np.array([np.interp(gm-0.004,g,C[:,k]) for k in range(3)]); return pe+u*(s-(gm-0.004))
    tip=np.array(r['tipP'])
    if nm=='Thumb':
        sI,sM=0.44*gm,0.97*gm; J=dict(IP=at(sI),MCP=at(sM))
        J['CMC']=J['MCP']+ (H+0.30*(T-H)-J['MCP'])*0.55
    else:
        Lf=gm/0.75; J=dict(DIP=at(0.24*Lf),PIP=at(0.53*Lf),MCP=at(Lf))
    J['TIP']=tip+ (tip-at(0.006))/np.linalg.norm(tip-at(0.006))*0.0  # tip vertex
    out[nm]={k:v.tolist() for k,v in J.items()}; out[nm]['g_merge']=float(gm); out[nm]['radius']=float(base)
    print(nm,'merge %.1fmm r %.1fmm'%(gm*1000,base*1000),{k:np.round(v,3).tolist() for k,v in J.items()})
json.dump(out,open('jointsL.json','w'),indent=1)

import numpy as np, collections, heapq, json, sys
z=np.load('handL.npz'); V,E,w,H,T,d=[z[k] for k in 'V E w H T d'.split()]
n=len(V); adj=[[] for _ in range(n)]
for a,c in E:
    l=np.linalg.norm(V[a]-V[c]); adj[a].append((c,l)); adj[c].append((a,l))
def dijk(src):
    D=np.full(n,np.inf); D[src]=0; pq=[(0,src)]
    while pq:
        dd,x=heapq.heappop(pq)
        if dd>D[x]: continue
        for y,l in adj[x]:
            if dd+l<D[y]: D[y]=dd+l; heapq.heappush(pq,(D[y],y))
    return D
sel=w>0.01; L=d[sel].max()
def comps(mask):
    seen=set(); out=[]
    for s in np.where(mask)[0]:
        if s in seen: continue
        st=[s]; seen.add(s); cc=[]
        while st:
            x=st.pop(); cc.append(x)
            for y,_ in adj[x]:
                if mask[y] and y not in seen: seen.add(y); st.append(y)
        out.append(np.array(cc))
    return out
cs=[c for c in comps(sel&(d>0.7*L))]
# fingertip = vertex farthest from wrist head H within each comp
tips=[c[np.argmax(np.linalg.norm(V[c]-H,axis=1))] for c in cs]
# thumb: comp whose tip is lowest d? identify later; also check thumb present (5 comps)
res=[]
for t in tips:
    D=dijk(t); prof=[]
    for g in np.arange(0.5e-3,0.12,1.5e-3):
        b=(D>=g)&(D<g+1.5e-3)
        if b.sum()<4: continue
        P=V[b]; c=P.mean(0)
        r=np.linalg.norm(P-c,axis=1)
        prof.append([float(g),*map(float,c),float(np.median(r)),float(r.max()),int(b.sum())])
    res.append(dict(tip=int(t),tipP=V[t].tolist(),prof=prof))
json.dump(res,open('fprof.json','w'))
for i,r in enumerate(res):
    p=np.array(r['prof'])
    print('finger',i,'tip',np.round(r['tipP'],3))
    for row in p[::3]: print('  g=%5.1fmm r=%4.1f rmax=%5.1f n=%4d c=%s'%(row[0]*1000,row[4]*1000,row[5]*1000,row[6],np.round(row[1:4],3)))

# per-edge weight change on the TShirt: 0.5 * sum |w_a - w_b| (0 = identical, 1 = completely different bones)
import bpy, sys, numpy as np
def load(fn):
    bpy.ops.wm.open_mainfile(filepath=fn); S=bpy.data.objects['TShirt']; names={g.index:g.name for g in S.vertex_groups}
    allg=sorted(set(names.values())); gi={n:i for i,n in enumerate(allg)}
    W={}
    for v in S.data.vertices: W[v.index]={names[g.group]:g.weight for g in v.groups}
    e=np.empty(len(S.data.edges)*2,dtype=np.int64); S.data.edges.foreach_get('vertices',e); e=e.reshape(-1,2)
    co=np.array([(S.matrix_world@v.co)[:] for v in S.data.vertices]); return W,e,co
def delta(W,a,b): ks=set(W[a])|set(W[b]); return 0.5*sum(abs(W[a].get(k,0)-W[b].get(k,0)) for k in ks)
names=sys.argv[-2:]
Wa,e,co=load(names[0]); Wb,_,_=load(names[1])
zmin=co[:,2].min(); top=zmin+0.09
band=co[:,2]<top
da=np.array([delta(Wa,a,b) for a,b in e]); db=np.array([delta(Wb,a,b) for a,b in e])
touch=band[e[:,0]]|band[e[:,1]]; cross=band[e[:,0]]^band[e[:,1]]
print(f'v2 whole shirt: max edge weight change {da.max():.2f}  p99 {np.percentile(da,99):.2f}  (natural transitions elsewhere on the shirt)')
print(f'v2 hem band edges:      max {da[touch].max():.2f}  p95 {np.percentile(da[touch],95):.2f}')
print(f'v3 hem band edges:      max {db[touch].max():.2f}  p95 {np.percentile(db[touch],95):.2f}   band-top boundary edges: max {db[cross].max():.2f} mean {db[cross].mean():.2f}')
print(f'unchanged outside band: {np.allclose(da[~touch],db[~touch])}')

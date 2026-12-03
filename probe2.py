import bpy, sys, numpy as np
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
o=bpy.data.objects['Arms']; P=np.array([o.matrix_world@v.co for v in o.data.vertices])
P=P[P[:,0]>0]
a=np.array([0.17,0.0,1.28]); 
# direction from shoulder to arm verts mean of x in .3-.36
d=P[(P[:,0]>0.30)&(P[:,0]<0.34)].mean(0)-a; d/=np.linalg.norm(d)
t=(P-a)@d; perp=P-a-np.outer(t,d)
print("dir",d.round(3))
for tt in np.arange(0.0,0.46,0.02):
    s=(t>tt)&(t<tt+0.02)
    if s.sum()<3: continue
    c=P[s].mean(0); r=np.linalg.norm(perp[s]-perp[s].mean(0),axis=1)
    print(f"t={tt:.2f} n={s.sum():4d} c=({c[0]:.3f},{c[1]:.3f},{c[2]:.3f}) rmax={r.max():.3f} rmean={r.mean():.3f}")

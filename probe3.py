import bpy, sys, numpy as np
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
def W(n): o=bpy.data.objects[n]; return np.array([o.matrix_world@v.co for v in o.data.vertices])
S=W('TShirt'); F=W('Face'); Sh=W('Shorts'); Sho=W('Shoes')
for x in [0.0,0.08,0.12,0.16,0.2]:
    s=S[np.abs(S[:,0]-x)<0.01]; print("shirt x",x,"zmax",s[:,2].max().round(3),"y",s[:,1].mean().round(3))
for z in [0.6,0.7,0.8,0.9,0.95]:
    s=Sh[np.abs(Sh[:,2]-z)<0.01]; print("shorts z",z,"xr",s[:,0].min().round(3),s[:,0].max().round(3),"yc",s[:,1].mean().round(3))
for z in [1.0,1.1,1.2,1.3,1.4]:
    s=S[np.abs(S[:,2]-z)<0.01]; print("shirt z",z,"yc",((s[:,1].min()+s[:,1].max())/2).round(3), "depth",(s[:,1].max()-s[:,1].min()).round(3))
s=Sho[Sho[:,0]>0]; print("shoe L ymin",s[:,1].min(),"ymax",s[:,1].max(),"xc",s[:,0].mean())
print("face zmin",F[:,2].min(),"ear/head center y", ((F[F[:,2]>1.55][:,1].min()+F[F[:,2]>1.55][:,1].max())/2))

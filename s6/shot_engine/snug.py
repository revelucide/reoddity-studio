"""snug(): closes a hand on the thing it touches. The palm is lifted out of the object, then every finger bends until it meets the surface.
Call it after actor.arm(..., fwd=, palm=) and after the object has been put in place for this frame."""
import bpy,math
from mathutils import Vector,Matrix,Quaternion
from mathutils.bvhtree import BVHTree
_T={}
def _tree(o):
    k=o.name
    if k not in _T:
        if o.hide_viewport:                                                    # hidden in this frame: read the mesh itself
            import bmesh; b=bmesh.new(); b.from_mesh(o.data); _T[k]=BVHTree.FromBMesh(b); b.free()
        else: _T[k]=BVHTree.FromObject(o,bpy.context.evaluated_depsgraph_get())
    return _T[k]
_S={}
def _side(o):
    """-1 when the object's faces point inwards (checked from points far outside)"""
    if o.name not in _S:
        bb=[Vector(c) for c in o.bound_box]; c=sum(bb,Vector())/8; v=0
        for q in bb:
            q=c+(q-c)*4+Vector((1e-4,2e-4,3e-4)); loc,n,i,d=_tree(o).find_nearest(q)
            if loc is not None: v+=1 if (q-loc).dot(n)>=0 else -1
        _S[o.name]=1 if v>=0 else -1
    return _S[o.name]
class Surface:
    def __init__(s,objs):
        bpy.context.view_layer.update(); s.L=[(_tree(o),o.matrix_world.copy(),o.matrix_world.inverted(),_side(o)) for o in objs if o.type=='MESH']
    def dist(s,p,far=.12):
        """signed distance of a world point: negative inside"""
        b=far
        for t,M,I,k in s.L:
            q=I@p; loc,n,i,d=t.find_nearest(q)
            if loc is None: continue
            w=M@loc; d=(p-w).length; d=-d if (q-loc).dot(n)*k<0 and d<.045 else d
            if d<b: b=d
        return b
def _pts(a,sd,f):
    R=a.root(); out=[]
    for j in (1,2,3):
        b=a.fb(sd,f,j)
        if b not in a.B: continue
        m=a.M(b); L=(a.T[b]-a.H[b]).length*(.62 if j==3 else 1); out+=[(j,R@(m@Vector((0,L*u,0)))) for u in ((.35,.7,1) if j>1 else (.6,1))]
    return out
def _finger(a,sd,f,deg):
    D=a.delta(sd+'hand'); fw,pn=D@getattr(a,'hf'+sd),D@getattr(a,'hp'+sd); ax=fw.cross(pn).normalized()
    for j,g in enumerate(deg):
        b=a.fb(sd,f,j+1)
        if b in a.B: a.Q[b]=Quaternion(); a._c={}; a.set3(b,Matrix.Rotation(math.radians(g),3,ax)@a.M(b).to_3x3())
def _thumb(a,sd,c):
    D=a.delta(sd+'hand'); f,p=D@getattr(a,'hf'+sd),D@getattr(a,'hp'+sd)
    for j,g in enumerate((14,34,46)):
        b=a.fb(sd,'Thumb',j+1)
        if b in a.B:
            a.Q[b]=Quaternion(); a._c={}; d=(a.M(b).to_3x3()@Vector((0,1,0))).normalized(); q=(f*.35+p*.8).normalized(); ax=d.cross(q)
            if ax.length>1e-4: a.set3(b,Matrix.Rotation(math.radians(g*c),3,ax.normalized())@a.M(b).to_3x3())
def snug(a,sd,objs,r=.0085,palm=.016,lift=True,curl=(-.12,1.15),thumb=(-.3,1.3),shape=(62,88,58),fingers=('Index','Middle','Ring','Pinky'),miss=.25):
    """returns {finger: gap in metres}. miss = curl used when a finger never meets the object."""
    S=Surface(objs); wr,el,fw,pn,cl=a._arm[sd]
    if lift:
        for _ in range(8):
            D=a.delta(sd+'hand'); R3=a.root().to_3x3().normalized(); f=R3@(D@getattr(a,'hf'+sd)); n=R3@(D@getattr(a,'hp'+sd)); s=f.cross(n); h=a.head(sd+'hand'); L=(a.H[a.fb(sd,'Middle',1)]-a.H[a.nm(sd+'hand')]).length*a.root().to_scale().x
            d=min(S.dist(h+f*L*u+s*L*v) for u in (.35,.7,1) for v in (-.33,0,.33))
            if d>=palm-.0008: break
            wr=Vector(wr)-n*(palm-d); a.arm(sd,wr,elbow=el,fwd=fw,palm=pn)
    out={}
    for f in tuple(fingers)+(('Thumb',) if thumb else ()):
        lo,hi=curl if f!='Thumb' else thumb; go=(lambda c: _finger(a,sd,f,[g*c for g in shape])) if f!='Thumb' else (lambda c: _thumb(a,sd,c)); st=.07; c=hi; hit=None; best=(9,lo)
        def gap(c): go(c); return min(S.dist(p) for j,p in _pts(a,sd,f))
        while c>=lo-1e-6: c-=st                                                  # start open
        c=lo; g0=gap(c)
        if g0<r:                                                                   # already inside when open: take the least bad opening
            best=min((abs(gap(lo-.05*i)-r),lo-.05*i) for i in range(6)); c=best[1]
        else:
            while c<hi:
                g=gap(c+st)
                if g<r:
                    x,y=c,c+st
                    for _ in range(5): m=(x+y)/2; x,y=(m,y) if gap(m)>=r else (x,m)
                    c=hit=x; break
                if g<best[0]: best=(g,c+st)
                c+=st
            if hit is None: c=best[1] if best[0]<.02 else miss
        out[f]=gap(c)-r
    a._c={}; return out

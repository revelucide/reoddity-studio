"""Ready-made holds that passed the checks in EP003. Each places the arm, then closes the hand with snug(). Call after the object is in place."""
from mathutils import Vector, Quaternion
from snug import snug
def _meshes(o): return [x for x in [o, *o.children_recursive] if x.type == 'MESH' and not x.hide_render]
def aim_thumb(a, sd, target, it=14):
    """bend the thumb so that its tip reaches a world point"""
    t = a.body(target); B = [a.fb(sd, 'Thumb', j) for j in (1, 2, 3)]; tip = lambda: a.M(B[2]) @ Vector((0, (a.T[B[2]] - a.H[B[2]]).length, 0))
    for _ in range(it):
        for b in reversed(B):
            h = a.M(b).translation; q = (tip() - h).normalized().rotation_difference((t - h).normalized()); a.set3(b, Quaternion().slerp(q, .6 if b != B[0] else .35).to_matrix() @ a.M(b).to_3x3())
    return (tip() - t).length
def phone(a, sd, obj, m, thumb=(.018, .012), hover=.004, ang=62, drop=-.082, side=.022, along=.105, elbow=(.5, .2, -1)):
    """one-handed phone: palm behind the lower half, fingers across the back, thumb round the edge onto the glass.
    m = phone matrix (x right, y away from the glass, z up). thumb = point on the glass from its centre; below z = 0 the thumb has to fold."""
    import math
    k = 1 if sd == 'R' else -1; obj.matrix_world = m; R3 = m.to_3x3().normalized(); f = R3 @ Vector((-k * math.cos(math.radians(ang)), 0, math.sin(math.radians(ang)))); p = R3 @ Vector((0, -1, 0)); c = m @ Vector((k * side, .0045, drop))
    a.arm(sd, c - f * along - p * .03, elbow=elbow, fwd=f, palm=p); a.fingers(sd, .05); g = snug(a, sd, _meshes(obj), palm=.019, thumb=None, shape=(30, 55, 45)); aim_thumb(a, sd, m @ Vector((k * thumb[0], -.0127 - hover, thumb[1]))); return g
def cradle(a, wraps, centre, axis):
    """a swaddled baby across the chest: head in the crook of the left arm, that hand round the front, right hand under the legs.
    centre = middle of the bundle, about 0.22 m in front of the hips; axis = direction from feet to head (to his left and up)."""
    ax = Vector(axis).normalized(); c = Vector(centre); a.arm('L', c + Vector((.012, -.08, -.055)), elbow=(.9, -.15, -.75), fwd=-ax + Vector((0, .1, .15)), palm=(0, .9, .4)); a.fingers('L', .2, thumb=.1)
    a.arm('R', c - ax * .135 + Vector((0, .035, -.075)), elbow=(1, .2, -.6), fwd=ax + Vector((.3, .1, -.35)), palm=(0, -.25, 1)); a.fingers('R', .3, thumb=.1)
    return {sd: snug(a, sd, wraps, palm=.017, thumb=(-1.1, .6)) for sd in 'LR'}

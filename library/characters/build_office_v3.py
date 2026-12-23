"""Joe's office outfit v3: the approved v2 design (pale grey-green shirt, rolled sleeves, slim black tie, taupe trousers,
brown belt, black shoes; owner reference 2026-12-20) built as real garments. v1, v2, v2.1 and Joe's base are not touched.

Why a rebuild: v2 was made from the tee, the shorts and copies of Joe's skin, so the collar was a thick rolled band standing off
the neck, shirt and sleeves were two shells with a step at the shoulder, and the trousers followed the leg like leggings.
Here every garment is a volume around the body (4 mm grid), surfaced as ONE mesh, then draped with a short cloth simulation in
Joe's rest pose; the result is baked to plain geometry and skinned to Joe_Rig. No simulation runs in an episode.

  REO_ROOT=<repo> REO_OUT=<dir> python3 library/characters/build_office_v3.py     (needs numpy, scipy, scikit-image)
  -> <OUT>/MC01_outfit_office_v3/MC01_outfit_office_v3.blend, collection OUTFIT_office_v3 (hides TShirt, Shorts, Shoes)
"""
import bpy, bmesh, os, sys, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix, diags
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_characters as BC

NAME, COLL = 'MC01_outfit_office_v3', 'OUTFIT_office_v3'
SHIRT, TIE, TROUSERS, BELT, METAL = '#BEC8C4', '#17171A', '#6F6460', '#33241D', '#B9B7B2'
H = 0.004
WZ = BC.WAIST_Z                          # top of the waistband
BELT_H = 0.032
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
sn = lambda n: n.replace('mixamorig:', '')


# ------------------------------------------------------------------------------------------------ mesh <-> numpy
def arr(o):
    me = o.data; v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v)
    M = np.array(o.matrix_world); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('vertices', t)
    return v, t.reshape(-1, 3)


def weights(o):
    W = np.zeros((len(o.data.vertices), len(o.vertex_groups)))
    for i, v in enumerate(o.data.vertices):
        for g in v.groups: W[i, g.group] = g.weight
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9), [g.name for g in o.vertex_groups]


def sample(v, t, step=H / 2):
    """Dense points on triangles."""
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]; L = np.maximum.reduce([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - a, axis=1), np.linalg.norm(c - b, axis=1)])
    out = [v]
    for n in np.unique(np.ceil(L / step).astype(int)):
        k = np.ceil(L / step).astype(int) == n
        ij = np.array([(i / n, j / n) for i in range(n + 1) for j in range(n + 1 - i)])
        out.append((a[k, None] + ij[None, :, :1] * (b - a)[k, None] + ij[None, :, 1:] * (c - a)[k, None]).reshape(-1, 3))
    return np.concatenate(out)


class Grid:
    def __init__(s, lo, hi): s.lo = np.array(lo); s.n = np.ceil((np.array(hi) - s.lo) / H).astype(int); s.ax = [s.lo[k] + H * np.arange(s.n[k]) for k in range(3)]
    def solid(s, pts):
        """Occupancy of the closed-ring slices through pts (filled per z slice)."""
        i = np.round((pts - s.lo) / H).astype(int); i = i[((i >= 0) & (i < s.n)).all(1)]
        g = np.zeros(s.n, bool); g[tuple(i.T)] = True; g = ndi.binary_closing(g, iterations=2)
        for k in range(s.n[2]): g[:, :, k] = ndi.binary_fill_holes(g[:, :, k])
        return g
    def hull(s, pts):
        """Per slice: the filled convex outline of pts (cloth spans the hollows of the body)."""
        from scipy.spatial import ConvexHull
        g = np.zeros(s.n, bool); X, Y = np.meshgrid(s.ax[0], s.ax[1], indexing='ij')
        for k, z in enumerate(s.ax[2]):
            q = pts[np.abs(pts[:, 2] - z) < H * .75][:, :2]
            if len(q) > 12: e = ConvexHull(q).equations; g[:, :, k] = (X[..., None] * e[:, 0] + Y[..., None] * e[:, 1] + e[:, 2] <= 0).all(-1)
        return g
    def sdf(s, g): return (ndi.distance_transform_edt(~g) - ndi.distance_transform_edt(g) + np.where(g, .5, -.5)).astype(np.float32) * H
    def mesh(s, f):
        from skimage.measure import marching_cubes
        f = f.copy(); f[[0, -1]] = f[:, [0, -1]] = f[:, :, [0, -1]] = H             # always closed at the grid's sides
        v, t, _, _ = marching_cubes(f, 0.0); a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
        if (a * np.cross(b, c)).sum() < 0: t = t[:, ::-1]                                # faces outward
        return v * H + s.lo, t
    def at(s, f, p): return ndi.map_coordinates(f, ((np.asarray(p) - s.lo) / H).T, order=1, mode='nearest')


def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)


def new_obj(name, v, f, coll, rig, mats, arm=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], [tuple(int(i) for i in q) for q in f]); me.update()
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]): me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    if arm:
        o.parent = rig; o.matrix_parent_inverse = rig.matrix_world.inverted(); o.modifiers.new('Armature', 'ARMATURE').object = rig
    return o


def set_co(o, v): o.data.vertices.foreach_set('co', np.asarray(v, float).ravel()); o.data.update()


def remesh(name, v, t, coll, rig, mat, size):
    """Even quads from a closed marching-cubes surface."""
    o = new_obj(name, v, t, coll, rig, mat, arm=False); md = o.modifiers.new('r', 'REMESH'); md.mode = 'VOXEL'; md.voxel_size = size
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me; me.name = name
    if not me.materials: me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    return o


def attach(o, rig):
    o.parent = rig; o.matrix_parent_inverse = rig.matrix_world.inverted(); a = o.modifiers.new('Armature', 'ARMATURE'); a.object = rig; o.modifiers.move(len(o.modifiers) - 1, 0)


def lap(o):
    e = np.array([tuple(x.vertices) for x in o.data.edges]); n = len(o.data.vertices)
    A = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr()
    return diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A


def relax(o, n, G=None, f=None, clear=0.0, keep=None):
    """Smoothing (Taubin, no shrinkage) held outside the field f + clear."""
    A = lap(o); v = arr(o)[0]
    for i in range(n):
        d = A @ v - v; v2 = v + .5 * d; v2 = v2 - .53 * (A @ v2 - v2)
        if keep is not None: v2[keep] = v[keep]
        v = v2
    if f is not None: v = push(G, f, v, clear)
    set_co(o, v); return v


def push(G, f, v, clear, it=3):
    v = v.copy()
    for _ in range(it):
        d = G.at(f, v); g = np.stack([G.at(f, v + e) - G.at(f, v - e) for e in np.eye(3) * H], 1); g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
        v += g * np.maximum(clear - d, 0)[:, None]
    return v


def cut(o, pred):
    """Delete faces whose centre satisfies pred(centres array), then stray islands."""
    v = arr(o)[0]; c = np.array([v[list(p.vertices)].mean(0) for p in o.data.polygons]); k = pred(c)
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(k)[0]], context='FACES')
    seen = set(); isl = []
    for f0 in bm.faces:
        if f0 in seen: continue
        st = [f0]; seen.add(f0); cur = []
        while st:
            q = st.pop(); cur.append(q)
            for e in q.edges:
                for g in e.link_faces:
                    if g not in seen: seen.add(g); st.append(g)
        isl.append(cur)
    big = max(isl, key=len); bmesh.ops.delete(bm, geom=[q for i in isl if i is not big for q in i], context='FACES')
    bmesh.ops.delete(bm, geom=[x for x in bm.verts if not x.link_faces], context='VERTS'); bm.to_mesh(o.data); bm.free(); o.data.update()


class Skin:
    """Weight source: weights of the nearest surface point (triangle-interpolated through dense samples)."""
    def __init__(s, o, keep=None):
        v, t = arr(o); W, s.names = weights(o); a = [v]; w = [W]
        for i, j, k in ((1/3, 1/3, 1/3), (.5, .5, 0), (0, .5, .5), (.5, 0, .5)): a.append(v[t[:, 0]] * i + v[t[:, 1]] * j + v[t[:, 2]] * k); w.append(W[t[:, 0]] * i + W[t[:, 1]] * j + W[t[:, 2]] * k)
        s.p, s.w = np.concatenate(a), np.concatenate(w)
        if keep is not None: m = keep(s.p); s.p, s.w = s.p[m], s.w[m]
        s.t = cKDTree(s.p)
    def get(s, p, bones, k=6):
        d, i = s.t.query(p, k); q = 1 / (d + .002); q /= q.sum(1, keepdims=True); W = (s.w[i] * q[:, :, None]).sum(1); out = np.zeros((len(p), len(bones)))
        for a, n in enumerate(s.names):
            if n in bones: out[:, bones.index(n)] += W[:, a]
        return out / np.maximum(out.sum(1, keepdims=True), 1e-9), d[:, 0]


def bind(o, W, bones):
    o.vertex_groups.clear(); W = np.where(W < .004, 0, W); W = W / W.sum(1, keepdims=True)
    for b, n in enumerate(bones):
        i = np.nonzero(W[:, b])[0]
        if len(i):
            g = o.vertex_groups.new(name=n)
            for k in i: g.add([int(k)], float(W[k, b]), 'REPLACE')


def attr(o, name, vals): a = o.data.attributes.new(name, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(vals, np.float32))


def uv(o, fn_uv):
    """Per-vertex uv in metres (cloth coordinates for stitch lines)."""
    l = o.data.uv_layers.new(name='cloth'); idx = np.empty(len(o.data.loops), int); o.data.loops.foreach_get('vertex_index', idx); l.data.foreach_set('uv', np.asarray(fn_uv, np.float32)[idx].ravel())


# ------------------------------------------------------------------------------------------------ materials
class Mat:
    def __init__(s, name, color, rough, sheen=0.0, spec=None):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.nt = s.m.node_tree; s.b = s.nt.nodes['Principled BSDF']; s.col = None; s.h = None; s.c0 = BC.srgb(color)
        s.b.inputs['Base Color'].default_value = s.c0; s.b.inputs['Roughness'].default_value = rough; s.b.inputs['Sheen Weight'].default_value = sheen; s.nrm = None; s.mul = None
        if spec is not None: s.b.inputs['Specular IOR Level'].default_value = spec
    def n(s, t, **kw):
        q = s.nt.nodes.new(t)
        for k, v in kw.items(): setattr(q, k, v)
        return q
    def l(s, a, b): s.nt.links.new(a, b)
    def math(s, op, a, b=None, c=None, clamp=False):
        q = s.n('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, x in enumerate((a, b, c)):
            if x is None: continue
            if isinstance(x, (int, float)): q.inputs[i].default_value = x
            else: s.l(x, q.inputs[i])
        return q.outputs[0]
    def attr(s, name): q = s.n('ShaderNodeAttribute', attribute_type='GEOMETRY', attribute_name=name); return q.outputs['Fac']
    def rest(s): q = s.n('ShaderNodeAttribute', attribute_type='GEOMETRY', attribute_name='rest_position'); return q.outputs['Vector']
    def line(s, d, at=0.0, w=.0008):
        """1 on |d - at| < w, soft edge."""
        return s.math('SUBTRACT', 1.0, s.math('DIVIDE', s.math('ABSOLUTE', s.math('SUBTRACT', d, at)), w), clamp=True)
    def bump(s, h, strength, dist):
        q = s.n('ShaderNodeBump'); q.inputs['Strength'].default_value = strength; q.inputs['Distance'].default_value = dist; s.l(h, q.inputs['Height'])
        if s.nrm: s.l(s.nrm, q.inputs['Normal'])
        s.nrm = q.outputs['Normal']
    def shade(s, fac, amount):
        """multiply colour by 1 - amount * fac"""
        k = s.math('SUBTRACT', 1.0, s.math('MULTIPLY', fac, amount)); s.mul = k if s.mul is None else s.math('MULTIPLY', s.mul, k)
    def noise(s, scale, detail=2.0, stretch=(1, 1, 1)):
        mp = s.n('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; s.l(s.rest(), mp.inputs['Vector'])
        z = s.n('ShaderNodeTexNoise'); z.inputs['Scale'].default_value = scale; z.inputs['Detail'].default_value = detail; s.l(mp.outputs['Vector'], z.inputs['Vector']); return z.outputs['Fac']
    def done(s):
        if s.mul is not None:
            q = s.n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); q.inputs['Factor'].default_value = 1.0; q.inputs['A'].default_value = s.c0
            s.l(s.mul, q.inputs['B']); s.l(q.outputs['Result'], s.b.inputs['Base Color'])
        if s.nrm: s.l(s.nrm, s.b.inputs['Normal'])
        return s.m


def shirting(name, seams=(), edge=False):
    m = Mat(name, SHIRT, .72, sheen=.03); m.bump(m.noise(1100.0), .04, .0004); m.shade(m.noise(30.0, 3.0), .05)
    for a in seams:                                         # a sewn seam: a groove, and a stitch line 5 mm beside it
        d = m.attr(a); g = m.line(d, 0, .0012); m.shade(g, .22); m.bump(m.math('SUBTRACT', 1.0, g), .6, .0009); s_ = m.line(d, .005, .0006); m.shade(s_, .12)
    if edge:                                                # topstitch 5 mm inside the edges of collar, placket and cuffs
        d = m.attr('edge'); s_ = m.line(d, .005, .0007); m.shade(s_, .20); m.bump(m.math('SUBTRACT', 1.0, s_), .5, .0006)
    return m.done()


# ------------------------------------------------------------------------------------------------ cloth
def tuck(o, ring_r, inside=.007):
    """The shirt goes into the trousers: below the belt top it stays `inside` the waistband all round."""
    v = arr(o)[0]; n = len(ring_r); t = np.arctan2(v[:, 1], v[:, 0]) % (2 * math.pi) / (2 * math.pi) * n; i = t.astype(int) % n; f = t - np.floor(t); R_ = ring_r[i] * (1 - f) + ring_r[(i + 1) % n] * f
    r = np.hypot(v[:, 0], v[:, 1]); k = sm(WZ + .030, WZ + .010, v[:, 2]); lim = R_ + .001 - (inside + .001) * sm(WZ + .003, WZ - .004, v[:, 2]); new = np.where(v[:, 2] < WZ + .030, r + (np.minimum(r, lim) - r) * k, r); q = (new / np.maximum(r, 1e-6))[:, None]
    v[:, :2] *= q; set_co(o, v)


def flatten(o, z0, z1, n=25):
    """Plain smoothing of a horizontal band (the cloth bunches where the belt holds it)."""
    A = lap(o); v = arr(o)[0]; k = (sm(z0 - .010, z0, v[:, 2]) * sm(z1 + .012, z1, v[:, 2]) * (np.abs(v[:, 0]) < .21))[:, None]
    for _ in range(n): v = v + .6 * k * (A @ v - v)
    set_co(o, v)


def drape(o, collider, pin, frames=30, grow=.022, bend=2.5, stretch=25.0, gravity=1.0):
    """Short cloth simulation in the rest pose; the draped shape replaces the mesh. pin: 0..1 per vertex."""
    sc = bpy.context.scene; g = o.vertex_groups.new(name='PIN')
    for i, w in enumerate(pin):
        if w > .001: g.add([i], float(w), 'REPLACE')
    if not any(m.type == 'COLLISION' for m in collider.modifiers): collider.modifiers.new('c', 'COLLISION')
    collider.collision.thickness_outer = .003; collider.collision.cloth_friction = 8
    md = o.modifiers.new('cl', 'CLOTH'); s = md.settings; s.quality = 6; s.mass = .15; s.tension_stiffness = s.compression_stiffness = stretch; s.shear_stiffness = stretch * .4; s.bending_stiffness = bend
    s.air_damping = 2; s.tension_damping = s.compression_damping = 10; s.vertex_group_mass = 'PIN'; s.pin_stiffness = 1.0; s.shrink_min = -grow; s.effector_weights.gravity = gravity
    c = md.collision_settings; c.distance_min = .003; c.collision_quality = 2; c.use_self_collision = False
    md.point_cache.frame_start = 1; md.point_cache.frame_end = frames; sc.frame_start, sc.frame_end = 1, frames
    for f in range(1, frames + 1): sc.frame_set(f)
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); v = np.array([tuple(x.co) for x in ev.data.vertices]); o.modifiers.remove(md); o.vertex_groups.remove(g); sc.frame_set(0); set_co(o, v); return v


# ------------------------------------------------------------------------------------------------ garments
class Body: pass


def body(src, rig):
    B = Body(); B.rig = rig; B.src = src
    B.G = G = Grid((-.46, -.24, .02), (.46, .22, 1.53))
    va, ta = arr(src['Arms']); vf, tf = arr(src['Face']); vs, ts = arr(src['TShirt']); vl, tl = arr(src['Legs']); vh, th = arr(src['Shorts'])
    B.ch = {s: [np.array(p) for p in BC._chain(rig, s)] for s in ('Left', 'Right')}
    sl = {v for p in src['TShirt'].data.polygons if p.material_index == 1 for v in p.vertices}; ts = ts[~np.isin(ts, list(sl)).any(1)]
    # Joe has no skin under his tee (it stops at the arms and the neck), so the torso is the tee's own shape
    tee = sample(vs, ts); tee = tee[(np.abs(tee[:, 0]) < .178) & (tee[:, 2] > .89)]; B.torso = G.hull(tee)
    face = sample(vf, tf); face = face[(face[:, 2] < 1.52)]; B.neck = G.solid(face)
    B.legs = G.solid(sample(vl, tl)); hp = sample(vh, th); B.hips = G.hull(hp[hp[:, 2] > .70])
    k = int(round((.915 - G.lo[2]) / H)); B.hips[:, :, k:int(round((WZ + .012 - G.lo[2]) / H))] = B.hips[:, :, k:k + 1]           # the shorts' top slopes; the waistband is level
    # arm: skin radius by (distance along the arm, angle round it), both arms alike; the shoulder end repeats the upper arm
    P = sample(va, ta); u, r, g = armpos(B, P); k = (r < .080) & (np.abs(P[:, 0]) > .17) & (u > .05) & (u < .42); nu, na = 100, 36
    iu, ig = np.clip((u[k] / .005).astype(int), 0, nu - 1), ((g[k] + math.pi) / (2 * math.pi) * na).astype(int) % na; R = np.zeros((nu, na)); np.maximum.at(R, (iu, ig), r[k])
    for i in range(nu):
        q = np.nonzero(R[i])[0]
        if len(q) > na * .6: R[i] = np.interp(np.arange(na), np.r_[q - na, q, q + na], np.tile(R[i, q], 3))
        else: R[i] = np.nan
    ok = np.nonzero(np.isfinite(R[:, 0]))[0]; R = np.stack([np.interp(np.arange(nu), ok, R[ok, j]) for j in range(na)], 1); R = ndi.gaussian_filter(R, (3, 1.5), mode=('nearest', 'wrap'))
    X = np.stack(np.meshgrid(*G.ax, indexing='ij'), -1); near = (np.abs(X[..., 0]) > .06) & (X[..., 2] > .85); u, r, g = armpos(B, X[near])
    fa = r - ndi.map_coordinates(R, (u / .005, (g + math.pi) / (2 * math.pi) * na - .5), order=1, mode='grid-wrap' if False else 'nearest'); fa = np.maximum(fa, -u - .015)
    B.farm = np.full(G.n, .10, np.float32); B.farm[near] = fa; print('arm radii mm', (R[[10, 25, 40, 55, 70]].mean(1) * 1000).round(1))
    B.skin = np.minimum.reduce([G.sdf(B.torso) + .008, B.farm, G.sdf(B.neck), G.sdf(B.legs)])
    B.fneck = G.sdf(B.neck); B.vl = vl; B.vh = vh
    return B


def armpos(B, p):
    """Distance along shoulder-elbow-wrist (negative inside the shoulder), distance from that line, angle round it (mirrored
    left/right); the side is the sign of x."""
    p = np.asarray(p, float); m = p.copy(); m[:, 0] = np.abs(m[:, 0]); a, b, c = B.ch['Left']; R = np.full(len(p), 9.0); U = np.zeros(len(p)); A = np.zeros(len(p)); acc = 0
    for i, (s, e) in enumerate(((a, b), (b, c))):
        L = np.linalg.norm(e - s); d = (e - s) / L; t = np.clip((m - s) @ d, -1 if i == 0 else 0, L if i == 0 else 9); q = m - s - t[:, None] * d; r = np.linalg.norm(q, axis=1)
        x = np.cross(d, [0, 1, 0]); x /= np.linalg.norm(x); y = np.cross(d, x); w = r < R; R[w] = r[w]; U[w] = acc + t[w]; A[w] = np.arctan2(q[w] @ y, q[w] @ x); acc += L
    return U, R, A


CUFF = .285                              # sleeves end here (shoulder joint -> along the arm, elbow at .217): below the elbow


def neckline(th):
    """Height of the collar seam at angle th (front = -90 deg): low at the front, rising to the back."""
    b = (1 + np.sin(th)) / 2; return 1.401 + .052 * np.maximum(b, 0) ** .55


def collar_r(th):
    """Outer radius of the collar stand (the shirt inside it is cut away above the neckline)."""
    b = np.sin(th); return np.where(b < 0, .079 + np.abs(b) * .002, .079 - b * .011)


def make_shirt(B, coll, rig, mat):
    G = B.G; X, Y, Z = np.meshgrid(*G.ax, indexing='ij', sparse=True)
    ft = ndi.gaussian_filter(G.sdf(B.torso), 2.0); ease = -.010 + .012 * sm(WZ + .002, WZ + .055, Z) - .004 * sm(1.18, 1.34, Z)
    ft = ft - ease; fa = B.farm - .002 - .011 * sm(1.36, 1.22, Z)
    f = smin(ft, fa, .045); f = smin(f, ndi.gaussian_filter(B.fneck, 1.0) - .006, .012)
    v, tri = G.mesh(f.astype(np.float32)); o = remesh('OUT3_Shirt', v, tri, coll, rig, mat, .0075)
    relax(o, 12)
    def out(c):
        u, r, _ = armpos(B, c); th = np.arctan2(c[:, 1] + .01, c[:, 0])
        return (c[:, 2] < WZ - .040) | ((u > CUFF - .006) & (r < .10)) | ((np.hypot(c[:, 0], c[:, 1] + .01) < collar_r(th)) & (c[:, 2] > neckline(th) + .003)) | (c[:, 2] > 1.475) | ((c[:, 2] > 1.44) & (c[:, 1] < -.03))
    cut(o, out); return o


def tri_collider(B, coll, rig):
    v, t = B.G.mesh(ndi.gaussian_filter(B.skin, .8) - .001); return remesh('TMP_body', v, t, coll, rig, bpy.data.materials.new('LIB_tmp'), .008)


def shirt_pins(B, o):
    v = arr(o)[0]; u, r, _ = armpos(B, v); th = np.arctan2(v[:, 1] + .01, v[:, 0]); arm = r < .095
    top = sm(.045, .018, neckline(th) - v[:, 2]) * (np.hypot(v[:, 0], v[:, 1] + .01) < .14)
    return np.maximum.reduce([top, sm(WZ + .006, WZ - .002, v[:, 2]) * ~arm, sm(CUFF - .035, CUFF - .012, u) * arm, .5 * sm(.045, .02, np.abs(v[:, 0])) * (v[:, 1] < -.03)])


def shirt_weights(B, o, bones):
    v = arr(o)[0]; u, r, _ = armpos(B, v); S = B.src
    tee, _ = B.S['tee'].get(v, bones); arm, _ = B.S['arms'].get(v, bones); face, df = B.S['face'].get(v, bones)
    k = (sm(.03, .11, u) * sm(.100, .072, r))[:, None]; W = tee * (1 - k) + arm * k
    k = (sm(.050, .022, df) * sm(1.33, 1.37, v[:, 2]))[:, None]; W = W * (1 - k) + face * k
    A = lap(o)
    for _ in range(12): W = .5 * W + .5 * (A @ W)
    return W


def edge_grid(nu, nv, closed=False):
    f = []
    for i in range(nu if closed else nu - 1):
        for j in range(nv - 1): f.append((i * nv + j, ((i + 1) % nu) * nv + j, ((i + 1) % nu) * nv + j + 1, i * nv + j + 1))
    return f


def make_collar(B, shirt, coll, rig, mat, bones, Wshirt):
    """Point collar: a 30 mm stand buttoned close round the neck, a tight fold, and a flat leaf with sharp points lying on the shirt.
    One sheet, 2 mm thick, dense enough to need no subdivision."""
    G = B.G; c = np.array([0.0, -.01]); st = BC.bvh_of(shirt); n = 161; g0 = math.radians(5.0)
    zs = np.arange(1.38, 1.52, .004); ths = np.linspace(-math.pi, math.pi, 121)
    R = np.zeros((len(zs), len(ths))); bv = BC.bvh_of(B.src['Face'])
    for i, z in enumerate(zs):
        for j, t in enumerate(ths):
            d = Vector((math.cos(t), math.sin(t), 0)); h = bv.ray_cast(Vector((c[0], c[1], z)) + d * .13, -d, .13); R[i, j] = (h[0] - Vector((c[0], c[1], z))).length if h[0] else np.nan
    for j in range(len(ths)):                               # the neck only (no chin, no shoulder)
        col = R[:, j]; bad = ~np.isfinite(col) | (col > .095)
        if bad.any() and not bad.all(): col[bad] = np.interp(zs[bad], zs[~bad], col[~bad])
    R = ndi.gaussian_filter(R, (1.0, 2.0), mode=('nearest', 'wrap'))
    rad = lambda z, t: ndi.map_coordinates(R, [np.atleast_1d((z - zs[0]) / .004), np.atleast_1d(((t + math.pi) % (2 * math.pi)) / (ths[1] - ths[0]))], order=1, mode='nearest')[0]
    def on_shirt(p, o_, lift):                              # first shirt surface met coming from outside/above along o_
        h = st.ray_cast(Vector(p) + Vector(o_) * .12, -Vector(o_), .20); return None if h[0] is None else np.array(h[0]) + np.array(h[1] if h[1].dot(Vector(o_)) > 0 else -h[1]) * lift
    rows = []; UV = []; EDGE = []; NS, NL = 8, 15
    for k in range(n):
        s = -1 + 2 * k / (n - 1); t = math.pi / 2 + s * (math.pi - g0); phi = math.pi - abs(s) * (math.pi - g0)      # phi 0 at the front
        o_ = np.array([math.cos(t), math.sin(t), 0]); hs = .031 + .007 * float(sm(.6, 2.6, phi)); z0 = float(neckline(np.array(t))) - .002
        zt = z0 + hs; r0 = max(rad(z0, t), rad(z0 + .006, t)) + .0030; rt = max(rad(zt, t), rad(zt - .006, t)) + .0030
        r0 = max(r0, rt); col = []
        col.append(np.array([c[0], c[1], z0 - .009]) + o_ * (r0 + .013))                                               # hidden foot under the shirt: closes the seam
        for j in range(NS - 1): q = j / (NS - 2); col.append(np.array([c[0], c[1], z0 + hs * q]) + o_ * (r0 + (rt - r0) * q))
        top = np.array([c[0], c[1], zt]) + o_ * (rt + .0022) + np.array([0, 0, .0022]); col.append(top)
        pt = float(sm(math.radians(66), math.radians(5), phi)) ** 1.5                                                  # 1 at the points
        L = hs + .005 + (.066 - hs - .005) * pt                                                                          # leaf length along the cloth
        sgn = 1 if math.cos(t) > 0 else -1; side = np.array([sgn, 0, 0.0])
        dn = np.array([0, 0, -1.0]) + o_ * (.45 - .17 * pt) + side * .62 * pt; dn /= np.linalg.norm(dn)
        start = np.array([c[0], c[1], zt]) + o_ * (rt + .0044); leaf = []
        for j in range(1, NL):
            q = j / (NL - 1); p = start + dn * L * q; oo = o_ * .75 + np.array([0, 0, .66 * (1 - pt)])
            oo = oo / np.linalg.norm(oo); hit = on_shirt(p, oo, .0036)
            if hit is not None and np.dot(hit - p, oo) > 0: p = hit
            elif hit is not None: p = p + (hit - p) * float(sm(.35, 1.0, q))                                             # settle onto the shirt
            leaf.append(p)
        col += [start] + leaf; rows.append(col); m = len(col)
        arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(col), axis=0), axis=1))]; UV.append(arc)
    V = np.array(rows)                                       # n x m x 3
    q = ndi.gaussian_filter1d(V[:, NS:], 4.0, axis=0, mode='nearest'); ph = np.minimum(np.arange(n), n - 1 - np.arange(n)); k = sm(4, 26, ph)[:, None, None]; V[:, NS:] = V[:, NS:] * (1 - k) + q * k
    for _ in range(3):                                       # fair the leaf along the neck and down it; points and front edges stay sharp
        q = V.copy(); q[2:-2, NS:] = (V[1:-3, NS:] + 2 * V[2:-2, NS:] + V[3:-1, NS:]) / 4; V = q
        q = V.copy(); q[:, NS + 2:-1] = (V[:, NS + 1:-2] + 2 * V[:, NS + 2:-1] + V[:, NS + 3:]) / 4; V = q
    for _ in range(4):                                       # never inside the shirt; the correction is smoothed so edges stay clean
        D = np.zeros_like(V)
        for a in range(n):
            for b in range(NS + 3, m):
                h = st.find_nearest(Vector(V[a, b])); d = (Vector(V[a, b]) - h[0]).dot(h[1])
                if h[3] < .02 and d < .0034: D[a, b] = np.array(h[1]) * (.0034 - d)
        D[:, NS:] = np.maximum(1, 1.3) * ndi.gaussian_filter(D[:, NS:], (3, 1.5, 0), mode='nearest'); V = V + D
    along = np.r_[np.zeros((1, m)), np.cumsum(np.linalg.norm(np.diff(V, axis=0), axis=2), axis=0)]
    down = np.array(UV); E = np.minimum(np.minimum(along, along[-1] - along), down[:, -1:] - down); E[:, :NS + 1] = .03
    o = new_obj('OUT3_Collar', V.reshape(-1, 3), edge_grid(n, m), coll, rig, mat); attr(o, 'edge', E.ravel())
    so = o.modifiers.new('Solidify', 'SOLIDIFY'); so.thickness = .0018; so.offset = 0
    sv = arr(shirt)[0]; tr = cKDTree(sv); base = V[:, NS // 2]; W = np.zeros((n, len(bones))); d, i = tr.query(V[:, 1], 6); W = Wshirt[i].mean(1)
    W = ndi.gaussian_filter1d(W, 5, axis=0, mode='nearest'); W /= W.sum(1, keepdims=True); WL = np.repeat(W[:, None], m, 1)
    d, i = tr.query(V[:, NS:].reshape(-1, 3), 8); ws = Wshirt[i].mean(1).reshape(n, m - NS, -1); q = np.linspace(0, 1, m - NS)[None, :, None] ** .7   # leaf eases into the shirt under it
    WL[:, NS:] = WL[:, NS:] * (1 - q) + ws * q; WL = ndi.gaussian_filter(WL, (3, 1.5, 0), mode='nearest'); bind(o, WL.reshape(n * m, -1), bones)
    f = V[0]; return o, V, NS, st, c, rad


def front_y(st, x, z):
    for k in range(12):                                     # above the neckline: the highest cloth below
        h = st.ray_cast(Vector((x, -.6, z - .003 * k)), Vector((0, 1, 0)))
        if h[0] is not None and h[0].y < -.02: return h[0].y
    raise RuntimeError(f'no shirt front at {x:.3f} {z:.3f}')


def strip(name, B, st, coll, rig, mat, zs, half, lift, bones, Wf, crown=0.0, nx=9, thick=.0016, tip=0.0, y0=None):
    """Cloth strip on the shirt front: half(z) half width; follows a smoothed front line; tip > 0 ends in a point."""
    ys = np.array([min(front_y(st, x, max(z, WZ + .004)) for x in (-.012, 0, .012)) for z in zs]); ys = ndi.gaussian_filter1d(ys, 3)
    V = []; E = []
    for z, y in zip(zs, ys):
        for i in range(nx):
            u = -1 + 2 * i / (nx - 1); x = u * half(z); yy = min(front_y(st, x, max(z, WZ + .004)), y + .0015); zz = z
            if tip: q = np.clip((zs[0] - z) / (zs[0] - zs[-1]), 0, 1); zz = z - tip * (1 - abs(u)) * sm(.80, 1.0, q)
            V.append((x, yy - lift - crown * (1 - u * u), zz)); E.append(half(z) * (1 - abs(u)))
    o = new_obj(name, V, edge_grid(len(zs), nx), coll, rig, mat); attr(o, 'edge', E); so = o.modifiers.new('Solidify', 'SOLIDIFY'); so.thickness = thick; so.offset = 0
    W = Wf(np.array(V) * [0.2, 1, 1]); W = ndi.gaussian_filter(W.reshape(len(zs), nx, -1), (3, 9, 0), mode='nearest').reshape(len(V), -1); bind(o, W, bones); return o


def make_tie(B, V, st, c, rad, coll, rig, mat, bones, Wf):
    NS = 8; z_top = V[0, NS - 1, 2] + .001; yk = min(V[0, NS - 1, 1], V[0, 1, 1]); K = []
    n, zk = 32, np.linspace(0, 1, 15); hk = .036
    for q in zk:                                             # knot: rounded, tapering, a little fuller low down, tucked at both ends
        z = z_top - hk * q; w = (.0178 - .0062 * q) * (1 - .25 * sm(.88, 1, q)); d = .0095 * (1 - .55 * (1 - sm(0, .16, q))) * (1 - .35 * sm(.8, 1, q)); yb = min(yk, front_y(st, 0, min(z, 1.392))) - .001
        for k in range(n):
            a = 2 * math.pi * k / n; ca, sa = math.cos(a), math.sin(a); e = .72
            K.append((w * np.sign(ca) * abs(ca) ** e + .0010 * math.sin(q * 3), yb - d * .35 + d * np.sign(sa) * abs(sa) ** e, z - .003 * ca * (1 - q)))
    f = [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(len(zk) - 1) for k in range(n)] + [tuple(range(n))[::-1], tuple((len(zk) - 1) * n + k for k in range(n))]
    f = [q[::-1] for q in f]
    kn = new_obj('OUT3_TieKnot', K, f, coll, rig, mat); attr(kn, 'edge', np.full(len(K), .05)); W = Wf(np.array([[0, yk, z_top - .034]])); bind(kn, np.repeat(W, len(K), 0), bones)
    zs = np.linspace(z_top - hk + .010, WZ + .020, 60); L = zs[0] - zs[-1]
    half = lambda z: .0085 + .0145 * float(sm(0, .9, (zs[0] - z) / L)) ** .8
    bl = strip('OUT3_Tie', B, st, coll, rig, mat, zs, half, .0060, bones, Wf, crown=.0012, tip=.024, thick=.0022)
    bv = []; m = 24                                          # the band under the collar leaf, either side of the knot
    for k in range(m):
        t = -math.pi / 2 + math.radians(-42 + 84 * k / (m - 1)); o_ = np.array([math.cos(t), math.sin(t), 0]); z0 = float(neckline(np.array(t)))
        for q in (.004, .029): r = max(rad(z0, t), rad(z0 + .006, t), rad(z0 + .029, t)) + .0052; bv.append(np.array([c[0], c[1], z0 + q]) + o_ * r)
    bd = new_obj('OUT3_TieBand', bv, edge_grid(m, 2), coll, rig, mat); attr(bd, 'edge', np.full(len(bv), .05)); W = Wf(np.array(bv)); W = np.repeat(W[::2], 2, 0); bind(bd, W, bones)
    return [kn, bl, bd]


def make_cuffs(B, shirt, coll, rig, mat, bones, Wf):
    """Two turned-back layers per sleeve, slightly tilted and uneven, over the sleeve's end."""
    out = []; st = BC.bvh_of(shirt); rng = np.random.default_rng(4)
    for s in ('Left', 'Right'):
        a, b, e = B.ch[s]; ax = (e - b) / np.linalg.norm(e - b); up = np.cross(ax, [0, 1, 0]); up /= np.linalg.norm(up); w = np.cross(ax, up); L0 = np.linalg.norm(b - a)
        base = CUFF - L0; n = 72; ang = np.linspace(0, 2 * math.pi, n, endpoint=False); r = np.zeros(n)
        for k, t in enumerate(ang):
            d = up * math.cos(t) + w * math.sin(t); rr = []
            for u in np.linspace(base - .040, base, 6): 
                p = b + ax * u; h = st.ray_cast(Vector(p + d * .12), Vector(-d), .12); rr.append(np.linalg.norm(np.array(h[0]) - p) if h[0] else 0)
                rr.append(-float(0))
            r[k] = max(rr)
        r = np.where(r > np.median(r) * 1.35, np.median(r), r); r = ndi.gaussian_filter1d(r, 3, mode='wrap')
        for lay, (u0, u1, off) in enumerate(((base - .040, base + .010, .0022), (base - .031, base + .003, .0056))):
            V = []; E = []; nv = 15; ph = rng.uniform(0, 6, 4)
            for k, t in enumerate(ang):
                d = up * math.cos(t) + w * math.sin(t); tilt = .0045 * math.sin(t + ph[0]) + .0015 * math.sin(2 * t + ph[1])
                for j in range(nv):
                    q = j / (nv - 1); u = u0 + (u1 - u0) * q + tilt; rd = math.sin(math.pi * min(1, max(0, q))) ** .5
                    fold = .0011 * math.sin(3 * t + 5 * q + ph[2]) + .0008 * math.sin(7 * t - 4 * q + ph[3])
                    V.append(b + ax * u + d * (r[k] + off - .0035 * (1 - rd) * (1 if q > .5 else .8) + fold * rd)); E.append(min(q, 1 - q) * (u1 - u0) + (.0 if lay else .004))
            o = new_obj(f'OUT3_Cuff{s[0]}{lay}', V, edge_grid(n, nv, True), coll, rig, mat); attr(o, 'edge', E); so = o.modifiers.new('Solidify', 'SOLIDIFY'); so.thickness = .0022; so.offset = 0
            W = Wf(np.array(V)); bind(o, W, bones); out.append(o)
    return out


def leg_tables(B):
    """Leg centre and skin half extents by height, right-left symmetric."""
    z = np.arange(.05, .67, .01); T = []
    v = B.vl[np.abs(B.vl[:, 0]) > 0].copy(); v[:, 0] = np.abs(v[:, 0])
    for q in z:
        s = v[np.abs(v[:, 2] - q) < .012]
        if q < .11: s = s[s[:, 1] > -.03]
        T.append([(s[:, k].min() + s[:, k].max()) / 2 for k in (0, 1)] + [(s[:, k].max() - s[:, k].min()) / 2 for k in (0, 1)])
    return z, ndi.gaussian_filter1d(np.array(T), 3, axis=0, mode='nearest')


CREASE_X = lambda z: np.interp(z, [.05, .10, .49, .75, .95], [.142, .140, .112, .098, .088])


def make_trousers(B, coll, rig, mat):
    G = B.G; X, Y, Z = np.meshgrid(*G.ax, indexing='ij', sparse=True); z = G.ax[2]; tz, T = leg_tables(B)
    cy = np.interp(z, tz, T[:, 1]); cy = np.interp(z, [.04, .12, .30, .49, .62, .80], [.030, .030, .034, .010, -.004, -.003]); sa, sb = np.interp(z, tz, T[:, 2]), np.interp(z, tz, T[:, 3]); cx = CREASE_X(z)
    a = np.maximum(np.interp(z, [.04, .49, .72, .79, .88], [.073, .080, .092, .092, .078]), sa + .009); b = np.maximum(np.interp(z, [.04, .49, .72, .79, .88], [.091, .094, .113, .118, .100]), sb + .012)
    a, b = (ndi.gaussian_filter1d(q, 5, mode='nearest') for q in (a, b)); a, b, cx, cy = (q[None, None, :] for q in (a, b, cx, cy))
    N = ndi.gaussian_filter(np.random.default_rng(3).standard_normal(G.n), (9, 9, 3.0)); N += .6 * np.roll(np.roll(N, 3, 0), 2, 2); N = N / N.std() * .8                    # soft uneven creases, longer round the leg than along it
    f = None
    for sd in (-1, 1):
        dx, dy = (X - sd * cx) / a, (Y - cy) / b; r = np.hypot(dx, dy); th = np.arctan2(dy, dx); crease = 1 + .050 * np.exp(-((np.abs(np.abs(th) - math.pi / 2)) / .13) ** 1.0)
        fr = sm(.0, -.6, dy); fold = N * (.0060 * np.exp(-((Z - .10) / .055) ** 2) * (.4 + .6 * fr) + .0012 * sm(.80, .3, Z))                                        # break over the shoe
        fold = fold + N * .0045 * np.exp(-((Z - .50) / .08) ** 2) * sm(-.3, .6, dy)                                # soft folds behind the knee
        g = (r / crease - 1) * np.minimum(a, b) - fold; f = g if f is None else smin(f, g, .010)
    f = np.maximum(f, (Z - .86) * .8)
    hips = ndi.gaussian_filter(G.sdf(B.hips), 2.2) - .002; hips = hips + .003 + 9 * np.maximum(0, .885 - .45 * np.abs(X) - Z) ** 2     # the seat fades into the legs, no ledge at the fork
    f = smin(f, hips, .032)
    skin = ndi.gaussian_filter(G.sdf(B.legs), 1.0) - .007; f = smin(f, np.where(Z > .11, skin, 1.0), .006)
    xa = np.abs(X); front = sm(.02, -.03, Y)
    for x0, dep, le in ((.088, .0065, .20), (.052, .0050, .13)):   # two pleats a side, opening under the waistband
        q = (xa - x0 - .10 * np.maximum(0, WZ - .04 - Z) * (x0 < .06) * .3) / .010; f = f + front * dep * sm(WZ - .03 - le, WZ - .05, Z) * (np.exp(-(q - .55) ** 2 * 3) - .55 * np.exp(-(q + .9) ** 2 * 1.2))
    v, t = G.mesh(f.astype(np.float32)); o = remesh('OUT3_Trousers', v, t, coll, rig, mat, .0085); relax(o, 5)
    v = arr(o)[0]; v[:, 2] = np.where(np.abs(v[:, 2] - (WZ - .002)) < .004, v[:, 2], v[:, 2]); set_co(o, v)
    M = o.data; bm = bmesh.new(); bm.from_mesh(M)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, WZ - .002), plane_no=(0, 0, 1), clear_outer=True)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, .04, .036), plane_no=(0, .10, -1), clear_outer=True); bm.to_mesh(M); bm.free(); return o


def trouser_weights(B, o, bones):
    v = arr(o)[0]; W = np.zeros((len(v), len(bones))); L = B.S['legs']
    for sd in (-1, 1):                                       # each leg reads its own leg only
        k = (v[:, 0] > 0) == (sd > 0); W[k] = B.S['legs' + 'LR'[sd < 0]].get(v[k], bones, 10)[0]
    ix = lambda n: bones.index('mixamorig:' + n); up = np.zeros_like(W); side = sm(-.05, .05, v[:, 0]); up[:, ix('LeftUpLeg')] = side; up[:, ix('RightUpLeg')] = 1 - side
    k = sm(.60, .68, v[:, 2])[:, None]; W = W * (1 - k) + up * k
    hip = np.zeros_like(W); hip[:, ix('Hips')] = 1; h = sm(.76, .93, v[:, 2])[:, None]; W = W * (1 - h) + hip * h
    A = lap(o)
    for _ in range(25): W = .5 * W + .5 * (A @ W)
    return W


def ring(tree, z, n=160, c=(0, .0)):
    r = []
    for k in range(n):
        t = 2 * math.pi * k / n; d = Vector((math.cos(t), math.sin(t), 0)); h = tree.ray_cast(Vector((c[0], c[1], z)) + d * .3, -d, .3); r.append((h[0] - Vector((c[0], c[1], z))).length)
    return ndi.gaussian_filter1d(np.array(r), 2, mode='wrap')


def box(cx, cz, y, w, h, d, r=.001):
    v = [(cx + sx * w / 2, y + sy * d / 2, cz + sz * h / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    return v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def make_belt(B, tr, coll, rig, mats, bones, Wt):
    """Flat leather belt 32 mm high over the waistband, five loops, a framed buckle with a prong and a keeper."""
    leather, metal, cloth = mats; bt = BC.bvh_of(tr); z1 = WZ + .003; z0 = z1 - BELT_H; n = 200; r = np.maximum.reduce([ring(bt, z, n) for z in (z0 + .001, (z0 + z1) / 2, WZ - .006)]) + .0030; ang = 2 * math.pi * np.arange(n) / n
    prof = [(0, 0), (.0024, .0012), (.0034, .004), (.0036, BELT_H / 2), (.0034, BELT_H - .004), (.0024, BELT_H - .0012), (0, BELT_H), (-.004, BELT_H - .001)]
    V = [((r[k] + a) * math.cos(ang[k]), (r[k] + a) * math.sin(ang[k]), z0 + h) for k in range(n) for a, h in prof]; E = [min(h, BELT_H - h) for k in range(n) for a, h in prof]
    belt = new_obj('OUT3_Belt', V, edge_grid(n, len(prof), True), coll, rig, leather); attr(belt, 'edge', E)
    hip = np.zeros((1, len(bones))); hip[0, bones.index('mixamorig:Hips')] = 1; bind(belt, np.repeat(hip, len(V), 0), bones); out = [belt]
    rr = lambda t: np.interp(t % (2 * math.pi), np.r_[ang, 2 * math.pi], np.r_[r, r[0]]); zc = (z0 + z1) / 2; yb = -rr(1.5 * math.pi) - .0036
    def bar(P, name, m, w, d, cyc=False):
        cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = d; cu.bevel_resolution = 3; s = cu.splines.new('POLY'); s.points.add(len(P) - 1); s.use_cyclic_u = cyc
        for q, p in zip(s.points, P): q.co = (*p, 1)
        ob = bpy.data.objects.new(name, cu); coll.objects.link(ob); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(ob); v = np.array([tuple(q.co) for q in me.vertices]); f = [tuple(p.vertices) for p in me.polygons]
        o = new_obj(name, v, f, coll, rig, m); bind(o, np.repeat(hip, len(v), 0), bones); out.append(o)
    bw, bh, q = .019, .0205, .004; y = yb - .0022
    fr = [(bw - q + q * math.cos(t), y, zc + bh - q + q * math.sin(t)) for t in np.linspace(0, math.pi / 2, 5)] + [(-bw + q + q * math.cos(t), y, zc + bh - q + q * math.sin(t)) for t in np.linspace(math.pi / 2, math.pi, 5)] + [(-bw + q + q * math.cos(t), y, zc - bh + q + q * math.sin(t)) for t in np.linspace(math.pi, 1.5 * math.pi, 5)] + [(bw - q + q * math.cos(t), y, zc - bh + q + q * math.sin(t)) for t in np.linspace(1.5 * math.pi, 2 * math.pi, 5)]
    bar(fr, 'OUT3_Buckle', metal, 0, .0021, True); bar([(-bw, y - .0006, zc), (0, y - .0022, zc), (bw - .001, y - .0020, zc)], 'OUT3_BuckleProng', metal, 0, .0015)
    def loop(t, w, m, name, lift, zz0, zz1):
        d = np.array([math.cos(t), math.sin(t), 0]); tn = np.array([-d[1], d[0], 0]); R_ = rr(t); V = []; P = [(-.001, zz0), (lift, zz0 + .001), (lift + .0008, (zz0 + zz1) / 2), (lift, zz1 - .001), (-.001, zz1)]
        for a, z in P:
            for u in (-w / 2, w / 2): V.append(d * (R_ + a) + tn * u + np.array([0, 0, z]))
        o = new_obj(name, V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(P) - 1)], coll, rig, m); so = o.modifiers.new('Solidify', 'SOLIDIFY'); so.thickness = .0016; so.offset = 1; attr(o, 'edge', np.full(len(V), .05)); 
        for n_ in ('sSide', 'sFly', 'sPocket', 'sHem', 'sBand', 'sCrease'): attr(o, n_, np.full(len(V), 9.))
        bind(o, np.repeat(hip, len(V), 0), bones); out.append(o)
    for i, t in enumerate((-math.pi / 2 - .62, -math.pi / 2 + .62, .25, math.pi - .25, math.pi / 2)): loop(t, .010, cloth, f'OUT3_Loop{i}', .0052, z0 - .006, z1 + .003)
    loop(-math.pi / 2 + .30, .009, leather, 'OUT3_Keeper', .0050, z0 - .001, z1 + .001)
    return out


def make_shoes(B, coll, rig, mats, bones):
    """Plain black derby on Joe's own shoe shape: smooth leather upper, welt, thick rubber sole with a heel, laces."""
    leather, rubber, lace = mats; v, t = arr(B.src['Shoes']); S = Skin(B.src['Shoes']); out = []
    G = Grid((-.23, -.19, -.02), (.23, .14, .13)); P = sample(v, t, .0018)
    for sd in (1, -1):
        p = P[P[:, 0] * sd > 0]; g = np.zeros(G.n, bool); i = np.round((p - G.lo) / H).astype(int); g[tuple(i.T)] = True; g = ndi.binary_closing(g, iterations=2)
        for k in range(G.n[2]): g[:, :, k] = ndi.binary_fill_holes(g[:, :, k])
        f = ndi.gaussian_filter(G.sdf(g), 1.8); foot = g[:, :, 6:12].any(2)                                            # footprint
        fd = np.pad(foot, 0); d2 = (ndi.distance_transform_edt(~fd) - ndi.distance_transform_edt(fd)) * H; d2 = ndi.gaussian_filter(d2, 1.5)[:, :, None]
        X, Y, Z = np.meshgrid(*G.ax, indexing='ij', sparse=True)
        vm, tm = G.mesh(np.maximum(f - .001, .016 - Z).astype(np.float32)); o = remesh(f'OUT3_Shoe{"LR"[sd < 0]}', vm, tm, coll, rig, leather, .006); relax(o, 8); attach(o, rig); vv = arr(o)[0]; bind(o, S.get(vv, bones)[0], bones); out.append(o)
        attr(o, 'sToe', vv[:, 1] + .083 + 6.0 * (vv[:, 0] - sd * .146) ** 2)
        # sole outline as stacked rings
        from skimage.measure import find_contours
        c = max(find_contours(d2[:, :, 0], .0022), key=len); c = c[:-1] * H + G.lo[:2]; q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[c, c[:1]], axis=0), axis=1))]; n = 120; s_ = np.linspace(0, q[-1], n, endpoint=False); cc = np.stack([np.interp(s_, q, np.r_[c[:, k], c[:1, k]]) for k in (0, 1)], 1); cc = np.stack([ndi.gaussian_filter1d(cc[:, k], 1.5, mode='wrap') for k in (0, 1)], 1)
        tg = np.roll(cc, -1, 0) - np.roll(cc, 1, 0); nm = np.stack([tg[:, 1], -tg[:, 0]], 1); nm /= np.linalg.norm(nm, axis=1, keepdims=True); ctr = cc.mean(0); nm *= np.sign(((cc - ctr) * nm).sum(1).mean())
        def rings(prof, name, sel, m):
            V = [(*(c0 + n0 * a), z) for a, z in prof for c0, n0 in zip(sel, nm_)]; k = len(sel); F = [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(len(prof) - 1) for i in range(k)] + [tuple(range(k))[::-1], tuple((len(prof) - 1) * k + i for i in range(k))]
            o = new_obj(name, V, F, coll, rig, m); o.data.polygons[-1].use_smooth = o.data.polygons[-2].use_smooth = False
            bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); bind(o, S.get(np.array(V), bones)[0], bones); out.append(o)
        nm_ = nm; zlow = np.where(cc[:, 1] > .030, 0.0, .0)
        rings([(-.004, .0005), (-.0012, .0008), (0, .003), (.0006, .013), (.0003, .0145), (-.0022, .0150), (-.0022, .0165), (.0012, .0170), (.0020, .0190), (.0012, .0212), (-.004, .0225)], f'OUT3_Sole{"LR"[sd < 0]}', cc, rubber)
        # laces: four short bars across the instep, over a tongue-side seam
        bv = BC.bvh_of(o); L = []
        for i, y in enumerate((-.052, -.038, -.024, -.010)):
            pts = []; xc = sd * (.1435)
            for u in np.linspace(-1, 1, 9): h = bv.ray_cast(Vector((xc + u * .0135, y + .004 * abs(u), .2)), Vector((0, 0, -1)), .3); pts.append((h[0] + Vector((0, -.0003, .0016 - .0022 * abs(u) ** 4))) if h[0] else None)
            if None in pts: continue
            cu = bpy.data.curves.new('l', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .0017; cu.bevel_resolution = 2; s = cu.splines.new('POLY'); s.points.add(8)
            for a, b in zip(s.points, pts): a.co = (*b, 1)
            ob = bpy.data.objects.new('l', cu); coll.objects.link(ob); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(ob)
            k = sum(len(x[0]) for x in L); L.append((np.array([tuple(q.co) for q in me.vertices]), [tuple(j + k for j in p.vertices) for p in me.polygons]))
        V = np.concatenate([x[0] for x in L]); F = [f for x in L for f in x[1]]; lo = new_obj(f'OUT3_Laces{"LR"[sd < 0]}', V, F, coll, rig, lace); bind(lo, S.get(V, bones)[0], bones); out.append(lo)
    return out


def make_socks(B, coll, rig, mat):
    s = BC.dup(B.src['Legs'], 'OUT3_Socks', coll); s.data.materials.clear(); s.data.materials.append(mat)
    for p in s.data.polygons: p.material_index = 0
    M = s.matrix_world; N = M.to_3x3(); new = {v.index: M @ v.co + (N @ v.normal).normalized() * .0022 for v in s.data.vertices}; BC.set_world(s, new); BC.delete_verts(s, lambda p: p.z > .30); return s


def main():
    import time; T0 = time.time(); lap_ = lambda m: print(f'{time.time() - T0:6.1f} s  {m}', flush=True)
    bpy.ops.wm.open_mainfile(filepath=BC.SRC); src = {o.name: o for o in bpy.data.objects}; rig = src['Joe_Rig']
    for o in src.values():
        if o.type == 'ARMATURE': o.data.pose_position = 'REST'
        elif o.type == 'MESH' and o.data.shape_keys:
            for k in o.data.shape_keys.key_blocks[1:]: k.value = 0
    bpy.context.view_layer.update(); bpy.context.scene.gravity = (0, 0, -9.81)
    oc = bpy.data.collections.new(COLL); bpy.context.scene.collection.children.link(oc); tmp = bpy.data.collections.new('TMP'); bpy.context.scene.collection.children.link(tmp)
    bones = [b.name for b in rig.data.bones]; B = body(src, rig)
    B.S = dict(tee=Skin(src['TShirt']), arms=Skin(src['Arms'], lambda p: np.abs(p[:, 0]) > .14), face=Skin(src['Face'], lambda p: p[:, 2] < 1.50), legs=Skin(src['Legs']), legsL=Skin(src['Legs'], lambda p: p[:, 0] > 0), legsR=Skin(src['Legs'], lambda p: p[:, 0] < 0))
    m_shirt = shirting('LIB_shirt_v3', ('sArm', 'sYoke')); m_col = shirting('LIB_shirt_trim_v3', edge=True)
    q = Mat('LIB_tie_v3', TIE, .62, sheen=.10); q.bump(q.noise(900., 1., (1, 1, .25)), .06, .0004); m_tie = q.done()
    q = Mat('LIB_trousers_v3', TROUSERS, .82, sheen=.10); q.bump(q.noise(1000.0), .10, .0005); q.shade(q.noise(420., 2.), .10)
    for a in ('sSide', 'sFly', 'sPocket', 'sHem', 'sBand'): g = q.line(q.attr(a), 0, .0012); q.shade(g, .32); q.bump(q.math('SUBTRACT', 1.0, g), .5, .0009)
    q.bump(q.line(q.attr('sCrease'), 0, .0045), .55, .0016); m_tr = q.done()
    q = Mat('LIB_belt_v3', BELT, .42); q.bump(q.noise(260., 3.), .10, .0006); g = q.line(q.attr('edge'), .0045, .0007); q.shade(g, .35); m_belt = q.done()
    q = Mat('LIB_buckle_v3', METAL, .28); q.b.inputs['Metallic'].default_value = 1.0; m_metal = q.done()
    q = Mat('LIB_shoe_leather_v3', '#1A1A1C', .30); q.bump(q.noise(300., 3.), .05, .0005); g = q.line(q.attr('sToe'), 0, .0010); q.bump(q.math('SUBTRACT', 1.0, g), .6, .001); m_shoe = q.done()
    m_sole = Mat('LIB_shoe_sole_v3', '#121213', .62).done(); m_lace = Mat('LIB_shoe_lace_v3', '#0F0F10', .75).done(); m_sock = Mat('LIB_sock_v3', '#1C1C1F', .9).done()

    tr = make_trousers(B, oc, rig, m_tr); WT = trouser_weights(B, tr, bones); bind(tr, WT, bones); v = arr(tr)[0]; far = lambda k: np.where(k, 0, 9.)
    ax = np.abs(v[:, 0]); cy = np.interp(v[:, 2], [.04, .12, .30, .49, .62, .95], [.030, .030, .034, .010, -.004, 0])
    attr(tr, 'sSide', (v[:, 1] - cy) + far(ax > CREASE_X(v[:, 2]))); attr(tr, 'sBand', v[:, 2] - (WZ - .040)); attr(tr, 'sHem', v[:, 2] - .072); attr(tr, 'sCrease', (ax - CREASE_X(v[:, 2])) + far(v[:, 2] < .86))
    attr(tr, 'sFly', np.where((v[:, 1] < 0) & (v[:, 2] > .79) & (v[:, 2] < WZ - .04), np.abs(v[:, 0]) if False else v[:, 0], 9.)); attr(tr, 'sPocket', np.where((v[:, 2] > .78) & (v[:, 2] < WZ - .04) & (v[:, 1] < cy + .01) & (ax > .10), (ax - .118) - (WZ - .04 - v[:, 2]) * .28, 9.))
    so = tr.modifiers.new('Solidify', 'SOLIDIFY'); so.thickness = .0025; so.offset = -1
    lap_(f'trousers {len(v)}')

    sh = make_shirt(B, oc, rig, m_shirt); col = tri_collider(B, tmp, rig); waist = np.minimum.reduce([ring(BC.bvh_of(tr), z, 200) for z in (WZ - .005, WZ - .02, WZ - .035)]); tuck(sh, waist); lap_('shirt volume'); drape(sh, col, shirt_pins(B, sh)); lap_('draped'); relax(sh, 3, B.G, B.skin, .0035); flatten(sh, WZ - .045, WZ + .018); tuck(sh, waist); flatten(sh, WZ + .001, WZ + .035, 60)
    W = shirt_weights(B, sh, bones); v = arr(sh)[0]; hip = np.zeros((1, len(bones))); hip[0, bones.index('mixamorig:Hips')] = 1; k = sm(WZ + .055, WZ + .004, v[:, 2])[:, None] * (np.abs(v[:, 0]) < .2)[:, None]; W = W * (1 - k) + hip * k; bind(sh, W, bones); lap_(f'shirt {len(v)}')
    attach(sh, rig); attach(tr, rig)
    u, r, _ = armpos(B, v); attr(sh, 'sArm', np.where(v[:, 2] > 1.235, (np.abs(v[:, 0]) - .172) + (1.36 - v[:, 2]) * .10 + .15 * np.maximum(0, 1.26 - v[:, 2]), 9.)); attr(sh, 'sYoke', np.where((v[:, 1] > .0) & (np.abs(v[:, 0]) < .175), v[:, 2] - 1.335, 9.))
    tree = cKDTree(v)
    def Wf(p): d, i = tree.query(p, 8); q = 1 / (d + .003); return (W[i] * (q / q.sum(1, keepdims=True))[:, :, None]).sum(1)
    c_o, V, NS, st, c, rad = make_collar(B, sh, oc, rig, m_col, bones, W)
    zs = np.linspace(V[0, 3, 2], WZ - .02, 60); strip('OUT3_Placket', B, st, oc, rig, m_col, zs, lambda z: .016, .0018, bones, Wf)
    make_tie(B, V, st, c, rad, oc, rig, m_tie, bones, Wf); make_cuffs(B, sh, oc, rig, m_col, bones, Wf)
    make_belt(B, tr, oc, rig, (m_belt, m_metal, m_tr), bones, WT); make_shoes(B, oc, rig, (m_shoe, m_sole, m_lace), bones); make_socks(B, oc, rig, m_sock)

    for o in list(tmp.objects): bpy.data.objects.remove(o)
    for o in oc.objects:
        if o.type == 'MESH': o.add_rest_position_attribute = True
    for o in list(bpy.data.objects):
        if o.name in src and o.name != 'Joe_Rig': bpy.data.objects.remove(o)
    rig.data.pose_position = 'POSE'; out = f'{BC.OUT}/{NAME}'; os.makedirs(out, exist_ok=True); p = f'{out}/{NAME}.blend'
    bpy.data.libraries.write(p, {oc}, path_remap='NONE', fake_user=True, compress=True); print('BUILD OK', p, sum(len(o.data.polygons) for o in oc.objects if o.type == 'MESH'), 'faces')


if __name__ == '__main__': main()

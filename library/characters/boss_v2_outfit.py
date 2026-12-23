"""Clothes of the boss v2 (imported by build_boss_v2.py): light blue dress shirt with a real collar and buttoned cuffs, breast pocket,
dark red striped tie, pleated charcoal trousers, belt with a brass buckle, black shoes. Same method as build_office_v3.py, on the boss's body."""
import bpy, math
import numpy as np
from mathutils import Vector
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import build_characters as BC, build_office_v3 as V3
import build_boss_v2 as BB
sm = V3.sm
CUFF = .432                               # shoulder joint -> along the arm; the hand starts at .392


def fit_tools():
    """Settings of the shared garment functions for this body (this process only)."""
    V3.SHIRT = BB.SHIRT; V3.CUFF = CUFF; r0 = V3.collar_r; V3.collar_r = lambda th: r0(th) * 1.075
    st0 = V3.strip
    def strip(name, B, st, coll, rig, mat, zs, half, lift, bones, Wf, **kw):
        if name == 'OUT3_Tie': h0 = half; half = lambda z: 1.34 * h0(z)
        return st0(name, B, st, coll, rig, mat, zs, half, lift, bones, Wf, **kw)
    V3.strip = strip


def torso(B, body):
    vs, ts = V3.arr(body['TShirt']); sl = {v for p in body['TShirt'].data.polygons if p.material_index == 1 for v in p.vertices}; ts = ts[~np.isin(ts, list(sl)).any(1)]; q = V3.sample(vs, ts)
    q = q[(np.abs(q[:, 0]) < np.where(q[:, 2] < 1.22, .215, .178)) & (q[:, 2] > .89)]; G = B.G; B.torso = G.hull(q)
    B.skin = np.minimum.reduce([G.sdf(B.torso) + .008, B.farm, G.sdf(B.neck), G.sdf(B.legs)])


def settle_collar(o, V, NS, st):
    """The leaf is a little longer at the sides and back, so its edge rests on the shirt instead of standing off it."""
    n, m, _ = V.shape; s = np.abs(np.linspace(-1, 1, n)); k = sm(.92, .62, s)[:, None] * (np.linspace(0, 1, m - NS)[None] ** 1.2); L = V[:, NS:].copy(); L[..., 2] -= .013 * k
    for i in range(n):
        for j in range(3, m - NS):
            h = st.find_nearest(Vector(L[i, j])); d = (Vector(L[i, j]) - h[0]).dot(h[1]); want = .0034 if d < .0034 else d + (.0040 - d) * float(k[i, j]) ** 2; L[i, j] += np.array(h[1]) * (want - d) if h[3] < .03 else 0
    D = ndi.gaussian_filter(L - V[:, NS:], (3, 1.2, 0), mode='nearest'); V[:, NS:] += D * sm(0, .25, k)[..., None]; V3.set_co(o, V.reshape(-1, 3))


def cuffs(B, shirt, coll, rig, mat, btn, bones, Wf):
    st = BC.bvh_of(shirt); out = []
    for s in ('Left', 'Right'):
        a, b, e = B.ch[s]; ax = (e - b) / np.linalg.norm(e - b); up = np.cross(ax, [0, 1, 0]); up /= np.linalg.norm(up); w = np.cross(ax, up); base = CUFF - np.linalg.norm(b - a); n = 80; ang = np.linspace(0, 2 * math.pi, n, endpoint=False); us = np.linspace(base - .056, base + .004, 12); R = np.zeros((n, len(us)))
        for k, t in enumerate(ang):
            d = up * math.cos(t) + w * math.sin(t)
            for j, u in enumerate(us): p = b + ax * min(u, base - .008); h = st.ray_cast(Vector(p + d * .08), Vector(-d), .08); R[k, j] = np.linalg.norm(np.array(h[0]) - p) if h[0] else np.nan
        R = np.where(np.isfinite(R), R, np.nanmedian(R)); R = np.minimum(R, np.median(R) * 1.35); r = ndi.gaussian_filter(R, (3, 2), mode=('wrap', 'nearest')).max(1); r = ndi.gaussian_filter1d(r, 4, mode='wrap') + .0024
        V, E = [], []
        for k, t in enumerate(ang):
            d = up * math.cos(t) + w * math.sin(t)
            for j, u in enumerate(us):
                q = j / (len(us) - 1); edge = min(q, 1 - q); V.append(b + ax * u + d * (r[k] - .0018 * (1 - min(1, edge / .10)) * (q < .5))); E.append(edge * .060)
        o = V3.new_obj(f'OUT3_Cuff{s[0]}', V, V3.edge_grid(n, len(us), True), coll, rig, mat); V3.attr(o, 'edge', E); so = o.modifiers.new('Solidify', 'SOLIDIFY'); so.thickness = .0026; so.offset = 0; V3.bind(o, Wf(np.array(V)), bones); out.append(o)
        k = int(np.argmin([np.dot(up * math.cos(t) + w * math.sin(t), [.35 * (1 if s == 'Left' else -1), .9, 0]) * -1 for t in ang])); d = up * math.cos(ang[k]) + w * math.sin(ang[k])   # button at the back, on the little-finger side
        for u in (base - .036, base - .016): disc(f'OUT3_CuffButton{s[0]}{int((u - base) * -1000)}', b + ax * u + d * (r[k] + .0016), d, .0050, coll, rig, btn, bones, Wf)
    return out


def disc(name, c, d, r, coll, rig, mat, bones, Wf):
    d = np.array(d) / np.linalg.norm(d); a = np.cross(d, [0, 0, 1.0]); a /= np.linalg.norm(a); b = np.cross(d, a); V = []; n = 16
    for rr, h in ((r, 0), (r, .0011), (r * .86, .0016), (r * .74, .0012)): V += [np.array(c) + (a * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n)) * rr + d * h for k in range(n)]
    F = [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(3) for k in range(n)] + [tuple(3 * n + k for k in range(n))]
    o = V3.new_obj(name, V, F, coll, rig, mat); W = Wf(np.array([c])); V3.bind(o, np.repeat(W, len(V), 0), bones); return o


def pocket(st, coll, rig, mat, pen, bones, Wf):
    """Breast pocket on his left, with a pen clipped in it."""
    x0, x1, zt, zb = .062, .128, 1.262, 1.180; nx, nz = 15, 17; V, E = [], []
    for j in range(nz):
        q = j / (nz - 1); z = zt + (zb - zt) * q
        for i in range(nx):
            u = i / (nx - 1); x = x0 + (x1 - x0) * u; zz = z - .010 * (1 - abs(2 * u - 1)) * sm(.75, 1, q); y = V3.front_y(st, x, zz); V.append((x, y - .0017, zz)); E.append(min(min(u, 1 - u) * (x1 - x0), q * (zt - zb) if q < .5 else (1 - q) * (zt - zb) + .0005))
    Y = ndi.gaussian_filter(np.array([v[1] for v in V]).reshape(nz, nx), 1.0, mode='nearest'); V = np.array(V); V[:, 1] = np.minimum(V[:, 1], Y.ravel())
    o = V3.new_obj('OUT3_Pocket', V, V3.edge_grid(nz, nx), coll, rig, mat); V3.attr(o, 'edge', E); so = o.modifiers.new('Solidify', 'SOLIDIFY'); so.thickness = .0016; so.offset = 0; V3.bind(o, Wf(V), bones)
    x = .112; P = [(x, V3.front_y(st, x, z) - .0055, z) for z in (zt - .034, zt - .010, zt + .006, zt + .013)]; v, f = BB.tube(P, .0036, n=12, up=(1, 0, 0)); p = V3.new_obj('OUT3_Pen', v, f, coll, rig, pen[0]); c, g = BB.tube([(x, y - .0050, z) for _, y, z in P[1:]] + [(x, P[-1][1] - .001, zt + .0135)], .0009, n=8, up=(1, 0, 0)); q = V3.new_obj('OUT3_PenClip', c, g, coll, rig, pen[1])
    W = Wf(np.array([[x, P[1][1], zt]])); V3.bind(p, np.repeat(W, len(v), 0), bones); V3.bind(q, np.repeat(W, len(c), 0), bones)


def materials():
    M = {}; M['shirt'] = V3.shirting('LIB_boss_shirt', ('sArm', 'sYoke')); M['trim'] = V3.shirting('LIB_boss_shirt_trim', edge=True)
    q = V3.Mat('LIB_boss_tie', BB.TIE, .50, sheen=.15); q.bump(q.noise(900., 1., (1, 1, .25)), .06, .0004); sx = q.n('ShaderNodeSeparateXYZ'); q.l(q.rest(), sx.inputs[0])      # thin diagonal stripes, darker red
    t = q.math('MODULO', q.math('ADD', q.math('ADD', q.math('MULTIPLY', sx.outputs[0], .8), sx.outputs[2]), 1.0), .021); q.shade(q.line(t, .0105, .0030), .55); M['tie'] = q.done()
    q = V3.Mat('LIB_boss_trousers', BB.TROUSERS, .82, sheen=.10); q.bump(q.noise(1000.0), .10, .0005); q.shade(q.noise(420., 2.), .12)
    for a in ('sSide', 'sFly', 'sPocket', 'sHem', 'sBand'): g = q.line(q.attr(a), 0, .0012); q.shade(g, .32); q.bump(q.math('SUBTRACT', 1.0, g), .5, .0009)
    q.bump(q.line(q.attr('sCrease'), 0, .0045), .55, .0016); M['tr'] = q.done()
    q = V3.Mat('LIB_boss_belt', BB.BELT, .36); q.bump(q.noise(260., 3.), .10, .0006); g = q.line(q.attr('edge'), .0045, .0007); q.shade(g, .35); M['belt'] = q.done()
    q = V3.Mat('LIB_boss_brass', BB.METAL, .30); q.b.inputs['Metallic'].default_value = 1.0; M['metal'] = q.done()
    q = V3.Mat('LIB_boss_shoe', '#17161A', .26); q.bump(q.noise(300., 3.), .05, .0005); g = q.line(q.attr('sToe'), 0, .0010); q.bump(q.math('SUBTRACT', 1.0, g), .6, .001); M['shoe'] = q.done()
    for k, c, r in (('sole', '#121213', .62), ('lace', '#0F0F10', .75), ('sock', '#1C1C1F', .9), ('button', '#E9E6DC', .35), ('pen', '#14161C', .25)): M[k] = V3.Mat('LIB_boss_' + k, c, r).done()
    return M


def make(body, rig, cc, tmp, say):
    fit_tools(); M = materials(); WZ = V3.WZ; bones = [b.name for b in rig.data.bones]; src = body; B = V3.body(src, rig); torso(B, body); Skin = V3.Skin
    B.S = dict(tee=Skin(src['TShirt']), arms=Skin(src['Arms'], lambda p: np.abs(p[:, 0]) > .14), face=Skin(src['Face'], lambda p: p[:, 2] < 1.50), legs=Skin(src['Legs']), legsL=Skin(src['Legs'], lambda p: p[:, 0] > 0), legsR=Skin(src['Legs'], lambda p: p[:, 0] < 0))
    tr = V3.make_trousers(B, cc, rig, M['tr']); WT = V3.trouser_weights(B, tr, bones); V3.bind(tr, WT, bones); v = V3.arr(tr)[0]; far = lambda k: np.where(k, 0, 9.); ax = np.abs(v[:, 0]); cy = np.interp(v[:, 2], [.04, .12, .30, .49, .62, .95], [.030, .030, .034, .010, -.004, 0]); cx = V3.CREASE_X(v[:, 2])
    V3.attr(tr, 'sSide', (v[:, 1] - cy) + far(ax > cx)); V3.attr(tr, 'sBand', v[:, 2] - (WZ - .040)); V3.attr(tr, 'sHem', v[:, 2] - .072); V3.attr(tr, 'sCrease', (ax - cx) + far(v[:, 2] < .86)); V3.attr(tr, 'sFly', np.where((v[:, 1] < 0) & (v[:, 2] > .79) & (v[:, 2] < WZ - .04), v[:, 0], 9.))
    V3.attr(tr, 'sPocket', np.where((v[:, 2] > .78) & (v[:, 2] < WZ - .04) & (v[:, 1] < cy + .01) & (ax > .10), (ax - .118) - (WZ - .04 - v[:, 2]) * .28, 9.)); so = tr.modifiers.new('Solidify', 'SOLIDIFY'); so.thickness = .0025; so.offset = -1; say(f'trousers {len(v)}')
    G = B.G; X = np.stack(np.meshgrid(*G.ax, indexing='ij'), -1); near = (np.abs(X[..., 0]) > .20) & (X[..., 2] > .85) & (X[..., 2] < 1.25); u, _, _ = V3.armpos(B, X[near]); farm = B.farm.copy(); B.farm[near] += .0075 * sm(CUFF - .085, CUFF - .015, u)      # sleeves narrow into the cuff
    sh = V3.make_shirt(B, cc, rig, M['shirt']); B.farm = farm; col = V3.tri_collider(B, tmp, rig); waist = np.minimum.reduce([V3.ring(BC.bvh_of(tr), z, 200) for z in (WZ - .005, WZ - .02, WZ - .035)]); V3.tuck(sh, waist); V3.drape(sh, col, V3.shirt_pins(B, sh), frames=34, grow=.042, bend=.7); say('shirt draped')
    V3.relax(sh, 3, B.G, B.skin, .0035); V3.flatten(sh, WZ - .045, WZ + .018); V3.tuck(sh, waist); V3.flatten(sh, WZ + .001, WZ + .035, 60)
    W = V3.shirt_weights(B, sh, bones); v = V3.arr(sh)[0]; hip = np.zeros((1, len(bones))); hip[0, bones.index('mixamorig:Hips')] = 1; k = sm(WZ + .055, WZ + .004, v[:, 2])[:, None] * (np.abs(v[:, 0]) < .23)[:, None]; W = W * (1 - k) + hip * k; V3.bind(sh, W, bones); V3.attach(sh, rig); V3.attach(tr, rig)
    V3.attr(sh, 'sArm', np.where(v[:, 2] > 1.235, (np.abs(v[:, 0]) - .172) + (1.36 - v[:, 2]) * .10 + .15 * np.maximum(0, 1.26 - v[:, 2]), 9.)); V3.attr(sh, 'sYoke', np.where((v[:, 1] > .0) & (np.abs(v[:, 0]) < .175), v[:, 2] - 1.335, 9.)); tree = cKDTree(v)
    def Wf(p): d, i = tree.query(p, 8); q = 1 / (d + .003); return (W[i] * (q / q.sum(1, keepdims=True))[:, :, None]).sum(1)
    c_o, V, NS, st, c, rad = V3.make_collar(B, sh, cc, rig, M['trim'], bones, W); settle_collar(c_o, V, NS, st); zs = np.linspace(V[0, 3, 2], WZ + .006, 60); V3.strip('OUT3_Placket', B, st, cc, rig, M['trim'], zs, lambda z: .016, .0018, bones, Wf); say('collar')
    V3.make_tie(B, V, st, c, rad, cc, rig, M['tie'], bones, Wf); cuffs(B, sh, cc, rig, M['trim'], M['button'], bones, Wf); pocket(st, cc, rig, M['trim'], (M['pen'], M['metal']), bones, Wf)
    V3.make_belt(B, tr, cc, rig, (M['belt'], M['metal'], M['tr']), bones, WT); V3.make_shoes(B, cc, rig, (M['shoe'], M['sole'], M['lace']), bones); V3.make_socks(B, cc, rig, M['sock'])
    for o in list(cc.objects):
        if o.name.startswith('OUT3_'): o.name = o.data.name = 'Boss_' + o.name[5:]
    say('clothes')

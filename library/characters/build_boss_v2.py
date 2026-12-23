"""The boss (CH02) v2: same man (office boss, glasses, moustache, light blue shirt, red tie, charcoal trousers), rebuilt at the
quality of Joe's office outfit v3. Owner request 2026-12-23: balding with a little hair at the sides, better facial structure,
better outfit. The approved CH02_boss and Joe's base files are read only and not touched.

  REO_ROOT=<restored repo> REO_OUT=<dir> python3 library/characters/build_boss_v2.py [--head-only]
  -> <OUT>/CH02_boss_v2/CH02_boss_v2.blend, collection CH02_boss_v2, rig Boss_Rig

Head: Joe's topology with its own rest-pose field (so all 30 face shape keys still work). Texture edits are painted in 3D: every
texel of the face map is given its rest-pose position first, so the bald scalp, fringe shadow and wrinkles ignore UV seams.
Clothes: the volume + drape + bake method of build_office_v3.py run on the boss's own body.
"""
import bpy, bmesh, os, sys, math, time
import numpy as np
from mathutils import Vector, Quaternion
from mathutils.bvhtree import BVHTree
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_characters as BC, build_office_v3 as V3

NAME = 'CH02_boss_v2'
SHIRT, TIE, TROUSERS, BELT, METAL = '#88A4C8', '#611417', '#33363B', '#1F1512', '#B9A36A'
SKIN_MUL = (0.985, 0.955, 0.955)
sm = V3.sm


# ------------------------------------------------------------------------------------------------ shape (rest pose, metres)
def ball(p, c, r):
    """1 at c, 0 at distance r (r may differ per axis); mirrored left/right when c[0] > 0."""
    q = p.copy()
    if c[0] > 0: q[:, 0] = np.abs(q[:, 0])
    d = np.linalg.norm((q - np.array(c)) / np.array(r), axis=1); return sm(1.0, 0.0, d)


def head_field(p):
    x, y, z = p.T; s = np.sign(x); a = np.abs(x); d = np.zeros_like(p)
    # skull: without the hair the head needs its own height and width
    d[:, 2] += .007 * sm(1.612, 1.690, z); d[:, 0] += x * (.050 * sm(1.585, 1.640, z) + .10 * sm(1.640, 1.685, z)); d[:, 1] += .007 * sm(.0, .05, y) * sm(1.57, 1.62, z)
    d[:, 1] -= .003 * sm(1.612, 1.640, z) * sm(1.690, 1.655, z) * sm(-.08, -.11, y)                                  # rounder forehead
    # a broader, fuller face; a jaw that is wide at the angle and ends in a real chin
    d[:, 0] += x * .055 * sm(1.43, 1.48, z) * sm(1.66, 1.60, z)
    jaw = sm(1.440, 1.470, z) * sm(1.545, 1.505, z); d[:, 0] += x * .030 * jaw * sm(-.115, -.07, y)
    for c, r, v in (((.052, -.080, 1.487), (.026, .036, .024), (.0062, -.0042, -.0050)),       # jowl
                    ((.041, -.113, 1.553), (.022, .026, .017), (.0022, -.0040, .0006)),        # cheekbone pad
                    ((.056, -.086, 1.527), (.016, .026, .017), (-.0022, .0012, 0)),             # hollow between cheek and jowl
                    ((.027, -.134, 1.603), (.022, .022, .011), (.0, -.0036, -.0014)),           # brow ridge
                    ((.030, -.118, 1.5665), (.014, .020, .0065), (.0, -.0021, -.0006))):        # eye bag
        k = ball(p, c, r); d[:, 0] += s * v[0] * k; d[:, 1] += v[1] * k; d[:, 2] += v[2] * k
    k = ball(p, (0, -.130, 1.483), (.024, .030, .018)); d[:, 1] -= .0060 * k; d[:, 2] -= .0025 * k; d[:, 0] += x * .14 * k     # chin
    k = ball(p, (0, -.090, 1.448), (.050, .050, .026)); d[:, 1] -= .0065 * k; d[:, 2] -= .0100 * k                               # soft underside
    # nose: broad, a slight hump, a heavy tip that droops a little; nostrils keep their size
    k = ball(p, (0, -.150, 1.549), (.027, .030, .020)); d[:, 0] += x * .20 * k; d[:, 1] -= .0042 * k; d[:, 2] -= .0022 * k
    k = ball(p, (0, -.143, 1.573), (.013, .022, .014)); d[:, 1] -= .0026 * k; d[:, 0] += x * .14 * k
    # fold from the nostril to beside the mouth: a soft crease with a fuller cheek above it
    A, B = np.array([.0225, 1.5450]), np.array([.0375, 1.5060]); t = np.clip(((np.stack([a, z], 1) - A) @ (B - A)) / ((B - A) @ (B - A)), 0, 1)
    q = np.stack([a, z], 1) - A - t[:, None] * (B - A); n = np.array([(B - A)[1], -(B - A)[0]]); n = -n / np.linalg.norm(n); e = q @ n; f = sm(-.07, -.09, y) * np.sin(np.pi * np.clip(t * .8 + .15, 0, 1))
    d[:, 1] += f * (.0022 * np.exp(-(e / .0030) ** 2) - .0024 * np.exp(-((e - .0085) / .006) ** 2))
    # upper lids hang a little (the eye opening itself stays: blinks and gaze are unchanged)
    k = sm(1.594, 1.598, z) * sm(1.608, 1.600, z) * sm(.012, .020, a) * sm(.060, .050, a) * sm(-.10, -.115, y); d[:, 2] -= .0018 * k; d[:, 1] -= .0010 * k
    # ears: larger with age
    k = sm(.076, .084, a) * sm(1.520, 1.535, z) * sm(1.630, 1.615, z) * sm(.035, .010, y) * sm(-.07, -.05, y); d[:, 0] += s * (a - .076) * .22 * k; d[:, 2] += (z - 1.580) * .14 * k; d[:, 1] += (y + .02) * .10 * k
    # neck: thicker, short
    k = sm(1.350, 1.380, z) * sm(1.475, 1.435, z); d[:, 0] += x * .065 * k; d[:, 1] += (y + .01) * .075 * k
    return d


def body_field(p):
    x, y, z = p.T; d = np.zeros_like(p); a = np.abs(x); tr = sm(.235, .185, a)
    g = np.exp(-((z - 1.075) / np.where(z > 1.075, .125, .105)) ** 2)
    d[:, 1] -= .068 * g * np.exp(-(x / .165) ** 2) * sm(.03, -.07, y) * tr                                          # belly
    d[:, 0] += x * .13 * np.exp(-((z - 1.03) / .13) ** 2) * tr                                                         # flanks
    d[:, 1] += .006 * np.exp(-((z - 1.03) / .12) ** 2) * sm(0, .06, y) * tr
    d[:, 1] -= .010 * np.exp(-((z - 1.24) / .055) ** 2) * np.exp(-((a - .075) / .055) ** 2) * sm(0, -.06, y) * tr       # soft chest
    return d


def round_skull(v):
    """Joe's skull has a step where his hair parts (hidden under the hair). Bald, it has to be one clean dome: the distance from the
    head's centre is averaged over neighbouring directions, left and right alike. Returns the displacement."""
    c = np.array([-.001, -.030, 1.600]); q = v - c; R = np.linalg.norm(q, axis=1); u = q / R[:, None]; src = (v[:, 2] > 1.575) & (R > .05) & ~((np.abs(v[:, 0]) > .070) & (v[:, 2] < 1.622) & (v[:, 1] > -.065) & (v[:, 1] < .02)) & ~((v[:, 1] < -.08) & (v[:, 2] < 1.606))
    U = np.r_[u[src], u[src] * [-1, 1, 1]]; Rs = np.r_[R[src], R[src]]; dn = np.array([len(i) for i in cKDTree(U).query_ball_point(U, .10)]); W = np.exp(-((u[:, None] - U[None]) ** 2).sum(-1) / (2 * .13 ** 2)) / dn; Rn = (W * Rs).sum(1) / W.sum(1)
    k = sm(1.622, 1.646, v[:, 2]) + sm(.0, .03, v[:, 1]) * sm(1.56, 1.59, v[:, 2]); k = np.clip(k, 0, 1) * src; return u * ((Rn - R) * k)[:, None]


def field(p): return np.where((p[:, 2] > 1.34)[:, None] & (np.abs(p[:, 0]) < .125)[:, None], head_field(p), 0) + body_field(p)


def close_uv(o):
    """The faces along the back of Joe's head run from one side of the map to the other (the whole face squeezed into one strip; his hair hides
    it). On this copy they take the short way round, over the map's edge."""
    uv = o.data.uv_layers.active.data; k = 0
    for p in o.data.polygons:
        u = [uv[i].uv[0] for i in p.loop_indices]
        if max(u) - min(u) > .5:
            k += 1; c = sum((o.matrix_world @ o.data.vertices[i].co for i in p.vertices), Vector()) / len(p.vertices)
            if c.z > 1.672:                                              # the crown: both ways round cross other parts of the map, so it gets a clean patch of scalp
                for i, j in zip(p.loop_indices, p.vertices): q = o.matrix_world @ o.data.vertices[j].co; uv[i].uv = (1.30 + 1.8 * q.x, -.045 + 1.2 * (q.y - .006))
                continue
            for i in p.loop_indices:
                if uv[i].uv[0] < (max(u) + min(u)) / 2: uv[i].uv[0] += 1
    print('seam faces', k)


def shape(o):
    M = np.array(o.matrix_world); Ri = np.linalg.inv(M[:3, :3]); v = V3.arr(o)[0]; q0 = round_skull(v) if o.name == 'Boss_Face' else 0; d = (field(v + q0) + q0) @ Ri.T
    if o.data.shape_keys:
        for kb in o.data.shape_keys.key_blocks:
            q = np.empty(len(d) * 3, np.float32); kb.data.foreach_get('co', q); kb.data.foreach_set('co', (q.reshape(-1, 3) + d).astype(np.float32).ravel())
    q = np.empty(len(d) * 3, np.float32); o.data.vertices.foreach_get('co', q); o.data.vertices.foreach_set('co', (q.reshape(-1, 3) + d).astype(np.float32).ravel())
    BC.drop_custom_normals(o.data); o.data.update(); return v


# ------------------------------------------------------------------------------------------------ texel positions
def texel_positions(o, rest, n=2048):
    """Rest position of every texel of o's map (n x n, row 0 = bottom), holes filled from the nearest texel."""
    me = o.data; me.calc_loop_triangles(); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2) % 1.0
    T = np.array([tuple(t.loops) for t in me.loop_triangles]); I = np.array([tuple(t.vertices) for t in me.loop_triangles]); P = np.zeros((n, n, 3), np.float32); ok = np.zeros((n, n), bool)
    for l, i in zip(T, I):
        q = uv[l] * n - .5
        if np.ptp(q, 0).max() > n / 10: continue
        x0, y0 = np.floor(q.min(0)).astype(int) - 1; x1, y1 = np.ceil(q.max(0)).astype(int) + 1; x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, n - 1), min(y1, n - 1)
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); a, b, c = q; D = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(D) < 1e-9: continue
        u = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / D; v = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / D; w = 1 - u - v
        k = (u > -.05) & (v > -.05) & (w > -.05); Q = u[..., None] * rest[i[0]] + v[..., None] * rest[i[1]] + w[..., None] * rest[i[2]]; P[Y[k], X[k]] = Q[k]; ok[Y[k], X[k]] = True
    ix = ndi.distance_transform_edt(~ok, return_distances=False, return_indices=True); return P[tuple(ix)], ok


def noise3(p, freq, seed):
    """Smooth value noise at points p (metres), about -1..1."""
    g = np.random.default_rng(seed).standard_normal((48, 48, 48)).astype(np.float32); q = (p.reshape(-1, 3) * freq) % 47
    return ndi.map_coordinates(g, q.T, order=1, mode='grid-wrap').reshape(p.shape[:-1])


def fringe(p):
    """How much hair grows at rest position p: the horseshoe left on a balding head. 0 on top, 1 at the sides and back."""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]; a = np.abs(x + .001); w = .0035 * noise3(p, 90, 5)
    top = np.interp(y, [-.085, -.065, -.045, -.01, .03, .055], [1.598, 1.612, 1.623, 1.630, 1.625, 1.619]) + w
    k = sm(top + .004, top - .012, z) * sm(-.076, -.066, y + .35 * (1.60 - z) * (z < 1.60) + w)                        # temple edge
    low = np.interp(y, [-.07, -.052, -.046, .0, .02, .04], [1.566, 1.564, 1.590, 1.535, 1.512, 1.506])                  # sideburn, over the ear, nape
    return k * sm(low - .003, low + .008, z + w) * sm(.030, .050, a + np.maximum(y, 0) * 2)


def paint_face(P, on, seed=7):
    def fn(px, w, h):
        pos = P; x, y, z = pos[..., 0], pos[..., 1], pos[..., 2]; a = np.abs(x)
        rgb = px[..., :3].copy(); lum = rgb @ np.array([.2126, .7152, .0722], np.float32); rng = np.random.default_rng(seed)
        head = z > 1.47; fore = (z > 1.606) & (z < 1.630) & (a < .030) & (y < -.10); base = np.median(rgb[fore], 0)
        # scalp: everything that was painted hair becomes skin, with the forehead's own pores and a little mottling
        feat = ((a < .053) & (y < -.095) & (z < 1.609))
        U, V_ = np.meshgrid(np.arange(w) / w, 1 - np.arange(h) / h); ear = (((np.abs(U - .5) - .342) / .052) ** 2 + ((V_ - .480) / .138) ** 2 < 1) & on; ed = ndi.binary_dilation(ear & (lum < .20) & ((V_ < .40) | (np.abs(U - .5) > .37)), iterations=5)
        feat |= ear & ~ed                                       # brows, eyes, nostrils, lips, ears stay
        nape = sm(1.50, 1.515, z)
        hair = (lum < .33) & ~feat & ((z > 1.53) | (y > -.02)) & (z > 1.495); hair |= (z > 1.634) & (a < 1); m = ndi.binary_dilation(ndi.binary_opening(hair, iterations=1), iterations=26) & ~feat
        m = ndi.gaussian_filter(m.astype(np.float32), 9); m = np.where(feat, 0, m)
        m = np.maximum(m, np.maximum(sm(1.628, 1.638, z), sm(-.074, -.066, y) * sm(1.520, 1.532, z) * ~ear * (a + np.maximum(y, 0) > .055))); m = np.where(~on & ((V_ < .14) | (np.abs(U - .5) > .44)), 1, m)   # whole skull by position: no seam leaves hair paint behind
        r0, r1, c0, c1 = int(h * .815), int(h * .875), int(w * .33), int(w * .67); patch = rgb[r0:r1, c0:c1]; hp = patch - ndi.gaussian_filter(patch, (12, 12, 0)); tile = np.concatenate([np.concatenate([hp, hp[:, ::-1]], 1), np.concatenate([hp[::-1], hp[::-1, ::-1]], 1)], 0)
        det = np.tile(tile, (h // tile.shape[0] + 1, w // tile.shape[1] + 1, 1))[:h, :w]
        mott = .018 * noise3(pos, 70, 1) + .012 * noise3(pos, 220, 2); red = .012 * noise3(pos, 40, 3)
        skin = base * np.array([1.0, .985, .975]) + det + mott[..., None] * np.array([1, .9, .85]) + red[..., None] * np.array([1, -.4, -.4])
        sp = np.clip(noise3(pos, 160, 11) - 1.55, 0, 1) * sm(1.63, 1.66, z); skin = skin - sp[..., None] * np.array([.10, .13, .13])                 # a few age spots
        rgb = rgb * (1 - m[..., None]) + skin * m[..., None]
        # short grey roots under the fringe, so the scalp does not shine through the strands
        f = fringe(pos) * ndi.gaussian_filter(np.where(ear | ~on, 0, 1.0), 2); g = (.30 + .10 * rng.random((h, w)))[..., None] * np.array([1.02, 1.0, .97]); rgb = rgb * (1 - .80 * f[..., None]) + g * .80 * f[..., None]
        # brows: black pigment becomes dark grey-brown (strands sit on top)
        v = (np.arange(h) / (h - 1))[:, None]; u = np.abs(np.arange(w) / (w - 1) - .5)[None]; b = ((v > .738) & (v < .795) & (u > .03) & (u < .22)) * sm(.34, .16, lum); b = ndi.gaussian_filter(b, 1.0) * .85
        rgb = rgb * (1 - b[..., None]) + np.array([.36, .325, .30]) * b[..., None]
        # colour of an older face: warmer nose and cheeks, tired eyes, grey shaved jaw
        nose = sm(.030, .008, np.sqrt(x ** 2 + (z - 1.549) ** 2)) * (y < -.12); chk = sm(.026, .004, np.sqrt((a - .044) ** 2 + (z - 1.548) ** 2)) * (y < -.07)
        k = (.75 * nose + .55 * chk)[..., None]; rgb = rgb * (1 + k * np.array([.035, -.075, -.070]))
        e = (sm(.020, .008, np.abs(a - .030)) * sm(.0065, .002, np.abs(z - 1.5655)) * (y < -.09))[..., None]; rgb = rgb * (1 - e * np.array([.09, .13, .10]))
        s = (sm(1.462, 1.480, z) * sm(1.545, 1.515, z) * sm(-.03, -.07, y) * (lum > .35))[..., None]; rgb = rgb * (1 - .035 * s) + .035 * s * np.array([.40, .42, .44])
        lip = ((lum < .42) & (a < .028) & (z > 1.503) & (z < 1.529) & (y < -.12)); lip = ndi.gaussian_filter(lip.astype(np.float32), 3)[..., None]; rgb = rgb * (1 - .45 * lip) + .45 * lip * np.array([.56, .36, .32])
        px[..., :3] = rgb * np.array(SKIN_MUL); return px
    return fn


def wrinkles(pos):
    """Skin relief in metres."""
    x, y, z = pos[..., 0], pos[..., 1], pos[..., 2]; a = np.abs(x); h = np.zeros(x.shape, np.float32); wob = .0007 * np.sin(x * 105 + 1.0) + .0004 * np.sin(x * 230 + 2.2)
    for zi, dp, hw in ((1.6165, .00034, .036), (1.6245, .00042, .042), (1.6335, .00034, .038), (1.6425, .00018, .030)):
        zc = zi + wob * 1.2 + 3.2 * x ** 2; h -= dp * np.exp(-((z - zc) / .0009) ** 2) * sm(hw, hw * .55, a + .004 * noise3(pos * np.array([1, 0, .3]), 110, int(zi * 1e4) % 97)) * (y < -.08)
    for s, dp in ((-.0045, .0003), (.0045, .0003)):                                                                    # frown lines
        h -= dp * np.exp(-((x - s) / .0009) ** 2) * sm(1.592, 1.597, z) * sm(1.612, 1.604, z) * (y < -.12)
    for an, dp in ((.55, .00030), (.12, .00034), (-.32, .00030), (-.75, .00020)):                                       # crow's feet
        u = -(y + .1095); q = np.stack([a - .0475, z - 1.581], -1); t = np.array([math.cos(an), math.sin(an)]); s_ = q @ t; e = q @ np.array([-t[1], t[0]]); h -= dp * np.exp(-(e / .0007) ** 2) * sm(.0, .003, s_) * sm(.017, .008, s_) * (y < -.05) * (a > .045)
    for zc, dp in ((1.5625, .00030),):                                                                                    # under the eye bag
        h -= dp * np.exp(-((z - zc + 9 * (a - .030) ** 2 * -1) / .0009) ** 2) * sm(.016, .008, np.abs(a - .030)) * (y < -.09)
    A, B = np.array([.0215, 1.5460]), np.array([.0365, 1.5050]); L = np.linalg.norm(B - A); t = (B - A) / L; q = np.stack([a, z], -1) - A; s_ = q @ t; e = q @ np.array([-t[1], t[0]]) + .002 * np.sin(np.clip(s_ / L, 0, 1) * np.pi)
    h -= .00036 * np.exp(-(e / .0013) ** 2) * sm(-.002, .008, s_) * sm(L + .004, L - .010, s_) * (y < -.07)             # nostril-to-mouth fold
    return h


def paint_normal(P):
    def fn(px, w, h):
        pos = P; x, y, z = pos[..., 0], pos[..., 1], pos[..., 2]; a = np.abs(x)
        N = px[..., :3] * 2 - 1; hairy = sm(1.628, 1.638, z) + sm(-.078, -.066, y) * sm(1.545, 1.56, z) * (a > .045); hairy = np.clip(hairy, 0, 1) * ~((a > .070) & (z < 1.614) & (y > -.060) & (y < .015)); hairy = ndi.gaussian_filter(hairy, 6)[..., None]
        rng = np.random.default_rng(5); por = ndi.gaussian_filter(rng.standard_normal((h, w)), 1.6); por /= por.std(); flat = np.stack([ndi.sobel(por, 1), ndi.sobel(por, 0), np.zeros_like(por)], -1) * .010
        N = N * (1 - hairy) + (np.array([0, 0, 1]) + flat) * hairy
        H_ = wrinkles(pos); S = ndi.gaussian_filter(pos, (3, 3, 0)); du = np.linalg.norm(np.gradient(S, axis=1), axis=-1); dv = np.linalg.norm(np.gradient(S, axis=0), axis=-1); jump = ndi.maximum_filter(np.maximum(du, dv), 5) > .002
        gx = np.where(jump, 0, np.gradient(H_, axis=1) / np.maximum(du, 2e-5)); gy = np.where(jump, 0, np.gradient(H_, axis=0) / np.maximum(dv, 2e-5)); N[..., 0] -= gx; N[..., 1] -= gy
        N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-6); px[..., :3] = N * .5 + .5; return px
    return fn


# ------------------------------------------------------------------------------------------------ strands
class Surf:
    """Face surface with rest (pre-shape) positions, for rooting and combing strands."""
    def __init__(s, o, rest):
        s.o = o; s.v, s.t = V3.arr(o); s.rest = rest; s.bvh = BVHTree.FromPolygons([tuple(q) for q in s.v], [tuple(int(i) for i in q) for q in s.t])
        c = rest[s.t].mean(1); ear = (np.abs(c[:, 0]) > .0735) & (c[:, 2] > 1.52) & (c[:, 2] < 1.622) & (c[:, 1] > -.058) & (c[:, 1] < .014)
        s.skull = BVHTree.FromPolygons([tuple(q) for q in s.v], [tuple(int(i) for i in q) for q in s.t[~ear]])
        e1, e2 = s.v[s.t[:, 1]] - s.v[s.t[:, 0]], s.v[s.t[:, 2]] - s.v[s.t[:, 0]]; s.area = np.linalg.norm(np.cross(e1, e2), axis=1) / 2; s.area[ear] = 0
    def roots(s, n, dens, rng):
        """n root points distributed by area x dens(rest position)."""
        w = s.area * (dens(s.rest[s.t].reshape(-1, 3)).reshape(-1, 3).max(1) + (dens(s.rest[s.t].mean(1)) > 0) > 0); i = rng.choice(len(s.t), n * 12, p=w / w.sum()); a, b = rng.random((2, len(i))); f = a + b > 1; a[f], b[f] = 1 - a[f], 1 - b[f]; w = np.stack([1 - a - b, a, b], 1)
        P, R = (s.v[s.t[i]] * w[..., None]).sum(1), (s.rest[s.t[i]] * w[..., None]).sum(1); k = np.nonzero(rng.random(len(i)) < dens(R))[0][:n]; return P[k], R[k]


def strands(name, S, P, R, comb, length, width, lift, tone, coll, rig, mat, rng, segs=5, bvh=None, keys=False, curl=.10):
    """Thin tapered ribbons that follow the skin. comb(p, rest) -> direction, lift(f, i) -> metres above the skin."""
    bvh = bvh or S.skull; V, F, C = [], [], []
    for i, (p, r) in enumerate(zip(P, R)):
        L = length(r) * rng.uniform(.75, 1.2); q = Vector(p); w0 = rng.uniform(*width); k0 = len(V); jit = rng.normal(0, curl, 3); T = np.clip(tone(r) * rng.uniform(.70, 1.25), .02, .95); side0 = None; lay = rng.random()
        for j in range(segs + 1):
            f = j / segs; h = bvh.find_nearest(q); n = h[1]
            d = Vector(comb(np.array(q), r)) + Vector(jit) * (.4 + f); d = d - n * d.dot(n); d.normalize(); side = n.cross(d).normalized(); side = (side + n * (lay - .5) * .9).normalized()
            c = h[0] + n * lift(f, lay); hw = w0 * (1 - .82 * f ** 1.6) / 2; V += [c - side * hw, c + side * hw]; C += [T * (.72 + .38 * f)] * 2
            q = h[0] + d * (L / segs)
        F += [(k0 + 2 * j, k0 + 2 * j + 1, k0 + 2 * j + 3, k0 + 2 * j + 2) for j in range(segs)]
    o = V3.new_obj(name, V, F, coll, rig, mat); V3.attr(o, 'tone', C)
    if not keys:
        g = o.vertex_groups.new(name='mixamorig:Head'); g.add(list(range(len(V))), 1.0, 'REPLACE'); return o
    BC.copy_weights_nearest(o, S.o, range(len(V))); fk = S.o.data.shape_keys.key_blocks; n = len(S.v); get = lambda kb: (lambda q: (kb.data.foreach_get('co', q), q.reshape(-1, 3))[1])(np.empty(n * 3, np.float32)); b0 = get(fk[0])
    d, i = cKDTree(S.v).query(np.array([tuple(q) for q in V]), 3); w = 1 / np.maximum(d, 1e-5); w /= w.sum(1, keepdims=True); base = np.array([tuple(q) for q in V]); R3 = np.array(S.o.matrix_world)[:3, :3]
    o.shape_key_add(name='Basis', from_mix=False)
    for kb in fk[1:]:
        dl = (get(kb) - b0) @ R3.T; nk = o.shape_key_add(name=kb.name, from_mix=False); nk.data.foreach_set('co', (base + (dl[i] * w[..., None]).sum(1)).astype(np.float32).ravel())
    return o


def hair_mat(name, tint=(1.09, 1.0, .90), rough=.52):
    m = V3.Mat(name, '#808080', rough, spec=.35); a = m.attr('tone'); q = m.n('ShaderNodeCombineColor')
    for k in range(3): m.l(m.math('MULTIPLY', a, tint[k]), q.inputs[k])
    m.l(q.outputs[0], m.b.inputs['Base Color']); return m.m


def make_hair(S, coll, rig):
    rng = np.random.default_rng(12); m = hair_mat('CH02v2_hair')
    def comb(p, r):
        x, y, z = p; s = 1 if x > 0 else -1; b = float(sm(.02, .055, y)); fr = float(sm(-.035, -.062, y))
        return np.array([-s * .35 * b, .85 * (1 - b) * (1 - .45 * fr), -.55 - .55 * b - .5 * fr])
    top = lambda r: float(np.interp(r[1], [-.085, -.065, -.045, -.01, .03, .055], [1.598, 1.612, 1.623, 1.630, 1.625, 1.619])) - r[2]
    length = lambda r: .013 + .013 * float(sm(.0, .030, top(r))) - .005 * float(sm(1.535, 1.515, r[2])) - .004 * float(sm(-.050, -.065, r[1]))
    tone = lambda r: .17 + .10 * float(sm(-.03, -.065, r[1])) + .05 * float(noise3(r[None], 120, 9)[0])
    P, R = S.roots(9000, fringe, rng); o = strands('Boss_Hair', S, P, R, comb, length, (.0009, .0017), lambda f, l: .0005 + (.0016 + .0056 * l) * math.sin(math.pi * min(1, .12 + .80 * f)), tone, coll, rig, m, rng, segs=4, curl=.06); return o


def make_moustache(S, coll, rig):
    rng = np.random.default_rng(11); m = hair_mat('CH02v2_moustache', rough=.6)
    def dens(R):
        a = np.abs(R[:, 0] + .001) / .0300; zt = 1.5385 - .0065 * a ** 2; zb = 1.5270 - .0085 * a ** 1.5; return (a < 1) * (R[:, 1] < -.10) * sm(zt + .001, zt - .001, R[:, 2]) * sm(zb - .001, zb + .001, R[:, 2])
    comb = lambda p, r: np.array([(1 if p[0] > 0 else -1) * (.18 + 24 * min(abs(p[0]), .03)), -.05, -1.0])
    P, R = S.roots(1500, dens, rng); return strands('Boss_Mustache', S, P, R, comb, lambda r: .0088 - .0020 * abs(r[0]) / .03, (.0007, .0013), lambda f, l: .0003 + (.0008 + .0024 * l) * math.sin(math.pi * min(1, .15 + .70 * f)), lambda r: .16 + .10 * abs(r[0]) / .03, coll, rig, m, rng, segs=4, bvh=S.bvh, keys=True, curl=.12)


def make_brows(S, coll, rig):
    rng = np.random.default_rng(4); m = hair_mat('CH02v2_brows', rough=.6); X, Zc, Hw = [.010, .020, .032, .044, .054], [1.5935, 1.5985, 1.6035, 1.6015, 1.5940], [.0036, .0044, .0042, .0032, .0014]
    def dens(R): a = np.abs(R[:, 0] + .001); return (a > .011) * (a < .053) * (R[:, 1] < -.09) * (np.abs(R[:, 2] - np.interp(a, X, Zc)) < np.interp(a, X, Hw))
    def comb(p, r): a = abs(r[0]); s = 1 if r[0] > 0 else -1; up = np.interp(a, [.012, .022, .036, .05], [1.1, .55, .05, -.35]); return np.array([s, .25, up + (np.interp(a, X, Zc) - r[2]) * 60])
    P, R = S.roots(620, dens, rng); return strands('Boss_Brows', S, P, R, comb, lambda r: .0085, (.0006, .0011), lambda f, l: .0002 + (.0006 + .0018 * l) * math.sin(math.pi * min(1, .15 + .70 * f)), lambda r: .11, coll, rig, m, rng, segs=4, bvh=S.bvh, keys=True, curl=.14)


# ------------------------------------------------------------------------------------------------ glasses
def tube(P, r, closed=False, n=8, flat=1.0, up=(0, 1, 0)):
    """Swept round (or flattened) tube; parallel section, no twist."""
    P = np.array(P, float); m = len(P); T = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); U = np.array(up, float); V = []
    for p, t in zip(P, T):
        a = U - t * (U @ t); a /= np.linalg.norm(a); b = np.cross(t, a)
        for k in range(n): q = 2 * math.pi * k / n; V.append(p + a * math.cos(q) * r + b * math.sin(q) * r * flat)
    F = [(i * n + k, i * n + (k + 1) % n, ((i + 1) % m) * n + (k + 1) % n, ((i + 1) % m) * n + k) for i in range(m if closed else m - 1) for k in range(n)]
    if not closed: F += [tuple(range(n))[::-1], tuple((m - 1) * n + k for k in range(n))]
    return np.array(V), F


def make_glasses(S, eye, coll, rig):
    """Metal frames sized to the face: rounded-rectangle rims clear of brow, cheek and nose, nose pads, temples that hook over the ears."""
    parts = []; cx, cz = eye[0] + .0010, eye[2] - .0020; w, h = .0235, .0165; e = lambda c, p: np.sign(c) * abs(c) ** p; x = np.linspace(0, 2 * math.pi, 56, endpoint=False)
    ring = np.array([[cx + e(math.cos(t), .62) * w, 0, cz + e(math.sin(t), .72) * h - .0010 * (math.sin(t) < 0) * abs(math.sin(t))] for t in x])
    def front(px, pz): q = S.bvh.ray_cast(Vector((px, -.5, pz)), Vector((0, 1, 0))); return q[0].y
    y0 = min(min(front(q[0], q[2]) for q in ring) - .0028, front(0, cz + .006) - .0030); ring[:, 1] = y0 + 2.2 * np.maximum(ring[:, 0] - cx, 0) ** 1.5
    for s in (1, -1): r = ring * [s, 1, 1]; parts.append(tube(r, .00125, True, flat=1.25))
    b = [(px, y0 - .0018 * (1 - (px / .0125) ** 2), cz + .0060 + .0022 * (1 - (px / .0125) ** 2)) for px in np.linspace(-1, 1, 9) * (cx - w + .0008)]; parts.append(tube(b, .0013, flat=1.3))
    for s in (1, -1):
        xo = cx + w - .0006; yo = ring[0][1]; q = [np.array([s * xo, yo, cz + .0060]), np.array([s * (xo + .0035), yo + .0010, cz + .0062])]
        for y in np.linspace(yo + .010, -.018, 12):                                                            # temple, 2 mm clear of the skin
            hit = S.skull.ray_cast(Vector((s * .2, y, cz + .006)), Vector((-s, 0, 0)), .3); hx = abs(hit[0].x) + .0024 if hit[0] else .075; q.append(np.array([s * max(hx, xo + .0035 + .004 * (y - yo) / .1), y, cz + .0062]))
        q = np.array(q); q[2:, 0] = s * np.maximum.accumulate(np.abs(q[2:, 0])); q[2:-1, 0] = ndi.gaussian_filter1d(q[:, 0], 1.0, mode='nearest')[2:-1]
        q = np.vstack([q, q[-1] + [-s * .0012, .010, -.004], q[-1] + [-s * .004, .018, -.014], q[-1] + [-s * .006, .021, -.024]]); parts.append(tube(q, .0013, flat=1.35, up=(1, 0, 0)))
        px, pz = s * .0100, cz - .0045; yy = front(px, pz) - .0014; pad = [(px + s * .0008, yy, pz + .0040), (px, yy, pz), (px + s * .0010, yy + .0004, pz - .0040)]; parts.append(tube(pad, .0014, up=(1, 0, 0)))
        parts.append(tube([(s * (cx - w + .0002), y0, cz + .001), (s * .0115, y0 + .0015, cz - .001), (px, yy - .0008, pz)], .0005, n=6))
    V, F = [], []
    for v, f in parts: k = sum(len(q) for q in V); V.append(v); F += [tuple(i + k for i in q) for q in f]
    V = np.concatenate(V); m = V3.Mat('CH02v2_glasses', '#5B5148', .28); m.b.inputs['Metallic'].default_value = .85; o = V3.new_obj('Boss_Glasses', V, F, coll, rig, m.done())
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); g = o.vertex_groups.new(name='mixamorig:Head'); g.add(list(range(len(V))), 1.0, 'REPLACE'); return o


# ------------------------------------------------------------------------------------------------ pose
def stand(rig):
    """His standing pose, stored on the rig: arms hang at his sides, toes turned out a little. (Stage 6 only moves his spine and head, so v1
    stood with the arms held away from the body as in the modelling pose.)"""
    vl = bpy.context.view_layer; vl.update(); PB = lambda n: rig.pose.bones['mixamorig:' + n]
    def turn(p, q): M = q.to_matrix().to_4x4() @ p.matrix; M.translation = p.matrix.translation; p.matrix = M; vl.update()
    for s, k in (('Left', 1), ('Right', -1)):
        turn(PB(s + 'UpLeg'), Quaternion((0, 0, 1), math.radians(7 * k)))
        for n, d, tw in (('Arm', (.235, .035, -1), 12), ('ForeArm', (.10, -.20, -1), 22), ('Hand', (.03, -.14, -1), 16)):
            p = PB(s + n); t = Vector((d[0] * k, d[1], d[2])).normalized(); c = (p.matrix.to_quaternion() @ Vector((0, 1, 0))).normalized(); turn(p, Quaternion(t, -math.radians(tw * k)) @ c.rotation_difference(t))


# ------------------------------------------------------------------------------------------------ main
def main():
    T0 = time.time(); say = lambda m: print(f'{time.time() - T0:6.1f} s  {m}', flush=True); head_only = '--head-only' in sys.argv
    bpy.ops.wm.open_mainfile(filepath=BC.SRC); D = bpy.data; src = {o.name: o for o in D.objects}; jr = src['Joe_Rig']
    for o in src.values():
        if o.type == 'ARMATURE': o.data.pose_position = 'REST'
        elif o.type == 'MESH' and o.data.shape_keys:
            for k in o.data.shape_keys.key_blocks[1:]: k.value = 0
    bpy.context.view_layer.update(); bpy.context.scene.gravity = (0, 0, -9.81)
    for im in D.images: im.reload()
    cc = D.collections.new(NAME); tmp = D.collections.new('TMP')
    for c in (cc, tmp): bpy.context.scene.collection.children.link(c)
    rig = jr.copy(); rig.data = jr.data.copy(); rig.name = rig.data.name = 'Boss_Rig'; cc.objects.link(rig); rig.animation_data_clear()
    fv = V3.arr(src['Face'])[0]; P, on = texel_positions(src['Face'], fv); say('texel map')
    I = D.images; tint = BC.px_tint(SKIN_MUL)
    imgs = {'Face Albedo.png': BC.image_copy(I['Face Albedo.png'], 'CH02v2_face_BC', paint_face(P, on)), 'Face Normal.png': BC.image_copy(I['Face Normal.png'], 'CH02v2_face_N', paint_normal(P)),
            'Eyes Albedo.png': BC.image_copy(I['Eyes Albedo.png'], 'CH02v2_eyes_BC', BC.eyes_brown), 'Torso_BC.png': BC.image_copy(I['Torso_BC.png'], 'CH02v2_torso_BC', tint), 'Hands_BC.png': BC.image_copy(I['Hands_BC.png'], 'CH02v2_hands_BC', tint)}; say('textures')
    body = {}
    for n in ('Arms', 'Eyes', 'Face', 'Mouth', 'TShirt', 'Shorts', 'Legs', 'Shoes'):
        keep = n in ('Arms', 'Eyes', 'Face', 'Mouth'); o = BC.dup(src[n], f'Boss_{n}' if keep else f'TMP_{n}', cc if keep else tmp); o.parent = rig; o.modifiers['Armature'].object = rig; body[n] = o
        if keep:
            for k, m in enumerate(o.data.materials): o.data.materials[k] = BC.mat_tinted(m, f'CH02v2_{m.name}', imgs)
        if n == 'Face': close_uv(o)
        shape(o)
    bpy.context.view_layer.update()
    S = Surf(body['Face'], fv); ev = V3.arr(body['Eyes'])[0]; ev = ev[ev[:, 0] > 0]; eye = (ev.min(0) + ev.max(0)) / 2
    make_hair(S, cc, rig); say('hair'); make_moustache(S, cc, rig); make_brows(S, cc, rig); make_glasses(S, eye, cc, rig); say('moustache, brows, glasses')
    if not head_only:
        sys.modules['build_boss_v2'] = sys.modules['__main__']; import boss_v2_outfit as OF; OF.make(body, rig, cc, tmp, say)
    for o in list(tmp.objects): D.objects.remove(o)
    for o in list(D.objects):
        if o.name in src: D.objects.remove(o)
    rig.data.pose_position = 'POSE'; stand(rig)
    for o in cc.objects:
        if o.type == 'MESH' and not o.data.shape_keys: o.add_rest_position_attribute = True
        for s in getattr(o, 'material_slots', []):
            if s.material and s.material.use_nodes:
                for n in s.material.node_tree.nodes:
                    if n.bl_idname == 'ShaderNodeTexImage' and n.image and not n.image.packed_file: n.image.pack()
    out = f'{BC.OUT}/{NAME}'; os.makedirs(out, exist_ok=True); p = f'{out}/{NAME}.blend'; D.libraries.write(p, {cc}, path_remap='NONE', fake_user=True, compress=True)
    print('BUILD OK', p, {o.name: len(o.data.polygons) for o in cc.objects if o.type == 'MESH'}); say('done')


if __name__ == '__main__': main()

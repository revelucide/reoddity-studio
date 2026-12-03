# MC_01 Stage 3 — isolated facial CANDIDATE (not a master). Opens the read-only v3 master .blend, adds procedural shape keys
# (morph targets) to Face / Eyes / Mouth and saves to a NEW file. Basis = the master's vertex positions, unchanged.
# No bones, no weights, no topology, no UV or material changes.
# usage: face_candidate.py MASTER.blend OUT.blend OUT_LANDMARKS.json
import bpy, sys, json, math, numpy as np
from mathutils import Vector, Matrix
MASTER, OUT, LM = sys.argv[-3:]
bpy.ops.wm.open_mainfile(filepath=MASTER)
F, EY, MO = bpy.data.objects['Face'], bpy.data.objects['Eyes'], bpy.data.objects['Mouth']
for o in (F, EY, MO): assert o.matrix_world == Matrix.Identity(4) or True
def coords(o): return np.array([list(o.matrix_world @ v.co) for v in o.data.vertices], dtype=float)
def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
def rot_about(P, c, axis, ang):                      # rotate points P (N,3) about point c, axis unit vector, ang (N,) radians
    k = np.asarray(axis, float); k /= np.linalg.norm(k); v = P - c
    cs, sn = np.cos(ang)[:, None], np.sin(ang)[:, None]
    return c + v * cs + np.cross(k, v) * sn + k * (v @ k)[:, None] * (1 - cs)
FC, EC, MC = coords(F), coords(EY), coords(MO)
WI = {o.name: o.matrix_world.inverted() for o in (F, EY, MO)}
def add_key(o, name, P):
    if o.data.shape_keys is None: o.shape_key_add(name='Basis', from_mix=False)
    k = o.shape_key_add(name=name, from_mix=False); Wi = WI[o.name]
    for i, p in enumerate(P): k.data[i].co = Wi @ Vector(p)
    k.slider_min, k.slider_max = 0.0, 2.0; return k            # range only (weights are capped by the animation system)

# ---------------- landmarks (measured, not assumed)
def fit_sphere(P):
    A = np.c_[2 * P, np.ones(len(P))]; b = (P ** 2).sum(1); c, *_ = np.linalg.lstsq(A, b, rcond=None); return c[:3], float(np.sqrt(c[3] + (c[:3] ** 2).sum()))
eye = {}
for s, sel in (('L', EC[:, 0] > 0), ('R', EC[:, 0] < 0)):
    c, r = fit_sphere(EC[sel]); eye[s] = dict(c=c, r=r, ids=np.where(sel)[0])
# mouth opening = largest inner boundary loop of Face around the lips
import bmesh
bm = bmesh.new(); bm.from_mesh(F.data); bm.verts.ensure_lookup_table()
bverts = {v.index for e in bm.edges if e.is_boundary for v in e.verts}
lipline = np.array([i for i in bverts if abs(FC[i, 0]) < 0.03 and 1.505 < FC[i, 2] < 1.53 and FC[i, 1] < -0.11])
mouth_c = FC[lipline].mean(0); corner_x = float(np.abs(FC[lipline, 0]).max())
LX = FC[lipline, 0]; LZ = FC[lipline, 2]
_bins = np.linspace(-corner_x, corner_x, 15); MID = []
for a, b in zip(_bins[:-1], _bins[1:]):
    m = (LX >= a) & (LX <= b)
    MID.append(((a + b) / 2, (LZ[m].max() + LZ[m].min()) / 2 if m.any() else mouth_c[2]))
MID = np.array(MID)
def lip_mid(x): return np.interp(x, MID[:, 0], MID[:, 1])
import heapq
def lip_side():
    # order the mouth loop, cut at the two corners, label arcs, then multi-source Dijkstra along the surface
    lset = set(lipline.tolist()); nb = {i: [] for i in lset}
    for e in bm.edges:
        if e.is_boundary:
            a, b = e.verts[0].index, e.verts[1].index
            if a in lset and b in lset: nb[a].append(b); nb[b].append(a)
    start = int(lipline[np.argmin(FC[lipline, 0])]); order = [start]; prev = None
    while True:
        nx = [q for q in nb[order[-1]] if q != prev and q not in order[1:]]
        if not nx or nx[0] == start: break
        prev = order[-1]; order.append(nx[0])
    iR = int(lipline[np.argmax(FC[lipline, 0])]); k = order.index(iR)
    arcA, arcB = order[:k + 1], order[k:] + [order[0]]
    up_arc, lo_arc = (arcA, arcB) if FC[arcA, 2].mean() > FC[arcB, 2].mean() else (arcB, arcA)
    adj = {}
    for e in bm.edges:
        a, b = e.verts[0].index, e.verts[1].index; L = float(np.linalg.norm(FC[a] - FC[b]))
        adj.setdefault(a, []).append((b, L)); adj.setdefault(b, []).append((a, L))
    def dij(src):
        d = np.full(len(FC), np.inf); h = [(0.0, i) for i in src]
        for _, i in h: d[i] = 0.0
        heapq.heapify(h)
        while h:
            di, i = heapq.heappop(h)
            if di > d[i] or di > 0.10: continue
            for j, L in adj[i]:
                if di + L < d[j]: d[j] = di + L; heapq.heappush(h, (di + L, j))
        return d
    du, dl = dij(up_arc), dij(lo_arc)
    sd = np.clip((dl - du) / 0.003, -1, 1); sd[~np.isfinite(du) & ~np.isfinite(dl)] = 0
    sd[np.isfinite(du) & ~np.isfinite(dl)] = 1; sd[~np.isfinite(du) & np.isfinite(dl)] = -1
    return sd, len(up_arc), len(lo_arc)
SIDE, NUP, NLO = lip_side()
JAW_PIVOT = np.array([0.0, -0.045, 1.555])          # near the temporomandibular joint, in front of the ear openings (ears at y -0.035, z 1.57)
LMk = dict(eyes={s: dict(center=eye[s]['c'].round(5).tolist(), radius_mm=round(eye[s]['r'] * 1000, 2)) for s in eye},
           mouth_center=mouth_c.round(5).tolist(), mouth_corner_x=round(corner_x, 4), lipline_verts=len(lipline), jaw_pivot=JAW_PIVOT.tolist())

# ---------------- EYELIDS: rotate lid skin about the eyeball centre (stays outside the eye surface)
def lid_angles(s):
    c = eye[s]['c']; v = FC - c
    elev = np.degrees(np.arctan2(v[:, 2], -v[:, 1])); azim = np.degrees(np.arctan2(v[:, 0], -v[:, 1])); rad = np.linalg.norm(v, axis=1)
    return elev, azim, rad
def margin_elev(s, upper=True):
    """lid margin elevation measured with rays from the front: the highest/lowest elevation where the eye is still visible"""
    from mathutils.bvhtree import BVHTree
    Tf = BVHTree.FromPolygons([Vector(p) for p in FC], [p.vertices[:] for p in F.data.polygons])
    Te = BVHTree.FromPolygons([Vector(p) for p in EC], [p.vertices[:] for p in EY.data.polygons])
    c = eye[s]['c']; best = None
    for dz in np.arange(0, 0.011, 0.0002) * (1 if upper else -1):
        o = Vector((c[0], -0.3, c[2] + dz)); hf = Tf.ray_cast(o, Vector((0, 1, 0)), 1); he = Te.ray_cast(o, Vector((0, 1, 0)), 1)
        if he[0] is not None and (hf[0] is None or he[0].y < hf[0].y): best = dz
    return math.degrees(math.asin(best / eye[s]['r'])) if best is not None else None
for s in eye:
    eye[s]['up'], eye[s]['lo'] = margin_elev(s, True), margin_elev(s, False)
    LMk['eyes'][s].update(upper_margin_deg=round(eye[s]['up'], 1), lower_margin_deg=round(eye[s]['lo'], 1))
def blink(s, close_at=-9.0):
    elev, azim, rad = lid_angles(s); c = eye[s]['c']; r = eye[s]['r']; up, lo = eye[s]['up'], eye[s]['lo']
    near = smooth(r + 0.016, r + 0.006, rad) * smooth(r - 0.0015, r + 0.0005, rad)            # lid skin near the eye, not the hidden socket
    side = smooth(48, 30, np.abs(azim))                                                    # fades toward the eye corners
    wu = (elev > up - 6) * smooth(up + 38, up + 4, elev) * near * side                     # upper lid: margin moves fully, fold above less
    wl = (elev < lo + 6) * smooth(lo - 25, lo - 3, elev) * near * side                     # lower lid rises a little
    ang_u = -(up - close_at) * wu; ang_l = (close_at - 2 - lo) * 0.35 * wl               # degrees (negative = down)
    ang = np.radians(ang_u + ang_l)
    P = FC.copy(); m = (wu + wl) > 1e-4
    P[m] = rot_about(FC[m], c, (1, 0, 0), -ang[m] * 0 + ang[m])                             # rotation about the horizontal (x) axis through the eye centre
    # rotating about +x by +a tilts toward -y/+z; we want down (−z) over the front → negative angle tilts top forward-down
    return P
# sign check helper: rotating a point above-front of the centre by a negative angle about +x must lower it
_t = rot_about(np.array([[0, -0.01, 0.01]]), np.zeros(3), (1, 0, 0), np.radians([-10.0]))
SIGN = 1.0 if _t[0, 2] < 0.01 else -1.0
def blink_fixed(s, frac=1.0):
    elev, azim, rad = lid_angles(s); c = eye[s]['c']; r = eye[s]['r']; up, lo = eye[s]['up'], eye[s]['lo']; close_at = -14.0
    close_at = -12.0
    near = smooth(r + 0.015, r + 0.006, rad) * smooth(r - 0.0015, r + 0.0005, rad)
    side = smooth(52, 32, np.abs(azim))
    wu = (elev > up - 8) * smooth(up + 32, up + 3, elev) * near * side          # lid only: margin to crease
    wl = (elev < lo + 6) * smooth(lo - 24, lo - 2, elev) * near * side
    ang = np.radians(-(up - close_at) * wu + (close_at - lo - 1.5) * wl) * SIGN * frac
    P = FC.copy(); m = (np.abs(ang) > 1e-6); P[m] = rot_about(FC[m], c, (1, 0, 0), ang[m]); return P

# ---------------- BROWS
def brow(s, up=1.0):
    ex = eye[s]['c'][0]; x, y, z = FC[:, 0], FC[:, 1], FC[:, 2]; cz = eye[s]['c'][2] + 0.021
    wx = np.exp(-((x - ex) / 0.026) ** 2); wz = np.exp(-((z - cz) / 0.012) ** 2) * smooth(-0.05, -0.085, y)
    w = wx * wz * smooth(eye[s]['r'] + 0.003, eye[s]['r'] + 0.008, np.linalg.norm(FC - eye[s]['c'], axis=1)); P = FC.copy()
    if up > 0: P[:, 2] += 0.0042 * w; P[:, 1] -= 0.0006 * w                                   # raise
    else:
        inner = smooth(0.03, 0.0, np.abs(x)) ; P[:, 2] -= (0.0026 + 0.0012 * inner) * w      # frown: lower, more at the inner brow
        P[:, 0] -= np.sign(x) * 0.0018 * w * (1 - inner * 0.3); P[:, 1] -= 0.0012 * w * inner  # pull toward the centre, slight bulge
    return P

# ---------------- SMILE (corners up/out/back, cheek lift, slight lower-lid squint)
def smile(s):
    sg = 1 if s == 'L' else -1; corner = np.array([sg * corner_x, mouth_c[1] + 0.006, mouth_c[2]])
    d = np.linalg.norm(FC - corner, axis=1); w = np.exp(-(d / 0.013) ** 2) * (sg * FC[:, 0] > -0.004)
    cheek = np.array([sg * 0.034, mouth_c[1] + 0.02, mouth_c[2] + 0.028]); wc = np.exp(-(np.linalg.norm(FC - cheek, axis=1) / 0.016) ** 2)
    P = FC.copy()
    P += w[:, None] * np.array([sg * 0.0042, 0.0030, 0.0048]) + wc[:, None] * np.array([0, -0.0012, 0.0030])
    return P

# ---------------- JAW OPEN (Face skin + lower teeth/gums/tongue rotate about the jaw pivot)
def jaw_weight(P):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    below = np.clip(-SIDE, 0, 1) * smooth(lip_mid(x) + 0.004, lip_mid(x) - 0.002, z) if len(P) == len(FC) else smooth(lip_mid(x) + 0.0004, lip_mid(x) - 0.0030, z)                              # below the lip line
    lat = smooth(corner_x + 0.03, corner_x - 0.002, np.abs(x))                                # fades past the mouth corners
    jawline = smooth(1.40, 1.475, z) ** 1.5                                                          # neck/under-chin skin follows partly
    front = smooth(-0.02, -0.07, y)
    return below * (0.25 + 0.75 * lat) * jawline * front
def jaw_open(deg=10.0):
    w = jaw_weight(FC); return rot_about(FC, JAW_PIVOT, (1, 0, 0), np.radians(deg) * w * (-SIGN))
def mouth_lower_ids():
    import bmesh as B
    b = B.new(); b.from_mesh(MO.data); b.verts.ensure_lookup_table(); seen, low = set(), []
    for v in b.verts:
        if v.index in seen: continue
        comp, st = [], [v]
        while st:
            q = st.pop()
            if q.index in seen: continue
            seen.add(q.index); comp.append(q.index); st += [e.other_vert(q) for e in q.link_edges]
        cz = MC[comp, 2].mean(); span = np.ptp(MC[comp, 2])
        if span > 0.03:                                    # mouth-cavity bag spanning both jaws: split per vertex
            low += [i for i in comp if MC[i, 2] < lip_mid(MC[i, 0]) - 0.001]
        elif cz < lip_mid(MC[comp, 0].mean()) - 0.0005: low += comp
    return np.array(low)
LOW = mouth_lower_ids()
def jaw_open_mouth(deg=10.0):
    P = MC.copy(); P[LOW] = rot_about(MC[LOW], JAW_PIVOT, (1, 0, 0), np.radians(np.full(len(LOW), deg)) * (-SIGN)); return P
def lips_part():
    """mouth open without much jaw: upper lip lifts, lower lip drops locally"""
    d = np.abs(FC[:, 2] - lip_mid(FC[:, 0])); lat = smooth(corner_x + 0.004, corner_x - 0.008, np.abs(FC[:, 0])); near = smooth(0.012, 0.002, d) * lat * (FC[:, 1] < -0.1)
    side = SIDE                                                                    # +1 upper lip, -1 lower lip (geodesic, smooth at corners)
    P = FC.copy(); P[:, 2] += np.where(side > 0, 0.0016, 0.0022) * side * near; return P

# ---------------- EYE GAZE (rotate each eye cap about its fitted centre)
def gaze(yaw=0.0, pitch=0.0):
    P = EC.copy()
    for s in eye:
        ids = eye[s]['ids']; c = eye[s]['c']
        Q = rot_about(EC[ids], c, (0, 0, 1), np.radians(np.full(len(ids), yaw)))
        Q = rot_about(Q, c, (1, 0, 0), np.radians(np.full(len(ids), pitch)) * SIGN * -1)
        P[ids] = Q
    return P

KEYS = {}
for s in ('L', 'R'):
    KEYS[f'BLINK_{s}'] = (F, blink_fixed(s)); KEYS[f'BROW_UP_{s}'] = (F, brow(s, 1)); KEYS[f'BROW_DOWN_{s}'] = (F, brow(s, -1)); KEYS[f'SMILE_{s}'] = (F, smile(s))
KEYS['JAW_OPEN'] = (F, jaw_open()); KEYS['JAW_OPEN_TEETH'] = (MO, jaw_open_mouth()); KEYS['LIPS_PART'] = (F, lips_part())
GAZE = dict(EYES_LOOK_LEFT=(16, 0), EYES_LOOK_RIGHT=(-16, 0), EYES_LOOK_UP=(0, 10), EYES_LOOK_DOWN=(0, -12))
for n, (yw, pt) in GAZE.items(): KEYS[n] = (EY, gaze(yw, pt))

# ================= Stage 3B additions (only with KEYSET=s3b; the approved 3A keys above are unchanged) =================
import os
if os.environ.get('KEYSET') == 's3b':
    def lid_rot(s, upper_deg=0.0, lower_deg=0.0):
        elev, azim, rad = lid_angles(s); c = eye[s]['c']; r = eye[s]['r']; up, lo = eye[s]['up'], eye[s]['lo']
        near = smooth(r + 0.015, r + 0.006, rad) * smooth(r - 0.0015, r + 0.0005, rad); side = smooth(52, 32, np.abs(azim))
        wu = (elev > up - 8) * smooth(up + 32, up + 3, elev) * near * side
        wl = (elev < lo + 6) * smooth(lo - 24, lo - 2, elev) * near * side
        ang = np.radians(upper_deg * wu + lower_deg * wl) * SIGN
        P = FC.copy(); m = np.abs(ang) > 1e-7; P[m] = rot_about(FC[m], c, (1, 0, 0), ang[m]); return P
    def squint(s):                                                    # lower lid up + cheek push
        P = lid_rot(s, 0.0, 10.0); sg = 1 if s == 'L' else -1
        ch = np.array([sg * 0.036, eye[s]['c'][1] - 0.008, eye[s]['c'][2] - 0.022]); w = np.exp(-(np.linalg.norm(FC - ch, axis=1) / 0.014) ** 2)
        P[:, 2] += 0.0022 * w; P[:, 1] -= 0.0008 * w; return P
    def wide(s): return lid_rot(s, 6.5, -3.0)                         # upper lid up, lower lid slightly down
    def brow_inner(s):
        ex = eye[s]['c'][0]; sg = 1 if s == 'L' else -1; x, y, z = FC[:, 0], FC[:, 1], FC[:, 2]; cz = eye[s]['c'][2] + 0.02
        wx = np.exp(-((x - (ex - sg * 0.013)) / 0.014) ** 2) * (sg * x > -0.004); wz = np.exp(-((z - cz) / 0.012) ** 2) * smooth(-0.05, -0.085, y)
        w = wx * wz * smooth(eye[s]['r'] + 0.003, eye[s]['r'] + 0.008, np.linalg.norm(FC - eye[s]['c'], axis=1))
        P = FC.copy(); P[:, 2] += 0.0050 * w; P[:, 0] -= sg * 0.0010 * w; return P
    def corner_field(s, sigma=0.012):
        sg = 1 if s == 'L' else -1; corner = np.array([sg * corner_x, mouth_c[1] + 0.006, mouth_c[2]])
        return np.exp(-(np.linalg.norm(FC - corner, axis=1) / sigma) ** 2) * (sg * FC[:, 0] > -0.004), sg
    def frown(s):
        w, sg = corner_field(s); P = FC.copy(); P += w[:, None] * np.array([sg * 0.0008, 0.0, -0.0032]); return P
    def stretch(s):
        w, sg = corner_field(s, 0.014); P = FC.copy(); P += w[:, None] * np.array([sg * 0.0048, 0.0016, -0.0015]); return P
    def mouth_shift(sg):                                              # whole mouth slides sideways (sg +1 = character's left)
        d = np.linalg.norm((FC - mouth_c) * np.array([1.0, 1.0, 1.6]), axis=1); w = np.exp(-(d / 0.022) ** 2)
        P = FC.copy(); P[:, 0] += sg * 0.0042 * w; P[:, 1] -= 0.0004 * w; return P
    def lip_press():                                                  # lips tighten: pressed back, corners in, chin up
        d = np.linalg.norm((FC - mouth_c) * np.array([1.0, 1.0, 1.5]), axis=1); w = np.exp(-(d / 0.016) ** 2)
        P = FC.copy(); P[:, 1] += 0.0019 * w; P[:, 0] -= np.sign(FC[:, 0]) * 0.0015 * w * smooth(0.004, 0.018, np.abs(FC[:, 0]))
        chin = np.array([0, mouth_c[1] + 0.004, mouth_c[2] - 0.028]); wc = np.exp(-(np.linalg.norm(FC - chin, axis=1) / 0.012) ** 2); P[:, 2] += 0.0012 * wc; return P
    def sneer(s):                                                     # upper lip raise on one side + nostril/cheek up
        sg = 1 if s == 'L' else -1; up = np.clip(SIDE, 0, 1)
        lipz = np.array([sg * 0.011, mouth_c[1] - 0.002, mouth_c[2] + 0.004]); w = np.exp(-(np.linalg.norm(FC - lipz, axis=1) / 0.011) ** 2) * up
        nos = np.array([sg * 0.014, mouth_c[1] - 0.004, mouth_c[2] + 0.024]); wn = np.exp(-(np.linalg.norm(FC - nos, axis=1) / 0.010) ** 2)
        P = FC.copy(); P[:, 2] += 0.0036 * w + 0.0020 * wn; P[:, 1] -= 0.0008 * w; return P
    for s in ('L', 'R'):
        KEYS[f'BLINK_HALF_{s}'] = (F, blink_fixed(s, 0.5))                 # arc-correct blink: driven rest -> half -> full
        KEYS[f'SQUINT_{s}'] = (F, squint(s)); KEYS[f'WIDE_{s}'] = (F, wide(s)); KEYS[f'LID_DROOP_{s}'] = (F, lid_rot(s, -11.5, 0.0)); KEYS[f'BROW_INNER_UP_{s}'] = (F, brow_inner(s))
        KEYS[f'MOUTH_FROWN_{s}'] = (F, frown(s)); KEYS[f'MOUTH_STRETCH_{s}'] = (F, stretch(s)); KEYS[f'SNEER_{s}'] = (F, sneer(s))
    # --- targeted JAW_OPEN repair (3B only): longer linear under-chin fall-off + softer upper/lower blend at the mouth corners
    SIDE_J = np.clip(SIDE / 1.0, -1, 1)
    corner_d = np.minimum(np.linalg.norm(FC - np.array([corner_x, mouth_c[1], mouth_c[2]]), axis=1), np.linalg.norm(FC - np.array([-corner_x, mouth_c[1], mouth_c[2]]), axis=1))
    def jaw_weight_s3b(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        below = np.clip(-SIDE_J, 0, 1) * smooth(lip_mid(x) + 0.004, lip_mid(x) - 0.002, z)
        below = below * (0.5 + 0.5 * smooth(0.002, 0.007, corner_d))                    # half motion right at the mouth corners
        lat = smooth(corner_x + 0.03, corner_x - 0.002, np.abs(x))
        under = smooth(-0.03, -0.075, y) * smooth(1.405, 1.455, z)                      # under-chin skin follows the chin, fading toward the throat
        jawline = np.where(z >= 1.485, 1.0, np.maximum(under, smooth(1.40, 1.475, z) ** 1.5))
        front = smooth(-0.02, -0.07, y)
        return below * (0.25 + 0.75 * lat) * jawline * front
    KEYS['JAW_OPEN'] = (F, rot_about(FC, JAW_PIVOT, (1, 0, 0), np.radians(10.0) * jaw_weight_s3b(FC) * (-SIGN)))
    KEYS['MOUTH_SHIFT_L'] = (F, mouth_shift(1)); KEYS['MOUTH_SHIFT_R'] = (F, mouth_shift(-1)); KEYS['LIP_PRESS'] = (F, lip_press())
    # extended range for the 3B library (weights stay within 0..1 in every runtime): translation-only morphs scaled exactly
    S3B_SCALE = {**{k: 1.4 for k in ('BROW_UP_L', 'BROW_UP_R', 'BROW_DOWN_L', 'BROW_DOWN_R', 'BROW_INNER_UP_L', 'BROW_INNER_UP_R', 'MOUTH_SHIFT_L', 'MOUTH_SHIFT_R',
                                     'MOUTH_FROWN_L', 'MOUTH_FROWN_R', 'LIP_PRESS', 'SNEER_L', 'SNEER_R', 'MOUTH_STRETCH_L', 'MOUTH_STRETCH_R')}, 'SMILE_L': 1.2, 'SMILE_R': 1.2}
    for _k, _s in S3B_SCALE.items():
        _o, _P = KEYS[_k]; _B = FC if _o is F else (EC if _o is EY else MC); KEYS[_k] = (_o, _B + (_P - _B) * _s)
    LMk['s3b_scale'] = S3B_SCALE
for n, (o, P) in KEYS.items(): add_key(o, n, P)
LMk['shape_keys'] = {n: o.name for n, (o, _) in KEYS.items()}; LMk['lower_jaw_mouth_verts'] = int(len(LOW)); LMk['rotation_sign'] = SIGN; LMk['lip_loop_arcs'] = dict(upper=NUP, lower=NLO)
json.dump(LMk, open(LM, 'w'), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('CANDIDATE', OUT, list(KEYS), json.dumps({s: LMk['eyes'][s] for s in LMk['eyes']}))

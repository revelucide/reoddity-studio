"""Owner O17 (EP001 v7b review, 2026-12-18): when a character is asleep the eyes may stay fully closed for the whole shot.
Exception to the 0.35 s blink limit for sleeping shots only. A face segment whose library expression is marked asleep closes the
eyes (blink morphs, which own the lids) from its start until the next face segment or the end of the scene. It is allowed only
while Joe holds a lying library pose; the face QC (stage6_qc.face_limits) applies the same function, exempts exactly these frames
from the blink-length check and reports them as sleep_closed_s."""
RAMP_S = 0.2
class SleepRejected(ValueError): pass

def asleep_exprs():
    import stage6_directed as DIR
    return {n for n, e in DIR.library_expressions().items() if e.get('asleep')}

def windows(P, fps=30, names=None):
    names = asleep_exprs() if names is None else names
    segs = sorted(P['face']['segments'], key=lambda s: s['t']); out = []
    for i, s in enumerate(segs):
        if s['expr'] not in names: continue
        end = segs[i + 1]['t'] if i + 1 < len(segs) else P['duration']
        out.append((int(round(s['t'] * fps)), min(P['frames'], int(round(end * fps)))))
    if out and (P.get('stage6', {}).get('hold_pose') or {}).get('kind') != 'lie':
        raise SleepRejected('asleep expression used while Joe is not lying in a held library pose (O17: sleeping shots only)')
    return out

def lid_windows(P, fps=30, names=None):
    """the asleep windows whose expression also asks for the O20 lid corrective."""
    names = lid_fix_exprs() if names is None else names
    return windows(P, fps, names) if names else []

def apply(P, faces, info, fps=30, names=None, lid_names=None):
    """closes the eyes in place on the Stage 4.1 face frames; returns the closed frame numbers. Segments whose expression is
    marked lid_fix (O20) also key SLEEP_LID_FIX / SLEEP_EYE_SET on the same arc (add_sleep_shapes makes the keys)."""
    closed = []; lid_names = lid_fix_exprs() if lid_names is None and names is None else (lid_names or set())
    fixw = set(lid_windows(P, fps, lid_names)) if lid_names else set()
    for f0, f1 in windows(P, fps, names):
        for f in range(f0, f1):
            u = 1.0 if f0 == 0 else min(1.0, (f - f0 + 1) / (RAMP_S * fps)); w = faces[f]
            half, full = (2 * u, 0.0) if u <= 0.5 else (2 - 2 * u, 2 * u - 1)   # same arc as a blink: rest -> half -> closed
            for k in ('WIDE_L', 'WIDE_R', 'LID_DROOP_L', 'LID_DROOP_R', 'SQUINT_L', 'SQUINT_R'):
                if k in w: w[k] *= max(0.0, 1.0 - 3.0 * u)
            w['BLINK_HALF_L'] = w['BLINK_HALF_R'] = half; w['BLINK_L'] = w['BLINK_R'] = full
            if (f0, f1) in fixw: w[LID_KEY] = w[EYE_KEY] = full
            info[f] = dict(info[f], blink=round(max(info[f].get('blink', 0.0), u), 4), asleep=True); closed.append(f)
    return closed


# ---------------------------------------------------------------------------------------------------------------------------
# Owner O20 (EP001 preview v8 review, 2026-12-18; card "Sleep-only lid corrective" 13:35 UTC).
# Cause (measured): Joe's approved BLINK_L/BLINK_R morphs move the lids only ~1.5-2.6 mm, so at full closure the lids never meet at
# the outer corner; a held close-up from the side sees the eyeball through that pocket (701 px at 3x in SC5 v8). Weights on the
# existing morphs, gaze and eye position alone do not close it. Fix, applied only on asleep frames of an expression marked lid_fix:
#  * SLEEP_LID_FIX: a corrective shape key added to the Face mesh in the compiled scene only (the approved asset file, its Basis
#    and its morphs are untouched). From the closed lids (Basis + BLINK), the outer half of each eye's lid band is drawn together
#    toward the lash line (z_mid) -- full inside +-inner, easing back to unchanged at +-outer -- weighted to the lateral half of the
#    eye (x_from..x_to), to the front of the eye centre (y) and to the lid skin near the eyeball (r_max): brows never move.
#  * SLEEP_EYE_SET: each eyeball sits eye_back mm deeper and eye_in mm toward the nose (eye placement, Eyes mesh key).
# Both keys follow the same arc as the closing blink. QC (stage6_qc.sleep_eyes) fails the scene on any eyeball pixel seen through
# the lids (rays at 3x the preview resolution, both eye regions, every asleep frame) or any flipped/collapsed lid triangle.
LID = dict(z_mid=-0.0015, inner=0.0045, outer=0.0075, x_from=0.004, x_ramp=0.002, x_to=0.014, x_fade=0.0025,
           y_from=-0.0003, y_ramp=0.0012, r_max=0.0145, r_fade=0.002, eye_back=0.001, eye_in=0.001,
           relax_iters=30, relax_r=0.016, relax_fade=0.003, relax_seam=0.002)
# O32 (owner review of preview v11, 2026-12-20): the closed lids read as creased/in pain. Expressions marked lid_relax also smooth
# the closed lid skin (Laplacian on the closed positions, relax_iters passes, inside relax_r of each eye centre and in front of it)
# while every vertex within relax_seam of the lash line stays put, so the lids stay shut (QC sleep_eyes still requires 0 eye px).
LID_KEY, EYE_KEY = 'SLEEP_LID_FIX', 'SLEEP_EYE_SET'
RAY_W, RAY_H = 1620, 2880                     # 3x the 540x960 preview, 1.5x the 1080x1920 final
COLLAPSE_FRAC = 0.05                          # a lid triangle under 5% of its rest area counts as collapsed

def lid_fix_exprs():
    import stage6_directed as DIR
    return {n for n, e in DIR.library_expressions().items() if e.get('asleep') and e.get('lid_fix')}

def lid_relax_exprs():
    import stage6_directed as DIR
    return {n for n, e in DIR.library_expressions().items() if e.get('asleep') and e.get('lid_fix') and e.get('lid_relax')}

def _eye_centres(eyes):
    import numpy as np
    V = np.array([v.co[:] for v in eyes.data.vertices]); return {s: V[(V[:, 0] * s) > 0].mean(0) for s in (1, -1)}

def _relax(face, eyes, P, L):
    import numpy as np
    nb = [[] for _ in range(len(P))]
    for e in face.data.edges: a, b = e.vertices; nb[a].append(b); nb[b].append(a)
    base = np.array([v.co[:] for v in face.data.shape_keys.key_blocks['Basis'].data]); w = np.zeros(len(P)); seam = np.zeros(len(P), bool)
    for s, C in _eye_centres(eyes).items():
        r = np.linalg.norm(base - C, axis=1); front = np.clip(-(base - C)[:, 1] / 0.002, 0, 1)
        w = np.maximum(w, np.clip((L['relax_r'] - r) / L['relax_fade'], 0, 1) * front)
        q = P - C; seam |= (np.abs(q[:, 2] - L['z_mid']) < L['relax_seam']) & (np.linalg.norm(q, axis=1) < 0.02)
    w[seam] = 0; idx = np.nonzero(w > 0)[0]; P = P.copy()
    for _ in range(L['relax_iters']):
        M = np.array([P[nb[i]].mean(0) for i in idx]); P[idx] += 0.5 * w[idx, None] * (M - P[idx])
    return P

def lid_fix_offsets(face, eyes, L=LID, relax=False):
    """per-vertex offsets (rest space) of SLEEP_LID_FIX on top of the closed blink, and the closed-blink offsets."""
    import numpy as np
    kb = face.data.shape_keys.key_blocks; base = np.array([v.co[:] for v in kb['Basis'].data]); fix = np.zeros_like(base); blink = np.zeros_like(base)
    A, B = L['inner'], L['outer']
    def squash(o):
        a = np.abs(o); return np.where(a <= A, 0.0, np.where(a < B, np.sign(o) * (a - A) * B / (B - A), o))
    for s, C in _eye_centres(eyes).items():
        d = np.array([v.co[:] for v in kb['BLINK_L' if s > 0 else 'BLINK_R'].data]) - base; blink += d
        r = base + d - C; x = r[:, 0] * s
        w = (np.clip((L['x_to'] - x) / L['x_fade'], 0, 1) * np.clip((x - L['x_from']) / L['x_ramp'], 0, 1)
             * np.clip(-(r[:, 1] - L['y_from']) / L['y_ramp'], 0, 1) * np.clip((L['r_max'] - np.linalg.norm(r, axis=1)) / L['r_fade'], 0, 1))
        fix[:, 2] += (L['z_mid'] + squash(r[:, 2] - L['z_mid']) - r[:, 2]) * w
    if relax: fix = _relax(face, eyes, base + blink + fix, L) - base - blink
    return _unfold(face, base, blink, fix), blink

def _topology(face):
    """all triangles of the Face mesh and each one's edge neighbours (whole mesh, so border triangles are judged like any other)."""
    import numpy as np
    me = face.data; me.calc_loop_triangles(); T = np.array([t.vertices[:] for t in me.loop_triangles]); edges = {}
    for ti, t in enumerate(T):
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])): edges.setdefault((min(a, b), max(a, b)), []).append(ti)
    adj = [[] for _ in T]
    for ts in edges.values():
        for a in ts: adj[a] += [b for b in ts if b != a]
    return T, [np.array(a, dtype=int) for a in adj]

def _bad_tris(T, adj, idx, V, A0):
    import numpy as np
    c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); A = np.linalg.norm(c, axis=1); N = c / np.maximum(A[:, None], 1e-15)
    flipped = [i for i in idx if len(adj[i]) and N[i] @ (N[adj[i]] * A[adj[i], None]).sum(0) < 0]
    collapsed = [i for i in idx if A[i] < COLLAPSE_FRAC * A0[i]]
    return flipped, collapsed, A

def _unfold(face, base, blink, fix, iters=200):
    """relaxes the corrective where a lid triangle would fold (normal against its neighbours) or collapse: the closed-lid
    offsets of those triangles' vertices and their neighbours move halfway to their neighbours' mean, until none is left."""
    import numpy as np
    nb = [set() for _ in range(len(base))]
    for e in face.data.edges: a, b = e.vertices; nb[a].add(b); nb[b].add(a)
    region = set(np.nonzero(np.linalg.norm(blink, axis=1) + np.linalg.norm(fix, axis=1) > 1e-6)[0].tolist()); ring = set(region)
    for v in region: ring |= nb[v]
    T, adj = _topology(face); idx = [i for i, t in enumerate(T) if any(int(v) in ring for v in t)]
    _, _, A0 = _bad_tris(T, adj, [], base, np.ones(len(T))); D = blink + fix
    fb, cb, _ = _bad_tris(T, adj, idx, base + blink, A0); blink_bad = set(fb) | set(cb)   # folds the approved blink already makes
    for _ in range(iters):
        fl, co, _ = _bad_tris(T, adj, idx, base + D, A0)
        if not fl and not co: break
        relax, shrink = set(), set()
        for i in fl + co:
            for v in T[i]:
                if i in blink_bad: relax.add(int(v)); relax |= nb[int(v)]      # smooth the blink's own fold out
                else: shrink.add(int(v))                                       # the corrective made it: back off there
        D2 = D.copy()
        for v in relax & ring: D2[v] = 0.5 * D[v] + 0.5 * D[list(nb[v])].mean(0)
        for v in shrink: D2[v] = blink[v] + 0.5 * (D2[v] - blink[v])
        D = D2
    return D - blink

def add_sleep_shapes(face, eyes, L=LID, relax=False):
    """adds the two runtime keys to the compiled scene's Face and Eyes (value 0; apply() keys them). Returns a report."""
    import numpy as np
    from mathutils import Vector
    fix, _ = lid_fix_offsets(face, eyes, L, relax); kb = face.data.shape_keys.key_blocks; k = face.shape_key_add(name=LID_KEY, from_mix=False)
    moved = np.nonzero(np.linalg.norm(fix, axis=1) > 1e-7)[0]
    for i in moved: k.data[i].co = kb['Basis'].data[i].co + Vector(fix[i])
    ek = eyes.shape_key_add(name=EYE_KEY, from_mix=False); eb = eyes.data.shape_keys.key_blocks['Basis']
    for i, v in enumerate(eb.data):
        s = 1 if v.co.x > 0 else -1; ek.data[i].co = v.co + Vector((-s * L['eye_in'], L['eye_back'], 0.0))   # rest front is -y: +y is deeper
    k.value = ek.value = 0.0
    return dict(lid_relax=bool(relax), lid_verts=int(len(moved)), lid_max_mm=round(float(np.linalg.norm(fix, axis=1).max() * 1000), 2), eye_back_mm=L['eye_back'] * 1000, eye_in_mm=L['eye_in'] * 1000)

def _lid_tris(face):
    import numpy as np
    kb = face.data.shape_keys.key_blocks; base = np.array([v.co[:] for v in kb['Basis'].data]); moved = set()
    for k in ('BLINK_L', 'BLINK_R', LID_KEY):
        if k in kb: moved |= set(np.nonzero(np.linalg.norm(np.array([v.co[:] for v in kb[k].data]) - base, axis=1) > 1e-5)[0].tolist())
    T, adj = _topology(face); idx = [i for i, t in enumerate(T) if any(int(v) in moved for v in t)]
    _, _, A0 = _bad_tris(T, adj, [], base, np.ones(len(T)))
    return base, T, adj, idx, A0

def lid_triangles(face, cache=None):
    """flipped (normal against its edge neighbours' area-weighted normal: the lid folds through itself) and collapsed (< COLLAPSE_FRAC
    of rest area) lid triangles of the Face mesh's current shape-key mix (the armature moves the head rigidly around the eyes)."""
    import numpy as np
    base, T, adj, idx, A0 = cache or _lid_tris(face); kb = face.data.shape_keys.key_blocks; S = base.copy()
    for k in kb[1:]:
        if k.value: S += (np.array([v.co[:] for v in k.data]) - base) * k.value
    fl, co, A = _bad_tris(T, adj, idx, S, A0)
    return dict(lid_tris=len(idx), flipped=len(fl), collapsed=len(co), min_area_ratio=round(float(min(A[i] / max(A0[i], 1e-15) for i in idx)), 3))

def eye_pixels(sc, cam, eyes):
    """eyeball pixels visible from the camera at RAY_W x RAY_H, per eye (rest x > 0 = Joe's left)."""
    import bpy
    from bpy_extras.object_utils import world_to_camera_view as w2c
    dg = bpy.context.evaluated_depsgraph_get(); E = eyes.evaluated_get(dg); me = E.to_mesh(); M = eyes.matrix_world
    P = [w2c(sc, cam, M @ v.co) for v in me.vertices]; E.to_mesh_clear()
    if not P or max(p.z for p in P) <= 0: return dict(L=0, R=0, in_view=False)
    x0, x1 = max(0.0, min(p.x for p in P)), min(1.0, max(p.x for p in P)); y0, y1 = max(0.0, min(p.y for p in P)), min(1.0, max(p.y for p in P))
    fr = [cam.matrix_world @ c for c in cam.data.view_frame(scene=sc)]; o = cam.matrix_world.translation; n = dict(L=0, R=0)
    side = [eyes.data.vertices[pg.vertices[0]].co.x for pg in eyes.data.polygons]
    for j in range(int(y0 * RAY_H), int(y1 * RAY_H) + 1):
        for i in range(int(x0 * RAY_W), int(x1 * RAY_W) + 1):
            p = fr[2] + (fr[1] - fr[2]) * ((i + .5) / RAY_W) + (fr[3] - fr[2]) * ((j + .5) / RAY_H)
            hit, loc, _, idx, ob, _ = sc.ray_cast(dg, o, (p - o).normalized())
            if hit and ob.original == eyes: n['L' if side[idx] > 0 else 'R'] += 1   # the hit polygon's rest-pose side
    return dict(n, in_view=True)

def measure(sc, cam, face, eyes, frames):
    """O20 QC data for every asleep frame (stage6_qc.sleep_eyes judges it)."""
    import bpy
    cache = _lid_tris(face); per = []
    for f in frames:
        sc.frame_set(f); px = eye_pixels(sc, cam, eyes); tri = lid_triangles(face, cache)
        per.append(dict(frame=f, eye_px_L=px['L'], eye_px_R=px['R'], flipped=tri['flipped'], collapsed=tri['collapsed'], min_area_ratio=tri['min_area_ratio']))
    return dict(frames=len(per), ray_grid=[RAY_W, RAY_H], lid_tris=len(cache[3]), per_frame=per)

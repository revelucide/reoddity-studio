# MC_01 Stage 6 — limb edge-framing gate (owner rule: "no visible limb cut at a joint"; waist-up/medium framing is fine).
# Each arm is three segments from the BAKED rig (what renders): upper arm (shoulder->elbow), forearm (elbow->wrist), hand
# (wrist->fingertip; the rig has no finger bones, so the fingertip is the hand bone extended by FINGER_EXT).
# A frame edge crossing a segment is a CUT when it crosses the hand anywhere (a partial hand), or crosses an arm segment within
# JOINT_R of the shoulder, elbow or wrist (a limb cut at a joint). A segment cut in its middle (e.g. forearm leaving the frame with
# the hand fully out) is allowed. Tracks without arm joints (older episodes) fall back to the Stage 4 hand point as a HAND_R disc.
# refine(): per shot, one constant reframe for the whole shot: focal length x0.85..1.30 plus a small pan/tilt of the aim (no per-frame
# zoom or pan; camera POSITION unchanged, so the Stage 5 set-validity test is unaffected). A candidate is accepted only if it keeps the
# head in frame (and within HEAD_SHIFT of where it was), keeps every frame that met the face-readability rule meeting it, and keeps a
# reveal's sign in frame. Smallest change wins; if none removes every cut, the one with fewest cut frames is used and the rest logged.
# Gate: only HAND and WRIST cuts are gated. A gated cut lasting HOLD_FRAMES or more consecutive frames is HELD and fails camera QC;
# shorter runs are a hand passing across the edge mid-gesture and are reported for owner review. Elbow/shoulder cuts are measured and
# reported but not gated: the approved Stage 4 waist_up preset puts the bottom edge near elbow height by design, so gating elbows is
# an owner decision about that preset. The reframe prefers framings that do not add elbow/shoulder cuts.
# Frozen Stage 4.1/5 camera code is only called, never edited.
import math
X_EDGE, Y_EDGE = 9 / 16, 1.0   # normalised 9:16 frame (stage4_camera_system.project convention)
SENSOR_H = 36.0
JOINT_R = 0.07                 # m: an edge crossing this close to a joint cuts the limb at that joint
FINGER_EXT = 1.3               # fingertip = wrist + 1.3 x hand bone (wrist -> fingertips ~0.19 m)
HAND_R = 0.10                  # m, fallback hand disc around the Stage 4 hand point
HEAD_MARGIN = 0.04
HEAD_SHIFT = 0.18              # the head may move at most this far in the frame
HOLD_FRAMES = 8                # 0.27 s at 30 fps
GATED = ('hand', 'wrist')      # cuts that fail camera QC when held; elbow/shoulder are reported only
def gated(cuts): return [x for x in cuts if x[1] in GATED]
ARM_BONES = ('Arm', 'ForeArm', 'Hand')
SCALES = [round(1 + k * 0.025, 3) for k in range(-6, 13)]            # focal-length factor 0.85 .. 1.30
SHIFTS = [round(k * 0.04, 2) for k in range(-3, 4)]                  # pan/tilt of the aim, normalised frame units
def _cost(s, dx, dy): return abs(math.log(s)) + 0.6 * (abs(dx) + abs(dy))
CANDIDATES = sorted(((s, dx, dy) for s in SCALES for dx in SHIFTS for dy in SHIFTS if (s, dx, dy) != (1.0, 0.0, 0.0)), key=lambda t: (_cost(*t), t))
def arm_points(arm, prefix='mixamorig:'):
    """[[shoulder, elbow, wrist, fingertip] for Left, Right] in world space from an evaluated armature object."""
    M = arm.matrix_world; out = []
    for sd in ('Left', 'Right'):
        a, f, h = (arm.pose.bones[f'{prefix}{sd}{b}'] for b in ARM_BONES)
        w = M @ h.head; t = M @ h.tail
        out.append([tuple(M @ a.head), tuple(M @ f.head), tuple(w), tuple(w + (t - w) * FINGER_EXT)])
    return out
def _proj(c, p):
    """(x, y, depth) of world point p for camera c; same maths as stage4_camera_system.project."""
    fx, fy, fz = (c['target'][i] - c['loc'][i] for i in range(3)); n = math.sqrt(fx * fx + fy * fy + fz * fz); fx, fy, fz = fx / n, fy / n, fz / n
    rx, ry = fy, -fx; rn = math.hypot(rx, ry); rx, ry = rx / rn, ry / rn; ux, uy, uz = ry * fz, -rx * fz, rx * fy - ry * fx
    vx, vy, vz = (p[i] - c['loc'][i] for i in range(3)); z = vx * fx + vy * fy + vz * fz
    if z <= 1e-6: return None
    k = c['lens'] / (SENSOR_H / 2); return (vx * rx + vy * ry) / z * k, (vx * ux + vy * uy + vz * uz) / z * k, z
def _inside(q): return abs(q[0]) <= X_EDGE and abs(q[1]) <= Y_EDGE
def _edge(q): return ('left' if q[0] < 0 else 'right') if abs(q[0]) - X_EDGE >= abs(q[1]) - Y_EDGE else ('bottom' if q[1] < 0 else 'top')
def _crossing(c, a, b):
    """world fraction t in (0,1) where segment a->b crosses the frame boundary, and the edge; None if it does not cross."""
    qa, qb = _proj(c, a), _proj(c, b)
    if not qa or not qb or _inside(qa) == _inside(qb): return None
    lo, hi = 0.0, 1.0; ia = _inside(qa)
    for _ in range(14):
        m = (lo + hi) / 2; qm = _proj(c, tuple(a[i] + (b[i] - a[i]) * m for i in range(3)))
        if qm and _inside(qm) == ia: lo = m
        else: hi = m
    return (lo + hi) / 2, _edge(qb if ia else qa)
SEG = (('upper arm', 0, 1, 'shoulder', 'elbow'), ('forearm', 1, 2, 'elbow', 'wrist'), ('hand', 2, 3, 'wrist', None))
def limb_cuts(c, st):
    """[(arm, what, edge)] where a frame edge cuts a hand, or cuts an arm within JOINT_R of a joint."""
    out = []
    arms = st.get('arms')
    if not arms:                                                     # fallback for tracks without baked arm joints
        for i, h in enumerate(st.get('hands', [])):
            q = _proj(c, h)
            if not q: continue
            x, y, z = q; r = HAND_R * (c['lens'] / (SENSOR_H / 2)) / z; ax, ay = abs(x), abs(y)
            if ax - r < X_EDGE < ax + r and ay < Y_EDGE + r: out.append((i, 'hand', 'left' if x < 0 else 'right'))
            elif ay - r < Y_EDGE < ay + r and ax < X_EDGE + r: out.append((i, 'hand', 'bottom' if y < 0 else 'top'))
        return out
    for i, P in enumerate(arms):
        for name, ia, ib, ja, jb in SEG:
            x = _crossing(c, P[ia], P[ib])
            if not x: continue
            t, edge = x; L = math.dist(P[ia], P[ib])
            if name == 'hand': out.append((i, 'hand', edge)); continue
            if t * L < JOINT_R: out.append((i, ja, edge))
            elif (1 - t) * L < JOINT_R: out.append((i, jb, edge))
    return out
def head_in(c, st, m=HEAD_MARGIN):
    q = _proj(c, st['head']); return bool(q) and abs(q[0]) <= X_EDGE - m and abs(q[1]) <= Y_EDGE - m
def audit(cams, states):
    """frames (non-insert) where a limb is cut: [(frame, shot, preset, [(arm, what, edge)])]."""
    return [(f, c.get('shot'), c.get('preset'), cut) for f, (c, st) in enumerate(zip(cams, states)) if c.get('preset') != 'prop_insert' for cut in [limb_cuts(c, st)] if cut]
def _basis(c):
    fx, fy, fz = (c['target'][i] - c['loc'][i] for i in range(3)); n = math.sqrt(fx * fx + fy * fy + fz * fz); fx, fy, fz = fx / n, fy / n, fz / n
    rx, ry = fy, -fx; rn = math.hypot(rx, ry); rx, ry = rx / rn, ry / rn; return n, (rx, ry, 0.0), (ry * fz, -rx * fz, rx * fy - ry * fx)
def _reframe(c, s, dx, dy, face_h):
    """same camera position; lens x s; aim moved so the old frame point (dx, dy) becomes the new centre."""
    n, r, u = _basis(c); k = c['lens'] / (SENSOR_H / 2)
    t = tuple(c['target'][i] + (r[i] * dx + u[i] * dy) * n / k for i in range(3))
    sp = c['span'] / s if c.get('span') else None
    return dict(c, target=t, lens=c['lens'] * s, **({'span': sp, 'face_px': round(face_h / sp * 960)} if sp else {}))
def refine(cams, states, props, readability, face_h):
    """reframe shots with cut limbs by one whole-shot reframe; returns (cams, log). Unresolved frames are logged, not hidden."""
    sign = next((p for p in props if p.get('type') == 'sign' and p.get('_world')), None); RD = readability; log = []
    readable = lambda c: c.get('face_px', 0) >= RD['face_px_min'] and (c.get('facing_deg') or 0) <= RD['facing_max_deg']
    def head_moved(a, b, st):
        qa, qb = _proj(a, st['head']), _proj(b, st['head']); return bool(qa and qb) and math.hypot(qa[0] - qb[0], qa[1] - qb[1]) > HEAD_SHIFT
    shots = {}
    for f, c in enumerate(cams[:len(states)]):
        if c.get('preset') != 'prop_insert': shots.setdefault(c.get('shot'), []).append(f)
    for sid, frs in shots.items():
        cut0 = {f: limb_cuts(cams[f], states[f]) for f in frs}
        bad0 = [f for f in frs if gated(cut0[f])]
        if not bad0: continue
        info0 = sum(1 for f in frs if len(cut0[f]) > len(gated(cut0[f])))
        best = None
        for s, dx, dy in CANDIDATES:
            new = {f: _reframe(cams[f], s, dx, dy, face_h) for f in frs}
            if any(head_in(cams[f], states[f]) and (not head_in(new[f], states[f]) or head_moved(cams[f], new[f], states[f])) for f in frs): continue
            if any(readable(cams[f]) and not readable(new[f]) for f in frs): continue
            if sign and cams[frs[0]].get('preset') in ('reveal', 'env_reveal'):
                if any((lambda q: not q or not _inside(q))(_proj(new[f], sign['_world'])) for f in frs): continue
            cuts = {f: limb_cuts(new[f], states[f]) for f in frs}
            bad = [f for f in frs if gated(cuts[f])]; info = sum(1 for f in frs if len(cuts[f]) > len(gated(cuts[f])))
            if best is None or (len(bad), info) < (len(best[1]), best[3]): best = ((s, dx, dy), bad, new, info)
            if not bad and info <= info0: break
        pre = cams[frs[0]].get('preset')
        if best and len(best[1]) < len(bad0):
            (s, dx, dy), bad, new, info = best
            for f in frs: cams[f] = new[f]
            log.append(dict(shot=sid, preset=pre, frames=[frs[0], frs[-1]], lens_scale=s, pan=dx, tilt=dy, cut_frames_before=len(bad0), cut_frames_after=len(bad),
                            elbow_shoulder_frames_before=info0, elbow_shoulder_frames_after=info,
                            note=f'hand/wrist cut at frame edge in {len(bad0)} frames -> whole-shot reframe: focal length x{s:.3f}, pan {dx:+.2f}, tilt {dy:+.2f} (camera position unchanged)'
                                 + (f'; {len(bad)} frames remain' if bad else '')))
        else:
            log.append(dict(shot=sid, preset=pre, frames=[frs[0], frs[-1]], lens_scale=1.0, pan=0.0, tilt=0.0, cut_frames_before=len(bad0), cut_frames_after=len(bad0),
                            elbow_shoulder_frames_before=info0, elbow_shoulder_frames_after=info0,
                            note=f'hand/wrist cut at frame edge in {len(bad0)} frames; no whole-shot reframe within limits keeps head/readability/sign'))
    return cams, log
def runs(aud):
    """contiguous runs of cut frames per shot: [dict(shot, preset, frames=[f0, f1], n, cuts)]."""
    out = []
    for f, sid, pre, cut in aud:
        tags = {f'{"LR"[a]}:{w}@{e}' for a, w, e in cut}
        if out and out[-1]['shot'] == sid and f == out[-1]['frames'][1] + 1: out[-1]['frames'][1] = f; out[-1]['n'] += 1; out[-1]['cuts'] |= tags
        else: out.append(dict(shot=sid, preset=pre, frames=[f, f], n=1, cuts=tags))
    for r in out: r['cuts'] = sorted(r['cuts'])
    return out
def summary(cams, states):
    aud = audit(cams, states)
    g = [(f, sid, pre, gated(cut)) for f, sid, pre, cut in aud if gated(cut)]
    o = [(f, sid, pre, [x for x in cut if x[1] not in GATED]) for f, sid, pre, cut in aud if len(cut) > len(gated(cut))]
    rs = runs(g); held = [r for r in rs if r['n'] >= HOLD_FRAMES]
    return dict(method='arm joints' if states and states[0].get('arms') else 'hand point (fallback)', gated=list(GATED), cut_frames=sum(r['n'] for r in rs),
                held_runs=held, transit_runs=[r for r in rs if r['n'] < HOLD_FRAMES], hold_frames=HOLD_FRAMES, joint_r_m=JOINT_R,
                elbow_shoulder_report=dict(frames=len(o), runs=[r for r in runs(o) if r['n'] >= HOLD_FRAMES]), PASS=not held)

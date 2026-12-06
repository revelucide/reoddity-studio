# MC_01 Stage 6 — hand edge-framing gate (owner rule: no visible limb cut at a joint).
# The tracks record each hand as the Hand bone tail (mid-hand); the wrist and fingertips lie ~0.1 m either side, so a hand is a
# disc of HAND_R around that point. A hand is CUT when that disc straddles a frame edge (part in, part out). Fully in or fully
# out is fine (waist-up framing normally leaves hands out of frame).
# refine(): per shot, one constant reframe for the whole shot: focal length x0.85..1.30 plus a small pan/tilt of the aim (no per-frame
# zoom or pan; camera POSITION unchanged, so the Stage 5 set-validity test is unaffected). A candidate is accepted only if it keeps the
# head in frame (and within HEAD_SHIFT of where it was), keeps every frame that met the face-readability rule meeting it, and keeps a
# reveal's sign in frame. Smallest change wins; if none removes every cut, the one with fewest cut frames is used and the rest logged.
# Frozen Stage 4.1/5 camera code is only called, never edited.
import math
HAND_R = 0.10                  # m, half a hand (wrist->fingertips ~0.19 m)
X_EDGE, Y_EDGE = 9 / 16, 1.0   # normalised 9:16 frame (stage4_camera_system.project convention)
HEAD_MARGIN = 0.04
SCALES = [round(1 + k * 0.025, 3) for k in range(-6, 13)]            # focal-length factor 0.85 .. 1.30
SHIFTS = [round(k * 0.04, 2) for k in range(-3, 4)]                  # pan/tilt of the aim, normalised frame units (|x| <= 9/16 is the frame)
HEAD_SHIFT = 0.18                                                    # the head may move at most this far in the frame
def _cost(s, dx, dy): return abs(math.log(s)) + 0.6 * (abs(dx) + abs(dy))
CANDIDATES = sorted(((s, dx, dy) for s in SCALES for dx in SHIFTS for dy in SHIFTS if (s, dx, dy) != (1.0, 0.0, 0.0)), key=lambda t: (_cost(*t), t))
SENSOR_H = 36.0
def _proj(c, p):
    """(x, y, depth) of world point p for camera c; same maths as stage4_camera_system.project."""
    fx, fy, fz = (c['target'][i] - c['loc'][i] for i in range(3)); n = math.sqrt(fx * fx + fy * fy + fz * fz); fx, fy, fz = fx / n, fy / n, fz / n
    rx, ry = fy, -fx; rn = math.hypot(rx, ry); rx, ry = rx / rn, ry / rn; ux, uy, uz = ry * fz, -rx * fz, rx * fy - ry * fx
    vx, vy, vz = (p[i] - c['loc'][i] for i in range(3)); z = vx * fx + vy * fy + vz * fz
    if z <= 1e-6: return None
    k = c['lens'] / (SENSOR_H / 2); return (vx * rx + vy * ry) / z * k, (vx * ux + vy * uy + vz * uz) / z * k, z
def hand_cuts(c, st):
    """list of (hand index, edge) where that hand's disc straddles a frame edge."""
    out = []
    for i, h in enumerate(st.get('hands', [])):
        q = _proj(c, h)
        if not q: continue
        x, y, z = q; r = HAND_R * (c['lens'] / (SENSOR_H / 2)) / z; ax, ay = abs(x), abs(y)
        if ax - r < X_EDGE < ax + r and ay < Y_EDGE + r: out.append((i, 'left' if x < 0 else 'right'))
        elif ay - r < Y_EDGE < ay + r and ax < X_EDGE + r: out.append((i, 'bottom' if y < 0 else 'top'))
    return out
def head_in(c, st, m=HEAD_MARGIN):
    q = _proj(c, st['head']); return bool(q) and abs(q[0]) <= X_EDGE - m and abs(q[1]) <= Y_EDGE - m
def audit(cams, states):
    """frames (non-insert) where a hand is cut by the frame edge: [(frame, shot, preset, [(hand, edge)])]."""
    return [(f, c.get('shot'), c.get('preset'), cut) for f, (c, st) in enumerate(zip(cams, states)) if c.get('preset') != 'prop_insert' for cut in [hand_cuts(c, st)] if cut]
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
    """reframe shots with cut hands by one whole-shot focal-length change; returns (cams, log). Unresolved frames are logged, not hidden."""
    sign = next((p for p in props if p.get('type') == 'sign' and p.get('_world')), None); RD = readability; log = []
    shots = {}
    for f, c in enumerate(cams[:len(states)]):
        if c.get('preset') != 'prop_insert': shots.setdefault(c.get('shot'), []).append(f)
    for sid, frs in shots.items():
        bad0 = [f for f in frs if hand_cuts(cams[f], states[f])]
        if not bad0: continue
        readable = lambda c, f: c.get('face_px', 0) >= RD['face_px_min'] and (c.get('facing_deg') or 0) <= RD['facing_max_deg']
        best = None
        def head_moved(a, b, st):
            qa, qb = _proj(a, st['head']), _proj(b, st['head']); return bool(qa and qb) and math.hypot(qa[0] - qb[0], qa[1] - qb[1]) > HEAD_SHIFT
        for s, dx, dy in CANDIDATES:
            new = {f: _reframe(cams[f], s, dx, dy, face_h) for f in frs}
            if any(head_in(cams[f], states[f]) and (not head_in(new[f], states[f]) or head_moved(cams[f], new[f], states[f])) for f in frs): continue
            if any(readable(cams[f], f) and not readable(new[f], f) for f in frs): continue
            if sign and cams[frs[0]].get('preset') in ('reveal', 'env_reveal'):
                if any((lambda q: not q or abs(q[0]) > X_EDGE or abs(q[1]) > Y_EDGE)(_proj(new[f], sign['_world'])) for f in frs): continue
            bad = [f for f in frs if hand_cuts(new[f], states[f])]
            if best is None or len(bad) < len(best[1]): best = ((s, dx, dy), bad, new)
            if not bad: break
        if best and len(best[1]) < len(bad0):
            s, bad, new = best
            for f in frs: cams[f] = new[f]
            log.append(dict(shot=sid, preset=cams[frs[0]].get('preset'), frames=[frs[0], frs[-1]], lens_scale=s[0], pan=s[1], tilt=s[2], cut_frames_before=len(bad0), cut_frames_after=len(bad),
                            note=f'hand cut at frame edge in {len(bad0)} frames -> whole-shot reframe: focal length x{s[0]:.3f}, pan {s[1]:+.2f}, tilt {s[2]:+.2f} (camera position unchanged)'
                                 + (f'; UNRESOLVED in {len(bad)} frames' if bad else '')))
        else:
            log.append(dict(shot=sid, preset=cams[frs[0]].get('preset'), frames=[frs[0], frs[-1]], lens_scale=1.0, pan=0.0, tilt=0.0, cut_frames_before=len(bad0), cut_frames_after=len(bad0),
                            note=f'UNRESOLVED: hand cut at frame edge in {len(bad0)} frames; no whole-shot focal length within limits keeps head/readability/sign'))
    return cams, log
HOLD_FRAMES = 8                # a cut lasting this many consecutive frames (0.27 s at 30 fps) is a HELD cut and fails camera QC;
                               # shorter runs are a hand passing across the edge mid-gesture: reported for owner review, not failed
def runs(aud):
    """contiguous runs of cut frames per shot: [dict(shot, frames=[f0, f1], n, edges)]."""
    out = []
    for f, sid, pre, cut in aud:
        if out and out[-1]['shot'] == sid and f == out[-1]['frames'][1] + 1: out[-1]['frames'][1] = f; out[-1]['n'] += 1; out[-1]['edges'] |= {e for _, e in cut}
        else: out.append(dict(shot=sid, preset=pre, frames=[f, f], n=1, edges={e for _, e in cut}))
    for r in out: r['edges'] = sorted(r['edges'])
    return out
def summary(cams, states):
    rs = runs(audit(cams, states)); held = [r for r in rs if r['n'] >= HOLD_FRAMES]
    return dict(cut_frames=sum(r['n'] for r in rs), held_runs=held, transit_runs=[r for r in rs if r['n'] < HOLD_FRAMES], hold_frames=HOLD_FRAMES, PASS=not held)

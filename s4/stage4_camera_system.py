# MC_01 Stage 4 — Module E: automated camera system (pure math, deterministic, no randomness).
# Presets are defined in the CHARACTER frame (azimuth relative to his facing, + = toward his left), sized by the vertical span of
# world-space they must show in a 9:16 frame (sensor fit VERTICAL). Hard cuts only (constant keys at shot boundaries).
# solve(shots, states, props, fps) -> per-frame [{'loc':(x,y,z), 'target':(x,y,z), 'lens':mm, 'shot':id, 'preset':name, 'span':m}]
# states[f] = {'hips':(x,y,z), 'head':(x,y,z), 'heading':rad}   (heading 0 = facing -Y; forward = (sin h, -cos h))
import math
SENSOR_H = 36.0                       # mm, vertical sensor fit
FACE_H = 0.235                        # m, chin->brow-top of MC_01 (for the mobile-readability estimate)
PRESETS = {   # span: vertical metres visible; z: frame-centre height ('head' = relative to head bone); az: deg; lens: mm
    'full_body_wide':      dict(span=2.45, z=0.98, az=22, lens=35, el=4),
    'medium_full':         dict(span=1.55, z=1.12, az=18, lens=40, el=3),
    'waist_up':            dict(span=0.85, z=('head', -0.05), az=16, lens=50, el=2),
    'medium_close_up':     dict(span=0.58, z=('head', 0.02), az=12, lens=70, el=1),
    'facial_close_up':     dict(span=0.42, z=('head', 0.10), az=8, lens=85, el=0),
    'three_quarter':       dict(span=0.85, z=('head', -0.05), az=40, lens=50, el=2),
    'side_profile':        dict(span=0.85, z=('head', -0.05), az=88, lens=50, el=1),
    'slow_push_in':        dict(span=0.85, z=('head', -0.05), az=14, lens=50, el=2, to=dict(span=0.58, z=('head', 0.02)), move='push'),
    'quick_reaction_zoom': dict(span=0.58, z=('head', 0.02), az=6, lens=70, el=1, to=dict(span=0.42, z=('head', 0.10)), move='zoom', dur=0.25),
    'static_deadpan_hold': dict(span=0.46, z=('head', 0.09), az=0, lens=85, el=0, move='static'),
    'lateral_tracking':    dict(span=1.55, z=1.12, az=80, lens=40, el=2, move='lateral'),
    'reveal':              dict(span=1.45, z=('head', 0.0), az=200, lens=40, el=6, move='reveal', dur=1.2),
}
def ease(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def ease_out(u): u = max(0.0, min(1.0, u)); return 1 - (1 - u) ** 3
def fwd(h): return (math.sin(h), -math.cos(h))
def rot(v, a): c, s = math.cos(a), math.sin(a); return (c * v[0] - s * v[1], s * v[0] + c * v[1])
def lerp(a, b, u): return tuple(x + (y - x) * u for x, y in zip(a, b))
def zc(spec, st): return st['head'][2] + spec[1] if isinstance(spec, tuple) else spec
def place(st, heading, az, span, z, lens, el, target_xy=None):
    fov = 2 * math.atan(SENSOR_H / 2 / lens); d = (span / 2) / math.tan(fov / 2)
    dx, dy = rot(fwd(heading), math.radians(az)); tx, ty = target_xy or st['hips'][:2]
    e = math.radians(el); tgt = (tx, ty, z)
    loc = (tx + dx * d * math.cos(e), ty + dy * d * math.cos(e), z + d * math.sin(e))
    return dict(loc=loc, target=tgt, lens=lens, span=span, dist=d)
def smooth(states, f0, f1, f, key, r=12):
    a, b = max(f0, f - r), min(f1, f + r); n = b - a + 1
    return tuple(sum(states[k][key][i] for k in range(a, b + 1)) / n for i in range(3))
def solve(shots, states, props, fps):
    out = [None] * len(states); sign = next((p for p in props if p.get('type') == 'sign'), None)
    for s in shots:
        P = PRESETS[s['preset']]; f0 = int(round(s['start'] * fps)); f1 = min(len(states) - 1, int(round(s['end'] * fps)) - 1)
        mv = P.get('move'); h0 = states[f0]['heading']
        for f in range(f0, f1 + 1):
            st = states[f]; u = (f - f0) / max(1, f1 - f0)
            if mv in ('static', 'reveal', 'lateral', 'push', 'zoom'): st_ref = states[f0]
            else: st_ref = st
            span, z = P['span'], zc(P['z'], st)
            if mv == 'static':                       # locked at shot start; never follows
                c = place(states[f0], h0, P['az'], span, zc(P['z'], states[f0]), P['lens'], P['el'])
            elif mv in ('push', 'zoom'):
                k = ease(u) if mv == 'push' else ease_out((f - f0) / (P['dur'] * fps))
                span = P['span'] + (P['to']['span'] - P['span']) * k; z = zc(P['z'], states[f0]) + (zc(P['to']['z'], states[f0]) - zc(P['z'], states[f0])) * k
                c = place(states[f0], h0, P['az'], span, z, P['lens'], P['el'])   # dolly in, framing locked to shot-start pose
            elif mv == 'lateral':                    # camera side-on to the shot-start heading, slides with the (smoothed) hips
                hp = smooth(states, f0, f1, f, 'hips'); c = place(dict(st, hips=hp), h0, P['az'], span, P['z'], P['lens'], P['el'])
            elif mv == 'reveal':                     # behind-shoulder; target and span widen from the head to include the prop
                k = ease((f - f0) / (P['dur'] * fps)); hd = states[f0]['head']
                if sign:
                    sx, sy, sz = sign['_world']; tx, ty = lerp(hd[:2], (hd[0] + 0.45 * (sx - hd[0]), hd[1] + 0.45 * (sy - hd[1])), k)
                    span = P['span'] + (2.4 - P['span']) * k; z = zc(P['z'], states[f0]) + ((sz + hd[2]) / 2 - 0.05 - zc(P['z'], states[f0])) * k
                    az = sign['azimuth_deg'] + 180                         # camera on the prop->character line, behind him
                    c = place(states[f0], h0, az - 12, span, z, P['lens'], P['el'], target_xy=(tx, ty))
                else: c = place(states[f0], h0, P['az'], span, z, P['lens'], P['el'])
            else:                                    # framed presets follow the character with smoothing
                hp = smooth(states, f0, f1, f, 'hips', r=8); c = place(dict(st, hips=hp), h0, s.get('az', P['az']), span, z, P['lens'], P['el'])   # azimuth locked to the shot-start heading
            c.update(shot=s['id'], preset=s['preset'], face_px=round(FACE_H / c['span'] * 960))
            out[f] = c
    for f in range(len(out)):
        if out[f] is None: out[f] = out[f - 1]
    return out
def readability(cams):
    """mobile readability per shot: face height in px on a 960-px-tall frame (>=150 subtle reads, <30 unreadable)."""
    r = {}
    for c in cams: r.setdefault(c['shot'], []).append(c['face_px'])
    return {k: dict(min=min(v), max=max(v)) for k, v in r.items()}

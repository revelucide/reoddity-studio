# MC_01 Stage 4.1 — Module E (v4.1: settled-pose composition, establishing pan, per-shot overrides, readability resolver)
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
    'establishing_pan':    dict(span=2.45, z=0.98, az=25, lens=35, el=4, move='establish', dist=6.5, cam_z=1.55),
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
def settled_ref(states, f0, f1, eps=0.004):
    """static-type shots that open while the character is still moving are composed on his settled pose (first still frame)."""
    for f in range(f0, f1 + 1):
        if f > 0 and math.dist(states[f]['hips'][:2], states[f - 1]['hips'][:2]) < eps: return f
    return f0
def solve(shots, states, props, fps):
    out = [None] * len(states); sign = next((p for p in props if p.get('type') == 'sign'), None)
    for s in shots:
        P = dict(PRESETS[s['preset']]); f0 = int(round(s['start'] * fps)); f1 = min(len(states) - 1, int(round(s['end'] * fps)) - 1)
        if 'span' in s:                                                   # readability override: scale the preset's framing (push/zoom keep their ratio)
            k = s['span'] / P['span']; P['span'] = s['span']
            if 'to' in P: P['to'] = dict(P['to'], span=P['to']['span'] * k)
        az0 = s.get('az', P['az']); mv = P.get('move')
        ref = settled_ref(states, f0, f1) if mv in ('static', 'reveal', 'push', 'zoom') else f0; h0 = states[ref]['heading']; R0 = states[ref]
        if mv == 'establish':                                             # fixed camera position that sees the whole move; pans + zooms with him
            xs = [states[f]['hips'] for f in range(f0, f1 + 1)]; cx, cy = sum(p[0] for p in xs) / len(xs), sum(p[1] for p in xs) / len(xs)
            hs = [states[f]['heading'] for f in range(f0, f1 + 1)]; hm = math.atan2(sum(math.sin(h) for h in hs), sum(math.cos(h) for h in hs))
            dx, dy = rot(fwd(hm), math.radians(az0)); camp = (cx + dx * P['dist'], cy + dy * P['dist'], P['cam_z'])
        for f in range(f0, f1 + 1):
            st = states[f]; u = (f - f0) / max(1, f1 - f0)
            span, z = P['span'], zc(P['z'], st)
            if mv == 'static':                       # locked; never follows
                c = place(R0, h0, az0, span, zc(P['z'], R0), P['lens'], P['el'])
            elif mv in ('push', 'zoom'):
                k = ease(u) if mv == 'push' else ease_out((f - f0) / (P['dur'] * fps))
                span = P['span'] + (P['to']['span'] - P['span']) * k; z = zc(P['z'], R0) + (zc(P['to']['z'], R0) - zc(P['z'], R0)) * k
                c = place(R0, h0, az0, span, z, P['lens'], P['el'])         # dolly in, framing locked to the settled pose
            elif mv == 'lateral':                    # camera at a fixed azimuth to the shot-start heading, slides with the (smoothed) hips
                hp = smooth(states, f0, f1, f, 'hips'); c = place(dict(st, hips=hp), h0, az0, span, P['z'], P['lens'], P['el'])
            elif mv == 'establish':
                hp = smooth(states, f0, f1, f, 'hips', r=10); tgt = (hp[0], hp[1], P['z']); d = math.dist(camp, tgt)
                lens = max(16.0, min(70.0, CAM_LENS(span, d))); c = dict(loc=camp, target=tgt, lens=lens, span=span, dist=d)
            elif mv == 'reveal':                     # behind-shoulder; target and span widen from the head to include the prop
                k = ease((f - f0) / (P['dur'] * fps)); hd = R0['head']
                if sign:
                    sx, sy, sz = sign['_world']; tx, ty = lerp(hd[:2], (hd[0] + 0.45 * (sx - hd[0]), hd[1] + 0.45 * (sy - hd[1])), k)
                    span = P['span'] + (2.4 - P['span']) * k; z = zc(P['z'], R0) + ((sz + hd[2]) / 2 - 0.05 - zc(P['z'], R0)) * k
                    az = sign['azimuth_deg'] + 180                         # camera on the prop->character line, behind him
                    c = place(R0, h0, az - 12, span, z, P['lens'], P['el'], target_xy=(tx, ty))
                else: c = place(R0, h0, az0, span, z, P['lens'], P['el'])
            else:                                    # framed presets follow the character with smoothing, azimuth locked to shot-start heading
                hp = smooth(states, f0, f1, f, 'hips', r=8); c = place(dict(st, hips=hp), h0, az0, span, z, P['lens'], P['el'])
            c.update(shot=s['id'], preset=s['preset'], face_px=round(FACE_H / c['span'] * 960), facing_deg=round(facing(st, c['loc']), 1))
            out[f] = c
    for f in range(len(out)):
        if out[f] is None: out[f] = out[f - 1]
    return out
def CAM_LENS(span, dist): return (SENSOR_H / 2) / ((span / 2) / dist)
def facing(st, cam_loc):
    """angle (deg) between where the head points and the direction from the head to the camera (0 = looking into the lens)."""
    hf = st.get('head_fwd')
    if not hf: return 0.0
    vx, vy = cam_loc[0] - st['head'][0], cam_loc[1] - st['head'][1]
    a = math.atan2(hf[0] * vy - hf[1] * vx, hf[0] * vx + hf[1] * vy); return abs(math.degrees(a))
def project(c, p):
    """normalised image coords of world point p: |x| <= 9/16 and |y| <= 1 is inside the 9:16 frame."""
    fx, fy, fz = (c['target'][i] - c['loc'][i] for i in range(3)); n = math.sqrt(fx * fx + fy * fy + fz * fz); fx, fy, fz = fx / n, fy / n, fz / n
    rx, ry = fy, -fx; rn = math.hypot(rx, ry); rx, ry = rx / rn, ry / rn; ux, uy, uz = ry * fz, -rx * fz, rx * fy - ry * fx
    vx, vy, vz = (p[i] - c['loc'][i] for i in range(3)); z = vx * fx + vy * fy + vz * fz; k = c['lens'] / (SENSOR_H / 2)
    return (vx * rx + vy * ry) / z * k, (vx * ux + vy * uy + vz * uz) / z * k
def hands_in(cams, states, f0, f1, margin=0.04):
    """frames (in range) where both hands are inside the frame with a small margin."""
    n = 0
    for f in range(f0, f1 + 1):
        ok = all(abs(x) <= 9 / 16 - margin and abs(y) <= 1 - margin for x, y in (project(cams[f], h) for h in states[f].get('hands', [])))
        n += ok
    return n
def readable_seconds(cams, f0, f1, RD, fps):
    n = sum(1 for f in range(f0, f1 + 1) if cams[f]['face_px'] >= RD['face_px_min'] and cams[f]['facing_deg'] <= RD['facing_max_deg'] and cams[f].get('head_in', True))
    return n / fps
def resolve(shots, states, props, fps, face_segs, RD, min_shot, gesture_windows):
    """Module E readability pass (camera framing only). For every non-neutral expression, guarantee >= RD['min_readable_s'] of readable
    face. Fixes tried in order, first that passes wins: tighter framing (never tighter than an active gesture allows) -> cut to a medium
    3/4 at the expression -> rotate the shot toward his face. Returns new shots + a report."""
    shots = [dict(s) for s in shots]; report = []
    def win(sg): t0 = sg['t'] + sg['onset_s']; return int(round(t0 * fps)), min(len(states) - 1, int(round((t0 + sg['hold']) * fps)))
    def gesture_active(f0, f1): return any(a <= f1 / fps and f0 / fps <= b for a, b in gesture_windows)
    def head_az(f, s, off=25):                                          # azimuth (rel. to shot heading) that puts the camera `off` deg from his face
        hf = states[f]['head_fwd']; h0 = states[int(round(s['start'] * fps))]['heading']
        phi = math.atan2(hf[0], -hf[1]); return round((math.degrees(phi - h0) + off + 180) % 360 - 180, 1)
    for sg in face_segs:
        if sg['expr'] == 'EXP_01_NEUTRAL': continue
        if sg['hold'] < RD['transitional_hold_s'] and not sg.get('anchor'):     # brief bridging expression: reported, not enforced
            f0, f1 = win(sg); report.append(dict(expr=sg['expr'], t=sg['t'], readable_s=round(readable_seconds(solve(shots, states, props, fps), f0, f1, RD, fps), 2), fix=None, class_='transitional (best effort)')); continue
        f0, f1 = win(sg); cams = solve(shots, states, props, fps); base_cams = cams; have = readable_seconds(cams, f0, f1, RD, fps)
        need = min(RD['min_readable_s'], (f1 - f0 + 1) / fps * RD['min_readable_frac'])
        if have >= need: report.append(dict(expr=sg['expr'], t=sg['t'], readable_s=round(have, 2), fix=None)); continue
        k = max(j for j, s in enumerate(shots) if s['start'] * fps <= f0 + 1); s = shots[k]
        span_cap = RD['face_px_min'] and (FACE_H * 960 / RD['face_px_min']) * 0.97        # widest span that is still readable
        floor = 1.42 if gesture_active(f0, f1) else 0.85                                  # keep both hands in frame while gesturing
        cands = []
        if PRESETS[s['preset']]['span'] > span_cap and floor <= span_cap: cands.append(('tighten', [dict(s, span=round(max(floor, span_cap), 3))]))
        tc = round(max(f0 / fps - 0.1, s['start'] + min_shot), 3); sp = round(max(floor, span_cap), 3); fr = min(f1, f0 + 6)
        for off in (25, -25, 40, -40, 55, -55):                       # 3/4 angles first; steeper angles shrink arm spread across the 9:16 width
            if tc + min_shot <= s['end'] and tc <= f1 / fps - need:
                cands.append((f'cut@{off}', [dict(s, end=tc), dict(s, start=tc, preset='medium_full', span=sp, az=head_az(fr, dict(s, start=tc), off), why=f'readability cut for {sg["expr"]}')]))
            cands.append((f'rotate@{off}', [dict(s, az=head_az(fr, s, off), span=round(min(PRESETS[s['preset']]['span'], sp), 3))]))
        best = None
        for name, rep in cands:
            trial = shots[:k] + rep + shots[k + 1:]
            for i, x in enumerate(trial): x['id'] = f'S{i:02d}'
            tc_ = solve(trial, states, props, fps); got = readable_seconds(tc_, f0, f1, RD, fps)
            a_, b_ = int(round(s['start'] * fps)), min(len(states) - 1, int(round(s['end'] * fps)) - 1)
            if hands_in(tc_, states, a_, b_) < hands_in(base_cams, states, a_, b_): continue     # never crop hands that the original framing kept
            if got >= need: best = (name, trial, got); break
        if best: shots = best[1]; report.append(dict(expr=sg['expr'], t=sg['t'], readable_s=round(best[2], 2), was_s=round(have, 2), fix=best[0], shot=s['id']))
        else: report.append(dict(expr=sg['expr'], t=sg['t'], readable_s=round(have, 2), fix='UNRESOLVED'))
    for i, x in enumerate(shots): x['id'] = f'S{i:02d}'
    return shots, report
def readability(cams):
    """mobile readability per shot: face height in px on a 960-px-tall frame (>=150 subtle reads, <30 unreadable)."""
    r = {}
    for c in cams: r.setdefault(c['shot'], []).append(c['face_px'])
    return {k: dict(min=min(v), max=max(v)) for k, v in r.items()}

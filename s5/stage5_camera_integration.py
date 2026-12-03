# MC_01 Stage 5 — Module F: camera integration. Extends the approved Stage 4.1 camera system WITHOUT editing it:
#  * adds environment presets (establishing wide from a set viewpoint, viewpoint follow-pan) next to the 4.1 presets
#  * wraps 4.1 solve() so every camera is kept inside the set (camera space), out of furniture, with a clear line of sight to the
#    face (and to the story object in reveals); a blocked camera slides toward its target with focal-length compensation (same framing),
#    then tries other angles; anything still blocked is reported
#  * the 4.1 readability resolver runs on the constrained cameras (its solve() is swapped for the wrapper at runtime)
#  * reports story-object (sign) readability, 180-degree side changes and occlusions
import math, sys, os, json
W = '/home/claude/work'; sys.path[:0] = [f'{W}/s41', os.path.dirname(os.path.abspath(__file__))]
import stage4_camera_system as CAM
import stage5_path_generator as G
ENV_PRESETS = {'env_establishing': dict(span=None, kind='static_view'), 'env_follow': dict(span=2.5, kind='pan_follow', z=1.0), 'env_reveal': dict(span=None, kind='ots_reveal')}
_solve41 = CAM.solve
ENV = None; VIEWPOINTS = {}
def set_environment(env, viewpoints): global ENV, VIEWPOINTS; ENV = env; VIEWPOINTS = viewpoints
# ------------------------------------------------------------------ environment geometry tests
def in_camera_space(p, margin=0.25):
    """the camera (and a margin around it) is inside the set: room interior, exterior zones, or the door bridges between them."""
    regions = ENV['camera_space'] + [w for w in ENV['walkable'] if w not in ENV['camera_space']]
    pts = [p[:2]] + [(p[0] + dx, p[1] + dy) for dx, dy in ((margin, 0), (-margin, 0), (0, margin), (0, -margin))]
    return all(any(G.inside_poly(q, r) for r in regions) for q in pts)
def solid_at(p, pad=0.0):
    """the point is inside furniture/props (footprint x height) or inside a wall."""
    for pr in ENV['props']:
        fp = pr.get('footprint_world')
        if fp and pr['mounted'] == 'floor' and p[2] <= pr['height'] + pad and G.poly_dist(p[:2], fp) <= pad: return pr['id']
    for ob in ENV['obstacles']:
        if ob['id'].startswith('wall') and G.inside_poly(p[:2], ob['poly']) and p[2] <= ENV['room']['height']: return ob['id']
    return None
def blocked_between(a, b, skip=0.25, ignore=()):
    """first solid along the segment a->b (sampled every 5 cm, ignoring the last `skip` m near the target)."""
    L = math.dist(a, b); n = max(2, int(L / 0.05))
    for i in range(1, n):
        u = i / n
        if L * (1 - u) < skip: break
        p = tuple(a[k] + (b[k] - a[k]) * u for k in range(3)); s = solid_at(p)
        if s and s not in ignore: return s
    return None
def valid(c, look_targets, ignore=()):
    if not in_camera_space(c['loc']) or not (0.3 <= c['loc'][2] <= ENV['room']['height'] - 0.15): return 'outside the set'
    s = solid_at(c['loc'], 0.15)
    if s: return f'inside {s}'
    for t in look_targets:
        s = blocked_between(c['loc'], t, ignore=ignore)
        if s: return f'view blocked by {s}'
    return None
def constrain(c, look_targets, ignore=()):
    """slide the camera toward its target (focal length scaled to keep the framing) until valid."""
    why = valid(c, look_targets, ignore)
    if not why: return c, None
    tgt = c['target']; d0 = math.dist(c['loc'], tgt)
    for k in range(1, 40):
        f = 1 - k * 0.025; loc = tuple(tgt[i] + (c['loc'][i] - tgt[i]) * f for i in range(3)); d = d0 * f
        if d < 0.7: break
        c2 = dict(c, loc=loc, lens=c['lens'] * f, dist=d)
        if not valid(c2, look_targets, ignore): return c2, f'{why} -> moved in {d0 - d:.2f} m (lens {c["lens"]:.0f}->{c2["lens"]:.0f} mm)'
    return c, f'UNRESOLVED: {why}'
# ------------------------------------------------------------------ environment presets
def env_shot(s, states, fps):
    f0 = int(round(s['start'] * fps)); f1 = min(len(states) - 1, int(round(s['end'] * fps)) - 1)
    vp = VIEWPOINTS.get(s.get('viewpoint')); out = []
    if s['preset'] == 'env_reveal':                                       # over-the-shoulder: his head in the near corner, the whole object readable
        P = s['_prop']; ref = CAM.settled_ref(states, f0, f1); H = states[ref]['head']; Sx, Sy, Sz = P['_world']; hw, hh = P['size'][0] / 2, P['size'][1] / 2
        ux, uy = H[0] - Sx, H[1] - Sy; n = math.hypot(ux, uy); ux, uy = ux / n, uy / n; px, py = -uy, ux
        side = s.get('ots_side', 1); C = (H[0] + ux * 1.25 + px * 0.62 * side, H[1] + uy * 1.25 + py * 0.62 * side, H[2] + 0.12)
        corners = [(Sx + px * hw * k, Sy + py * hw * k, Sz + hh * m) for k in (-1, 1) for m in (-1, 1)]
        def fit(tgt, pts):
            fwd = [tgt[i] - C[i] for i in range(3)]; nn = math.sqrt(sum(x * x for x in fwd)); fwd = [x / nn for x in fwd]
            rx, ry = fwd[1], -fwd[0]; rn = math.hypot(rx, ry); rx, ry = rx / rn, ry / rn; ux_, uy_, uz_ = ry * fwd[2], -rx * fwd[2], rx * fwd[1] - ry * fwd[0]
            nh = nv = 0.0
            for p in pts:
                v = [p[i] - C[i] for i in range(3)]; z = sum(v[i] * fwd[i] for i in range(3)); nh = max(nh, abs((v[0] * rx + v[1] * ry) / z)); nv = max(nv, abs((v[0] * ux_ + v[1] * uy_ + v[2] * uz_) / z))
            return max(14.0, min(60.0, min((CAM.SENSOR_H / 2) * (9 / 16) / (nh * 1.08), (CAM.SENSOR_H / 2) / (nv * 1.08))))
        t_a = tuple(H[i] + (P['_world'][i] - H[i]) * 0.30 for i in range(3)); t_b = tuple(H[i] + (P['_world'][i] - H[i]) * 0.62 for i in range(3))
        la = fit(t_a, [H, (H[0], H[1], H[2] - 0.35)] + corners[:2] * 0); lb = fit(t_b, corners + [H])
        for f in range(f0, f1 + 1):
            k = CAM.ease((f - f0) / (1.2 * fps)); tg = tuple(t_a[i] + (t_b[i] - t_a[i]) * k for i in range(3)); ln = la + (lb - la) * k
            out.append(dict(loc=C, target=tg, lens=ln, span=2 * math.dist(C, H) * (CAM.SENSOR_H / 2) / ln, dist=math.dist(C, tg)))
    elif s['preset'] == 'env_establishing':
        pts = [states[f]['hips'] for f in range(f0, f1 + 1)] + [tuple(x) for x in s.get('include', [])]
        cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts); tgt = (cx, cy, s.get('target_z', 1.1))
        fwd = [tgt[i] - vp[i] for i in range(3)]; n = math.sqrt(sum(x * x for x in fwd)); fwd = [x / n for x in fwd]
        rx, ry = fwd[1], -fwd[0]; rn = math.hypot(rx, ry); rx, ry = rx / rn, ry / rn
        need = 0.0
        for p in pts + [(p[0], p[1], 1.9) for p in pts]:
            v = [p[i] - vp[i] for i in range(3)]; z = sum(v[i] * fwd[i] for i in range(3)); need = max(need, abs((v[0] * rx + v[1] * ry) / z))
        lens = max(12.0, min(35.0, (CAM.SENSOR_H / 2) * (9 / 16) / (need * 1.15)))
        for f in range(f0, f1 + 1): out.append(dict(loc=tuple(vp), target=tgt, lens=lens, span=2 * math.dist(vp, tgt) * (CAM.SENSOR_H / 2) / lens, dist=math.dist(vp, tgt)))
    else:                                                                # pan-follow from a fixed viewpoint, focal length keeps the body span
        sm = lambda f: CAM.smooth(states, f0, f1, f, 'hips', r=10)
        for f in range(f0, f1 + 1):
            hp = sm(f); tgt = (hp[0], hp[1], ENV_PRESETS['env_follow']['z']); d = math.dist(vp, tgt)
            lens = max(16.0, min(70.0, CAM.CAM_LENS(s.get('span', 2.5), d)))
            out.append(dict(loc=tuple(vp), target=tgt, lens=lens, span=2 * d * (CAM.SENSOR_H / 2) / lens, dist=d))
    return f0, out
LOG = []
def solve5(shots, states, props, fps):
    """4.1 solve for 4.1 presets, Stage 5 presets here; then environment constraints on every frame."""
    stand_in = [dict(s, preset=('full_body_wide' if s['preset'] in ENV_PRESETS else s['preset'])) for s in shots]
    cams = _solve41(stand_in, states, props, fps)
    sign = next((p for p in props if p.get('type') == 'sign'), None)
    for s in shots:
        if s['preset'] in ENV_PRESETS:
            if s['preset'] == 'env_reveal':                            # 180-degree rule: from the reveal on, the axis is his eye line to the object;
                f0 = int(round(s['start'] * fps)); st0 = states[f0]; h = st0['hips']                # shoulder chosen on the previous shot's side of it
                ax, ay = sign['_world'][0] - h[0], sign['_world'][1] - h[1]
                f1_ = min(len(cams) - 1, int(round(s['end'] * fps)))      # the reveal establishes the eye line: match the shot that follows it
                prev = cams[f1_] if f1_ < len(cams) - 1 and cams[f1_]['shot'] != s['id'] else (cams[f0 - 1] if f0 else None)
                pick = None
                for side in (1, -1):
                    _, cs_ = env_shot(dict(s, _prop=sign, ots_side=side), states, fps); c0 = cs_[0]
                    same = prev is None or math.copysign(1, ax * (c0['loc'][1] - h[1]) - ay * (c0['loc'][0] - h[0])) == math.copysign(1, ax * (prev['loc'][1] - h[1]) - ay * (prev['loc'][0] - h[0]))
                    if same and pick is None: pick = side
                s['ots_side'] = pick or 1
            f0, cs = env_shot(dict(s, _prop=sign) if s['preset'] == 'env_reveal' else s, states, fps)
            for k, c in enumerate(cs):
                c.update(shot=s['id'], preset=s['preset'], face_px=round(CAM.FACE_H / c['span'] * 960), facing_deg=round(CAM.facing(states[f0 + k], c['loc']), 1)); cams[f0 + k] = c
    # environment constraint per SHOT (not per frame): the most pulled-in dolly factor any frame needs is applied to the whole shot,
    # so a correction never makes the camera pop inside a shot (Gate F fix: per-frame correction jittered 0.47 m / 11 mm).
    LOG.clear(); by_shot = {}
    for f, c in enumerate(cams): by_shot.setdefault(c['shot'], []).append(f)
    for sid, frs in by_shot.items():
        need = 1.0; why0 = None; unresolved = None
        for f in frs:
            c = cams[f]; tg = [states[f]['head']] + ([tuple(sign['_world'])] if (sign and c['preset'] in ('reveal', 'env_reveal')) else [])
            why = valid(c, tg)
            if not why: continue
            why0 = why0 or why; tgt = c['target']; ok = False
            for k in range(1, 40):
                fac = 1 - k * 0.025
                if math.dist(c['loc'], tgt) * fac < 0.7: break
                if fac >= need: continue
                c2 = dict(c, loc=tuple(tgt[i] + (c['loc'][i] - tgt[i]) * fac for i in range(3)), lens=c['lens'] * fac)
                if not valid(c2, tg): ok = True; break
            if ok: need = min(need, fac)
            else:
                # the frames already at `need` may be fine; test it before declaring failure
                c2 = dict(c, loc=tuple(tgt[i] + (c['loc'][i] - tgt[i]) * need for i in range(3)), lens=c['lens'] * need)
                if valid(c2, tg): unresolved = f'UNRESOLVED at frame {f}: {why}'
        if need < 1.0:
            for f in frs:
                c = cams[f]; tgt = c['target']
                c2 = dict(c, loc=tuple(tgt[i] + (c['loc'][i] - tgt[i]) * need for i in range(3)), lens=c['lens'] * need, dist=c.get('dist', 0) * need)
                cams[f] = dict(c2, face_px=round(CAM.FACE_H / c2['span'] * 960), facing_deg=round(CAM.facing(states[f], c2['loc']), 1))
            LOG.append(dict(shot=sid, frames=[frs[0], frs[-1]], note=f'{why0} -> whole shot dollied in to {need:.3f} of its distance (focal length scaled, framing kept)'))
        if unresolved: LOG.append(dict(shot=sid, note=unresolved))
    return cams
def install():
    CAM.solve = solve5                                                   # 4.1 resolver now evaluates constrained cameras
    CAM.PRESETS.setdefault('env_establishing', dict(span=4.0, z=1.1, az=0, lens=18, el=6))   # runtime registration only (4.1 file unchanged)
    CAM.PRESETS.setdefault('env_follow', dict(span=2.5, z=1.0, az=0, lens=35, el=4))
    CAM.PRESETS.setdefault('env_reveal', dict(span=2.2, z=1.4, az=180, lens=24, el=4))
# ------------------------------------------------------------------ shot plan from the 4.1 plan + environment
def plan_shots(P41, blocking, story_cfg, fps, duration):
    """keep the 4.1 story-driven shot list (beats, pattern cuts, reaction zoom, deadpan hold, push-in) and substitute environment
    presets where the scene, not the face, is the subject."""
    shots = [dict(s) for s in P41['camera']['shots']]; beats = {b['beat_id']: b for b in P41['beats']}
    lt = blocking['legs_timing']; walk2 = next((s for s in blocking['segments'] if s[0] == 'Start' and s[1] > lt[0]['stopped_at']), None)
    vps = story_cfg['viewpoints']
    for s in shots:
        b = beats.get(s['beat'], {})
        if b.get('story_role') == 'setup': s.update(preset='env_establishing', viewpoint=story_cfg.get('establishing_viewpoint', next(iter(vps))), why='establishing: the gym, entrance in view', include=[story_cfg['door_point']])
        elif s['preset'] == 'reveal' and story_cfg.get('stimulus_prop'):
            s.update(preset='env_reveal', why=s.get('why', '') + ' / over-the-shoulder reveal of the story object')
        elif b.get('character_intention') == 'move' and s['preset'] in ('full_body_wide', 'wide_tracking', 'establishing_pan'):
            s.update(preset='lateral_tracking' if s['beat'] != P41['beats'][1]['beat_id'] else 'env_follow', viewpoint=story_cfg.get('follow_viewpoint'), why=s.get('why', '') + ' / walk-in')
    shots = [s for s in shots if s['end'] - s['start'] > 1e-6]
    if walk2:                                                            # exit walk: cut to a wide that sees him reach the door
        tcut = round(walk2[1] + 0.4, 3); k = max(j for j, s in enumerate(shots) if s['start'] <= tcut)
        shots = shots[:k + 1]; shots[-1]['end'] = tcut
        shots.append(dict(preset='env_follow', viewpoint=story_cfg.get('exit_viewpoint'), start=tcut, end=duration, beat=shots[-1]['beat'], why='exit: walks out through the door', span=2.6))
    shots[-1]['end'] = duration
    for i, s in enumerate(shots): s['id'] = f'S{i:02d}'; s['end'] = shots[i + 1]['start'] if i + 1 < len(shots) else duration
    return shots
# ------------------------------------------------------------------ reports
def sign_readability(cams, states, sign, shots, fps):
    """cap height of the sign lettering in pixels (960-px frame) and visibility, per shot that shows it."""
    out = {}
    if not sign: return out
    cx, cy, cz = sign['_world']; ch = sign.get('cap_height_m', 0.2)
    for s in shots:
        f0 = int(round(s['start'] * fps)); f1 = min(len(cams) - 1, int(round(s['end'] * fps)) - 1); best = None
        for f in range(f0, f1 + 1, 3):
            c = cams[f]; x0, y0 = CAM.project(c, (cx, cy, cz - ch / 2)); x1, y1 = CAM.project(c, (cx, cy, cz + ch / 2))
            vis = abs(x0) <= 9 / 16 and abs(y0) <= 1 and abs(y1) <= 1 and not blocked_between(c['loc'], (cx, cy, cz), skip=0.3, ignore=(sign.get('id'),))
            px = abs(y1 - y0) / 2 * 960
            if vis and (best is None or px > best): best = px
        if best: out[s['id']] = dict(preset=s['preset'], cap_height_px=round(best, 1), readable=best >= 22)
    return out
def side_changes(cams, states, shots, fps, stim, stim_window=None):
    """180-degree check across cuts. Axis = his eye line to the story object while that object is the subject (stim_window), otherwise
    his facing / walking direction. The cut INTO the window establishes the eye line (reported as info, not a violation).
    On-axis shots (within 15 deg) are neutral and may bridge sides."""
    rep = []
    for a, b in zip(shots, shots[1:]):
        f = int(round(b['start'] * fps)); st = states[f]; h = st['hips']; t = b['start']
        inside = stim and stim_window and stim_window[0] + 1e-3 < t <= stim_window[1]; establishing = stim and stim_window and abs(t - stim_window[0]) <= 1e-3
        ax, ay = (stim[0] - h[0], stim[1] - h[1]) if inside else G.fwd(st['heading'])
        cr = lambda c: ax * (c['loc'][1] - h[1]) - ay * (c['loc'][0] - h[0])
        ca, cb = cams[f - 1], cams[f]
        on_axis = any(abs(cr(c)) / max(1e-6, math.hypot(ax, ay) * math.dist(c['loc'][:2], h[:2])) < 0.26 for c in (ca, cb))
        if establishing: rep.append(dict(cut=f'{a["id"]}->{b["id"]}', frame=f, axis='eye line established', note='info: new axis (he turns his attention to the object)', violation=False))
        elif math.copysign(1, cr(ca)) != math.copysign(1, cr(cb)) and not on_axis:
            rep.append(dict(cut=f'{a["id"]}->{b["id"]}', frame=f, axis='character->object' if inside else 'facing', note='camera crosses the axis', violation=True))
    return rep

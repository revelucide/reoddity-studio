# MC_01 Stage 6 — directed shot list (C1). An episode scene may carry `directed` = the storyboard's shots, body clips, faces and gaze.
# It replaces the auto-planned shots/placements/segments of that scene AFTER the Stage 4.1 planner and Stage 5 plan_shots, and BEFORE the
# readability resolver, so every existing gate still runs unchanged on the result: plan validation (Stage 4.1/5, incl. the approved Stage 2
# combination rules), the readability resolver, environment camera constraints, framing refine (limb cuts), pose, occlusion, face limits, QC.
# Nothing in a frozen package is edited; expressions from the asset library are merged into the in-memory Stage 3B table only.
#
# scene['directed'] = {
#   "shots": [{"id": "S01", "start": s, "end": s, "preset": <4.1 preset | env_establishing | env_follow | prop_insert>,
#              "az": deg (optional, 4.1 azimuth rel. to his facing, + = his left), "span": m (optional), "viewpoint": name (env presets),
#              "prop": id, "anchor": name, "from": [x,y,z], "framing_m": m   (prop_insert only)}],      # scene-local seconds, tiling [0, duration]
#   "body":  [{"preset": <Stage 2 id>, "t": s}],                                                    # approved Stage 2 presets only
#   "face":  [{"expr": <Stage 3B or library id>, "t": s | "peak_at": s, "hold": s (optional), "onset_s": s (optional)}],
#   "gaze":  [{"t": s, "yaw": deg, "pitch": deg, "dur": s}]                                         # within the locked gaze range
# }
import json, copy, math, os
ENGINE = os.path.dirname(os.path.abspath(__file__)); W = '/home/claude/work'
GAZE = dict(yaw=16.0, up=10.0, down=12.0)                                # locked limits (CLAUDE.md / Stage 3B)
JAW_SUSTAIN, JAW_ACCENT = 0.4, 0.5
LIB_EXPR = f'{W}/library/expressions/library_expressions.json'
BLINK_GAP = 0.45                 # s between forced blinks of different segments (the 4.1 compiler's own seeded-blink spacing)
class DirectedRejected(ValueError): pass

def library_expressions(path=LIB_EXPR):
    """approved library expressions (D-056); every one re-validated against the locked limits before use."""
    if not os.path.exists(path): return {}
    lib = json.load(open(path)); out = {}
    for k, v in lib.get('expressions', {}).items():
        if v.get('status') not in ('approved', 'approved-delegated'): continue
        out[k] = {kk: vv for kk, vv in v.items() if kk not in ('status', 'approved_by', 'date', 'evidence', 'version')}
    return out
def check_expression(name, e, morphs):
    errs = []
    for k, w in e.get('keys', {}).items():
        if k not in morphs: errs.append(f'{name}: unknown morph {k}')
        if not 0.0 <= w <= 1.0: errs.append(f'{name}: {k}={w} outside 0..1')
    if e.get('keys', {}).get('JAW_OPEN', 0) > JAW_SUSTAIN + 1e-9: errs.append(f'{name}: sustained jaw {e["keys"]["JAW_OPEN"]} > {JAW_SUSTAIN}')
    for d in ('LID_DROOP_L', 'LID_DROOP_R'):
        if e.get('keys', {}).get(d, 0) > 0.8 + 1e-9: errs.append(f'{name}: {d} > 0.8 (measured fold-free cap)')
    for g in e.get('gaze', []):
        if abs(g[1]) > GAZE['yaw'] or not -GAZE['down'] <= g[2] <= GAZE['up']: errs.append(f'{name}: gaze {g} outside the locked range')
    if any(w in json.dumps(e).lower() for w in ('viseme', 'phoneme', 'lipsync', 'lip_sync')): errs.append(f'{name}: lip-sync is out of scope')
    return errs
def install_expressions(extra, modules):
    """merge library expressions into each module's in-memory Stage 3B table (files untouched). Returns the merged names."""
    if not extra: return []
    for m in modules:
        X = getattr(m, 'X3', None)
        if X is None: continue
        morphs = {k for v in X['expressions'].values() for k in v.get('keys', {})}
        errs = [e for n, v in extra.items() for e in check_expression(n, v, morphs)]
        if errs: raise DirectedRejected('; '.join(errs))
        clash = [n for n in extra if n in X['expressions'] and X['expressions'][n] != extra[n]]
        if clash: raise DirectedRejected(f'library expression would shadow an approved Stage 3B expression: {clash}')
        X['expressions'].update(copy.deepcopy(extra))
    return sorted(extra)

def _path_points(scene, env):
    """[x, y, 1.0] for the scene's start mark, every via point and every leg stop (scene marks, then room marks)."""
    M = dict(env.get('marks', {}), **scene.get('marks', {})); pts = []
    def add(p):
        if isinstance(p, str): p = M.get(p)
        if p and [round(p[0], 3), round(p[1], 3), 1.0] not in pts: pts.append([round(p[0], 3), round(p[1], 3), 1.0])
    add((scene.get('start') or {}).get('mark'))
    for lg in scene.get('legs', []):
        for v in lg.get('via', []): add(v)
        add(lg.get('stop'))
    return pts
def _tile(shots, dur, sid):
    if not shots: raise DirectedRejected(f'{sid}: directed.shots is empty')
    if abs(shots[0]['start']) > 1e-6 or abs(shots[-1]['end'] - dur) > 1.0 / 30 + 1e-6: raise DirectedRejected(f'{sid}: directed shots must tile 0..{dur} (got {shots[0]["start"]}..{shots[-1]["end"]})')
    for a, b in zip(shots, shots[1:]):
        if abs(a['end'] - b['start']) > 1e-6: raise DirectedRejected(f'{sid}: gap/overlap between {a["id"]} and {b["id"]}')
    for s in shots:
        if s['end'] - s['start'] < 0.6 - 1e-6: raise DirectedRejected(f'{sid}: {s["id"]} shorter than the 0.6 s minimum shot')

def apply(P, scene, presets4, P2, X3, env):
    """rewrite the scene plan P in place from scene['directed']; returns a report of what was directed (and what was adjusted)."""
    D = scene['directed']; sid = scene['id']; dur = P['duration']; rep = dict(scene=sid, shots=0, inserts=0, body=0, face=0, gaze=0, notes=[])
    # ---------------- camera
    shots = [dict(s) for s in D['shots']]; shots[-1]['end'] = dur if abs(shots[-1]['end'] - dur) <= 1.0 / 30 + 1e-6 else shots[-1]['end']
    q = lambda t: round(round(t * 30) / 30, 3)                          # frame-exact, rounded like the 4.1 resolver's cuts (else 0.0003 s slivers)
    for x in shots: x['start'] = q(x['start']); x['end'] = dur if abs(x['end'] - dur) < 1e-6 else q(x['end'])
    _tile(shots, dur, sid)
    env_vp = scene.get('viewpoints', {}); props = {p['id']: p for p in env['props']}
    char, ins = [], []
    for s in shots:
        pr = s['preset']
        if pr == 'prop_insert':
            if s.get('prop') not in props: raise DirectedRejected(f'{sid}/{s["id"]}: insert prop {s.get("prop")} is not in the room')
            if s.get('anchor') not in props[s['prop']].get('anchors', {}): raise DirectedRejected(f'{sid}/{s["id"]}: prop {s["prop"]} has no anchor {s.get("anchor")}')
            ins.append(dict(id=s['id'], prop=s['prop'], anchor=s['anchor'], t0=s['start'], t1=s['end'], **{k: s[k] for k in ('from', 'framing_m') if k in s})); continue
        if pr in ('env_establishing', 'env_follow'):
            if s.get('viewpoint') not in env_vp: raise DirectedRejected(f'{sid}/{s["id"]}: viewpoint {s.get("viewpoint")} not declared in the scene')
        elif pr not in presets4: raise DirectedRejected(f'{sid}/{s["id"]}: unknown camera preset {pr}')
        if 'az' in s and not -180 <= s['az'] <= 360: raise DirectedRejected(f'{sid}/{s["id"]}: az {s["az"]} out of range')
        c = dict(id=s['id'], preset=pr, start=s['start'], end=s['end'], beat=s.get('beat', s['id']), why=s.get('why', 'directed shot list'), directed=True)
        for k in ('az', 'span', 'viewpoint', 'include', 'target_z'):
            if k in s: c[k] = s[k]
        if pr == 'env_establishing' and 'include' not in s:            # frame Joe's whole path (start, via, stops): a short wide while he
            inc = _path_points(scene, env)                               # stands still otherwise has zero spread (frozen Stage 5 lens maths)
            if inc: c['include'] = inc; rep['notes'].append(f'{s["id"]}: env_establishing frames Joe\'s path {len(inc)} points')
        char.append(c)
    if not char: raise DirectedRejected(f'{sid}: a scene needs at least one character shot')
    # insert windows are carried by the neighbouring character shot during solving, then cut in by apply_inserts (existing path)
    cam = []
    for s in shots:
        if s['preset'] == 'prop_insert':
            if cam: cam[-1]['end'] = s['end']
            else: cam.append(dict(next(c for c in char if c['start'] >= s['start']), start=s['start']))
            continue
        c = next(x for x in char if x['id'] == s['id'])
        if cam and cam[-1]['end'] < c['start'] - 1e-9: cam[-1]['end'] = c['start']
        if cam and cam[-1]['id'] == c['id']: continue
        cam.append(c)
    for a, b in zip(cam, cam[1:]): a['end'] = b['start']
    cam[0]['start'] = 0.0; cam[-1]['end'] = dur
    for i, c in enumerate(cam): c['_directed_id'] = c['id']; c['id'] = f'S{i:02d}'
    P['camera']['shots'] = cam; P['stage6']['inserts'] = []; P['stage6']['directed_inserts'] = ins
    rep['shots'] = len(char); rep['inserts'] = len(ins)
    # ---------------- body (approved Stage 2 presets; combination rules are enforced by the Stage 4.1/5 validators that run next)
    body = sorted((dict(b) for b in D.get('body', [])), key=lambda b: b['t'])
    for b in body:
        if b['preset'] not in P2['presets']: raise DirectedRejected(f'{sid}: unknown Stage 2 preset {b["preset"]}')
        L = P2['presets'][b['preset']]['length']
        if b['t'] < 0 or b['t'] + L > dur + 1e-6: raise DirectedRejected(f'{sid}: {b["preset"]} at {b["t"]} s runs outside the scene (length {L} s, scene {dur} s)')
        sh = next((s for s in shots if s['start'] - 1e-6 <= b['t'] < s['end']), None)
        if sh and b['t'] + L > sh['end'] + 1e-6:
            nxt = next((s for s in shots if s['start'] >= sh['end'] - 1e-6), None)
            rep['notes'].append(f'{b["preset"]} ({L} s) spills {b["t"] + L - sh["end"]:.2f} s past {sh["id"]} into {nxt["id"] if nxt else "the end"} (continuous take, allowed)')
    for a, b in zip(body, body[1:]):
        if b['t'] < a['t'] + P2['presets'][a['preset']]['length'] - 1e-6:
            raise DirectedRejected(f'{sid}: {b["preset"]} at {b["t"]} s starts before {a["preset"]} ends (two gestures would share the arm channels)')
    P['body']['placements'] = [dict(preset=b['preset'], t=round(b['t'], 3)) for b in body]; P['body']['rejected'] = []
    rep['body'] = len(body)
    # ---------------- face (Stage 3B + approved library); a gap is filled with neutral; peak_at puts the end of the onset on the anchor
    segs = []
    for f in D.get('face', []):
        e = X3['expressions'].get(f['expr'])
        if e is None: raise DirectedRejected(f'{sid}: unknown expression {f["expr"]}')
        on = f.get('onset_s', e.get('onset', 0.4)); t = f['peak_at'] - on if 'peak_at' in f else f['t']
        segs.append(dict(expr=f['expr'], t=round(max(0.0, t), 3), onset_s=on, release=True, release_s=f.get('release_s', e.get('release', 0.4)), hold=f.get('hold'),
                         anchor=dict(t=f['peak_at'], word=f.get('word', ''), confidence='manual') if 'peak_at' in f else None, why=f.get('why', 'directed')))
    segs.sort(key=lambda s: s['t'])
    if segs and 1e-6 < segs[0]['t'] < 0.95:                             # too short a gap for a neutral segment: the first expression starts at 0
        segs[0]['onset_s'] = round(segs[0]['onset_s'] + segs[0]['t'], 3); segs[0]['t'] = 0.0   # and its onset absorbs the gap (peak time unchanged)
    if not segs or segs[0]['t'] > 1e-6: segs.insert(0, dict(expr='EXP_01_NEUTRAL', t=0.0, onset_s=0.4, release=True, release_s=0.4, hold=None, anchor=None, why='directed: neutral start'))
    forced = []                                                          # an expression's own blinks (blinks_at) from two neighbouring segments
    for sg in segs:                                                      # must stay >= BLINK_GAP apart, or they fuse into one long blink (face QC)
        bl = X3['expressions'][sg['expr']].get('blinks_at', [])
        if not bl: continue
        clash = max((BLINK_GAP - (sg['t'] + sg['onset_s'] + x - y) for x in bl for y in forced if abs(sg['t'] + sg['onset_s'] + x - y) < BLINK_GAP), default=0.0)
        if clash > 0:
            if sg['anchor']: raise DirectedRejected(f'{sid}: {sg["expr"]} at {sg["t"]} s (anchored) blinks within {BLINK_GAP} s of the previous expression\'s blink')
            sg['t'] = round(sg['t'] + clash + 0.01, 3); rep['notes'].append(f'{sg["expr"]} delayed {clash + 0.01:.2f} s so its blink does not fuse with the previous one')
        forced += [sg['t'] + sg['onset_s'] + x for x in bl]
    for i, s in enumerate(segs):
        nt = segs[i + 1]['t'] if i + 1 < len(segs) else dur
        room = nt - s['t'] - s['onset_s'] - (s['release_s'] if i + 1 < len(segs) else 0.0)
        if room < 0.15: raise DirectedRejected(f'{sid}: {s["expr"]} at {s["t"]} s has no room before the next expression ({room:.2f} s)')
        s['hold'] = round(min(s['hold'], room) if s['hold'] else room, 3)
    P['face']['segments'] = segs; rep['face'] = len(segs)
    # ---------------- gaze (story layer; the compiler clamps to range too, but a directed value outside it is an error, not a clamp)
    gz = []
    for g in D.get('gaze', []):
        if abs(g['yaw']) > GAZE['yaw'] or not -GAZE['down'] <= g['pitch'] <= GAZE['up']: raise DirectedRejected(f'{sid}: gaze {g} outside the locked range')
        gz.append(dict(t=g['t'], yaw=g['yaw'], pitch=g['pitch'], dur=g.get('dur', 0.35), src='directed'))
    if gz: P['face']['gaze_events'] = sorted(gz, key=lambda g: g['t']); rep['gaze'] = len(gz)
    P['stage6']['directed'] = True
    return rep

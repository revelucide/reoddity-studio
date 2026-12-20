# MC_01 Stage 6 — scene- and episode-level QC. Every check is a numeric comparison that returns PASS/FAIL; nothing passes by printing.
# Facial limits use the Stage 4.1 QA criteria (same thresholds, same face_frames output). Visual quality and comedy are NOT judged here:
# a technically passing episode still needs a human (and Claude) review of representative frames.
import os, sys, json, math, subprocess
W = '/home/claude/work'; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), f'{W}/s41', f'{W}/s5', f'{W}/s2', f'{W}/stage1_approved', f'{W}/s3b']
import numpy as np
import stage6_framing as FRAME
FPS = 30
def face_limits(P):
    import stage4_animation_compiler as C
    faces, info, _ = C.face_frames(P); NF = P['frames']
    import stage6_sleep as SLEEP                                              # O17: sleeping shots may keep the eyes closed (same frames as compiled)
    sleep = set(SLEEP.apply(P, faces, info, FPS))
    jaw_s = max([w['JAW_OPEN'] for w, i in zip(faces, info) if not i['emphatic']] or [0]); jaw_e = max([w['JAW_OPEN'] for w, i in zip(faces, info) if i['emphatic']] or [0])
    emph, run = [], 0
    for i in info:
        if i['emphatic']: run += 1
        elif run: emph.append(run / FPS); run = 0
    bl, run = [], 0
    for f, i in enumerate(info):
        if i['blink'] > 0.02 and f not in sleep: run += 1
        elif run: bl.append(run / FPS); run = 0
    gz = [i['gaze'] for i in info]
    over = max(sum(1 for s in P['face']['segments'] if s['t'] <= f / FPS <= s['t'] + s['onset_s'] + s['hold'] + (s.get('release_s') or 0)) for f in range(NF))
    r = dict(jaw_sustain_max=round(jaw_s, 3), jaw_emphatic_max=round(jaw_e, 3), emphatic_max_s=round(max(emph or [0]), 3), gaze_yaw=[min(g[0] for g in gz), max(g[0] for g in gz)],
             gaze_pitch=[min(g[1] for g in gz), max(g[1] for g in gz)], blink_max_s=round(max(bl or [0]), 3), max_simultaneous_expressions=over,
             weights_in_0_1=all(0 <= v <= 1 + 1e-6 for w in faces for v in w.values()), lipsync_keys=0, sleep_closed_s=round(len(sleep) / FPS, 3))
    r['PASS'] = (jaw_s <= 0.4 + 1e-9 and jaw_e <= 0.5 + 1e-9 and r['emphatic_max_s'] <= 0.5 + 1e-9 and r['gaze_yaw'][0] >= -16 and r['gaze_yaw'][1] <= 16
                 and r['gaze_pitch'][0] >= -12 and r['gaze_pitch'][1] <= 10 and r['blink_max_s'] <= 0.35 and over <= 2 and r['weights_in_0_1'])
    return r
def in_frame(c, p, W=540, H=960):
    from stage6_caption_generator import project
    q = project(c, p, W, H); return q is not None and 0 <= q[0] <= W and 0 <= q[1] <= H
REST_TOL_DEG = 12.0                                                            # new gate (2026-12-16): arm within this angle of the rig rest (T) pose
REST_HOLD_FRAMES = 8                                                           # held this many frames while visible -> FAIL
RAISED_BOTH_DEG = 45.0                                                         # both upper arms above this from straight down = broken base pose. Approved Stage 2
                                                                               # library max at heading 0 (2026-12-16): 32.9 deg one arm, 28.8 deg both; the heading bug gave 64-70.
def _ang(a, b):
    na = math.sqrt(sum(x * x for x in a)); nb = math.sqrt(sum(x * x for x in b))
    if na < 1e-9 or nb < 1e-9: return 180.0
    return math.degrees(math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b)) / (na * nb)))))
def arm_at_rest(arms, side, tol=REST_TOL_DEG):
    """True when this arm is in the rig's rest pose: upper arm and forearm both point straight out along the shoulder line
    (Mixamo rest = T-pose), within tol degrees. arms = [[shoulder, elbow, wrist, fingertip] Left, Right] (stage6_framing.arm_points)."""
    (sl, _, _, _), (sr, _, _, _) = arms
    out = [sl[i] - sr[i] for i in range(3)] if side == 0 else [sr[i] - sl[i] for i in range(3)]       # lateral axis pointing to this side
    s, e, w = arms[side][:3]
    return _ang([e[i] - s[i] for i in range(3)], out) <= tol and _ang([w[i] - e[i] for i in range(3)], out) <= tol
def _arm_visible(c, arm, W=540, H=960):
    """an arm counts as on screen when its shoulder or upper-arm midpoint projects inside the frame (raised arms leave the frame
    elbow-first in waist-up shots while the raised upper arm stays visible)."""
    s, e = arm[:2]; return in_frame(c, s, W, H) or in_frame(c, tuple((s[i] + e[i]) / 2 for i in range(3)), W, H)
def body_down(st):
    """'down' for the raised-arms check: world down while he stands or walks; in a held library pose (O13: sitting, lying in bed)
    his own head-to-hips axis, so arms resting along his sides while he lies flat don't count as raised. Same limit, same hold."""
    if not st.get('hold_pose'): return [0.0, 0.0, -1.0]
    return [st['hips'][i] - st['head'][i] for i in range(3)]
def upper_arm_from_down(arms, side, down=(0.0, 0.0, -1.0)):
    s, e = arms[side][:2]; return _ang([e[i] - s[i] for i in range(3)], list(down))
def rest_pose_arms(cams, states, tol=REST_TOL_DEG, hold=REST_HOLD_FRAMES, raised=RAISED_BOTH_DEG, W=540, H=960):
    r = _rest_runs(cams, states, tol, hold, W, H)
    runs, a = [], None                                                         # both upper arms raised above `raised` while an arm is visible
    for f, (c, s) in enumerate(zip(cams, states)):
        hit = bool(s.get('arms')) and c.get('preset') != 'prop_insert' and min(upper_arm_from_down(s['arms'], 0, body_down(s)), upper_arm_from_down(s['arms'], 1, body_down(s))) > raised and \
              any(_arm_visible(c, s['arms'][sd], W, H) for sd in (0, 1))
        if hit and a is None: a = f
        elif not hit and a is not None: runs.append((a, f - 1)); a = None
    if a is not None: runs.append((a, len(states) - 1))
    rr = [dict(start=x, end=y, n=y - x + 1, t=round(x / FPS, 2), max_deg=round(max(min(upper_arm_from_down(states[f]['arms'], 0, body_down(states[f])), upper_arm_from_down(states[f]['arms'], 1, body_down(states[f]))) for f in range(x, y + 1)), 1)) for x, y in runs]
    r['raised_both'] = dict(limit_deg=raised, held_runs=[x for x in rr if x['n'] >= hold], short_runs=[x for x in rr if x['n'] < hold])
    r['PASS'] = r['PASS'] and not r['raised_both']['held_runs']
    return r
def _rest_runs(cams, states, tol, hold, W, H):
    """held runs where a visible arm sits in the rest (T) pose. Visible = shoulder or upper-arm midpoint in frame (not prop inserts)."""
    runs, cur = [], {}
    for f, (c, s) in enumerate(zip(cams, states)):
        for side in (0, 1):
            hit = bool(s.get('arms')) and c.get('preset') != 'prop_insert' and arm_at_rest(s['arms'], side, tol) and \
                  _arm_visible(c, s['arms'][side], W, H)
            if hit: cur.setdefault(side, f)
            elif side in cur: runs.append((side, cur.pop(side), f - 1))
    runs += [(side, a, len(states) - 1) for side, a in cur.items()]
    runs = [dict(side=('Left', 'Right')[sd], start=a, end=b, n=b - a + 1, t=round(a / FPS, 2)) for sd, a, b in sorted(runs, key=lambda r: (r[1], r[0]))]
    held = [r for r in runs if r['n'] >= hold]
    have = bool(states) and all(s.get('arms') for s in states)          # tracks from an engine without the arm-joint bake cannot be checked: not a pass
    return dict(method='baked arm joints vs shoulder line' if have else 'NOT CHECKED (no arm joints in tracks; recompile the scene)',
                tol_deg=tol, hold_frames=hold, rest_frames=sum(r['n'] for r in runs), held_runs=held, short_runs=[r for r in runs if r['n'] < hold], PASS=have and not held)
def qc_scene(scene_dir, sid):
    P = json.load(open(f'{scene_dir}/{sid}_plan_resolved.json')); TR = json.load(open(f'{scene_dir}/{sid}_tracks.json'))
    C = json.load(open(f'{scene_dir}/{sid}_compile.json')); B = json.load(open(f'{scene_dir}/take/{sid}_blocking.json')); st = TR['states']; cams = TR['cams']; NF = P['frames']
    steps = [math.dist(st[f]['hips'][:2], st[f - 1]['hips'][:2]) for f in range(1, NF)]; jumps = [(f + 1, round(d, 3)) for f, d in enumerate(steps) if d > 0.06]
    unres = [r for r in P['camera']['readability'] if r.get('fix') == 'UNRESOLVED']; env_unres = [l for l in P['camera']['environment_log'] if 'UNRESOLVED' in l.get('note', '')]
    vis = [in_frame(cams[f], st[f]['head']) for f in range(NF) if cams[f]['preset'] != 'prop_insert']
    shots = P['camera']['shots']; short = [s['id'] for s in shots if s['end'] - s['start'] < 0.6 - 1e-6]
    fl = face_limits(P)
    import stage6_occlusion as OCC
    occ = OCC.verdict(C['occlusion']) if 'occlusion' in C else dict(PASS=False, note='NOT CHECKED (compiled before the occlusion check; recompile the scene)')
    import stage6_lens_gate as LG
    lg = LG.verdict(C['lens_gate']) if 'lens_gate' in C else dict(PASS=False, note='NOT CHECKED (compiled before the lens gate; recompile the scene)')
    hf = FRAME.summary(cams, st)                                                   # owner rule: no hand cut by the frame edge (held cuts fail)
    # every frame's camera must belong to the shot that owns that frame (no stray frame from a replaced/neighbouring camera)
    owner = lambda f: next((s['id'] for s in shots if int(round(s['start'] * FPS)) <= f < int(round(s['end'] * FPS))), shots[-1]['id'])
    stray = [f for f in range(NF) if cams[f]['shot'] != owner(f)]
    pres = {}
    for f in range(NF): pres.setdefault(cams[f]['shot'], set()).add(cams[f]['preset'])
    mixed = {k: sorted(v) for k, v in pres.items() if len(v) > 1}
    r = dict(scene=sid, frames=NF, take=dict(status=B['status'], fails=B.get('fails'), collisions=B.get('collision_count'), checks=B.get('checks')),
             continuity=dict(max_hips_step_m=round(max(steps), 4), jumps_over_6cm=jumps, PASS=not jumps),
             character=dict(fingerprint_unchanged=C['character_fingerprint']['unchanged'], missing_images=C.get('missing_images', ['(not checked)']),
                            PASS=C['character_fingerprint']['unchanged'] and C.get('missing_images', ['x']) == []),
             face=fl, pose=rest_pose_arms(cams, st), camera=dict(shots=len(shots), readability_unresolved=unres, environment_unresolved=env_unres, head_in_frame_frac=round(sum(vis) / max(1, len(vis)), 4),
                                  inserts=C['inserts'], short_shots=short, stray_frames=stray[:20], mixed_preset_shots=mixed, hand_framing=hf, occlusion=occ, lens_gate=lg,
                                  PASS=not unres and not env_unres and not short and not stray and not mixed and sum(vis) / max(1, len(vis)) >= 0.97 and hf['PASS'] and occ['PASS'] and lg['PASS']))
    r['PASS'] = r['take']['status'] == 'PASS' and r['continuity']['PASS'] and r['character']['PASS'] and fl['PASS'] and r['camera']['PASS'] and r['pose']['PASS']
    cv = cast_verdict(C.get('cast')); r['cast'] = cv; r['PASS'] = r['PASS'] and cv['PASS']           # O9: outfit clipping + extra-character clearance
    se = sleep_eyes(C.get('sleep_eyes'), fl.get('sleep_closed_s', 0)); r['sleep_eyes'] = se; r['PASS'] = r['PASS'] and se['PASS']   # O20
    hv = hands_verdict(C.get('hands'), P); r['hands'] = hv; r['PASS'] = r['PASS'] and hv['PASS']   # O7/O23
    import stage6_brand as BRANDQ; r['brand'] = dict(C.get('brand') or {}, line=BRANDQ.line(C.get('brand')), report_only=True)   # O10: never changes PASS
    return r
def hands_verdict(c, P):
    """O7/O23 (MC_01 v3.1 hands): on every sampled frame no finger skin may pass through a gripped prop (min distance >= 0) and at
    least stage6_hands.GRIP_MIN_DIGITS digits of each gripping hand must touch it (<= TOUCH_MM); a carried case must not pass into Joe
    (legs, outfit, arms) or the set, and must stay above the floor. Scenes without a grip pass with a note."""
    import stage6_hands as HANDS
    h = P.get('stage6', {}).get('hands') or {}
    if not (h.get('carry') or h.get('hold_grip')): return dict(PASS=True, note='no hand grip in this scene', rig=(h.get('rig') or {}).get('id'))
    if not c or not c.get('frames'): return dict(PASS=False, note='NOT CHECKED (compiled before the hand-grip check; recompile the scene)')
    fails = []; fr = c['frames']; sides = [k for k in ('Left', 'Right') if k in fr[0]]
    for sd in sides:
        thru = [x['frame'] for x in fr if min(x[sd]['min_mm'].values()) < 0]
        loose = [x['frame'] for x in fr if len(x[sd]['touching']) < HANDS.GRIP_MIN_DIGITS]
        if thru: fails.append(f'{sd} fingers pass through the prop at frames {thru[:10]}')
        if loose: fails.append(f'{sd} grip open (< {HANDS.GRIP_MIN_DIGITS} digits within {HANDS.TOUCH_MM} mm) at frames {loose[:10]}')
    cr = {}
    if h.get('carry'):
        cr = dict(min_body_clearance_mm=min(x['body_clearance_mm'] for x in fr), max_set_overlap=max(x.get('set_overlap', 0) for x in fr),
                  min_case_bottom_mm=min(x['case_bottom_mm'] for x in fr), swing_deg=(c.get('carry') or {}).get('swing_deg'), twist_deg=(c.get('carry') or {}).get('carry_twist_deg'))
        if cr['min_body_clearance_mm'] < 0: fails.append(f"case passes into Joe ({cr['min_body_clearance_mm']} mm)")
        if cr['max_set_overlap'] > 0: fails.append('case passes into the set at frames ' + str([x['frame'] for x in fr if x.get('set_overlap')][:10]))
        if cr['min_case_bottom_mm'] <= 0: fails.append(f"case below the floor ({cr['min_case_bottom_mm']} mm)")
    return dict(rig=c.get('rig'), frames=len(fr), finger_min_mm={sd: {d: min(x[sd]['min_mm'][d] for x in fr) for d in fr[0][sd]['min_mm']} for sd in sides},
                carry=cr or None, fails=fails, PASS=not fails)
def sleep_eyes(c, sleep_closed_s):
    """O20 (owner, 2026-12-18): on every asleep frame no eyeball pixel may show through either eye's lids (ray grid at 3x the
    preview resolution) and no lid triangle may be flipped or collapsed. Scenes without a sleeping shot pass with a note."""
    if not sleep_closed_s: return dict(PASS=True, note='no sleeping shot in this scene')
    if not c or 'per_frame' not in c: return dict(PASS=False, note='NOT CHECKED (compiled before the O20 sleep-eye check; recompile the scene)')
    pf = c['per_frame']; bad = [x['frame'] for x in pf if x['eye_px_L'] or x['eye_px_R'] or x['flipped'] or x['collapsed']]
    return dict(frames=len(pf), ray_grid=c.get('ray_grid'), eye_px_max_L=max(x['eye_px_L'] for x in pf), eye_px_max_R=max(x['eye_px_R'] for x in pf),
                flipped_max=max(x['flipped'] for x in pf), collapsed_max=max(x['collapsed'] for x in pf), min_area_ratio=min(x['min_area_ratio'] for x in pf),
                shapes=c.get('shapes'), failing_frames=bad[:20], PASS=not bad and len(pf) > 0)
def cast_verdict(c):
    """O9 checks: Joe's skin must not come through the library outfit (stage6_cast.CLIP_MAX of the covered skin vertices in
    any sampled frame) and Joe's hips must keep stage6_cast.CAST_CLEAR_M from every extra character's mark."""
    if not c: return dict(PASS=True, note='no wardrobe or cast in this scene')
    fails = []; w = c.get('wardrobe')
    if w:
        cl = w.get('clip')
        if not cl: fails.append('outfit clipping not measured')
        elif cl['max_frac'] > cl['limit']: fails.append(f"skin through the outfit: {cl['max_frac']:.4f} of covered skin at frame {cl['worst_frame']} (limit {cl['limit']})")
        if cl and cl.get('see_through'): fails.append(f"see-through gap in the outfit at frames {[f for f, _ in cl['see_through']]}")
        if cl and 'see_through' not in cl: fails.append('outfit see-through not measured')
    notes = [f"{n} stretches {b['max']:.0%} at frame {b['frame']}: check the waist by eye" for n, b in ((w or {}).get('band_stretch') or {}).items() if b['max'] > b['note_above']]   # report only
    for x in c.get('cast', []):
        if x.get('min_clear_m') is None or x['min_clear_m'] < x['limit_m']: fails.append(f"Joe passes {x.get('min_clear_m')} m from {x['id']} (min {x['limit_m']})")
    return dict(wardrobe=w, cast=c.get('cast', []), fails=fails, notes=notes, PASS=not fails)
def probe(mp4):
    js = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', mp4], capture_output=True, text=True).stdout)
    v = next(s for s in js['streams'] if s['codec_type'] == 'video'); a = next((s for s in js['streams'] if s['codec_type'] == 'audio'), None)
    nb = subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_frames', '-of', 'csv=p=0', mp4], capture_output=True, text=True).stdout.strip()
    dec = subprocess.run(['ffmpeg', '-v', 'error', '-i', mp4, '-f', 'null', '-'], capture_output=True, text=True).stderr.strip()
    return dict(width=v['width'], height=v['height'], fps=v['r_frame_rate'], vcodec=v['codec_name'], pix_fmt=v['pix_fmt'], frames=int(nb or 0), duration=float(js['format']['duration']),
                acodec=a and a['codec_name'], channels=a and a['channels'], sample_rate=a and int(a['sample_rate']), decode_errors=dec[:300])
def media_checks(mp4, timeline, W_, H_):
    m = probe(mp4); raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', mp4, '-vf', 'scale=135:240', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
    Y = np.frombuffer(raw, np.uint8).reshape(-1, 240, 135).astype(float); L = Y.mean((1, 2)); black = [int(i) for i in np.where((L < 10) | (Y.std((1, 2)) < 2))[0]]
    cutf = {c['frame'] for c in timeline['cuts']} | {int(round(s['start'] * FPS)) for s in timeline['shots']}
    d = np.abs(np.diff(L)); near = lambda i: any(abs(i + 1 - c) <= 1 for c in cutf)
    flick = [i for i in range(1, len(L) - 1) if not near(i) and not near(i - 1) and abs(L[i] - L[i - 1]) > 4 and abs(L[i] - L[i + 1]) > 4 and abs(L[i - 1] - L[i + 1]) < 1.5]
    r = dict(probe=m, black_frames=black, single_frame_flicker=flick, max_non_cut_step=round(float(max([d[i] for i in range(len(d)) if not near(i)] or [0])), 2))
    r['PASS'] = (m['width'] == W_ and m['height'] == H_ and m['fps'] == '30/1' and m['vcodec'] == 'h264' and m['acodec'] == 'aac' and m['channels'] == 2
                 and m['frames'] == timeline['frames'] and abs(m['duration'] - timeline['duration']) < 0.1 and not m['decode_errors'] and not black and not flick)
    return r
def audio_checks(mix_wav, narration, duration, declared_gap=None):
    """declared_gap (O29, muted publishing copy only): the episode's narration gap (t0, t1) is silent by design and is left out of
    the longest-silence check; everything else is checked as usual."""
    def pcm(p, ch=1): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', str(ch), '-ar', '16000', '-f', 's16le', '-'], capture_output=True).stdout, np.int16).astype(float) / 32768
    a, n = pcm(mix_wav), pcm(narration); k = min(len(a), len(n)); corr = float(np.corrcoef(a[:k], n[:k])[0, 1])
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', mix_wav, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    I = float(r.split('Integrated loudness:')[1].split('I:')[1].split('LUFS')[0]); TP = float(r.split('True peak:')[1].split('Peak:')[1].split('dBFS')[0])
    win = int(0.1 * 16000); rms = [float(np.sqrt(np.mean(a[i:i + win] ** 2))) for i in range(0, len(a) - win, win)]; longest = run = 0
    for i, x in enumerate(rms):
        t = i * 0.1; ingap = declared_gap and declared_gap[0] - 0.05 <= t and t + 0.1 <= declared_gap[1] + 0.05
        run = run + 1 if x < 1e-4 and not ingap else 0; longest = max(longest, run)
    res = dict(narration_correlation=round(corr, 4), integrated_lufs=I, true_peak_dbtp=TP, duration_s=round(len(a) / 16000, 3), longest_silence_s=round(longest * 0.1, 1), declared_gap_s=list(declared_gap) if declared_gap else None)
    res['PASS'] = corr > 0.95 and TP <= -1.0 and abs(I - (-14)) <= 1.0 and abs(res['duration_s'] - duration) < 0.1 and res['longest_silence_s'] <= 1.5
    return res

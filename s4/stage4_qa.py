# MC_01 Stage 4 QA: protected assets, plan/schema, timing alignment, animation validity, face limits, camera/readability,
# rejection tests, determinism, export. Writes QA json + STAGE4_MASTER_HASH_CHECK.json. usage: python3 stage4_qa.py OUTDIR
import json, sys, os, hashlib, copy, subprocess, math, glob
W = '/home/claude/work'; S4 = f'{W}/s4'; sys.path[:0] = [S4, f'{W}/s2', f'{W}/stage1_approved', f'{W}/s3b']
import stage4_animation_compiler as C, stage4_performance_planner as PL, stage4_camera_system as CAM
OUT = sys.argv[1]; R = {}
def h(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def check_sha_file(fn, base):
    res = {}
    for line in open(fn):
        if line.strip(): d, p = line.split(None, 1); p = p.strip().lstrip('*'); res[p] = h(os.path.join(base, p)) == d
    return res
def check_dict(d, bases):
    res = {}
    for n, v in d.items():
        cand = [p for b in bases for p in glob.glob(f'{b}/**/{n}', recursive=True)]
        res[n] = any(h(p) == v for p in cand) if cand else False
    return res
# ---------------- 1. protected assets (from the actual manifests; masters from the briefs)
MAST = {'MC01_v3_Joe_rigged.glb': '51fba7adb697c30d59b220871552285ff96e97b9972855dcb3a05f816bf001de',
        'MC01_v3_Joe_rigged.blend': '9075078f90279dfd34b6fb310410c8a194e4a7751a4dd732e53cb558ffe3e5c7',
        'MC01_v3_Joe_rigged.fbx': 'a26756b0ca5c123aa55375b0b7d02732a3b6660cc8fc0a49bbffddc5621febcf'}
reg = json.load(open(f'{S4}/stage4_asset_registry.json'))
HC = dict(masters={k: dict(expected=v, actual=h(f'{W}/MC01_v3/{k}'), match=h(f'{W}/MC01_v3/{k}') == v) for k, v in MAST.items()},
          stage1_frozen=check_sha_file(f'{W}/frozen/stage1_approved.sha256', f'{W}/stage1_approved'),
          stage1_package=check_sha_file(f'{W}/ub/pkg/CHECKSUMS.sha256', f'{W}/ub/pkg'),
          locomotion_scripts=check_sha_file(f'{W}/frozen/accepted_loco.sha256', W),
          locomotion_take=dict(path='v3/final/v3_ik.blend', sha256_at_stage4_start=reg['sources']['locomotion_blend_sha256'], now=h(f'{W}/v3/final/v3_ik.blend')),
          stage2=check_dict(json.load(open(f'{W}/s2/pkg/STAGE2_ASSET_HASHES.json'))['stage2_deliverables'], [f'{W}/s2/pkg']),
          stage3b=check_dict(json.load(open(f'{W}/s3b/pkg/STAGE3B_ASSET_HASHES.json'))['stage3b_deliverables'], [f'{W}/s3b/pkg']),
          stage3b_candidate=check_sha_file(f'{W}/frozen/stage3b_candidate.sha256', f'{W}/s3b'),
          compile_input_candidate=dict(path='s3b/cand/MC01_v3_FACE_CANDIDATE_s3b.blend', match=h(C.CAND) == open(f'{W}/frozen/stage3b_candidate.sha256').read().split()[0]),
          metadata_sources={k: v['sha256'] == h(f'{W}/{v["path"]}') for k, v in reg['sources'].items() if isinstance(v, dict)})
HC['locomotion_take']['match'] = HC['locomotion_take']['sha256_at_stage4_start'] == HC['locomotion_take']['now']
cnt = lambda d: (sum(d.values()), len(d))
HC['summary'] = {k: (f'{cnt(v)[0]}/{cnt(v)[1]}' if k not in ('masters', 'locomotion_take', 'compile_input_candidate') else (f'{sum(x["match"] for x in v.values())}/3' if k == 'masters' else str(v['match'])))
                 for k, v in HC.items()}
HC['all_match'] = all(x.split('/')[0] == x.split('/')[1] if '/' in x else x == 'True' for x in HC['summary'].values())
json.dump(HC, open(f'{OUT}/STAGE4_MASTER_HASH_CHECK.json', 'w'), indent=1); R['hashes'] = HC['summary'] | {'all_match': HC['all_match']}
# ---------------- 2. plan, schema, determinism of the planning chain
plan = json.load(open(f'{S4}/stage4_performance_plan.json')); T = json.load(open(f'{S4}/demo_timing_synth.json'))
C.validate(plan)
args = [json.load(open(f'{S4}/{f}')) for f in ('demo_timing_synth.json', 'demo_beats.json', 'stage4_asset_registry.json', 'stage4_planner_rules.json', 'demo_direction.json')]
re1 = json.dumps(PL.plan(*copy.deepcopy(args)), sort_keys=True); re2 = json.dumps(PL.plan(*copy.deepcopy(args)), sort_keys=True)
R['plan'] = dict(schema_valid=True, replan_identical=re1 == re2 == json.dumps(plan, sort_keys=True), frames=plan['frames'], duration=plan['duration'],
                 narration_is_real=plan['narration']['is_real_narration'], gestures=[p['preset'] for p in plan['body']['placements']],
                 rejected_in_planning=[(r['preset'], r['t'], r['reason'][:60]) for r in plan['body']['rejected']])
# ---------------- 3. rejection tests (compiler must refuse unsupported combinations)
def rej(mut):
    p = copy.deepcopy(plan); mut(p)
    try: C.validate(p); return 'NOT REJECTED'
    except Exception as e: return 'rejected: ' + str(e)[:90]
RT = {'SHIFT-based preset on locomotion base (SURPRISE_RECOIL)': rej(lambda p: p['body']['placements'].append(dict(preset='SURPRISE_RECOIL', t=1.0))),
      'overlapping arm gestures (SURPRISE_SMALL during double take)': rej(lambda p: p['body']['placements'].append(dict(preset='SURPRISE_SMALL', t=9.55))),
      'lip-sync request (visemes)': rej(lambda p: p['face'].update(visemes=[{'t': 1, 'v': 'AA'}])),
      'retimed locomotion (approved take must play 1:1)': rej(lambda p: p['locomotion']['timeline'][1].update(loco=[342, 400])),
      'hold on a mid-stride locomotion frame': rej(lambda p: p['locomotion']['timeline'][2].update(loco=[400, 400])),
      'unknown facial expression': rej(lambda p: p['face']['segments'][1].update(expr='EXP_99_WINK')),
      'gaze beyond approved range': rej(lambda p: p['face']['gaze_events'].append(dict(t=1, dur=0.2, yaw=25, pitch=0))),
      'unsupported camera preset': rej(lambda p: p['camera']['shots'][0].update(preset='dutch_drone_orbit'))}
R['rejection_tests'] = RT; R['rejection_all_ok'] = all(v.startswith('rejected') for v in RT.values())
# ---------------- 4. compiled tracks: timing, animation, face, camera
TR = json.load(open(f'{OUT}/stage4_compiled_tracks.json')); st = TR['states']; fps = plan['fps']; NF = plan['frames']
words = {w['word'].strip('*.,!?').lower(): w for ph in T['phrases'] for w in ph['words']}
tim = []
for pt in plan['patterns']:
    a = pt['anchor']; tim.append(dict(pattern=pt['pattern'], word=a['word'], word_t=a['t'], confidence=a['confidence']))
cutf = {s['id']: int(round(s['start'] * fps)) for s in plan['camera']['shots']}
every = words['every']['start']; zoom = next(s for s in plan['camera']['shots'] if s['preset'] == 'quick_reaction_zoom')
turn = next(s for s in plan['locomotion']['timeline'] if s['clip'] == 'TURN_LEAVE')
shock = next(s for s in plan['face']['segments'] if s['expr'] == 'EXP_08_SHOCKED'); dt = next(p for p in plan['body']['placements'] if p['preset'] == 'COMEDY_DOUBLE_TAKE')
R['timing'] = dict(anchors=tim,
    reaction_zoom_cut_vs_Every_s=round(zoom['start'] - every, 3),
    shocked_face_full_vs_Every_s=round(shock['t'] + shock['onset_s'] - every, 3),
    double_take_snap_vs_Leg_s=round(dt['t'] + 1.35 - words['leg']['start'], 3),
    turn_start_vs_turned_s=round(turn['out'][0] / fps - words['turned']['start'], 3),
    deadpan_hold_s=next(p['hold_s'] for p in plan['patterns'] if p['pattern'] == 'A_DEADPAN'),
    phrase_cuts=[(s['id'], s['start']) for s in plan['camera']['shots']],
    note='synthetic narration: word onsets are exact for the synthetic audio (measured from synthesis), not a real-voice alignment')
R['timing']['all_within_tolerance'] = all(abs(R['timing'][k]) <= 0.12 for k in ('reaction_zoom_cut_vs_Every_s', 'shocked_face_full_vs_Every_s', 'double_take_snap_vs_Leg_s', 'turn_start_vs_turned_s'))
# feet locked while holding a standing frame
drift = 0.0; holds = [s for s in plan['locomotion']['timeline'] if s['mode'] == 'hold']
for s in holds:
    a = st[s['out'][0]]['feet']
    for f in range(*s['out']):
        for side in ('Left', 'Right'): drift = max(drift, math.dist(a[side], st[f]['feet'][side]))
jump = [(f, round(math.dist(st[f]['hips'], st[f - 1]['hips']), 3)) for f in range(1, NF) if math.dist(st[f]['hips'], st[f - 1]['hips']) > 0.06]
R['animation'] = dict(foot_drift_during_holds_mm=round(drift * 1000, 3), hips_jumps_over_6cm=jump,
                      hips_jumps_explained='at the planned INTRO->APPROACH hard cut only' if [f for f, _ in jump] == [plan['locomotion']['timeline'][1]['out'][0]] else 'CHECK',
                      leg_bones_written_by_gestures='none (asserted per frame in compiler)')
F = TR['face']; faces, info, _ = C.face_frames(plan)
jaw_s = max(w['JAW_OPEN'] for w, i in zip(faces, info) if not i['emphatic']); jaw_e = max([w['JAW_OPEN'] for w, i in zip(faces, info) if i['emphatic']] or [0])
emph_runs, run = [], 0
for i in info:
    if i['emphatic']: run += 1
    elif run: emph_runs.append(run / fps); run = 0
gz = [i['gaze'] for i in info]
blink_frames, run, bl = [], 0, []
for i in info:
    if i['blink'] > 0.02: run += 1
    elif run: bl.append(run / fps); run = 0
over = max(sum(1 for s in plan['face']['segments'] if s['t'] <= f / fps <= s['t'] + s['onset_s'] + s['hold'] + (s.get('release_s') or 0)) for f in range(NF))
R['face'] = dict(jaw_sustain_max=round(jaw_s, 3), jaw_emphatic_max=round(jaw_e, 3), emphatic_windows_s=emph_runs,
                 gaze_yaw_range=[min(g[0] for g in gz), max(g[0] for g in gz)], gaze_pitch_range=[min(g[1] for g in gz), max(g[1] for g in gz)],
                 blink_count=len(bl), blink_max_duration_s=max(bl) if bl else 0, max_simultaneous_expressions=over,
                 lipsync_keys_written=0, weights_in_0_1=all(0 <= v <= 1.0 + 1e-6 for w in faces for v in w.values()),
                 deterministic=faces == C.face_frames(plan)[0])
R['face']['ok'] = (jaw_s <= 0.4 + 1e-9 and jaw_e <= 0.5 + 1e-9 and all(x <= 0.5 + 1e-9 for x in emph_runs) and R['face']['gaze_yaw_range'][0] >= -16 and R['face']['gaze_yaw_range'][1] <= 16
                   and R['face']['gaze_pitch_range'][0] >= -12 and R['face']['gaze_pitch_range'][1] <= 10 and R['face']['blink_max_duration_s'] <= 0.35 and over <= 2 and R['face']['weights_in_0_1'])
# camera: shot lengths, readability, subject in frame (pinhole projection of head + hips)
cams = TR['cams']
def proj(c, p):
    import numpy as np
    loc, tgt = np.array(c['loc']), np.array(c['target']); fwd = tgt - loc; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 0, 1]); right /= np.linalg.norm(right); up = np.cross(right, fwd); v = np.array(p) - loc
    z = v @ fwd; fy = c['lens'] / (CAM.SENSOR_H / 2)
    return (v @ right) / z * fy * (9 / 16) ** -1 * (9 / 16), (v @ up) / z * fy                      # normalised: |x|<=9/16, |y|<=1
shots = {}
for f, c in enumerate(cams):
    s = shots.setdefault(c['shot'], dict(preset=c['preset'], frames=0, face_px=[], head_in_frame=0))
    s['frames'] += 1; s['face_px'].append(c['face_px']); x, y = proj(c, st[f]['head'])
    s['head_in_frame'] += (abs(x) <= 9 / 16 and abs(y) <= 1)
for k, s in shots.items():
    s['seconds'] = round(s['frames'] / fps, 2); s['face_px'] = [min(s['face_px']), max(s['face_px'])]; s['head_in_frame'] = f"{s['head_in_frame']}/{s['frames']}"
face_shots = [s['id'] for s in plan['camera']['shots'] if s['preset'] in ('quick_reaction_zoom', 'static_deadpan_hold', 'slow_push_in', 'waist_up', 'facial_close_up', 'medium_close_up')]
R['camera'] = dict(shots=shots, min_shot_s=min(s['seconds'] for s in shots.values()), hard_cuts=len(shots) - 1,
                   face_shots_readable=all(shots[i]['face_px'][0] >= 150 for i in face_shots),
                   head_always_in_frame=all(s['head_in_frame'].split('/')[0] == s['head_in_frame'].split('/')[1] for s in shots.values()))
# ---------------- 4b. determinism: rebuild the body layer from scratch (no cache) and compare with the compiled cache
import pickle, tempfile, numpy as np
cached = pickle.load(open(f'{OUT}/cache_body.pkl', 'rb')); tmp = tempfile.mktemp(suffix='.pkl'); fresh = C.body_frames(plan, tmp)
dmax = max(float(np.abs(np.array(a[b]) - np.array(c[b])).max()) for a, c in zip(cached['mats'], fresh['mats']) for b in a)
R['determinism'] = dict(plan_rebuild_identical=R['plan']['replan_identical'], face_rebuild_identical=R['face']['deterministic'], body_rebuild_max_abs_diff=dmax, body_identical=dmax == 0.0)
os.remove(tmp)
# ---------------- 5. export
mp4 = f'{OUT}/MC01_STAGE4_Performance_Demo.mp4'
if os.path.exists(mp4):
    pr = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', mp4], capture_output=True, text=True).stdout)
    v = [s for s in pr['streams'] if s['codec_type'] == 'video'][0]; a = [s for s in pr['streams'] if s['codec_type'] == 'audio']
    R['export_mp4'] = dict(size=f"{v['width']}x{v['height']}", fps=v['r_frame_rate'], codec=v['codec_name'], frames=int(v.get('nb_frames', 0)), duration=float(pr['format']['duration']),
                           audio=bool(a), audio_codec=a[0]['codec_name'] if a else None, sha256=h(mp4))
glbr = f'{OUT}/glb_validation.json'
if os.path.exists(glbr): R['export_glb'] = json.load(open(glbr))
json.dump(R, open(f'{OUT}/stage4_qa_results.json', 'w'), indent=1, default=str)
print(json.dumps({k: (v if k in ('hashes', 'rejection_all_ok') else '...') for k, v in R.items()}, indent=1))
print('timing', {k: v for k, v in R['timing'].items() if k not in ('anchors', 'phrase_cuts', 'note')})
print('anim', R['animation']); print('face', {k: v for k, v in R['face'].items()}); print('camera', {k: v for k, v in R['camera'].items() if k != 'shots'})
for k, s in shots.items(): print(' ', k, s)
for k, v in RT.items(): print(' ', k, '->', v[:70])
print('export', R.get('export_mp4')); print('glb', R.get('export_glb')); print('determinism', R['determinism'])

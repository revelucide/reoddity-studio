# MC_01 Stage 4 — Module C: performance planner (+ Module D layer/ownership plan). Deterministic: same inputs -> byte-identical plan.
# Reads only metadata (registry, rules, beats, timing, optional direction overlay) and the approved Stage 2 preset definitions
# (to let the approved build_clip() decide compatibility). Never touches animation data or masters.
# usage: stage4_performance_planner.py TIMING.json BEATS.json REGISTRY.json RULES.json [DIRECTION.json|-] OUT_plan.json
import json, sys, hashlib
W = '/home/claude/work'; sys.path[:0] = [f'{W}/s2', f'{W}/stage1_approved', f'{W}/s3b']
import s2_lib as S
P2 = json.load(open(f'{W}/s2/stage2_presets.json')); X3 = json.load(open(f'{W}/s3b/stage3b_expressions.json'))['expressions']
r3 = lambda x: round(float(x), 3)

def word_t(timing, beat_idx, word):
    for w in timing['phrases'][beat_idx]['words']:
        if w['word'].strip('*.,!?').lower() == word.lower(): return w['start'], w.get('confidence', 'exact')
    raise KeyError(f'word {word!r} not in phrase {beat_idx}')

def plan(T, B, R, RU, D):
    D = D or {'beats': {}, 'props': [], 'camera_overrides': {}}
    beats = B['beats']; bi = {b['beat_id']: i for i, b in enumerate(beats)}; fps = RU['fps']; log = []
    dirb = lambda b: D['beats'].get(b['beat_id'], {})
    # ---- cut points: midpoint of the pause before each beat
    cut = [0.0] + [r3((beats[i - 1]['end'] + beats[i]['start']) / 2) for i in range(1, len(beats))]
    # ---- locomotion (approved Loco_IK ranges only)
    LC = RU['loco_clips']; loco = []; t = 0.0
    first_still = next(i for i, b in enumerate(beats) if b['character_intention'] != 'move')
    n_approach = (LC['APPROACH_STOP']['frames'][1] - LC['APPROACH_STOP']['frames'][0]) / fps
    if first_still > 0:
        tc = cut[first_still - 1] if first_still >= 2 else cut[1]                                 # cut into the approach on a phrase pause
        if tc > 0.05:
            f0 = LC['INTRO_START']['frames'][0]; n = int(round(tc * fps))
            assert f0 + n <= LC['INTRO_START']['frames'][1], 'intro longer than the approved intro clip'
            loco.append(dict(clip='INTRO_START', out=[0, n], mode='play', loco=[f0, f0 + n])); log.append(f'loco INTRO_START 0-{tc}s')
        n0 = int(round(tc * fps)); fa, fb = LC['APPROACH_STOP']['frames']
        loco.append(dict(clip='APPROACH_STOP', out=[n0, n0 + fb - fa], mode='play', loco=[fa, fb])); t = (n0 + fb - fa) / fps
        if t > beats[first_still]['start'] + 0.5: log.append(f'WARN approach settles {t - beats[first_still]["start"]:.2f}s into {beats[first_still]["beat_id"]}')
    leave = [b for b in beats if b['character_intention'] == 'leave']
    hold_f = RU['standing_hold_frame']; nh = int(round(t * fps))
    if leave:
        b = leave[0]; lw = dirb(b).get('leave_word') or b['narration'].split()[2]
        tl, conf = word_t(T, bi[b['beat_id']], lw); nl = int(round(tl * fps))
        loco.append(dict(clip='HOLD', out=[nh, nl], mode='hold', loco=[hold_f, hold_f]))
        fa, fb = LC['TURN_LEAVE']['frames']; assert fa == hold_f
        loco.append(dict(clip='TURN_LEAVE', out=[nl, nl + fb - fa], mode='play', loco=[fa, fb], anchor=dict(word=lw, t=r3(tl), confidence=conf)))
        nh = nl + fb - fa; hold_f = fb
    # ---- body (Stage 2 on WALK base) and face segments
    place, faces, patterns, rejected, gaze_ev = [], [], [], [], []
    def add_body(name, t0, why):
        name = RU['fallback_body'].get(name, name) if name not in P2['presets'] else name
        try:
            S.build_clip(P2, 1, 30.0, sorted(place + [(name, t0)], key=lambda x: x[1]), RU['s1_base'], base=RU['body_base'])
            place.append((name, r3(t0))); log.append(f'body {name} @{t0:.2f} ({why})'); return True
        except S.RejectedCombination as e:
            fb = RU['fallback_body'].get(name)
            rejected.append(dict(preset=name, t=r3(t0), reason=str(e), fallback=fb))
            if fb and fb != name and fb not in [p[0] for p in place]: return add_body(fb, t0, why + f' (fallback for {name})')
            log.append(f'body {name} @{t0:.2f} REJECTED -> none'); return False
    def add_face(expr, t0, why, anchor=None):
        faces.append(dict(expr=expr, t=r3(max(0.0, t0)), why=why, anchor=anchor))
    add_face(RU['face_default'], 0.0, 'neutral intro')
    for i, b in enumerate(beats):
        d = dirb(b); bid = b['beat_id']
        if 'face_at_word' in d:
            w, e = d['face_at_word']; tw, c = word_t(T, i, w); add_face(e, tw - 0.2, f'{bid} {b["emotional_state"]} on "{w}"', dict(word=w, t=r3(tw), confidence=c))
        pat = d.get('pattern')
        if pat == 'B_DOUBLE_TAKE':
            pw = d['punch_word']; tw, c = word_t(T, bi[d['punch_word_beat']], pw); spec = RU['patterns'][pat]
            add_body(spec['body'], tw - spec['snap_offset'], f'{bid} double take, snap on "{pw}"')
            add_face(RU['face_default'], b['start'], f'{bid} observe')
            add_face(spec['face_on_snap'], tw - 0.2, f'double-take snap on "{pw}"', dict(word=pw, t=r3(tw), confidence=c))
            patterns.append(dict(pattern=pat, beat=bid, anchor=dict(word=pw, t=r3(tw), confidence=c)))
        elif pat == 'F_EXAGGERATED_SURPRISE':
            w = d['word']; tw, c = word_t(T, i, w); spec = RU['patterns'][pat]
            add_face(spec['face'], tw - 0.08, f'{bid} exaggerated surprise on "{w}"', dict(word=w, t=r3(tw), confidence=c))
            add_body(spec['body'], tw - 0.1, f'{bid} surprise gesture')
            patterns.append(dict(pattern=pat, beat=bid, anchor=dict(word=w, t=r3(tw), confidence=c)))
        elif pat == 'A_DEADPAN':
            w = d['word']; tw, c = word_t(T, i, w); spec = RU['patterns'][pat]
            add_face(spec['face'], tw - 0.5, f'{bid} deadpan hold from "{w}"', dict(word=w, t=r3(tw), confidence=c))
            patterns.append(dict(pattern=pat, beat=bid, anchor=dict(word=w, t=r3(tw), confidence=c), hold_s=r3(beats[i + 1]['start'] - tw if i + 1 < len(beats) else 1.5)))
        elif b['character_intention'] == 'leave':
            for e, at in d.get('faces', [[RU['emotion_face'][b['emotional_state']], 0.0]]):
                if isinstance(at, str): tw, c = word_t(T, i, at); add_face(e, tw + 0.3, f'{bid} recovery after "{at}"', dict(word=at, t=r3(tw), confidence=c))
                else: add_face(e, b['start'] + at, f'{bid} {e}')
            if 'body_at_word' in d:
                w, g = d['body_at_word']; tw, _ = word_t(T, i, w); add_body(g, tw - 0.15, f'{bid} gesture on "{w}"')
        elif b['character_intention'] in ('think', 'gesture', 'react'):
            add_face(d.get('face') or RU['emotion_face'].get(b['emotional_state'], RU['face_default']), b['start'] - 0.1, f'{bid} {b["emotional_state"]}')
            g = d.get('body') or RU['intention_body'].get(b['character_intention'])
            if g: add_body(g, b['start'] - 0.2, f'{bid} {b["character_intention"]}')
    # ---- duration: narration + loco + gestures must all finish
    end_g = max([t0 + P2['presets'][n]['length'] for n, t0 in place] + [0])
    dur = max(T['duration'], nh / fps, end_g) + RU['tail_s']; dur = r3(min(dur, 20.0)); NF = int(round(dur * fps))
    if loco and loco[-1]['out'][1] < NF: loco.append(dict(clip='HOLD', out=[loco[-1]['out'][1], NF], mode='hold', loco=[hold_f, hold_f]))
    # ---- face: timed segments with complementary crossfades (release of i == onset of i+1)
    faces.sort(key=lambda f: f['t']); segs = []
    for k, f in enumerate(faces):
        on = X3[f['expr']]['onset']; s = dict(expr=f['expr'], t=f['t'], onset_s=on, why=f['why'], anchor=f['anchor'])
        if k + 1 < len(faces):
            nx = faces[k + 1]; s['hold'] = r3(max(0.2, nx['t'] - f['t'] - on)); s['release_s'] = X3[nx['expr']]['onset']; s['release'] = True
        else: s['hold'] = r3(dur - f['t'] - on); s['release'] = False
        segs.append(s)
    # ---- gaze: eyes lead every head LOOK of the placed presets by 0.12 s (Stage 4 story-gaze layer, clamped by s3b ranges)
    for n, t0 in place:
        for e in S.resolve(P2, n).get('s1', []):
            if e[0] == 'LOOK': gaze_ev.append(dict(t=r3(t0 + e[1] - 0.12), dur=r3(max(0.12, e[2] * 0.5)), yaw=r3(0.45 * e[3].get('yaw', 0.0)), pitch=r3(-0.4 * e[3].get('pitch', 0.0)), src=n))
    gaze_ev.sort(key=lambda g: g['t'])
    # ---- camera: one shot per beat (cut on phrase pauses) + pattern cuts on the anchor word
    shots = []
    for i, b in enumerate(beats):
        cam = D.get('camera_overrides', {}).get(b['beat_id']) or dirb(b).get('camera') or RU['camera_defaults'].get(b['camera_intent'], b['camera_intent'])
        sh = dict(preset=cam, start=cut[i], beat=b['beat_id'], why=f'{b["character_intention"]}/{b["story_role"]}')
        if isinstance(cam, dict): sh.update(cam)
        shots.append(sh)
    for p in patterns:
        pc = RU['patterns'][p['pattern']].get('camera'); pc = RU['camera_defaults'].get(pc, pc)
        if pc:
            tcut = r3(p['anchor']['t'] - (0.05 if p['pattern'] != 'B_DOUBLE_TAKE' else 0.35)); idx = max(j for j, s in enumerate(shots) if s['start'] <= tcut)
            if shots[idx]['preset'] == pc: continue
            if tcut - shots[idx]['start'] < RU['min_shot_s']: shots[idx].update(preset=pc, why=shots[idx]['why'] + f' + {p["pattern"]}')
            else: shots.insert(idx + 1, dict(preset=pc, start=tcut, beat=p['beat'], why=p['pattern'] + ' on "' + p['anchor']['word'] + '"'))
    shots.sort(key=lambda s: s['start'])
    for k, s in enumerate(shots): s['end'] = shots[k + 1]['start'] if k + 1 < len(shots) else dur
    shots = [s for s in shots if s['end'] - s['start'] >= RU['min_shot_s'] - 1e-6 or s is shots[-1]]
    for k, s in enumerate(shots): s['end'] = shots[k + 1]['start'] if k + 1 < len(shots) else dur
    for k, s in enumerate(shots): s['id'] = f'S{k:02d}'
    out = dict(schema='stage4_performance_plan/1', fps=fps, duration=dur, frames=NF, seed=40417,
               narration=dict(source=T['source'], is_real_narration=bool(T.get('is_real_narration')), method=T.get('method'), audio=T.get('audio') or T['source'], audio_sha256=T.get('audio_sha256'), duration=T['duration']),
               inputs={k: hashlib.sha256(json.dumps(v, sort_keys=True).encode()).hexdigest()[:16] for k, v in (('timing', T), ('beats', B), ('registry', R), ('rules', RU), ('direction', D))},
               beats=[{k: b[k] for k in ('beat_id', 'start', 'end', 'narration', 'story_role', 'character_intention', 'emotional_state')} for b in beats],
               patterns=patterns,
               layers=dict(order=['LOCOMOTION', 'STAGE1_BASE', 'STAGE2_GESTURE', 'FACE_EXPRESSION', 'FACE_BLINK', 'FACE_GAZE', 'CAMERA'],
                           ownership={'LOCOMOTION': 'Hips, legs, feet, weight shift, root (approved Loco_IK)', 'STAGE1_BASE': 'breathing + head/neck/spine looks on WALK base',
                                      'STAGE2_GESTURE': 'arms (envelope takeover from loco swing), shoulders, spine accents; never legs/hips',
                                      'FACE_EXPRESSION': 'face morphs (brows, lids shape, cheeks, mouth shapes, jaw capped)', 'FACE_BLINK': 'blink morphs; overrides lid-shape keys while firing',
                                      'FACE_GAZE': 'eye morphs (s3b expression gaze + Stage 4 story gaze, clamped)', 'LIPSYNC': 'RESERVED — not used (no lip-sync)'}),
               locomotion=dict(action='Loco_IK', timeline=loco),
               body=dict(base=RU['body_base'], s1=RU['s1_base'], placements=[dict(preset=n, t=t0) for n, t0 in sorted(place, key=lambda x: x[1])], rejected=rejected),
               face=dict(segments=segs, gaze_events=gaze_ev, constraints=dict(jaw_sustain_max=0.4, jaw_emphatic_max=0.5)),
               camera=dict(width=540, height=960, shots=shots), props=D.get('props', []), log=log)
    return out
if __name__ == '__main__':
    T, B, R, RU, D, O = sys.argv[1:7]
    out = plan(json.load(open(T)), json.load(open(B)), json.load(open(R)), json.load(open(RU)), None if D == '-' else json.load(open(D)))
    json.dump(out, open(O, 'w'), indent=1, sort_keys=True)
    print('PLAN', out['duration'], 's', out['frames'], 'frames;', len(out['body']['placements']), 'gestures;', len(out['face']['segments']), 'face segs;', len(out['camera']['shots']), 'shots')
    for l in out['log']: print(' ', l)
    for r in out['body']['rejected']: print('  rejected:', r['preset'], r['t'], '-', r['reason'][:80])
    for s in out['camera']['shots']: print(' ', s['id'], s['preset'].ljust(20), s['start'], '-', s['end'], s['why'])
    for s in out['face']['segments']: print(' ', s['expr'].ljust(24), s['t'], 'hold', s['hold'], s['why'])

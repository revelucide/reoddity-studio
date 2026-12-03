# MC_01 Stage 4.1 — Module C: performance planner (+ Module D layer/ownership plan). Deterministic: same inputs -> byte-identical plan.
# v4.1 changes (v4.0 frozen in frozen/stage4_approved):
#  * story-aware gesture selection: candidates scored by intention, emotion, comedic role/energy curve, scene context (stimulus side,
#    walking vs standing), with repetition penalties and protected stillness; no per-beat direction file required
#  * anchor policy: only exact / validated / manually corrected word times may drive word-level beats; others fall back to the
#    phrase onset and are flagged (strict mode refuses the plan)
#  * spatial continuity: locomotion is one contiguous window of the approved take (no hidden world-space jumps)
# usage: stage4_performance_planner.py TIMING.json BEATS.json REGISTRY.json RULES.json SCENE.json|- OUT_plan.json [--strict]
import json, sys, hashlib
W = '/home/claude/work'; sys.path[:0] = [f'{W}/s2', f'{W}/stage1_approved', f'{W}/s3b']
import s2_lib as S
P2 = json.load(open(f'{W}/s2/stage2_presets.json')); X3 = json.load(open(f'{W}/s3b/stage3b_expressions.json'))['expressions']
ENGINE_VERSION = '4.1'
r3 = lambda x: round(float(x), 3)
class AnchorUnvalidated(ValueError): pass

def plan(T, B, R, RU, SC=None, strict=False):
    SC = SC or {'props': []}; beats = B['beats']; fps = RU['fps']; log, tflags = [], []
    AP = RU['anchor_policy']; ok_conf = set(AP['word_level_allowed']); stim = SC.get('stimulus_side') if SC.get('props') else None
    def anchor(bi, word, purpose):
        """time of `word` in phrase bi, honouring the anchor policy."""
        ph = T['phrases'][bi]
        for w in ph['words']:
            if w['word'].strip('*.,!?').lower() == word.lower().strip('*.,!?'):
                c = w.get('confidence', 'exact-synthetic')
                if c in ok_conf: return w['start'], c, None
                if strict or AP.get('strict'): raise AnchorUnvalidated(f'"{word}" ({purpose}) has {c} timing: add a correction')
                note = f'"{word}" ({purpose}) timing is {c}: fell back to phrase onset {ph["start"]:.3f}s; correct it to restore word-level sync'
                tflags.append(dict(word=word, phrase=bi, purpose=purpose, confidence=c, used='phrase-onset', t=ph['start'])); return ph['start'], 'phrase-fallback', note
        raise KeyError(f'word {word!r} not in phrase {bi}')
    # ---- cut points: midpoint of the pause before each beat
    cut = [0.0] + [r3((beats[i - 1]['end'] + beats[i]['start']) / 2) for i in range(1, len(beats))]
    # ---- locomotion: ONE contiguous window of the approved take (continuity), then hold / turn
    LC = RU['loco_clips']; loco = []; first_still = next(i for i, b in enumerate(beats) if b['character_intention'] != 'move')
    t_settled = beats[first_still]['start'] + RU['settle_margin_s'] if first_still > 0 else 0.0
    end = LC['APPROACH_TAIL']['end']; n = int(round(t_settled * fps)); start = end - n
    if n > 0:
        if start < LC['APPROACH_TAIL']['min_start']:                   # story needs more walking than the take has: open on its standing start
            pre = LC['APPROACH_TAIL']['min_start'] - start; loco.append(dict(clip='HOLD', out=[0, pre], mode='hold', loco=[0, 0])); start = 0
            log.append(f'loco: opening hold on approved standing frame 0 for {pre} frames')
        o0 = loco[-1]['out'][1] if loco else 0
        loco.append(dict(clip='APPROACH_TAIL', out=[o0, o0 + end - start], mode='play', loco=[start, end]))
        log.append(f'loco: approved take {start}-{end} played continuously, settled at {(o0 + end - start) / fps:.2f}s')
    nh = loco[-1]['out'][1] if loco else 0; hold_f = end
    leave = [(i, b) for i, b in enumerate(beats) if b['character_intention'] == 'leave']
    if leave:
        i, b = leave[0]; lw = b.get('action_word') or b['narration'].split()[0]
        tl, conf, note = anchor(i, lw, 'leave/turn'); nl = int(round(tl * fps))
        if note: log.append(note)
        loco.append(dict(clip='HOLD', out=[nh, nl], mode='hold', loco=[hold_f, hold_f]))
        fa, fb = LC['TURN_LEAVE']['frames']; assert fa == hold_f
        loco.append(dict(clip='TURN_LEAVE', out=[nl, nl + fb - fa], mode='play', loco=[fa, fb], anchor=dict(word=lw, t=r3(tl), confidence=conf)))
        nh = nl + fb - fa; hold_f = fb
    moving = lambda t: any(s['mode'] == 'play' and s['out'][0] / fps <= t < s['out'][1] / fps for s in loco)
    # ---- comedic patterns from story structure (no per-story direction)
    patterns, faces, place, rejected, choices = [], [], [], [], []
    def add_face(expr, t0, why, anchor_=None): faces.append(dict(expr=expr, t=r3(max(0.0, t0)), why=why, anchor=anchor_))
    def try_body(name, t0, why):
        try:
            S.build_clip(P2, 1, 30.0, sorted(place + [(name, t0)], key=lambda x: x[1]), RU['s1_base'], base=RU['body_base'])
            place.append((name, r3(t0))); log.append(f'body {name} @{t0:.2f} ({why})'); return True
        except S.RejectedCombination as e:
            rejected.append(dict(preset=name, t=r3(t0), reason=str(e))); return False
    EF = RU['emotion_face']; add_face(RU['face_default'], 0.0, 'neutral intro')
    still_after = -1; used = []
    for i, b in enumerate(beats):
        bid, role, inten = b['beat_id'], b['story_role'], b['character_intention']; emph = [w['word'] for w in b['emphasis_words']]
        nxt = beats[i + 1] if i + 1 < len(beats) else None; prev = beats[i - 1] if i else None
        # ---- patterns
        if inten == 'observe' and nxt and nxt['story_role'] == 'reveal/punchline' and stim and len(nxt['emphasis_words']) >= 2:
            pw = nxt['emphasis_words'][0]['word']; tw, c, note = anchor(i + 1, pw, 'double-take snap')
            spec = RU['patterns']['B_DOUBLE_TAKE']
            if try_body(spec['body'], tw - spec['snap_offset'], f'{bid} setup glance -> snap on "{pw}"'):
                used.append(spec['body']); patterns.append(dict(pattern='B_DOUBLE_TAKE', beat=bid, anchor=dict(word=pw, t=r3(tw), confidence=c)))
                add_face(RU['face_default'], b['start'], f'{bid} observe'); add_face(RU['patterns']['B_DOUBLE_TAKE']['face_on_snap'], tw - 0.2, f'double-take snap on "{pw}"', dict(word=pw, t=r3(tw), confidence=c))
            continue
        if role == 'reveal/punchline':
            w2 = emph[-1] if emph else b['narration'].split()[0]; tw, c, note = anchor(i, w2, 'punchline reaction')
            pat = 'F_EXAGGERATED_SURPRISE' if b['emotional_state'] in ('surprised', 'shocked') and len(emph) >= 2 else 'C_SUDDEN_REALIZATION'
            spec = RU['patterns'][pat]; add_face(spec['face'], tw - 0.08, f'{bid} {pat} on "{w2}"', dict(word=w2, t=r3(tw), confidence=c))
            patterns.append(dict(pattern=pat, beat=bid, anchor=dict(word=w2, t=r3(tw), confidence=c))); still_after = i + RU['stillness']['after_punchline_beats']
            if not any(p['pattern'] == 'B_DOUBLE_TAKE' for p in patterns):
                choices.append(select_gesture(RU, b, i, tw - 0.1, used, place, moving, stim, try_body, forced_tags=['react']))
            continue
        if inten == 'hold':
            w = b.get('action_word') or b['narration'].split()[0]; tw, c, note = anchor(i, w, 'deadpan hold')
            add_face(RU['patterns']['A_DEADPAN']['face'], tw - 0.5, f'{bid} deadpan hold from "{w}"', dict(word=w, t=r3(tw), confidence=c))
            patterns.append(dict(pattern='A_DEADPAN', beat=bid, anchor=dict(word=w, t=r3(tw), confidence=c), hold_s=r3((nxt['start'] if nxt else T['duration']) - tw)))
            choices.append(dict(beat=bid, chose=None, why='protected stillness (deadpan hold)')); continue
        # ---- faces
        if role == 'setup': pass                                        # neutral intro (already placed)
        elif inten == 'leave':
            if prev and prev['character_intention'] in ('think', 'hold') and b['pause_before'] >= 0.4:
                add_face(RU['patterns']['E_AWKWARD_PAUSE']['face'], b['start'] - 0.1, f'{bid} awkward beat before resolving')
                patterns.append(dict(pattern='E_AWKWARD_PAUSE', beat=bid, anchor=dict(word=b['narration'].split()[0], t=r3(b['start']), confidence='phrase')))
            w = b.get('action_word'); tw, c, note = anchor(i, w, 'recovery face')
            add_face(EF.get('confident' if b['emotional_state'] in ('sarcastic', 'confident') else b['emotional_state'], 'EXP_03_SARCASTIC_SMIRK'), tw + 0.3, f'{bid} recovery after "{w}"', dict(word=w, t=r3(tw), confidence=c))
        elif b.get('emotion_word') and b['emotional_state'] not in ('observant', 'neutral', 'surprised'):
            tw, c, note = anchor(i, b['emotion_word'], f'{b["emotional_state"]} face'); add_face(EF[b['emotional_state']], tw - 0.2, f'{bid} {b["emotional_state"]} on "{b["emotion_word"]}"', dict(word=b['emotion_word'], t=r3(tw), confidence=c))
        elif inten == 'observe': add_face(RU['face_default'], b['start'], f'{bid} observe')
        else: add_face(EF.get(b['emotional_state'], RU['face_default']), b['start'] - 0.1, f'{bid} {b["emotional_state"]}')
        # ---- gesture (or deliberate stillness)
        if i <= still_after: choices.append(dict(beat=bid, chose=None, why='protected stillness after the punchline')); continue
        if inten == 'leave':
            w = b.get('emotion_word') or b.get('action_word'); tw, c, note = anchor(i, w, 'payoff gesture')
            choices.append(select_gesture(RU, b, i, tw - 0.15, used, place, moving, stim, try_body))
        else: choices.append(select_gesture(RU, b, i, b['start'] - 0.2, used, place, moving, stim, try_body))
    # ---- duration
    end_g = max([t0 + P2['presets'][n]['length'] for n, t0 in place] + [0])
    dur = r3(min(max(T['duration'], nh / fps, end_g) + RU['tail_s'], 20.0)); NF = int(round(dur * fps))
    if loco and loco[-1]['out'][1] < NF: loco.append(dict(clip='HOLD', out=[loco[-1]['out'][1], NF], mode='hold', loco=[hold_f, hold_f]))
    # ---- face segments (complementary crossfades)
    faces.sort(key=lambda f: f['t']); dedup = []
    for f in faces:
        if dedup and dedup[-1]['expr'] == f['expr']: continue
        dedup.append(f)
    segs = []
    for k, f in enumerate(dedup):
        on = X3[f['expr']]['onset']; s = dict(expr=f['expr'], t=f['t'], onset_s=on, why=f['why'], anchor=f['anchor'])
        if k + 1 < len(dedup): nx = dedup[k + 1]; s.update(hold=r3(max(0.2, nx['t'] - f['t'] - on)), release_s=X3[nx['expr']]['onset'], release=True)
        else: s.update(hold=r3(dur - f['t'] - on), release=False)
        segs.append(s)
    gaze_ev = []
    for n, t0 in place:
        for e in S.resolve(P2, n).get('s1', []):
            if e[0] == 'LOOK': gaze_ev.append(dict(t=r3(t0 + e[1] - 0.12), dur=r3(max(0.12, e[2] * 0.5)), yaw=r3(0.45 * e[3].get('yaw', 0.0)), pitch=r3(-0.4 * e[3].get('pitch', 0.0)), src=n))
    gaze_ev.sort(key=lambda g: g['t'])
    # ---- camera proposal (Module E resolves readability + continuity against the real character states before compiling)
    CD = RU['camera_defaults']; shots = []
    for i, b in enumerate(beats):
        mid = (b['start'] + b['end']) / 2
        cam = 'establishing_pan' if (b['story_role'] == 'setup' and moving(mid)) else ('lateral_tracking' if moving(mid) else CD.get(b['camera_intent'], b['camera_intent']))
        if b['character_intention'] == 'think': cam = 'slow_push_in'                 # thinking reads best as a slow push toward the face
        if b['character_intention'] == 'leave': cam = 'medium_full'                  # payoff gesture needs both arms in frame
        shots.append(dict(preset=cam, start=cut[i], beat=b['beat_id'], why=f'{b["character_intention"]}/{b["story_role"]}'))
    for p in patterns:
        pc = RU['patterns'][p['pattern']].get('camera'); pc = CD.get(pc, pc)
        if not pc: continue
        tcut = r3(p['anchor']['t'] - (0.35 if p['pattern'] == 'B_DOUBLE_TAKE' else 0.05)); idx = max(j for j, s in enumerate(shots) if s['start'] <= tcut)
        if shots[idx]['preset'] == pc: continue
        if tcut - shots[idx]['start'] < RU['min_shot_s']: shots[idx].update(preset=pc, why=shots[idx]['why'] + f' + {p["pattern"]}')
        else: shots.insert(idx + 1, dict(preset=pc, start=tcut, beat=p['beat'], why=p['pattern'] + ' on "' + p['anchor']['word'] + '"'))
    shots.sort(key=lambda s: s['start'])
    for k, s in enumerate(shots): s['end'] = shots[k + 1]['start'] if k + 1 < len(shots) else dur
    shots = [s for s in shots if s['end'] - s['start'] >= RU['min_shot_s'] - 1e-6 or s is shots[-1]]
    for k, s in enumerate(shots): s['end'] = shots[k + 1]['start'] if k + 1 < len(shots) else dur; s['id'] = f'S{k:02d}'
    D_in = dict(timing=T, beats=B, registry=R, rules=RU, scene=SC)
    return dict(schema='stage4_performance_plan/1', engine_version=ENGINE_VERSION, fps=fps, duration=dur, frames=NF, seed=40417,
                narration=dict(source=T['source'], is_real_narration=bool(T.get('is_real_narration')), method=T.get('method'), audio=T.get('audio') or T['source'], audio_sha256=T.get('audio_sha256'), duration=T['duration']),
                inputs={k: hashlib.sha256(json.dumps(v, sort_keys=True).encode()).hexdigest()[:16] for k, v in D_in.items()},
                beats=[{k: b[k] for k in ('beat_id', 'start', 'end', 'narration', 'story_role', 'character_intention', 'emotional_state')} for b in beats],
                patterns=patterns, timing_flags=tflags, gesture_choices=choices,
                layers=dict(order=['LOCOMOTION', 'STAGE1_BASE', 'STAGE2_GESTURE', 'FACE_EXPRESSION', 'FACE_BLINK', 'FACE_GAZE', 'CAMERA'],
                            ownership={'LOCOMOTION': 'Hips, legs, feet, weight shift, root (approved Loco_IK, one contiguous window)', 'STAGE1_BASE': 'breathing + head/neck/spine looks on WALK base',
                                       'STAGE2_GESTURE': 'arms (envelope takeover from loco swing), shoulders, spine accents; never legs/hips',
                                       'FACE_EXPRESSION': 'face morphs (brows, lids shape, cheeks, mouth shapes, jaw capped)', 'FACE_BLINK': 'blink morphs; overrides lid-shape keys while firing',
                                       'FACE_GAZE': 'eye morphs (s3b expression gaze + Stage 4 story gaze, clamped)', 'LIPSYNC': 'RESERVED — not used (no lip-sync)'}),
                locomotion=dict(action='Loco_IK', timeline=loco),
                body=dict(base=RU['body_base'], s1=RU['s1_base'], placements=[dict(preset=n, t=t0) for n, t0 in sorted(place, key=lambda x: x[1])], rejected=rejected),
                face=dict(segments=segs, gaze_events=gaze_ev, constraints=dict(jaw_sustain_max=0.4, jaw_emphatic_max=0.5)),
                camera=dict(width=540, height=960, shots=shots, resolved=False), props=SC.get('props', []), log=log)

def select_gesture(RU, b, i, t0, used, place, moving, stim, try_body, forced_tags=None):
    """score every approved Stage 2 gesture for this beat; stillness wins unless a gesture clearly serves the story."""
    GT = RU['gesture_tags']; want = set(forced_tags or RU['intention_tags'].get(b['character_intention'], [])) | {b['emotional_state']}
    target = RU['role_energy'].get(b['story_role'], 1); rp = RU['repeat_penalty']; fam = lambda n: P2['presets'][n].get('family', n.split('_')[0])
    walking = moving(t0) or moving(t0 + 1.0); scored = []
    if b['character_intention'] in RU['stillness']['intentions'] and not forced_tags:
        return dict(beat=b['beat_id'], chose=None, why=f'stillness: intention "{b["character_intention"]}" keeps approved walk/idle arms')
    for n, g in sorted(GT.items()):
        if n not in P2['presets']: continue
        sc = 3.0 * len(want & set(g['tags'])) - abs(g['energy'] - target)
        if g.get('needs') == 'stimulus' and not stim: continue
        if g.get('side') and stim and g['side'] != stim: sc -= 2
        if walking and g['energy'] >= 3: sc -= 2                          # big gestures read badly mid-stride
        if n in used: sc -= rp['same_preset']
        if any(fam(n) == fam(u) for u in used[-2:]): sc -= rp['same_family_recent']
        scored.append((round(sc, 2), n))
    scored.sort(key=lambda x: (-x[0], x[1])); top = [(s, n) for s, n in scored[:3]]
    for s, n in scored:
        if s < RU['gesture_min_score']: break
        if try_body(n, t0, f'{b["beat_id"]} score {s}'):
            used.append(n); return dict(beat=b['beat_id'], chose=n, score=s, top3=top, wanted=sorted(want), energy_target=target)
    return dict(beat=b['beat_id'], chose=None, why='no gesture scored above threshold (stillness preferred)', top3=top, wanted=sorted(want))

if __name__ == '__main__':
    T, B, R, RU, SCF, O = sys.argv[1:7]; strict = '--strict' in sys.argv
    try: out = plan(json.load(open(T)), json.load(open(B)), json.load(open(R)), json.load(open(RU)), None if SCF == '-' else json.load(open(SCF)), strict)
    except AnchorUnvalidated as e: print('PLAN BLOCKED:', e); sys.exit(2)
    json.dump(out, open(O, 'w'), indent=1, sort_keys=True)
    print('PLAN', out['duration'], 's', out['frames'], 'frames;', len(out['body']['placements']), 'gestures;', len(out['face']['segments']), 'face segs;', len(out['camera']['shots']), 'shots')
    for l in out['log']: print(' ', l)
    for c in out['gesture_choices']: print('  gesture', c['beat'], c.get('chose'), c.get('score', ''), c.get('why', ''), c.get('top3', ''))
    for f in out['timing_flags']: print('  TIMING FLAG', f)
    for s in out['camera']['shots']: print(' ', s['id'], s['preset'].ljust(20), s['start'], '-', s['end'], s['why'])
    for s in out['face']['segments']: print(' ', s['expr'].ljust(24), s['t'], 'hold', s['hold'], s['why'])

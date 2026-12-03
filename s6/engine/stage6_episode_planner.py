# MC_01 Stage 6 — Module B/C: script parsing, narration alignment (Stage 4.1 engine), scene windows, per-scene story analysis and
# performance plans (Stage 4.1 analyzer + planner, called as libraries, never edited).
# The supplied narration is the timing authority. Phrase timing drives scenes and movement; only validated/manual word times may drive
# punchlines, reactions, reveals and word captions. Unverified mandatory anchors block the final release (never the engineering preview).
import os, sys, json, re, copy
W = '/home/claude/work'; sys.path[:0] = [f'{W}/s41', f'{W}/s5']
import stage4_narration_timing as NA, stage4_story_analyzer as AN, stage4_performance_planner as PL
RU = json.load(open(f'{W}/s41/stage4_planner_rules.json')); REG = json.load(open(f'{W}/s41/stage4_asset_registry.json')); LEX = json.load(open(f'{W}/s5/stage5_lexicon.json'))
WORD_OK = set(RU['anchor_policy']['word_level_allowed'])
def parse_script(path):
    """phrases (Stage 4.1 parser) + scene markers '## SCENE <id> <env> <transition>' assigning phrase ranges."""
    rows = NA.parse(path); scenes = []; k = 0
    for ln in open(path, encoding='utf-8'):
        s = ln.strip()
        m = re.match(r'^##\s*SCENE\s+(\S+)\s+(\S+)\s+(\S+)', s)
        if m: scenes.append(dict(id=m.group(1), environment=m.group(2), transition_in=m.group(3), first=k)); continue
        if s and not s.startswith('#'): k += 1
    if not scenes: raise ValueError('script has no "## SCENE" markers')
    for i, sc in enumerate(scenes): sc['last'] = (scenes[i + 1]['first'] if i + 1 < len(scenes) else len(rows)) - 1
    bad = [sc['id'] for sc in scenes if sc['last'] < sc['first']]
    if bad: raise ValueError(f'scenes without phrases: {bad}')
    return dict(phrases=rows, scenes=scenes)
def align(ep, epdir, out_json):
    """real narration -> Stage 4.1 'force' (HMM + DTW cross-check, corrections win); fixture -> Stage 4.1 'synth' (labelled TEST)."""
    script = f"{epdir}/{ep['inputs']['script']}"
    if ep['inputs']['narration']:
        corr = ep['inputs'].get('corrections'); corr = f'{epdir}/{corr}' if corr and os.path.exists(f'{epdir}/{corr}') else None
        NA.force(f"{epdir}/{ep['inputs']['narration']}", script, out_json, *( [corr] if corr else [] )); audio = f"{epdir}/{ep['inputs']['narration']}"
    else:
        if not ep['approvals'].get('fixture'): raise ValueError('no narration supplied and episode is not an engineering fixture')
        audio = f'{epdir}/audio/narration_SYNTHETIC_TEST.wav'; os.makedirs(os.path.dirname(audio), exist_ok=True); NA.synth(script, audio, out_json)
    T = json.load(open(out_json)); return T, audio
def anchor_report(ep, T, parsed):
    """mandatory anchors = declared punchlines + every *emphasised* word in the script. Each must carry a word-level-allowed confidence."""
    req = [dict(p) for p in ep.get('punchlines', [])]
    for i, r in enumerate(parsed['phrases']):
        for j in r['emphasis']:
            w = r['words'][j]
            if not any(q['phrase'] == i and q['word'].lower() == w.lower() for q in req): req.append(dict(phrase=i, word=w, role='emphasis'))
    out = []
    for q in req:
        ph = T['phrases'][q['phrase']]; hit = next((w for w in ph['words'] if NA.norm_word(w['word']) == NA.norm_word(q['word'])), None)
        conf = hit.get('confidence') if hit else 'missing'
        out.append(dict(q, start=hit['start'] if hit else None, confidence=conf, verified=conf in WORD_OK, synthetic=conf == 'exact-synthetic'))
    return dict(required=len(out), verified=sum(o['verified'] for o in out), unverified=[o for o in out if not o['verified']], anchors=out,
                word_level_allowed=sorted(WORD_OK), real_narration=bool(T.get('is_real_narration')))
def scene_windows(T, parsed, lead_s=0.25):
    """scene k spans [cut_k, cut_k+1). A cut sits in the pause before the next scene's first phrase: midpoint, but >= lead_s before it."""
    P = T['phrases']; cuts = [0.0]
    for sc in parsed['scenes'][1:]:
        a = P[sc['first'] - 1]['end']; b = P[sc['first']]['start']; c = max(a, min((a + b) / 2, b - lead_s))
        cuts.append(round(round(c * 30) / 30, 4))                     # cuts land on frame boundaries (30 fps)
    cuts.append(round(round(T['duration'] * 30) / 30, 4)); return [dict(id=sc['id'], t0=cuts[i], t1=cuts[i + 1], first=sc['first'], last=sc['last']) for i, sc in enumerate(parsed['scenes'])]
def local_timing(T, w):
    t0 = w['t0']; L = {k: v for k, v in T.items() if k not in ('phrases', 'pauses')}; L['phrases'] = []
    for i, p in enumerate(T['phrases'][w['first']:w['last'] + 1]):
        q = copy.deepcopy(p); q['id'] = i; q['start'] = round(p['start'] - t0, 3); q['end'] = round(p['end'] - t0, 3)
        for x in q['words']: x['start'] = round(x['start'] - t0, 3); x['end'] = round(x['end'] - t0, 3)
        L['phrases'].append(q)
    L['pauses'] = [dict(p, after_phrase=p['after_phrase'] - w['first'], start=round(p['start'] - t0, 3), end=round(p['end'] - t0, 3))
                   for p in T.get('pauses', []) if w['first'] <= p['after_phrase'] < w['last']]
    L['duration'] = round((round(w['t1'] * 30) - round(t0 * 30)) / 30, 4); L['episode_offset_s'] = t0; L['scene_phrases'] = [w['first'], w['last']]; return L
def scene_context(scene, env, stimulus_side=None):
    """Stage 4.1 planner scene context: the stimulus prop (if any) and the side it is on at the stop mark."""
    st = scene.get('stimulus')
    if not st: return {'props': []}
    pr = next(p for p in env['props'] if p['id'] == st['prop'])
    return {'props': [dict(id=pr['id'], type='sign' if pr.get('text') else 'object', text=(pr.get('text') or {}).get('lines', []), anchor='standing_hold', side=stimulus_side or 'left')],
            'stimulus_side': stimulus_side or 'left'}
def plan_scene(L, SC, strict=False):
    B = AN.analyze(L, LEX, REG); P = PL.plan(L, B, REG, RU, SC, strict); return B, P

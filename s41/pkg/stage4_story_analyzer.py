# MC_01 Stage 4 — Module A: story analyzer. Deterministic, one compact pass over the timed narration (no story hardcoded).
# Produces structured performance beats: id, start/end, narration, story action, emotional state, intention, emphasis, camera intent,
# story role (setup / development / reveal / punchline / payoff / transition) and suggested approved assets.
# v4.1: also reports the word where each matched action/emotion begins (anchor candidates for the planner).
# usage: stage4_story_analyzer.py TIMING.json LEXICON.json REGISTRY.json OUT_beats.json
import json, sys, re
def find(text, table):
    t = ' ' + text.lower() + ' '; hits = []
    for tag, words in table.items():
        for w in words:
            m = re.search(r'(?<![a-z])' + re.escape(w) + r'(?![a-z])', t)
            if m: hits.append((tag, w, len(t[:m.start()].split()))); break         # (tag, matched phrase, index of its first word)
    return sorted(hits, key=lambda h: h[2])
SUGGEST = {  # intention -> approved asset families (planner makes the final choice)
    'introduce': dict(face=['EXP_01_NEUTRAL'], body=['IDLE_NEUTRAL']), 'move': dict(face=['EXP_01_NEUTRAL'], body=['locomotion']),
    'observe': dict(face=['EXP_01_NEUTRAL'], body=['LOOK']), 'react': dict(face=['EXP_05_DISBELIEF', 'EXP_08_SHOCKED'], body=['SURPRISE_SMALL', 'COMEDY_DOUBLE_TAKE']),
    'hold': dict(face=['EXP_02_DEADPAN'], body=['stillness']), 'think': dict(face=['EXP_04_CONFUSED'], body=['LOOK', 'CONFUSED_SMALL']),
    'gesture': dict(face=['EXP_03_SARCASTIC_SMIRK'], body=['SARC_SHRUG_SMALL']), 'leave': dict(face=['EXP_10_AWKWARD', 'EXP_03_SARCASTIC_SMIRK'], body=['locomotion turn'])}
def analyze(timing, lex, reg):
    beats = []; n = len(timing['phrases'])
    for i, p in enumerate(timing['phrases']):
        text = p['text']; words = text.split(); acts = find(text, lex['actions']); emos = find(text, lex['emotions'])
        first = words[0].lower().strip(',.') if words else ''
        trans = first in lex['transitions']
        act = acts[0][0] if acts else None
        role = 'setup' if i == 0 else 'payoff' if i == n - 1 else 'development'
        emph = [w for w in p['words'] if w.get('emphasis')]
        pause_before = round(p['start'] - timing['phrases'][i - 1]['end'], 3) if i else 0.0
        if len(re.sub(r'[^a-z ]', '', text.lower()).split()) <= lex['reveal_max_words'] and (emph or pause_before >= 0.6) and i not in (0, n - 1) and act is None:
            role = 'reveal/punchline'
        intention = {'walk': 'move', 'stop': 'move', 'turn_leave': 'leave', 'look': 'observe', 'stare': 'hold', 'think': 'think', 'shrug': 'gesture', 'laugh': 'react'}.get(act)
        if role == 'reveal/punchline': intention = 'react'
        if intention is None: intention = 'introduce' if i == 0 else 'gesture'
        emotion = emos[0][0] if emos else ('neutral' if i == 0 else 'observant')
        W = text.split(); wd = lambda h: W[h[2]].strip('.,!?*') if h and h[2] < len(W) else None
        b = dict(action_word=wd(acts[0]) if acts else None, emotion_word=wd(emos[0]) if emos else None, beat_id=f'B{i:02d}', start=p['start'], end=p['end'], narration=text, story_action=act or 'none', story_role=role,
                 transition_word=first if trans else None, emotional_state=emotion, character_intention=intention,
                 emphasis_words=[dict(word=w['word'], start=w['start'], confidence=w.get('confidence')) for w in emph],
                 pause_before=pause_before, pause_after=round((timing['phrases'][i + 1]['start'] if i + 1 < n else timing['duration']) - p['end'], 3),
                 camera_intent=lex['camera_by_intention'][intention], suggested_assets=SUGGEST[intention],
                 timing_confidence=p.get('confidence', 'exact' if not timing.get('flags') else 'check'))
        beats.append(b)
    return dict(source=timing['source'], narration_is_real=timing.get('is_real_narration'), duration=timing['duration'], beats=beats,
                twists=[b['beat_id'] for b in beats if b['story_role'] == 'reveal/punchline'], payoff=beats[-1]['beat_id'] if beats else None)
if __name__ == '__main__':
    T, L, R, O = sys.argv[1:5]
    out = analyze(json.load(open(T)), json.load(open(L)), json.load(open(R))); json.dump(out, open(O, 'w'), indent=1)
    for b in out['beats']: print(b['beat_id'], f"{b['start']:5.2f}-{b['end']:5.2f}", b['story_role'][:10].ljust(10), b['character_intention'].ljust(9), b['emotional_state'].ljust(10), b['camera_intent'].ljust(18), '|', b['narration'])

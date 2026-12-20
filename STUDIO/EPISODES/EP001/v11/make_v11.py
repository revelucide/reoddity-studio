"""EP001 config v11 = v10 + owner O29/O30 (2026-12-20): narration gap after "his hobbies," (158 frames), JOE_DANCE_REF_01 fills SC4 after
"hobbies," (living room, standing, full-body front camera, one shot), reference audio under the dance only; the sofa gaming shot and its
controller grip are dropped (no sofa shot left); SC7 briefcase carry stays."""
import json, sys
src, gap_report, out = sys.argv[1:4]; e = json.load(open(src)); G = json.load(open(gap_report))
e['inputs'] = dict(script='inputs/script_dance_gap.txt', narration='inputs/narration_dance_gap.wav', corrections='inputs/corrections_dance_gap.json')
e['narration_gap'] = dict(after_phrase=12, start_s=G['cut_s'], frames=G['gap_frames'], report='inputs/narration_dance_gap_report.json',
                          music=dict(file='inputs/dance_music_JOE_DANCE_REF_01.wav', sha256='2f2bfcd691b851789cd6cbec9fb83bd6073b31459cb31721c4e646f5d9ceb011',
                                     source_sha256='05a892783245ff396adcafcb0cce9ec82f8d5f785826958b997683dca1a58636', fade_ms=20, below_narration_lu=3.0))
for s in e['scenes']:
    if s['id'] != 'SC4': continue
    s.pop('hold_pose', None)
    s['marks'] = dict(s.get('marks', {}), dance_spot=[1.4, -1.3])
    s['start'] = dict(mark='dance_spot', heading=-90)
    s['dance'] = dict(motion='JOE_DANCE_REF_01', file='inputs/JOE_DANCE_REF_01.motion.json', sha256='3ab4aeebe43b4b845789b4fc8505ad8e8698baef65a77f6a00e68fe3ae627812',
                      approval='owner O27 2026-12-20')
    s['directed'] = dict(shots=[dict(id='S21', start=0.0, end=6.2333, preset='full_body_wide', why='full body, front: his hobbies, + the dance', az=0)],
                         body=[], face=[dict(expr='EXP_01_NEUTRAL', t=0.0, why='S21 full body: face too small to read an expression (readability gate)')], gaze=[])
# the narration gap moves the SC4/SC5 cut to the dance's end ("and" now opens SC5) and the SC5/SC6 cut one frame earlier: the last shot of
# SC5 and SC6 runs to the new scene end (planner windows 1.7667 s and 3.4667 s)
for s in e['scenes']:
    if s['id'] in ('SC5', 'SC6'): s['directed']['shots'][-1]['end'] = {'SC5': 1.7667, 'SC6': 3.4667}[s['id']]
e['_notes'] = (e['_notes'] if isinstance(e['_notes'], list) else [e['_notes']]) + ['v11: O29 dance in SC4 after "his hobbies," with music under it; narration gap 158 frames; controller grip dropped (no sofa shot)']
json.dump(e, open(out, 'w'), indent=1)

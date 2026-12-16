#!/usr/bin/env python3
"""Unit tests for the C1 directed shot list (s6/engine/stage6_directed.py). Pure python: no Blender.
usage: python3 tests/stage6_directed/test_directed.py"""
import os, sys, json, copy
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); sys.path.insert(0, os.path.join(R, 's6', 'engine'))
import stage6_directed as D
P2 = json.load(open(os.path.join(R, 's2', 'stage2_presets.json'))); X3 = json.load(open(os.path.join(R, 's3b', 'stage3b_expressions.json')))
PRESETS = {'full_body_wide', 'medium_full', 'waist_up', 'medium_close_up', 'facial_close_up', 'three_quarter', 'side_profile', 'slow_push_in',
           'quick_reaction_zoom', 'static_deadpan_hold', 'lateral_tracking', 'establishing_pan', 'reveal'}
ENV = dict(props=[dict(id='chair', anchors=dict(look_at=[1.0, 1.65, 0.6])), dict(id='window_N1', anchors=dict(look_at=[0.8, 2.45, 1.75]))])
def plan(dur=10.0): return dict(duration=dur, camera=dict(shots=[]), body=dict(placements=[], rejected=[], s1=[]), face=dict(segments=[], gaze_events=[]), stage6=dict(inserts=[{'phrase': 1}]))
def scene(**d): return dict(id='SCX', viewpoints=dict(vp_a=[0, -2, 2]), directed=d)
SH = [dict(id='S01', start=0, end=2.5, preset='env_establishing', viewpoint='vp_a'), dict(id='S02', start=2.5, end=4.0, preset='waist_up', az=30),
      dict(id='S03', start=4.0, end=6.0, preset='prop_insert', prop='chair', anchor='look_at', framing_m=1.0), dict(id='S04', start=6.0, end=10.0, preset='medium_close_up')]
fails = 0
def check(name, ok, info=''):
    global fails; fails += not ok; print(('PASS' if ok else 'FAIL'), name, info)
def rejects(name, **d):
    try: D.apply(plan(), scene(**d), PRESETS, P2, X3, ENV); check(name, False, 'accepted')
    except D.DirectedRejected as e: check(name, True, str(e)[:90])
# happy path
P = plan(); rep = D.apply(P, scene(shots=SH, body=[dict(preset='TALK_EXPLAIN_SMALL', t=2.5)], face=[dict(expr='EXP_04_CONFUSED', t=2.5), dict(expr='EXP_08_SHOCKED', peak_at=7.0)],
                                   gaze=[dict(t=6.1, yaw=0, pitch=8)]), PRESETS, P2, X3, ENV)
cs = P['camera']['shots']
check('character shots tile 0..duration with the insert carried by the shot before it', [round(s['start'], 3) for s in cs] == [0, 2.5, 6.0] and cs[1]['end'] == 6.0 and cs[-1]['end'] == 10.0, [(s['preset'], s['start'], s['end']) for s in cs])
check('insert becomes an exact directed window; phrase inserts are cleared', P['stage6']['directed_inserts'] == [dict(id='S03', prop='chair', anchor='look_at', t0=4.0, t1=6.0, framing_m=1.0)] and P['stage6']['inserts'] == [])
check('az and viewpoint survive', cs[1]['az'] == 30 and cs[0]['viewpoint'] == 'vp_a')
check('body placements replaced', P['body']['placements'] == [dict(preset='TALK_EXPLAIN_SMALL', t=2.5)])
seg = P['face']['segments']; sh = next(s for s in seg if s['expr'] == 'EXP_08_SHOCKED')
check('neutral fill at 0 and peak_at puts the end of the onset on the anchor', seg[0]['expr'] == 'EXP_01_NEUTRAL' and abs(sh['t'] + sh['onset_s'] - 7.0) < 1e-6 and sh['anchor']['confidence'] == 'manual', [(s['expr'], s['t'], s['onset_s']) for s in seg])
check('holds end before the next expression starts (release fits)', all(a['t'] + a['onset_s'] + a['hold'] + a['release_s'] <= b['t'] + 1e-6 for a, b in zip(seg, seg[1:])))
check('gaze events set', P['face']['gaze_events'] == [dict(t=6.1, yaw=0, pitch=8, dur=0.35, src='directed')])
check('report counts', rep['shots'] == 3 and rep['inserts'] == 1 and rep['body'] == 1, rep)
# clip longer than its shot: allowed (continuous take), but reported
P = plan(); rep = D.apply(P, scene(shots=SH, body=[dict(preset='TALK_EXPLAIN_TWO_HAND', t=2.6)]), PRESETS, P2, X3, ENV)
check('clip spilling past its shot is reported', any('spills' in n for n in rep['notes']), rep['notes'])
# rejections
rejects('gap between shots is rejected', shots=[dict(SH[0], end=2.0)] + SH[1:])
rejects('shots that stop short of the scene end are rejected', shots=SH[:-1] + [dict(SH[-1], end=9.0)])
rejects('shot under 0.6 s is rejected', shots=[SH[0], dict(SH[1], end=2.9), dict(SH[2], start=2.9)] + SH[3:])
rejects('unknown preset is rejected', shots=SH[:1] + [dict(SH[1], preset='dutch_angle')] + SH[2:])
rejects('undeclared viewpoint is rejected', shots=[dict(SH[0], viewpoint='nowhere')] + SH[1:])
rejects('insert on a prop not in the room is rejected', shots=SH[:2] + [dict(SH[2], prop='calendar')] + SH[3:])
rejects('insert on a missing anchor is rejected', shots=SH[:2] + [dict(SH[2], anchor='stand_on')] + SH[3:])
rejects('unknown Stage 2 preset is rejected', shots=SH, body=[dict(preset='FINGER_POINT', t=1.0)])
rejects('clip running past the scene end is rejected', shots=SH, body=[dict(preset='CONFUSED_LOOKAROUND', t=7.0)])
rejects('two gestures sharing the arm channels are rejected', shots=SH, body=[dict(preset='SARC_SHRUG_SMALL', t=1.0), dict(preset='CONFUSED_SMALL', t=2.0)])
rejects('unknown expression is rejected', shots=SH, face=[dict(expr='EXP_99_SMUG', t=1.0)])
rejects('expressions too close to fit onset + release are rejected', shots=SH, face=[dict(expr='EXP_04_CONFUSED', t=1.0), dict(expr='EXP_08_SHOCKED', t=1.3)])
rejects('gaze outside the locked range is rejected', shots=SH, gaze=[dict(t=1.0, yaw=20, pitch=0)])
# library expressions: limits re-checked, never shadow an approved Stage 3B id
morphs = {k for v in X3['expressions'].values() for k in v.get('keys', {})}
ok = dict(intent='t', keys=dict(SMILE_L=0.5, SMILE_R=0.5), onset=0.4, hold=1.0, release=0.4)
check('a library expression inside the limits passes', D.check_expression('LIB_OK', ok, morphs) == [])
check('sustained jaw over 0.4 fails', D.check_expression('LIB_JAW', dict(ok, keys=dict(JAW_OPEN=0.45)), morphs) != [])
check('lid droop over 0.8 fails', D.check_expression('LIB_LID', dict(ok, keys=dict(LID_DROOP_L=0.9)), morphs) != [])
check('unknown morph fails', D.check_expression('LIB_X', dict(ok, keys=dict(NOSE_WIGGLE=0.5)), morphs) != [])
check('gaze outside range fails', D.check_expression('LIB_G', dict(ok, gaze=[[0.2, 20, 0]]), morphs) != [])
check('lip-sync words fail', D.check_expression('LIB_V', dict(ok, intent='viseme talk'), morphs) != [])
class M: pass
m = M(); m.X3 = copy.deepcopy(X3)
try: D.install_expressions({'EXP_02_DEADPAN': ok}, [m]); check('library cannot shadow an approved Stage 3B expression', False)
except D.DirectedRejected: check('library cannot shadow an approved Stage 3B expression', True)
n = D.install_expressions({'LIB_OK': ok}, [m]); check('install merges in memory only', n == ['LIB_OK'] and 'LIB_OK' in m.X3['expressions'] and 'LIB_OK' not in X3['expressions'])
# an anchored expression right after the scene start: no neutral segment fits, so its onset absorbs the gap and the peak stays on the word
Pq = plan(); D.apply(Pq, scene(shots=[dict(id='S01', start=0, end=10.0, preset='medium_close_up')], face=[dict(expr='EXP_02_DEADPAN', peak_at=0.9, word='Monday.')]), PRESETS, P2, X3, ENV)
sg = Pq['face']['segments'][0]
check('short lead-in absorbed into onset', sg['expr'] == 'EXP_02_DEADPAN' and sg['t'] == 0.0 and abs(sg['onset_s'] - 0.9) < 1e-9 and len(Pq['face']['segments']) == 1, str(sg))
Pr = plan(); D.apply(Pr, scene(shots=[dict(id='S01', start=0, end=10.0, preset='medium_close_up')], face=[dict(expr='EXP_02_DEADPAN', t=2.0)]), PRESETS, P2, X3, ENV)
check('long lead-in keeps the neutral start', Pr['face']['segments'][0]['expr'] == 'EXP_01_NEUTRAL' and Pr['face']['segments'][1]['t'] == 2.0)
# a directed env_establishing without include frames Joe's path (start, via, stop), so a short wide while he stands still has spread
scp = dict(scene(shots=[dict(id='S01', start=0, end=0.6, preset='env_establishing', viewpoint='vp_a'), dict(id='S02', start=0.6, end=10.0, preset='medium_full')]),
           marks=dict(a=[-4.2, -1.2], b=[1.0, -0.4]), start=dict(mark='a', heading=90), legs=[dict(via=[[-1.6, -1.2]], stop='b')])
Ps = plan(); D.apply(Ps, scp, PRESETS, P2, X3, ENV); s0 = Ps['camera']['shots'][0]
check('establishing gets path include', s0.get('include') == [[-4.2, -1.2, 1.0], [-1.6, -1.2, 1.0], [1.0, -0.4, 1.0]], str(s0.get('include')))
scq = copy.deepcopy(scp); scq['directed']['shots'][0]['include'] = [[0, 0, 1]]; Pt = plan(); D.apply(Pt, scq, PRESETS, P2, X3, ENV)
check('explicit include kept', Pt['camera']['shots'][0]['include'] == [[0, 0, 1]])
# shot times are snapped to frames and rounded to ms like the 4.1 resolver (EP001: 15.5333 vs 15.533 left 0.0003 s slivers)
Pu = plan(); D.apply(Pu, scene(shots=[dict(id='S01', start=0, end=1.1333, preset='medium_full'), dict(id='S02', start=1.1333, end=10.0, preset='medium_close_up')]), PRESETS, P2, X3, ENV)
check('shot times frame-exact at ms', [ (x['start'], x['end']) for x in Pu['camera']['shots']] == [(0.0, 1.133), (1.133, 10.0)], str([(x['start'], x['end']) for x in Pu['camera']['shots']]))
# forced blinks of neighbouring expressions must not fuse: a non-anchor expression is delayed, an anchored one is rejected
SH1 = [dict(id='S01', start=0, end=10.0, preset='medium_close_up')]
Pv = plan(); rv = D.apply(Pv, scene(shots=SH1, face=[dict(expr='EXP_08_SHOCKED', peak_at=2.0, word='x'), dict(expr='EXP_05_DISBELIEF', t=3.0)]), PRESETS, P2, X3, ENV)
dis = next(x for x in Pv['face']['segments'] if x['expr'] == 'EXP_05_DISBELIEF'); sho = next(x for x in Pv['face']['segments'] if x['expr'] == 'EXP_08_SHOCKED')
b1 = sho['t'] + sho['onset_s'] + X3['expressions']['EXP_08_SHOCKED']['blinks_at'][0]; b2 = dis['t'] + dis['onset_s'] + X3['expressions']['EXP_05_DISBELIEF']['blinks_at'][0]
check('neighbour blink delayed apart', dis['t'] > 3.0 and b2 - b1 >= D.BLINK_GAP - 1e-9, f'{b1:.2f} {b2:.2f} {rv["notes"][-1:]}')
rejects('anchored blink clash', shots=SH1, face=[dict(expr='EXP_08_SHOCKED', peak_at=2.0, word='x'), dict(expr='EXP_05_DISBELIEF', peak_at=3.35, word='y')])
print('ALL PASS' if not fails else f'{fails} FAILED'); sys.exit(1 if fails else 0)

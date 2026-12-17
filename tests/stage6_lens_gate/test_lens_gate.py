#!/usr/bin/env python3
"""Unit tests for the lens-floor / foreground-structure gate (s6/engine/stage6_lens_gate.py) and its C7 guard. Pure python.
usage: python3 tests/stage6_lens_gate/test_lens_gate.py"""
import os, sys, copy
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); sys.path.insert(0, os.path.join(R, 's6', 'engine'))
import stage6_lens_gate as LG, stage6_caption_safe as CS
fails = 0
def check(name, ok, info=''):
    global fails; fails += not ok; print(('PASS' if ok else 'FAIL'), name, info)
def smp(lens, fg=0.0, shot='S00', f=0): return dict(frame=f, shot=shot, lens_mm=lens, subject_dist_m=3.0, fg_frac=fg, fg_top={'wall': fg} if fg else {})
check('floor is the owner-accepted 12 mm wide', LG.LENS_FLOOR_MM == 12.0)
# EP001 preview v4 measurements (cloud, same config): the three rejected wides and the two accepted models
check('2.7 / 2.4 / 3.3 mm wides fail', all(not LG.verdict([smp(l)])['PASS'] for l in (2.7, 2.4, 3.3)))
check('accepted 30.2 mm wide (0.7 s) passes', LG.verdict([smp(30.2, 0.094)])['PASS'])
check('accepted 12 mm wide (84.0 s, ceiling 0.29) passes', LG.verdict([smp(12.0, 0.2865)])['PASS'])
check('11.9 mm fails', not LG.verdict([smp(11.9)])['PASS'])
check('wall filling 40 % of the frame fails', not LG.verdict([smp(35.0, 0.40)])['PASS'])
v = LG.verdict([smp(2.4, shot='S00', f=3), smp(50.0, 0.5, shot='S02', f=60)])
check('verdict names shot, frame and cause', v['too_wide'] == [dict(frame=3, shot='S00', lens_mm=2.4)] and v['foreground'][0]['shot'] == 'S02', str(v))
check('35 mm-equivalent conversion', abs(LG.lens_equiv(type('C', (), dict(lens=12.0, sensor_width=24.0))()) - 18.0) < 1e-9)
# insert frames are left out of the sample (the occlusion gate judges inserts)
shots = [dict(id='S00', start=0.0, end=1.0), dict(id='S01', start=1.0, end=3.0)]
fr = LG.sample_frames(shots, 30, 90, [dict(kept=True, frames=[30, 89])])
check('insert frames skipped', all(f < 30 for f in fr), str(fr))
# C7 never widens below the floor: a 14 mm captioned wide may only tilt or zoom in
CAPS = dict(style=dict(size_px_at_1920=92, margin_bottom_frac=0.2)); box = CS.caption_box(CAPS)
cams = [dict(shot='S01', preset='full_body_wide', loc=(0.0, -4.0, 1.4), target=(0.0, 0.0, 1.3), lens=14.0, span=2.4, face_px=60) for _ in range(10)]
states = [dict(head=(0.0, 0.0, 1.55), hands=[]) for _ in range(10)]
out, log = CS.apply(copy.deepcopy(cams), states, [], box)
check('C7 keeps lens >= floor', all(c['lens'] >= LG.LENS_FLOOR_MM - 1e-9 for c in out), str([round(c['lens'], 2) for c in out[:1]]))
print('ALL PASS' if not fails else f'{fails} FAILED'); sys.exit(1 if fails else 0)

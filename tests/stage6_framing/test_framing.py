#!/usr/bin/env python3
"""Unit tests for s6/engine/stage6_framing.py (pure python, no Blender). usage: python3 tests/stage6_framing/test_framing.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 's6', 'engine'))
import stage6_framing as FR
CAM = dict(loc=(0.0, -3.0, 1.4), target=(0.0, 0.0, 1.4), lens=50.0, span=2.16, face_px=104, facing_deg=0.0, shot='S01', preset='waist_up')
XE = FR.X_EDGE * 3.0 / (50.0 / 18.0)          # right frame edge in world x at depth 3 m (~0.607 m)
HEAD = (0.0, 0.0, 1.7)
def st(arm): return dict(head=HEAD, hands=[arm[3]], arms=[arm, [(-0.2, 0, 1.5), (-0.25, 0, 1.25), (-0.27, 0, 1.0), (-0.28, 0, 0.85)]])
CASES = {
    'arm fully in frame': ([(0.2, 0, 1.5), (0.3, 0, 1.25), (0.35, 0, 1.0), (0.37, 0, 0.85)], []),
    'hand straddles right edge': ([(0.2, 0, 1.5), (0.4, 0, 1.3), (XE - 0.05, 0, 1.2), (XE + 0.10, 0, 1.2)], [(0, 'hand', 'right')]),
    'wrist on the edge': ([(0.2, 0, 1.5), (0.4, 0, 1.3), (XE + 0.03, 0, 1.2), (XE + 0.20, 0, 1.2)], [(0, 'wrist', 'right')]),
    'forearm cut mid-segment, hand out': ([(0.2, 0, 1.5), (XE - 0.15, 0, 1.2), (XE + 0.20, 0, 1.2), (XE + 0.35, 0, 1.2)], []),
    'elbow on the edge (reported, not gated)': ([(0.25, 0, 1.4), (XE + 0.03, 0, 1.4), (XE + 0.30, 0, 1.4), (XE + 0.45, 0, 1.4)], [(0, 'elbow', 'right')]),
}
fails = 0
for name, (arm, want) in CASES.items():
    got = FR.limb_cuts(CAM, st(arm)); ok = got == want; fails += not ok
    print(('PASS' if ok else 'FAIL'), name, got)
# gate: gated = hand/wrist only; held vs transit
held = FR.summary([dict(CAM)] * 10, [st(CASES['hand straddles right edge'][0])] * 10)
transit = FR.summary([dict(CAM)] * 5, [st(CASES['hand straddles right edge'][0])] * 5)
elbow = FR.summary([dict(CAM)] * 30, [st(CASES['elbow on the edge (reported, not gated)'][0])] * 30)
for name, ok in [('10-frame hand cut is HELD -> fails', not held['PASS'] and len(held['held_runs']) == 1),
                 ('5-frame hand cut is a transit -> passes, reported', transit['PASS'] and len(transit['transit_runs']) == 1),
                 ('30-frame elbow cut is reported, not gated', elbow['PASS'] and elbow['elbow_shoulder_report']['frames'] == 30)]:
    fails += not ok; print(('PASS' if ok else 'FAIL'), name)
# fallback (tracks without baked arm joints): hand point disc
fb = FR.limb_cuts(CAM, dict(head=HEAD, hands=[(XE, 0, 1.2)])); ok = fb == [(0, 'hand', 'right')]; fails += not ok
print(('PASS' if ok else 'FAIL'), 'fallback hand disc on the edge', fb)
# refine: one whole-shot reframe removes a held hand cut, keeps the head in frame and camera position unchanged
cams = [dict(CAM) for _ in range(20)]; sts = [st(CASES['hand straddles right edge'][0])] * 20
RD = dict(face_px_min=150, facing_max_deg=60)
out, log = FR.refine(cams, sts, [], RD, 0.235)
ok = FR.summary(out, sts)['cut_frames'] == 0 and all(c['loc'] == CAM['loc'] for c in out) and all(FR.head_in(c, s) for c, s in zip(out, sts)) and len({(c['lens'], c['target']) for c in out}) == 1
fails += not ok; print(('PASS' if ok else 'FAIL'), 'refine removes the cut with one constant whole-shot reframe', log[0]['note'] if log else log)
print('ALL PASS' if not fails else f'{fails} FAILED'); sys.exit(1 if fails else 0)

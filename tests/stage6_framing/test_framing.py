#!/usr/bin/env python3
"""Unit tests for s6/engine/stage6_framing.py (limb and face edge gates) (pure python, no Blender). usage: python3 tests/stage6_framing/test_framing.py"""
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

# ---- face gate (Face-mesh landmarks) ----
def face(cx, cz=1.6, r=0.08, fwd=(0.0, -1.0, 0.0)):
    pts = [(cx + r * math.cos(a * math.pi / 6), 0.0, cz + r * math.sin(a * math.pi / 6)) for a in range(12)]
    return dict(pts=pts, fwd=fwd)
def stf(face_d, arm=None, head_x=None):
    hx = face_d['pts'][0][0] - 0.08 if head_x is None else head_x
    return dict(head=(hx, 0.0, 1.6), hands=[(0.3, 0, 0.85)], arms=[arm or CASES['arm fully in frame'][0], [(-0.2, 0, 1.5), (-0.25, 0, 1.25), (-0.27, 0, 1.0), (-0.28, 0, 0.85)]], face=face_d)
import math
FCASES = {
    'valid framing: face and hands fully in frame': (stf(face(0.0)), None, []),
    'face clipped by the right edge': (stf(face(XE)), ('clip', 'right'), []),
    'face inside but within the unsafe margin': (stf(face(XE - 0.08 - 0.004)), ('margin', 'right'), []),
    'face turned away from camera (over-the-shoulder) is not judged': (stf(face(XE, fwd=(0.0, 1.0, 0.0))), None, []),
    'hand clipped, face fine': (stf(face(0.0), arm=CASES['hand straddles right edge'][0]), None, [(0, 'hand', 'right')]),
}
for name, (s_, want_face, want_limb) in FCASES.items():
    gf = FR.face_cut(CAM, s_); gl = FR.limb_cuts(CAM, s_); ok = gf == want_face and gl == want_limb; fails += not ok
    print(('PASS' if ok else 'FAIL'), name, gf, gl)
# face hold: 3 frames fails, 2 frames is a short run (reported)
f3 = FR.summary([dict(CAM)] * 3, [FCASES['face clipped by the right edge'][0]] * 3); f2 = FR.summary([dict(CAM)] * 2, [FCASES['face clipped by the right edge'][0]] * 2)
for name, ok in [(f'{FR.FACE_HOLD_FRAMES}-frame face cut fails camera QC', not f3['PASS'] and len(f3['face']['held_runs']) == 1),
                 ('2-frame face cut is reported, not failed', f2['PASS'] and len(f2['face']['short_runs']) == 1)]:
    fails += not ok; print(('PASS' if ok else 'FAIL'), name)
# refine fixes a face cut with one whole-shot reframe
cams = [dict(CAM) for _ in range(10)]; sts = [FCASES['face clipped by the right edge'][0]] * 10
out, log = FR.refine(cams, sts, [], RD, 0.235); ok = all(FR.face_cut(c, s_) is None for c, s_ in zip(out, sts)) and len({(c['lens'], c['target']) for c in out}) == 1 and all(c['loc'] == CAM['loc'] for c in out)
fails += not ok; print(('PASS' if ok else 'FAIL'), 'refine fixes a face cut (whole shot, camera position unchanged)', log[0]['note'] if log else log)
# fixing a hand cut must never create a face cut: offer only a candidate that clears the hand but clips the face
hand_face = stf(face(-XE + 0.08 + 0.05), arm=CASES['hand straddles right edge'][0], head_x=0.0)
saved = FR.CANDIDATES
try:
    bad_fix = (1.0, 0.12, 0.0)                                   # pans so the hand comes fully in ... and the face crosses the left edge
    probe = FR._reframe(dict(CAM), *bad_fix, 0.235)
    assert not FR.limb_cuts(probe, hand_face) and FR.face_cut(probe, hand_face), 'probe candidate must clear the hand and clip the face'
    FR.CANDIDATES = [bad_fix]
    out, log = FR.refine([dict(CAM) for _ in range(10)], [hand_face] * 10, [], RD, 0.235)
    ok = all(c == CAM for c in out) and log and log[0]['cut_frames_after'] == log[0]['cut_frames_before'] and all(FR.face_cut(c, hand_face) is None for c in out)
finally:
    FR.CANDIDATES = saved
fails += not ok; print(('PASS' if ok else 'FAIL'), 'a reframe that fixes the hand but clips the face is refused; shot left as is and reported', log[0]['note'] if log else log)

# entrance/exit vs held face cut
out_f, clip_f, in_f = stf(face(XE + 0.30)), stf(face(XE)), stf(face(0.0))
seq = lambda *parts: [x for n, st_ in parts for x in [st_] * n]
ent = FR.summary([dict(CAM)] * 14, seq((4, out_f), (5, clip_f), (5, in_f)))
mid = FR.summary([dict(CAM)] * 14, seq((4, in_f), (5, clip_f), (5, in_f)))
long_ = FR.summary([dict(CAM)] * 24, seq((4, out_f), (FR.FACE_TRANSIT_MAX + 1, clip_f), (24 - 4 - FR.FACE_TRANSIT_MAX - 1, in_f)))
for name, ok in [('face entering the shot (out -> clipped 5 f -> in) is an entrance, reported not failed', ent['PASS'] and len(ent['face']['entrance_exit_runs']) == 1),
                 ('face clipped 5 f with no out-of-frame neighbour is HELD and fails', not mid['PASS'] and len(mid['face']['held_runs']) == 1),
                 (f'face clipped longer than {FR.FACE_TRANSIT_MAX} f fails even next to an out-of-frame frame', not long_['PASS'] and len(long_['face']['held_runs']) == 1)]:
    fails += not ok; print(('PASS' if ok else 'FAIL'), name)

# profile turned slightly away is still judged; a real over-the-shoulder view is not
def turned(st_, deg):
    """face forward rotated deg (about the vertical) away from the direction from the face to the camera"""
    P = st_['face']['pts']; cx, cy = sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P); tx, ty = CAM['loc'][0] - cx, CAM['loc'][1] - cy
    a0 = math.atan2(ty, tx) + math.radians(deg); st_ = dict(st_, face=dict(st_['face'], fwd=(math.cos(a0), math.sin(a0), 0.0))); return st_
prof = turned(stf(face(XE)), 105)    # cos ~ -0.26: profile, nose and cheek visible
ots = turned(stf(face(XE)), 140)     # cos ~ -0.77: over-the-shoulder
for name, ok in [('profile turned 105 deg away, clipped by the edge: still judged (clip)', FR.face_cut(CAM, prof) == ('clip', 'right')),
                 ('over-the-shoulder (140 deg away) clipped by the edge: not judged', FR.face_cut(CAM, ots) is None)]:
    fails += not ok; print(('PASS' if ok else 'FAIL'), name)
# hand and face gates together: neither masks the other
both = stf(face(-XE), arm=CASES['hand straddles right edge'][0], head_x=0.0)
sb = FR.summary([dict(CAM)] * 10, [both] * 10)
ok = (not sb['PASS'] and len(sb['held_runs']) == 1 and sb['held_runs'][0]['cuts'] == ['L:hand@right'] and len(sb['face']['held_runs']) == 1
      and sb['face']['held_runs'][0]['cuts'] == ['face:clip@left'])
fails += not ok; print(('PASS' if ok else 'FAIL'), 'held hand cut AND held face cut on the same frames: both reported, scene fails', [r['cuts'] for r in sb['held_runs']], [r['cuts'] for r in sb['face']['held_runs']])
hand_only = FR.summary([dict(CAM)] * 10, [stf(face(0.0), arm=CASES['hand straddles right edge'][0])] * 10)
face_only = FR.summary([dict(CAM)] * 10, [stf(face(XE))] * 10)
ok = (not hand_only['PASS'] and hand_only['face']['PASS'] and not face_only['PASS'] and not face_only['held_runs'])
fails += not ok; print(('PASS' if ok else 'FAIL'), 'hand-only cut fails via the hand gate; face-only cut fails via the face gate')
print('ALL PASS' if not fails else f'{fails} FAILED'); sys.exit(1 if fails else 0)

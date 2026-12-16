#!/usr/bin/env python3
"""Unit tests for the rest-pose (T-pose) arm gate in s6/engine/stage6_qc.py (pure python, no Blender).
usage: python3 tests/stage6_pose/test_rest_pose.py            -> unit cases
       python3 tests/stage6_pose/test_rest_pose.py EPISODE_DIR -> run the gate on every compiled scene's tracks (e.g. s6/episodes/EP001)"""
import os, sys, json, glob
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 's6', 'engine'))
import stage6_qc as QC
CAM = dict(loc=(0.0, -3.0, 1.3), target=(0.0, 0.0, 1.3), lens=35.0, preset='waist_up', shot='S01')
SL, SR = (0.18, 0, 1.45), (-0.18, 0, 1.45)                      # Joe faces -y (towards the camera): his Left is +x
def arms(left, right): return [[SL, *left], [SR, *right]]
DOWN_L = [(0.22, 0, 1.18), (0.24, 0.02, 0.92), (0.25, 0.03, 0.80)]           # relaxed, hanging
DOWN_R = [(-0.22, 0, 1.18), (-0.24, 0.02, 0.92), (-0.25, 0.03, 0.80)]
T_L = [(0.46, 0, 1.45), (0.72, 0, 1.45), (0.84, 0, 1.45)]                    # rest pose: straight out along the shoulder line
T_R = [(-0.46, 0, 1.45), (-0.72, 0, 1.45), (-0.84, 0, 1.45)]
WIDE_L = [(0.40, -0.10, 1.30), (0.62, -0.25, 1.22), (0.70, -0.30, 1.20)]      # open "reveal" gesture: wide but forward and down (~25-30 deg off the line)
WIDE_R = [(-0.40, -0.10, 1.30), (-0.62, -0.25, 1.22), (-0.70, -0.30, 1.20)]
BENT_L = [(0.46, 0, 1.45), (0.50, -0.25, 1.50), (0.52, -0.33, 1.52)]          # upper arm on the line, forearm bent forward: not rest
st = lambda l, r: dict(head=(0, 0, 1.7), arms=arms(l, r))
fails = 0
def check(name, ok, info=''):
    global fails; fails += not ok; print(('PASS' if ok else 'FAIL'), name, info)
check('relaxed arms are not rest', not QC.arm_at_rest(arms(DOWN_L, DOWN_R), 0) and not QC.arm_at_rest(arms(DOWN_L, DOWN_R), 1))
check('T-pose arms are rest (both sides)', QC.arm_at_rest(arms(T_L, T_R), 0) and QC.arm_at_rest(arms(T_L, T_R), 1))
check('wide open gesture is not rest', not QC.arm_at_rest(arms(WIDE_L, WIDE_R), 0) and not QC.arm_at_rest(arms(WIDE_L, WIDE_R), 1))
check('bent forearm is not rest', not QC.arm_at_rest(arms(BENT_L, DOWN_R), 0))
r = QC.rest_pose_arms([CAM] * 20, [st(DOWN_L, DOWN_R)] * 6 + [st(T_L, T_R)] * 10 + [st(DOWN_L, DOWN_R)] * 4)
check('10-frame T-pose while visible -> FAIL, one held run per arm', not r['PASS'] and len(r['held_runs']) == 2 and r['held_runs'][0]['start'] == 6 and r['held_runs'][0]['n'] == 10, r['held_runs'])
r = QC.rest_pose_arms([CAM] * 20, [st(DOWN_L, DOWN_R)] * 10 + [st(T_L, T_R)] * 5 + [st(DOWN_L, DOWN_R)] * 5)
check('5-frame pass-through -> PASS, reported as short run', r['PASS'] and len(r['short_runs']) == 2, r['short_runs'])
r = QC.rest_pose_arms([CAM] * 12, [st(DOWN_L, DOWN_R)] * 2 + [st(T_L, T_R)] * 10)
check('run reaching the last frame is counted', not r['PASS'] and r['held_runs'][0]['end'] == 11)
away = dict(CAM, target=(0.0, -6.0, 1.3))                                        # camera looking away: arm not visible
r = QC.rest_pose_arms([away] * 20, [st(T_L, T_R)] * 20)
check('rest pose off screen -> PASS', r['PASS'] and r['rest_frames'] == 0)
ins = dict(CAM, preset='prop_insert')
check('prop insert frames are ignored', QC.rest_pose_arms([ins] * 20, [st(T_L, T_R)] * 20)['PASS'])
check('tracks without arm joints -> not available, PASS', QC.rest_pose_arms([CAM] * 10, [dict(head=(0, 0, 1.7))] * 10)['PASS'])
print('ALL PASS' if not fails else f'{fails} FAILED')
if len(sys.argv) > 1:
    out = {}
    for tr in sorted(glob.glob(os.path.join(sys.argv[1], 'scenes', '*', '*_tracks.json'))):
        T = json.load(open(tr)); r = QC.rest_pose_arms(T['cams'], T['states'])
        out[os.path.basename(tr).split('_tracks')[0]] = dict(PASS=r['PASS'], rest_frames=r['rest_frames'], held_runs=[(x['side'], x['start'], x['n'], x['t']) for x in r['held_runs']])
    print(json.dumps(out, indent=1))
sys.exit(1 if fails else 0)

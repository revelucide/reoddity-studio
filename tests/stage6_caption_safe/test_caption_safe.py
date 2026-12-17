#!/usr/bin/env python3
"""Unit tests for the C7 caption-safe tilt (s6/engine/stage6_caption_safe.py). Pure python: no Blender.
usage: python3 tests/stage6_caption_safe/test_caption_safe.py"""
import os, sys, copy
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); sys.path.insert(0, os.path.join(R, 's6', 'engine'))
import stage6_caption_safe as CS, stage6_framing as FRAME
fails = 0
def check(name, ok, info=''):
    global fails; fails += not ok; print(('PASS' if ok else 'FAIL'), name, info)
CAPS = dict(style=dict(size_px_at_1920=92, margin_bottom_frac=0.2))      # EP001 caption style
box = CS.caption_box(CAPS)
# EP001 at 540x960: box 662..768 px (PLAN 7.1) -> normalised top = 1 - 2*662.2/960, bottom = 1 - 2*768/960
check('box matches EP001 geometry', abs(box['top'] - (1 - 2 * 662.2 / 960)) < 0.003 and abs(box['bottom'] - (1 - 2 * 768 / 960)) < 0.003, str(box))
def cam(aim_z, shot='S01', lens=50.0, preset='medium_close_up'): return dict(shot=shot, preset=preset, loc=(0.0, -1.2, 1.55), target=(0.0, 0.0, aim_z), lens=lens, span=0.6, face_px=400)
def st(hz=1.55, hands=()): return dict(head=(0.0, 0.0, hz), hands=list(hands))
# 1) a close-up aimed high puts the face band in the box -> tilt clears it, position/lens/span unchanged
cams = [cam(1.65) for _ in range(20)]; states = [st() for _ in range(20)]
check('fixture overlaps', all(CS.overlaps(c, s, box) for c, s in zip(cams, states)))
before = copy.deepcopy(cams); out, log = CS.apply(cams, states, [], box)
check('one shot tilted', len(log) == 1 and log[0]['tilt'] < 0, str(log[0]['note'] if log else ''))
check('overlap cleared', not any(CS.overlaps(c, s, box) for c, s in zip(out, states)))
check('position/lens/span/face_px unchanged', all(o['loc'] == b['loc'] and o['lens'] == b['lens'] and o['span'] == b['span'] and o['face_px'] == b['face_px'] for o, b in zip(out, before)))
check('aim lower, x/y aim not panned', all(o['target'][2] < b['target'][2] and abs(o['target'][0] - b['target'][0]) < 1e-9 for o, b in zip(out, before)))
check('head stays in frame', all(FRAME.head_in(c, s) for c, s in zip(out, states)))
check('tilt within limit', abs(log[0]['tilt']) <= CS.MAX_TILT + 1e-9)
# 2) smallest sufficient tilt: one step less must still overlap
t = -log[0]['tilt']; less = [FRAME._reframe(c, 1.0, 0.0, -(t - CS.STEP), 0.0) for c in before]
check('smallest tilt that clears', any(CS.overlaps(c, s, box) for c, s in zip(less, states)), f'tilt {t}')
# 3) no overlap -> untouched, no log
cams2 = [cam(1.45) for _ in range(10)]; c2 = copy.deepcopy(cams2); out2, log2 = CS.apply(cams2, [st() for _ in range(10)], [], box)
check('clear shot untouched', out2 == c2 and log2 == [])
# 4) inserts are never touched
ins = [dict(cam(1.75), preset='prop_insert', shot='INS') for _ in range(10)]; ci = copy.deepcopy(ins); out3, log3 = CS.apply(ins, [st() for _ in range(10)], [], box)
check('inserts untouched', out3 == ci and log3 == [])
# 5) a tilt that would cut a hand at the top edge is refused (hand near the top edge of the original frame)
hz = 1.55; cams4 = [cam(1.65) for _ in range(10)]
q = FRAME._proj(cams4[0], (0.0, 0.0, 1.75)); k = cams4[0]['lens'] / 18.0; ztop = 1.65 + (0.70 * 1.2 / k)   # hand inside frame, just below the top edge
states4 = [st(hz, hands=[(0.12, 0.0, ztop)]) for _ in range(10)]
g0 = sum(1 for c, s in zip(cams4, states4) if FRAME.gated(FRAME.limb_cuts(c, s)))
out4, log4 = CS.apply(cams4, states4, [], box)
g1 = sum(1 for c, s in zip(out4, states4) if FRAME.gated(FRAME.limb_cuts(c, s)))
check('never adds a hand cut', g1 <= g0, f'gated frames {g0} -> {g1}; {log4[0]["note"] if log4 else "no log"}')
# 6) whole shot gets one constant tilt
cams5 = [cam(1.65, shot="A") for _ in range(8)] + [cam(1.62, shot='B') for _ in range(8)]; s5 = [st() for _ in range(16)]
b5 = copy.deepcopy(cams5); out5, log5 = CS.apply(cams5, s5, [], box)
dz = [round(o['target'][2] - b['target'][2], 9) for o, b in zip(out5, b5)]
check('constant tilt per shot', len(set(dz[:8])) == 1 and len(set(dz[8:])) == 1 and len(log5) == 2)
sm = CS.summary(out5, s5, box, log5)
check('summary names the caption face gate', sm['gate'].startswith('caption face gate: 0 frames') and sm['overlap_frames_after'] == 0 and sm['shots_tilted'] == 2)
# 7) owner 2026-12-17: a tight level close-up with the face low (EP001 static_deadpan_hold: 85 mm, aim at 1.62 m, head 1.53 m) is
#    cleared by the wider search (lens down to x0.40, tilt up to 1.5), with the crown kept in frame and readability kept
c7 = [dict(shot='H', preset='static_deadpan_hold', loc=(0.0, -1.1, 1.62), target=(0.0, 0.0, 1.62), lens=85.0, span=0.46, face_px=490) for _ in range(12)]
s7 = [st(1.53) for _ in range(12)]
check('tight close-up fixture overlaps', all(CS.overlaps(c, s, box) for c, s in zip(c7, s7)))
check('tight close-up was out of the old range', not any(all(not CS.overlaps(FRAME._reframe(c7[0], sc, 0.0, -k / 100, 0.235), s7[0], box) and CS.crown_in(FRAME._reframe(c7[0], sc, 0.0, -k / 100, 0.235), s7[0])
      for _ in [0]) for sc in FRAME.SCALES for k in range(31)))
RDX = dict(face_px_min=150, facing_max_deg=60)
out7, log7 = CS.apply(c7, s7, [], box, RDX, 0.235)
check('tight close-up cleared', log7 and log7[0]['overlap_frames_after'] == 0, log7[0]['note'] if log7 else '')
check('crown kept in frame', all(CS.crown_in(c, s) for c, s in zip(out7, s7)))
check('still readable', all(c['face_px'] >= 150 for c in out7), str(out7[0].get('face_px')))
check('camera position unchanged', all(c['loc'] == (0.0, -1.1, 1.62) for c in out7))
# 8) a reframe that would push the crown out of frame is refused
c8 = [dict(shot='K', preset='medium_close_up', loc=(0.0, -1.1, 1.62), target=(0.0, 0.0, 1.62), lens=85.0) for _ in range(6)]   # no span: tilt only
out8, log8 = CS.apply(c8, [st(1.53) for _ in range(6)], [], box, RDX, 0.235)
check('tilt-only shot keeps headroom (no change rather than a cut crown)', all(CS.crown_in(c, st(1.53)) for c in out8) and log8 and log8[0]['tilt'] == 0.0, log8[0]['note'] if log8 else '')
print('ALL PASS' if not fails else f'{fails} FAILED'); sys.exit(1 if fails else 0)

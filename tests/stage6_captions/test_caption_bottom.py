#!/usr/bin/env python3
"""Captions stay in the bottom safe area for the whole reel (owner decision 2026-12-16), even when Joe's face would sit in the
caption zone; the overlap is reported, never fixed by moving the caption. Pure python (PIL only; no Blender, no font file needed).
usage: python3 tests/stage6_captions/test_caption_bottom.py"""
import os, sys, tempfile, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 's6', 'engine'))
import stage6_caption_generator as CG
CG.text_px = lambda txt, size: len(txt) * size * 0.6                  # font-independent width stub (same for every case)
W, H, FPS = 540, 960, 30
EP = dict(captions=dict(max_words=4, style=dict(font='Inter', size_px_at_1920=88, outline_px_at_1920=8, margin_bottom_frac=0.14,
                                               primary='#FFFFFF', highlight='#FFD400', outline='#000000')))
WORDS = 'what if every day suddenly lasted forty eight hours instead of twenty four'.split()
T = dict(phrases=[dict(words=[dict(word=w, start=0.4 * i, end=0.4 * i + 0.35, confidence='manual') for i, w in enumerate(WORDS)])])
NF = int((0.4 * len(WORDS) + 1) * FPS)
TL = dict(scenes=[dict(id='SC1', frames=[0, NF - 1])], frames=NF, duration=NF / FPS)
CAM_HIGH = dict(loc=(0, -3.0, 1.0), target=(0, 0, 1.0), lens=35.0, preset='waist_up')   # head well above centre: face in the top half
CAM_LOW = dict(loc=(0, -2.0, 2.39), target=(0, 0, 2.39), lens=35.0, preset='waist_up')   # camera level, 0.69 m above the head: face lands in the bottom caption box
def tracks(cam): return dict(cams=[cam] * NF, states=[dict(head=(0, 0, 1.7))] * NF)
fails = 0
def check(name, ok, info=''):
    global fails; fails += not ok; print(('PASS' if ok else 'FAIL'), name, info)
def run(cam):
    out = os.path.join(tempfile.mkdtemp(), 'c.ass'); r = CG.build(EP, T, TL, dict(SC1=tracks(cam)), {'manual'}, W, H, out)
    return r, open(out, encoding='utf-8').read()
fb = CG.face_band(tracks(CAM_LOW), 0, W, H)
check('test setup: the low camera puts the face inside the bottom caption zone', fb is not None and H * 0.7 < fb[0] < H, fb)
for name, cam, expect_overlap in (('face clear of the caption zone', CAM_HIGH, False), ('face inside the caption zone', CAM_LOW, True)):
    r, ass = run(cam)
    styles = re.findall(r'^Dialogue: 0,[^,]+,[^,]+,([^,]+),', ass, re.M)
    check(f'{name}: every event uses the Bottom style', styles and set(styles) == {'Bottom'}, sorted(set(styles)))
    check(f'{name}: no Top style is defined', 'Style: Top' not in ass)
    check(f'{name}: nothing moved to the top', r['moved_to_top'] == [] and all(g['style'] == 'Bottom' for g in r['detail']))
    check(f'{name}: overlap reported = {expect_overlap}', (r['face_overlap_remaining'] > 0) == expect_overlap and bool(r['face_overlap_groups']) == expect_overlap,
          (r['face_overlap_remaining'], r['face_overlap_groups']))
    check(f'{name}: text, markup and width still pass', r['text_matches_narration'] and not r['markup_errors'] and not r['lines_too_wide'])
    check(f'{name}: face gate (owner 2026-12-17, 0 frames) {"fails" if expect_overlap else "passes"}', r['PASS'] == (not expect_overlap), (r['PASS'], r['face_overlap_remaining']))
check('caption times round once: no 60.00 seconds', [CG.ass_time(x) for x in (0, 59.994, 59.999, 61.5, 3599.996)] == ['0:00:00.00', '0:00:59.99', '0:01:00.00', '0:01:01.50', '1:00:00.00'])
print('ALL PASS' if not fails else f'{fails} FAILED'); sys.exit(1 if fails else 0)

"""JOE_DANCE_REF_01 v2 beat table: one still pair (reference | Joe) per key, plus hand close-ups for the four hand moments.

    python beat_table.py KEYS_V2.json REF_FRAMES_DIR BBOX.json DW.npz JOE_FRONT_DIR HAND_DIR OUT_DIR
REF_FRAMES_DIR/f%03d.png (1-based), JOE_FRONT_DIR/joe_%04d.png and HAND_DIR/{hc_L,hc_R}/joe_%04d.png (1-based clip frames).
Writes OUT_DIR/beat_table.md, beat_stills_1.png, beat_stills_2.png, hand_closeups.png.
Joe's clip frame = reference frame + 1 (clip is frame-for-frame, 1-based); the arms chain lands on the key frame
(offset 0); hips lead by 2 frames, torso by 1; hands follow 1 frame late, fingers and head 2 frames late (overlap).
"""
import sys, os, json
import numpy as np, cv2

KEYS, REF, BBOX, DW, JOE, HAND, OUT = sys.argv[1:8]
os.makedirs(OUT, exist_ok=True)
K = json.load(open(KEYS)); B = json.load(open(BBOX)); kp = np.load(DW)['kp']
OFF = K['rules']['overlap_frames']


def ref_crop(i, h=480, w=240):
    im = cv2.imread(f'{REF}/f{i + 1:03d}.png'); x0, y0, x1, y1 = B[i]; top = max(0, int(min(y0, kp[i, 0, 1] - 120)))
    c = im[top:1024, max(0, x0 - 40):min(576, x1 + 40)]; cw = int(c.shape[1] * h / c.shape[0]); c = cv2.resize(c, (cw, h))
    can = np.full((h, w, 3), 40, np.uint8); w2 = min(cw, w); can[:, (w - w2) // 2:(w - w2) // 2 + w2] = c[:, (cw - w2) // 2:(cw - w2) // 2 + w2]
    return can


def label(im, t, y=24, s=0.6):
    cv2.putText(im, t, (6, y), cv2.FONT_HERSHEY_SIMPLEX, s, (0, 0, 0), 4); cv2.putText(im, t, (6, y), cv2.FONT_HERSHEY_SIMPLEX, s, (255, 255, 255), 1)
    return im


rows, md = [], ['| # | Ref frame | Joe frame | Arms offset | Type | Hands (R / L) | Note |', '|---|---|---|---|---|---|---|']
for n, k in enumerate(K['keys']):
    f = k['f']
    j = cv2.resize(cv2.imread(f'{JOE}/joe_{f + 1:04d}.png'), (270, 480))
    pair = np.hstack([label(ref_crop(f), f'ref {f}'), label(j, f'Joe {f + 1} ({k.get("built", {}).get("played_as", k["t"])})')])
    rows.append(pair)
    md.append(f'| {n + 1} | {f} | {f + 1} | 0 | {k.get("built", {}).get("played_as", k["t"])} | {k["R"]} / {k["L"]} | {k.get("note", "")} |')
half = (len(rows) + 1) // 2
for part, sl in ((1, rows[:half]), (2, rows[half:])):
    grid = [np.hstack(sl[i:i + 4] + [np.zeros_like(sl[0])] * (4 - len(sl[i:i + 4]))) for i in range(0, len(sl), 4)]
    cv2.imwrite(f'{OUT}/beat_stills_{part}.png', np.vstack(grid))

# hand close-ups: reference crop around the wrist (body keypoints, subject's own side) | Joe close-up
MOM = [('fingers up (L hand)', 'L', [0, 4, 9, 14, 19]), ('thumbs up (R hand)', 'R', [28, 32, 36]),
       ('spread, pointing down (R hand)', 'R', [52, 55, 58]), ('raised (R hand)', 'R', [61, 67, 71, 74])]
hrows = []
for title, s, frs in MOM:
    cells = []
    for f in frs:
        im = cv2.imread(f'{REF}/f{f + 1:03d}.png'); wr, el = (9, 7) if s == 'L' else (10, 8)   # body wrist/elbow (checked/annotated)
        v = kp[f, wr] - kp[f, el]; c = kp[f, wr] + v / (np.linalg.norm(v) + 1e-6) * 35; r = 85     # centre a little past the wrist
        x0, y0 = int(max(0, c[0] - r)), int(max(0, c[1] - r)); rc = im[y0:int(c[1] + r), x0:int(c[0] + r)]
        rc = cv2.resize(rc, (240, 240))
        jc = cv2.resize(cv2.imread(f'{HAND}/hc_{s}/joe_{f + 1:04d}.png'), (240, 240))
        cells.append(np.hstack([label(rc, f'ref {f}', s=0.5), label(jc, f'Joe {f + 1}', s=0.5)]))
    row = np.hstack(cells + [np.full((240, 480, 3), 30, np.uint8)] * (5 - len(cells)))
    head = np.full((36, row.shape[1], 3), 30, np.uint8); label(head, title.upper(), y=26, s=0.7)
    hrows += [head, row]
cv2.imwrite(f'{OUT}/hand_closeups.png', np.vstack(hrows))
open(f'{OUT}/beat_table.md', 'w').write(
    '# JOE_DANCE_REF_01 v2 beat table\n\nClip frames are 1-based (Joe frame = reference frame + 1, so the timing offset is 0). '
    f'Overlap: hips lead by {OFF["hips"]}, torso by {OFF["torso"]}; hands follow by {-OFF["hands"]}, fingers and head by {-OFF["head"]} frames.\n\n'
    + '\n'.join(md) + '\n')
print('WROTE', OUT, len(rows), 'keys')

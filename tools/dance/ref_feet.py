"""Track the reference dancer's two ball feet in the colour-key silhouette (rows below the shins) -> per-frame
centroid and lowest point of each foot, image-left/right; contact = foot blob nearly still.
usage: python ref_feet.py MASK_DIR OUT.json FRAMES_DIR"""
import sys, glob, json, numpy as np, cv2
from scipy.ndimage import uniform_filter1d
fs = sorted(glob.glob(f'{sys.argv[1]}/*.png')); out = []
for f in fs:
    m = cv2.imread(f, 0); H = m.shape[0]; band = m.copy(); band[:H - 170] = 0          # ball feet sit in the bottom ~170 px
    band = cv2.morphologyEx(band, cv2.MORPH_OPEN, np.ones((25, 25), np.uint8))       # drop the thin shins
    n, lab, st, cen = cv2.connectedComponentsWithStats(band)
    blobs = sorted([(st[k, cv2.CC_STAT_AREA], cen[k], st[k]) for k in range(1, n)], key=lambda t: -t[0])[:2]
    if len(blobs) == 1:                                                              # merged feet: split the blob at its x-median
        ys, xs = np.nonzero(lab == [k for k in range(1, n) if st[k, cv2.CC_STAT_AREA] == blobs[0][0]][0]); mx = np.median(xs)
        blobs = [(1, np.array([xs[xs < mx].mean(), ys[xs < mx].mean()]), None), (1, np.array([xs[xs >= mx].mean(), ys[xs >= mx].mean()]), None)]
    blobs = sorted(blobs, key=lambda t: t[1][0])
    lows = []
    for b in blobs:
        x = int(b[1][0]); cols = band[:, max(0, x - 15):x + 15]; ys = np.nonzero(cols.max(1))[0]; lows.append(float(ys.max()) if len(ys) else np.nan)
    out.append([[float(b[1][0]), float(b[1][1]), lw] for b, lw in zip(blobs, lows)])
P = np.array(out)
# camera moves: subtract the ground's own image motion (LK features on the plaza/buildings band, outside the dancer)
fr = sys.argv[3]; bg = np.zeros((len(fs), 2))
for i in range(1, len(fs)):
    a = cv2.imread(f'{fr}/{fs[i-1].split("/")[-1]}', 0); b = cv2.imread(f'{fr}/{fs[i].split("/")[-1]}', 0)
    mk = np.zeros_like(a); mk[830:1015] = 255; mk[cv2.dilate(cv2.imread(fs[i-1], 0), np.ones((41, 41), np.uint8)) > 0] = 0
    p0 = cv2.goodFeaturesToTrack(a, 300, 0.01, 6, mask=mk)
    p1, st, _ = cv2.calcOpticalFlowPyrLK(a, b, p0, None, winSize=(21, 21))
    d = (p1 - p0)[st[:, 0] == 1, 0]; bg[i] = np.median(d, 0)
cam = np.cumsum(bg, 0); P[..., :2] = P[..., :2] - cam[:, None, :]          # foot positions in ground-stabilised image coordinates                                                                    # (N, 2 [image-left, image-right], 2)
sp = np.linalg.norm(np.diff(uniform_filter1d(P[..., :2], 3, axis=0), axis=0), axis=-1); sp = np.vstack([sp[:1], sp])
contact = (sp < 2.0)
json.dump(dict(centroid=P.tolist(), speed=sp.tolist(), contact=contact.tolist(), ground_motion_px=bg.tolist(), note='index 0 = image-left foot = dancer RIGHT foot (dancer faces camera)'), open(sys.argv[2], 'w'))
for s, name in ((0, 'dancer R (img left)'), (1, 'dancer L (img right)')):
    c = contact[:, s]; runs = []; i = 0
    while i < len(c):
        j = i
        while j < len(c) and c[j] == c[i]: j += 1
        runs.append(('PLANT' if c[i] else 'move', i, j - 1)); i = j
    print(name, 'lowest-point rows p5/p50/p95', np.round(np.nanpercentile(P[:, s, 2], [5, 50, 95]), 0), 'median speed %.2f' % np.median(sp[:, s]), 'planted %d/%d frames' % (c.sum(), len(c)), [r for r in runs if r[0] == 'move'])

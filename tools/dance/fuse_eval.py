"""Fuse DWPose TTA variants and score 2D tracks against the colour-key silhouette.
usage: python fuse_eval.py DW_TTA.npz MASK_DIR OUT_FUSED.npz
Silhouette agreement = share of points sampled along each limb segment that fall inside the dilated (15 px) mask.
The mask misses the pale head, so head/neck segments are excluded."""
import sys, glob, json, numpy as np, cv2
tta, mdir, out = sys.argv[1:4]
d = np.load(tta); KP, SC = d['kp'], d['score']
masks = [cv2.dilate(cv2.imread(f, 0), np.ones((31, 31), np.uint8)) > 0 for f in sorted(glob.glob(f'{mdir}/*.png'))]
SEG = {'L_upperarm': (5, 7), 'L_forearm': (7, 9), 'R_upperarm': (6, 8), 'R_forearm': (8, 10),
       'L_thigh': (11, 13), 'L_shin': (13, 15), 'R_thigh': (12, 14), 'R_shin': (14, 16), 'L_foot': (15, 17), 'R_foot': (16, 20)}
def agree(k, i):
    m = masks[i]; H, W = m.shape; r = {}
    for n, (a, b) in SEG.items():
        t = np.linspace(0, 1, 15)[:, None]; p = k[a] * (1 - t) + k[b] * t
        x = np.clip(p[:, 0].round().astype(int), 0, W - 1); y = np.clip(p[:, 1].round().astype(int), 0, H - 1)
        r[n] = m[y, x].mean()
    return r
V, N = KP.shape[:2]
# fused: per keypoint median of the variants, then keep, per frame, whichever of (fused, each variant) agrees best with the mask
fused = np.median(KP, 0); fsc = np.median(SC, 0)
best = np.zeros((N, 133, 2)); bsc = np.zeros((N, 133)); src = []
tab = np.zeros((V + 1, N))
for i in range(N):
    cands = [fused[i]] + [KP[v, i] for v in range(V)]
    scs = [fsc[i]] + [SC[v, i] for v in range(V)]
    s = [np.mean(list(agree(c, i).values())) for c in cands]
    tab[:, i] = s; j = int(np.argmax(s)); best[i] = cands[j]; bsc[i] = scs[j]; src.append(j)
seg_best = {n: float(np.mean([agree(best[i], i)[n] for i in range(N)])) for n in SEG}
print('mean silhouette agreement: fused %.3f | single variants %s | per-frame best %.3f' % (
    tab[0].mean(), np.round(tab[1:].mean(1), 3).tolist(), tab.max(0).mean()))
print('per-limb (per-frame best):', {k: round(v, 3) for k, v in seg_best.items()})
low = [i for i in range(N) if tab[:, i].max() < 0.8]
print('frames with agreement < 0.80:', low)
np.savez(out, kp=best, score=bsc, src=np.array(src), agree=tab.max(0))

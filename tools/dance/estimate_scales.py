"""Alien segment scales relative to Joe from the 2D tracks (95th percentile of each segment's image length,
optionally depth-corrected with a previous fit's 3D points). Normalised so the torso (spine) = 1.
usage: python estimate_scales.py DW_FUSED.npz OUT.json [--fit FIT.npz]"""
import sys, json, numpy as np
kp = np.load(sys.argv[1])['kp']; fit = np.load(sys.argv[sys.argv.index('--fit') + 1]) if '--fit' in sys.argv else None
mid = lambda a, b: (kp[:, a] + kp[:, b]) / 2
L = lambda p, q: np.linalg.norm(p - q, axis=-1)
JOE = dict(spine=0.455, neck=0.32, head=0.17, clav=0.33, uarm=0.217, farm=0.176, hand=0.09, hipw=0.18, thigh=0.411, shin=0.404, foot=0.22)
m = dict(spine=L(mid(5, 6), mid(11, 12)), neck=L(mid(5, 6), kp[:, 0]), head=L(kp[:, 3], kp[:, 4]), clav=L(kp[:, 5], kp[:, 6]),
         uarm=np.r_[L(kp[:, 5], kp[:, 7]), L(kp[:, 6], kp[:, 8])], farm=np.r_[L(kp[:, 7], kp[:, 9]), L(kp[:, 8], kp[:, 10])],
         hand=np.r_[L(kp[:, 91], kp[:, 100]), L(kp[:, 112], kp[:, 121])], hipw=L(kp[:, 11], kp[:, 12]),
         thigh=np.r_[L(kp[:, 11], kp[:, 13]), L(kp[:, 12], kp[:, 14])], shin=np.r_[L(kp[:, 13], kp[:, 15]), L(kp[:, 14], kp[:, 16])],
         foot=np.r_[L(kp[:, 15], kp[:, 17]), L(kp[:, 16], kp[:, 20])])
if fit is not None:   # depth-correct: image length x (depth / mean depth)
    pts = fit['pts']; z = np.linalg.norm(pts - np.array([0, -4.0, fit['g'][1]]), axis=-1); zr = z / z[:, 5:17].mean()
    corr = dict(spine=zr[:, [5, 6, 11, 12]].mean(1), neck=zr[:, [0, 5, 6]].mean(1), head=zr[:, [3, 4]].mean(1), clav=zr[:, [5, 6]].mean(1),
                uarm=np.r_[zr[:, [5, 7]].mean(1), zr[:, [6, 8]].mean(1)], farm=np.r_[zr[:, [7, 9]].mean(1), zr[:, [8, 10]].mean(1)],
                hand=np.r_[zr[:, 9], zr[:, 10]], hipw=zr[:, [11, 12]].mean(1), thigh=np.r_[zr[:, [11, 13]].mean(1), zr[:, [12, 14]].mean(1)],
                shin=np.r_[zr[:, [13, 15]].mean(1), zr[:, [14, 16]].mean(1)], foot=np.r_[zr[:, [15, 17]].mean(1), zr[:, [16, 20]].mean(1)])
    m = {k: v * corr[k] for k, v in m.items()}
r = {k: float(np.percentile(v, 95) / JOE[k]) for k, v in m.items()}
r = {k: round(v / r['spine'], 3) for k, v in r.items()}
json.dump(r, open(sys.argv[2], 'w'), indent=1); print(r)

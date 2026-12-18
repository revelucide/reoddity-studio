"""Override DWPose arm keypoints with the manual annotations; interpolate the listed in-between frames.
usage: python apply_annotations.py DW_FUSED.npz ANNOT.json OUT.npz"""
import sys, json, numpy as np
d = dict(np.load(sys.argv[1])); A = json.load(open(sys.argv[2])); kp = d['kp'].copy(); sc = d['score'].copy()
IDS = [6, 5, 8, 7, 10, 9]                  # COCO: R_sh, L_sh, R_el, L_el, R_wr, L_wr
ann = {int(k): np.array(v, float) for k, v in A['frames'].items()}
for f, v in ann.items(): kp[f, IDS] = v; sc[f, IDS] = 1.0
for a, b in A['interp']:
    lo, hi = a - 1, b + 1
    for f in range(a, b + 1):
        t = (f - lo) / (hi - lo); kp[f, IDS] = kp[lo, IDS] * (1 - t) + kp[hi, IDS] * t; sc[f, IDS] = 0.5
for a, b in A.get('drop_legs', []): sc[a:b + 1, 11:23] = 0.0
d['kp'] = kp; d['score'] = sc; d['annotated'] = np.array(sorted(ann)); np.savez(sys.argv[3], **d)
print('annotated', sorted(ann), 'interpolated', A['interp'], 'legs dropped', A.get('drop_legs'))

"""Measured QA of Joe's dance against the reference (all numbers computed here, nothing assumed).
usage: python qa_metrics.py DW_FUSED.npz REF_FEET.json JOE_QA_DUMP.json RETARGET.npz OUT.json
- limb orientation error: angle between the reference 2D limb direction (DWPose) and Joe's projected limb, per limb/frame
- accent timing: lag maximising the correlation of limb speed curves, plus matched speed peaks (ref vs Joe)
- feet: sole height (penetration < 0, float > 0) every frame; sliding = sole drift during reference-planted frames"""
import sys, json, numpy as np
from scipy.signal import find_peaks
from scipy.ndimage import uniform_filter1d
kp = np.load(sys.argv[1])['kp'] * (540 / 576)          # reference px -> 540x960
feet = json.load(open(sys.argv[2])); dump = json.load(open(sys.argv[3])); rt = np.load(sys.argv[4]); N = kp.shape[0]
J = {b: np.array([f['joints'][b] for f in dump['frames']]) for b in dump['frames'][0]['joints']}
LIMB = {'L upper arm': ((5, 7), ('LeftArm', 'LeftForeArm')), 'L forearm': ((7, 9), ('LeftForeArm', 'LeftHand')),
        'R upper arm': ((6, 8), ('RightArm', 'RightForeArm')), 'R forearm': ((8, 10), ('RightForeArm', 'RightHand')),
        'L thigh': ((11, 13), ('LeftUpLeg', 'LeftLeg')), 'L shin': ((13, 15), ('LeftLeg', 'LeftFoot')),
        'R thigh': ((12, 14), ('RightUpLeg', 'RightLeg')), 'R shin': ((14, 16), ('RightLeg', 'RightFoot')),
        'torso': (((5, 6), (11, 12)), ('Spine2', 'Hips')), 'shoulder line': ((5, 6), ('LeftArm', 'RightArm')), 'hip line': ((11, 12), ('LeftUpLeg', 'RightUpLeg'))}
def ang(v): return np.degrees(np.arctan2(v[..., 1], v[..., 0]))
err = {}
for n, ((a, b), (ja, jb)) in LIMB.items():
    if n == 'torso': vr = (kp[:, 5] + kp[:, 6]) / 2 - (kp[:, 11] + kp[:, 12]) / 2
    else: vr = kp[:, b] - kp[:, a]
    vj = J[jb] - J[ja] if n != 'torso' else J[ja] - J[jb]
    d = np.abs((ang(vj) - ang(vr) + 180) % 360 - 180)
    short = (np.linalg.norm(vr, axis=-1) < 25) | (np.linalg.norm(vj, axis=-1) < 25)   # < 25 px: limb points at the camera, angle undefined
    d[short] = np.nan; err[n] = d
E = np.stack(list(err.values()), 1)
summary = {n: dict(median=round(float(np.nanmedian(e)), 1), p90=round(float(np.nanpercentile(e, 90)), 1), max=round(float(np.nanmax(e)), 1),
                   frames_over_30=[int(i) for i in np.nonzero(np.nan_to_num(e) > 30)[0]], frames_excluded_foreshortened=int(np.isnan(e).sum())) for n, e in err.items()}
# wrist position error relative to the torso length (proportion-free: both skeletons normalised by their own torso)
tr = np.linalg.norm((kp[:, 5] + kp[:, 6]) / 2 - (kp[:, 11] + kp[:, 12]) / 2, axis=-1); tj = np.linalg.norm(J['Spine2'] - J['Hips'], axis=-1)
cr = (kp[:, 5] + kp[:, 6]) / 2; cj = (J['LeftArm'] + J['RightArm']) / 2
wrist_err = {s: np.linalg.norm((kp[:, k_] - cr) / tr[:, None] - (J[b] - cj) / tj[:, None], axis=-1) for s, k_, b in (('L', 9, 'LeftHand'), ('R', 10, 'RightHand'))}
# accents: speed curves of wrists and ankles (px/frame, 3-frame smoothing)
acc = {}
for n, k_, jb in (('L wrist', 9, 'LeftHand'), ('R wrist', 10, 'RightHand'), ('L ankle', 15, 'LeftFoot'), ('R ankle', 16, 'RightFoot')):
    sr = np.linalg.norm(np.gradient(uniform_filter1d(kp[:, k_], 3, axis=0), axis=0), axis=-1)
    sj = np.linalg.norm(np.gradient(uniform_filter1d(J[jb], 3, axis=0), axis=0), axis=-1)
    lags = range(-6, 7); c = [np.corrcoef(sr[max(0, -l):N - max(0, l)], sj[max(0, l):N - max(0, -l)])[0, 1] for l in lags]
    pr, _ = find_peaks(sr, prominence=np.percentile(sr, 75), distance=4); pj, _ = find_peaks(sj, prominence=np.percentile(sj, 75), distance=4)
    off = [int(pj[np.argmin(np.abs(pj - p))] - p) for p in pr] if len(pj) else []
    acc[n] = dict(best_lag_frames=int(list(lags)[int(np.nanargmax(c))]), corr_at_best=round(float(np.nanmax(c)), 3), corr_at_0=round(float(c[6]), 3),
                  ref_peaks=[int(p) for p in pr], peak_offsets_frames=off, peaks_within_1_frame=f'{sum(abs(o) <= 1 for o in off)}/{len(off)}')
# feet
sole = np.array([f['sole_min_z'] for f in dump['frames']]); sxy = np.array([f['sole_xy'] for f in dump['frames']])
plant = {'L': rt['plantL'], 'R': rt['plantR']}; feet_q = {}
for i, s in enumerate('LR'):
    p = plant[s]; slide = []
    runs = []; t = 0
    while t < N:
        u = t
        while u < N and p[u] == p[t]: u += 1
        if p[t]: runs.append((t, u - 1))
        t = u
    for a, b in runs:
        d = np.linalg.norm(sxy[a:b + 1, i] - sxy[a, i], axis=-1); slide.append(float(d.max()))
    feet_q[s] = dict(sole_min_z_min_m=round(float(sole[:, i].min()), 4), sole_min_z_max_m=round(float(sole[:, i].max()), 4),
                     penetration_frames=[int(x) for x in np.nonzero(sole[:, i] < -0.005)[0]], float_frames=[int(x) for x in np.nonzero(sole[:, i] > 0.01)[0]],
                     planted_runs=runs, max_slide_in_plant_m=round(max(slide) if slide else 0, 4), mean_slide_in_plant_m=round(float(np.mean(slide)) if slide else 0, 4))
Em = np.nanmean(E, 1)
res = dict(frames=N, limb_orientation_error_deg=summary, overall_limb_error_median_deg=round(float(np.nanmedian(E)), 1),
           wrist_position_error_torso_lengths={s: dict(median=round(float(np.median(v)), 3), p90=round(float(np.percentile(v, 90)), 3)) for s, v in wrist_err.items()},
           worst_frames=[int(i) for i in np.argsort(-Em)[:12]], per_frame_mean_error_deg=np.round(Em, 1).tolist(), accents=acc, feet=feet_q)
json.dump(res, open(sys.argv[5], 'w'), indent=1)
print('overall median limb error %.1f deg' % res['overall_limb_error_median_deg'])
for n, v in summary.items(): print(f'  {n:14s} median {v["median"]:5.1f} p90 {v["p90"]:5.1f} max {v["max"]:5.1f}  >30deg: {len(v["frames_over_30"])} frames (excl {v["frames_excluded_foreshortened"]})')
for n, v in acc.items(): print(f'  {n}: lag {v["best_lag_frames"]} (r={v["corr_at_best"]}, r0={v["corr_at_0"]}), peaks within 1 frame {v["peaks_within_1_frame"]}')
for s, v in feet_q.items(): print(f'  foot {s}: sole z {v["sole_min_z_min_m"]}..{v["sole_min_z_max_m"]} m, penetration {len(v["penetration_frames"])} f, float {len(v["float_frames"])} f, max slide in plant {v["max_slide_in_plant_m"]} m')
print('wrist pos err (torso lengths)', res['wrist_position_error_torso_lengths']); print('worst frames', res['worst_frames'])

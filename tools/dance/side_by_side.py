"""Internal QA video: reference (left) and Joe (right) on the same timeline, 1080x960 @ 29.97 fps (the source rate,
so every source frame meets its Joe frame), skeleton overlay on both panels, frame number and per-frame limb error.
usage: python side_by_side.py REF_FRAMES JOE_FRAMES DW_ANNOT.npz JOE_QA_DUMP.json QA.json REF.mp4 OUT.mp4 [--no-overlay]"""
import sys, json, os, subprocess, tempfile, numpy as np, cv2
rf, jf, kpf, dumpf, qaf, refmp4, out = sys.argv[1:8]; ov = '--no-overlay' not in sys.argv
kp = np.load(kpf)['kp'] * (540 / 576); ann = set(np.load(kpf)['annotated'].tolist()) if 'annotated' in np.load(kpf) else set()
D = json.load(open(dumpf))['frames']; Q = json.load(open(qaf)); E = Q['per_frame_mean_error_deg']
EDG = [(5, 7, 'L'), (7, 9, 'L'), (6, 8, 'R'), (8, 10, 'R'), (5, 6, 'C'), (5, 11, 'L'), (6, 12, 'R'), (11, 12, 'C'), (11, 13, 'L'), (13, 15, 'L'), (12, 14, 'R'), (14, 16, 'R')]
JMAP = {5: 'LeftArm', 6: 'RightArm', 7: 'LeftForeArm', 8: 'RightForeArm', 9: 'LeftHand', 10: 'RightHand', 11: 'LeftUpLeg', 12: 'RightUpLeg', 13: 'LeftLeg', 14: 'RightLeg', 15: 'LeftFoot', 16: 'RightFoot'}
COL = {'L': (60, 60, 255), 'R': (255, 120, 40), 'C': (0, 220, 255)}
tmp = tempfile.mkdtemp()
for i in range(len(D)):
    a = cv2.resize(cv2.imread(f'{rf}/f{i + 1:03d}.png'), (540, 960)); b = cv2.imread(f'{jf}/joe_{i + 1:04d}.png')
    if ov:
        for p, q, s in EDG:
            cv2.line(a, tuple(int(v) for v in kp[i, p]), tuple(int(v) for v in kp[i, q]), COL[s], 2, cv2.LINE_AA)
            cv2.line(b, tuple(int(v) for v in D[i]['joints'][JMAP[p]]), tuple(int(v) for v in D[i]['joints'][JMAP[q]]), COL[s], 2, cv2.LINE_AA)
    for im, t in ((a, f'REFERENCE  f{i:03d}' + ('  (arms hand-annotated)' if i in ann else '')), (b, f'JOE  f{i:03d}  limb err {E[i]:.0f} deg')):
        cv2.rectangle(im, (0, 0), (540, 34), (0, 0, 0), -1); cv2.putText(im, t, (8, 24), 0, 0.62, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(f'{tmp}/s{i:04d}.png', np.hstack([a, b]))
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', '30000/1001', '-i', f'{tmp}/s%04d.png', '-i', refmp4, '-map', '0:v', '-map', '1:a?',
                '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-af', 'apad', '-c:a', 'aac', '-b:a', '128k', '-shortest', out], check=True)
print('wrote', out)

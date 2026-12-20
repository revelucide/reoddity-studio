"""Old rig vs new rig rendered regression: per-clip pixel difference + an old | new | diff x8 side-by-side MP4.

    python regress_compare.py OLD_DIR NEW_DIR OUT_DIR
OLD_DIR/NEW_DIR hold <CLIP>/f###.png from regress_render.py. Writes OUT_DIR/regression_pixel_diff.json and
OUT_DIR/regression_side_by_side.mp4 (all clips in sequence, 30 fps, labelled).
"""
import sys, os, json, glob, subprocess
import numpy as np, cv2

OLD, NEW, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True); tmp = os.path.join(OUT, '_sbs'); os.makedirs(tmp, exist_ok=True)
rep = {}; k = 0
for clip in sorted(os.listdir(OLD)):
    fo = sorted(glob.glob(f'{OLD}/{clip}/f*.png')); fn = sorted(glob.glob(f'{NEW}/{clip}/f*.png'))
    assert [os.path.basename(x) for x in fo] == [os.path.basename(x) for x in fn], clip
    mx, mean, over = 0, [], []
    for a_, b_ in zip(fo, fn):
        A = cv2.imread(a_); B = cv2.imread(b_); D = cv2.absdiff(A, B).max(2)
        mx = max(mx, int(D.max())); mean.append(float(D.mean())); over.append(float((D > 8).mean() * 100))
        dv = cv2.cvtColor(np.clip(D.astype(np.int32) * 8, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        row = np.hstack([A, B, dv])
        for i, t in enumerate(('OLD MC_01 v3', 'NEW v3.1 hands', 'DIFF x8')):
            cv2.putText(row, t, (8 + i * A.shape[1], 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        cv2.putText(row, clip, (8, A.shape[0] - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        cv2.imwrite(f'{tmp}/s{k:05d}.png', row); k += 1
    rep[clip] = dict(frames=len(fo), max_abs_diff_0_255=mx, mean_abs_diff=round(float(np.mean(mean)), 4),
                     worst_frame_pct_pixels_over_8=round(max(over), 4))
    print(clip, rep[clip])
json.dump(dict(metric='per-pixel max channel |old-new| on 8-bit renders; pct = share of pixels differing by more than 8 levels',
               clips=rep), open(f'{OUT}/regression_pixel_diff.json', 'w'), indent=1)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '15', '-i', f'{tmp}/s%05d.png', '-vf', 'pad=ceil(iw/2)*2:ceil(ih/2)*2',
                '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', f'{OUT}/regression_side_by_side.mp4'], check=True)
print('WROTE', OUT)

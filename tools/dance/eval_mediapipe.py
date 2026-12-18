"""Score MediaPipe Pose Landmarker runs against the dancer's colour-key silhouette: share of frames with a detection,
and share of detected body landmarks (11-32) that fall on the dilated silhouette (i.e. on the dancer, not a background figure).
usage: python eval_mediapipe.py MASK_DIR RUN.npz [RUN.npz ...]"""
import sys, glob, numpy as np, cv2
masks = [cv2.dilate(cv2.imread(f, 0), np.ones((31, 31), np.uint8)) > 0 for f in sorted(glob.glob(f'{sys.argv[1]}/*.png'))]
for p in sys.argv[2:]:
    img = np.load(p)['img']; det = np.isfinite(img[:, 0, 0]); on = []
    for i in np.nonzero(det)[0]:
        xy = img[i, 11:33, :2].round().astype(int); x = np.clip(xy[:, 0], 0, 575); y = np.clip(xy[:, 1], 0, 1023)
        on.append(masks[i][y, x].mean())
    print(p, 'frames detected %d/%d' % (det.sum(), len(det)), 'landmarks on dancer %.1f%%' % (100 * np.mean(on) if on else 0))

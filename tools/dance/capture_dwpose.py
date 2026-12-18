"""Top-down DWPose (RTMPose-l wholebody 133 kpts, ONNX) on the reference frames with test-time augmentation.

usage: python capture_dwpose.py FRAMES_DIR BBOX_JSON MODEL.onnx OUT.npz
Box: colour-key silhouette box, median-filtered over 5 frames; head top = bottom - 1.3 x median body height
(the key misses the pale head). Variants: pad {1.1,1.25,1.4} x yscale {1.0,0.85} x hflip {0,1}.
Output: kp (V,N,133,2) image px, score (V,N,133), variants (V,3)."""
import sys, glob, json, numpy as np, cv2, onnxruntime as ort
from scipy.ndimage import median_filter
frames, bbox, model, out = sys.argv[1:5]
sess = ort.InferenceSession(model, providers=['CPUExecutionProvider'])
W, H = 288, 384
mean = np.array([123.675, 116.28, 103.53]); std = np.array([58.395, 57.12, 57.375])
files = sorted(glob.glob(f'{frames}/*.png'))
b = np.array(json.load(open(bbox)), float)
b = median_filter(b, size=(5, 1), mode='nearest')
hb = np.median(b[:, 3] - b[:, 1]); b[:, 1] = b[:, 3] - 1.3 * hb
# wholebody flip pairs (COCO-WholeBody): body, feet, face, hands
FP = [(1,2),(3,4),(5,6),(7,8),(9,10),(11,12),(13,14),(15,16),(17,20),(18,21),(19,22)]
FP += [(23+i, 39-i) for i in range(8)] + [(40+i, 49-i) for i in range(5)] + [(54+0,54+0)]
FP += [(59,68),(60,67),(61,66),(62,65),(63,70),(64,69),(55,58),(56,57),(71,77),(72,76),(73,75),(78,82),(79,81),(83,87),(84,86),(88,90)]
FP += [(91+i, 112+i) for i in range(21)]
perm = np.arange(133)
for a_, b_ in FP: perm[a_], perm[b_] = b_, a_
imgs = [cv2.imread(f) for f in files]
V = [(p, ys, fl) for p in (1.1, 1.25, 1.4) for ys in (1.0, 0.85) for fl in (0, 1)]
KP = np.zeros((len(V), len(files), 133, 2)); SC = np.zeros((len(V), len(files), 133))
for v, (pad, ys, fl) in enumerate(V):
    for i, im in enumerate(imgs):
        x0, y0, x1, y1 = b[i]; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        bw, bh = (x1 - x0) * pad, (y1 - y0) * pad
        sh = max(bh, bw / 0.75 * ys); sw = sh * 0.75 / ys
        sx, sy = W / sw, H / sh
        if fl: sx = -sx
        M = np.array([[sx, 0, W / 2 - sx * cx], [0, sy, H / 2 - sy * cy]], np.float32)
        crop = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR)
        x = ((crop[:, :, ::-1] - mean) / std).transpose(2, 0, 1)[None].astype(np.float32)
        a_, b_ = sess.run(None, {'input': x})
        px = a_[0].argmax(-1) / 2.0; py = b_[0].argmax(-1) / 2.0
        sc = np.minimum(a_[0].max(-1), b_[0].max(-1))
        k = np.stack([(px - M[0, 2]) / sx, (py - M[1, 2]) / sy], -1)
        if fl: k = k[perm]; sc = sc[perm]
        KP[v, i] = k; SC[v, i] = sc
    print('variant', V[v], 'mean body score', SC[v, :, :23].mean().round(3), flush=True)
np.savez(out, kp=KP, score=SC, variants=np.array(V), boxes=b)

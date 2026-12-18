"""Colour-key silhouette of the reference dancer (mint-green, low saturation) -> per-frame mask + bbox.
usage: python alien_mask.py FRAMES_DIR OUT_DIR   (writes masks/*.png and bbox.json)"""
import sys, glob, os, json, numpy as np, cv2
fr, out = sys.argv[1], sys.argv[2]
os.makedirs(f'{out}/masks', exist_ok=True)
boxes = []
for f in sorted(glob.glob(f'{fr}/*.png')):
    im = cv2.imread(f); h = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    m = cv2.inRange(h, (68, 30, 60), (92, 140, 255))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))  # largest blob = dancer
    m = np.where(lab == k, 255, 0).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    cv2.imwrite(f'{out}/masks/{os.path.basename(f)}', m)
    x, y, w, hh = cv2.boundingRect(m); boxes.append([x, y, x + w, y + hh])
json.dump(boxes, open(f'{out}/bbox.json', 'w'))
print(len(boxes), 'masks; bbox heights', min(b[3]-b[1] for b in boxes), max(b[3]-b[1] for b in boxes))

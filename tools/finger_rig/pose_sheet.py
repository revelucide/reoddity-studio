"""Assemble hand_shots.py renders into one labelled pose sheet: one row per pose, columns = views.
    python pose_sheet.py SHOT_DIR OUT.png POSE1,POSE2,... VIEW1,VIEW2,... [SIDE]"""
import sys, cv2, numpy as np
D, OUT, poses, views = sys.argv[1], sys.argv[2], sys.argv[3].split(','), sys.argv[4].split(',')
side = sys.argv[5] if len(sys.argv) > 5 else 'L'
rows = []
for p in poses:
    ims = [cv2.imread(f'{D}/{p}_{side}_{v}.png') for v in views]
    lab = np.full((ims[0].shape[0], 260, 3), 245, np.uint8)
    cv2.putText(lab, p.replace('_', ' '), (12, ims[0].shape[0] // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (40, 40, 40), 2)
    rows.append(np.hstack([lab] + ims))
head = np.full((50, rows[0].shape[1], 3), 245, np.uint8)
for i, v in enumerate(views):
    cv2.putText(head, v.upper(), (260 + i * (rows[0].shape[1] - 260) // len(views) + 20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (40, 40, 40), 2)
cv2.imwrite(OUT, np.vstack([head] + rows))

"""Run MediaPipe Pose Landmarker over extracted reference frames and save raw landmarks.

usage: python capture_mediapipe.py FRAMES_DIR MODEL.task OUT.npz [--mode video|image]
Saves per frame: 33 image landmarks (x,y in px, z, visibility, presence) and 33 world landmarks (m, hip-centred).
Missing detections are NaN. Deterministic for a given model file and frame set.
"""
import sys, glob, os, argparse
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision

ap = argparse.ArgumentParser()
ap.add_argument('frames'); ap.add_argument('model'); ap.add_argument('out')
ap.add_argument('--mode', default='video'); ap.add_argument('--fps', type=float, default=30000/1001)
a = ap.parse_args()
files = sorted(glob.glob(os.path.join(a.frames, '*.png')))
mode = vision.RunningMode.VIDEO if a.mode == 'video' else vision.RunningMode.IMAGE
opt = vision.PoseLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=a.model), running_mode=mode,
                                   num_poses=1, min_pose_detection_confidence=0.3, min_pose_presence_confidence=0.3,
                                   min_tracking_confidence=0.3)
N = len(files)
img = np.full((N, 33, 5), np.nan); wld = np.full((N, 33, 3), np.nan)
with vision.PoseLandmarker.create_from_options(opt) as det:
    for i, f in enumerate(files):
        im = mp.Image.create_from_file(f)
        W, H = im.width, im.height
        r = det.detect_for_video(im, int(round(i * 1000 / a.fps))) if a.mode == 'video' else det.detect(im)
        if r.pose_landmarks:
            for j, l in enumerate(r.pose_landmarks[0]):
                img[i, j] = [l.x * W, l.y * H, l.z * W, l.visibility, l.presence]
            for j, l in enumerate(r.pose_world_landmarks[0]):
                wld[i, j] = [l.x, l.y, l.z]
np.savez(a.out, img=img, world=wld, files=np.array([os.path.basename(f) for f in files]))
print(a.model, a.mode, 'detected', int(np.isfinite(img[:, 0, 0]).sum()), '/', N)

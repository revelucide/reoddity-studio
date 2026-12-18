"""v2 side-by-side (internal QA only, the reference never goes in a reel): reference (left) | Joe (right), 1080x960 at the
source rate 29.97 fps so every source frame meets its Joe frame, with the reference audio. Frame number, key and
snap-hit markers on top.

    python sbs_v2.py REF_FRAMES JOE_FRAMES KEYS_V2.json REF.mp4 LABEL OUT.mp4
"""
import sys, json, subprocess, tempfile
import numpy as np, cv2

rf, jf, kf, refmp4, label, out = sys.argv[1:7]
K = json.load(open(kf))['keys']
key = {k['f']: k.get('built', {}).get('played_as', k['t']) for k in K}
tmp = tempfile.mkdtemp()
for i in range(158):
    a = cv2.resize(cv2.imread(f'{rf}/f{i + 1:03d}.png'), (540, 960)); b = cv2.resize(cv2.imread(f'{jf}/joe_{i + 1:04d}.png'), (540, 960))
    tag = ''
    if i in key: tag = '  KEY' + ('  SNAP HIT' if key[i] == 'snap' else '')
    for im, t in ((a, f'REFERENCE  f{i:03d}{tag}'), (b, f'JOE v2  {label}  f{i:03d}')):
        cv2.rectangle(im, (0, 0), (540, 34), (0, 0, 0), -1)
        cv2.putText(im, t, (8, 24), 0, 0.6, (80, 220, 255) if (im is a and tag) else (255, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(f'{tmp}/s{i:04d}.png', np.hstack([a, b]))
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', '30000/1001', '-i', f'{tmp}/s%04d.png', '-i', refmp4, '-map', '0:v', '-map', '1:a?',
                '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-af', 'apad', '-c:a', 'aac', '-b:a', '128k', '-shortest', out], check=True)
print('wrote', out)

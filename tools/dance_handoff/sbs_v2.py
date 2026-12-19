"""Side-by-side for the dance QA (internal only, the reference never goes in a reel): reference (left) | Joe (right),
1080x960 at the source rate 29.97 fps so every source frame meets its Joe frame, with the reference audio. Frame
number, beat and snap-hit markers on top. Needs Pillow + ffmpeg.

    python3 sbs_v2.py REF_FRAMES JOE_FRAMES BEATS.json REF.mp4 LABEL OUT.mp4
"""
import sys, json, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont

rf, jf, kf, refmp4, label, out = sys.argv[1:7]
K = json.load(open(kf))['keys']
key = {k['f']: k.get('built', {}).get('played_as', k['t']) for k in K}
try: font = ImageFont.load_default(size=18)
except TypeError: font = ImageFont.load_default()
tmp = tempfile.mkdtemp()
for i in range(158):
    a = Image.open(f'{rf}/f{i + 1:03d}.png').convert('RGB').resize((540, 960))
    b = Image.open(f'{jf}/joe_{i + 1:04d}.png').convert('RGB').resize((540, 960))
    tag = ('  BEAT' + ('  SNAP HIT' if key[i] == 'snap' else '')) if i in key else ''
    for im, t, col in ((a, f'REFERENCE  f{i:03d}{tag}', (255, 220, 80) if tag else (255, 255, 255)), (b, f'JOE  {label}  f{i:03d}', (255, 255, 255))):
        d = ImageDraw.Draw(im); d.rectangle([0, 0, 540, 34], fill=(0, 0, 0)); d.text((8, 7), t, fill=col, font=font)
    s = Image.new('RGB', (1080, 960)); s.paste(a, (0, 0)); s.paste(b, (540, 0)); s.save(f'{tmp}/s{i:04d}.png', compress_level=1)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', '30000/1001', '-i', f'{tmp}/s%04d.png', '-i', refmp4, '-map', '0:v', '-map', '1:a?',
                '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-af', 'apad', '-c:a', 'aac', '-b:a', '128k', '-shortest', out], check=True)
print('wrote', out)

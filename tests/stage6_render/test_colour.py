#!/usr/bin/env python3
"""The finished MP4 keeps the rendered colours: frames go through stage6_render_manager.assemble, the file must be labelled BT.709 and,
decoded the way a phone does (BT.709), match the PNGs. usage: python3 tests/stage6_render/test_colour.py   (needs ffmpeg)"""
import os, sys, subprocess, tempfile
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); sys.path.insert(0, os.path.join(R, 's6', 'engine'))
import stage6_render_manager as RM
from PIL import Image
fails = 0
def check(name, ok, info=''):
    global fails; fails += not ok; print(('PASS' if ok else 'FAIL'), name, info)
W, H, N = 540, 960, 6
COL = [(200, 60, 40), (255, 216, 77), (40, 120, 60), (210, 150, 120), (30, 60, 140), (180, 40, 120)]      # clothes, caption yellow, plant, skin, ...
d = tempfile.mkdtemp(); fr = f'{d}/frames'; os.makedirs(fr); im = Image.new('RGB', (W, H))
for i, c in enumerate(COL): im.paste(c, (0, i * 160, W, (i + 1) * 160))
for f in range(N): im.save(f'{fr}/f{f:04d}.png')
subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo', '-t', str(N / 30), f'{d}/a.wav'], check=True)
out = f'{d}/o.mp4'; RM.assemble(dict(frames=N, scenes=[dict(id='SC1', frames=[0, N - 1])]), dict(SC1=fr), f'{d}/a.wav', None, out, W, H)
tags = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=color_range,color_space,color_transfer,color_primaries,pix_fmt',
                       '-of', 'default=nw=1', out], capture_output=True, text=True).stdout.split()
check('labelled BT.709, limited range, yuv420p', set(tags) == {'pix_fmt=yuv420p', 'color_range=tv', 'color_space=bt709', 'color_transfer=bt709', 'color_primaries=bt709'}, tags)
subprocess.run(['ffmpeg', '-v', 'error', '-i', out, '-vf', 'scale=in_color_matrix=bt709:in_range=tv:flags=accurate_rnd+full_chroma_int,format=rgb24', '-frames:v', '1', f'{d}/d.png'], check=True)
got = Image.open(f'{d}/d.png').convert('RGB')
for i, c in enumerate(COL):
    p = got.getpixel((W // 2, i * 160 + 80)); check(f'colour {c} survives the encode (within 2 levels)', max(abs(a - b) for a, b in zip(p, c)) <= 2, p)
print('ALL PASS' if not fails else f'{fails} FAILED'); sys.exit(1 if fails else 0)

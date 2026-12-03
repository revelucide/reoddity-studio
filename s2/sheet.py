# assemble keysheet renders into one contact sheet. usage: sheet.py OUTPNG
import json, sys
from PIL import Image, ImageDraw
out = sys.argv[1]; files = json.load(open(out + '.json'))
names = list(dict.fromkeys(f[0] for f in files)); W, H = 270, 480
S = Image.new('RGB', (W * 3, (H + 22) * len(names)), 'white'); d = ImageDraw.Draw(S)
for r, n in enumerate(names):
    d.text((6, r * (H + 22) + 5), n, fill='black')
    for (nn, j, p, f) in files:
        if nn != n: continue
        im = Image.open(p)
        if im.size != (W, H): bg = Image.new('RGB', (W, H), (220, 222, 226)); bg.paste(im.resize((W, W)), (0, (H - W) // 2)); im = bg
        S.paste(im, (j * W, r * (H + 22) + 22)); d.text((j * W + 6, r * (H + 22) + 26), f'f{f}', fill='black')
S.save(out); print('sheet', S.size)

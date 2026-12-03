# MC_01 Stage 5 — painterly texture generator (deterministic; PIL + numpy). Used by the environment builder for the clean, colourful,
# 2D-inspired look: flat colour fields with soft brush strokes, gentle gradients and baked edge shading. Textures are cached by recipe hash.
import os, json, hashlib, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
FONT_BLACK = '/usr/share/fonts/opentype/inter/Inter-Black.otf'; FONT_BOLD = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'
def hexrgb(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def _rng(recipe): return random.Random(int(hashlib.sha256(json.dumps(recipe, sort_keys=True).encode()).hexdigest()[:12], 16))
def strokes(img, rnd, col, n, length, width, alpha, angle=None, jitter=18):
    """soft directional brush strokes in tints of col."""
    W, H = img.size; layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    for _ in range(n):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H); a = math.radians(angle if angle is not None else rnd.uniform(0, 180)) + rnd.uniform(-0.25, 0.25)
        L = rnd.uniform(0.5, 1.0) * length; c = tuple(max(0, min(255, int(v + rnd.uniform(-jitter, jitter)))) for v in col)
        d.line([(x - math.cos(a) * L / 2, y - math.sin(a) * L / 2), (x + math.cos(a) * L / 2, y + math.sin(a) * L / 2)], fill=c + (int(alpha * 255),), width=int(width * rnd.uniform(0.6, 1.2)))
    return Image.alpha_composite(img, layer.filter(ImageFilter.GaussianBlur(max(1, width / 4))))
def vgrad(img, top, bottom, strength=1.0):
    W, H = img.size; t = np.linspace(0, 1, H)[:, None, None]; a = np.array(hexrgb(top))[None, None, :]; b = np.array(hexrgb(bottom))[None, None, :]
    g = (a * (1 - t) + b * t) * np.ones((H, W, 3)); base = np.asarray(img.convert('RGB')).astype(float)
    return Image.fromarray(np.uint8(base * (1 - strength) + g * strength)).convert('RGBA')
def edge_shade(img, amount=0.18, width=0.08):
    """baked soft darkening toward the borders (painted ambient occlusion)."""
    W, H = img.size; x = np.minimum(np.linspace(0, 1, W), np.linspace(1, 0, W)); y = np.minimum(np.linspace(0, 1, H), np.linspace(1, 0, H))
    m = np.clip(np.minimum(x[None, :], y[:, None]) / width, 0, 1); f = 1 - amount * (1 - m) ** 2
    a = np.asarray(img.convert('RGB')).astype(float) * f[:, :, None]; return Image.fromarray(np.uint8(a)).convert('RGBA')
def paint(recipe, outdir):
    """recipe: dict(kind=..., colors..., size=...) -> cached PNG path."""
    os.makedirs(outdir, exist_ok=True); key = hashlib.sha256(json.dumps(recipe, sort_keys=True).encode()).hexdigest()[:16]
    path = f'{outdir}/{recipe["kind"]}_{key}.png'
    if os.path.exists(path): return path
    rnd = _rng(recipe); S = recipe.get('size', 512); k = recipe['kind']; base = hexrgb(recipe.get('color', '#cccccc'))
    img = Image.new('RGBA', (S, S), base + (255,))
    if k == 'flat':                                   # painted flat colour (props)
        img = strokes(img, rnd, base, 260, S * 0.35, S * 0.05, 0.18); img = edge_shade(img, recipe.get('edge', 0.15))
    elif k == 'floor_tiles':                          # rubber gym tiles with speckle
        img = strokes(img, rnd, base, 300, S * 0.4, S * 0.05, 0.15)
        d = ImageDraw.Draw(img); n = recipe.get('tiles', 4); lc = hexrgb(recipe.get('line', '#000000'))
        for i in range(1, n): d.line([(i * S / n, 0), (i * S / n, S)], fill=lc + (90,), width=3); d.line([(0, i * S / n), (S, i * S / n)], fill=lc + (90,), width=3)
        sp = hexrgb(recipe.get('speckle', '#ffffff'))
        for _ in range(int(S * S / 260)): x, y = rnd.uniform(0, S), rnd.uniform(0, S); r = rnd.uniform(0.6, 1.6); d.ellipse([x - r, y - r, x + r, y + r], fill=sp + (rnd.randint(40, 120),))
    elif k == 'wood':                                 # warm planks (office floor)
        d = ImageDraw.Draw(img); n = 6
        for i in range(n):
            c = tuple(max(0, min(255, v + rnd.randint(-14, 14))) for v in base); d.rectangle([0, i * S / n, S, (i + 1) * S / n], fill=c + (255,))
        img = strokes(img, rnd, base, 400, S * 0.6, S * 0.012, 0.25, angle=0, jitter=26); d = ImageDraw.Draw(img)
        for i in range(1, n): d.line([(0, i * S / n), (S, i * S / n)], fill=(60, 40, 25, 110), width=2)
    elif k == 'wall':                                 # painted wall with a colour band
        img = vgrad(img, recipe['top'], recipe['bottom'], 1.0); img = strokes(img, rnd, hexrgb(recipe['top']), 200, S * 0.5, S * 0.06, 0.12, angle=90)
        if recipe.get('band'):
            d = ImageDraw.Draw(img); y0, y1 = recipe.get('band_y', (0.62, 0.70)); bc = hexrgb(recipe['band'])
            d.rectangle([0, S * y0, S, S * y1], fill=bc + (255,)); d.rectangle([0, S * (y1 + 0.015), S, S * (y1 + 0.03)], fill=bc + (255,))
        img = strokes(img, rnd, hexrgb(recipe['bottom']), 80, S * 0.5, S * 0.04, 0.08, angle=90)
    elif k == 'sky_city':                             # simulated depth backdrop seen through windows
        img = vgrad(img, recipe['sky_top'], recipe['sky_bottom'], 1.0); d = ImageDraw.Draw(img)
        for layer, (col, hmin, hmax) in enumerate(recipe['layers']):
            c = hexrgb(col); x = 0
            while x < S:
                w = rnd.uniform(S * 0.05, S * 0.14); h = rnd.uniform(hmin, hmax) * S
                d.rectangle([x, S - h, x + w, S], fill=c + (255,))
                if layer == len(recipe['layers']) - 1:
                    for wy in np.arange(S - h + 10, S - 6, 14):
                        for wx in np.arange(x + 6, x + w - 6, 12):
                            if rnd.random() < 0.55: d.rectangle([wx, wy, wx + 5, wy + 7], fill=hexrgb(recipe.get('window', '#ffe9a8')) + (200,))
                x += w + rnd.uniform(1, S * 0.02)
        img = img.filter(ImageFilter.GaussianBlur(1.2))
    elif k == 'sign':                                 # story signage: painted board + crisp bold lettering
        W_, H_ = recipe.get('px', (1024, 640)); img = Image.new('RGBA', (W_, H_), base + (255,))
        img = strokes(img, rnd, base, 160, W_ * 0.3, H_ * 0.06, 0.14); img = edge_shade(img, 0.22, 0.05); d = ImageDraw.Draw(img)
        bw = int(H_ * 0.035); d.rectangle([bw, bw, W_ - bw, H_ - bw], outline=hexrgb(recipe.get('border', '#222222')) + (255,), width=bw)
        lines = recipe['lines']; sizes = recipe.get('sizes', [0.34] * len(lines)); cols = recipe.get('ink', ['#222222'] * len(lines))
        total = sum(sizes) * H_ * 1.12; y = (H_ - total) / 2
        for txt, sz, col in zip(lines, sizes, cols):
            f = ImageFont.truetype(FONT_BLACK, int(sz * H_)); tw = d.textlength(txt, font=f)
            while tw > W_ * 0.86: sz *= 0.95; f = ImageFont.truetype(FONT_BLACK, int(sz * H_)); tw = d.textlength(txt, font=f)
            d.text(((W_ - tw) / 2, y), txt, font=f, fill=hexrgb(col) + (255,)); y += sz * H_ * 1.12
    elif k == 'poster':                               # decorative poster: shapes + short word
        W_, H_ = recipe.get('px', (512, 720)); img = Image.new('RGBA', (W_, H_), base + (255,)); d = ImageDraw.Draw(img)
        for i, c in enumerate(recipe.get('shapes', [])):
            cx, cy, r = rnd.uniform(0.2, 0.8) * W_, rnd.uniform(0.2, 0.6) * H_, rnd.uniform(0.15, 0.3) * W_
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=hexrgb(c) + (255,)) if i % 2 == 0 else d.rectangle([cx - r, cy - r * 0.6, cx + r, cy + r * 0.6], fill=hexrgb(c) + (255,))
        if recipe.get('word'):
            f = ImageFont.truetype(FONT_BLACK, int(H_ * 0.13)); tw = d.textlength(recipe['word'], font=f)
            d.text(((W_ - tw) / 2, H_ * 0.76), recipe['word'], font=f, fill=hexrgb(recipe.get('ink', '#ffffff')) + (255,))
        img = strokes(img, rnd, base, 90, W_ * 0.3, W_ * 0.04, 0.10); img = edge_shade(img, 0.2, 0.04)
    elif k == 'mirror':
        img = vgrad(img, recipe['top'], recipe['bottom'], 1.0); d = ImageDraw.Draw(img)
        for i in range(3): x = S * (0.15 + 0.25 * i); d.polygon([(x, 0), (x + S * 0.08, 0), (x - S * 0.25, S), (x - S * 0.33, S)], fill=(255, 255, 255, 50))
    elif k == 'belt':
        img = strokes(img, rnd, base, 200, S * 0.9, S * 0.01, 0.3, angle=0, jitter=10)
    img.convert('RGB').save(path); return path

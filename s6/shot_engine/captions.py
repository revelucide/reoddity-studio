"""Studio caption standard (owner, 2026-12-26): one line, white with a black outline, the spoken word in yellow, fixed in the bottom safe area.
captions.json = [{"start": s, "end": s, "words": [["Joe", 0.0], ["was", 0.4], ...]}, ...] with checked word times (seconds)."""
from PIL import Image, ImageDraw, ImageFont
FONT = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'; WHITE, YELLOW, BLACK = '#FFFFFF', '#FFD84D', '#000000'; SIZE, OUTLINE, CENTRE, WIDTH, SS = 92 / 1920, 8 / 1920, .80 - 30 / 960, .90, 2
def _fit(words, W, H):
    f = ImageFont.truetype(FONT, int(SIZE * H * SS)); t = ' '.join(words); w = f.getlength(t)
    if w > W * SS * WIDTH: f = f.font_variant(size=int(f.size * W * SS * WIDTH / w)); w = f.getlength(t)
    return f, w
def draw(words, k, W, H):
    """picture (W wide) of one card with word k highlighted"""
    f, w = _fit(words, W, H); h = round(130 * H / 960); im = Image.new('RGBA', (W * SS, h * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(im); o = int(OUTLINE * H * SS)
    for p in (0, 1):
        x = (W * SS - w) / 2
        for i, q in enumerate(words): d.text((x, h * SS / 2), q, font=f, anchor='lm', fill=YELLOW if i == k else WHITE, stroke_width=o if p == 0 else 0, stroke_fill=BLACK); x += f.getlength(q + ' ')
    return im.resize((W, h), Image.LANCZOS)
def top(H): return round(H * CENTRE) - round(130 * H / 960) // 2
def boxes(cards, fps=30, W=540, H=960):
    out = []
    for c in cards: w = _fit([a for a, _ in c['words']], W, H)[1] / SS + 8; out.append([round(c['start'] * fps), round(c['end'] * fps), [(W - w) / 2 / W, CENTRE - 23 / 960, (W + w) / 2 / W, CENTRE + 23 / 960]])
    return out
def problems(cards, max_words=4):
    """list of rule breaks: order, overlap, too many words, a word outside its card"""
    P = []
    for i, c in enumerate(cards):
        t = [b for _, b in c['words']]; n = ' '.join(a for a, _ in c['words'])
        if not c['words'] or len(c['words']) > max_words: P.append(f'card {i} "{n}": {len(c["words"])} words')
        if t != sorted(t) or (t and (t[0] < c['start'] - .02 or t[-1] >= c['end'])): P.append(f'card {i} "{n}": word times do not fit the card')
        if i and c['start'] < cards[i - 1]['end'] - 1e-6: P.append(f'card {i} "{n}": starts before the last one ends')
    return P
class Burn:
    def __init__(s, cards, W, H): s.C, s.W, s.H, s.y, s.m = cards, W, H, top(H), {}
    def on(s, im, t):
        for i, c in enumerate(s.C):
            if c['start'] <= t < c['end']:
                k = max(j for j, (w, a) in enumerate(c['words']) if j == 0 or a <= t + 1e-6)
                if (i, k) not in s.m: s.m[i, k] = draw([a for a, _ in c['words']], k, s.W, s.H)
                q = s.m[i, k]; im.paste(q, (0, s.y), q); break
        return im

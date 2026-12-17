#!/usr/bin/env python3
"""Builds the C2 screen graphics (owner decision 2026-12-17, Q6: boss messages appear on Joe's monitor as an email/notification on the
screen plane, Warm Studio palette, caption font). Pure PIL: writes library/graphics/screens/<id>.png (1280x768, the office monitor's
0.51 x 0.306 m screen) and prints their sha256 for library_graphics.json. Text comes only from the approved EP001 script.
usage: python3 library/graphics/build_screens.py"""
import os, hashlib
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = f'{HERE}/screens'
W, H = 1280, 768
FONT_DIR = '/usr/share/fonts/opentype/inter'                          # caption font (Inter), same files the caption generator uses
F = lambda w, s: ImageFont.truetype(f'{FONT_DIR}/Inter-{w}.otf', s)
P = dict(cream='#E2D3BE', cream_shade='#D6C6AF', ceiling='#F1EADF', teal='#5E8C86', teal_deep='#3F6762', terracotta='#C8643B',
         mustard='#E9B949', story_red='#B3261E', charcoal='#30353A', graphite='#454B52', steel='#B6BCC2', ink='#1E2226')  # Warm Studio palette
def fit(d, text, weight, size, max_w):
    while size > 20 and d.textlength(text, font=F(weight, size)) > max_w: size -= 2
    return F(weight, size)
def centered(d, y, text, font, fill):
    d.text(((W - d.textlength(text, font=font)) / 2, y), text, font=font, fill=fill)
def desktop():
    im = Image.new('RGB', (W, H), P['teal_deep']); d = ImageDraw.Draw(im)
    d.rectangle([0, H - 64, W, H], fill=P['charcoal'])                                # task bar
    for i, c in enumerate(('terracotta', 'mustard', 'teal', 'steel')): d.rounded_rectangle([40 + i * 70, H - 50, 84 + i * 70, H - 14], 8, fill=P[c])
    d.text((W - 150, H - 50), '9:00', font=F('Bold', 30), fill=P['cream'])
    return im, d
def toast(subject, kicker):
    im, d = desktop()
    x0, y0, x1, y1 = 170, 120, W - 170, 610                           # inside the central 3/4: a tight vertical insert crops the sides
    d.rounded_rectangle([x0 + 10, y0 + 14, x1 + 10, y1 + 14], 36, fill='#2A4744')          # shadow
    d.rounded_rectangle([x0, y0, x1, y1], 36, fill=P['ceiling'])
    d.ellipse([x0 + 50, y0 + 50, x0 + 170, y0 + 170], fill=P['mustard'])                 # bell badge
    cx, cy = x0 + 110, y0 + 110                                                          # bell: dome, flared rim, clapper
    d.pieslice([cx - 30, cy - 38, cx + 30, cy + 22], 180, 360, fill=P['ink']); d.rectangle([cx - 30, cy - 8, cx + 30, cy + 18], fill=P['ink'])
    d.rounded_rectangle([cx - 40, cy + 14, cx + 40, cy + 26], 6, fill=P['ink']); d.ellipse([cx - 10, cy + 26, cx + 10, cy + 44], fill=P['ink'])
    d.text((x0 + 210, y0 + 62), kicker, font=F('Bold', 46), fill=P['teal_deep'])
    d.text((x0 + 210, y0 + 122), 'From: Boss', font=F('SemiBold', 38), fill=P['graphite'])
    words = subject.split(' '); lines = [subject]
    if d.textlength(subject, font=F('ExtraBold', 96)) > x1 - x0 - 100 and len(words) > 1: lines = [' '.join(words[:len(words) // 2]), ' '.join(words[len(words) // 2:])]
    fs = min(fit(d, l, 'ExtraBold', 104, x1 - x0 - 100).size for l in lines); f = F('ExtraBold', fs); y = y0 + 205 if len(lines) > 1 else y0 + 262
    for l in lines: d.text((x0 + 50, y), l, font=f, fill=P['ink']); y += fs * 1.05
    return im
def mail(headline, color, size=150, sub=None):
    im, d = desktop()
    x0, y0, x1, y1 = 150, 40, W - 150, H - 96
    d.rounded_rectangle([x0, y0, x1, y1], 26, fill=P['ceiling'])
    d.rounded_rectangle([x0, y0, x1, y0 + 92], 26, fill=P['teal']); d.rectangle([x0, y0 + 60, x1, y0 + 92], fill=P['teal'])
    d.text((x0 + 40, y0 + 20), 'Inbox', font=F('ExtraBold', 48), fill=P['ceiling'])
    for i, c in enumerate(('terracotta', 'mustard', 'cream')): d.ellipse([x1 - 150 + i * 44, y0 + 30, x1 - 118 + i * 44, y0 + 62], fill=P[c])
    d.text((x0 + 40, y0 + 118), 'From: Boss', font=F('Bold', 40), fill=P['graphite'])
    d.text((x0 + 40, y0 + 166), 'To: Everyone', font=F('SemiBold', 36), fill=P['graphite'])
    d.line([x0 + 40, y0 + 226, x1 - 40, y0 + 226], fill=P['cream_shade'], width=4)
    lines = headline.split('\n'); fs = min(fit(d, l, 'ExtraBold', size, x1 - x0 - 100).size for l in lines); f = F('ExtraBold', fs)
    tot = len(lines) * fs * 1.08; y = y0 + 226 + (y1 - y0 - 226 - tot) / 2 - (24 if sub else 0)
    for l in lines:
        centered(d, y, l, f, P[color]); y += fs * 1.08
    if sub: centered(d, y + 6, sub, F('Bold', 44), P['graphite'])
    return im
SCREENS = {
    'ep_scr_announcement': lambda: toast('Company-wide announcement', 'New message'),                 # S27 "His boss sends a company-wide announcement."
    'ep_scr_great_news':   lambda: mail('Great news,\neveryone!', 'teal_deep', 150),                    # S29 "Great news, everyone!"
    'ep_scr_16h_shifts':   lambda: mail('16-HOUR\nSHIFTS', 'story_red', 170),                           # S32 "...we're introducing sixteen hour shifts!"
    'ep_scr_notification': lambda: toast('New notification', 'New message'),                           # S42 "another notification appears."
    'ep_scr_meeting':      lambda: mail('MANDATORY\nTEAM-BUILDING\nMEETING', 'terracotta', 112),        # S43 "Mandatory team-building meeting."
    'ep_scr_same_salary':  lambda: mail('SAME\nSALARY', 'story_red', 150, sub='of course.'),                # S33 "Same salary, of course." (comedy pass, O8)
}
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    only = [x for x in os.environ.get('SCREENS_ONLY', '').split(',') if x]
    for k, fn in SCREENS.items():
        if only and k not in only: continue
        p = f'{OUT}/{k}.png'; fn().save(p, optimize=False); print(k, hashlib.sha256(open(p, 'rb').read()).hexdigest())

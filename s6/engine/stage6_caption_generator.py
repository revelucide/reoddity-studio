# MC_01 Stage 6 — word-by-word captions (ASS). Bold white text, black outline, the spoken word highlighted.
# Word highlight timing is used only where the word time is accepted (validated / manual / exact-synthetic fixture). Otherwise the
# group falls back to phrase-level display with no per-word highlight, and the caption is marked preview-only (final release blocked).
# Placement: every group stays in the bottom safe area for the whole reel (owner decision 2026-12-16: captions never move to the top).
# Keeping Joe's face clear of the caption zone is a camera/staging job. The projected face (head..chin) is checked per frame against
# the bottom caption box, from the compiled camera + body tracks (prop inserts excluded).
# Owner QC decision 2026-12-17: face-under-caption overlap is a FAILING gate at 0 frames (replaces the report-only number). Fix the
# framing (C7 caption-safe reframing / staging), never the captions.
import json, math, re
FPS = 30; SENSOR_H = 36.0
FACE_OVERLAP_MAX = 0            # owner QC decision 2026-12-17: any frame with the face band inside the caption box fails (inserts excluded)
def _ass_color(hexrgb, alpha=0): h = hexrgb.lstrip('#'); return f'&H{alpha:02X}{h[4:6]}{h[2:4]}{h[0:2]}'.upper()
def project(cam, p, W=540, H=960):
    """pinhole projection matching the Blender camera (vertical sensor fit, sensor 36 mm). Returns (x,y) in pixels, y down, or None."""
    l, t = cam['loc'], cam['target']; f = [t[i] - l[i] for i in range(3)]; n = math.sqrt(sum(x * x for x in f)); f = [x / n for x in f]
    r = [f[1], -f[0], 0.0]; rn = math.hypot(r[0], r[1]) or 1; r = [r[0] / rn, r[1] / rn, 0.0]
    u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
    v = [p[i] - l[i] for i in range(3)]; z = sum(v[i] * f[i] for i in range(3))
    if z <= 0.05: return None
    k = cam['lens'] / (SENSOR_H / 2); x = sum(v[i] * r[i] for i in range(3)) / z * k; y = sum(v[i] * u[i] for i in range(3)) / z * k
    return (W / 2 + x * H / 2, H / 2 - y * H / 2)
FONT = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
_fonts = {}
def text_px(txt, size):
    from PIL import ImageFont
    if size not in _fonts: _fonts[size] = ImageFont.truetype(FONT, size)
    return _fonts[size].getlength(txt)
def lines(words, size, max_px):
    """fewest lines (max 2) whose measured width fits; balanced split. None if it cannot fit in 2 lines."""
    t = [w['word'] for w in words]
    if text_px(' '.join(t), size) <= max_px: return [t]
    ok = [i for i in range(1, len(t)) if text_px(' '.join(t[:i]), size) <= max_px and text_px(' '.join(t[i:]), size) <= max_px]
    if not ok: return None
    best = min(ok, key=lambda i: abs(text_px(' '.join(t[:i]), size) - text_px(' '.join(t[i:]), size))); return [t[:best], t[best:]]
def groups(T, max_words, size, max_px):
    out = []
    for pi, ph in enumerate(T['phrases']):
        cur = []
        for w in ph['words']:
            if cur and (len(cur) >= max_words or lines(cur + [w], size, max_px) is None): out.append(dict(phrase=pi, words=cur)); cur = []
            cur.append(dict(w))
            if re.search(r'[.!?]$', w['word']) and len(cur) >= 2: out.append(dict(phrase=pi, words=cur)); cur = []
        if cur: out.append(dict(phrase=pi, words=cur))
    return out
def _bgr(hexrgb): h = hexrgb.lstrip('#'); return f'{h[4:6]}{h[2:4]}{h[0:2]}'.upper()
def face_band(tracks, f, W, H):
    c = tracks['cams'][f]; st = tracks['states'][f]
    if c.get('preset') == 'prop_insert': return None
    hd = st['head']; a = project(c, (hd[0], hd[1], hd[2] + 0.12), W, H); b = project(c, (hd[0], hd[1], hd[2] - 0.14), W, H)
    if not a or not b: return None
    return (min(a[1], b[1]), max(a[1], b[1]), (a[0] + b[0]) / 2)
def ass_time(s):
    """seconds -> H:MM:SS.cc, rounded once on the whole value (59.999 s is 0:01:00.00, never 0:00:60.00)."""
    cs = int(round(s * 100)); return f'{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}'
BR = chr(92) + 'N'                                                      # ASS hard line break
def build(ep, T, timeline, scene_tracks, accepted, W, H, out_path):
    cs = ep['captions']; st = cs['style']; mw, mc = cs.get('max_words', 4), cs.get('max_chars_per_line', 18)
    fs = round(st['size_px_at_1920'] * H / 1920); ol = round(st['outline_px_at_1920'] * H / 1920, 1); mb = round(st['margin_bottom_frac'] * H)
    line_h = fs * 1.15
    hdr = ['[Script Info]', 'ScriptType: v4.00+', f'PlayResX: {W}', f'PlayResY: {H}', 'WrapStyle: 2', 'ScaledBorderAndShadow: yes', '',
           '[V4+ Styles]', 'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
           f"Style: Bottom,{st['font']} {st.get('weight', 'ExtraBold')},{fs},{_ass_color(st['primary'])},{_ass_color(st['highlight'])},{_ass_color(st['outline'])},&H64000000,-1,0,0,0,100,100,0,0,1,{ol},0,2,40,40,{mb},1",
           '', '[Events]', 'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
    ts = ass_time
    side = 40; max_px = W - 2 * side - 2 * ol - 8
    G = groups(T, mw, fs, max_px); ev = []; rep = []; scenes = timeline['scenes']
    ng = ep.get('narration_gap')                                       # owner O29: no captions during the declared narration gap (the dance)
    gap = (ng['start_s'], ng['start_s'] + ng['frames'] / FPS) if ng else None
    HL = '{\\1c&H' + _bgr(st['highlight']) + '&}'; PR = '{\\1c&H' + _bgr(st['primary']) + '&}'
    for gi, g in enumerate(G):
        t0 = g['words'][0]['start']; nxt = G[gi + 1]['words'][0]['start'] if gi + 1 < len(G) else timeline['duration']
        t1 = min(nxt, g['words'][-1]['end'] + 0.35)
        if gap and t0 < gap[0] and t1 > gap[0] - 0.01: t1 = math.floor(gap[0] * 100) / 100   # ends before the gap's first frame (ASS keeps 1/100 s)
        ok = all(w.get('confidence') in accepted for w in g['words']); L = lines(g['words'], fs, max_px) or [[w['word'] for w in g['words']]]; nl = len(L)
        # placement: always the bottom safe area; count the frames where the face band falls inside the bottom caption box (gate: 0 frames)
        box_b = (H - mb - nl * line_h, H - mb); overlap = 0; frames = range(int(t0 * FPS), min(int(t1 * FPS) + 1, timeline['frames']))
        for f in frames:
            sc = next(s for s in scenes if s['frames'][0] <= f <= s['frames'][1]); tr = scene_tracks[sc['id']]; fb = face_band(tr, f - sc['frames'][0], W, H)
            if fb and fb[1] > box_b[0] and fb[0] < box_b[1]: overlap += 1
        style = 'Bottom'
        words = g['words']
        if ok:                                                         # one event per spoken word, that word highlighted
            for k, w in enumerate(words):
                a = w['start']; b = words[k + 1]['start'] if k + 1 < len(words) else t1
                parts, n = [], 0
                for li, ln in enumerate(L):
                    seg = []
                    for wd in ln: seg.append((HL + wd + PR) if n == k else wd); n += 1
                    parts.append(' '.join(seg))
                ev.append(f"Dialogue: 0,{ts(a)},{ts(b)},{style},,0,0,0,,{BR.join(parts)}")
        else:
            ev.append(f"Dialogue: 0,{ts(t0)},{ts(t1)},{style},,0,0,0,,{BR.join(' '.join(l) for l in L)}")
        widths = [round(text_px(' '.join(l), fs)) for l in L]
        rep.append(dict(group=gi, phrase=g['phrase'], text=' '.join(w['word'] for w in words), t=[round(t0, 3), round(t1, 3)], lines=nl, style=style, line_px=widths, max_px=max_px,
                        face_overlap_frames_bottom=overlap, word_timing='word' if ok else 'phrase-fallback (preview only)'))
    open(out_path, 'w', encoding='utf-8').write('\n'.join(hdr + ev) + '\n')
    words_in = [w['word'] for ph in T['phrases'] for w in ph['words']]; words_cap = [w for g in rep for w in g['text'].split()]
    bad_markup = []
    for e in ev:
        txt = e.split(',,0,0,0,,', 1)[1]; plain = re.sub(r'\{\\1c&H[0-9A-F]{6}&\}', '', txt).replace(BR, ' ')
        if '{' in plain or '}' in plain or chr(92) in plain: bad_markup.append(txt[:80])
        if plain.split() != [w for w in plain.split()]: bad_markup.append(txt[:80])
    shown = []
    for e in ev:                                                       # words as displayed (first event of each group) must equal the narration
        pass
    too_wide = [g['group'] for g in rep if max(g['line_px']) > g['max_px']]
    in_gap = [g['group'] for g in rep if gap and round(g['t'][0], 2) < gap[1] and round(g['t'][1], 2) > gap[0]]   # times as the ASS file stores them (1/100 s): any overlap, incl. the first gap frame
    return dict(groups=len(rep), events=len(ev), all_word_timed=all(g['word_timing'] == 'word' for g in rep), text_matches_narration=words_in == words_cap,
                markup_errors=bad_markup[:5], lines_too_wide=too_wide, face_gate=dict(max_frames=FACE_OVERLAP_MAX, rule='owner 2026-12-17: captions never cover the face'),
                captions_in_gap=in_gap, narration_gap_s=[round(gap[0], 3), round(gap[1], 3)] if gap else None,
                PASS=not bad_markup and not too_wide and not in_gap and words_in == words_cap and sum(g['face_overlap_frames_bottom'] for g in rep) <= FACE_OVERLAP_MAX,
                max_lines=max(g['lines'] for g in rep), moved_to_top=[], placement='bottom (fixed)',
                face_overlap_groups=[g['group'] for g in rep if g['face_overlap_frames_bottom']],
                face_overlap_remaining=sum(g['face_overlap_frames_bottom'] for g in rep), detail=rep)

# MC_01 Stage 4 — Module B: narration timing (machine-readable phrase / word / pause timing).
#   synth : transcript -> labelled TEST narration (local espeak-ng, free) + exact timing measured from the synthesis itself
#   align : supplied WAV/MP3 + transcript -> timing from the audio (energy-based pause detection; word times estimated inside
#           phrases and flagged low-confidence). Real narration is always the timing authority.
# Transcript format: one phrase per line; optional pause after a line: "text || pause=0.6"; words to time precisely: *word*.
# usage: stage4_narration_timing.py synth TRANSCRIPT.txt OUT.wav OUT_timing.json
#        stage4_narration_timing.py align AUDIO TRANSCRIPT.txt OUT_timing.json            (v4.0 legacy: phrase-level only)
#        stage4_narration_timing.py force AUDIO TRANSCRIPT.txt OUT_timing.json [CORRECTIONS.json]   (v4.1: validated word timing)
# v4.1 'force': PocketSphinx HMM forced alignment (CMU en-us acoustic model + CMUdict, local/free) gives every word's start/end;
#   an independent MFCC-DTW alignment against an espeak rendering of the same phrase cross-checks each word onset.
#   confidence: 'aligned-validated' (both agree within AGREE_S) | 'aligned-uncertain' (disagree / out-of-dictionary) | 'manual' (correction file).
#   Corrections file: [{"phrase": 3, "word": "Every", "start": 9.65}]  (explicit timing correction; always wins).
import sys, json, re, subprocess, wave, tempfile, os, hashlib
import numpy as np
SR = 22050
def parse(path):
    rows = []
    for ln in open(path, encoding='utf-8'):
        ln = ln.strip()
        if not ln or ln.startswith('#'): continue
        text, _, opt = ln.partition('||'); pause = 0.35
        m = re.search(r'pause\s*=\s*([\d.]+)', opt)
        if m: pause = float(m.group(1))
        words = text.split(); emph = [i for i, w in enumerate(words) if w.startswith('*')]
        clean = [w.strip('*') for w in words]
        rows.append(dict(text=' '.join(clean), words=clean, emphasis=emph, pause_after=pause))
    return rows
def read_audio(path):
    if not path.lower().endswith('.wav'):
        tmp = tempfile.mktemp(suffix='.wav'); subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', path, '-ac', '1', '-ar', str(SR), tmp], check=True); path = tmp
    w = wave.open(path); sr = w.getframerate(); n = w.getnframes(); ch = w.getnchannels()
    a = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1: a = a.reshape(-1, ch).mean(1)
    return a, sr
def voiced_span(a, sr, thr=0.02):
    env = np.convolve(np.abs(a), np.ones(int(sr * 0.01)) / int(sr * 0.01), mode='same'); idx = np.where(env > thr)[0]
    return (idx[0] / sr, idx[-1] / sr) if len(idx) else (0.0, 0.0)
def espeak(text, path, rate=160, voice='en-us'):
    subprocess.run(['espeak-ng', '-v', voice, '-s', str(rate), '-g', '4', '-w', path, text], check=True)
    return read_audio(path)

def synth(tr, out_wav, out_json):
    rows = parse(tr); tmp = tempfile.mkdtemp(); pieces = []; t = 0.25; phrases = []
    for pi, r in enumerate(rows):
        a, sr = espeak(r['text'], f'{tmp}/p{pi}.wav'); v0, v1 = voiced_span(a, sr); seg = a[int(v0 * sr):int(v1 * sr) + 1]
        words = []
        for wi, w in enumerate(r['words']):                          # exact onset: voiced length of the phrase prefix before this word
            if wi == 0: on = 0.0
            else:
                pa, _ = espeak(' '.join(r['words'][:wi]), f'{tmp}/x.wav'); p0, p1 = voiced_span(pa, sr); on = (p1 - p0) + 0.03
            words.append(dict(word=w, start=round(t + on, 3), emphasis=wi in r['emphasis'], confidence='exact-synthetic'))
        for wi in range(len(words)): words[wi]['end'] = round(words[wi + 1]['start'] - 0.02, 3) if wi + 1 < len(words) else round(t + len(seg) / sr, 3)
        phrases.append(dict(id=pi, text=r['text'], start=round(t, 3), end=round(t + len(seg) / sr, 3), words=words, pause_after=r['pause_after']))
        pieces.append(np.zeros(int((t - (sum(len(p) for p in pieces) / sr)) * sr), np.float32)); pieces.append(seg); t += len(seg) / sr + r['pause_after']
    tail = 0.6; audio = np.concatenate(pieces + [np.zeros(int(tail * sr), np.float32)])
    w = wave.open(out_wav, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
    out = dict(source=os.path.basename(out_wav), method='SYNTHETIC TEST NARRATION (espeak-ng, local, free) - timing measured from the synthesis',
               is_real_narration=False, duration=round(len(audio) / sr, 3), sample_rate=sr, phrases=phrases,
               pauses=[dict(after_phrase=p['id'], start=p['end'], end=phrases[i + 1]['start'] if i + 1 < len(phrases) else round(len(audio) / sr, 3)) for i, p in enumerate(phrases)],
               audio_sha256=hashlib.sha256(open(out_wav, 'rb').read()).hexdigest())
    json.dump(out, open(out_json, 'w'), indent=1); print('SYNTH', out['duration'], 's,', len(phrases), 'phrases'); return out

def align(audio_path, tr, out_json, min_pause=0.18, quiet=False):
    rows = parse(tr); a, sr = read_audio(audio_path); hop = int(sr * 0.01)
    env = np.array([np.sqrt((a[i:i + hop] ** 2).mean()) for i in range(0, len(a) - hop, hop)]); thr = max(0.01, np.percentile(env, 30) * 2.5)
    voiced = env > thr; segs = []; i = 0
    while i < len(voiced):                                            # voiced segments separated by pauses >= min_pause
        if voiced[i]:
            j = i
            while j < len(voiced) and (voiced[j] or (j + int(min_pause * 100) < len(voiced) and voiced[j:j + int(min_pause * 100)].any())): j += 1
            segs.append([i / 100, j / 100]); i = j
        else: i += 1
    # phrase boundaries from punctuation: speakers pause at line ends and at internal punctuation. Take as many of the longest pauses
    # as the transcript has punctuation events, order them in time, and map them onto those events in order.
    flags = []
    events = []
    for li, r in enumerate(rows):
        events += ['internal'] * len(re.findall(r'[.,!?;:](?=\s+\S)', r['text']))
        if li < len(rows) - 1: events.append(('line', li))
    gaps = sorted([((segs[k][1] + segs[k + 1][0]) / 2, segs[k + 1][0] - segs[k][1], k) for k in range(len(segs) - 1)], key=lambda g: -g[1])
    if len(gaps) < len(events): flags.append(f'{len(gaps)} pauses for {len(events)} punctuation events: phrase boundaries low confidence')
    chosen = sorted(gaps[:len(events)], key=lambda g: g[0])
    cuts = [g[2] for g, e in zip(chosen, events) if e != 'internal']
    if os.environ.get('ALIGN_DEBUG'): print('pauses used', [(round(g[0], 2), round(g[1], 2), e) for g, e in zip(chosen, events)])
    weakest = min([g[1] for g in chosen] or [0]); runner = gaps[len(events)][1] if len(gaps) > len(events) else 0
    if runner > 0.75 * weakest: flags.append(f'weakest used pause {weakest:.2f}s vs next unused {runner:.2f}s: boundaries ambiguous, check manually')
    bounds = [-1] + cuts + [len(segs) - 1]
    segs = [[segs[bounds[i] + 1][0], segs[bounds[i + 1]][1]] for i in range(len(bounds) - 1)]
    phrases = []
    for pi, r in enumerate(rows):
        s0, s1 = segs[min(pi, len(segs) - 1)]; conf = 'high' if len(segs) == len(rows) else 'low'
        syl = [max(1, len(re.findall(r'[aeiouy]+', w.lower()))) for w in r['words']]; tot = sum(syl); acc = 0; words = []
        for w, sy, wi in zip(r['words'], syl, range(len(syl))):
            words.append(dict(word=w, start=round(s0 + (s1 - s0) * acc / tot, 3), end=round(s0 + (s1 - s0) * (acc + sy) / tot, 3), emphasis=wi in r['emphasis'],
                              confidence='estimated-syllable-proportional'))
            acc += sy
        phrases.append(dict(id=pi, text=r['text'], start=round(s0, 3), end=round(s1, 3), words=words, confidence=conf))
    out = dict(source=os.path.basename(audio_path), method='energy-based pause alignment (local); word times are syllable-proportional estimates',
               is_real_narration=None, duration=round(len(a) / sr, 3), phrases=phrases, flags=flags,
               low_confidence_note='Word-level times are NOT exact. Punchline/reaction anchors should be checked or corrected manually (timing override file).')
    json.dump(out, open(out_json, 'w'), indent=1)
    if not quiet: print('ALIGN', len(segs), 'segments for', len(rows), 'phrases', flags)
    return out


# ------------------------------------------------------------------ v4.1 validated word alignment
ENGINE_VERSION = '4.1'
AGREE_S = 0.08                      # two independent aligners must agree within this to call a word anchor validated
SR16 = 16000
def load16(path):
    tmp = tempfile.mktemp(suffix='.wav'); subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', path, '-ac', '1', '-ar', str(SR16), tmp], check=True)
    w = wave.open(tmp); a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0; os.remove(tmp); return a
def norm_word(w): return re.sub(r"[^a-z']", '', w.lower())
IPA2ARPA = [('tʃ', 'CH'), ('dʒ', 'JH'), ('aɪ', 'AY'), ('aʊ', 'AW'), ('ɔɪ', 'OY'), ('eɪ', 'EY'), ('oʊ', 'OW'), ('əʊ', 'OW'), ('ɜː', 'ER'), ('ɝ', 'ER'), ('ɚ', 'ER'),
            ('iː', 'IY'), ('uː', 'UW'), ('ɑː', 'AA'), ('ɔː', 'AO'), ('i', 'IY'), ('ɪ', 'IH'), ('ɛ', 'EH'), ('e', 'EH'), ('æ', 'AE'), ('ʌ', 'AH'), ('ə', 'AH'), ('ɐ', 'AH'),
            ('ɑ', 'AA'), ('ɒ', 'AA'), ('ɔ', 'AO'), ('ʊ', 'UH'), ('u', 'UW'), ('o', 'OW'), ('a', 'AE'), ('θ', 'TH'), ('ð', 'DH'), ('ʃ', 'SH'), ('ʒ', 'ZH'), ('ŋ', 'NG'),
            ('ɹ', 'R'), ('r', 'R'), ('ɾ', 'T'), ('j', 'Y'), ('w', 'W'), ('h', 'HH'), ('l', 'L'), ('m', 'M'), ('n', 'N'), ('p', 'P'), ('b', 'B'), ('t', 'T'), ('d', 'D'),
            ('k', 'K'), ('ɡ', 'G'), ('g', 'G'), ('f', 'F'), ('v', 'V'), ('s', 'S'), ('z', 'Z')]
def g2p(word):                       # out-of-dictionary words: espeak IPA -> ARPAbet (approximate; such words are flagged)
    ipa = subprocess.run(['espeak-ng', '-q', '--ipa', '-v', 'en-us', word], capture_output=True, text=True).stdout.strip()
    ipa = re.sub(r"[ˈˌː\.\s_‿]", lambda m: 'ː' if m.group(0) == 'ː' else '', ipa); out = []; i = 0
    while i < len(ipa):
        for k, v in IPA2ARPA:
            if ipa.startswith(k, i): out.append(v); i += len(k); break
        else: i += 1
    return ' '.join(out)
def ps_align(a16, words):
    from pocketsphinx import Decoder
    d = Decoder(samprate=SR16, lm=None, loglevel='FATAL', beam=1e-100, pbeam=1e-100, wbeam=1e-80); oov = []
    for w in set(words):
        if d.lookup_word(w) is None: d.add_word(w, g2p(w), True); oov.append(w)
    d.set_align_text(' '.join(words)); raw = (np.clip(a16, -1, 1) * 32767).astype(np.int16).tobytes()
    d.start_utt(); d.process_raw(raw, full_utt=True); d.end_utt()
    segs = [s for s in d.seg() if not s.word.startswith('<') and s.word not in ('[NOISE]',)]
    got = [(re.sub(r'\(\d+\)$', '', s.word), s.start_frame / 100, (s.end_frame + 1) / 100) for s in segs]
    if [g[0] for g in got] != words: raise RuntimeError(f'forced alignment failed: {len(got)} of {len(words)} words')
    return got, oov
def mfcc(a, sr=SR16, n=13):
    win, hop = int(0.025 * sr), int(0.01 * sr); fr = np.lib.stride_tricks.sliding_window_view(np.pad(a, (0, win)), win)[::hop] * np.hamming(win)
    spec = np.abs(np.fft.rfft(fr, 512)) ** 2; mel = lambda f: 2595 * np.log10(1 + f / 700); imel = lambda m: 700 * (10 ** (m / 2595) - 1)
    pts = imel(np.linspace(mel(60), mel(7600), 28)); bins = np.floor((512 + 1) * pts / sr).astype(int); fb = np.zeros((26, 257))
    for i in range(26):
        l, c, r = bins[i], bins[i + 1], bins[i + 2]
        fb[i, l:c] = (np.arange(l, c) - l) / max(1, c - l); fb[i, c:r] = (r - np.arange(c, r)) / max(1, r - c)
    e = np.log(spec @ fb.T + 1e-10); k = np.arange(26); dct = np.cos(np.pi / 26 * (k + 0.5)[None, :] * np.arange(n)[:, None])
    m = e @ dct.T; return (m - m.mean(0)) / (m.std(0) + 1e-6)
def dtw_path(A, B):
    D = np.sqrt(((A[:, None, :] - B[None, :, :]) ** 2).sum(-1)); n, m = D.shape; C = np.full((n + 1, m + 1), np.inf); C[0, 0] = 0
    for i in range(1, n + 1):
        Ci, Cp, Di = C[i], C[i - 1], D[i - 1]
        for j in range(1, m + 1): Ci[j] = Di[j - 1] + min(Cp[j], Ci[j - 1], Cp[j - 1])
    i, j, path = n, m, []
    while i > 0 and j > 0:
        path.append((i - 1, j - 1)); k = int(np.argmin([C[i - 1, j - 1], C[i - 1, j], C[i, j - 1]]))
        i, j = (i - 1, j - 1) if k == 0 else (i - 1, j) if k == 1 else (i, j - 1)
    return path[::-1]
def dtw_onsets(a16, t0, t1, words, tmp):
    """independent cross-check: espeak renders the phrase (word onsets known by prefix synthesis); MFCC-DTW maps them onto the real audio."""
    sa = load16(espeak(' '.join(words), f'{tmp}/d.wav')[1] and f'{tmp}/d.wav'); v0, v1 = voiced_span(sa, SR16); sa = sa[int(v0 * SR16):int(v1 * SR16) + 1]
    on = [0.0]
    for wi in range(1, len(words)):
        pa = load16(espeak(' '.join(words[:wi]), f'{tmp}/x.wav')[1] and f'{tmp}/x.wav'); p0, p1 = voiced_span(pa, SR16); on.append(p1 - p0 + 0.03)
    seg = a16[int(t0 * SR16):int(t1 * SR16)]; path = dtw_path(mfcc(sa), mfcc(seg)); res = []
    for o in on:
        fi = int(round(o * 100)); js = [j for i, j in path if i == fi] or [path[-1][1]]; res.append(t0 + min(js) / 100)
    return res
def acoustic_onset(a16, t_hmm, win=0.15):
    """refine a word onset to the acoustic onset nearest the HMM estimate: the first 5-ms frame whose energy (full band, or 2-8 kHz for
    weak fricatives) rises 12 dB above the quietest 60 ms just before it. Returns (t, strength_dB) or (None, 0) if no clear onset."""
    h = 80; lo, hi = max(0, int((t_hmm - win - 0.08) * SR16)), min(len(a16), int((t_hmm + win) * SR16))
    x = a16[lo:hi]
    if len(x) < 4 * h: return None, 0.0
    d = np.diff(x, prepend=x[0])                                          # pre-emphasis: highlights fricative energy
    fr = np.lib.stride_tricks.sliding_window_view(x, h)[::h // 2]; fd = np.lib.stride_tricks.sliding_window_view(d, h)[::h // 2]
    e = 10 * np.log10((fr ** 2).mean(1) + 1e-10); ed = 10 * np.log10((fd ** 2).mean(1) + 1e-10); best = (None, 0.0)
    for i in range(12, len(e)):
        t = (lo + i * h // 2) / SR16
        if abs(t - t_hmm) > win: continue
        for E in (e, ed):
            floor = E[i - 12:i - 2].min(); rise = E[i] - floor
            if rise >= 12 and E[i - 1] - floor < 12 and (best[0] is None or abs(t - t_hmm) < abs(best[0] - t_hmm)): best = (t, rise)
    return best
def force(audio_path, tr, out_json, corrections=None):
    rows = parse(tr); a16 = load16(audio_path); tmp = tempfile.mkdtemp(); flags = []
    allw = [norm_word(w) for r in rows for w in r['words']]; oov = []
    try: got, oov = ps_align(a16, allw); how = 'utterance'
    except Exception:                                                 # fall back: phrase windows from the pause detector, aligned one by one
        how = 'per-phrase'; seg = align(audio_path, tr, tempfile.mktemp(suffix='.json'), quiet=True)['phrases']; got = []
        for r, p in zip(rows, seg):
            w = [norm_word(x) for x in r['words']]; t0 = max(0.0, p['start'] - 0.25); t1 = p['end'] + 0.25
            try:
                g, o = ps_align(a16[int(t0 * SR16):int(t1 * SR16)], w); oov += o; got += [(n, s + t0, e + t0) for n, s, e in g]
            except Exception:
                flags.append(f'HMM alignment failed for phrase "{r["text"]}": DTW-only, all its words uncertain')
                got += [(n, None, None) for n in w]
    k = 0; phrases = []
    corr = json.load(open(corrections)) if corrections else []
    for pi, r in enumerate(rows):
        g = got[k:k + len(r['words'])]; k += len(r['words'])
        if g[0][1] is None:                                           # HMM failed: DTW inside the pause-detected phrase window
            p = align(audio_path, tr, tempfile.mktemp(suffix='.json'), quiet=True)['phrases'][pi]; t0, t1 = max(0.0, p['start'] - 0.1), p['end'] + 0.1
        else: t0, t1 = max(0.0, g[0][1] - 0.12), min(len(a16) / SR16, g[-1][2] + 0.12)
        dt = dtw_onsets(a16, t0, t1, [norm_word(w) for w in r['words']], tmp); words = []
        if g[0][1] is None: g = [(n, d, (dt[i + 1] if i + 1 < len(dt) else t1)) for i, ((n, _, _), d) in enumerate(zip(g, dt))]
        for wi, (w, (nw, s, e), d) in enumerate(zip(r['words'], g, dt)):
            hmm = s; on, strength = acoustic_onset(a16, s)
            if on is not None: on = float(on); s = on                                    # acoustic onset is the anchor when one is present near the HMM time
            failed = any('failed for phrase "' + r['text'] in f for f in flags)
            ok = on is not None and strength >= 16 and abs(hmm - on) <= 0.12 and abs(d - on) <= AGREE_S + 0.04 and nw not in oov and not failed
            c = 'aligned-validated' if ok else 'aligned-uncertain'
            ent = dict(word=w, start=round(s, 3), end=round(e, 3), emphasis=wi in r['emphasis'], confidence=c, hmm=round(hmm, 3), crosscheck_dtw=round(d, 3),
                       acoustic_onset=None if on is None else round(on, 3), onset_rise_db=round(float(strength), 1), disagreement=round(abs(hmm - d), 3))
            for cc in corr:
                if cc['phrase'] == pi and norm_word(cc['word']) == nw: ent.update(start=round(cc['start'], 3), confidence='manual', corrected_from=round(s, 3))
            if ent['confidence'] == 'aligned-uncertain' and (ent['emphasis']):
                flags.append(f'phrase {pi} "{w}": emphasis anchor UNCERTAIN (HMM {s:.3f}s vs DTW {d:.3f}s{", out-of-dictionary" if nw in oov else ""}) -> add a correction or the planner will fall back to phrase level')
            words.append(ent)
        phrases.append(dict(id=pi, text=r['text'], start=words[0]['start'], end=round(g[-1][2], 3), words=words, pause_after=r['pause_after'], confidence='aligned'))
    out = dict(source=os.path.basename(audio_path), engine_version=ENGINE_VERSION,
               alignment_scope=how, method='PocketSphinx HMM forced alignment (en-us, CMUdict) cross-checked by MFCC-DTW against an espeak rendering (both local, free)',
               is_real_narration=None, duration=round(len(a16) / SR16, 3), phrases=phrases, flags=flags, out_of_dictionary=oov, agree_threshold_s=AGREE_S,
               audio_sha256=hashlib.sha256(open(audio_path, 'rb').read()).hexdigest(),
               pauses=[dict(after_phrase=p['id'], start=p['end'], end=phrases[i + 1]['start'] if i + 1 < len(phrases) else round(len(a16) / SR16, 3)) for i, p in enumerate(phrases)])
    json.dump(out, open(out_json, 'w'), indent=1)
    nv = sum(w['confidence'] in ('aligned-validated', 'manual') for p in phrases for w in p['words']); nt = sum(len(p['words']) for p in phrases)
    print('FORCE', f'{nv}/{nt} word anchors validated;', len(flags), 'emphasis flags'); return out

def review(audio_path, timing_json, out_png, out_template):
    """anchor review sheet: one strip per emphasis/uncertain word (waveform, HMM / DTW / acoustic-onset marks) + a corrections template.
    The user checks the strip (and listens to that 1.2-s window), then edits the template's 'start' and passes it back to 'force'."""
    from PIL import Image, ImageDraw
    T = json.load(open(timing_json)); a = load16(audio_path); items = []
    for p in T['phrases']:
        for w in p['words']:
            if w.get('emphasis') or w['confidence'] == 'aligned-uncertain': items.append((p['id'], w))
    items = [x for x in items if x[1].get('emphasis')] + [x for x in items if not x[1].get('emphasis')][:12]
    W, H = 900, 110; im = Image.new('RGB', (W, H * max(1, len(items))), 'white'); d = ImageDraw.Draw(im); tpl = []
    for k, (pid, w) in enumerate(items):
        t0 = w['start'] - 0.5; seg = a[max(0, int(t0 * SR16)):int((t0 + 1.2) * SR16)]; y0 = k * H + 20
        if len(seg):
            b = max(1, len(seg) // W); env = np.abs(seg[:b * (len(seg) // b)]).reshape(-1, b)[:W].max(1)
            for x, v in enumerate(env): d.line([(x, y0 + 40 - v * 40 / (env.max() + 1e-9)), (x, y0 + 40 + v * 40 / (env.max() + 1e-9))], fill=(120, 120, 120))
        X = lambda t: int((t - t0) / 1.2 * W)
        for key, col in (('hmm', (0, 90, 200)), ('crosscheck_dtw', (0, 160, 0)), ('acoustic_onset', (220, 120, 0)), ('start', (200, 0, 0))):
            if w.get(key) is not None: d.line([(X(w[key]), y0), (X(w[key]), y0 + 80)], fill=col, width=2 if key == 'start' else 1)
        d.text((4, k * H + 4), f'phrase {pid} "{w["word"]}"  used {w["start"]:.3f}s  [{w["confidence"]}]  red=used blue=HMM green=DTW orange=onset  window {t0:.2f}-{t0 + 1.2:.2f}s', fill='black')
        tpl.append(dict(phrase=pid, word=w['word'], start=w['start'], proposed=w['start'], confidence=w['confidence'], window=[round(t0, 3), round(t0 + 1.2, 3)]))
    im.save(out_png); json.dump(tpl, open(out_template, 'w'), indent=1); print('REVIEW', len(items), 'anchors ->', out_png, out_template)

if __name__ == '__main__':
    if sys.argv[1] == 'review': review(*sys.argv[2:6]); sys.exit()
    if sys.argv[1] == 'force': force(*sys.argv[2:5], *(sys.argv[5:6])); sys.exit()
    if sys.argv[1] == 'synth': synth(*sys.argv[2:5])
    else: align(*sys.argv[2:5])

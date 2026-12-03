# MC_01 Stage 4 — Module B: narration timing (machine-readable phrase / word / pause timing).
#   synth : transcript -> labelled TEST narration (local espeak-ng, free) + exact timing measured from the synthesis itself
#   align : supplied WAV/MP3 + transcript -> timing from the audio (energy-based pause detection; word times estimated inside
#           phrases and flagged low-confidence). Real narration is always the timing authority.
# Transcript format: one phrase per line; optional pause after a line: "text || pause=0.6"; words to time precisely: *word*.
# usage: stage4_narration_timing.py synth TRANSCRIPT.txt OUT.wav OUT_timing.json
#        stage4_narration_timing.py align AUDIO TRANSCRIPT.txt OUT_timing.json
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

def align(audio_path, tr, out_json, min_pause=0.18):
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
    json.dump(out, open(out_json, 'w'), indent=1); print('ALIGN', len(segs), 'segments for', len(rows), 'phrases', flags); return out

if __name__ == '__main__':
    if sys.argv[1] == 'synth': synth(*sys.argv[2:5])
    else: align(*sys.argv[2:5])

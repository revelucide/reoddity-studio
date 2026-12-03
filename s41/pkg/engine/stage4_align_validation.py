# MC_01 Stage 4.1 — validation of the real-narration word aligner (Module B 'force').
# Ground truth that does not come from either aligner:
#  (1) REAL VOICES, exact truth: real human recordings of single words (Free Spoken Digit Dataset, 6 speakers, CC BY-SA 4.0) spliced into
#      multi-phrase narrations with natural word gaps and phrase pauses; true onsets = voiced onset of each source clip.
#  (2) SYNTHETIC fixture: the approved Stage 4 test narration (exact synthetic onsets).
# Metric that matters for comedy: error of the anchors the engine is ALLOWED to use (validated/manual), and how many bad anchors slip through.
# usage: stage4_align_validation.py FSDD_DIR OUT.json
import sys, os, json, random, wave, tempfile, glob
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage4_narration_timing as N
FD, OUT = sys.argv[1:3]; FLOOR = [0.0]; NAMES = 'zero one two three four five six seven eight nine'.split(); SR = 16000
def clip(path):
    # truth onset: first point where the 5-ms amplitude envelope rises 12 dB above the clip's own noise floor (catches weak fricatives: f, th, s)
    a = N.load16(path); env = np.convolve(np.abs(a), np.ones(80) / 80, 'same'); floor = np.percentile(env[:400].tolist() + env[-400:].tolist(), 50)
    idx = np.where(env > max(4 * floor, 0.015 * env.max()))[0]
    return a[max(0, idx[0] - 800):idx[-1] + 800], (min(800, idx[0])) / SR        # trimmed clip, true voiced onset inside it
def build(speaker, seed, tmp):
    rnd = random.Random(seed); files = {d: sorted(glob.glob(f'{FD}/{d}_{speaker}_*.wav')) for d in range(10)}
    audio = [np.zeros(int(0.4 * SR), np.float32)]; t = 0.4; lines, truth = [], []
    for ph in range(3):
        n = rnd.randint(3, 5); digs = [rnd.randrange(10) for _ in range(n)]; emph = rnd.randrange(n); words = []
        for k, d in enumerate(digs):
            a, on = clip(rnd.choice(files[d])); truth.append(dict(phrase=ph, word=NAMES[d], t=round(t + on, 4), emphasis=k == emph))
            audio.append(a); t += len(a) / SR
            if k < n - 1: g = rnd.uniform(0.0, 0.10); audio.append(np.zeros(int(g * SR), np.float32)); t += int(g * SR) / SR
            words.append(('*' + NAMES[d] + '*') if k == emph else NAMES[d])
        p = rnd.uniform(0.45, 0.9); audio.append(np.zeros(int(p * SR), np.float32)); t += int(p * SR) / SR
        lines.append(' '.join(words).capitalize().replace('*', '*', ) + '.')
    x = np.concatenate(audio); x = x + np.random.default_rng(seed).normal(0, 0.002, len(x)).astype(np.float32)   # light room noise
    wp, tp = f'{tmp}/{speaker}_{seed}.wav', f'{tmp}/{speaker}_{seed}.txt'
    w = wave.open(wp, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
    open(tp, 'w').write('\n'.join(l[0].upper() + l[1:] if not l.startswith('*') else '*' + l[1].upper() + l[2:] for l in lines))
    return wp, tp, truth
def score(timing, truth):
    rows = []
    for tr, w in zip(truth, [w for p in timing['phrases'] for w in p['words']]):
        rows.append(dict(word=tr['word'], err=round(w['start'] - tr['t'], 4), hmm_err=round(w['hmm'] - tr['t'], 4),
                         dtw_err=round(w['crosscheck_dtw'] - tr['t'], 4), confidence=w['confidence'], emphasis=tr['emphasis'], feat=dict(hmm=w['hmm'], dtw=w['crosscheck_dtw'], on=w['acoustic_onset'], db=w['onset_rise_db'], truth=tr['t'])))
    return rows
tmp = tempfile.mkdtemp(); allrows = []; per = {}
for spk in ('jackson', 'nicolas', 'theo', 'yweweler', 'george', 'lucas'):
    for seed in (1, 2):
        wp, tp, truth = build(spk, seed, tmp); tj = f'{tmp}/{spk}_{seed}.json'
        T = N.force(wp, tp, tj); r = score(T, truth); allrows += [dict(x, speaker=spk) for x in r]
        per[f'{spk}_{seed}'] = dict(scope=T['alignment_scope'], words=len(r), flags=len(T['flags']))
def stats(rs, key='err'):
    e = np.abs([x[key] for x in rs]) if rs else np.array([0.0])
    return dict(n=len(rs), median=round(float(np.median(e)), 4), p90=round(float(np.percentile(e, 90)), 4), p95=round(float(np.percentile(e, 95)), 4), max=round(float(e.max()), 4),
                within_67ms=round(float((e <= 0.067).mean()), 3), within_100ms=round(float((e <= 0.1).mean()), 3))
val = [x for x in allrows if x['confidence'] in ('aligned-validated', 'manual')]; unc = [x for x in allrows if x['confidence'] == 'aligned-uncertain']
R = dict(real_voice=dict(dataset='Free Spoken Digit Dataset (6 speakers, real recordings), spliced; truth = source-clip voiced onsets',
                         all_words_hmm=stats(allrows, 'hmm_err'), all_words_dtw=stats(allrows, 'dtw_err'),
                         validated_anchors=stats(val), uncertain_anchors=stats(unc), validated_share=round(len(val) / len(allrows), 3),
                         bad_anchors_passed_as_validated=int(sum(abs(x['err']) > 0.1 for x in val)),
                         emphasis_validated=f"{sum(x['emphasis'] for x in val)}/{sum(x['emphasis'] for x in allrows)}", runs=per))
# synthetic fixture (approved Stage 4 test narration): HMM is NOT reliable on espeak's robotic voice; this documents it
W = os.path.dirname(os.path.abspath(__file__)); T = N.force(f'{W}/demo_narration_TEST.wav', f'{W}/demo_transcript.txt', f'{tmp}/demo.json')
S = json.load(open(f'{W}/demo_timing_synth.json')); fx = []
for P, Q in zip(T['phrases'], S['phrases']):
    for a, b in zip(P['words'], Q['words']): fx.append(dict(word=a['word'], err=a['start'] - b['start'], confidence=a['confidence']))
R['synthetic_fixture'] = dict(note='espeak voice; its exact synthetic timing remains the authority for the test fixture', scope=T['alignment_scope'],
                              validated=stats([x for x in fx if x['confidence'] == 'aligned-validated']), validated_share=round(sum(x['confidence'] == 'aligned-validated' for x in fx) / len(fx), 3),
                              bad_anchors_passed_as_validated=int(sum(abs(x['err']) > 0.1 for x in fx if x['confidence'] == 'aligned-validated')))
json.dump(dict(R, rows=allrows), open(OUT, 'w'), indent=1)
print(json.dumps(R, indent=1))

"""Open a silent gap in an episode's narration for an inserted beat (owner O29, EP001 2026-12-20: the dance after "his hobbies,").
The narration is decoded once to PCM; the gap is inserted at a frame boundary inside the pause between two words, with short
fades on both sides of the cut, so no word's audio or relative timing changes. Every later corrections.json entry moves by
exactly the gap length; an entry can be moved to the next phrase when the script's phrase break moves with the cut.

    python3 tools/episode/narration_gap.py NARRATION CORRECTIONS.json --after-word P:WORD --before-word P:WORD \
        --frames 158 [--not-before END_OF_EARLIER_WORD_S] [--fps 30] [--fade-ms 15] [--move-to-next-phrase P:WORD] --out-wav OUT.wav --out-corrections OUT.json --report REPORT.json
"""
import argparse, json, subprocess, hashlib
import numpy as np

a = argparse.ArgumentParser(); a.add_argument('narration'); a.add_argument('corrections')
a.add_argument('--after-word', required=True); a.add_argument('--before-word', required=True); a.add_argument('--frames', type=int, required=True)
a.add_argument('--fps', type=int, default=30); a.add_argument('--not-before', type=float, help='end of the earlier word (s, from the aligned timing.json); default its start + 0.25 s'); a.add_argument('--fade-ms', type=float, default=15.0); a.add_argument('--move-to-next-phrase', action='append', default=[])
a.add_argument('--out-wav', required=True); a.add_argument('--out-corrections', required=True); a.add_argument('--report', required=True)
A = a.parse_args()
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
C = json.load(open(A.corrections))
def find(spec):
    p, w = spec.split(':', 1); hits = [i for i, c in enumerate(C) if c['phrase'] == int(p) and c['word'] == w]
    if len(hits) != 1: raise SystemExit(f'{spec}: {len(hits)} matches in corrections')
    return hits[0]
ia, ib = find(A.after_word), find(A.before_word)
if ib != ia + 1: raise SystemExit('the two words must be consecutive')
info = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=sample_rate,channels', '-of', 'json', A.narration], capture_output=True, text=True, check=True).stdout)['streams'][0]
SR, CH = int(info['sample_rate']), int(info['channels'])
pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', A.narration, '-f', 's16le', '-ac', str(CH), '-ar', str(SR), '-'], capture_output=True, check=True).stdout
x = np.frombuffer(pcm, np.int16).reshape(-1, CH).astype(np.float64)
t_a = C[ia]['start']; t_b = C[ib]['start']                         # start of the word before the cut, start of the word after it
win = 0.005; fr = 1.0 / A.fps; fade = A.fade_ms / 1000
# candidate cuts: frame boundaries after the earlier word ends (fade included) ... before the later word starts (fades must clear both)
lo = (A.not_before if A.not_before is not None else t_a + 0.25) + fade
cands = [k * fr for k in range(int(np.ceil(lo / fr)), int(np.floor((t_b - fade) / fr)) + 1)]
def rms(t): s = x[int((t - win) * SR):int((t + win) * SR)]; return float(np.sqrt((s ** 2).mean()) / 32768)
if not cands: raise SystemExit('no frame boundary between the words')
cut = min(cands, key=rms); n_cut = int(round(cut * SR)); gap_s = A.frames / A.fps; n_gap = int(round(gap_s * SR)); nf = int(round(fade * SR))
y = x.copy(); ramp = np.linspace(1.0, 0.0, nf)[:, None]
y[n_cut - nf:n_cut] *= ramp                                         # fade out into the gap
y[n_cut:n_cut + nf] *= ramp[::-1]                                   # fade in after it
out = np.concatenate([y[:n_cut], np.zeros((n_gap, CH)), y[n_cut:]])
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 's16le', '-ar', str(SR), '-ac', str(CH), '-i', '-', '-c:a', 'pcm_s16le', A.out_wav],
               input=np.clip(np.round(out), -32768, 32767).astype(np.int16).tobytes(), check=True)
moved = {find(s) for s in A.move_to_next_phrase}
C2 = []
for i, c in enumerate(C):
    c = dict(c)
    if i >= ib: c['start'] = round(c['start'] + n_gap / SR, 3)
    if i in moved: c['phrase'] += 1
    C2.append(c)
json.dump(C2, open(A.out_corrections, 'w'), indent=1)
rep = dict(source=A.narration, not_before_s=A.not_before, source_sha256=sha(A.narration), corrections_sha256=sha(A.corrections), sample_rate=SR, channels=CH,
           cut_s=round(n_cut / SR, 6), cut_frame=int(round(cut * A.fps)), cut_rms_dbfs=round(20 * np.log10(rms(cut) + 1e-12), 1),
           gap_frames=A.frames, gap_s=round(n_gap / SR, 6), fade_ms=A.fade_ms, words_before=[C[ia]['word'], C[ib]['word']],
           resume_s=round((n_cut + n_gap) / SR, 6), next_word_start_s=C2[ib]['start'], moved_to_next_phrase=sorted(C[i]['word'] for i in moved),
           duration_before_s=round(len(x) / SR, 6), duration_after_s=round(len(out) / SR, 6), words=len(C2),
           out_wav=A.out_wav, out_wav_sha256=sha(A.out_wav), out_corrections_sha256=sha(A.out_corrections))
json.dump(rep, open(A.report, 'w'), indent=1); print(json.dumps(rep, indent=1))

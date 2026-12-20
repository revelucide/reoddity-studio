"""O29 dance insert: narration-gap scene cut, dance resolution gates, the gap tool, music + muted copy loudness, declared-gap silence.
usage: python3 tests/stage6_dance/test_dance.py   (needs ffmpeg; the dance resolve checks need the approved motion in the EP001 inputs)"""
import os, sys, json, subprocess, tempfile
import numpy as np
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, f'{R}/s6/engine')
import stage6_episode_runner as RUN, stage6_dance as DANCE, stage6_audio_mixer as AM, stage6_qc as QC
fails = []
def check(name, ok, info=''):
    print(('PASS ' if ok else 'FAIL ') + name, info); ok or fails.append(name)
W = [dict(id='SC3', t0=35.1667, t1=37.8, first=9, last=10), dict(id='SC4', t0=37.8, t1=41.39, first=11, last=12), dict(id='SC5', t0=41.39, t1=45.8, first=13, last=14)]
g = RUN.gap_cuts(dict(narration_gap=dict(after_phrase=12, start_s=38.766667, frames=158)), W)
check('gap: the scene before the gap ends on its last frame and the next starts there', g[1]['t1'] == g[2]['t0'] == 44.0333 and g[0] == W[0])
check('gap: no gap leaves the windows alone', RUN.gap_cuts({}, W) == W)
try: RUN.gap_cuts(dict(narration_gap=dict(after_phrase=11, start_s=38.77, frames=158)), W); ok = False
except RUN.StageFail: ok = True
check('gap: a phrase that ends no scene is rejected', ok)
def rej(sc):
    try: DANCE.resolve(sc, f'{R}/s6/episodes/EP001'); return None
    except DANCE.DanceRejected as e: return str(e)
mf = f'{R}/s6/episodes/EP001/inputs/JOE_DANCE_REF_01.motion.json'
if os.path.exists(mf):
    d = dict(motion='JOE_DANCE_REF_01', file='inputs/JOE_DANCE_REF_01.motion.json', sha256='3ab4aeebe43b4b845789b4fc8505ad8e8698baef65a77f6a00e68fe3ae627812')
    check('dance: approved clip resolves (158 frames)', DANCE.resolve(dict(character_rig='MC01_v3_1', dance=d), f'{R}/s6/episodes/EP001')['frames'] == 158)
    check('dance: wrong sha256 rejected', 'sha256' in (rej(dict(character_rig='MC01_v3_1', dance=dict(d, sha256='0' * 64))) or ''))
    check('dance: needs the v3.1 rig', 'MC_01 v3.1' in (rej(dict(dance=d)) or ''))
    check('dance: not with a held pose', 'held pose' in (rej(dict(character_rig='MC01_v3_1', dance=d, hold_pose=dict(pose='JOE_LIE_BED'))) or ''))
else: print('SKIP dance resolve checks (no EP001 motion copy)')
with tempfile.TemporaryDirectory() as t:
    sr = 44100; tt = np.arange(int(sr * 6.0)) / sr; voice = 0.3 * np.sin(2 * np.pi * 220 * tt) * (np.sin(2 * np.pi * 3 * tt) > 0)
    voice[int(2.0 * sr):int(2.1 * sr)] = 0                           # a pause between "words" at 2.0-2.1 s
    st = np.stack([voice, voice], 1); subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 's16le', '-ar', str(sr), '-ac', '2', '-i', '-', f'{t}/n.wav'], input=(st * 32767).astype('<i2').tobytes(), check=True)
    json.dump([dict(phrase=0, word='his', start=1.2), dict(phrase=0, word='hobbies,', start=1.5), dict(phrase=0, word='and', start=2.12), dict(phrase=1, word='a', start=2.6)], open(f'{t}/c.json', 'w'))
    r = subprocess.run([sys.executable, f'{R}/tools/episode/narration_gap.py', f'{t}/n.wav', f'{t}/c.json', '--after-word', '0:hobbies,', '--before-word', '0:and', '--frames', '30', '--not-before', '1.99',
                        '--move-to-next-phrase', '0:and', '--out-wav', f'{t}/o.wav', '--out-corrections', f'{t}/o.json', '--report', f'{t}/r.json'], capture_output=True, text=True)
    rep = json.load(open(f'{t}/r.json')); C2 = json.load(open(f'{t}/o.json'))
    check('gap tool: cut on a frame boundary inside the pause', abs(rep['cut_s'] * 30 - round(rep['cut_s'] * 30)) < 1e-3 and 2.0 <= rep['cut_s'] <= 2.1, rep['cut_s'])
    check('gap tool: later words move by exactly the gap, earlier words stay', C2[1]['start'] == 1.5 and abs(C2[2]['start'] - (2.12 + 1.0)) < 1e-3 and abs(C2[3]['start'] - 3.6) < 1e-3)
    check('gap tool: "and" moves to the next phrase', C2[2]['phrase'] == 1)
    check('gap tool: length grows by the gap', abs(rep['duration_after_s'] - rep['duration_before_s'] - 1.0) < 1e-4)
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{t}/o.wav', '-ac', '1', '-f', 's16le', '-'], capture_output=True).stdout, np.int16)
    n0 = int(rep['cut_s'] * sr); check('gap tool: audio before the cut unchanged, gap silent', np.array_equal(a[:int(1.9 * sr)], (voice[:int(1.9 * sr)] * 32767).astype(np.int16)) and not a[n0:n0 + sr].any())
    mus = 0.2 * np.sin(2 * np.pi * 440 * np.arange(int(sr * 1.2)) / sr); ms = np.stack([mus, mus], 1)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 's16le', '-ar', str(sr), '-ac', '2', '-i', '-', f'{t}/m.wav'], input=(ms * 32767).astype('<i2').tobytes(), check=True)
    import hashlib; h = hashlib.sha256(open(f'{t}/m.wav', 'rb').read()).hexdigest(); gap = (rep['cut_s'], rep['cut_s'] + 1.0)
    m = AM.mix(f'{t}/o.wav', [], 7.0, f'{t}/mix', -14.0, False, music_cues=[dict(file=f'{t}/m.wav', sha256=h, t=gap[0], duration=1.0, fade_s=0.02, below_narration_lu=3.0)])
    check('mix: music cue set below the narration and a muted copy written', m['music'][0]['gain_db'] is not None and os.path.exists(m['mix_muted']))
    q1 = QC.audio_checks(m['mix_muted'], f'{t}/o.wav', 7.0); q2 = QC.audio_checks(m['mix_muted'], f'{t}/o.wav', 7.0, declared_gap=gap)
    check('audio QC: the muted gap fails the silence check unless it is the declared gap', q1['longest_silence_s'] >= 0.9 and q2['longest_silence_s'] <= 0.2, f"{q1['longest_silence_s']} / {q2['longest_silence_s']}")
# captions: the caption before the gap ends where the gap starts, and nothing is shown inside the gap (owner O29)
import stage6_caption_generator as CG
wd = lambda w, a, b: dict(word=w, start=a, end=b, confidence='aligned')
T = dict(phrases=[dict(words=[wd('his', 1.0, 1.2), wd('hobbies,', 1.25, 1.7)]), dict(words=[wd('and', 3.0, 3.2), wd('sleep.', 3.25, 3.7)])])
nf = 120; cam = dict(preset='prop_insert'); tracks = dict(SC=dict(cams=[cam] * nf, states=[dict(head=[0, 0, 1.6])] * nf))
tl = dict(scenes=[dict(id='SC', frames=[0, nf - 1])], frames=nf, duration=nf / 30)
ep = dict(captions=dict(style=dict(size_px_at_1920=96, outline_px_at_1920=8, margin_bottom_frac=0.2, font='Inter', primary='#FFFFFF', highlight='#FFD84D', outline='#000000')),
          narration_gap=dict(after_phrase=0, start_s=1.8, frames=36))
acc = {'aligned'}
r = CG.build(ep, T, tl, tracks, acc, 540, 960, os.path.join(tempfile.mkdtemp(), 'c.ass'))
last = [g for g in r['detail'] if g['t'][0] < 1.8][-1]
check('captions: the caption before the gap ends at the gap start', last['t'][1] == 1.8, last['t'])
check('captions: none inside the gap, report PASS', r['captions_in_gap'] == [] and r['PASS'], r['narration_gap_s'])
ep_short = dict(ep, narration_gap=dict(after_phrase=0, start_s=0.9, frames=36))       # words spoken inside the gap: must fail, never be hidden
r2 = CG.build(ep_short, T, tl, tracks, acc, 540, 960, os.path.join(tempfile.mkdtemp(), 'c.ass'))
check('captions: a caption inside the gap fails', r2['captions_in_gap'] and not r2['PASS'], r2['captions_in_gap'])
ep_odd = dict(ep, narration_gap=dict(after_phrase=0, start_s=53 / 30, frames=36))        # gap start not on a 1/100 s step (1.7667 s)
r3 = CG.build(ep_odd, T, tl, tracks, acc, 540, 960, os.path.join(tempfile.mkdtemp(), 'c.ass'))
last3 = [g for g in r3['detail'] if g['t'][0] < 53 / 30][-1]
check('captions: as stored (1/100 s) the caption ends before the first gap frame', round(last3['t'][1], 2) == 1.76 and r3['PASS'], last3['t'])
# O32: cut_after_caption moves a scene cut (later only) to the first frame after the previous phrase's caption
T2 = dict(phrases=[dict(words=[wd('gym,', 1.08, 1.81)]), dict(words=[wd('his', 1.858, 2.01)]), dict(words=[wd('x', 5.0, 5.2)])])
W2 = [dict(id='A', t0=0.0, t1=1.8, first=0, last=0), dict(id='B', t0=1.8, t1=4.5, first=1, last=1), dict(id='C', t0=4.5, t1=6.0, first=2, last=2)]
ep2 = dict(scenes=[dict(id='A'), dict(id='B', cut_after_caption=True), dict(id='C')])
c2 = RUN.caption_cuts(ep2, W2, T2)
check('caption cut: B starts on the first frame after "gym," caption (1.8667 s), A ends there', c2[1]['t0'] == c2[0]['t1'] == 1.8667 and c2[2] == W2[2], c2[:2])
check('caption cut: off by default', RUN.caption_cuts(dict(scenes=[dict(id='A'), dict(id='B'), dict(id='C')]), W2, T2) == W2)
sc_bad = dict(dance=dict(motion='JOE_DANCE_REF_01', file='inputs/JOE_DANCE_REF_01.motion.json', sha256='3ab4aeebe43b4b845789b4fc8505ad8e8698baef65a77f6a00e68fe3ae627812', lead_in='spin'), character_rig='MC01_v3_1')
if os.path.exists(f'{R}/s6/episodes/EP001/inputs/JOE_DANCE_REF_01.motion.json'):
    check('dance: unknown lead_in rejected', 'lead_in' in (rej(sc_bad) or ''))
g2 = RUN.gap_cuts(dict(narration_gap=dict(after_phrase=12, start_s=38.766667, frames=158, cut_in_at_gap=True)), W)
check('gap: cut_in_at_gap moves the cut into the gap scene to the gap start, the scene before takes its phrases', g2[0]['t1'] == g2[1]['t0'] == 38.7667 and g2[1]['t1'] == 44.0333, g2)
print('ALL PASS' if not fails else f'FAILED: {fails}'); sys.exit(1 if fails else 0)

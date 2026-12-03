# MC_01 Stage 6 — audio: narration (primary, never altered except loudness gain) + restrained, original, locally synthesised SFX.
# SFX are generated here from deterministic DSP (no samples, no downloads, no licences required). Music: off unless the episode asks,
# and no music source is bundled — a music request without a supplied licensed track is reported, never improvised.
import os, json, subprocess, wave
import numpy as np
SR = 48000
def _env(n, a=0.005, r=0.2):
    t = np.arange(n) / SR; e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / max(r, 1e-4)); return e
def _noise(n, seed): return np.random.default_rng(seed).standard_normal(n)
def _lp(x, alpha):                                   # one-pole low-pass (alpha may vary per sample)
    y = np.zeros_like(x); acc = 0.0; al = np.broadcast_to(alpha, x.shape)
    for i in range(len(x)): acc += al[i] * (x[i] - acc); y[i] = acc
    return y
def synth(kind):
    if kind == 'whoosh':                             # band-limited noise swept up then down, 0.45 s
        n = int(0.45 * SR); t = np.linspace(0, 1, n); a = 0.02 + 0.25 * np.sin(np.pi * t) ** 2
        x = _lp(_noise(n, 11), a) - _lp(_lp(_noise(n, 11), a), 0.01); x *= np.sin(np.pi * t) ** 1.5
    elif kind == 'reveal_sting':                     # two soft bell partials, 0.9 s
        n = int(0.9 * SR); t = np.arange(n) / SR
        x = (np.sin(2 * np.pi * 659.3 * t) + 0.6 * np.sin(2 * np.pi * 987.8 * t) + 0.25 * np.sin(2 * np.pi * 1318.5 * t)) * _env(n, 0.004, 0.35)
    elif kind == 'accent':                           # short woody "bonk", 0.25 s
        n = int(0.25 * SR); t = np.arange(n) / SR; f = 220 * np.exp(-t * 9)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.002, 0.06) + 0.15 * _noise(n, 7) * _env(n, 0.001, 0.01)
    elif kind == 'awkward_sting':                    # descending two-note "womp", 0.8 s
        n = int(0.8 * SR); t = np.arange(n) / SR; f = np.where(t < 0.32, 311.1, 233.1) * (1 - 0.04 * np.clip((t - 0.32) / 0.48, 0, 1))
        x = (np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.3 + np.sin(2 * np.pi * np.cumsum(f) / SR)) * _env(n, 0.01, 0.45)
        x = _lp(x, 0.08)
    else: raise ValueError(kind)
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.89; return x.astype(np.float32)
def write_wav(path, x):
    st = np.stack([x, x], 1); pcm = (np.clip(st, -1, 1) * 32767).astype('<i2')
    w = wave.open(path, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes()); w.close()
def mix(narration, cues, duration, out_dir, target_lufs=-14.0, music=None):
    os.makedirs(f'{out_dir}/sfx', exist_ok=True); inputs = ['-i', narration]; parts = []; made = {}
    for c in cues:
        if c['kind'] not in made: p = f"{out_dir}/sfx/{c['kind']}.wav"; write_wav(p, synth(c['kind'])); made[c['kind']] = p
    for i, c in enumerate(cues):
        inputs += ['-i', made[c['kind']]]; ms = int(round(c['t'] * 1000))
        parts.append(f"[{i + 1}:a]volume={c['gain_db']}dB,adelay={ms}|{ms}[s{i}]")
    nar = f"[0:a]aresample={SR},aformat=channel_layouts=stereo,apad=whole_dur={duration}[n]"
    mixin = '[n]' + ''.join(f'[s{i}]' for i in range(len(cues)))
    fc = ';'.join([nar] + parts + [f"{mixin}amix=inputs={len(cues) + 1}:normalize=0:duration=first[m]"])
    pre = f'{out_dir}/mix_premaster.wav'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *inputs, '-filter_complex', fc, '-map', '[m]', '-t', f'{duration:.4f}', '-ar', str(SR), pre], check=True)
    # two-pass loudness normalisation (EBU R128), true-peak ceiling -1.5 dBTP
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', pre, '-af', f'loudnorm=I={target_lufs}:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True)
    js = json.loads(r.stderr[r.stderr.rfind('{'):r.stderr.rfind('}') + 1])
    out = f'{out_dir}/episode_mix.wav'
    af = (f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:"
          f"measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true,aresample={SR}")
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', pre, '-af', af, '-ar', str(SR), '-ac', '2', '-t', f'{duration:.4f}', out], check=True)
    rep = dict(narration=narration, sfx=[dict(c, file=os.path.basename(made[c['kind']])) for c in cues], music=('requested but no licensed track supplied: none used' if music else 'off'),
               premaster_loudness=js, mix=out)
    json.dump(rep, open(f'{out_dir}/mix_report.json', 'w'), indent=1); return rep

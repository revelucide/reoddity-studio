"""Smoothness of a rendered clip vs the reference: frame-difference energy E_t = mean |gray_t - gray_(t-1)| (0..1).
roughness = mean|dE| / mean E; flips = sign changes of dE; jerk = mean|d2E| / mean E. Flips within 1 frame of a listed
snap hit are also counted separately (snap hits are allowed to be sharp).

    python smoothness.py KEYS_V2.json OUT.json NAME=GLOB [NAME=GLOB ...]
"""
import sys, glob, json
import numpy as np
from PIL import Image

KEYS, OUT = sys.argv[1:3]
snaps = [k['f'] for k in json.load(open(KEYS))['keys'] if k.get('built', {}).get('played_as', k['t']) == 'snap']
near = set(x for s in snaps for x in (s - 1, s, s + 1))
res = {}
for arg in sys.argv[3:]:
    name, pat = arg.split('=', 1); fs = sorted(glob.glob(pat)); prev = None; E = []
    for f in fs:
        im = np.asarray(Image.open(f).convert('L'), dtype=np.float32) / 255
        if prev is not None: E.append(float(np.abs(im - prev).mean()))
        prev = im
    E = np.array(E); d = np.diff(E); fl = np.where(np.sign(d[1:]) * np.sign(d[:-1]) < 0)[0] + 1   # index into E = transition (t-1 -> t)
    at_snap = int(sum(1 for i in fl if (i + 1) in near))       # E[i] is the change from frame i to i+1 (0-based frames)
    res[name] = dict(frames=len(fs), roughness=round(float(np.abs(d).mean() / E.mean()), 3), flips=int(len(fl)),
                     flips_outside_snap_hits=int(len(fl)) - at_snap, jerk=round(float(np.abs(np.diff(E, 2)).mean() / E.mean()), 3))
    print(name, res[name])
json.dump(dict(metric='E_t = mean abs grayscale frame difference; roughness = mean|dE|/mean E; flips = sign changes of dE; '
                      'jerk = mean|d2E|/mean E', snap_hits_0based=snaps, results=res), open(OUT, 'w'), indent=1)

"""Smoothness / fluidity pass on a dense JOE_DANCE_REF_01.motion.json (reoddity_motion/1), owner request 2026-12-20.

    python3 -I smooth_motion.py IN.motion.json OUT.motion.json [--beats beats/reference_beats.json] [--scale 1.0]

Per bone, in the tangent space around the bone's mean rotation:
  1. low-pass: Gaussian smoothing over time removes 1-2 frame back-and-forth twitches (sigma per body region);
     around snap hits the smoothing is reduced so hits still land on their frame;
  2. overlap / follow-through: distal bones (chest, neck, head, forearms, hands, fingers) trail their parent by a
     fraction of a frame, so a move rolls out through the arm instead of every joint stopping on the same frame.
Hips location gets the hips' smoothing. Poses and timing stay the reference's; nothing new is keyed.
"""
import sys, json, math
import numpy as np

a = sys.argv[1:]
IN, OUT = a[0], a[1]
BEATS = a[a.index('--beats') + 1] if '--beats' in a else None
SCALE = float(a[a.index('--scale') + 1]) if '--scale' in a else 1.0

D = json.load(open(IN)); B = D['bones']; R = np.array(D['rotation'], float); H = np.array(D['hips_location'], float)
N = R.shape[0]


def region(b):
    n = b.split(':')[1]
    if n == 'Hips': return 1.6, 0.0
    if n in ('Spine', 'Spine1'): return 1.6, 0.3
    if n == 'Spine2': return 1.6, 0.5
    if n == 'Neck': return 1.8, 0.8
    if n == 'Head': return 1.8, 1.2
    if n.endswith('Shoulder'): return 1.4, 0.4
    if n.endswith('ForeArm'): return 1.3, 0.7
    if n.endswith('Arm'): return 1.3, 0.3
    if n.endswith('Hand'): return 1.3, 1.1
    if 'Hand' in n: return 1.2, 1.6                       # fingers
    if n.endswith('UpLeg') or n.endswith('Leg'): return 1.0, 0.0
    return 1.0, 0.0                                       # feet, toes


def qmul(p, q):
    w1, x1, y1, z1 = p; w2, x2, y2, z2 = q
    return np.array([w1*w2 - x1*x2 - y1*y2 - z1*z2, w1*x2 + x1*w2 + y1*z2 - z1*y2, w1*y2 - x1*z2 + y1*w2 + z1*x2, w1*z2 + x1*y2 - y1*x2 + z1*w2])


def qinv(q): return np.array([q[0], -q[1], -q[2], -q[3]])


def log(q):
    q = q if q[0] >= 0 else -q; v = q[1:]; s = np.linalg.norm(v)
    return np.zeros(3) if s < 1e-12 else v / s * 2 * math.atan2(s, q[0])


def exp(r):
    t = np.linalg.norm(r)
    return np.array([1.0, 0, 0, 0]) if t < 1e-12 else np.r_[math.cos(t / 2), r / t * math.sin(t / 2)]


def gauss(x, sig, w_keep):
    """Gaussian smoothing along axis 0 (edges reflected); w_keep[t] in 0..1 = how much of the original to keep."""
    if sig <= 0: return x
    r = int(math.ceil(3 * sig)); k = np.exp(-0.5 * (np.arange(-r, r + 1) / sig) ** 2); k /= k.sum()
    xp = np.concatenate([x[r:0:-1], x, x[-2:-r - 2:-1]]); y = np.zeros_like(x)
    for i, kv in enumerate(k): y += kv * xp[i:i + len(x)]
    return w_keep[:, None] * x + (1 - w_keep[:, None]) * y


def delay(x, d):
    if d <= 0: return x
    t = np.clip(np.arange(N) - d, 0, N - 1); i0 = np.floor(t).astype(int); i1 = np.minimum(i0 + 1, N - 1); f = (t - i0)[:, None]
    return x[i0] * (1 - f) + x[i1] * f


keep = np.zeros(N)
snaps = []
if BEATS:
    snaps = [k['f'] for k in json.load(open(BEATS))['keys'] if k.get('t') == 'snap']      # 0-based ref frame = row index
    for s in snaps:
        for o, w in ((0, 0.6), (-1, 0.35), (1, 0.35)):
            if 0 <= s + o < N: keep[s + o] = max(keep[s + o], w)

out = R.copy()
for j, b in enumerate(B):
    sig, dl = region(b); sig *= SCALE; dl *= SCALE
    q = R[:, j].copy()
    for t in range(1, N):
        if np.dot(q[t], q[t - 1]) < 0: q[t] = -q[t]
    m = q.mean(0); m /= np.linalg.norm(m); mi = qinv(m)
    v = np.array([log(qmul(mi, q[t])) for t in range(N)])
    v = delay(gauss(v, sig, keep), dl)
    out[:, j] = [qmul(m, exp(v[t])) for t in range(N)]
    if b.endswith(':Hips'): hs, _ = sig, dl
H2 = gauss(H, hs, keep)

D2 = dict(D); D2['version'] = f'ChatGPT frame-by-frame + studio smoothness/overlap pass (smooth_motion.py, scale {SCALE})'
D2['rotation'] = [[[round(float(c), 7) for c in out[t, j]] for j in range(len(B))] for t in range(N)]
D2['hips_location'] = [[round(float(c), 6) for c in H2[t]] for t in range(N)]
json.dump(D2, open(OUT, 'w'), separators=(',', ':'))
print('wrote', OUT, 'snaps', len(snaps))

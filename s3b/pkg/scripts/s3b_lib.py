# MC_01 Stage 3B facial expression system (pure Python, deterministic). Evaluates morph-target weights per frame.
# Layers and channel ownership (each morph target has exactly one writer at a time):
#   EXPRESSION : brow / lid-shape / cheek / mouth-shape morphs              (never BLINK_*, never EYES_LOOK_*)
#   BLINK      : BLINK_L, BLINK_R                                            (quick blinks only, seeded)
#   GAZE       : EYES_LOOK_LEFT/RIGHT/UP/DOWN                                (inside the tested ranges)
#   LIPSYNC    : JAW_OPEN, LIPS_PART, MOUTH_* (reserved for Stage 3C: overrides EXPRESSION on mouth channels while speaking)
#   coupled    : JAW_OPEN_TEETH always equals JAW_OPEN (lower teeth follow the skin jaw)
# Every frame is evaluated from scratch (absolute weights from preset data): no accumulation.
import math, random
FPS = 30
FACE_KEYS = ['BROW_UP_L', 'BROW_UP_R', 'BROW_DOWN_L', 'BROW_DOWN_R', 'BROW_INNER_UP_L', 'BROW_INNER_UP_R', 'SQUINT_L', 'SQUINT_R', 'WIDE_L', 'WIDE_R',
             'LID_DROOP_L', 'LID_DROOP_R', 'SMILE_L', 'SMILE_R', 'MOUTH_FROWN_L', 'MOUTH_FROWN_R', 'MOUTH_STRETCH_L', 'MOUTH_STRETCH_R', 'SNEER_L', 'SNEER_R',
             'MOUTH_SHIFT_L', 'MOUTH_SHIFT_R', 'LIP_PRESS', 'LIPS_PART', 'JAW_OPEN']
BLINK_KEYS = ['BLINK_L', 'BLINK_R', 'BLINK_HALF_L', 'BLINK_HALF_R']; GAZE_KEYS = ['EYES_LOOK_LEFT', 'EYES_LOOK_RIGHT', 'EYES_LOOK_UP', 'EYES_LOOK_DOWN']
OWNER = {**{k: 'EXPRESSION' for k in FACE_KEYS}, **{k: 'BLINK' for k in BLINK_KEYS}, **{k: 'GAZE' for k in GAZE_KEYS}, 'JAW_OPEN_TEETH': 'COUPLED'}
LIPSYNC_RESERVED = ['JAW_OPEN', 'LIPS_PART', 'MOUTH_SHIFT_L', 'MOUTH_SHIFT_R', 'MOUTH_STRETCH_L', 'MOUTH_STRETCH_R', 'LIP_PRESS']
GAZE_RANGE = dict(yaw=16.0, up=10.0, down=12.0)          # degrees, measured safe (Stage 3A)
JAW_SUSTAIN_MAX, JAW_EMPHATIC_MAX, EMPHATIC_MAX_S = 0.4, 0.5, 0.5      # fallback after the jaw repair: inner-lip faceting visible from ~0.6
LID_STATIC_MAX = dict(LID_DROOP=1.0, SQUINT=1.0)          # lid-shape keys are partial by construction (no full closure)
KEY_MAX = {k: 1.0 for k in ('BROW_UP_L', 'BROW_UP_R', 'BROW_DOWN_L', 'BROW_DOWN_R', 'BROW_INNER_UP_L', 'BROW_INNER_UP_R', 'MOUTH_SHIFT_L', 'MOUTH_SHIFT_R',
           'MOUTH_FROWN_L', 'MOUTH_FROWN_R', 'LIP_PRESS', 'SNEER_L', 'SNEER_R', 'MOUTH_STRETCH_L', 'MOUTH_STRETCH_R')}   # translation-only morphs: exact linear scaling
KEY_MAX.update(SMILE_L=1.0, SMILE_R=1.0)                                     # rotation-based lid/jaw/eye morphs stay <= 1.0
GROUP = lambda k: 'brow' if k.startswith('BROW') else 'lid' if k.startswith(('SQUINT', 'WIDE', 'LID')) else 'mouth'

def mj(u): u = max(0.0, min(1.0, u)); return u * u * u * (10 - 15 * u + 6 * u * u)
class Noise:
    def __init__(self, seed): r = random.Random(seed); self.c = [(r.uniform(1.6, 3.4), r.uniform(0, 6.283)) for _ in range(2)]
    def __call__(self, t): return sum(math.sin(6.283 * t / p + ph) for p, ph in self.c) / 2.0

def envelope(t, onset, hold, release):
    if t <= 0: return 0.0
    if t < onset: return mj(t / onset)
    if t < onset + hold: return 1.0
    return 1.0 - mj((t - onset - hold) / release)

class Segment:
    """One expression placed on a timeline: weights ramp in at t0 (per-group lead), hold, ramp out."""
    def __init__(self, P, name, t0, hold=None, release=True, seed=1, onset_s=None, release_s=None):
        p = P['expressions'][name]; self.p = p; self.t0 = t0; self.name = name
        self.on, self.hold, self.rel = (onset_s or p['onset']), (p['hold'] if hold is None else hold), (release_s or p['release'])
        self.release = release; self.lead = p.get('lead', {}); self.noise = Noise(seed); self.live = p.get('living', 0.05)
    def end(self): return self.t0 + self.on + self.hold + (self.rel if self.release else 0)
    def weight(self, t, group):
        tt = t - self.t0 - self.lead.get(group, 0.0)
        if not self.release and tt >= self.on: return 1.0
        return envelope(tt, self.on, self.hold, self.rel)
    def keys(self, t):
        out = {}
        for k, v in self.p['keys'].items():
            w = self.weight(t, GROUP(k))
            if w > 0: out[k] = v * w * (1 + self.live * self.noise(t + len(k)) * (1 if 0 < t - self.t0 - self.on < self.hold else 0))
        pl = self.p.get('pulse')                                                         # rhythmic channels (laughing)
        if pl:
            w = self.weight(t, 'mouth'); ph = max(0.0, t - self.t0 - self.on)
            s = 0.5 - 0.5 * math.cos(2 * math.pi * pl['hz'] * ph)
            for k, a in pl['keys'].items(): out[k] = out.get(k, 0.0) + a * s * w
        em = self.p.get('emphatic')                                                      # short validated peak (e.g. full jaw for shock)
        if em:
            u = t - self.t0 - em['at']; d = em['dur']
            if 0 <= u <= d:
                s = math.sin(math.pi * u / d)
                for k, v in em['keys'].items(): out[k] = max(out.get(k, 0.0), v * s * self.weight(t, GROUP(k)))
        return out
    def gaze(self, t):
        g = self.p.get('gaze'); w = self.weight(t, 'eyes')
        if not g or w <= 0: return None
        tt = t - self.t0; pts = [(0.0, 0.0, 0.0)] + [tuple(x) for x in g]
        for (a, ya, pa), (b, yb, pb) in zip(pts, pts[1:]):
            if tt <= b:
                u = mj((tt - a) / max(b - a, 1e-6)) if tt > a else 0.0
                return ((ya + (yb - ya) * u) * w, (pa + (pb - pa) * u) * w)
        return (pts[-1][1] * w, pts[-1][2] * w)

def blink_track(seed, length, suppress=(), forced=(), slow=False):
    """Seeded natural blinks: 0.10 s close, 0.17 s open (slow: 0.13 / 0.22). Returns list of start times."""
    r = random.Random(seed); t = r.uniform(0.6, 1.5); out = []
    while t < length - 0.4:
        if not any(a <= t <= b for a, b in suppress): out.append(t)
        t += r.uniform(2.3, 4.6)
    out += list(forced); return sorted(out), (0.13, 0.22) if slow else (0.10, 0.17)
def blink_value(t, starts, timing):
    c, o = timing; v = 0.0
    for s in starts:
        u = t - s
        if 0 <= u < c: v = max(v, mj(u / c))
        elif c <= u < c + o: v = max(v, 1 - mj((u - c) / o))
    return v

class Performance:
    """A facial clip: expression segments + blink layer + gaze layer. frame(f) -> {morph: weight}."""
    def __init__(self, P, spec, seed):
        self.length = spec['length']; self.segs = []
        for i, s in enumerate(spec['segments']):
            self.segs.append(Segment(P, s['expr'], s['t'], s.get('hold'), s.get('release', True), seed * 31 + i, s.get('onset_s'), s.get('release_s')))
        sup = [(sg.t0 + sg.on * 0.5, sg.t0 + sg.on + sg.hold) for sg in self.segs if sg.p.get('no_blink_hold')]
        forced = [sg.t0 + sg.on + x for sg in self.segs for x in sg.p.get('blinks_at', [])]
        slow = any(sg.p.get('slow_blink') for sg in self.segs)
        self.blinks, self.btime = blink_track(seed, self.length, sup, forced, slow)
        self.drift = Noise(seed + 7)
    def frame(self, f):
        t = f / FPS; w = {k: 0.0 for k in FACE_KEYS}; emph = False
        for sg in self.segs:
            for k, v in sg.keys(t).items():
                assert OWNER[k] == 'EXPRESSION', f'{sg.name} writes {k} owned by {OWNER[k]}'
                w[k] = max(w[k], v) if sg.release is False else w[k] + v                      # crossfades sum complementary envelopes
            em = sg.p.get('emphatic')
            if em and 0 <= t - sg.t0 - em['at'] <= em['dur']: emph = True
        for k in w: w[k] = max(0.0, min(KEY_MAX.get(k, 1.0), w[k]))
        w['JAW_OPEN'] = min(w['JAW_OPEN'], JAW_EMPHATIC_MAX if emph else JAW_SUSTAIN_MAX)
        yaw = pitch = 0.0
        for sg in self.segs:
            g = sg.gaze(t)
            if g: yaw += g[0]; pitch += g[1]
        yaw += 1.2 * self.drift(t); pitch += 0.6 * self.drift(t + 3.1)                  # tiny living gaze drift
        yaw = max(-GAZE_RANGE['yaw'], min(GAZE_RANGE['yaw'], yaw)); pitch = max(-GAZE_RANGE['down'], min(GAZE_RANGE['up'], pitch))
        w['EYES_LOOK_LEFT'] = max(0.0, yaw) / 16.0; w['EYES_LOOK_RIGHT'] = max(0.0, -yaw) / 16.0
        w['EYES_LOOK_UP'] = max(0.0, pitch) / 10.0; w['EYES_LOOK_DOWN'] = max(0.0, -pitch) / 12.0
        b = blink_value(t, self.blinks, self.btime)                                     # arc-correct: rest -> half -> full (no chord through the eye)
        half, full = (2 * b, 0.0) if b <= 0.5 else (2 - 2 * b, 2 * b - 1)
        for k in ('WIDE_L', 'WIDE_R', 'LID_DROOP_L', 'LID_DROOP_R', 'SQUINT_L', 'SQUINT_R'): w[k] *= max(0.0, 1.0 - 3.0 * b)   # blink owns the lids while it fires
        w['BLINK_HALF_L'] = w['BLINK_HALF_R'] = half; w['BLINK_L'] = w['BLINK_R'] = full; w['_blink'] = b
        w['JAW_OPEN_TEETH'] = w['JAW_OPEN']
        bl = w.pop('_blink')
        return {k: round(v, 6) for k, v in w.items()}, dict(emphatic=emph, gaze=(round(yaw, 3), round(pitch, 3)), blink=round(bl, 4))

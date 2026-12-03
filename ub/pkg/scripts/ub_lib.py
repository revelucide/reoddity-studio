# MC_01 upper-body library, stage 1: idle breathing, weight shifts, head/torso turns.
# Reads the approved MC_01 v3 GLB only. Writes new actions into a new .blend. Never touches masters or locomotion scripts.
#
# LAYERS and BONE OWNERSHIP (a layer may only write the bones listed; everything else is rejected):
#   STANCE  : Hips (translation + rotation), legs via IK (UpLeg, Leg, Foot, ToeBase), arm carry (Arm, ForeArm)
#   POSTURE : Spine, Spine1, Spine2, Neck, Head, L/R Shoulder           (preset posture offsets, e.g. relaxed slouch)
#   BREATH  : Spine1, Spine2, L/R Shoulder, Neck, Head                  (chest rise + head stabilisation, micro motion)
#   SHIFT   : Hips (offsets fed to STANCE), Spine, Spine1, Neck, Head   (weight transfer + counter-rotation)
#   LOOK    : Head, Neck, Spine2, Spine1, Spine, L/R Shoulder           (looks, tilts, torso turns)
# Rotation layers are additive in the body frame and summed per bone/axis, then clamped to the measured safe limits.
# With WALKING as the base, only POSTURE/BREATH/LOOK may run (they never own Hips or legs), so locomotion and foot-lock stay untouched.
import bpy, math, json, random, numpy as np
from mathutils import Matrix, Vector

P = 'mixamorig:'; FPS = 30
OWN = {'POSTURE': {'Spine', 'Spine1', 'Spine2', 'Neck', 'Head', 'LeftShoulder', 'RightShoulder'},
       'BREATH': {'Spine1', 'Spine2', 'LeftShoulder', 'RightShoulder', 'Neck', 'Head'},
       'SHIFT': {'Spine', 'Spine1', 'Neck', 'Head'},
       'LOOK': {'Head', 'Neck', 'Spine2', 'Spine1', 'Spine', 'LeftShoulder', 'RightShoulder'}}
# measured safe limits (deg, body frame) - see rig inspection report
LIMITS = {'Head':   dict(yaw=4, down=4, up=5, roll=4),
          'Neck':   dict(yaw=20, down=15, up=8, roll=8),
          'Spine2': dict(yaw=12, down=15, up=15, roll=6),
          'Spine1': dict(yaw=20, down=15, up=10, roll=8),
          'Spine':  dict(yaw=20, down=10, up=8, roll=6)}
SH_LIM = dict(elevate=6, depress=4, retract=8, protract=8)
ARM_DOWN = 36.0

def ss(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def mj(x): x = min(1.0, max(0.0, x)); return x ** 3 * (10 - 15 * x + 6 * x * x)          # minimum-jerk

# ---------------------------------------------------------------- smooth variation (no jitter: < 0.5 Hz components)
class Smooth:
    def __init__(self, seed, period=(3.0, 7.0), n=3):
        r = random.Random(seed); self.c = [(r.uniform(*period), r.uniform(0, 2 * math.pi), r.uniform(0.5, 1.0)) for _ in range(n)]
        self.norm = sum(a for _, _, a in self.c)
    def __call__(self, t): return sum(a * math.sin(2 * math.pi * t / p + ph) for p, ph, a in self.c) / self.norm

# ---------------------------------------------------------------- breathing signal: inhale 40 %, exhale 50 %, rest 10 %, per-cycle variation
class Breath:
    def __init__(self, seed=7):
        self.r = random.Random(seed); self.cycles = []; self.t_end = 0.0
    def _extend(self, t, bpm, var):
        while self.t_end <= t + 10:
            per = 60.0 / max(bpm, 4) * (1 + self.r.uniform(-var, var)); amp = 1 + self.r.uniform(-1.5 * var, 1.5 * var)
            self.cycles.append((self.t_end, per, amp)); self.t_end += per
    def __call__(self, t, bpm, var=0.08):
        self._extend(t, bpm, var)
        for t0, per, amp in self.cycles:
            if t0 <= t < t0 + per:
                u = (t - t0) / per
                if u < 0.40: v = 0.5 - 0.5 * math.cos(math.pi * u / 0.40)                  # inhale (ease in-out)
                elif u < 0.90: x = (u - 0.40) / 0.50; v = 1 - (1 - math.exp(-3.2 * x)) / (1 - math.exp(-3.2))   # passive exhale
                else: v = 0.0
                return v * amp
        return 0.0

# ---------------------------------------------------------------- presets (all values scale with intensity)
IDLE_PRESETS = {
    'IDLE_NEUTRAL':   dict(bpm=14, amp=1.0, micro=1.0, posture={}),
    'IDLE_RELAXED':   dict(bpm=11, amp=1.25, micro=1.3,
                           posture={('Spine1', 'pitch'): 4.0, ('Spine2', 'pitch'): 3.0, ('Neck', 'pitch'): 3.0,
                                    ('LeftShoulder', 'protract'): 3.0, ('RightShoulder', 'protract'): 3.0,
                                    ('LeftShoulder', 'elevate'): -2.0, ('RightShoulder', 'elevate'): -2.0},
                           shift=dict(side=0.35)),                                        # relaxed: weight slightly on one leg
    'IDLE_ATTENTIVE': dict(bpm=17, amp=0.7, micro=0.6,
                           posture={('Spine1', 'pitch'): -2.0, ('Spine2', 'pitch'): -3.0, ('Neck', 'pitch'): -1.0,
                                    ('LeftShoulder', 'retract'): 3.0, ('RightShoulder', 'retract'): 3.0}),
}
# weight shifts: side (+ = onto LEFT leg), fwd (+ = forward), in "intensity 1" units
SHIFT_PRESETS = {'SHIFT_LEFT': dict(side=1.0), 'SHIFT_RIGHT': dict(side=-1.0), 'SHIFT_FORWARD': dict(fwd=1.0),
                 'SHIFT_BACK': dict(fwd=-1.0), 'RETURN_NEUTRAL': dict()}
# looks: yaw (+ = left), pitch (+ = down), roll (+ = tilt to his left), torso (+ = chest turns left)
LOOK_PRESETS = {'LOOK_LEFT': dict(yaw=35), 'LOOK_RIGHT': dict(yaw=-35), 'LOOK_UP': dict(pitch=-18), 'LOOK_DOWN': dict(pitch=24),
                'HEAD_TILT': dict(roll=10), 'TORSO_TURN_LEFT': dict(torso=28), 'TORSO_TURN_RIGHT': dict(torso=-28),
                'LOOK_RETURN_NEUTRAL': dict()}

# ---------------------------------------------------------------- layer evaluation
def shift_offsets(side, fwd):
    """weight shift -> pelvis offsets + counter rotations (deg). side=+1 puts the weight on the LEFT leg."""
    return dict(hips_dx=0.045 * side, hips_dy=-0.022 * fwd, hips_roll=3.0 * side, hips_pitch=2.0 * fwd, hips_yaw=1.5 * side,
                rot={('Spine', 'roll'): -1.6 * side, ('Spine1', 'roll'): -1.4 * side, ('Neck', 'roll'): -0.4 * side,
                     ('Spine', 'pitch'): -1.5 * fwd, ('Spine1', 'pitch'): 0.8 * fwd, ('Spine1', 'yaw'): -1.0 * side})

def look_distribution(yaw=0.0, pitch=0.0, roll=0.0, torso=0.0):
    """split a look target over the chain. Returns {(bone, axis): deg} for head-group and chest-group separately."""
    head, chest = {}, {}
    # torso turn: chest carries it, head/neck look 15 % beyond
    chest[('Spine', 'yaw')] = 0.25 * torso; chest[('Spine1', 'yaw')] = 0.45 * torso; chest[('Spine2', 'yaw')] = 0.30 * torso
    y = yaw + 0.15 * torso
    # small looks: head initiates; chest joins with 10 % always and takes whatever the neck cannot
    c = 0.10 * y; h = max(-LIMITS['Head']['yaw'], min(LIMITS['Head']['yaw'], 0.12 * y))
    n = y - c - h; nl = LIMITS['Neck']['yaw'] - 2
    if abs(n) > nl: c += n - math.copysign(nl, n); n = math.copysign(nl, n)
    head[('Head', 'yaw')] = h; head[('Neck', 'yaw')] = n
    chest[('Spine2', 'yaw')] += 0.30 * c; chest[('Spine1', 'yaw')] += 0.45 * c; chest[('Spine', 'yaw')] += 0.25 * c
    if pitch >= 0:   # down
        head[('Neck', 'pitch')] = 0.60 * pitch; head[('Head', 'pitch')] = 0.10 * pitch; chest[('Spine2', 'pitch')] = 0.30 * pitch
    else:            # up
        head[('Neck', 'pitch')] = 0.40 * pitch; head[('Head', 'pitch')] = 0.25 * pitch; chest[('Spine2', 'pitch')] = 0.35 * pitch
    head[('Neck', 'roll')] = 0.67 * roll; head[('Head', 'roll')] = 0.33 * roll
    tot = yaw + torso                    # shoulders respond subtly on bigger turns
    s = max(-3.0, min(3.0, 0.07 * tot)) if abs(tot) > 12 else 0.0
    chest[('LeftShoulder', 'retract')] = s; chest[('RightShoulder', 'retract')] = -s
    return head, chest

def clamp(bone, axis, v):
    if bone in LIMITS:
        L = LIMITS[bone]
        if axis == 'yaw': return max(-L['yaw'], min(L['yaw'], v))
        if axis == 'pitch': return max(-L['up'], min(L['down'], v))
        if axis == 'roll': return max(-L['roll'], min(L['roll'], v))
    if 'Shoulder' in bone:
        if axis == 'elevate': return max(-SH_LIM['depress'], min(SH_LIM['elevate'], v))
        if axis == 'retract': return max(-SH_LIM['protract'], min(SH_LIM['retract'], v))
        if axis == 'protract': return max(-SH_LIM['retract'], min(SH_LIM['protract'], v))
    return v

class Track:
    """a scalar/vector target that blends from its previous value to a new target with optional anticipation and delay"""
    def __init__(self, init): self.keys = [(-1.0, 1e-3, init, init, 0.0, 0.0)]          # (t0, T, frm, to, antic, delay)
    def set(self, t0, T, to, antic=0.0, delay=0.0):
        if t0 <= 0 and T <= 0.05:                        # clip starts already in this state: no transition at all
            self.keys = [(-1.0, 1e-3, to, to, 0.0, 0.0)]; return
        frm = self.value(t0); self.keys.append((t0, max(T, 1e-3), frm, to, antic, delay))
    def value(self, t):
        t0, T, frm, to, a, dl = [k for k in self.keys if k[0] <= t][-1]
        u = (t - t0 - dl) / T; p = mj(u)
        if a and 0 < u < 0.22: p -= a * math.sin(math.pi * u / 0.22)                   # anticipation: small move the other way
        return {k: frm[k] + (to[k] - frm[k]) * p for k in to}

# ---------------------------------------------------------------- composer
class Composer:
    """events: list of dict(preset, t, dur, intensity, transition, [params]). Builds per-frame layer values."""
    def __init__(self, events, length, seed=11, base='STANCE'):
        self.events = sorted(events, key=lambda e: e['t']); self.length = length; self.base = base
        self.breath = Breath(seed); self.n1 = Smooth(seed + 1); self.n2 = Smooth(seed + 2); self.n3 = Smooth(seed + 3, (4, 9))
        self.n4 = Smooth(seed + 4, (5, 11))
        zero_post = {}; self.post = Track(dict(w=0.0)); self.post_target = {}
        self.idle = Track(dict(bpm=14.0, amp=1.0, micro=1.0)); self.shift = Track(dict(side=0.0, fwd=0.0))
        self.lookH = Track(dict(yaw=0.0, pitch=0.0, roll=0.0, torso=0.0)); self.lookC = Track(dict(yaw=0.0, pitch=0.0, roll=0.0, torso=0.0))
        self.posture_tracks = Track({})
        self._post = Track({k: 0.0 for k in self._posture_keys()})
        for e in self.events: self._apply(e)
    def _posture_keys(self):
        ks = set()
        for p in IDLE_PRESETS.values(): ks |= set(f'{b}|{a}' for b, a in p['posture'])
        return sorted(ks)
    def _apply(self, e):
        name, t, I, T = e['preset'], e['t'], e.get('intensity', 1.0), e.get('transition', 0.8)
        if name in IDLE_PRESETS:
            if self.base == 'WALK' and IDLE_PRESETS[name].get('shift'): pass                 # walking owns the pelvis
            p = IDLE_PRESETS[name]
            self.idle.set(t, T, dict(bpm=p['bpm'] * e.get('speed', 1.0), amp=p['amp'] * I, micro=p['micro'] * I))
            self._post.set(t, T, {k: p['posture'].get(tuple(k.split('|')), 0.0) * I for k in self._posture_keys()})
            if self.base != 'WALK':
                sh = p.get('shift', {})
                self.shift.set(t, T * 1.4, dict(side=sh.get('side', 0.0) * I, fwd=sh.get('fwd', 0.0) * I))
        elif name in SHIFT_PRESETS:
            if self.base == 'WALK': raise ValueError(f'{name} owns the pelvis: not allowed on a walking base')
            p = SHIFT_PRESETS[name]; self.shift.set(t, T, dict(side=p.get('side', 0.0) * I, fwd=p.get('fwd', 0.0) * I))
        elif name in LOOK_PRESETS:
            p = LOOK_PRESETS[name]; to = dict(yaw=p.get('yaw', 0.0) * I, pitch=p.get('pitch', 0.0) * I, roll=p.get('roll', 0.0) * I,
                                              torso=p.get('torso', 0.0) * I)
            for k in ('yaw', 'pitch', 'roll', 'torso'): to[k] = e.get(k, to[k])           # explicit target overrides
            self.lookH.set(t, T * 0.85, to, antic=0.04)                                    # head/neck lead
            self.lookC.set(t, T * 1.10, to, antic=0.025, delay=0.12 * T)                   # chest follows, slower
        else: raise KeyError(name)
    def frame(self, f):
        """returns dict(rot={(bone,axis):deg}, hips=dict(dx,dy,roll,pitch,yaw)) for frame f"""
        t = f / FPS; rot = {}
        def add(layer, bone, axis, v):
            assert bone in OWN[layer], f'{layer} may not write {bone}'
            rot[(bone, axis)] = rot.get((bone, axis), 0.0) + v
        # POSTURE
        for k, v in self._post.value(t).items():
            b, a = k.split('|'); add('POSTURE', b, a, v)
        # BREATH (+ micro motion)
        iv = self.idle.value(t); b = self.breath(t, iv['bpm'], var=0.14) * iv['amp']; m = iv['micro']
        add('BREATH', 'Spine1', 'pitch', -0.6 * b); add('BREATH', 'Spine2', 'pitch', -1.3 * b)
        add('BREATH', 'LeftShoulder', 'elevate', 1.1 * b + 0.5 * m * self.n1(t)); add('BREATH', 'RightShoulder', 'elevate', 1.1 * b + 0.5 * m * self.n2(t))
        add('BREATH', 'Neck', 'pitch', 1.3 * b + 0.35 * m * self.n3(t)); add('BREATH', 'Head', 'pitch', 0.5 * b)
        add('BREATH', 'Neck', 'yaw', 0.6 * m * self.n4(t)); add('BREATH', 'Head', 'roll', 0.3 * m * self.n1(t * 0.7))
        # SHIFT
        hips = dict(dx=0.0, dy=0.0, roll=0.0, pitch=0.0, yaw=0.0)
        if self.base != 'WALK':
            s = self.shift.value(t); so = shift_offsets(s['side'], s['fwd'])
            hips = dict(dx=so['hips_dx'], dy=so['hips_dy'], roll=so['hips_roll'], pitch=so['hips_pitch'], yaw=so['hips_yaw'])
            for (bn, a), v in so['rot'].items(): add('SHIFT', bn, a, v)
            add('SHIFT', 'Neck', 'roll', -0.5 * hips['roll'])                               # head stays upright
        # LOOK (head group leads, chest group lags)
        h, _ = look_distribution(**self.lookH.value(t)); _, c = look_distribution(**self.lookC.value(t))
        for (bn, a), v in list(h.items()) + list(c.items()): add('LOOK', bn, a, v)
        return dict(rot={k: clamp(k[0], k[1], v) for k, v in rot.items()}, hips=hips)

# ---------------------------------------------------------------- applying rotations on a rig (body-frame axes, children first)
def body_axes(heading):
    Rz = Matrix.Rotation(heading, 3, 'Z')
    return dict(yaw=Rz @ Vector((0, 0, 1)), pitch=Rz @ Vector((1, 0, 0)), roll=Rz @ Vector((0, 1, 0)))
def shoulder_axis(bone, axis, ax):
    # LeftShoulder: elevate = -Y, retract = +Z ; RightShoulder: elevate = +Y, retract = -Z (world, body frame)
    left = bone.startswith('Left')
    if axis == 'elevate': return ax['roll'], (-1 if left else 1)
    if axis == 'retract': return ax['yaw'], (1 if left else -1)
    if axis == 'protract': return ax['yaw'], (-1 if left else 1)
def apply_rotations(arm, rot, heading):
    PB = arm.pose.bones; MW = arm.matrix_world; ax = body_axes(heading)
    items = []
    for (b, a), v in rot.items():
        if abs(v) < 1e-6: continue
        if 'Shoulder' in b: axis, sgn = shoulder_axis(b, a, ax); items.append((b, axis, sgn * v))
        else: items.append((b, ax[a], v))
    depth = lambda n: len(PB[P + n].parent_recursive)
    order = {'yaw': 0, 'pitch': 1, 'roll': 2}
    for b, axis, v in sorted(items, key=lambda e: -depth(e[0])):
        bpy.context.view_layer.update(); pb = PB[P + b]; h = MW @ pb.head
        R = Matrix.Translation(h) @ Matrix.Rotation(math.radians(v), 4, axis) @ Matrix.Translation(-h)
        m = MW.inverted() @ R @ MW @ pb.matrix
        pb.matrix = Matrix.LocRotScale(m.translation, m.to_quaternion(), (1, 1, 1)); pb.scale = (1, 1, 1)

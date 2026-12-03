# MC_01 Stage 2 — comedic performance layer. Reuses the approved Stage 1 library (imported read-only, never modified).
# Arm channels are local rotations on top of the approved relaxed "carry" pose; body acting adds onto Stage 1 channels and is
# clamped by the approved Stage 1 limits. Deterministic: no hashing, no global RNG; all randomness comes from explicit seeds.
import math, random, sys
sys.path.insert(0, '/home/claude/work/stage1_approved')
import ub_lib as U
from ub_lib import P, FPS

# ---------------------------------------------------------------- arm channel definitions (semantic -> body-frame axis, sign)
# body frame (character faces -Y): X = character left, Y = backwards, Z = up. 'TWIST' = the bone's own long axis.
ARM_AXES = {
    'Arm':     {'fwd': ('X', -1, -1), 'side': ('Y', -1, +1), 'across': ('Z', -1, +1)},     # (axis, sign Left, sign Right)
    'ForeArm': {'bend': ('X', -1, -1), 'sup': ('TWIST', -1, +1)},
    'Hand':    {'ext': ('LX', +1, +1), 'dev': ('LZ', +1, -1)},                              # LX/LZ = hand-local axes
}
ORDER = {'Arm': ('across', 'side', 'fwd'), 'ForeArm': ('bend', 'sup'), 'Hand': ('ext', 'dev')}   # applied world-first .. last
# Validated limits (STAGE2_FEASIBILITY.md). 'caution' values are allowed only after per-preset deformation QC.
ARM_LIM = {('Arm', 'fwd'): (-10, 45), ('Arm', 'side'): (-5, 45), ('Arm', 'across'): (-20, 30),
           ('ForeArm', 'bend'): (-5, 110), ('ForeArm', 'sup'): (-30, 105), ('Hand', 'ext'): (-15, 15), ('Hand', 'dev'): (-20, 20)}
ARM_CLEAN = {('Arm', 'fwd'): 30, ('Arm', 'side'): 30, ('Arm', 'across'): 30}   # above this: caution band, must pass sleeve QC
ARM_BONES = [s + b for s in ('Left', 'Right') for b in ('Arm', 'ForeArm', 'Hand')]
OWN2 = {'GESTURE': set(ARM_BONES),                                                     # Stage 2 owns the arms exclusively
        'ACT': {'Spine', 'Spine1', 'Spine2', 'Neck', 'LeftShoulder', 'RightShoulder'}}  # additive on Stage 1 body channels (no Head)

GRAV_K, DEP_K = 0.9, 1.5        # arm counter-rotation per degree of Stage 2 lean / shoulder depression
def arm_clamp(bone, ch, v):
    lo, hi = ARM_LIM[(bone, ch)]; return max(lo, min(hi, v))

# ---------------------------------------------------------------- timing helpers
def mj(x): return U.mj(x)
class KeyTrack:
    """Key-pose track. keys: list of (t, value, ease) ; ease: 'mj' (minimum jerk), 'out' (fast start), 'in' (slow start), 'hold'."""
    def __init__(self, keys): self.k = sorted(keys, key=lambda k: k[0])
    def __call__(self, t):
        k = self.k
        if t <= k[0][0]: return k[0][1]
        for (t0, v0, _), (t1, v1, e) in zip(k, k[1:]):
            if t <= t1:
                u = (t - t0) / max(t1 - t0, 1e-6)
                w = {'mj': mj(u), 'out': 1 - (1 - mj(u)) ** 1.6, 'in': mj(u) ** 1.6, 'hold': 0.0, 'lin': u}[e]
                return v0 + (v1 - v0) * w
        return k[-1][1]

class Wobble:
    """Low-frequency secondary motion (< 0.5 Hz), explicit seed."""
    def __init__(self, seed): r = random.Random(seed); self.c = [(r.uniform(2.5, 5.5), r.uniform(0, 6.283), r.uniform(0.5, 1)) for _ in range(3)]
    def __call__(self, t): return sum(a * math.sin(6.283 * t / p + ph) for p, ph, a in self.c) / 2.2

# ---------------------------------------------------------------- Stage 2 preset evaluation
SIDE = {'L': 'Left', 'R': 'Right'}
def channels_of(preset):
    out = {}
    for key, keys in preset.get('arms', {}).items():       # key 'L.ForeArm.bend'
        out[key] = keys
    return out

class Performer:
    """Evaluates one Stage 2 clip: Stage 1 events (idle / shift / look, via the approved Composer) + Stage 2 ACT + GESTURE keys.
    clip = dict(length, seed, s1_events=[...], act={ 'Spine1|pitch': [(t,v,ease),..] }, arms={ 'L.Arm.fwd': [(t,v,ease),..] },
                delay={channel_prefix: seconds}) ; base 'STANCE' or 'WALK'."""
    def __init__(self, clip, base='STANCE'):
        self.c = clip; self.base = base
        self.s1 = U.Composer(clip.get('s1_events', []), clip['length'], seed=clip['seed'], base=clip.get('base', base))
        self.act = {k: KeyTrack(v) for k, v in clip.get('act', {}).items()}
        self.arms = {k: KeyTrack(v) for k, v in clip.get('arms', {}).items()}
        self.delay = clip.get('delay_by_ch', {})
        self.wob = {s: Wobble(clip['seed'] * 10 + i) for i, s in enumerate(('L', 'R', 'T'))}
        self.sec = clip.get('secondary', 0.0)
        for k in self.act:
            b = k.split('|')[0]; assert b in OWN2['ACT'], f'ACT may not write {b}'
        for k in self.arms:
            s, b, ch = k.split('.'); assert SIDE[s] + b in OWN2['GESTURE'] and ch in ARM_AXES[b], k
    def _d(self, key): return self.delay.get(key, 0.0)
    def frame(self, f):
        t = f / FPS; fr = self.s1.frame(f); rot = dict(fr['rot'])
        for k, tr in self.act.items():
            b, a = k.split('|'); rot[(b, a)] = rot.get((b, a), 0.0) + tr(t - self._d(k))
        if self.sec:  # delayed secondary on shoulders following arm effort
            for s, sh in (('L', 'LeftShoulder'), ('R', 'RightShoulder')):
                rot[(sh, 'elevate')] = rot.get((sh, 'elevate'), 0.0) + self.sec * 0.25 * self.wob[s](t)
        rot = {k: U.clamp(k[0], k[1], v) for k, v in rot.items()}             # approved Stage 1 limits on the summed body channels
        arms = {}
        for k, tr in self.arms.items():
            s, b, ch = k.split('.'); arms[(SIDE[s] + b, ch)] = tr(t - self._d(k))
        # gravity-hang compensation: hanging arms stay vertical when Stage 2 acting leans the torso or drops the shoulders
        lean = sum(tr(t - self._d(k)) for k, tr in self.act.items() if k.split('|')[1] == 'pitch') + fr['hips']['pitch']
        for side in ('Left', 'Right'):
            arms[(side + 'Arm', 'fwd')] = arms.get((side + 'Arm', 'fwd'), 0.0) + GRAV_K * lean
            dep = -sum(tr(t - self._d(k)) for k, tr in self.act.items() if k == f'{side}Shoulder|elevate')
            if dep > 0: arms[(side + 'Arm', 'side')] = arms.get((side + 'Arm', 'side'), 0.0) + DEP_K * dep
        arms = {k: arm_clamp(k[0].replace('Left', '').replace('Right', ''), k[1], v) for k, v in arms.items()}
        return dict(rot=rot, hips=fr['hips'], arms=arms)

# ---------------------------------------------------------------- applying arm channels on a rig (Blender side)
def arm_frames(arm, carry_q):
    """Local axes per arm bone/channel, computed once at the carry pose (spine neutral). carry_q: {bone: Quaternion}."""
    from mathutils import Vector
    MW3 = arm.matrix_world.to_3x3(); ax = {}
    for side in ('Left', 'Right'):
        for b, chans in ARM_AXES.items():
            pb = arm.pose.bones[P + side + b]; W = (MW3 @ pb.matrix.to_3x3()).normalized(); Wi = W.inverted()
            for ch, (a, sl, sr) in chans.items():
                sg = sl if side == 'Left' else sr
                if a == 'TWIST': v = Vector((0, 1, 0))
                elif a == 'LX': v = Vector((1, 0, 0))
                elif a == 'LZ': v = Vector((0, 0, 1))
                else: v = Wi @ Vector({'X': (1, 0, 0), 'Y': (0, 1, 0), 'Z': (0, 0, 1)}[a])
                ax[(side + b, ch)] = (v.normalized(), sg)
    return ax

def apply_arms(arm, carry_q, axes, arms, weight=None, loco_q=None):
    """Set arm bones: q = carry @ delta. If weight/loco_q given (walking), slerp from the locomotion arm pose to the gesture pose."""
    from mathutils import Quaternion
    for side in ('Left', 'Right'):
        for b in ('Arm', 'ForeArm', 'Hand'):
            bn = side + b; q = carry_q[bn].copy()
            for ch in ORDER[b]:
                v = arms.get((bn, ch), 0.0)
                if abs(v) > 1e-9:
                    vec, sg = axes[(bn, ch)]; q = q @ Quaternion(vec, math.radians(v * sg))
            if loco_q is not None:
                w = weight.get(side, 0.0); q = loco_q[bn].slerp(q, w) if w < 1 else q
            arm.pose.bones[P + bn].rotation_quaternion = q

# ---------------------------------------------------------------- preset data -> clip specification
import copy
def _expand_ch(ch):
    if ch[:2] not in ('L.', 'R.', 'B.'): return [ch]
    side, rest = ch.split('.', 1)
    out = []
    for s in (('L', 'R') if side == 'B' else (side,)):
        out.append(f'{SIDE[s]}{rest}' if rest.startswith('Shoulder|') else f'{s}.{rest}')
    return out
def mirror_preset(p):
    q = copy.deepcopy(p); q.pop('mirror_of', None)
    sw = lambda ch: ({'L': 'R', 'R': 'L'}.get(ch[0], ch[0]) + ch[1:]) if ch[:2] in ('L.', 'R.') else ch
    def mval(ch, v): return -v if ch.split('|')[-1] in ('roll', 'yaw') and '|' in ch and not ch.startswith(('L.', 'R.', 'B.')) else v
    for k in q.get('keys', []):
        if isinstance(k[0], str): continue
        k[2] = {sw(c): mval(c, v) for c, v in k[2].items()}
    for e in q.get('s1', []):
        if e[0] == 'LOOK': e[3] = {a: (-v if a in ('yaw', 'roll', 'torso') else v) for a, v in e[3].items()}
        else: e[0] = {'SHIFT_LEFT': 'SHIFT_RIGHT', 'SHIFT_RIGHT': 'SHIFT_LEFT'}.get(e[0], e[0])
    if 'delay' in q: q['delay'] = {({'L': 'R', 'R': 'L'}.get(k, k)): v for k, v in q['delay'].items()}
    return q
def resolve(P, name):
    p = P['presets'][name]
    if 'mirror_of' in p: base = mirror_preset(P['presets'][p['mirror_of']]); base.update({k: v for k, v in p.items() if k != 'mirror_of'}); return base
    return p
def s1_event(e, dt=0.0):
    if e[0] == 'LOOK': return dict(preset='LOOK_RETURN_NEUTRAL', t=e[1] + dt, transition=e[2], intensity=1.0, **{k: float(v) for k, v in e[3].items()})
    return dict(preset=e[0], t=e[1] + dt, transition=e[2], intensity=e[3])
def preset_tracks(p, dt=0.0):
    """returns (tracks {channel: [(t, v, ease)]}, last_key_time) for one preset placed at time dt."""
    used = set()
    for k in p['keys']:
        if not isinstance(k[0], str): used |= {x for c in k[2] if c != '@neutral' for x in _expand_ch(c)}
    used |= {x for c in p.get('start', {}) for x in _expand_ch(c)}
    cur = {c: 0.0 for c in used}
    for c, v in p.get('start', {}).items():
        for x in _expand_ch(c): cur[x] = float(v)
    used = sorted(used)                                  # deterministic order (no hash-dependent set iteration)
    tr = {c: [(dt, cur[c], 'mj')] for c in used}; last = 0.0
    for k in p['keys']:
        if k[0] == 'hold':
            for c in used: tr[c].append((k[1] + dt, cur[c], 'mj'))
            last = max(last, k[1]); continue
        t, ease, d = k
        if '@neutral' in d:
            for c in used: cur[c] = 0.0; tr[c].append((t + dt, 0.0, ease))
        else:
            for c, v in d.items():
                for x in _expand_ch(c): cur[x] = float(v); tr[x].append((t + dt, float(v), ease))
        last = max(last, t)
    assert all(abs(v) < 1e-9 for v in cur.values()), 'preset must end at neutral'
    return tr, last

class RejectedCombination(ValueError): pass
STILL_EV = dict(preset='IDLE_NEUTRAL', t=0.0, transition=0.01, intensity=0.0)
def build_clip(P, seed, length, placements, s1=(), base='STANCE', look_override=False, isolated=False):
    """placements: [(preset_name, t0)]. Detects unsafe combinations and raises RejectedCombination."""
    ev = [STILL_EV] if isolated else []
    ev += [s1_event(e) for e in s1]
    own_looks = any(e[0] == 'LOOK' for e in s1)
    act, arms, delay_by_ch, windows = {}, {}, {}, []
    for name, t0 in placements:
        p = resolve(P, name); tr, last = preset_tracks(p, t0)
        win = (t0, t0 + p['length'])
        for (n2, w2, ch2) in windows:
            if win[0] < w2[1] - 1e-6 and w2[0] < win[1] - 1e-6 and set(tr) & ch2:
                raise RejectedCombination(f'{name} overlaps {n2} on channels {sorted(set(tr) & ch2)[:3]}...')
        windows.append((name, win, set(tr)))
        for e in p.get('s1', []):
            if base == 'WALK' and e[0].startswith(('SHIFT', 'RETURN_NEUTRAL')):
                raise RejectedCombination(f'{name}: weight shift ({e[0]}) is owned by locomotion on a walking base')
            if e[0] == 'LOOK' and own_looks:
                if look_override: continue
                raise RejectedCombination(f'{name}: look channel already driven by the clip (set look_override to override intentionally)')
            ev.append(s1_event(e, t0))
        dl = p.get('delay', {})
        for c, keys in tr.items():
            (arms if c[:2] in ('L.', 'R.') else act)[c] = sorted((arms if c[:2] in ('L.', 'R.') else act).get(c, []) + keys, key=lambda k: k[0])
            side = c[0] if c[:2] in ('L.', 'R.') else ('L' if c.startswith('Left') else 'R' if c.startswith('Right') else None)
            part = 'Hand' if '.Hand.' in c else 'ForeArm' if '.ForeArm.' in c else 'Shoulder' if 'Shoulder|' in c else 'body'
            d = dl.get(side, 0.0) if side else 0.0
            d += dl.get(part, 0.0)
            delay_by_ch[c] = delay_by_ch.get(c, d)
    # side envelopes for walking (arm takeover from the locomotion swing)
    env = {}
    for name, (a, b), chs in windows:
        p = resolve(P, name); _, last = preset_tracks(p, 0.0)
        for s in ('L', 'R'):
            if any(c.startswith(s + '.') for c in chs): env.setdefault(s, []).append((a, a + last))
    clip = dict(length=length, seed=seed, s1_events=sorted(ev, key=lambda e: e['t']), act=act, arms=arms, delay_by_ch=delay_by_ch, env=env, base=base)
    U.Composer(clip['s1_events'], length, seed=seed, base=base)        # Stage 1 validates its own layer rules (raises on SHIFT+WALK)
    return clip

def side_weight(env, t, rin=0.35, rout=0.4):
    out = {}
    for s, wins in env.items():
        w = 0.0
        for a, b in wins:
            if t < a - rin or t > b + rout: continue
            w = max(w, mj((t - (a - rin)) / rin) if t < a else (1.0 if t <= b else 1 - mj((t - b) / rout)))
        out[{'L': 'Left', 'R': 'Right'}[s]] = w
    return out

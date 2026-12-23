# MC_01 Stage 6 — Joe's default standing idle (owner 2026-12-23: JOE_IDLE_RELAXED_V2 approved as his default in new episodes).
#  * While Joe stands, his arms and hands follow the library idle (a loop) instead of the arm pose left by the walking take.
#  * Gestures, looks, breathing, spine, hips, legs and foot-lock are untouched: the idle only replaces the arm pose that the approved
#    Stage 2 walk layer blends its gestures FROM (loco_q), so every gesture eases out of the idle and back into it as before.
#  * While he walks or turns, the take's own arm swing plays; the idle eases in/out over EASE frames on either side of a step.
#  * An arm that carries a prop (stage6_hands carry) keeps the take's pose: the carry and its grip were solved on it.
#  * Short pauses (< GAP frames) between two steps or two gestures play exactly as without the idle.
#  * Default for numbered episodes from library_idles.json `default.from_episode` on. A scene can name an approved idle, or turn it off
#    with "idle": "off". Held poses (sofa, bed) have their own arms and never use it. EP001 and fixtures keep their stance.
# Frozen files are not edited: the Stage 2 apply_arms call is wrapped for the duration of one body build.
import os, re, json, hashlib, contextlib
W = '/home/claude/work'; LIB = f'{W}/library/motions/idles/library_idles.json'
P = 'mixamorig:'; ARMS = ('Arm', 'ForeArm', 'Hand')
EASE = 15                                               # frames between walking arms and idle arms
MOVE = 0.06                                             # m/s of hips or either ankle that counts as stepping
GAP = 45                                                # a pause between steps or gestures shorter than this is not a rest: the idle stays out of it


class IdleRejected(Exception): pass


def resolve(scene, episode_id, path=LIB):
    """scene + episode id -> plan block, or None (no idle layer). Pure python."""
    want = scene.get('idle')
    if want == 'off': return None
    L = json.load(open(path))
    if want is None:
        m = re.match(r'^EP(\d+)', episode_id)
        if not m or int(m.group(1)) < L['default']['from_episode'] or scene.get('hold_pose'): return None
        want = L['default']['idle']
    elif scene.get('hold_pose'): raise IdleRejected(f'{want}: a held pose has its own arms')
    e = L['idles'].get(want)
    if not e or e.get('status') != 'approved': raise IdleRejected(f'{want}: not an approved idle')
    f = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(path)))), e['file'])
    if not os.path.exists(f) or hashlib.sha256(open(f, 'rb').read()).hexdigest() != e['sha256']: raise IdleRejected(f'{want}: motion file missing or sha256 mismatch')
    M = json.load(open(f))
    if M.get('schema') != 'reoddity_motion/1' or M.get('id') != want or M.get('fps') != 30 or not M.get('loop'): raise IdleRejected(f'{want}: not a looping 30 fps reoddity_motion/1 clip of that id')
    return dict(idle=want, file=f, sha256=e['sha256'], frames=M['frames'])


def cache_tag(spec): return f"_idle-{spec['sha256'][:8]}" if spec else ''


def mj(x): x = min(1.0, max(0.0, x)); return x ** 3 * (10 - 15 * x + 6 * x * x)


def stand_weights(speed, move=MOVE, ease=EASE, gap=GAP):
    """per-frame speed (m/s) -> 0 while stepping, easing to 1 while standing."""
    n = len(speed); mv = [s > move for s in speed]; last = None
    for f in range(n):
        if mv[f]:
            if last is not None and f - last <= gap:
                for g in range(last, f): mv[g] = True
            last = f
    d = [n + ease] * n
    for rng in (range(n), range(n - 1, -1, -1)):
        k = n + ease
        for f in rng: k = 0 if mv[f] else k + 1; d[f] = min(d[f], k)
    return [mj(x / ease) for x in d]


def rest_runs(w, gap=GAP):
    """per-frame gesture weight of one arm -> 1 where the idle may show, 0 in a short dip between two gestures. It only switches while the
    gesture fully owns the arm (weight 1), so the switch itself is never visible."""
    n = len(w); out = [1.0] * n; f = 0
    while f < n:
        if w[f] >= 1: f += 1; continue
        a = f
        while f < n and w[f] < 1: f += 1
        if a > 0 and f < n and sum(x <= 0 for x in w[a:f]) < gap: out[a:f] = [0.0] * (f - a)
    return out


def carry_side(plan):
    """the side whose arm carries a prop in this scene, or None."""
    return (((plan.get('stage6') or {}).get('hands') or {}).get('carry') or {}).get('side')


def fingers(spec):
    """the idle's finger rotations (frame 0; the clip holds them still) for rigs that have fingers."""
    M = json.load(open(spec['file'])); return {b: q for b, q in zip(M['bones'], M['rotation'][0]) if re.search(r'Hand(Thumb|Index|Middle|Ring|Pinky)\d$', b)}


@contextlib.contextmanager
def arm_layer(spec, plan):
    """wrap the Stage 2 apply_arms used by the frozen body compiler: its walking arm pose becomes the idle's while he stands."""
    if not spec: yield None; return
    import bpy
    from mathutils import Quaternion
    import stage4_animation_compiler as C41
    M = json.load(open(spec['file'])); ix = {b: i for i, b in enumerate(M['bones'])}; base = C41.S.apply_arms; st = dict(f=0, w=None)

    def weights(arm):
        sc = bpy.context.scene; loco = bpy.data.actions['Loco_IK']; LM = C41.loco_map(plan); keep = [(b, b.rotation_quaternion.copy(), b.location.copy(), b.scale.copy()) for b in arm.pose.bones]
        f0 = sc.frame_current; act = arm.animation_data.action; pts = []; arm.animation_data.action = loco
        for f in LM: sc.frame_set(f); pts.append([(arm.matrix_world @ arm.pose.bones[P + b].head).copy() for b in ('Hips', 'LeftFoot', 'RightFoot')])
        sc.frame_set(f0); arm.animation_data.action = act
        for b, q, l, s in keep: b.rotation_quaternion, b.location, b.scale = q, l, s
        bpy.context.view_layer.update()
        sp = [max((b - a).length for a, b in zip(pts[max(0, f - 1)], pts[min(len(pts) - 1, f + 1)])) * 30 / max(1, min(len(pts) - 1, f + 1) - max(0, f - 1)) for f in range(len(pts))]
        S = C41.S; clip = S.build_clip(C41.P2, C41.SEEDS['body'], plan['duration'], [(p['preset'], p['t']) for p in plan['body']['placements']], plan['body']['s1'], base='WALK')
        g = [S.side_weight(clip['env'], f / plan['fps']) for f in range(len(pts))]; sw = stand_weights(sp)
        return {sd: [0.0] * len(sw) if sd == carry_side(plan) else [a * b for a, b in zip(sw, rest_runs([x.get(sd, 0.0) for x in g]))] for sd in ('Left', 'Right')}

    def apply_arms(arm, carry_q, axes, arms, weight=None, loco_q=None):
        if st['w'] is None: st['w'] = weights(arm)
        w = {sd: st['w'][sd][st['f']] for sd in st['w']}; fr = M['rotation'][st['f'] % M['frames']]; st['f'] += 1
        q = {k: v.slerp(Quaternion(fr[ix[P + k]]), w['Left' if k.startswith('Left') else 'Right']) for k, v in loco_q.items()}
        return base(arm, carry_q, axes, arms, weight=weight, loco_q=q)
    C41.S.apply_arms = apply_arms
    try: yield st
    finally: C41.S.apply_arms = base

"""Joe's default standing idle (stage6_idle): who gets it, the approval/hash gates, and where the idle may show.
usage: python3 tests/stage6_idle/test_idle.py   (pure python, no Blender)"""
import os, sys, json, tempfile, shutil
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, f'{R}/s6/engine')
import stage6_idle as I
LIB = f'{R}/library/motions/idles/library_idles.json'; D = 'JOE_IDLE_RELAXED_V2'; fails = []
def check(name, ok, info=''): print(('PASS ' if ok else 'FAIL ') + name, info); ok or fails.append(name)
def rej(sc, ep='EP002', path=LIB):
    try: I.resolve(sc, ep, path); return ''
    except I.IdleRejected as e: return str(e)
get = lambda sc, ep: (I.resolve(sc, ep, LIB) or {}).get('idle')
check('default: EP002 and later get the relaxed idle', get({}, 'EP002') == get({}, 'EP010_X') == D)
check('default: EP001 and fixtures keep their stance', get({}, 'EP001') is None and get({}, 'EP_BENCH') is None)
check('scene: "off" turns it off, an id turns it on', get(dict(idle='off'), 'EP002') is None and get(dict(idle=D), 'EP001') == D)
check('held pose: default skipped, explicit idle rejected', get(dict(hold_pose=dict(pose='JOE_LIE_BED')), 'EP002') is None and 'held pose' in rej(dict(idle=D, hold_pose=dict(pose='JOE_LIE_BED'))))
check('unknown idle rejected', 'not an approved idle' in rej(dict(idle='NOPE')))
with tempfile.TemporaryDirectory() as t:
    shutil.copytree(f'{R}/library/motions/idles', f'{t}/motions/idles'); p = f'{t}/motions/idles/library_idles.json'; L = json.load(open(p))
    check('copied library resolves', rej({}, path=p) == '')
    L['idles'][D]['status'] = 'candidate'; json.dump(L, open(p, 'w')); check('candidate idle rejected', 'not an approved idle' in rej({}, path=p))
    L['idles'][D].update(status='approved', sha256='0' * 64); json.dump(L, open(p, 'w')); check('wrong sha256 rejected', 'sha256' in rej({}, path=p))
M = json.load(open(f'{R}/library/{json.load(open(LIB))["idles"][D]["file"]}')); r = M['rotation']
step = lambda a, b: max(abs(x - y) for p, q in zip(a, b) for x, y in zip(p, q))
check('clip: 240 frames, loop step no larger than its largest step', len(r) == 240 and step(r[-1], r[0]) <= max(step(a, b) for a, b in zip(r, r[1:])))
check('clip: finger pose covers both hands', len(I.fingers(dict(file=f'{R}/library/{json.load(open(LIB))["idles"][D]["file"]}'))) == 30)
w = I.stand_weights([0] * 60 + [1] * 60 + [0] * 20 + [1] * 30 + [0] * 60)
check('stand: 1 at rest, 0 while stepping', w[0] == 1 and w[-1] == 1 and max(w[60:120]) == 0)
check('stand: a short pause between steps stays 0', max(w[120:140]) == 0)
check('stand: eases, no jump', max(abs(a - b) for a, b in zip(w, w[1:])) < 0.15)
g = [0] * 60 + [.5] + [1] * 20 + [.5] + [0] * 10 + [.5] + [1] * 20 + [.5] + [0] * 60; q = I.rest_runs(g)
check('gestures: idle before and after, not in a short dip between two', q[0] == q[-1] == 1 and set(q[81:93]) == {0.0})
check('gestures: switches only while the gesture owns the arm', all(g[f] >= 1 or g[f + 1] >= 1 for f in range(len(q) - 1) if q[f] != q[f + 1]))
check('carry: the carrying side is found, none without a carry', I.carry_side(dict(stage6=dict(hands=dict(carry=dict(side='Right'))))) == 'Right' and I.carry_side(dict(stage6={})) is None)
arms = lambda sc: I.resolve(sc, 'EP002', LIB)['arms']
check('arms: relaxed by default, a scene can pick standing', arms({}) == 'relaxed' and arms(dict(idle_arms='standing')) == 'standing')
check('arms: unknown mode rejected', 'idle_arms' in rej(dict(idle_arms='NOPE')))
check('arms: the two modes never share a body cache', I.cache_tag(I.resolve({}, 'EP002', LIB)) != I.cache_tag(I.resolve(dict(idle_arms='standing'), 'EP002', LIB)))
check('lift: the larger of upper arm and forearm, own side only', I.arm_lift({('LeftArm', 'x'): -20, ('LeftForeArm', 'x'): 12, ('RightArm', 'x'): 50, ('LeftHand', 'x'): 70}, 'Left') == 20)
c = I.lift_curve([0] * 80 + [60] * 60 + [0] * 80)
check('lift: 0 for a lowered arm, 1 for a raised one', c[0] == 0 and abs(c[110] - 1) < 1e-3 and max(I.lift_curve([I.FREE] * 50)) == 0)
check('lift: changes smoothly, no jump', max(abs(a - b) for a, b in zip(c, c[1:])) < 0.08)
print(f'{len(fails)} failed' if fails else 'ALL PASS'); sys.exit(bool(fails))

"""Shot engine: plan, waivers, captions, owner length rule, gate and picture faults (no Blender)."""
import json, os, sys, tempfile
R = os.path.abspath(f'{os.path.dirname(__file__)}/../..'); sys.path.insert(0, f'{R}/s6/shot_engine')
import runner as X, captions as CP
bad = []
def check(n, ok, x=''): print('PASS' if ok else 'FAIL', n, '' if ok else x); ok or bad.append(n)
S = lambda *T, **k: dict(shots=[dict(dict(id=str(i), start=a, end=b), **k) for i, (a, b) in enumerate(zip(T, T[1:]))])
check('good plan', X.problems(S(0, 1, 2.5)) == [], X.problems(S(0, 1, 2.5)))
check('gap rejected', any('gap' in p for p in X.problems(dict(shots=[dict(id='a', start=0, end=1), dict(id='b', start=1.2, end=2)]))))
check('short shot rejected', any('0.6' in p for p in X.problems(S(0, 1, 1.4))))
check('same id rejected', any('share' in p for p in X.problems(dict(shots=[dict(id='a', start=0, end=1), dict(id='a', start=1, end=2)]))))
check('waiver needs a reason', any('reason' in p for p in X.problems(S(0, 1, waive=[['wrist', 'Joe', 'ok']]))))
check('waiver with a reason', X.problems(S(0, 1, waive=[['wrist', 'Joe', 'hidden behind the baby blanket']])) == [])
C = [dict(start=0, end=1, words=[['Joe', 0], ['was', .4]]), dict(start=1, end=2, words=[['a', 1], ['ten.', 1.3]])]
check('good captions', CP.problems(C) == [], CP.problems(C)); check('captions out of order', CP.problems([dict(start=0, end=1, words=[['a', .5], ['b', .1]])]) != [])
check('captions overlap', CP.problems([C[0], dict(C[1], start=.8, words=[['a', .8]])]) != []); check('five words rejected', CP.problems([dict(start=0, end=2, words=[[w, i / 5] for i, w in enumerate('abcde')])]) != [])
import numpy as np
im = np.asarray(CP.draw(['Joe', 'was', 'a', 'ten.'], 1, 540, 960)); yel = (im[..., 0] > 240) & (im[..., 2] < 120) & (im[..., 3] > 200); wh = (im[..., :3].min(-1) > 245) & (im[..., 3] > 200)
check('exactly the spoken word is yellow', yel.sum() > 200 and wh.sum() > 400 and np.ptp(np.where(yel.any(0))[0]) < 130, (yel.sum(), wh.sum()))
b = CP.boxes(C)[0][2]; check('caption stays in the bottom safe area', .70 < b[1] < b[3] < .82 and 0 < b[0] < b[2] < 1, b)
from PIL import Image
with tempfile.TemporaryDirectory() as d:
    W = lambda o, p: (os.makedirs(os.path.dirname(f'{d}/{p}'), exist_ok=True), json.dump(o, open(f'{d}/{p}', 'w')))
    check('default window', X.window(d, 'EPX') == (35.0, 65.0)); W(dict(episode_id='EPX', approved_by='user', max_duration_s=108), 'approvals/duration_exception.json'); check('owner exception', X.window(d, 'EPX') == (35.0, 108.0))
    def refused(o, e='EPX'):
        W(o, 'approvals/duration_exception.json')
        try: X.window(d, e); return False
        except SystemExit: return True
    check('exception for another episode refused', refused(dict(episode_id='EPY', approved_by='user', max_duration_s=108))); check('exception not by the owner refused', refused(dict(episode_id='EPX', approved_by='claude', max_duration_s=108))); check('exception over the ceiling refused', refused(dict(episode_id='EPX', approved_by='user', max_duration_s=300)))
    os.remove(f'{d}/approvals/duration_exception.json'); os.makedirs(f'{d}/shots'); os.makedirs(f'{d}/sets'); open(f'{d}/shots/shot_A.py', 'w').write('from sets.room import *\n'); open(f'{d}/sets/room.py', 'w').write('x=1\n'); W(dict(episode='EPX', shots=[dict(id='A', start=0, end=40)]), 'shots.json'); W([], 'captions.json')
    E = X.Ep(d); k = E.key(E.S[0]); r = X.main(['final', d, f'{d}/o.mp4']); check('a final with open items is refused', r == 2 and not os.path.exists(f'{d}/o.mp4'))
    O = X.gate(E, 540, 5); check('gate names what is open', any('frames drawn' in o for o in O) and any('not checked' in o for o in O), O)
    W(dict(key=X.ckey(E, E.S[0]), findings=[dict(level='FAIL', kind='wrist bent too far', who='Joe R', frames=[0, 5], text='145 deg')]), 'qc/check/A.json'); O = X.gate(E, 540, 5); check('an open FAIL blocks', any('145 deg' in o for o in O)); check('unseen close-ups block', any('not looked at' in o for o in O))
    X.main(['reviewed', d, 'A', 'both hands seen, fine']); check('review recorded', not any('not looked at' in o for o in X.gate(E, 540, 5)))
    open(f'{d}/sets/room.py', 'w').write('x=2\n'); E = X.Ep(d); check('a changed set makes the shot stale', E.key(E.S[0]) != k and any('not checked' in o for o in X.gate(E, 540, 5)))
    F = []
    for i, v in enumerate((90, 92, 94, 180, 98, 100, 0, 104)): p = f'{d}/f{i}.png'; Image.new('RGB', (90, 160), (v,) * 3).save(p); F.append(p)
    check('flicker and black frame found', X.picture_faults(F)[0] == (3, 'single-frame flicker') and (6, 'black frame') in X.picture_faults(F), X.picture_faults(F)); check('steady motion is fine', X.picture_faults(F[:3]) == [])
print('FAILED' if bad else 'ALL PASS', bad); sys.exit(bool(bad))

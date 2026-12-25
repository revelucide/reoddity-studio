#!/usr/bin/env python3
"""tools/pacing_report.py: the plan check, the directed-shot check and the cut maths. Pure python (no Blender, no video).
usage: python3 tests/pacing_report/test_pacing_report.py"""
import copy, json, os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import pacing_report as PR
fails = 0
def check(name, ok, info=''):
    global fails; fails += not ok; print(('PASS' if ok else 'FAIL'), name, info)
def rejects(name, fn, arg):
    try: fn(arg); check(name, False, 'accepted')
    except PR.BadInput as e: check(name, True, e)
with open(os.path.join(ROOT, 'STUDIO', 'TEMPLATES', 'beat_map.json'), encoding='utf-8') as f: BASE = json.load(f)
def notes(edit):
    m = copy.deepcopy(BASE); edit(m); return PR.check_map(m)[1]
st, n = PR.check_map(BASE)
check('the template is a clean example', n == [] and st['shots'] == 3 and st['first_question'] == 0.5, (st, n))
def e(m): m['looks'][2].pop('also')
check('5 s with nothing new is noted', any('L03' in x and '5.0 s' in x for x in notes(e)), notes(e))
def e(m): m['looks'][2].pop('also'); m['looks'][2]['hold'] = 'the joke'
check('a hold reason clears it', notes(e) == [], notes(e))
def e(m): m['questions'][0]['opens'] = 3.5
check('a late hook is noted', any(x.startswith('hook') for x in notes(e)), notes(e))
def e(m): m['questions'][0]['answered'] = 4.0
check('a stretch without an open question is noted', any('4.0 to 5.0' in x for x in notes(e)), notes(e))
def e(m): [k.update(kind='close') for k in m['looks']]
check('three equal picture sizes are noted', any('3 "close"' in x for x in notes(e)), notes(e))
def e(m): m['looks'][1].pop('new')
check('a look that shows nothing new is noted', any(x.startswith('L02: nothing new for') for x in notes(e)), notes(e))
def bad(edit):
    m = copy.deepcopy(BASE); edit(m); return m
rejects('a gap between looks is refused', PR.check_map, bad(lambda m: m['looks'][1].update(start=3.5)))
rejects('looks that miss the duration are refused', PR.check_map, bad(lambda m: m.update(duration=12.0)))
rejects('an unknown kind is refused', PR.check_map, bad(lambda m: m['looks'][0].update(kind='zoom')))
rejects('a question answered before it opens is refused', PR.check_map, bad(lambda m: m['questions'][0].update(answered=0.2)))
EP = dict(scenes=[dict(id='SC1', directed=dict(shots=[dict(id='S01', start=0, end=2), dict(id='S02', start=2, end=5)])),
                  dict(id='SC2', directed=dict(shots=[dict(id='S01', start=0, end=5.5)]))])
st, n = PR.check_shots(EP)
check('scenes add up on the reel clock', st['duration'] == 10.5 and st['over_4s'] == 1 and len(n) == 1 and '5.0 to 10.5' in n[0], (st, n))
rejects('a scene without directed shots is refused', PR.check_shots, dict(scenes=EP['scenes'] + [dict(id='SC3')]))
check('cuts become shots', PR.spans_from_cuts([4.0, 1.5, 0.0], 6.0) == [(0.0, 1.5), (1.5, 4.0), (4.0, 6.0)])
print('ALL PASS' if not fails else f'{fails} FAILED'); sys.exit(1 if fails else 0)

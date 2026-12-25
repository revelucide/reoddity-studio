#!/usr/bin/env python3
"""Scenes compile side by side: worker count limits, unchanged scenes are skipped, one failing scene fails the stage but keeps the
finished ones. No Blender (the compile subprocess is replaced). usage: python3 tests/stage6_runner/test_compile_jobs.py"""
import os, sys, json, tempfile, types
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); sys.path.insert(0, os.path.join(R, 's6', 'engine'))
import stage6_episode_runner as RUN
fails = 0
def check(name, ok, info=''):
    global fails; fails += not ok; print(('PASS' if ok else 'FAIL'), name, info)
os.environ['REODDITY_JOBS'] = '3'
check('REODDITY_JOBS is used, never more than the scenes', (RUN.compile_jobs(8), RUN.compile_jobs(2)) == (3, 2))
os.environ['REODDITY_JOBS'] = '0'; check('never below one', RUN.compile_jobs(4) == 1)
del os.environ['REODDITY_JOBS']; n = RUN.compile_jobs(50); check('default stays within half the cores', 1 <= n <= max(1, (os.cpu_count() or 1) // 2), n)
os.environ['REODDITY_JOBS'] = '3'
d = tempfile.mkdtemp(); ids = ['SC1', 'SC2', 'SC3']; calls = []; broken = {'SC2'}
for i in ids: os.makedirs(f'{d}/plan/{i}'); os.makedirs(f'{d}/scenes/{i}'); open(f'{d}/plan/{i}/scene_plan.json', 'w').write(i)
E = types.SimpleNamespace(d=d, ep=dict(scenes=[dict(id=i, environment='office') for i in ids]), p=lambda *a: os.path.join(d, *a))
def bpy(cmd, dd, sid, log):
    calls.append(sid)
    if sid in broken: raise RUN.StageFail(f'{sid} broke')
    b = f'{d}/scenes/{sid}/{sid}.blend'; open(b, 'w').write(sid)
    json.dump(dict(blend=b, frames=1, shots=1, inserts=[], character_fingerprint=dict(unchanged=True)), open(f'{d}/scenes/{sid}/{sid}_compile.json', 'w'))
E.bpy = bpy
try: RUN.s_compile(E); check('a failing scene fails the stage', False)
except RUN.StageFail as x: check('a failing scene fails the stage', 'SC2' in str(x), x)
calls.clear(); broken.clear(); out = RUN.s_compile(E)
check('the retry only compiles the scene that failed', calls == ['SC2'], calls)
check('results come back in episode order', [s['scene'] for s in out['scenes']] == ids)
calls.clear(); RUN.s_compile(E); check('nothing recompiles when nothing changed', calls == [], calls)
print('ALL PASS' if not fails else f'{fails} FAILED'); sys.exit(1 if fails else 0)

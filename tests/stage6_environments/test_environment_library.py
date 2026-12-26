#!/usr/bin/env python3
"""Checks every place in library/environments: files against manifest, lock and registry; marks on free floor; loader behaviour.
usage: python3 tests/stage6_environments/test_environment_library.py   (no Blender needed)"""
import sys, os, json, hashlib
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); L = f'{R}/library/environments'; bad = []
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def check(n, v):
    print('PASS' if v else 'FAIL', n)
    if not v: bad.append(n)
def inside(p, q):
    c = False
    for i in range(len(q)):
        a, b = q[i], q[i - 1]
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]: c = not c
    return c
lock = json.load(open(f'{R}/assets.lock.json'))['committed_files']; reg = json.load(open(f'{R}/s6/engine/stage6_environment_registry.json'))['environments']
sys.path.insert(0, f'{R}/s6/engine'); import stage6_environments as EV; EV.W = R
if not os.path.isdir(f'{R}/releases/ENV_WARM_STUDIO_v1.0'): sys.exit('Warm Studio is not restored here; run tools/restore.sh first (every place uses its look code)')
for pkg in sorted(d for d in os.listdir(L) if os.path.isdir(f'{L}/{d}')):
    D = f'{L}/{pkg}'; mp = f'{D}/{pkg}_manifest.json'; M = json.load(open(mp)); key = M['stage6']['environment']; r = reg.get(key, {})
    have = {os.path.relpath(os.path.join(d, f), D) for d, _, fs in os.walk(D) for f in fs if not f.endswith(('.pyc', '.blend1'))} - {f'{pkg}_manifest.json'}
    check(f'{key}: files match the manifest', have == set(M['files']) and all(sha(f'{D}/{k}') == v['sha256'] for k, v in M['files'].items()))
    check(f'{key}: every file is in assets.lock.json', all(lock.get(f'library/environments/{pkg}/{k}') == v['sha256'] for k, v in M['files'].items()) and lock.get(f'library/environments/{pkg}/{pkg}_manifest.json') == sha(mp))
    check(f'{key}: registered with the right manifest', r.get('manifest_sha256') == sha(mp) and r.get('package') == pkg)
    E = json.load(open(f'{D}/{M["stage6"]["env_json"]}'))
    check(f'{key}: marks on free floor', all(any(inside(v, w) for w in E['walkable']) and not any(inside(v, o['poly']) for o in E['obstacles']) for v in E['marks'].values()))
    st = r.get('approval', {}).get('status')
    try: EV.get(key); loads = EV.verify_package(key)['PASS'] and bool(EV.env_json(key))
    except EV.EnvError as e: loads = False; print('  loader:', e)
    if st == 'approved-locked': check(f'{key}: approved, loads', loads)
    else: check(f'{key}: not approved yet, so the loader refuses it', not loads)
print('ENVIRONMENT LIBRARY', 'PASS' if not bad else f'FAIL {bad}'); sys.exit(bool(bad))

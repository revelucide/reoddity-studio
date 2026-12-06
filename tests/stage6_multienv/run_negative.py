#!/usr/bin/env python3
"""TEST-ONLY negative tests for Stage 6 environment selection. Run inside a test sandbox after overlay_registry.py.
Each case copies EP_MIX, sets scene SC2's environment (episode + script marker) and runs the runner to ASSET_RESOLUTION; the case
passes when the runner refuses with the expected message. Also checks a tampered package file and the interface directly."""
import os, sys, json, shutil, subprocess, re
W = '/home/claude/work'; T = f'{W}/episodes_test'; SRC = f'{W}/tests/stage6_multienv/EP_MIX'
if not os.environ.get('S6_TEST_SANDBOX'): sys.exit('refusing: sandbox only')
sys.path.insert(0, f'{W}/s6/engine'); import stage6_environments as ENVS

def run_case(tag, env, until='ASSET_RESOLUTION', script_env=None):
    d = f'{T}/NEG_{tag}'; shutil.rmtree(d, ignore_errors=True); shutil.copytree(SRC, d)
    e = json.load(open(f'{d}/episode.json')); e['episode_id'] = f'EPNEG_{tag}'.upper()[:40]; e['scenes'][1]['environment'] = env
    json.dump(e, open(f'{d}/episode.json', 'w'), indent=1)
    s = open(f'{d}/inputs/script.txt').read().replace('## SCENE SC2 home_living ', f'## SCENE SC2 {script_env or env} ')
    open(f'{d}/inputs/script.txt', 'w').write(s)
    p = subprocess.run([sys.executable, '-I', '-B', f'{W}/s6/engine/stage6_episode_runner.py', 'run', d, '--until', until], capture_output=True, text=True)
    fail = [l for l in p.stdout.splitlines() + p.stderr.splitlines() if l.startswith('[FAIL]')]
    return p.returncode, (fail[0] if fail else '')

CASES = [  # tag, environment, expected stage, expected message fragment
    ('unregistered', 'home_garage', 'INPUT_VALIDATION', 'not registered'),
    ('badname', 'Home-Living', 'INPUT_VALIDATION', "'Home-Living' does not match"),
    ('quarantined', 'home_quarantined', 'INPUT_VALIDATION', 'not approved-locked'),
    ('pinned_wrong', 'home_pinned_wrong', 'INPUT_VALIDATION', 'pinned SHA-256'),
    ('missing_scene', 'home_missing_scene', 'INPUT_VALIDATION', 'is not a file of package'),
    ('incomplete', 'home_incomplete', 'INPUT_VALIDATION', 'incomplete'),
]
res = {}
for tag, env, stage, frag in CASES:
    rc, line = run_case(tag, env)
    res[tag] = dict(env=env, rc=rc, fail=line, PASS=rc != 0 and line.startswith(f'[FAIL] {stage}') and frag in line)
rc, line = run_case('script_mismatch', 'home_living', script_env='home_kitchen')
res['script_mismatch'] = dict(rc=rc, fail=line, PASS=rc != 0 and 'disagree on environment' in line)
# tampered package file: manifest still pinned, one listed file changed -> refused at ASSET_RESOLUTION, file restored afterwards
tex = f'{W}/releases/ENV_HOMEKIT_TESTFIXTURE/textures/' + sorted(os.listdir(f'{W}/releases/ENV_HOMEKIT_TESTFIXTURE/textures'))[0]
orig = open(tex, 'rb').read()
try:
    open(tex, 'ab').write(b'\0'); rc, line = run_case('tampered', 'home_living')
finally:
    open(tex, 'wb').write(orig)
res['tampered_file'] = dict(rc=rc, fail=line, PASS=rc != 0 and line.startswith('[FAIL] ASSET_RESOLUTION') and 'environment package verification failed' in line)
# interface: env JSON without Stage 5/6 fields is refused
try:
    ENVS._cache.clear() if hasattr(ENVS, '_cache') else None
    j = ENVS.get('home_living')['env_json']; keep = open(j).read(); d = json.loads(keep); d.pop('marks')
    open(j, 'w').write(json.dumps(d)); ok = False
    try: ENVS.env_json('home_living')
    except ENVS.EnvError as x: ok = 'marks' in str(x)
finally:
    open(j, 'w').write(keep)
res['env_json_missing_marks'] = dict(PASS=ok)
res['all_PASS'] = all(v['PASS'] for v in res.values() if isinstance(v, dict))
json.dump(res, open(f'{T}/negative_tests.json', 'w'), indent=1)
for k, v in res.items(): print(k, v if not isinstance(v, dict) else (v['PASS'], v.get('fail', '')[:150]))

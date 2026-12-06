#!/usr/bin/env python3
"""TEST-ONLY: write the sandbox registry overlay (production gym/office entries unchanged + the test fixture rooms + negative-test entries).
Runs only against a test sandbox; refuses to touch the production studio. usage: overlay_registry.py STUDIO_ROOT FIXTURE_MANIFEST_SHA256"""
import json, sys, os, hashlib
ROOT, MSHA = sys.argv[1], sys.argv[2]
if os.path.realpath(ROOT) == '/home/claude/work' and not os.environ.get('S6_TEST_SANDBOX'): sys.exit('refusing: overlay is for test sandboxes only')
p = f'{ROOT}/s6/engine/stage6_environment_registry.json'; R = json.load(open(p))
TEST_APPROVAL = dict(status='approved-locked', approved_by='TEST HARNESS: sandbox fixture, NOT an owner approval', date='test',
                     evidence='tests/stage6_multienv (sandbox only; never committed)')
base = dict(package='ENV_HOMEKIT_TESTFIXTURE', release_dir='releases/ENV_HOMEKIT_TESTFIXTURE', manifest='releases/ENV_HOMEKIT_TESTFIXTURE_manifest.json',
            manifest_sha256=MSHA, style='style/home_kit_style_profile.json', asset_registry='registry/assets.json', texture_dirs=['textures'],
            look_code=dict(release_dir='releases/ENV_WARM_STUDIO_v1.0', manifest='releases/ENV_WARM_STUDIO_v1.0_manifest.json', dir='code'),
            light_prefix='HK_', material_prefix='HK_', approval=TEST_APPROVAL)
for name, room in {'home_living': 'hk_living', 'home_kitchen': 'hk_kitchen', 'home_bedroom': 'hk_bedroom', 'home_office': 'hk_office'}.items():
    R['environments'][name] = dict(base, scene=f'scenes/HK_{room}.blend', collection=f'ENV_{room}', env_json=f'env/ENV_{room}.json', style_key=room)
# negative-test entries
kit = 'candidates/ENV_HOME_KIT_v0.1'
R['environments']['home_quarantined'] = dict(base, package='ENV_HOME_KIT_v0.1', release_dir=kit, manifest=f'{kit}/HOME_KIT_MANIFEST.json',
    manifest_sha256=hashlib.sha256(open(f'{ROOT}/{kit}/HOME_KIT_MANIFEST.json', 'rb').read()).hexdigest(), scene='HOME_KIT_v0.1.blend', collection='ENV_hk_living',
    env_json='env/ENV_hk_living.json', style_key='hk_living', approval=dict(status='quarantined-candidate', approved_by='', evidence=''))
R['environments']['home_pinned_wrong'] = dict(R['environments']['home_living'], manifest_sha256='0' * 64)
R['environments']['home_missing_scene'] = dict(R['environments']['home_living'], scene='scenes/HK_does_not_exist.blend')
R['environments']['home_incomplete'] = {k: v for k, v in R['environments']['home_living'].items() if k != 'collection'}
json.dump(R, open(p, 'w'), indent=1); print(sorted(R['environments']))

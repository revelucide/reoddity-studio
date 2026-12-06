#!/usr/bin/env python3
"""TEST-ONLY: build ENV_HOMEKIT_TESTFIXTURE from the quarantined Home Kit candidate, inside a test sandbox.

The real Home Kit is a quarantined candidate and Stage 6 refuses it. To exercise multi-environment loading without bypassing the release
gate, the test sandbox gets a separate fixture package plus a sandbox-only registry overlay whose approval is explicitly a TEST HARNESS
record, not an owner approval. Nothing here is committed as an approved package; the production registry lists only gym and office.

Package layout (same shape as an environment release):
  scenes/HK_<room>.blend       one room per file (Stage 6 look_signature reads every light in a file)
  env/ENV_<room>.json          the kit room JSON + Stage 5/6 fields (name, marks)
  registry/assets.json         kit asset registry (type, params)
  style/home_kit_style_profile.json, textures/*
  ENV_HOMEKIT_TESTFIXTURE_manifest.json   per-file SHA-256
usage (Blender python, inside the sandbox): python3 -I -B build_fixture_package.py KIT_DIR STUDIO_ROOT
"""
import os, sys, json, shutil, hashlib, re
import bpy
KIT, ROOT = sys.argv[1], sys.argv[2]
PKG = 'ENV_HOMEKIT_TESTFIXTURE'; OUT = f'{ROOT}/releases/{PKG}'
ROOMS = {'home_living': 'hk_living', 'home_kitchen': 'hk_kitchen', 'home_bedroom': 'hk_bedroom', 'home_office': 'hk_office'}
MARKS = {'hk_living': {'hl_start': [-1.2, -0.75], 'hl_stop': [0.75, -0.65]}, 'hk_kitchen': {'hk_start': [-1.9, 0.6], 'hk_stop': [-0.3, 0.75]},
         'hk_bedroom': {'hb_start': [-1.0, -1.3], 'hb_stop': [0.2, -0.95]}, 'hk_office': {'ho_start': [-1.2, -0.9], 'ho_stop': [0.6, -0.6]}}
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
km = json.load(open(f'{KIT}/HOME_KIT_MANIFEST.json'))['files']                     # the source kit must be intact
bad = [f for f, v in km.items() if sha(f'{KIT}/{f}') != v['sha256']]
if bad: sys.exit(f'kit differs from its manifest: {bad[:5]}')
shutil.rmtree(OUT, ignore_errors=True)
for d in ('scenes', 'env', 'registry', 'style', 'textures'): os.makedirs(f'{OUT}/{d}')
for f in os.listdir(f'{KIT}/textures'): shutil.copy2(f'{KIT}/textures/{f}', f'{OUT}/textures/{f}')
shutil.copy2(f'{KIT}/style/home_kit_style_profile.json', f'{OUT}/style/home_kit_style_profile.json')
reg = json.load(open(f'{KIT}/registry/HOME_KIT_registry.json'))
json.dump(dict(schema='env_package_assets/1', package=PKG, source='ENV_HOME_KIT_v0.1 (quarantined candidate)',
               assets={k: dict(type=v['type'], params=v['params'], collision=v['collision'], anchors=v['anchors']) for k, v in reg['assets'].items()}), open(f'{OUT}/registry/assets.json', 'w'), indent=1)
for name, room in ROOMS.items():
    e = json.load(open(f'{KIT}/env/ENV_{room}.json')); e['name'] = room; e['marks'] = MARKS[room]
    json.dump(e, open(f'{OUT}/env/ENV_{room}.json', 'w'), indent=1)
    bpy.ops.wm.open_mainfile(filepath=f'{KIT}/HOME_KIT_v0.1.blend')
    keep = bpy.data.scenes[room]
    for s in [s for s in bpy.data.scenes if s != keep]: bpy.data.scenes.remove(s)
    bpy.data.orphans_purge(do_recursive=True)
    for col in (bpy.data.objects, bpy.data.lights, bpy.data.worlds, bpy.data.node_groups):   # names from the multi-scene master carry .00N suffixes
        for idb in col:
            if (col is not bpy.data.objects or idb.type == 'LIGHT') and re.search(r'\.\d{3}$', idb.name) and idb.name.startswith('HK_'): idb.name = idb.name[:-4]
    for im in bpy.data.images:
        if im.filepath: im.filepath = f'//../textures/{os.path.basename(im.filepath)}'
    bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/scenes/HK_{room}.blend', relative_remap=False)
files = {}
for r, ds, fs in os.walk(OUT):
    for f in fs:
        if f.endswith('.blend1'): os.remove(os.path.join(r, f)); continue
        p = os.path.join(r, f); files[os.path.relpath(p, OUT)] = dict(sha256=sha(p), bytes=os.path.getsize(p))
man = dict(release_id=PKG, version='0.0.0-test', status='TEST FIXTURE: sandbox only; NOT approved, NOT released', source='ENV_HOME_KIT_v0.1 (quarantined)',
           files=dict(sorted(files.items())))
mp = f'{ROOT}/releases/{PKG}_manifest.json'; json.dump(man, open(mp, 'w'), indent=1)
print(json.dumps(dict(package=PKG, files=len(files), manifest_sha256=sha(mp))))

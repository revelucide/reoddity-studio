#!/usr/bin/env python3
"""Build the reoddity-studio repository tree + immutable asset bundles from the production workspace (READ-ONLY on the source).

Layout rule: the repo mirrors the production root (/home/claude/work), so the approved engines' hardcoded paths need no change.
Small text files (code, configs, manifests, docs) are committed to git. Binaries go into versioned bundles, one per approval
unit, published as GitHub Release assets and locked by SHA-256 in assets.lock.json.

usage: python3 tools/build_kit.py SOURCE_ROOT REPO_DIR BUNDLE_OUT_DIR
"""
import os, sys, json, hashlib, tarfile, shutil, io
SRC, REPO, OUT = (os.path.abspath(a) for a in sys.argv[1:4])
TEXT = ('.py', '.json', '.md', '.txt', '.sha256', '.ass', '.csv', '.yaml', '.yml', '.sh', '.toml', '.cfg', '.ini', '.lex')
TEXT_MAX = 5_000_000
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
FROZEN = {'mc01_v3_master': 'MC01_v3', 'approved': '.', 'stage1_approved': 'stage1_approved', 'accepted_loco': '.', 'stage3a_candidate': 's3',
          'stage3b_candidate': 's3b', 'stage4_approved': 's4', 'stage4_1_approved': 's41', 'stage5_approved': 's5'}
def walk(rel):
    p = os.path.join(SRC, rel)
    if os.path.isfile(p): return [rel]
    return sorted(os.path.relpath(os.path.join(r, f), SRC) for r, ds, fs in os.walk(p) for f in fs
                  if '__pycache__' not in r and not f.endswith(('.blend1', '.pyc')) and '/_seq' not in r)
files = set()
for n, b in FROZEN.items():                                     # everything any frozen manifest lists (the engines' first gate verifies all)
    files.add(f'frozen/{n}.sha256')
    for l in open(f'{SRC}/frozen/{n}.sha256'): files.add(os.path.normpath(os.path.join(b, l.split(None, 1)[1].strip().lstrip('*'))))
for rel in ['MC01_v3', 'ub/pkg', 's2/pkg', 's3b/pkg', 's3b/cand/MC01_v3_FACE_CANDIDATE_s3b.blend', 's2/stage2_presets.json', 's3b/stage3b_expressions.json',
            'pkg_v3/scripts', 'pkg_v3/MC01_v3_validation_report.md', 'pkg_v3/MC01_v3_asset_hash_comparison.md', 'pkg_v3/comparisons', 'pkg_v3/MC01_v3_locomotion_regression.mp4',
            'v3/final', 's6/engine', 's6/STAGE6_QA_REPORT.md', 's6/STAGE6_LIMITATIONS.md', 's6/STAGE6_RECOVERY_TEST_REPORT.md', 's6/STAGE6_MASTER_HASH_CHECK.json',
            's6/STAGE6_PRODUCTION_MANIFEST.json', 's6/STUDIO_MASTER_INSTRUCTIONS.md', 's6/proposals', 'STUDIO',
            'IK_TEST_REPORT.md', 'LOCO_TEST_REPORT.md',
            'releases/ENV_WARM_STUDIO_v1.0_manifest.json', 'releases/ENV_WARM_STUDIO_v1.0_QA_REPORT.md',
            's51/out/MC01_STAGE5_1_GymDay_Refined.mp4', 's51/out/MC01_STAGE5_1_Final_ContactSheet.png', 's51/out/MC01_STAGE5_1_Office_Refined.png']:
    files.update(walk(rel))
for d in ('s2', 's3b', 'ub', 's4', 's41', 's5', '.'):          # engine import closure: top-level code + configs of each library/engine dir
    files.update(os.path.normpath(os.path.join(d, f)) for f in os.listdir(os.path.join(SRC, d)) if f.endswith(('.py', '.json')) and os.path.isfile(os.path.join(SRC, d, f)))
missing = sorted(f for f in files if not os.path.isfile(os.path.join(SRC, f)))
if missing: sys.exit(f'missing source files: {missing[:10]}')
def bundle_of(rel):
    top = rel.split('/')[0]
    if rel.startswith(('MC01_v3/', 'out3/', 'v3/', 's3/pkg/candidate', 's3b/pkg/candidate', 's3b/cand/')) or rel.startswith('pkg_v3/MC01_v3_candidate'): return 'MC01_v3-T2'
    if top in ('stage1_approved', 'ub', 's2', 's3b'): return 'ANIM_LIBS_v1'
    if top in ('s4', 's41', 's5'): return 'ENGINES_FROZEN_v1'
    return 'REFERENCE_MEDIA_v1'
committed, bundled = [], {}
for f in sorted(files):
    p = os.path.join(SRC, f)
    if f.endswith(TEXT) and os.path.getsize(p) <= TEXT_MAX: committed.append(f)
    else: bundled.setdefault(bundle_of(f), []).append(f)
for f in committed:
    d = os.path.join(REPO, f); os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(os.path.join(SRC, f), d)
os.makedirs(OUT, exist_ok=True); lock = dict(schema='reoddity_assets_lock/1', restore_root='/home/claude/work', bundles={})
def det_tar(name, rels):                                         # deterministic tar.gz: sorted, fixed mtime/uid, so the hash is reproducible
    path = f'{OUT}/{name}.tar.gz'
    import gzip
    with open(path, 'wb') as raw, gzip.GzipFile(fileobj=raw, mode='wb', mtime=0, compresslevel=6) as gz, tarfile.open(fileobj=gz, mode='w', format=tarfile.PAX_FORMAT) as t:
        for r in sorted(rels):
            ti = t.gettarinfo(os.path.join(SRC, r), arcname=r); ti.mtime = 0; ti.uid = ti.gid = 0; ti.uname = ti.gname = ''; ti.mode = 0o444
            with open(os.path.join(SRC, r), 'rb') as fh: t.addfile(ti, fh)
    return path
for name, rels in sorted(bundled.items()):
    p = det_tar(name, rels)
    lock['bundles'][name] = dict(file=os.path.basename(p), sha256=sha(p), bytes=os.path.getsize(p), files={r: sha(os.path.join(SRC, r)) for r in sorted(rels)})
z = f'{SRC}/releases/ENV_WARM_STUDIO_v1.0.zip'; shutil.copy2(z, f'{OUT}/ENV_WARM_STUDIO_v1.0.zip')   # the locked release archive itself, byte-identical
lock['bundles']['ENV_WARM_STUDIO_v1.0'] = dict(file='ENV_WARM_STUDIO_v1.0.zip', sha256=sha(z), bytes=os.path.getsize(z), extract_to='releases',
                                                verify_with='releases/ENV_WARM_STUDIO_v1.0_manifest.json')
PROTECTED_PREFIX = ('frozen/', 'MC01_v3/', 'stage1_approved/', 'ub/pkg/', 's2/', 's3/', 's3b/', 's4/', 's41/', 's5/', 'pkg_v3/', 'v3/', 'out3/', 'releases/')
PROTECTED_ROOT = {os.path.normpath(l.split(None, 1)[1].strip().lstrip('*')) for n in ('accepted_loco', 'approved') for l in open(f'{SRC}/frozen/{n}.sha256')}
lock['committed_files'] = {f: sha(os.path.join(SRC, f)) for f in committed if f.startswith(PROTECTED_PREFIX) or f in PROTECTED_ROOT}   # protected only
lock['development_paths'] = ['s6/', 'STUDIO/', 'tools/', '.claude/', '.github/', 'README.md', 'CLAUDE.md']   # change via reviewed PRs
json.dump(lock, open(f'{REPO}/assets.lock.json', 'w'), indent=1)
print(json.dumps(dict(committed=len(committed), committed_mb=round(sum(os.path.getsize(os.path.join(SRC, f)) for f in committed) / 1e6, 1),
                      bundles={k: dict(files=len(v.get('files', {})) or 'zip', mb=round(v['bytes'] / 1e6, 1)) for k, v in lock['bundles'].items()}), indent=1))

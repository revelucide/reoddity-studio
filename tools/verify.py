#!/usr/bin/env python3
"""Verify the studio: every frozen manifest, the locked environment releases (Warm Studio, Home Kit), the asset lock and the committed files.
Exit code 0 = all protected assets intact. Used by CI, by restore, and before any production work."""
import os, sys, json, hashlib, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
FROZEN = {'mc01_v3_master': 'MC01_v3', 'approved': '.', 'stage1_approved': 'stage1_approved', 'accepted_loco': '.', 'stage3a_candidate': 's3',
          'stage3b_candidate': 's3b', 'stage4_approved': 's4', 'stage4_1_approved': 's41', 'stage5_approved': 's5'}
def main(committed_only=False):
    out, ok = {}, True
    lock = json.load(open(f'{ROOT}/assets.lock.json'))
    bad = [f for f, h in lock['committed_files'].items() if not os.path.exists(f'{ROOT}/{f}') or sha(f'{ROOT}/{f}') != h]
    out['committed_files'] = 'OK' if not bad else f'FAIL {bad[:5]}'; ok &= not bad
    if not committed_only:
        for n, b in FROZEN.items():
            r = subprocess.run(['sha256sum', '-c', '--quiet', f'{ROOT}/frozen/{n}.sha256'], cwd=os.path.join(ROOT, b), capture_output=True, text=True)
            out[n] = 'OK' if r.returncode == 0 else 'FAIL ' + (r.stdout + r.stderr)[-200:]; ok &= r.returncode == 0
        m = json.load(open(f'{ROOT}/releases/ENV_WARM_STUDIO_v1.0_manifest.json'))
        bad = [k for k, v in m['files'].items() if not os.path.exists(f'{ROOT}/releases/ENV_WARM_STUDIO_v1.0/{k}') or sha(f'{ROOT}/releases/ENV_WARM_STUDIO_v1.0/{k}') != v['sha256']]
        out['ENV_WARM_STUDIO_v1.0'] = f'OK ({len(m["files"])} files)' if not bad else f'FAIL {len(bad)} files'; ok &= not bad
        for name, b in lock['bundles'].items():
            if 'verify_with' in b and name != 'ENV_WARM_STUDIO_v1.0':          # other zip-released packages: every file against the committed manifest
                m = json.load(open(f'{ROOT}/{b["verify_with"]}')); rel = f'{ROOT}/{b["extract_to"]}/{m["release_id"]}'
                bad = [k for k, v in m['files'].items() if not os.path.exists(f'{rel}/{k}') or sha(f'{rel}/{k}') != v['sha256']]
                out[name] = f'OK ({len(m["files"])} files)' if not bad else f'FAIL {len(bad)} files'; ok &= not bad
            if 'files' in b:
                bad = [r for r, h in b['files'].items() if not os.path.exists(f'{ROOT}/{r}') or sha(f'{ROOT}/{r}') != h]
                out[name] = 'OK' if not bad else f'FAIL {bad[:3]}'; ok &= not bad
    for k, v in out.items(): print(f'{k:24s} {v}')
    print('VERIFY', 'PASS' if ok else 'FAIL'); return ok
if __name__ == '__main__': sys.exit(0 if main('--committed-only' in sys.argv) else 1)

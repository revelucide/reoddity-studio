#!/usr/bin/env python3
"""Download (or take from a local folder), verify and extract the immutable asset bundles listed in assets.lock.json.

Every bundle is checked against its SHA-256 BEFORE extraction and every extracted file against its per-file hash AFTER.
A mismatch stops the restore: nothing is "fixed" or regenerated.

usage: python3 tools/fetch_assets.py [--from-dir DIR] [--repo OWNER/NAME]
  default source: GitHub Releases of the repo (one release per bundle, tag = bundle name), via the gh CLI.
"""
import os, sys, json, hashlib, tarfile, zipfile, subprocess, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCK = json.load(open(f'{ROOT}/assets.lock.json'))
args = sys.argv[1:]
SRC_DIR = args[args.index('--from-dir') + 1] if '--from-dir' in args else None
REPO = args[args.index('--repo') + 1] if '--repo' in args else os.environ.get('REODDITY_REPO', 'revelucide/reoddity-studio')
CACHE = os.path.join(ROOT, '.asset_cache'); os.makedirs(CACHE, exist_ok=True)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def obtain(name, b):
    dst = f"{CACHE}/{b['file']}"
    if os.path.exists(dst) and sha(dst) == b['sha256']: return dst
    if SRC_DIR:
        shutil.copyfile(os.path.join(SRC_DIR, b['file']), dst)
    else:
        # REST only (works in Claude sessions and CI): release by tag -> asset id -> binary download
        r = subprocess.run(['gh', 'api', f'repos/{REPO}/releases/tags/{name}', '--jq', f'.assets[] | select(.name=="{b["file"]}") | .id'], capture_output=True, text=True)
        aid = r.stdout.strip()
        if r.returncode or not aid: sys.exit(f'release asset not found for {name}: {r.stderr.strip()[:300]}')
        with open(dst, 'wb') as fh:
            r = subprocess.run(['gh', 'api', '-H', 'Accept: application/octet-stream', f'repos/{REPO}/releases/assets/{aid}'], stdout=fh, stderr=subprocess.PIPE, text=False)
        if r.returncode: sys.exit(f'download failed for {name}: {r.stderr.decode()[:300]}')
    got = sha(dst)
    if got != b['sha256']: os.remove(dst); sys.exit(f'{name}: bundle hash mismatch (expected {b["sha256"][:16]}, got {got[:16]}). Restore stopped.')
    return dst
def main():
    report = {}
    for name, b in LOCK['bundles'].items():
        p = obtain(name, b)
        if p.endswith('.zip'):
            dest = os.path.join(ROOT, b['extract_to'])
            with zipfile.ZipFile(p) as z: z.extractall(dest)
            m = json.load(open(os.path.join(ROOT, b['verify_with'])))
            rel = os.path.join(dest, m['release_id'])
            bad = [k for k, v in m['files'].items() if sha(os.path.join(rel, k)) != v['sha256']]
            report[name] = dict(files=len(m['files']), mismatched=len(bad))
        else:
            with tarfile.open(p) as t: t.extractall(ROOT, filter='data')
            bad = [r for r, h in b['files'].items() if sha(os.path.join(ROOT, r)) != h]
            report[name] = dict(files=len(b['files']), mismatched=len(bad))
        if bad: sys.exit(f'{name}: {len(bad)} extracted files fail verification, e.g. {bad[:3]}. Restore stopped.')
        print(f'[ok] {name}: {report[name]["files"]} files verified', flush=True)
    bad = [f for f, h in LOCK['committed_files'].items() if not os.path.exists(os.path.join(ROOT, f)) or sha(os.path.join(ROOT, f)) != h]
    if bad: sys.exit(f'committed files differ from the lock: {bad[:5]}')
    print(f'[ok] committed files: {len(LOCK["committed_files"])} verified'); return report
if __name__ == '__main__': main()

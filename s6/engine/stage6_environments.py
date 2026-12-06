# MC_01 Stage 6 — environment interface.
# Environments are resolved by name through stage6_environment_registry.json instead of hardcoded paths. An environment is loadable only if
#   * it is registered, and its registry record says approval.status == "approved-locked" (set by the owner through a reviewed PR),
#   * its package manifest exists and its SHA-256 equals the pinned value in the registry,
#   * every file the package manifest lists hash-verifies (full check at ASSET_RESOLUTION and TECHNICAL_QC),
#   * the scene, environment JSON, style profile, asset registry and look code it names are files listed in a verified manifest.
# Nothing here writes to a package. Unregistered, unapproved, tampered or incomplete packages fail with EnvError.
import os, json, re, hashlib
W = '/home/claude/work'; ENGINE = os.path.dirname(os.path.abspath(__file__))
REGISTRY = f'{ENGINE}/stage6_environment_registry.json'
NAME_RE = re.compile(r'^[a-z][a-z0-9_]{1,40}$')
REQUIRED = ('package', 'release_dir', 'manifest', 'manifest_sha256', 'scene', 'collection', 'env_json', 'style', 'style_key', 'asset_registry',
            'texture_dirs', 'look_code', 'light_prefix', 'material_prefix', 'approval')
ENV_JSON_KEYS = ('room', 'walkable', 'camera_space', 'obstacles', 'props', 'marks')
class EnvError(Exception): pass
def _sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
_REG = None; _CACHE = {}
def registry():
    global _REG
    if _REG is None: _REG = json.load(open(REGISTRY))
    return _REG
def names(): return sorted(registry()['environments'])
def _abs(p): return p if p.startswith('/') else f'{W}/{p}'
def get(name):
    """the resolved, approval-checked record for an environment name (raises EnvError)."""
    if name in _CACHE: return _CACHE[name]
    if not isinstance(name, str) or not NAME_RE.match(name): raise EnvError(f'invalid environment name {name!r}')
    envs = registry()['environments']
    if name not in envs: raise EnvError(f'environment {name!r} is not registered (registered: {", ".join(sorted(envs))})')
    r = envs[name]; miss = [k for k in REQUIRED if k not in r]
    if miss: raise EnvError(f'{name}: registry record incomplete, missing {miss}')
    ap = r['approval']
    if ap.get('status') != 'approved-locked' or not ap.get('approved_by') or not ap.get('evidence'):
        raise EnvError(f'{name}: package {r["package"]} is not approved-locked (status={ap.get("status")!r}); only approved, released packages can be loaded')
    rd = _abs(r['release_dir']); man = _abs(r['manifest'])
    if not os.path.exists(man): raise EnvError(f'{name}: package manifest missing: {r["manifest"]}')
    if _sha(man) != r['manifest_sha256']: raise EnvError(f'{name}: package manifest does not match the pinned SHA-256 in the registry')
    M = json.load(open(man)); listed = M.get('files', {})
    rec = dict(r, name=name, release_dir=rd, manifest=man, files=listed)
    for k in ('scene', 'env_json', 'style', 'asset_registry'):
        rel = r[k]
        if rel not in listed: raise EnvError(f'{name}: {k} {rel!r} is not a file of package {r["package"]}')
        rec[k] = f'{rd}/{rel}'
        if not os.path.exists(rec[k]): raise EnvError(f'{name}: {k} file missing: {rel}')
    rec['texture_dirs'] = [f'{rd}/{d}' for d in r['texture_dirs']]
    lc = r['look_code']; lrd = _abs(lc['release_dir']); lman = _abs(lc['manifest']); LM = json.load(open(lman))['files'] if os.path.exists(lman) else {}
    for f in ('stage5_1_lighting_profiles.py', 'stage5_1_material_library.py'):
        rel = f'{lc["dir"]}/{f}'
        if rel not in LM: raise EnvError(f'{name}: look code {rel} is not a file of its package')
        if _sha(f'{lrd}/{rel}') != LM[rel]['sha256']: raise EnvError(f'{name}: look code {rel} does not match its package manifest')
    rec['look_code_dir'] = f'{lrd}/{lc["dir"]}'
    _CACHE[name] = rec; return rec
def verify_package(name, full=True):
    """hash-verify every file the package manifest lists (the same check DM.verify_env_release does for Warm Studio)."""
    rec = get(name); bad = []
    if full: bad = [k for k, v in rec['files'].items() if not os.path.exists(f'{rec["release_dir"]}/{k}') or _sha(f'{rec["release_dir"]}/{k}') != v['sha256']]
    return dict(package=rec['package'], files=len(rec['files']), mismatched=bad, PASS=not bad)
def env_json(name):
    rec = get(name); e = json.load(open(rec['env_json'])); miss = [k for k in ENV_JSON_KEYS if k not in e]
    if miss: raise EnvError(f'{name}: environment JSON lacks {miss}')
    return e
def style(name): return json.load(open(get(name)['style']))
def assets(name):
    key = ('assets', name)
    if key not in _CACHE: _CACHE[key] = json.load(open(get(name)['asset_registry']))['assets']
    return _CACHE[key]
def asset(name, asset_id):
    a = assets(name)
    if asset_id not in a: raise EnvError(f'{name}: asset {asset_id!r} is not in the package asset registry')
    return a[asset_id]

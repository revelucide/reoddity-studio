# MC_01 Stage 6 — dependency manager: approved-release verification, file hashing (cached), stage input keys.
# Read-only on every approved file. Episode outputs live only under episodes/<EPID>/.
import os, json, hashlib, subprocess
W = '/home/claude/work'; S6 = f'{W}/s6'; ENGINE = f'{S6}/engine'
ENV_RELEASE = f'{W}/releases/ENV_WARM_STUDIO_v1.0'; ENV_MANIFEST = f'{ENV_RELEASE}/ENV_WARM_STUDIO_v1.0_manifest.json'
FROZEN = [('mc01_v3_master', 'MC01_v3'), ('stage1_approved', 'stage1_approved'), ('accepted_loco', '.'), ('stage3b_candidate', 's3b'),
          ('stage4_approved', 's4'), ('stage4_1_approved', 's41'), ('stage5_approved', 's5')]
APPROVED_CODE = dict(                                                       # approved engines Stage 6 imports (never edits)
    narration=f'{W}/s41/stage4_narration_timing.py', analyzer=f'{W}/s41/stage4_story_analyzer.py', planner=f'{W}/s41/stage4_performance_planner.py',
    compiler41=f'{W}/s41/stage4_animation_compiler.py', camera41=f'{W}/s41/stage4_camera_system.py', rules41=f'{W}/s41/stage4_planner_rules.json',
    registry41=f'{W}/s41/stage4_asset_registry.json', lexicon5=f'{W}/s5/stage5_lexicon.json', blocking5=f'{W}/s5/stage5_spatial_blocking.py',
    path5=f'{W}/s5/stage5_path_generator.py', compiler5=f'{W}/s5/stage5_scene_compiler.py', camera5=f'{W}/s5/stage5_camera_integration.py',
    style=f'{ENV_RELEASE}/style/environment_style_profile.json', lighting51=f'{ENV_RELEASE}/code/stage5_1_lighting_profiles.py',
    materials51=f'{ENV_RELEASE}/code/stage5_1_material_library.py')
_cache = {}
def sha(path):
    st = os.stat(path); k = (path, st.st_mtime_ns, st.st_size)
    if k not in _cache: _cache[k] = hashlib.sha256(open(path, 'rb').read()).hexdigest()
    return _cache[k]
def sha_obj(o): return hashlib.sha256(json.dumps(o, sort_keys=True, default=str).encode()).hexdigest()
def key(*parts, files=()):
    """stage input key: structured inputs + content hashes of the files they depend on."""
    return sha_obj(dict(parts=parts, files={f: sha(f) for f in sorted(files) if os.path.exists(f)}, missing=sorted(f for f in files if not os.path.exists(f))))
def verify_frozen():
    out = {}
    for n, b in FROZEN:
        r = subprocess.run(['sha256sum', '-c', '--quiet', f'{W}/frozen/{n}.sha256'], cwd=f'{W}/{b}', capture_output=True, text=True)
        out[n] = 'OK' if r.returncode == 0 else 'FAIL: ' + (r.stdout + r.stderr)[-300:]
    return out
def verify_env_release(full=True):
    m = json.load(open(ENV_MANIFEST)); bad = []
    if full: bad = [k for k, v in m['files'].items() if sha(f'{ENV_RELEASE}/{k}') != v['sha256']]
    return dict(release=m['release_id'], files=len(m['files']), mismatched=bad, status=m['status'], qc=m['qc']['result'], PASS=not bad)
def verify_all():
    fr = verify_frozen(); env = verify_env_release(); code = {k: dict(path=v, sha256=sha(v)) for k, v in APPROVED_CODE.items()}
    return dict(frozen=fr, env_release=env, approved_code=code, PASS=all(v == 'OK' for v in fr.values()) and env['PASS'])
def release_path(rel): return f'{ENV_RELEASE}/{rel}'
if __name__ == '__main__':
    r = verify_all(); print(json.dumps({k: v for k, v in r.items() if k != 'approved_code'}, indent=1))

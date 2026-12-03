# Determinism check of the clip specification (pure Python): run under several PYTHONHASHSEED values, hashes must match.
import sys, types, json, hashlib
sys.path.insert(0, '/home/claude/work/s2'); sys.path.insert(0, '/home/claude/work/stage1_approved')
mu = types.ModuleType('mathutils'); mu.Matrix = mu.Vector = mu.Quaternion = object; sys.modules['mathutils'] = mu; sys.modules['bpy'] = types.ModuleType('bpy')
import s2_lib as S
P = json.load(open('/home/claude/work/s2/stage2_presets.json')); SD = json.load(open('/home/claude/work/s2/stage2_seeds.json'))['seeds']
h = hashlib.sha256()
for n in P['presets']:
    c = S.build_clip(P, SD[n], S.resolve(P, n)['length'], [(n, 0.0)], isolated=True); pf = S.Performer(c)
    for i in range(int(round(c['length'] * 30)) + 1):
        fr = pf.frame(i); h.update(json.dumps({'a': sorted((f'{k}', round(v, 9)) for k, v in fr['arms'].items()), 'r': sorted((f'{k}', round(v, 9)) for k, v in fr['rot'].items()), 'h': fr['hips']}, sort_keys=True).encode())
    h.update(json.dumps(list(c['arms']), sort_keys=False).encode())          # channel ORDER is part of the hash
print(h.hexdigest())

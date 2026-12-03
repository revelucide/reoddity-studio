# Blender-independent GLB round-trip check: Khronos validator summary + morph weights / bone rotations sampled from the GLB binary
# compared with the compiled blend. usage: stage4_glb_check.py OUT.glb REF_samples.json VALIDATOR_LOG OUT.json
import json, struct, sys, numpy as np
GLB, REF, VLOG, OUT = sys.argv[1:5]
b = open(GLB, 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + jl]); BIN = b[20 + jl + 8:]
NT = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}
def acc(i):
    a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; n = NT[a['type']]
    x = np.frombuffer(BIN, np.float32, a['count'] * n, v.get('byteOffset', 0) + a.get('byteOffset', 0)); return x.reshape(a['count'], n) if n > 1 else x
ref = json.load(open(REF)); err_m = err_q = 0.0; checked = 0; qchk = []
for an in J['animations']:
    for ch in an['channels']:
        nd = J['nodes'][ch['target']['node']]; s = an['samplers'][ch['sampler']]; t = acc(s['input']); v = acc(s['output'])
        if ch['target']['path'] == 'weights' and 'mesh' in nd:
            names = J['meshes'][nd['mesh']].get('extras', {}).get('targetNames'); k = len(names); v = v.reshape(-1, k)
            for f, r in ref.items():
                i = int(np.argmin(abs(t - int(f) / 30))); m = r['morph'].get(nd['name'])
                if m: err_m = max(err_m, max(abs(v[i][j] - m[n]) for j, n in enumerate(names))); checked += 1
        if ch['target']['path'] == 'rotation' and nd['name'] in ('mixamorig:Head',):
            # glTF stores rest*pose; compare pose deltas relative to frame 0 so the rest orientation cancels
            def qm(a, b): w1, x1, y1, z1 = a; w2, x2, y2, z2 = b; return np.array([w1*w2-x1*x2-y1*y2-z1*z2, w1*x2+x1*w2+y1*z2-z1*y2, w1*y2-x1*z2+y1*w2+z1*x2, w1*z2+x1*y2-y1*x2+z1*w2])
            inv = lambda q: np.array([q[0], -q[1], -q[2], -q[3]])
            g = lambda f: (lambda q: np.array([q[3], q[0], q[1], q[2]]))(v[int(np.argmin(abs(t - int(f) / 30)))])
            for f, r in ref.items():
                dg = qm(inv(g('0')), g(f)); db = qm(inv(np.array(ref['0']['head_q'])), np.array(r['head_q']))
                err_q = max(err_q, min(np.abs(dg - db).max(), np.abs(dg + db).max())); qchk.append(round(float(np.abs(db).max()), 3))
log = open(VLOG).read().splitlines()[0]
R = dict(validator=log, animations=len(J['animations']), duration_s=round(max(float(acc(s['input']).max()) for a in J['animations'] for s in a['samplers']), 3),
         morph_samples_checked=checked, morph_max_abs_error=round(float(err_m), 5), head_rotation_max_abs_error=round(float(err_q), 5), head_samples_checked=len(qchk),
         cameras=len(J.get('cameras', [])), morph_targets={J['nodes'][i]['name']: len(J['meshes'][n['mesh']].get('extras', {}).get('targetNames', [])) for i, n in enumerate(J['nodes']) if 'mesh' in n and J['meshes'][n['mesh']].get('extras', {}).get('targetNames')})
R['ok'] = bool('errors 0' in log and err_m < 1e-3 and err_q < 1e-3 and checked > 0)
json.dump(R, open(OUT, 'w'), indent=1); print(R)

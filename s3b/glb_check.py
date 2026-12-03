# Blender-independent GLB check: parse the binary, compare morph-weight animation samples with the source clip data.
# usage: glb_check.py CLIPS.glb CLIPS.json OUT.json
import json, struct, sys, numpy as np
GLB, CJ, OUT = sys.argv[1:4]
b = open(GLB, 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + jl]); BIN = b[20 + jl + 8:]
C = json.load(open(CJ))
NT = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}
def acc(i):
    a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; n = NT[a['type']]
    return np.frombuffer(BIN, np.float32, a['count'] * n, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(a['count'], n) if n > 1 else \
           np.frombuffer(BIN, np.float32, a['count'], v.get('byteOffset', 0) + a.get('byteOffset', 0))
names = {}
for ni, nd in enumerate(J['nodes']):
    if 'mesh' in nd:
        m = J['meshes'][nd['mesh']]; tn = m.get('extras', {}).get('targetNames')
        if tn: names[ni] = (m['name'], tn)
R = dict(animations=len(J['animations']), morph_meshes={v[0]: len(v[1]) for v in names.values()}, clips={})
for an in J['animations']:
    n = an['name']; src = C.get(n); res = dict(found=src is not None)
    if src is None: R['clips'][n] = res; continue
    err = 0.0; chans = 0; body = 0
    for ch in an['channels']:
        tgt = ch['target']; s = an['samplers'][ch['sampler']]
        if tgt['path'] != 'weights': body += 1; continue
        mesh, tn = names[tgt['node']]; t = acc(s['input']); w = acc(s['output']).reshape(len(t), len(tn)); chans += 1
        for fi in range(0, src['frames'], 5):
            k = int(np.argmin(np.abs(t - fi / 30.0)))
            for j, kn in enumerate(tn): err = max(err, abs(float(w[k, j]) - src['weights'][fi].get(kn, 0.0)))
        res['duration_s'] = round(float(t[-1]), 3)
    res.update(weight_channels=chans, body_channels=body, max_weight_err=round(err, 6), expected_body=src['kind'] == 'BODY_COMBO')
    R['clips'][n] = res
R['all_ok'] = all(v.get('found') and v['weight_channels'] == 3 and v['max_weight_err'] < 1e-3 and ((v['body_channels'] > 0) == v['expected_body']) for v in R['clips'].values()) and len(R['clips']) == len(C)
json.dump(R, open(OUT, 'w'), indent=1); print('GLB', R['animations'], 'anims', R['morph_meshes'], 'all_ok', R['all_ok'], 'max err', max(v['max_weight_err'] for v in R['clips'].values()))

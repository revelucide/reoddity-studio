# Distinctness of the 12 expression peaks: pairwise RMS distance between the face shapes they produce (mm), from morph deltas.
# usage: distinct.py CANDIDATE.blend CLIPS.json OUT.json
import bpy, sys, json, numpy as np
BL, CJ, OUT = sys.argv[-3:]
bpy.ops.wm.open_mainfile(filepath=BL); C = json.load(open(CJ)); meta = {m['name']: m for m in json.load(open('/home/claude/work/s3b/pkg/stage3b_clips_meta.json'))['clips']}
D = {}
for n in ('Face', 'Eyes'):
    kb = bpy.data.objects[n].data.shape_keys.key_blocks; base = np.array([list(v.co) for v in kb[0].data])
    for k in kb[1:]: D[(n, k.name)] = np.array([list(v.co) for v in k.data]) - base
def shape(w):
    out = []
    for n in ('Face', 'Eyes'):
        acc = sum(w.get(k, 0.0) * d for (m, k), d in D.items() if m == n); out.append(acc)
    return np.concatenate(out)
names = sorted(k for k in C if k.startswith('EXP_')); S = {n: shape(C[n]['weights'][meta[n]['peak_frame']]) for n in names}
M = {a: {b: round(float(np.sqrt(((S[a] - S[b]) ** 2).sum(1).mean())) * 1000, 3) for b in names} for a in names}
pairs = sorted(((M[a][b], a, b) for i, a in enumerate(names) for b in names[i + 1:]))
mag = {n: round(float(np.sqrt((S[n] ** 2).sum(1).mean())) * 1000, 3) for n in names}
json.dump(dict(rms_mm=M, closest_pairs=pairs[:5], magnitude_from_neutral_mm=mag), open(OUT, 'w'), indent=1)
print('CLOSEST', pairs[:5]); print('MAG', mag)

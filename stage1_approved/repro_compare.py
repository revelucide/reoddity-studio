# Compare all f-curve keys of every action in two .blend files. usage: repro_compare.py A.blend B.blend
import bpy, sys
def load(fn):
    with bpy.data.libraries.load(fn) as (src, dst): dst.actions = src.actions
    out = {}
    for a in dst.actions:
        d = {}
        fcs = a.fcurves if hasattr(a, 'fcurves') and len(getattr(a, 'fcurves', [])) else [fc for l in a.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
        for fc in fcs: d[(fc.data_path, fc.array_index)] = [tuple(k.co) for k in fc.keyframe_points]
        out[a.name] = d; a.name = a.name + '_x'
    return out
A = load(sys.argv[-2]); B = load(sys.argv[-1]); worst = 0.0
for n in sorted(A):
    if n not in B: print('MISSING', n); continue
    m = 0.0
    for k, v in A[n].items():
        w = B[n].get(k)
        if w is None or len(w) != len(v): print('CHANNEL MISMATCH', n, k); m = 9; continue
        m = max(m, max((abs(a[1] - b[1]) for a, b in zip(v, w)), default=0))
    worst = max(worst, m); print(f'{n:22} channels {len(A[n]):4}  max key diff {m:.2e}')
print('WORST', worst)

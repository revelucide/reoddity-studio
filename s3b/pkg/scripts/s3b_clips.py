# Build every Stage 3B facial clip as per-frame morph weights (pure Python, deterministic). usage: s3b_clips.py OUT.json
import json, sys
sys.path.insert(0, '/home/claude/work/s3b')
import s3b_lib as L
P = json.load(open('/home/claude/work/s3b/stage3b_expressions.json')); SEEDS = json.load(open('/home/claude/work/s3b/stage3b_seeds.json'))['seeds']
E = P['expressions']; clips = {}
def tot(n, hold=None): e = E[n]; return e['onset'] + (e['hold'] if hold is None else hold) + e['release']
for n in [k for k in E if k.startswith('EXP_')]:
    clips[n] = dict(kind='EXPRESSION', length=round(0.3 + tot(n) + 0.3, 3), segments=[dict(expr=n, t=0.3)])
for n, (a, b) in P['clips']['transitions'].items():
    ea, eb = E[a[0]], E[b[0]]; ta = 0.2; tb = ta + ea['onset'] + a[2]
    segs = [dict(expr=a[0], t=ta, hold=a[2], release_s=eb['onset']), dict(expr=b[0], t=tb, hold=b[2])]
    clips[n] = dict(kind='TRANSITION', length=round(tb + eb['onset'] + b[2] + eb['release'] + 0.3, 3), segments=segs)
for n, c in P['clips']['body_combos'].items():
    segs = []
    for i, (e, t, h) in enumerate(c['segments']):
        s = dict(expr=e, t=t, hold=h)
        if i + 1 < len(c['segments']):                       # chained expressions crossfade into the next one
            nxt = c['segments'][i + 1]; s['release_s'] = E[nxt[0]]['onset']; nxt[1] = t + E[e]['onset'] + h
        segs.append(s)
    clips[n] = dict(kind='BODY_COMBO', body=c['body'], length=c['length'], segments=segs)
out = {}
for n, c in clips.items():
    pf = L.Performance(P, c, SEEDS[n]); N = int(round(c['length'] * L.FPS)) + 1; fr = []; info = []
    for f in range(N):
        w, i = pf.frame(f); fr.append(w); info.append(i)
    out[n] = dict(c, frames=N, seed=SEEDS[n], weights=fr, info=info, blinks=[round(b, 4) for b in pf.blinks])
json.dump(out, open(sys.argv[1], 'w'), sort_keys=True)
print('CLIPS', len(out), sum(v['frames'] for v in out.values()), 'frames')

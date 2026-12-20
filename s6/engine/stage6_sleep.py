"""Owner O17 (EP001 v7b review, 2026-12-18): when a character is asleep the eyes may stay fully closed for the whole shot.
Exception to the 0.35 s blink limit for sleeping shots only. A face segment whose library expression is marked asleep closes the
eyes (blink morphs, which own the lids) from its start until the next face segment or the end of the scene. It is allowed only
while Joe holds a lying library pose; the face QC (stage6_qc.face_limits) applies the same function, exempts exactly these frames
from the blink-length check and reports them as sleep_closed_s."""
RAMP_S = 0.2
class SleepRejected(ValueError): pass

def asleep_exprs():
    import stage6_directed as DIR
    return {n for n, e in DIR.library_expressions().items() if e.get('asleep')}

def windows(P, fps=30, names=None):
    names = asleep_exprs() if names is None else names
    segs = sorted(P['face']['segments'], key=lambda s: s['t']); out = []
    for i, s in enumerate(segs):
        if s['expr'] not in names: continue
        end = segs[i + 1]['t'] if i + 1 < len(segs) else P['duration']
        out.append((int(round(s['t'] * fps)), min(P['frames'], int(round(end * fps)))))
    if out and (P.get('stage6', {}).get('hold_pose') or {}).get('kind') != 'lie':
        raise SleepRejected('asleep expression used while Joe is not lying in a held library pose (O17: sleeping shots only)')
    return out

def apply(P, faces, info, fps=30, names=None):
    """closes the eyes in place on the Stage 4.1 face frames; returns the closed frame numbers."""
    closed = []
    for f0, f1 in windows(P, fps, names):
        for f in range(f0, f1):
            u = 1.0 if f0 == 0 else min(1.0, (f - f0 + 1) / (RAMP_S * fps)); w = faces[f]
            half, full = (2 * u, 0.0) if u <= 0.5 else (2 - 2 * u, 2 * u - 1)   # same arc as a blink: rest -> half -> closed
            for k in ('WIDE_L', 'WIDE_R', 'LID_DROOP_L', 'LID_DROOP_R', 'SQUINT_L', 'SQUINT_R'):
                if k in w: w[k] *= max(0.0, 1.0 - 3.0 * u)
            w['BLINK_HALF_L'] = w['BLINK_HALF_R'] = half; w['BLINK_L'] = w['BLINK_R'] = full
            info[f] = dict(info[f], blink=round(max(info[f].get('blink', 0.0), u), 4), asleep=True); closed.append(f)
    return closed

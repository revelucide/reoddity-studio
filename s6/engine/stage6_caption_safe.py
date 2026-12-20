# MC_01 Stage 6 — caption-safe tilt (C7). Captions sit in a fixed bottom box (PR #19). In tight shots Joe's face band (head +0.12 m to
# -0.14 m, the same band the caption generator measures) can fall inside that box. When an episode opts in (captions.safe_tilt), each
# character shot whose face band overlaps the box gets ONE constant tilt for the whole shot: the aim drops so Joe moves up in frame.
# Camera position and pan never change, so the Stage 5 set-validity test is unaffected.
# When tilt alone would add a joint cut (the bottom edge rising onto the elbows), the same search also tries the FRAME.refine focal-length
# range (x0.85..1.30) with the tilt; cheapest change first (cost |log scale| + 0.6 x tilt, as in FRAME.refine).
# A change is accepted only if, on every frame of the shot, it keeps the head in frame where it was, keeps readable frames readable,
# adds no hand/wrist cut frames, no elbow/shoulder cut frames, no held face-cut frames and no face cut on a frame that had none, and keeps
# a reveal's sign in frame. The cheapest change that clears every frame wins; otherwise the one leaving the fewest
# overlap frames, if it clears at least MIN_GAIN of them. What remains is reported per shot; the gate is the caption generator's face
# overlap check (owner 2026-12-17: 0 frames), judged at CAMERA_VALIDATION. Runs after FRAME.refine, so the limb/face framing gates judge
# the final cameras.
# Owner decision 2026-12-17 (after EP001 preview v3): captions must never cover Joe's face, and the fix is framing, never moving the captions.
# So C7 now runs for every episode with captions (captions.safe_tilt defaults to true), searches a wider range (focal length x0.40..x1.30,
# tilt up to 1.5 frame units, i.e. down to a medium shot with Joe's face high in frame), and keeps full headroom: the crown of the head
# (CROWN_UP above the head point) stays in frame on every frame where it was in frame before.
import math
import stage6_lens_gate as LG
import stage6_framing as FRAME
BAND_UP, BAND_DN = 0.12, 0.14   # m above/below the head point (stage6_caption_generator.face_band)
LINE_H = 1.15                   # caption line height / font size (stage6_caption_generator.build)
MARGIN = 0.02                   # normalised clearance above the box top (~10 px at 960)
MAX_TILT = 1.50                 # normalised units of the original frame (frame half-height = 1.0); the lens change applies after the tilt
STEP = 0.01
SCALES = [round(0.40 + 0.025 * i, 3) for i in range(37)]   # focal-length factor x0.40 .. x1.30 (FRAME.SCALES is x0.85 .. x1.30)
CROWN_UP = 0.18                 # m: top of Joe's hair above the head point (MC01 v3: hair top 1.711 m at head 1.531 m)
CROWN_MARGIN = 0.02             # normalised units below the frame top
MIN_GAIN = 0.5                  # a partial fix must clear at least half of the shot's overlap frames, else the shot is left as it was
def caption_box(captions, H=1920):
    """bottom caption box in normalised frame units (y up, frame |y| <= 1), from the episode's caption style."""
    st = captions['style']; n = int(captions.get('safe_tilt_lines', 2))
    fs = round(st['size_px_at_1920'] * H / 1920); mb = round(st['margin_bottom_frac'] * H)
    top = H - mb - n * fs * LINE_H; bot = H - mb
    return dict(top=round(1 - 2 * top / H, 4), bottom=round(1 - 2 * bot / H, 4), lines=n)
def band(c, st):
    h = st['head']; a = FRAME._proj(c, (h[0], h[1], h[2] + BAND_UP)); b = FRAME._proj(c, (h[0], h[1], h[2] - BAND_DN))
    return (min(a[1], b[1]), max(a[1], b[1]), (a[2] + b[2]) / 2) if a and b else None
def crown_in(c, st):
    h = st['head']; q = FRAME._proj(c, (h[0], h[1], h[2] + CROWN_UP)); return bool(q) and q[1] <= FRAME.Y_EDGE - CROWN_MARGIN and abs(q[0]) <= FRAME.X_EDGE
def overlaps(c, st, box):
    b = band(c, st); return bool(b) and b[0] < box['top'] + MARGIN and b[1] > box['bottom']
def _counts(cams, states, frs):
    cuts = {f: FRAME.limb_cuts(cams[f], states[f]) for f in frs}
    gated = sum(1 for f in frs if FRAME.gated(cuts[f])); info = sum(1 for f in frs if len(cuts[f]) > len(FRAME.gated(cuts[f])))
    return gated, info, FRAME.face_held_frames(cams, states, frs)
def _cands():
    """(lens scale, tilt) pairs, cheapest first: tilt alone before any focal-length change (same cost model as FRAME.refine)."""
    ks = [round(STEP * i, 3) for i in range(int(round(MAX_TILT / STEP)) + 1)]
    return sorted(((sc, k) for sc in SCALES for k in ks if (sc, k) != (1.0, 0.0)), key=lambda t: (abs(math.log(t[0])) + 0.6 * t[1], t))
CANDS = _cands()
def apply(cams, states, props, box, readability=None, face_h=None):
    """returns (cams, log). One whole-shot reframe per overlapping character shot; inserts are never touched."""
    sign = next((p for p in props if p.get('type') == 'sign' and p.get('_world')), None); log = []; shots = {}
    RD = readability
    readable = (lambda c: c.get('face_px', 0) >= RD['face_px_min'] and (c.get('facing_deg') or 0) <= RD['facing_max_deg']) if RD else (lambda c: False)
    for f, c in enumerate(cams[:len(states)]):
        if c.get('preset') != 'prop_insert': shots.setdefault(c.get('shot'), []).append(f)
    for sid, frs in shots.items():
        ov0 = [f for f in frs if overlaps(cams[f], states[f], box)]
        if not ov0: continue
        g0, i0, fh0 = _counts(cams, states, frs); fc0 = {f: FRAME.face_cut(cams[f], states[f]) for f in frs}
        hin0 = {f: FRAME.head_in(cams[f], states[f]) for f in frs}; cr0 = {f: crown_in(cams[f], states[f]) for f in frs}; rd0 = {f: readable(cams[f]) for f in frs}; best = None; tried = 0
        for sc, k in CANDS:
            if sc != 1.0 and not cams[frs[0]].get('span'): continue      # focal-length change only where the shot has a span (face_px stays defined)
            if sc < 1.0 and min(cams[f]['lens'] for f in frs) * sc < LG.LENS_FLOOR_MM: continue   # never wider than the lens floor (owner O4)
            new = {f: FRAME._reframe(cams[f], sc, 0.0, -k, face_h or 0.0) for f in frs}
            if sc == 1.0:                                            # tilt only: span/face_px exactly as before
                for f in frs:
                    for key in ('span', 'face_px'):
                        if key in cams[f]: new[f][key] = cams[f][key]
                        else: new[f].pop(key, None)
            ov = sum(1 for f in frs if overlaps(new[f], states[f], box))
            if ov > len(ov0) * (1 - MIN_GAIN) or (best and ov >= best[2]): continue  # cheap test first: must beat the best so far
            tried += 1
            if any(hin0[f] and not FRAME.head_in(new[f], states[f]) for f in frs): continue
            if any(cr0[f] and not crown_in(new[f], states[f]) for f in frs): continue   # full headroom kept
            if any(rd0[f] and not readable(new[f]) for f in frs): continue
            if any(not fc0[f] and FRAME.face_cut(new[f], states[f]) for f in frs): continue
            if sign and cams[frs[0]].get('preset') in ('reveal', 'env_reveal') and any((lambda q: not q or not FRAME._inside(q))(FRAME._proj(new[f], sign['_world'])) for f in frs): continue
            nc = dict(enumerate(cams)); nc.update(new); g, i, fh = _counts(nc, states, frs)
            if g > g0 or i > i0 or len(fh) > len(fh0): continue      # never adds a hand/wrist, elbow/shoulder or held face cut
            best = (sc, k, ov, new)
            if ov == 0: break                                        # cheapest change that clears every frame
        pre = cams[frs[0]].get('preset'); z = sorted(band(cams[f], states[f])[2] for f in ov0)[len(ov0) // 2]
        kk = cams[frs[0]]['lens'] / (FRAME.SENSOR_H / 2)
        if best:
            sc, t, ov, new = best
            for f in frs: cams[f] = new[f]
            log.append(dict(shot=sid, preset=pre, frames=[frs[0], frs[-1]], tilt=-t, lens_scale=sc, aim_drop_m=round(t * z / kk, 3), overlap_frames_before=len(ov0), overlap_frames_after=ov,
                            note=f'face band in caption box on {len(ov0)} frames -> whole-shot tilt {-t:+.2f} (aim ~{t * z / kk * 100:.0f} cm lower at Joe)'
                                 + (f', focal length x{sc:.3f}' if sc != 1.0 else '') + ' (camera position unchanged)' + (f'; {ov} frames remain' if ov else '')))
        else:
            log.append(dict(shot=sid, preset=pre, frames=[frs[0], frs[-1]], tilt=0.0, lens_scale=1.0, aim_drop_m=0.0, overlap_frames_before=len(ov0), overlap_frames_after=len(ov0),
                            note=f'face band in caption box on {len(ov0)} frames; no tilt up to {MAX_TILT} (with focal length x{SCALES[0]}-x{SCALES[-1]}) keeps head/headroom/readability/limb/face framing'))
    return cams, log
def summary(cams, states, box, log):
    n = sum(1 for c, st in zip(cams, states) if c.get('preset') != 'prop_insert' and overlaps(c, st, box))
    return dict(box=box, margin=MARGIN, max_tilt=MAX_TILT, shots_tilted=sum(1 for r in log if r['tilt']), overlap_frames_after=n,
                residual_shots=[r['shot'] for r in log if r['overlap_frames_after']], gate='caption face gate: 0 frames (owner 2026-12-17), judged at CAMERA_VALIDATION and on the preview/final captions', log=log)

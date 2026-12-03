# MC_01 Stage 5 — Module A: configurable walking-path extension (CANDIDATE, not approved).
# The accepted locomotion stack is used UNCHANGED as a dependency:
#   loco.py      footstep planner / gait / IK legs   -> run through the same in-memory scenario adapter as the approved
#                                                       v3 regression (pkg_v3/scripts/loco_run.py): only SPEED / YAW / SEGMENTS / T_END are supplied
#   ik_lock.py   accepted foot-lock (IK_POLE=fk, as approved for v3)
#   loco_checks.py accepted locomotion QA (slip, knee flips, ankle twist, penetration, stretch ...)
# This module only plans: marks/waypoints/facing/speeds -> a validated (time, speed) + (time, yaw) scenario, simulates the exact root
# integration loco.py uses, checks limits + collisions, then runs the accepted tools and places the result in the world rigidly.
# usage: python3 stage5_path_generator.py PATH_CONFIG.json OUTDIR      (config: see stage5_scene_config.json -> "paths")
import json, math, os, sys, subprocess, hashlib
W = '/home/claude/work'
LIMITS = dict(                                   # derived from the approved takes only (Loco_IK v3 scenario); anything beyond is rejected
    v_max=1.6, v_min_walk=0.6, v_default=1.1,
    accel_s_per_mps=1.2 / 1.1,                   # approved Start: 0 -> 1.1 m/s in 1.2 s
    stop_s_per_mps=1.0 / 1.1, settle_s=1.0,      # approved Stop: 1.1 -> 0 in 1.0 s, then 1.0 s settle
    curve_deg_s_fast=36.0,                       # approved Curve turn 90 L at 1.1 m/s over 2.5 s (average rate)
    curve_deg_s_slow=92.3,                       # approved Direction change 120 R at 0.6 m/s over 1.3 s
    curve_yaw_acc_fast=86.4, curve_yaw_acc_slow=426.0,   # peak yaw acceleration of those approved curves (smoothstep: 6*angle/T^2), deg/s^2
    corner_max_deg=120.0, corner_slow_above_deg=95.0, slow_in_s=0.6, slow_out_s=0.8, slow_v=0.6,
    turn_in_place_deg_s=50.0, turn_in_place_max_deg=90.0, turn_settle_s=1.0, # approved Turn in place 90 L over 1.8 s
    lead_in_idle_s=1.0,                          # accepted loco.py solves the knee pole angle at frame 5: the take must open standing (approved Idle 0-1.0 s)
    min_cruise_s=1.0,                            # repair (Gate B T2/T3): >= 1 s of steady gait before any corner or stop, as in every approved transition
    body_radius=0.30, min_take_s=17.7)           # adapter: accepted loco_checks samples frames 425 and 522, so takes are padded to the approved length
LOCO_SHA = '7b67783c5c59df53e268ab3ff2a3ccc85e778a8219b746bcfb3850c34f60ad4a'
class PathRejected(ValueError): pass
# ------------------------------------------------------------------ exact replica of loco.py's root integration (for planning)
def ss(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def keyed(K, t):
    if t <= K[0][0]: return K[0][1]
    for (t0, v0), (t1, v1) in zip(K, K[1:]):
        if t <= t1: return v0 + (v1 - v0) * ss((t - t0) / (t1 - t0))
    return K[-1][1]
def fwd(y): return (math.sin(y), -math.cos(y))
def simulate(S, Y, T, fps=30, sub=8):
    dt = 1 / fps / sub; n = int((T + 2) / dt); x = y = 0.0; out = [(0.0, 0.0)]
    for i in range(1, n):
        t = (i - 1) * dt + dt / 2; yw = math.radians(keyed(Y, t)); v = keyed(S, t); x += math.sin(yw) * v * dt; y += -math.cos(yw) * v * dt; out.append((x, y))
    return lambda t: out[min(int(round(t / dt)), len(out) - 1)]
def wrapd(a): return (a + 180) % 360 - 180
def heading_to(p, q): return math.degrees(math.atan2(q[0] - p[0], -(q[1] - p[1])))
def corner_rate(v): return LIMITS['curve_deg_s_fast'] + (LIMITS['curve_deg_s_slow'] - LIMITS['curve_deg_s_fast']) * max(0, min(1, (1.1 - v) / 0.5))
def corner_acc(v): return LIMITS['curve_yaw_acc_fast'] + (LIMITS['curve_yaw_acc_slow'] - LIMITS['curve_yaw_acc_fast']) * max(0, min(1, (1.1 - v) / 0.5))
def corner_time(d, v):
    """Gate E fix: short curves at walking speed slipped (6.7-7.0 mm) because their yaw ACCELERATION exceeded the approved curve's,
    though the average rate matched. Duration now honours both approved limits."""
    return max(0.8, abs(d) / corner_rate(v), math.sqrt(6 * abs(d) / corner_acc(v)))
# ------------------------------------------------------------------ planning
def to_local(p, o, h0):
    dx, dy = p[0] - o[0], p[1] - o[1]; c, s = math.cos(-math.radians(h0)), math.sin(-math.radians(h0)); return (c * dx - s * dy, s * dx + c * dy)
def to_world(p, o, h0):
    c, s = math.cos(math.radians(h0)), math.sin(math.radians(h0)); return (o[0] + c * p[0] - s * p[1], o[1] + s * p[0] + c * p[1])
def legs_of(cfg):
    """a take is one or more legs walked in sequence (continuity: leg k starts exactly where leg k-1 stopped)."""
    if 'legs' in cfg: return cfg['legs']
    return [{k: cfg[k] for k in ('waypoints', 'speed', 'final_facing', 'face_point', 't_start', 'hold_until', 'mark_tolerance') if k in cfg}]
def build(cfg, straights, starts, speeds):
    """keyed (time, speed) / (time, yaw) scenario in the take's local frame. starts[k] = local start point of leg k (leg 0: origin)."""
    o, h0 = cfg['start'], cfg['start_heading']; L = legs_of(cfg)
    S, Y, SEG = [(0, 0)], [(0, 0)], []; t = 0.0; yaw = 0.0; info = []
    def turn_in_place(target, label):
        nonlocal t, yaw
        d = wrapd(target - yaw); parts = max(1, math.ceil(abs(d) / LIMITS['turn_in_place_max_deg'] - 1e-9))
        for k in range(parts):
            dd = d / parts; T = max(1.0, abs(dd) / LIMITS['turn_in_place_deg_s'])
            Y.append((t, yaw)); S.append((t, 0)); yaw += dd; t += T; Y.append((t, yaw)); S.append((t, 0)); SEG.append((f'{label} {dd:+.0f}', t - T, t))
            st_ = LIMITS['turn_settle_s'] if k + 1 < parts else 0.6; t += st_; S.append((t, 0)); Y.append((t, yaw)); SEG.append(('Settle', t - st_, t))
    for li, leg in enumerate(L):
        v = speeds[li]
        if not (LIMITS['v_min_walk'] <= v <= LIMITS['v_max']): raise PathRejected(f'speed {v} m/s outside the approved range')
        pts = [starts[li]] + [to_local(p, o, h0) for p in leg['waypoints']]
        hd = [heading_to(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
        t0 = leg.get('t_start', 1.0 if li == 0 else t)
        if li == 0 and t0 < LIMITS['lead_in_idle_s'] - 1e-6: raise PathRejected(f'take must open with >= {LIMITS["lead_in_idle_s"]} s standing (accepted pole-angle solve at frame 5); t_start={t0}')
        if t0 < t - 1e-6: raise PathRejected(f'leg {li} must start at {t0:.2f}s but the previous leg only finishes at {t:.2f}s')
        if t0 > t: S.append((t0, 0)); Y.append((t0, yaw)); SEG.append(('Idle' if li == 0 else 'Hold', t, t0)); t = t0
        if abs(wrapd(hd[0] - yaw)) > 8: turn_in_place(hd[0], 'Turn to path')
        ta = v * LIMITS['accel_s_per_mps']; S.append((t, 0)); Y.append((t, yaw)); t += ta; S.append((t, v)); Y.append((t, yaw)); SEG.append(('Start', t - ta, t))
        st = straights[li]
        for i, h in enumerate(hd):
            if i > 0:
                d = wrapd(h - yaw)
                if abs(d) > LIMITS['corner_max_deg'] + 0.5: raise PathRejected(f'corner of {d:.0f} deg exceeds the approved {LIMITS["corner_max_deg"]:.0f} deg direction change (use stop + turn in place)')
                if abs(d) > LIMITS['corner_slow_above_deg']:
                    S.append((t, v)); t += LIMITS['slow_in_s']; S.append((t, LIMITS['slow_v'])); Y.append((t, yaw)); SEG.append(('Slow down', t - LIMITS['slow_in_s'], t))
                    T = max(1.3, corner_time(d, LIMITS['slow_v'])); yaw = yaw + d; t += T; Y.append((t, yaw)); S.append((t, LIMITS['slow_v'])); SEG.append((f'Direction change {d:+.0f}', t - T, t))
                    t += LIMITS['slow_out_s']; S.append((t, v)); Y.append((t, yaw)); SEG.append(('Re-accelerate', t - LIMITS['slow_out_s'], t))
                elif abs(d) > 3:
                    T = corner_time(d, v); Y.append((t, yaw)); yaw = yaw + d; t += T; Y.append((t, yaw)); S.append((t, v)); SEG.append((f'Curve {d:+.0f}', t - T, t))
            Ls = st[i] if st[i] is not None else max(0.3, math.dist(pts[i], pts[i + 1]) * 0.7)
            T = max(0.2, Ls / v); S.append((t, v)); t += T; S.append((t, v)); Y.append((t, yaw)); SEG.append(('Cruise', t - T, t))
        ts = v * LIMITS['stop_s_per_mps']; t_stop0 = t; t += ts; S.append((t, 0)); Y.append((t, yaw)); SEG.append(('Stop', t - ts, t))
        t += LIMITS['settle_s']; S.append((t, 0)); Y.append((t, yaw)); SEG.append(('Settle', t - LIMITS['settle_s'], t))
        rec = dict(pts=pts, headings=hd, stop_start=t_stop0, stopped_at=t, v=v)
        hold = leg.get('hold_until')
        if hold and hold > t: S.append((hold, 0)); Y.append((hold, yaw)); SEG.append(('Hold', t, hold)); t = hold
        fac = leg.get('final_facing')
        if leg.get('face_point'):
            end_local = SIM_END[li] if len(SIM_END) > li else pts[-1]; fac = heading_to(end_local, to_local(leg['face_point'], o, h0))
        elif fac is not None: fac = wrapd(fac - h0)
        if fac is not None and abs(wrapd(fac - yaw)) > 8: turn_in_place(fac, 'Turn in place')
        rec['end_t'] = t; rec['end_yaw'] = yaw; info.append(rec)
    return dict(S=S, Y=Y, SEG=SEG, T=t, legs=info, pts=info[-1]['pts'], headings=info[-1]['headings'], stopped_at=info[-1]['stopped_at'], v=info[-1]['v'])
SIM_END = []
def gait_phase(S, Y, t):
    """replica of loco.py's step-phase accumulator (walking part) -> phase fraction at time t."""
    phi = 0.999
    for fi in range(int(t * 30) + 1):
        tt = fi / 30; v = keyed(S, tt); yr = (keyed(Y, tt + 0.02) - keyed(Y, tt - 0.02)) / 0.04
        phi = phi + (1.3 + 0.62 * v + 0.010 * abs(yr)) / 30 if v > 0.05 else math.floor(phi) + 0.999
    return phi % 1
STOP_PHASE = (0.60, 0.85)   # repair (Gate B T2): stops beginning in this gait phase measured 3.0-3.2 mm stance float vs 4.0-5.2 mm elsewhere
def solve(cfg, tol=0.02):
    """legs solved in order, at the requested speed (the approved stop is validated from 1.1 m/s; speed is never tweaked).
    Gate B design fix: stops that begin in gait phase 0.60-0.85 measured 3.0-3.2 mm stance float, other phases 3.9-5.2 mm. If a leg's
    stop would begin outside that band and its mark allows it (mark_tolerance, default 0.30 m for 'stand near' marks), the stop point is
    moved along the final approach direction by the smallest amount that brings the stop into the band. The offset is reported."""
    L = legs_of(cfg); straights, starts, speeds = [], [(0.0, 0.0)], []; SIM_END.clear(); meta = []; o, h0 = cfg['start'], cfg['start_heading']
    for li, leg in enumerate(L):
        v = leg.get('speed', LIMITS['v_default']); tolm = leg.get('mark_tolerance', 0.30); best = None
        mark = leg['waypoints'][-1]
        for k in sorted(range(-int(tolm * 100), int(tolm * 100) + 1, 2), key=abs):
            cfg_k = cfg
            if k:
                hdl = heading_to(to_local(leg['waypoints'][-2], o, h0) if len(leg['waypoints']) > 1 else starts[li], to_local(mark, o, h0)) + h0
                u = fwd(math.radians(hdl)); m2 = [mark[0] + u[0] * k / 100, mark[1] + u[1] * k / 100]
                L2 = [dict(x) for x in L]; L2[li] = dict(L2[li], waypoints=L2[li]['waypoints'][:-1] + [m2]); cfg_k = dict(cfg, legs=L2)
            try: st, p, err = solve_leg(cfg_k, li, straights, starts, speeds, v, tol)
            except PathRejected as e:
                if k == 0: raise
                continue
            ph = gait_phase(p['S'], p['Y'], p['legs'][li]['stop_start'])
            if best is None: best = (st, ph, err, 0.0, cfg_k)
            if STOP_PHASE[0] <= ph <= STOP_PHASE[1]: best = (st, ph, err, k / 100, cfg_k); break
        st, ph, err, shift, cfg_k = best
        if shift: cfg = cfg_k; L = legs_of(cfg)
        straights.append(st); speeds.append(v); p = build(dict(cfg, legs=L[:li + 1]), straights, starts, speeds); f = simulate(p['S'], p['Y'], p['T'])
        end = f(p['legs'][li]['stopped_at']); SIM_END.append(end); starts.append(end)
        meta.append(dict(leg=li, speed_used=v, stop_phase=round(ph, 3), stop_phase_in_band=STOP_PHASE[0] <= ph <= STOP_PHASE[1], mark_shift_m=round(shift, 3),
                         end_error_m=round(err, 4), straights=[round(x, 4) for x in st]))
    p = build(cfg, straights, starts, speeds); f = simulate(p['S'], p['Y'], p['T'])
    p['leg_meta'] = meta; p['end_error_m'] = max(m['end_error_m'] for m in meta); p['speed_used'] = meta[-1]['speed_used']; p['stop_phase'] = meta[-1]['stop_phase']
    p['stop_phase_in_band'] = all(m['stop_phase_in_band'] for m in meta); p['straights'] = meta[-1]['straights']; p['cfg_used'] = cfg
    p['path_world'] = [to_world(f(k / 30), o, h0) for k in range(int(p['T'] * 30) + 1)]; return p
def solve_leg(cfg, li, straights, starts, speeds, v, tol):
    L = legs_of(cfg); o, h0 = cfg['start'], cfg['start_heading']
    pts = [starts[li]] + [to_local(q, o, h0) for q in L[li]['waypoints']]; n = len(pts) - 1
    st = [max(0.3, math.dist(pts[i], pts[i + 1]) * 0.7) for i in range(n)]; err = (9, 9)
    for it in range(12):
        p = build(cfg, straights + [st] + [[None] * 9] * 0, starts, speeds + [v]) if li + 1 == len(L) else build(dict(cfg, legs=L[:li + 1]), straights + [st], starts, speeds + [v])
        f = simulate(p['S'], p['Y'], p['T']); end = f(p['legs'][li]['stopped_at']); err = (pts[-1][0] - end[0], pts[-1][1] - end[1])
        if math.hypot(*err) < tol: break
        U = [fwd(math.radians(hh)) for hh in p['legs'][li]['headings']]
        a = sum(u[0] * u[0] for u in U); b = sum(u[0] * u[1] for u in U); c = sum(u[1] * u[1] for u in U); det = a * c - b * b
        if det < 1e-6: u = U[0]; kk = (err[0] * u[0] + err[1] * u[1]) / n; st = [s_ + kk for s_ in st]
        else:
            l1 = (c * err[0] - b * err[1]) / det; l2 = (-b * err[0] + a * err[1]) / det; st = [s_ + (l1 * u[0] + l2 * u[1]) for s_, u in zip(st, U)]
        if min(st) < 0.15: raise PathRejected(f'waypoints too close for the required turns (segment length {min(st):.2f} m)')
    if min(st) < LIMITS['min_cruise_s'] * v - 0.02:
        raise PathRejected(f'straight of {min(st):.2f} m gives < {LIMITS["min_cruise_s"]} s of steady gait before a turn/stop: space the waypoints further apart or lower the speed')
    return st, p, math.hypot(*err)
# ------------------------------------------------------------------ environment collision (2D, inflated by body radius)
def inside_poly(p, poly):
    x, y = p; c = False; n = len(poly)
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c
def seg_dist(p, a, b):
    ax, ay = b[0] - a[0], b[1] - a[1]; l = ax * ax + ay * ay; u = max(0, min(1, ((p[0] - a[0]) * ax + (p[1] - a[1]) * ay) / l)) if l else 0
    return math.dist(p, (a[0] + u * ax, a[1] + u * ay))
def poly_dist(p, poly): return 0.0 if inside_poly(p, poly) else min(seg_dist(p, poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly)))
def collisions(path, env, r=LIMITS['body_radius']):
    """env: {'walkable': [poly,...], 'obstacles': [{'id', 'poly'}]}. The body (hips) must stay on a walkable polygon and >= r from obstacles."""
    bad = []
    for k, p in enumerate(path):
        if env.get('walkable') and not any(inside_poly(p, w) for w in env['walkable']):
            bad.append(dict(frame=k, what='leaves walkable surface', at=[round(p[0], 2), round(p[1], 2)])); continue
        for ob in env.get('obstacles', []):
            d = poly_dist(p, ob['poly'])
            if d < r: bad.append(dict(frame=k, what=f'hits {ob["id"]} (clearance {d:.2f} m < {r} m)', at=[round(p[0], 2), round(p[1], 2)])); break
    return bad
# ------------------------------------------------------------------ run the accepted tools
def run(cfg, OUT, env=None, name='path'):
    os.makedirs(OUT, exist_ok=True)
    assert hashlib.sha256(open(f'{W}/loco.py', 'rb').read()).hexdigest() == LOCO_SHA, 'accepted loco.py changed'
    plan = solve(cfg); res = dict(name=name, config=cfg, speed_used=plan.get('speed_used'), stop_phase=plan.get('stop_phase'), end_error_m=plan['end_error_m'], segments=plan['SEG'], duration_s=round(plan['T'], 3))
    col = collisions(plan['path_world'], env) if env else []
    res['collisions'] = col[:10]; res['collision_count'] = len(col)
    if col: res['status'] = 'REJECTED (collision)'; return res, None
    T = max(plan['T'] + 0.5, LIMITS['min_take_s']); S = plan['S'] + [(T, 0)]; Y = plan['Y'] + [(T, plan['Y'][-1][1])]; SEG = plan['SEG'] + ([('Settle', plan['T'], T)] if T > plan['T'] else [])
    scn = dict(SPEED=S, YAW=Y, SEGMENTS=[[n, round(a, 4), round(b, 4)] for n, a, b in SEG], T_END=round(T, 4)); json.dump(scn, open(f'{OUT}/{name}_scenario.json', 'w'))
    NF = int(round(T * 30)) + 1; env_ = dict(os.environ, IK_POLE='fk')
    r1 = subprocess.run(['python3', '-I', f'{W}/pkg_v3/scripts/loco_run.py', f'{OUT}/{name}_scenario.json', f'{W}/MC01_v3/MC01_v3_Joe_rigged.glb', f'{OUT}/{name}_loco.blend', f'{OUT}/{name}_plan.json'], capture_output=True, text=True)
    r2 = subprocess.run(['python3', '-I', f'{W}/ik_lock.py', f'{OUT}/{name}_loco.blend', f'{OUT}/{name}_ik_local.blend', f'{OUT}/{name}_lock.json', '0', str(NF - 1), 'Loco_IK'], capture_output=True, text=True, env=env_)
    r3 = subprocess.run(['python3', '-I', f'{W}/loco_checks.py', f'{OUT}/{name}_ik_local.blend', f'{OUT}/{name}_plan.json', f'{OUT}/{name}_lock.json', f'{W}/MC01_v3/MC01_v3_Joe_rigged.glb', f'{OUT}/{name}_checks.json'], capture_output=True, text=True)
    if 'CHECKS DONE' not in r3.stdout: res['status'] = 'FAILED (tool error)'; res['stderr'] = (r1.stderr + r2.stderr + r3.stderr)[-800:]; return res, None
    # rigid world placement (object transform only; no pose change)
    r4 = subprocess.run(['python3', '-I', '-c', PLACE, f'{OUT}/{name}_ik_local.blend', f'{OUT}/{name}_ik.blend', str(cfg['start'][0]), str(cfg['start'][1]), str(cfg['start_heading'])], capture_output=True, text=True)
    pl = json.load(open(f'{OUT}/{name}_plan.json')); pf = pl['per_frame']
    sim = simulate(plan['S'], plan['Y'], plan['T'])
    res['sim_vs_loco_root_max_m'] = round(max(math.dist(sim(p['f'] / 30), p['root']) for p in pf[:int(plan['T'] * 30)]), 5)
    end_local = pf[int(round(plan['stopped_at'] * 30))]['root']; end_w = to_world(end_local, cfg['start'], cfg['start_heading'])
    shift = plan['leg_meta'][-1]['mark_shift_m']; res['mark_shift_m'] = shift; res['leg_meta'] = plan['leg_meta']
    req = legs_of(cfg)[-1]['waypoints'][-1]; res['stop_vs_requested_mark_m'] = round(math.dist(end_w, req), 4)
    res['stop_mark_error_m'] = round(abs(res['stop_vs_requested_mark_m'] - abs(shift)), 4)          # error after the declared, intentional shift
    fy = cfg['start_heading'] + pf[-1]['yaw']
    lg = legs_of(cfg)[-1]
    if lg.get('face_point'): want = heading_to(end_w, lg['face_point'])
    elif lg.get('final_facing') is not None: want = lg['final_facing']
    else: want = None
    res['final_facing_error_deg'] = round(abs(wrapd(fy - want)), 2) if want is not None else None
    ck = json.load(open(f'{OUT}/{name}_checks.json')); sg = ck['segments']['Loco_IK']
    res['checks'] = dict(asset_unchanged=ck['asset_unchanged_vs_approved'], knee_flip_frames=sum(s['knee_flip_frames'] for s in sg.values()),
                         slip_max_mm=max(s['slip_max_mm'] for s in sg.values()), ground_pen_mm=min(s['ground_pen_mm'] for s in sg.values()),
                         stance_float_max_mm=max(s['stance_float_max_mm'] for s in sg.values()), ankle_twist_max_deg=max(s['ankle_twist_max_deg'] for s in sg.values()),
                         reach_max_pct=max(s['reach_max_pct'] for s in sg.values()), min_lateral_foot_sep_cm=ck['min_lateral_foot_separation_cm'],
                         stride_max_m=ck['stride_max_m'], lock=ck['lock'], per_segment={k: dict(slip_max_mm=v['slip_max_mm'], knee_flip_frames=v['knee_flip_frames']) for k, v in sg.items()})
    ref = json.load(open(f'{W}/v3/final/loco_report_v3.json'))['segments']['Loco_IK']           # approved take = the acceptance envelope
    env_lim = dict(slip_max_mm=max(s['slip_max_mm'] for s in ref.values()), ankle_twist_max_deg=max(s['ankle_twist_max_deg'] for s in ref.values()),
                   stance_float_max_mm=max(s['stance_float_max_mm'] for s in ref.values()), ground_pen_mm=min(s['ground_pen_mm'] for s in ref.values()))
    c = res['checks']; fails = []
    if c['knee_flip_frames']: fails.append('knee flips')
    if c['slip_max_mm'] > env_lim['slip_max_mm'] * 1.1: fails.append(f'slip {c["slip_max_mm"]} mm > approved envelope {env_lim["slip_max_mm"]}')
    if c['ankle_twist_max_deg'] > env_lim['ankle_twist_max_deg'] * 1.1: fails.append(f'ankle twist {c["ankle_twist_max_deg"]} deg > approved {env_lim["ankle_twist_max_deg"]}')
    if c['stance_float_max_mm'] > env_lim['stance_float_max_mm'] * 1.1: fails.append('stance float above approved envelope')
    if c['ground_pen_mm'] < env_lim['ground_pen_mm'] * 1.1: fails.append('ground penetration above approved envelope')
    if res['stop_mark_error_m'] > 0.05: fails.append(f'stop mark error {res["stop_mark_error_m"]} m')
    if res['stop_vs_requested_mark_m'] > legs_of(cfg)[-1].get('mark_tolerance', 0.30) + 0.05: fails.append('stop outside the mark tolerance')
    if res['final_facing_error_deg'] is not None and res['final_facing_error_deg'] > 5: fails.append('final facing error')
    if not c['asset_unchanged']: fails.append('asset fingerprint changed')
    res['approved_envelope'] = env_lim; res['fails'] = fails; res['status'] = 'PASS' if not fails and r4.returncode == 0 else 'FAIL'
    res['frames'] = NF; res['blend'] = f'{OUT}/{name}_ik.blend'; res['path_world'] = [[round(a, 4), round(b, 4)] for a, b in plan['path_world']]
    res['footsteps_world'] = [to_world(e['to'], cfg['start'], cfg['start_heading']) for e in pl['events']]
    return res, plan
PLACE = r'''
import bpy, sys, math
IN, OUT, X, Y, H = sys.argv[-5:]
bpy.ops.wm.open_mainfile(filepath=IN); a = bpy.data.objects['Joe_Rig']
a.location = (float(X), float(Y), a.location.z); a.rotation_mode = 'XYZ'; a.rotation_euler = (a.rotation_euler.x, a.rotation_euler.y, a.rotation_euler.z + math.radians(float(H)))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
'''
if __name__ == '__main__':
    C = json.load(open(sys.argv[1])); OUT = sys.argv[2]; results = []
    for p in C['paths'] + C.get('fallback_paths', []):
        try: r, _ = run(p, OUT, C.get('environment'), p['name'])
        except PathRejected as e: r = dict(name=p['name'], status='REJECTED', reason=str(e))
        results.append(r); print(r['name'], r['status'], r.get('reason', ''), r.get('fails', ''), 'stop err', r.get('stop_mark_error_m'), 'face err', r.get('final_facing_error_deg'))
    json.dump(results, open(f'{OUT}/path_results.json', 'w'), indent=1)

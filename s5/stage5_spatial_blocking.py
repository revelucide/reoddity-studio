# MC_01 Stage 5 — spatial blocking: turns a story's blocking (marks, legs, timing rules) + an approved Stage 4.1 performance plan +
# a built environment into ONE continuous locomotion take (stage5_path_generator, accepted gait/IK underneath). No hidden relocation:
# every leg starts exactly where the previous one stopped, and the take is played 1:1 from frame 0.
# usage: python3 stage5_spatial_blocking.py SCENE_CONFIG.json STORY ENV_JSON OUTDIR
import json, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage5_path_generator as G
def mark(env, m): return list(env['marks'][m]) if isinstance(m, str) else list(m)
def word_time(timing, beat_idx, word):
    for w in timing['phrases'][beat_idx]['words']:
        if w['word'].strip('*.,!?').lower() == word.lower(): return w['start'], w.get('confidence', 'exact-synthetic')
    raise KeyError(word)
def plan_blocking(cfg, story, env):
    S = cfg['stories'][story]; legs = []; notes = []
    P41 = json.load(open(S['performance_plan'])) if S.get('performance_plan') else None; T = json.load(open(S['timing'])) if S.get('timing') else None
    for L in S['legs']:
        leg = dict(waypoints=[mark(env, m) for m in L['via']] + [mark(env, L['stop'])], speed=L.get('speed', 1.1), mark_tolerance=L.get('mark_tolerance', 0.3))
        for k in ('face_point', 'final_facing', 't_start'):
            if k in L: leg[k] = L[k]
        if L.get('start_on') == 'leave_word':                              # the exit starts on the narration's leave word (Stage 4.1 anchor)
            a = next(s for s in P41['locomotion']['timeline'] if s['clip'] == 'TURN_LEAVE')['anchor']
            if a['confidence'] not in ('exact-synthetic', 'aligned-validated', 'manual'): notes.append(f'leave word "{a["word"]}" timing is {a["confidence"]}: phrase-level start')
            leg['t_start'] = round(a['t'], 3); notes.append(f'{L["name"]}: starts on "{a["word"]}" at {a["t"]:.3f}s ({a["confidence"]})')
        legs.append((L, leg))
    base = dict(start=mark(env, S['start_mark']), start_heading=S['start_heading'])
    # entry timing: walking must be settled by the first still beat (+margin) -> solve once at t_start=0 to measure the walk
    out = []
    for L, leg in legs:
        if L.get('settle_by') == 'first_still_beat':
            fs = next(b for b in P41['beats'] if b['character_intention'] not in ('move', 'introduce'))
            target = fs['start'] + L.get('settle_margin_s', 0.3); trial = dict(base, legs=[dict(leg, t_start=G.LIMITS['lead_in_idle_s'])]); p = G.solve(trial)
            walk = p['legs'][0]['stopped_at'] - G.LIMITS['lead_in_idle_s']; lead = G.LIMITS['lead_in_idle_s']; leg['t_start'] = round(max(lead, target - walk + 0.0), 3)
            if target - walk < lead: notes.append(f'{L["name"]}: walk needs {walk:.2f}s, starts at {lead}s and settles {walk + lead - target:.2f}s after "{fs["narration"][:24]}" begins')
            else: notes.append(f'{L["name"]}: {walk:.2f}s walk starts at {leg["t_start"]:.2f}s to settle by {target:.2f}s ({fs["beat_id"]})')
        if 'face_point' not in leg and S.get('stimulus') and L is legs[0][0] and len(legs) > 1: pass
        out.append(leg)
    return dict(base, legs=out, name=f'{story}_take'), notes
def stimulus_check(env, S, res, path_cfg):
    """the stop pose must put the stimulus where the approved looks can reach it (double take: head yaw <= 30 deg + eyes <= 16 deg)."""
    st = S.get('stimulus')
    if not st: return None
    pr = next(p for p in env['props'] if p['id'] == st['prop']); a = pr['anchors'][st['anchor']]
    stop = res['leg_meta'][0]; tw = res['stop_world_leg0']; hd = res['heading_leg0_deg']
    az = G.wrapd(G.heading_to(tw, a[:2]) - hd); d = math.dist(tw, a[:2])
    return dict(prop=st['prop'], azimuth_deg_from_facing=round(az, 1), distance_m=round(d, 2), side='left' if az > 0 else 'right', reachable_by_double_take=abs(az) <= 30 + 16,
                anchor_world=a)
if __name__ == '__main__':
    CF, STORY, EJ, OUT = sys.argv[1:5]; cfg = json.load(open(CF)); env = json.load(open(EJ)); os.makedirs(OUT, exist_ok=True)
    pc, notes = plan_blocking(cfg, STORY, env); json.dump(pc, open(f'{OUT}/{STORY}_path_config.json', 'w'), indent=1)
    res, plan = G.run(pc, OUT, dict(walkable=env['walkable'], obstacles=env['obstacles']), pc['name'])
    if plan:
        lg = plan['legs']; pl = json.load(open(f'{OUT}/{pc["name"]}_plan.json'))['per_frame']
        f0 = int(round(lg[0]['stopped_at'] * 30)); res['stop_world_leg0'] = G.to_world(pl[f0]['root'], pc['start'], pc['start_heading']); res['heading_leg0_deg'] = G.wrapd(pc['start_heading'] + pl[f0]['yaw'])
        res['stimulus'] = stimulus_check(env, cfg['stories'][STORY], res, pc)
        res['legs_timing'] = [dict(start=round(l['stop_start'] - 0, 3), stopped_at=round(l['stopped_at'], 3), end_t=round(l['end_t'], 3)) for l in lg]
    res['notes'] = notes; json.dump(res, open(f'{OUT}/{STORY}_blocking.json', 'w'), indent=1)
    print('BLOCKING', STORY, res['status'], res.get('fails', ''), res.get('reason', ''), 'collisions', res.get('collision_count'), 'stimulus', res.get('stimulus'))
    for n in notes: print('  ', n)
def continuity_state(plan5_path, tracks_path, env_path, blocking_path, out_path):
    """Module D: persistent scene state per shot (start/end) — character, locomotion state, room, props, camera, lighting, anchors, bounds."""
    P = json.load(open(plan5_path)); T = json.load(open(tracks_path)); E = json.load(open(env_path)); B = json.load(open(blocking_path)); fps = P['fps']
    seg_at = lambda t: next((s[0] for s in B['segments'] if s[1] <= t < s[2]), B['segments'][-1][0])
    def room_of(p): return E['name'] if G.inside_poly(p[:2], E['walkable'][0]) else 'exterior/doorway'
    shots = []
    for s in P['camera']['shots']:
        f0 = int(round(s['start'] * fps)); f1 = min(P['frames'] - 1, int(round(s['end'] * fps)) - 1); rec = dict(shot=s['id'], preset=s['preset'], frames=[f0, f1])
        for k, f in (('start', f0), ('end', f1)):
            st = T['states'][f]; c = T['cams'][f]
            rec[k] = dict(frame=f, character=dict(hips=[round(x, 4) for x in st['hips']], heading_deg=round(math.degrees(st['heading']), 2), locomotion=seg_at(f / fps), room=room_of(st['hips'])),
                          camera=dict(loc=[round(x, 3) for x in c['loc']], target=[round(x, 3) for x in c['target']], lens_mm=round(c['lens'], 2)))
        shots.append(rec)
    cuts = [dict(cut=f"{a['shot']}->{b['shot']}", character_moved_m=round(math.dist(a['end']['character']['hips'], b['start']['character']['hips']), 4),
                 heading_change_deg=round(abs(G.wrapd(b['start']['character']['heading_deg'] - a['end']['character']['heading_deg'])), 2), transition='continuous (same take, same room)')
            for a, b in zip(shots, shots[1:])]
    state = dict(schema='stage5_continuity_state/1', scene=P['environment']['name'], take=dict(blend=os.path.basename(P['locomotion']['take']['blend']), sha256=P['locomotion']['take']['sha256'], plays='1:1 from frame 0'),
                 scene_boundaries=dict(room_bounds=E['room']['bounds'], walkable=E['walkable'], camera_space=E['camera_space']),
                 lighting=E['lighting'], props={p['id']: dict(asset=p['asset'], version=p['asset_version'], pos=p['pos'], rot_deg=p['rot_deg'], mounted=p['mounted'], anchors=p['anchors'], static=True) for p in E['props']},
                 marks=E['marks'], shots=shots, cuts=cuts, transitions=[], max_cut_jump_m=max(c['character_moved_m'] for c in cuts) if cuts else 0)
    json.dump(state, open(out_path, 'w'), indent=1); print('CONTINUITY', len(shots), 'shots; max character move across a cut', state['max_cut_jump_m'], 'm'); return state

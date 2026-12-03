# MC_01 Stage 6 — Module G (timeline): deterministic episode timeline from the compiled scenes.
# Scene k occupies global frames [G0_k, G0_k + NF_k). Cuts between scenes are declared transitions (location change / time jump /
# same-location cut). Sound-effect cues are derived from story structure only (transitions, reveals, punchlines, payoff), never from
# motion alone, with a minimum spacing so the narration stays primary.
import json, math
FPS = 30
SFX_RULES = dict(location_change='whoosh', time_jump='whoosh', reveal='reveal_sting', punchline='accent', payoff='awkward_sting')
MIN_GAP_S = 1.5
def compile_timeline(ep, windows, scene_reports, scene_plans, T, anchors):
    scenes, shots, cuts = [], [], []; g = 0
    for w, sc, rep, P in zip(windows, ep['scenes'], scene_reports, scene_plans):
        G0 = int(round(w['t0'] * FPS)); NF = rep['frames']
        if G0 != g: raise ValueError(f'{sc["id"]}: starts at frame {G0}, expected {g} (timeline gap/overlap)')
        scenes.append(dict(id=sc['id'], environment=sc['environment'], transition_in=sc['transition_in'], frames=[G0, G0 + NF - 1], t=[round(G0 / FPS, 4), round((G0 + NF) / FPS, 4)],
                           blend=rep['blend'], phrases=[w['first'], w['last']]))
        for s in P['camera']['shots']:
            shots.append(dict(scene=sc['id'], id=f"{sc['id']}_{s['id']}", preset=s['preset'], start=round(w['t0'] + s['start'], 4), end=round(w['t0'] + s['end'], 4), why=s.get('why', '')))
        if scenes[:-1]: cuts.append(dict(at=round(G0 / FPS, 4), frame=G0, frm=scenes[-2]['id'], to=sc['id'], transition=sc['transition_in'],
                                         environment_change=scenes[-2]['environment'] != sc['environment']))
        g = G0 + NF
    total = int(round(T['duration'] * FPS))
    if g != total: raise ValueError(f'timeline covers {g} frames, narration needs {total}')
    # sound-effect cues (structure-driven)
    cues = []
    for c in cuts: cues.append(dict(t=round(max(0, c['at'] - 0.18), 3), kind=SFX_RULES.get(c['transition'], 'whoosh'), why=f"{c['transition']} {c['frm']}->{c['to']}", gain_db=-16))
    for s in shots:
        if s['preset'] == 'env_reveal':                                   # story-object reveal only (not 4.1 'observe' framings)
            cues.append(dict(t=round(s['start'] + 0.1, 3), kind='reveal_sting', why=f"reveal shot {s['id']}", gain_db=-20))
    for a in anchors['anchors']:
        if a.get('role') in ('reveal punchline', 'final punchline', 'absurd beat') and a.get('start') is not None:
            w_end = next(x['end'] for x in T['phrases'][a['phrase']]['words'] if x['start'] == a['start'])
            cues.append(dict(t=round(w_end + 0.02, 3), kind='accent' if a['role'] != 'final punchline' else 'awkward_sting', why=f"{a['role']}: '{a['word']}'", gain_db=-18))
    cues.sort(key=lambda c: c['t']); kept, dropped = [], []
    for c in cues:
        if kept and c['t'] - kept[-1]['t'] < MIN_GAP_S: dropped.append(dict(c, dropped='too close to ' + kept[-1]['why'])); continue
        kept.append(c)
    return dict(schema='stage6_timeline/1', episode=ep['episode_id'], fps=FPS, frames=total, duration=round(total / FPS, 4), scenes=scenes, cuts=cuts, shots=shots,
                sfx=kept, sfx_dropped=dropped, narration=dict(duration=T['duration'], real=bool(T.get('is_real_narration'))))

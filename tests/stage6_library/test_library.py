#!/usr/bin/env python3
"""Unit tests for C3 library prop placement (s6/engine/stage6_library.py) against the real office env and library. Pure python: no Blender.
usage: python3 tests/stage6_library/test_library.py"""
import os, sys, copy, json
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); sys.path.insert(0, os.path.join(R, 's6', 'engine'))
import stage6_library as L, stage6_scene_assembler as SA
fails = 0
def check(name, ok, info=''):
    global fails; fails += not ok; print(('PASS' if ok else 'FAIL'), name, info)
ENV = SA.env_json('office'); LIB = L.library_props()
check('library has the 4 EP001 props', set(LIB) >= {'ep_calendar', 'ep_poster_wlb', 'ep_wall_clock', 'ep_globe'}, str(sorted(LIB)))
check('library hashes match files', all(L.sha(f"{L.LIB}/{v['file']}") == v['sha256'] for v in LIB.values()))
GOOD = [dict(id='ep_calendar', wall='E', at=0.7), dict(id='ep_poster_wlb', wall='W', at=1.0), dict(id='ep_wall_clock', wall='N', at=-1.0), dict(id='ep_globe', on='desk', pos=[0.5, 0.72, 0.76])]
def rej(name, pp, lib=None):
    try: L.resolve(dict(placed_props=pp), copy.deepcopy(ENV), lib); check(name, False, 'accepted')
    except L.PlacementRejected as e: check(name, True, str(e)[:80])
env = copy.deepcopy(ENV); placed = L.resolve(dict(placed_props=GOOD), env); L.add_to_env(env, placed)
P = {p['id']: p for p in env['props']}
check('all placed', len(placed) == 4 and all(k in P for k in ('ep_calendar', 'ep_globe')))
check('calendar on E wall facing west', P['ep_calendar']['pos'][0] == 3.0 and P['ep_calendar']['rot_deg'] == -90.0 and P['ep_calendar']['anchors']['look_at'][0] < 3.0, str(P['ep_calendar']['anchors']))
check('clock on N wall facing south', P['ep_wall_clock']['pos'][1] == 2.5 and P['ep_wall_clock']['anchors']['look_at'][1] < 2.5)
check('poster on W wall facing east', P['ep_poster_wlb']['pos'][0] == -3.0 and P['ep_poster_wlb']['anchors']['look_at'][0] > -3.0)
check('globe anchor above the desk top', abs(P['ep_globe']['anchors']['look_at'][2] - (0.76 + LIB['ep_globe']['anchors']['look_at'][2])) < 1e-6)
check('wall prop heights from library', abs(P['ep_calendar']['anchors']['look_at'][2] - LIB['ep_calendar']['mount_z']) < 1e-6)
check('surface prop records its host', P['ep_globe'].get('host') == 'desk' and 'host' not in P['ep_calendar'])
check('records flagged library', all(P[k].get('library') for k in ('ep_calendar', 'ep_globe')))
rej('unknown prop', [dict(id='ep_nope', wall='N', at=0)])
rej('candidate status refused', [dict(id='ep_calendar', wall='E', at=0.7)], {**LIB, 'ep_calendar': dict(LIB['ep_calendar'], status='candidate')})
rej('hash mismatch refused', [dict(id='ep_calendar', wall='E', at=0.7)], {**LIB, 'ep_calendar': dict(LIB['ep_calendar'], sha256='0' * 64)})
rej('off the wall end', [dict(id='ep_calendar', wall='E', at=2.45)])
rej('bad wall', [dict(id='ep_calendar', wall='X', at=0)])
rej('overlaps the window', [dict(id='ep_wall_clock', wall='N', at=0.8)])
rej('overlaps the poster on S wall', [dict(id='ep_calendar', wall='S', at=0.6)])
rej('scale refused', [dict(id='ep_calendar', wall='E', at=0.7, scale=2)])
rej('globe off the desk', [dict(id='ep_globe', on='desk', pos=[-1.0, 0.0, 0.76])])
rej('globe needs a host', [dict(id='ep_globe', pos=[0.5, 0.72, 0.76])])
rej('duplicate id', [dict(id='ep_calendar', wall='E', at=0.7), dict(id='ep_calendar', wall='E', at=-0.5)])
rej('id clashes with env prop', [dict(id='desk', wall='E', at=0.7)], {**LIB, 'desk': LIB['ep_calendar']})
# floor props (O7: briefcase beside the desk)
check('briefcase in library as a floor prop', LIB.get('ep_briefcase', {}).get('mount') == 'floor' and LIB['ep_briefcase'].get('status') == 'approved-delegated')
env = copy.deepcopy(ENV); bc = L.resolve(dict(placed_props=[dict(id='ep_briefcase', pos=[1.9, 1.5, 0.0], rot=90)]), env); L.add_to_env(env, bc)
B = {p['id']: p for p in env['props']}['ep_briefcase']
check('briefcase on the floor beside the desk', B['pos'] == [1.9, 1.5, 0.0] and B['mounted'] == 'floor' and 'host' not in B, str(B['pos']))
check('briefcase footprint rotated', abs(max(q[1] for q in B['footprint_world']) - min(q[1] for q in B['footprint_world']) - 0.42) < 1e-6)
check('briefcase anchor above the floor', 0.1 < B['anchors']['look_at'][2] < 0.3)
rej('briefcase overlapping the desk', [dict(id='ep_briefcase', pos=[1.0, 0.9, 0.0])])
rej('briefcase against a wall', [dict(id='ep_briefcase', pos=[2.95, 0.0, 0.0])])
rej('briefcase outside the room', [dict(id='ep_briefcase', pos=[4.0, 0.0, 0.0])])
print('ALL PASS' if not fails else f'{fails} FAILED'); sys.exit(1 if fails else 0)

#!/usr/bin/env python3
"""Unit tests for C2 screen graphics (s6/engine/stage6_screen.py) against the real office env and graphics library. Pure python.
usage: python3 tests/stage6_screen/test_screen.py"""
import os, sys, copy
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); sys.path.insert(0, os.path.join(R, 's6', 'engine'))
import stage6_screen as S, stage6_scene_assembler as SA
fails = 0
def check(name, ok, info=''):
    global fails; fails += not ok; print(('PASS' if ok else 'FAIL'), name, info)
ENV = SA.env_json('office'); LIB = S.library_graphics(); G = LIB['graphics']
check('library has the 5 EP001 screens', set(G) >= {'ep_scr_announcement', 'ep_scr_great_news', 'ep_scr_16h_shifts', 'ep_scr_notification', 'ep_scr_meeting'}, str(sorted(G)))
check('graphic hashes match files', all(S.sha(f"{S.LIB}/{v['file']}") == v['sha256'] for v in G.values()))
check('all graphics approved-delegated', all(v['status'] in S.OK_STATUS for v in G.values()))
SC = lambda show, env='office', host='office_monitor': dict(environment=env, screen=dict(host=host, show=show))
ok = [dict(graphic='ep_scr_announcement', start=1.0, end=2.9), dict(graphic='ep_scr_great_news', start=4.0, end=6.7)]
env = copy.deepcopy(ENV); plan = S.resolve(SC(ok), env, 20.0); S.add_to_env(env, plan)
rec = next(p for p in env['props'] if p['id'] == 'screen')
check('screen record joins the env copy', rec['library'] and rec['host'] == 'desk' and rec['type'] == 'screen')
check('anchor at the monitor screen centre', rec['anchors']['look_at'] == [1.0, 0.7665, 1.0] and rec['anchors']['read_center'] == rec['anchors']['look_at'])
check('record faces +y (towards the chair)', rec['rot_deg'] == 0.0 or abs(rec['rot_deg'] - 360) < 1e-6, str(rec['rot_deg']))
check('windows kept in order', [w['graphic'] for w in plan['show']] == ['ep_scr_announcement', 'ep_scr_great_news'])
check('original env untouched', not any(p['id'] == 'screen' for p in ENV['props']))
check('frames from seconds', S.frames_of(plan['show'][0], 30) == (30, 86))
def rej(name, scene, dur=20.0, lib=None):
    try: S.resolve(scene, copy.deepcopy(ENV), dur, lib); check(name, False, 'accepted')
    except S.ScreenRejected as e: check(name, True, str(e)[:80])
rej('unknown host', SC(ok, host='tv'))
rej('host of another environment', SC(ok, env='gym'))
rej('unknown graphic', SC([dict(graphic='ep_nope', start=0, end=1)]))
rej('candidate graphic refused', SC(ok), lib={**LIB, 'graphics': {**G, 'ep_scr_great_news': dict(G['ep_scr_great_news'], status='candidate')}})
rej('hash mismatch refused', SC(ok), lib={**LIB, 'graphics': {**G, 'ep_scr_great_news': dict(G['ep_scr_great_news'], sha256='0' * 64)}})
rej('window outside the scene', SC([dict(graphic='ep_scr_meeting', start=19.0, end=21.0)]))
rej('overlapping windows', SC([dict(graphic='ep_scr_meeting', start=1.0, end=3.0), dict(graphic='ep_scr_great_news', start=2.0, end=4.0)]))
rej('empty show', SC([]))
print('ALL PASS' if not fails else f'{fails} FAILED'); sys.exit(1 if fails else 0)

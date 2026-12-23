#!/usr/bin/env python3
"""Cast/wardrobe checks without Blender: the resolver accepts the approved library entries and rejects bad marks, unknown
expressions and unapproved or changed files; stage6_qc.cast_verdict fails clipping, see-through and clearance.
usage: python3 tests/stage6_cast/test_cast.py"""
import os, sys, copy
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); sys.path.insert(0, os.path.join(R, 's6', 'engine'))
import stage6_cast as C, stage6_qc as Q, stage6_scene_assembler as SA
fails = 0
def check(name, ok, info=''):
    global fails; fails += not ok; print(('PASS' if ok else 'FAIL'), name, info)
def rejected(scene, env=None, lib=None):
    try: C.resolve(scene, env or ENV, lib); return None
    except C.CastRejected as e: return str(e)
ENV = SA.env_json('office'); LIB = C.library()
good = dict(wardrobe='MC01_outfit_office', cast=[dict(id='CH02_boss', pos=[2.1, -1.7], heading=-70, expression='smug grin')])
plan = C.resolve(good, copy.deepcopy(ENV))
check('approved outfit and boss resolve', plan.get('wardrobe', {}).get('id') == 'MC01_outfit_office' and len(plan.get('cast', [])) == 1)
check('boss record has face/look_at/body anchors', set(plan['cast'][0]['record']['anchors']) == {'face', 'look_at', 'body'})
env2 = copy.deepcopy(ENV); C.add_to_env(env2, plan)
check('boss becomes an env floor item', any(p['id'] == 'CH02_boss' and p['mounted'] == 'floor' for p in env2['props']))
check('mark against a wall rejected', 'outside the room' in (rejected(dict(cast=[dict(good['cast'][0], pos=[2.9, -1.7])])) or ''))
check('mark in the bookshelf rejected', 'stands in' in (rejected(dict(cast=[dict(good['cast'][0], pos=[2.4, -1.6])])) or ''))
check('unknown expression rejected', 'expression' in (rejected(dict(cast=[dict(good['cast'][0], expression='wink')])) or ''))
check('a character used as an outfit rejected', 'not a outfit' in (rejected(dict(wardrobe='CH02_boss')) or ''))
lib = copy.deepcopy(LIB); lib['MC01_outfit_office']['status'] = 'candidate'
check('unapproved outfit rejected', 'status' in (rejected(dict(wardrobe='MC01_outfit_office'), lib=lib) or ''))
lib = copy.deepcopy(LIB); lib['MC01_outfit_office']['sha256'] = '0' * 64
check('changed outfit file rejected', 'sha256' in (rejected(dict(wardrobe='MC01_outfit_office'), lib=lib) or ''))
ok_clip = dict(max_frac=0.004, worst_frame=10, covered=4000, frames=20, limit=C.CLIP_MAX, see_through=[])
check('verdict passes a clean outfit', Q.cast_verdict(dict(wardrobe=dict(id='x', clip=ok_clip), cast=[dict(id='b', min_clear_m=1.2, limit_m=C.CAST_CLEAR_M)]))['PASS'])
check('verdict fails clipping over the limit', not Q.cast_verdict(dict(wardrobe=dict(id='x', clip=dict(ok_clip, max_frac=0.02))))['PASS'])
check('verdict fails a see-through gap', not Q.cast_verdict(dict(wardrobe=dict(id='x', clip=dict(ok_clip, see_through=[(70, 4)]))))['PASS'])
check('verdict fails unmeasured clipping', not Q.cast_verdict(dict(wardrobe=dict(id='x')))['PASS'])
check('verdict fails Joe too close to the boss', not Q.cast_verdict(dict(cast=[dict(id='b', min_clear_m=0.5, limit_m=C.CAST_CLEAR_M)]))['PASS'])
check('belt stretch over the note level is a note, not a fail', (lambda v: v['PASS'] and v['notes'])(Q.cast_verdict(dict(wardrobe=dict(id='x', clip=ok_clip, band_stretch={'OUT_Belt': dict(max=1.13, frame=152, note_above=C.BAND_STRETCH_NOTE)})))))
check('belt stretch under the note level adds no note', not Q.cast_verdict(dict(wardrobe=dict(id='x', clip=ok_clip, band_stretch={'OUT_Belt': dict(max=0.09, frame=118, note_above=C.BAND_STRETCH_NOTE)})))['notes'])
v2 = C.resolve(dict(cast=[dict(id='CH02_boss_v2', pos=[2.1, -1.7], heading=-70, expression='fake-cheerful')]), copy.deepcopy(ENV))['cast'][0]
check('boss v2 resolves, with his brows among the faces that take the expression', 'Boss_Brows' in v2['faces'] and v2['rig'] == 'Boss_Rig')
print('ALL PASS' if not fails else f'{fails} FAILED'); sys.exit(1 if fails else 0)

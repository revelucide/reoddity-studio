#!/usr/bin/env python3
"""Blender-side test for stage6_library.append_into_scene: every EP001 library prop lands at its placement with its mounting
height kept, the face in front of the wall paint, and all anchors inside the placed geometry. Regression for the EP001 preview v3
clock insert (geometry appended at z=0 behind the north wall because the stale stored matrix_world was used).
usage: python3 tests/stage6_library/test_append_blender.py   (needs bpy)"""
import os, sys, copy
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); sys.path.insert(0, os.path.join(R, 's6', 'engine'))
import bpy
from mathutils import Vector
import stage6_library as L, stage6_scene_assembler as SA
fails = 0
def check(name, ok, info=''):
    global fails; fails += not ok; print(('PASS' if ok else 'FAIL'), name, info)
ENV = SA.env_json('office'); LIB = L.library_props()
GOOD = [dict(id='ep_calendar', wall='E', at=0.7), dict(id='ep_poster_wlb', wall='W', at=1.0), dict(id='ep_wall_clock', wall='N', at=-1.0), dict(id='ep_globe', on='desk', pos=[0.5, 0.72, 0.76])]
bpy.ops.wm.read_factory_settings(use_empty=True)
envc = bpy.data.collections.new('ENV'); bpy.context.scene.collection.children.link(envc)
placed = L.resolve(dict(placed_props=GOOD), copy.deepcopy(ENV))
plan = [dict({k: v for k, v in p.items() if k != 'record'}, anchors=p['record']['anchors']) for p in placed]   # as the runner hands them to compile
rep = L.append_into_scene(plan, envc)
check('all 4 appended', len(rep) == 4, str([r['id'] for r in rep]))
def bb(cid):
    pts = [o.matrix_world @ Vector(v) for o in bpy.data.collections[cid].all_objects if o.type == 'MESH' for v in o.bound_box]
    return [min(q[i] for q in pts) for i in range(3)], [max(q[i] for q in pts) for i in range(3)]
x0, y0, x1, y1 = ENV['room']['bounds'] if 'room' in ENV and 'bounds' in ENV['room'] else (-3.0, -2.5, 3.0, 2.5)
for p in placed:
    lo, hi = bb(p['collection']); L_ = LIB[p['id']]
    if L_['mount'] == 'wall':
        zc = (lo[2] + hi[2]) / 2
        check(f"{p['id']} at its mounting height", abs(zc - L_['mount_z']) < 0.05, f"centre z {zc:.3f} vs {L_['mount_z']}")
        wall = [w for w in GOOD if w['id'] == p['id']][0]['wall']
        inside = {'N': lo[1] < y1 - 0.004, 'S': hi[1] > y0 + 0.004, 'E': lo[0] < x1 - 0.004, 'W': hi[0] > x0 + 0.004}[wall]
        check(f"{p['id']} front in front of the {wall} wall paint", inside, f"{[round(v,3) for v in lo]}..{[round(v,3) for v in hi]}")
    else:
        check(f"{p['id']} sits on its host surface", abs(lo[2] - p['pos'][2]) < 0.12, f"bottom z {lo[2]:.3f} vs {p['pos'][2]}")
# a stale stored matrix_world (identity) must not drop the asset's own offsets
bpy.ops.wm.read_factory_settings(use_empty=True)
envc = bpy.data.collections.new('ENV'); bpy.context.scene.collection.children.link(envc)
clk = [p for p in placed if p['id'] == 'ep_wall_clock']
bad = [dict({k: v for k, v in clk[0].items() if k != 'record'}, anchors={'look_at': [-1.0, 2.44, 0.0]})]
try: L.append_into_scene(bad, envc); check('anchor outside geometry is refused', False, 'accepted')
except RuntimeError as e: check('anchor outside geometry is refused', 'outside the placed geometry' in str(e), str(e)[:90])
print('ALL PASS' if not fails else f'{fails} FAILED'); sys.exit(1 if fails else 0)

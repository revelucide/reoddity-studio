#!/usr/bin/env python3
"""Blender-side test for C2 (stage6_screen.build_in_scene) on the real Warm Studio office set: the host object's bounds match the record,
each graphic is a plane just in front of the monitor face, visible only inside its window, readable (texture upright, not mirrored) from
the chair side, and a changed host is refused.  usage: python3 tests/stage6_screen/test_screen_blender.py   (needs bpy + the released assets)"""
import os, sys, copy, json
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); sys.path.insert(0, os.path.join(R, 's6', 'engine'))
import bpy
from mathutils import Vector
from mathutils.interpolate import poly_3d_calc
import stage6_screen as S, stage6_scene_assembler as SA, stage6_environments as ENVS
fails = 0
def check(name, ok, info=''):
    global fails; fails += not ok; print(('PASS' if ok else 'FAIL'), name, info)
def load_office():
    bpy.ops.wm.read_factory_settings(use_empty=True); rec = ENVS.get('office')
    with bpy.data.libraries.load(rec['scene'], link=False) as (src, dst): dst.collections = [rec['collection']]
    c = dst.collections[0]; bpy.context.scene.collection.children.link(c); return c
envc = load_office()
plan = S.resolve(dict(environment='office', screen=dict(host='office_monitor', show=[dict(graphic='ep_scr_great_news', start=1.0, end=2.0), dict(graphic='ep_scr_meeting', start=3.0, end=4.0)])), copy.deepcopy(SA.env_json('office')), 10.0)
rep = S.build_in_scene(plan, envc, 30, 300); sc = bpy.context.scene
check('two screen planes', len(rep) == 2 and all(bpy.data.objects.get('screen_' + r['graphic']) for r in rep), str(rep))
o1, o2 = bpy.data.objects['screen_ep_scr_great_news'], bpy.data.objects['screen_ep_scr_meeting']
def vis(o, f): sc.frame_set(f); return not o.hide_render
check('visible only inside its window', [vis(o1, f) for f in (0, 29, 30, 59, 60, 120)] == [False, False, True, True, False, False] and [vis(o2, f) for f in (59, 90, 119, 120)] == [False, True, True, False])
bb = [o1.matrix_world @ Vector(v) for v in o1.bound_box]
check('plane just in front of the monitor face', all(0.7666 < p.y < 0.7690 for p in bb), str(sorted({round(p.y, 4) for p in bb})))
check('plane covers the screen size', abs((max(p.x for p in bb) - min(p.x for p in bb)) - 0.51) < 1e-4 and abs((max(p.z for p in bb) - min(p.z for p in bb)) - 0.306) < 1e-4)
check('library materials only', all(m.name.startswith('LIB_screen_') for o in (o1, o2) for m in o.data.materials))
# seen from the chair side (+y): the viewer's left (+x) must be u = 0, top must be v = 1 (texture upright and unmirrored)
sc.frame_set(45); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
def uv_at(x, z):
    ok, loc, nor, idx, ob, mat = sc.ray_cast(dg, Vector((x, 1.3, z)), Vector((0, -1, 0)))
    if not ok or not ob.name.startswith('screen_'): return None
    me = ob.data; poly = me.polygons[idx]; vs = [ob.matrix_world @ me.vertices[v].co for v in poly.vertices]; w = poly_3d_calc(vs, loc)
    return sum((Vector(me.uv_layers[0].data[li].uv) * w[k] for k, li in enumerate(poly.loop_indices)), Vector((0, 0)))
a, b = uv_at(1.2, 1.1), uv_at(0.8, 0.9)
check('upright and not mirrored from the chair side', a is not None and b is not None and a.x < 0.3 and a.y > 0.7 and b.x > 0.7 and b.y < 0.3, f'{a} {b}')
# a moved host object is refused
mon = next(o for o in envc.all_objects if o.name.split('.')[0] == 'monitor'); mon.location.z += 0.05; bpy.context.view_layer.update()
try: S.build_in_scene(plan, envc, 30, 300); check('moved host refused', False, 'accepted')
except RuntimeError as e: check('moved host refused', 'differ from the record' in str(e), str(e)[:90])
print('ALL PASS' if not fails else f'{fails} FAILED'); sys.exit(1 if fails else 0)

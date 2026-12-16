#!/usr/bin/env python3
"""Blender test for s6/engine/stage6_occlusion.py (needs bpy 5.3). usage: python3 tests/stage6_occlusion/test_occlusion_blender.py
Synthetic scene: clear view passes; a box 0.6 m from the lens covering ~33 % fails; the same box 2 m away passes."""
import sys; import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 's6', 'engine'))
import bpy, stage6_occlusion as OCC
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 540, 960
cd = bpy.data.cameras.new('C'); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.lens = 35
co = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(co); sc.camera = co
co.location = (0, -5, 1.5); co.rotation_euler = (Vector((0, 0, 1.5)) - Vector(co.location)).to_track_quat('-Z', 'Y').to_euler()
co.keyframe_insert('location', frame=0); co.keyframe_insert('rotation_euler', frame=0)
def cube(name, loc, size):
    bpy.ops.mesh.primitive_cube_add(size=size, location=loc); o = bpy.context.active_object; o.name = name; return o
joe = cube('JoeBody', (0, 0, 1.0), 1.0); rig = bpy.data.objects.new('Joe_Rig', None); sc.collection.objects.link(rig); joe.parent = rig
cube('Wall', (0, 3, 1.5), 6)
shots = [dict(id='S00', start=0.0, end=1.0)]
fr = OCC.sample_frames(shots, 30, 30); print('frames', fr)
r = OCC.measure(sc, co, fr, exclude={'Joe_Rig', 'JoeBody'}); v = OCC.verdict(r); c1 = v['PASS']; print('clear:', c1, r[0]['blockers'])
cube('Bookshelf', (0.25, -4.4, 1.5), 0.4)       # 0.6 m in front of the lens, off-centre
r = OCC.measure(sc, co, fr, exclude={'Joe_Rig', 'JoeBody'}); v = OCC.verdict(r); c2 = not v['PASS'] and r[0]['blockers'].get('Bookshelf', 0) > 0.05; print('blocked:', not v['PASS'], r[0]['blockers'])
bpy.data.objects['Bookshelf'].location = (0.25, -3.0, 1.5)   # 2 m away: not a foreground blocker
r = OCC.measure(sc, co, fr, exclude={'Joe_Rig', 'JoeBody'}); v = OCC.verdict(r); c3 = v['PASS']; print('far:', c3, r[0]['blockers']); bpy.data.objects['Bookshelf'].location = (0.25, -3.0, 1.5)
cube('wallpaint_S0', (0.6, -4.6, 1.5), 0.5)     # room shell close to a corner camera: ignored
r = OCC.measure(sc, co, fr, exclude={'Joe_Rig', 'JoeBody'}); v = OCC.verdict(r); c4 = v['PASS']; print('wall shell ignored:', c4, r[0]['blockers'])
ok = c1 and c2 and c3 and c4 and OCC.is_structure('S51_ceiling') and OCC.is_structure('wallpaint_S0') and not OCC.is_structure('bookshelf_board4')
print('ALL PASS' if ok else 'FAILED'); sys.exit(0 if ok else 1)

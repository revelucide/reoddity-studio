#!/usr/bin/env python3
"""Blender check for the face gate's landmarks (read only). usage: python3 -I -B check_face_landmarks_blender.py COMPILED_SCENE.blend [FRAME]
1. moves Joe's rig WITHOUT a scene update (as compile_scene does) and checks the rest landmarks are still taken from the moved rig
2. checks every landmark stays within FACE_ATTACH_MAX of the head bone over the scene, and that the landmark count is sane
Exit code 0 = pass."""
import sys, os
import bpy
from mathutils import Matrix
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 's6', 'engine'))
import stage6_framing as FR
blend = [a for a in sys.argv if a.endswith('.blend')][-1]; frame = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 0
bpy.ops.wm.open_mainfile(filepath=blend); arm = bpy.data.objects['Joe_Rig']; sc = bpy.context.scene
arm.matrix_world = Matrix.Translation((3.0, -2.0, 0.0)) @ arm.matrix_world
rig = FR.face_rig(arm, bpy.data.objects['Face'], bpy.data.objects['Eyes'])
worst = 0.0
for f in range(sc.frame_start, sc.frame_end + 1, 10):
    sc.frame_set(f); fp = FR.face_points(arm, rig)                 # raises if the landmarks leave the head
    head = (arm.matrix_world @ arm.pose.bones[rig['bone']].matrix).translation
    worst = max(worst, max((head - type(head)(p)).length for p in fp['pts']))
ok = 15 <= len(rig['pts']) <= FR.FACE_POINTS and worst < FR.FACE_ATTACH_MAX
print('PASS' if ok else 'FAIL', 'landmarks', len(rig['pts']), 'max distance from head bone %.3f m' % worst); sys.exit(0 if ok else 1)

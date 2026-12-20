# Finger rig tools (MC_01 v3.1 hands)

Run with Blender's Python module: `python3 -I <script>` (bpy). Order used for Joe:
1. `est_hand_geo.py`, `est_fingers.py`, `est_joints.py`, `est_adjust.py`: measure the finger joints from the hand
   mesh, which gives `joints_L.json` (the left hand; the right hand is mirrored).
2. `build_finger_rig.py SRC.blend joints_L.json OUT.blend`: bones, weights, limits, sliders (saves a copy).
3. `make_hand_poses.py RIG.blend OUTDIR`: the 8-pose library (json, meta, blend, glb).
4. `hand_shots.py RIG SPEC OUTDIR` + `pose_sheet.py`: Cycles close-ups and the pose sheet.
5. `regression/regress_bodies.py` -> `regress_render.py` (old rig and new rig) -> `regress_compare.py`.
6. `grip_briefcase_solve.py` -> `grip_briefcase_walk.py`; `grip_controller.py`: grip tests (`grab.py` closes
   fingers onto a prop mesh with a skin margin).

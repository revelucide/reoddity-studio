MC_01 v3 tools (Blender 5.x as Python module). v2 master and accepted scripts are only read.
Build v3 (reproduces the shipped GLB byte-for-byte):
  HEM_RAMP=linear HEM_SIDE_SHAPE=0.15 HEM_SIDE_X=0.14 python3 hem_v3.py Joe_rigged.blend OUT.blend OUT.glb 1.0 1 0
Regression (accepted loco.py run unchanged; scenario injected, reversal 1.3 s):
  loco_run.py scenario_v3.json MC01_v3.glb loco.blend plan.json
  IK_POLE=fk ik_lock.py loco.blend ik.blend lock.json 0 531 Loco_IK
  hem_qc.py ik.blend Loco_IK plan.json hemqc.json          (radial-ray shorts/shirt/hand checks + hem strain)
  loco_checks.py ...                                       (accepted locomotion QA)
Checks: asset_diff.py (v2 vs v3 per mesh), weight_grad.py (transition smoothness), idle_disp.py, strain_frames.py
Views: hem_views.py (front/3-4/side L/side R stills), hem_anim.py (animated hem views)
Report: make_report.py

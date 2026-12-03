# MC_01 Stage 4.1 package (refinements on the approved Stage 4.0 engine; v4.0 frozen separately)
  stage4_narration_timing.py synth | align | force AUDIO TRANSCRIPT OUT [CORRECTIONS] | review AUDIO TIMING PNG TEMPLATE
  stage4_story_analyzer.py -> stage4_performance_planner.py (rules only; scene file = props) [--strict]
  stage4_animation_compiler.py validate | resolve (camera readability on real states) | compile
  engine/stage4_render.py (per-frame state cache), engine/stage4_export_glb.py, stage4_qa.py
Narration in this demo is a synthetic TEST fixture.

# Engine Documentation

The engines are approved code. Stage 6 imports them and never edits them. Frozen manifests are verified at the start of every episode.

| Stage | What it does | Location | Status / manifest |
|---|---|---|---|
| Locomotion + IK | walk/turn/stop on a path, foot-lock IK, checks | project root (`loco.py`, `ik_lock.py`, `loco_checks.py`, …) | accepted · `frozen/accepted_loco.sha256` |
| Stage 1–3B libraries | body and face clips | `stage1_approved/`, `s2/pkg/`, `s3b/pkg/` | see the Joe ANIMATION_LIBRARY and FACE_LIBRARY |
| Stage 4 | narration-driven performance engine: story analysis → plan → compile → camera presets → QA → GLB/MP4 | `s4/` | approved · `frozen/stage4_approved.sha256` |
| Stage 4.1 | real narration timing (synth/align/force/review, corrections), readability-driven camera, gesture selection | `s41/` | approved · `frozen/stage4_1_approved.sha256` |
| Stage 5 | walking-path generator, environment builder, spatial blocking, props, camera integration, scene compiler | `s5/` | approved architecture, frozen · `frozen/stage5_approved.sha256` |
| Stage 5.1 | Warm Studio look-dev (materials, lighting profiles, painterly/haze compositor), resumable EEVEE renderer, visual QA | code locked inside `releases/ENV_WARM_STUDIO_v1.0/code/`; working copies in `s51/` | approved, locked in the release |
| Stage 6 | multi-scene episode engine (state machine, assembler, timeline, captions, audio, render manager, QC) | `s6/engine/` | in production use since EP001; changed by PR with tests → [STAGE_6/STAGE6_REFERENCE.md](STAGE_6/STAGE6_REFERENCE.md) |

## Key interfaces (where to start)
- **Narration timing (4.1):** `python3 -I s41/stage4_narration_timing.py {synth|align|force|review} …`. It produces `timing.json` with per-word confidence (`aligned-validated`, `manual`, `exact-synthetic`, uncertain).
- **Episode run (6):**
  - `python3 -I s6/engine/stage6_episode_runner.py run s6/episodes/<EPID> [--until STAGE]`
  - `… status s6/episodes/<EPID>`
- **Dependency check (6):** `python3 -I s6/engine/stage6_dependency_manager.py` verifies all frozen manifests and the ENV release.

## Runtime environment
- Blender 5.3 (Python module, `python3 -I`), ffmpeg/ffprobe, PIL/numpy, jsonschema, Khronos glTF validator, espeak-ng (synthetic fixtures only).
- EEVEE on Mesa llvmpipe (software OpenGL 4.5), 2 CPU cores.
- **The "EEVEE black render"** of earlier stages was a missing world and lights, not a backend fault (Stage 5.1 Gate C).

Render tools and measured costs: [RENDER_TOOLS/RENDER_TOOLS.md](RENDER_TOOLS/RENDER_TOOLS.md).

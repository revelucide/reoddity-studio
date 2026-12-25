# Stage 6 — Reference

**Status (2026-12-25):** in production use. EP001 was made with it; the owner published its 540×960 preview v15. Finals render at 720×1280 from EP002 on.

## Modules (`s6/engine/`)
| File | Role |
|---|---|
| `stage6_episode_runner.py` | 14-stage restartable state machine, checkpoints, hard PREVIEW_REVIEW gate. Scenes compile side by side (half the CPU cores, 1.5 GB each; override with `REODDITY_JOBS`) |
| `stage6_episode_schema.json` | `episode.json` schema |
| `stage6_episode_planner.py` | script parsing (`## SCENE` markers), 4.1 alignment, anchor policy, scene windows, per-scene 4.1 plans |
| `stage6_directed.py` | the storyboard's own shots, body clips, faces and gaze for a scene |
| `stage6_scene_assembler.py` | staging, Stage 5 blocking, scene plan, compile into the locked look, character fingerprint |
| `stage6_environments.py` + `stage6_environment_registry.json` | approved rooms by name (registry is protected) |
| `stage6_library.py`, `stage6_screen.py`, `stage6_brand.py` | library props, screen graphics, REODDITY mark report |
| `stage6_cast.py` | outfits and other characters in a scene |
| `stage6_hands.py`, `stage6_pose_hold.py`, `stage6_idle.py`, `stage6_dance.py`, `stage6_sleep.py` | v3.1 finger rig and grips, held poses, default idle, approved dance clip, sleeping eyes |
| `stage6_framing.py`, `stage6_lens_gate.py`, `stage6_occlusion.py`, `stage6_caption_safe.py` | camera gates: limb and face cuts, wide lenses, foreground blockers, face clear of captions |
| `stage6_timeline_compiler.py` | episode timeline, cuts, structure-driven SFX cues |
| `stage6_caption_generator.py` | word-by-word captions, fixed bottom box |
| `stage6_audio_mixer.py` | synthesised SFX, two-pass loudness (−14 LUFS, −1.5 dBTP) |
| `stage6_render_manager.py` | per-frame EEVEE renders, content-keyed cache, 50-frame process chunks, machine-wide lock, BT.709 assembly |
| `stage6_qc.py` | scene and episode QC (face limits, continuity, camera, media, audio) |
| `stage6_dependency_manager.py` | release verification, hashing, stage keys |

## Tests
`bash tools/run_tests.sh` runs every automated test in seconds. `--regression` also builds the EP_BENCH test episode through technical QC (about 4 min). GitHub runs both on every pull request (`.github/workflows/tests.yml`).

## Gates the engine enforces
- **Duration:** narration 35–65 s, or an owner-made `approvals/duration_exception.json`; script and spec scenes must agree.
- **Assets:** all frozen manifests and the ENV release; textures must resolve.
- **Anchors:** mandatory anchors (punchlines + *emphasis*) must be word-level validated for the final.
- **Locomotion, face, camera, continuity:** limits in [QUALITY_CONTROL.md](../../DOCUMENTATION/QUALITY_CONTROL.md).
- **Look:** must equal the locked release.
- **Captions, audio and media:** QC.
- **Preview approval:** must name the exact preview SHA-256.

## Evidence (`s6/`)
`STAGE6_LIMITATIONS.md` (current limits). `STAGE6_QA_REPORT.md` and `STAGE6_RECOVERY_TEST_REPORT.md` are records of the 2026-11-30 validation and are not updated.

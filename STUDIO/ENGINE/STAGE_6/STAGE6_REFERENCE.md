# Stage 6 — Reference

**Status (2026-11-30):** built and validated on engineering fixtures only. It stopped at the input gate. **No episode has been accepted.** The native final (Gates I/J) has never run.

## Modules (`s6/engine/`)
| File | Role |
|---|---|
| `stage6_episode_runner.py` | 14-stage restartable state machine, checkpoints, hard PREVIEW_REVIEW gate |
| `stage6_episode_schema.json` | `episode.json` schema (scenes, marks, legs, inserts, punchlines, render tiers, captions, audio) |
| `stage6_episode_planner.py` | script parsing (`## SCENE` markers), 4.1 alignment, anchor policy, scene windows, per-scene 4.1 plans |
| `stage6_scene_assembler.py` | staging (relinked release copies), Stage 5 blocking, generalised scene plan, prop inserts, compile into the locked look, character fingerprint |
| `stage6_timeline_compiler.py` | episode timeline, cuts, structure-driven SFX cues |
| `stage6_caption_generator.py` | word-by-word ASS captions, pixel-measured wrapping, face-aware placement, markup QC |
| `stage6_audio_mixer.py` | original synthesised SFX, two-pass loudness (−14 LUFS, −1.5 dBTP), no music bundled |
| `stage6_render_manager.py` | per-frame EEVEE renders, content-keyed cache, 100-frame process chunks, machine-wide lock |
| `stage6_qc.py` | scene and episode QC (face limits, continuity, camera, media, audio) |
| `stage6_dependency_manager.py` | release verification, hashing, stage keys |

## Evidence and docs (`s6/`)
- `STAGE6_QA_REPORT.md`
- `STAGE6_LIMITATIONS.md`
- `STAGE6_RECOVERY_TEST_REPORT.md`
- `STAGE6_MASTER_HASH_CHECK.json`
- `STAGE6_PRODUCTION_MANIFEST.json`
- `MC01_STAGE6_PACKAGE.zip` (SHA-256 `a0f8cc819b505bdb…`, see `asset_inventory.json`)
- Fixture episodes: `s6/episodes/EP000_FIXTURE` (proposed script, synthetic voice; preview rendered), `EP000_ALT`, `EP000_DETCHECK`.

## Gates the engine enforces
- **Duration:** narration 35–65 s; script and spec scenes must agree.
- **Assets:** all frozen manifests and the ENV release; textures must resolve.
- **Anchors:** mandatory anchors (punchlines + *emphasis*) must be word-level validated for the final.
- **Locomotion:** take checks.
- **Face:** limits.
- **Camera and continuity:** short shots, stray frames, readability.
- **Look:** must equal the locked release.
- **Captions:** markup and width.
- **Audio and media:** QC.
- **Preview approval:** must name the exact preview SHA-256.

## Known limitations relevant to EP001
- The duration gate rejects 87.43 s (Q1).
- The mixer assumes clean narration (BGM decision, Q3).
- Steps not yet automated: storyboard approval, new-asset approval, representative-shot review.
- No hand–prop interaction.
- Native final about 42 s/frame.

# MC_01 v3 — Upper-Body Stage 2 (Comedic Performance) — candidate for approval

| File | What |
|---|---|
| `MC01_v3_UB_stage2_review_reel.mp4` | Every clip on the real rig, labelled, 540×960 at 30 fps (24 presets, 5 combinations, 4 walking tests) |
| `MC01_v3_UB_stage2_performance_test.mp4` | 13.6 s continuous test: 4 gestures chained over idle breathing |
| `MC01_v3_UB_stage2_contact_sheet.png` | Key pose of every preset |
| `MC01_v3_UB_stage2_clips.glb` | 33 named clips on the unchanged MC_01 v3 mesh/skeleton |
| `MC01_v3_UB_stage2.blend` | Editable file: a copy of the master plus the 33 actions (one NLA track each) |
| `stage2_clips_meta.json` | Per clip: layer, bone mask, walk compatibility, how to blend |
| `stage2_presets.json` / `stage2_seeds.json` | Preset definitions (data) / explicit seeds |
| `stage2_generator.py` + `scripts/` | Deterministic generator, QA, export, playback check, reel tools |
| `STAGE2_QA_REPORT.md`, `STAGE2_LIMITATIONS.md`, `STAGE2_ASSET_HASHES.json`, `qa/` | Executed results and evidence |

Rebuild: `scripts/gate.sh all OUTDIR` (generate → accepted `ik_lock.py` → QA), then `scripts/stage2_export.py`.
The scripts use the studio paths under `/home/claude/work` and import the approved Stage 1 library read-only.
Stage 2 is not promoted: masters, Stage 1 and locomotion are untouched.

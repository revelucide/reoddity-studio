# reoddity-studio

Source of truth for the Joe (MC_01) reel studio: engines, configs, frozen manifests and documentation in git;
approved binaries as immutable GitHub Release bundles, locked by SHA-256 in `assets.lock.json`.

| Bundle | Contents |
|---|---|
| `MC01_v3-T2` | Joe master (rigged GLB, textures), v3 IK take, face candidate blend |
| `ANIM_LIBS_v1` | Stage 1/2 upper-body and Stage 3B face libraries |
| `ENGINES_FROZEN_v1` | Stage 4, 4.1 and 5 frozen engine binaries |
| `REFERENCE_MEDIA_v1` | Approved reference reels and stills |
| `ENV_WARM_STUDIO_v1.0` | Released Warm Studio environment (original locked zip) |

**Restore:** clone to `/home/claude/work`, then `bash tools/restore.sh`. **Verify:** `python3 tools/verify.py`. **Test:** `bash tools/run_tests.sh` (add `--regression` to build the test episode too).
Start with `STUDIO/MASTER_CONTEXT.md`. Claude rules: `CLAUDE.md`.

# ENV_WARM_STUDIO_v1.0 — QA Report

**Status: RELEASED & LOCKED (2026-11-24).** Approved by the user. Immutable: changes need a new version (v1.1+) and separate approval.

| Check | Result |
|---|---|
| Integrity: MC_01 v3 masters, 7 frozen manifests, final MP4, 891 frames, both scenes, style profile | PASS (unchanged) |
| Release copies identical to approved sources (980 files) | PASS (SHA-256 verified at copy) |
| Stage 5 dependencies vs frozen `stage5_approved.sha256` | PASS |
| Environment textures referenced by both scenes | 39/39 included |
| Final render technical QC (frames, 540×960, 30 fps, audio, no black frames, no flicker, decode) | PASS |
| Saturation, global p99 (HSV S, encoded sRGB, every pixel of 891 frames) | **0.5625 ≤ 0.62: PASS** |
| Saturation, designated accents (verified object masks, 19 objects) | **0.840 > 0.75: FAIL vs limit. PASS under approved exception EXC-S51-ACCENT-001** |

## Saturation history (preserved, not rewritten)
1. Original per-frame whole-image p99: 0.740, with 232 frames > 0.62. Did not pass the original cap. (`qc/audit_history/`)
2. Policy 1.0.0, accent gate with verified masks: 0.840 > 0.75, **FAIL**. (`qc/STAGE5_1_SATURATION_QC_v2_RESULT_policy1.0.0_FAIL.json`)
3. Policy 1.1.0 adds the user-approved artistic exception EXC-S51-ACCENT-001 (shadowed faces of the terracotta treadmill rails, shots S02, S03 and S05).
   - The 0.75 limit is unchanged.
   - The exception is bound to these exact frame, scene and mask hashes, up to 0.840.
   - Any new render is measured against 0.75 again.
   - Negative tests confirmed it does not apply to changed evidence.

## Accepted limitations
- Satin mirror (no true reflections).
- Slight faceting on the exercise ball.
- Subtle painterly pass.
- Sign-board accent mask covers the whole board, not only the red lettering.
- The terracotta band painted in the wall shader is unregistered and counted in the global metric only.
- The approved .blend files hold absolute working-folder texture paths (see `RELINK_TEXTURES.md`).
- Stage 4.1 timing-label discrepancy remains documented and unchanged.

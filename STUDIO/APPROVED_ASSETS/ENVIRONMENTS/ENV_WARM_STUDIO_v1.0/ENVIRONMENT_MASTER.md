# ENV_WARM_STUDIO_v1.0 — Environment Master

**Status:** approved · released 2026-11-24 · **locked** · read-only by default. Changes require a new version (v1.1+) and separate approval.

| Item | Location | Verified 2026-12-02 |
|---|---|---|
| Release folder | `releases/ENV_WARM_STUDIO_v1.0/` (folder permissions `dr-xr-xr-x`) | 983/983 files match the manifest |
| Release archive | `releases/ENV_WARM_STUDIO_v1.0.zip` | SHA-256 `95fd68eb044002898878922209eeac5b053c9d9083720eb9d62bb74138a30485` |
| Manifest | `releases/ENV_WARM_STUDIO_v1.0_manifest.json` (also inside the folder) | ✅ |
| QA report | `releases/ENV_WARM_STUDIO_v1.0_QA_REPORT.md` | ✅ |

## Contents (by role, from the manifest)
| Content | Count | Where |
|---|---|---|
| Gym scene (approved GymDay scene) | 1 | `scenes/MC01_STAGE5_1_GymDay.blend` |
| Office scene | 1 | `scenes/MC01_STAGE5_1_Office.blend` |
| Look-dev reports | 2 | `scenes/*_lookdev.json` |
| Style profile "Warm Studio" | 1 | `style/environment_style_profile.json` |
| Scripts (look-dev, materials, lighting, render, QC) | 7 | `code/` |
| Textures | **41 packaged, 39 referenced** | `textures/stage5` (35), `textures/stage5_1` (6). See [TEXTURE_MANIFEST.md](TEXTURE_MANIFEST.md) |
| Frozen Stage 5 source (dependencies) | 7 | `dependencies/stage5/` (ENV_gym/ENV_office JSON + blend, asset registry, painter, environment builder; verified against `frozen/stage5_approved.sha256` at release) |
| QC and audit data | 16 + 12 history | `qc/`, `qc/audit_history/`, `qc/stage5_1_reports/` |
| Accent masks | 892 | `qc/masks/accent_v1/` (891 frames + `mask_manifest.json`) |
| Registry, relink note, release docs | 3 | `registry/`, `RELINK_TEXTURES.md`, the QA report |

## Joe is NOT part of this package
- Joe's master files and textures are maintained separately as **MC_01 v3 (T2)** and are referenced, not copied.
- The two scene `.blend` files embed a Joe *instance*, because the approved GymDay scene contains him. That instance is not a Joe master.
- **Never merge Joe and Warm Studio into one replaceable package.**

## Texture paths
- The scenes still point at the original working folders, because re-saving them would break their hashes.
- Every environment texture they use is packaged with an identical name and hash. Read `RELINK_TEXTURES.md` and [TEXTURE_MANIFEST.md](TEXTURE_MANIFEST.md) **before** assuming anything is missing. Never recreate a texture.
- Stage 6 already stages relinked episode-local copies and verifies every texture resolves.

## Look (style profile)
- **Palette:** warm cream, teal wainscot, terracotta trim, charcoal equipment, mustard focal accent.
- **Lighting:** EEVEE with sun + area keys + cool rim, AgX colour management. Lighting profiles `gym_daylight` and `office_warm`.
- **Painterly and haze:** an environment-only Kuwahara painterly pass and depth haze, masked off Joe with Cryptomatte.
- **Validated render:** 540×960 at 6 samples; about 17–21 s/frame on the cloud CPU.

## QC status and the narrow exception
- **Global saturation p99 = 0.5625 ≤ 0.62: PASS.**
- **Designated-accent p99 = 0.840 > 0.75:** FAIL vs the limit, **PASS only under approved exception EXC-S51-ACCENT-001**. The exception is bound to the exact approved GymDay frames, scene and mask hashes.
- **The 0.75 policy still applies to all new content.** The exception is never a general rule.
- Original failures, the 0.51/0.721 reporting correction and the full audit history are preserved. See [QC_RECORDS/QC_INDEX.md](QC_RECORDS/QC_INDEX.md).

## GymDay Stage 5.1: approved final reference (unchanged)
| Property | Value (verified with ffprobe) |
|---|---|
| File | `s51/out/MC01_STAGE5_1_GymDay_Refined.mp4` |
| SHA-256 | `93b98142130d5d31446fc9023ae8045a80c5a38102a3e582c2d1b4b9b9e5175f` (matches the release manifest) |
| Video | H.264, **540 × 960, 30 fps, 891 frames, 29.7 s** |
| Audio | AAC **mono** (Stage 5 narration track) |

## Known accepted limitations
- Satin mirror (no ray-traced reflections).
- Slight faceting on the exercise ball.
- Subtle painterly pass.
- The sign-board accent mask covers the whole board.
- The terracotta band painted into the wall shader is unregistered and counts only in the global metric.
- Absolute working-folder texture paths inside the `.blend` files.

## Finding (2026-12-02): stray Python cache inside the locked release
`releases/ENV_WARM_STUDIO_v1.0/code/__pycache__/` holds 2 `.pyc` files. Stage 6 created them on 2026-11-29 when it imported the release's lighting and material code.
- All 983 manifest files are unchanged and verify. The folder is an **unlisted addition**, not a modification.
- Not deleted (this task may not delete files).
- Proposed fix, needs your OK: delete that cache folder, and make Stage 6 import release code with bytecode writing disabled (`PYTHONDONTWRITEBYTECODE` / `sys.dont_write_bytecode`). That is a Stage 6 engine change (Q12).

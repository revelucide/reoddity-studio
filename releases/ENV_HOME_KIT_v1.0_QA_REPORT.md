# ENV_HOME_KIT v1.0 — QA report (release copy)

Release: GitHub release `ENV_HOME_KIT_v1.0`, asset `ENV_HOME_KIT_v1.0.zip` (SHA-256 `69200bba2cffcc455f9ccd68677ea246005edb02f81790f3f279844f2547d067`).
Package manifest: `releases/ENV_HOME_KIT_v1.0_manifest.json` (SHA-256 `70a0bf9ab895f66f97135ec2be095b4669501b017418bb9682640f566208f213`).
Verified with `main` `2bf8ccaa551dca56a407e58a4058ec5f0a68105c` (2026-12-08 re-run: four rooms camera + technical QC PASS, gym/office cameras identical to PR #8).
Owner: release publication authorized 2026-12-08. Stage 6 registration NOT yet authorized; the registry records stay `pending-owner-approval` until then.

The candidate QC report follows unchanged.

---

# ENV_HOME_KIT v1.0 candidate — QC report

- **Date:** 2026-12-06.
- **Where run:** sandbox only. A git worktree was bind-mounted over the studio root, and the package was registered in the sandbox copy of the registry with a `TEST HARNESS` approval that is not an owner approval and is never committed.
- **Engine:** merged `main` `349761d` plus the face-gate branch (PR #9, `eab2ba3`). The package was also loaded under the committed registry, which refuses it.
- **Package:** manifest SHA-256 `70a0bf9ab895f66f97135ec2be095b4669501b017418bb9682640f566208f213` (81 files).
- **Visual approval:** none claimed. All evidence is for owner review.

## Package
| Check | Result | Evidence |
|---|---|---|
| Manifest: 81 files present, SHA-256 match, nothing unlisted, no `*.blend1` | PASS | `qc/validate_v1.json` |
| One scene per room file, collection `ENV_hk_<room>`, 30 fps | PASS (4/4) | `qc/validate_v1.json` |
| No suffixed lights or worlds; all lights `HK_` | PASS. Renamed: kitchen 9, bedroom 8, office 7, living 0 | `qc/build_logs/*.json` |
| Textures resolve inside the package | PASS | `qc/validate_v1.json` |
| Env JSON: Stage 6 keys, `marks` inside the walkable area, known assets, style key | PASS (4/4) | `qc/validate_v1.json` |
| Room content vs v0.1 (objects, transforms, meshes, materials, lights, world) | PASS. Only intended differences: 24→30 fps; bedroom window image day→evening, plus its material name | `qc/validate_v1.json` |
| Rebuild determinism | PASS for content (full digest equal across independent builds, including the pipeline-tested build). File bytes vary by Blender's node-tree memory addresses, as they also do when re-saving Warm Studio | `qc/validate_v1.json` |
| Registry assets all `quarantined-candidate` | PASS | `qc/validate_v1.json` |

## Loader and gates (`qc/loader_checks_v1.json`)
| Case | Result |
|---|---|
| Committed registry, `home_bedroom` | Refused: not registered |
| `STAGE6_REGISTRY_RECORD_DRAFT.json` as written | Refused: not approved-locked |
| Test-approved record, intact package | Loads; full verification PASS |
| Wrong pinned manifest hash | Refused |
| Tampered `textures/hk_window_evening.png` | Package verification FAIL, so ASSET_RESOLUTION refuses (file restored) |

## Pipeline (EP_HOMEKIT_V1: four rooms with the package staging)
| Room | Camera QC | Hand gate | Face gate | Elbow/shoulder (reported only) | Joe | Technical QC |
|---|---|---|---|---|---|---|
| Living | PASS | PASS; transits 4, 3, 4 f | PASS | 253 f (waist-up shot) | contact clean, fingerprint unchanged, head in frame 100% | PASS |
| Kitchen | PASS | PASS; transits 1, 6 f | PASS | 22 f | same | PASS |
| Bedroom | PASS | PASS | PASS | 188 f (waist-up shot) | same | PASS |
| Office | PASS | PASS; transit 2 f | PASS | 102 f | same | PASS |

**Contact (all rooms):** 0 collisions, ground penetration −2.6 mm, float ≤ 3.9 mm, slip 3.25 mm, 0 knee flips. Face checks pass.

**Look and timing:**
- The look signature equals the package in all 7 categories.
- Timeline is 30 fps, 1,387 frames.
- Package, staged and compiled scenes are all 30 fps.

**Repeat assembly (EP_HOMEKIT_V1_REPEAT):** animation diff 0.0; cameras and looks identical.

**Final package bytes (EP_HOMEKIT_V1_FINAL):** PASS; cameras and looks identical to the tested build.

**Switching (EP_MIX_V1, office → home living → gym):** technical QC PASS. Office and gym contain only `S51_` lights and materials; home living only `HK_`.

**Gym/office regression (EP_BENCH, face-gate branch):**
- Technical QC PASS, no face cuts.
- Cameras identical to the approved PR #8 cameras.
- 6 final-tier frames pixel-identical to the approved PR #8 renders.

## Bedroom staging
- **Staging:** mirrored walk (east → west), stopping at `bedroom_hero` (−1.27, −1.5) facing −15°.
- **Waist-up shot (S02):** gets one whole-shot reframe (focal length ×1.30, pan +0.08, tilt +0.12) that clears all 176 hand- or face-cut frames.
- **Renders:** f30–f350 show the face fully in frame and no hand cut (`previews/bedroom_staging_v1.png`, with landmark overlays).
- **Remaining visible item:** at f300 the frame edge crosses near the elbow; it is reported, not gated.
- **Dependency:** this staging relies on the face gate. Merged `main` (no face gate) picks a different reframe for the same shot, which cuts the face at the right edge (release audit).

## Evidence
| File | Contents |
|---|---|
| `previews/rooms_overview_v1.png` | Overview of each room (package cameras) |
| `previews/rooms_wide_medium_close_v1.png` | 9:16 wide / medium (empty room) / close (Joe, Stage 6) for each room |
| `previews/bedroom_window_day_vs_evening.png` | v0.1 vs v1.0 window under the evening rig, plus both textures |
| `previews/bedroom_staging_v1.png` | Every bedroom shot, with face landmarks and arm joints overlaid |
| `qc/evidence/` | Scene and technical QC for every run; compile reports; full-resolution renders (Joe frames, room views, window views, gym/office frames compared with PR #8) |
| `qc/tests/` | Sandbox overlay, render tool, fixture episodes |

## Known limitations (not package defects)
- **Elbow cuts** are reported, not gated: the `waist_up` preset frames near elbow height (PR #8 owner decision, still open).
- **Joe's shirt collar** shows a jagged white patch in profile close-ups in every environment. It belongs to the protected character asset and was not touched.
- **Blender writes live memory addresses** in node-tree blocks, so byte-identical rebuilds cannot be guaranteed; content identity is verified instead.

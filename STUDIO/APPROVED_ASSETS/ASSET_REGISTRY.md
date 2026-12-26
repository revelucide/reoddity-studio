# Asset Registry — central inventory

Built 2026-12-02 from a read-only inspection of `/home/claude/work`. Checksums are SHA-256 computed from the files on disk and compared with their source manifests.
Every manifest-backed file verified, 0 mismatches (full per-file list: [`asset_inventory.json`](asset_inventory.json); per-package lists: Joe and Warm Studio `PROTECTED_FILES.md`).
Status words: **Approved / Released / Frozen / Accepted** (with evidence), **Candidate**, **Superseded**, **UNKNOWN / NOT VERIFIED**.

| Asset ID | Asset name | Category | Version | Status | Actual location | Checksum | Dependencies | Approval evidence | Restrictions |
|---|---|---|---|---|---|---|---|---|---|
| JOE-MASTER-BLEND | MC01_v3_Joe_rigged.blend | Character (master) | v3 (T2 hem) | Approved, immutable | `MC01_v3/MC01_v3_Joe_rigged.blend` | `9075078f90279dfd34b6fb310410c8a194e4a7751a4dd732e53cb558ffe3e5c7` | 20 textures in MC01_v3/textures | frozen/mc01_v3_master.sha256; v3 validation report; project notes | No change of any kind; work on copies |
| JOE-MASTER-GLB | MC01_v3_Joe_rigged.glb | Character (master) | v3 (T2 hem) | Approved, immutable | `MC01_v3/MC01_v3_Joe_rigged.glb` | `51fba7adb697c30d59b220871552285ff96e97b9972855dcb3a05f816bf001de` | embedded textures | frozen/mc01_v3_master.sha256 | No change |
| JOE-MASTER-FBX | MC01_v3_Joe_rigged.fbx | Character (master) | v3 (T2 hem) | Approved, immutable | `MC01_v3/MC01_v3_Joe_rigged.fbx` | `a26756b0ca5c123aa55375b0b7d02732a3b6660cc8fc0a49bbffddc5621febcf` | MC01_v3/textures | frozen/mc01_v3_master.sha256 | No change |
| JOE-TEX | MC01_v3/textures (20 files) | Texture set | v3 (= original upload) | Approved (part of master); no frozen manifest | `MC01_v3/textures/` | per file: Joe PROTECTED_FILES.md (computed 2026-12-02) | master .blend/.fbx | byte-identical to the original upload | Never recreate or replace |
| JOE-RIG | Joe_Rig (22 mixamorig bones) | Rig | v3 | Approved | `inside the master files` | (see master) | — | RIG_SPECIFICATION.md (read from master 2026-12-02) | No bones added/removed/renamed; no weight change |
| JOE-V2-BASELINE | Joe_rigged_v2.zip (= out3/Joe_rigged.*) | Character (baseline) | v2 | Accepted baseline, superseded as master | `Joe_rigged_v2.zip; out3/` | `ca0ce44199f01df813d11b047d1faad7c74c0643606071ed94a5ef3f8f37591a` | IK scripts | frozen/approved.sha256 (out3 files); IK_TEST_REPORT.md | Historical; do not use as master |
| JOE-V1-BASELINE | Joe_rigged_optimized.zip (= out/Joe_rigged.*) | Character (baseline) | v1 (optimised) | Superseded | `Joe_rigged_optimized.zip; out/` | `36bbb8f98a6a859cd6685978f88cf0f973b4ec42382918f43976cb4ee7dcbb5e` | — | none (history only) | Historical |
| JOE-SOURCE | joe-realistic-human-3d-model.zip | Source model (upload) | original | Source, not a production asset | `/mnt/user-data/uploads/joe-realistic-human-3d-model.zip` | `e74b941ac4dd9bc600fc44488c390787e5e3cd76cb7de7eedf234e68a9fe23c1` | — | your upload | Keep unmodified |
| YUNA-MASTER | Yuna_V4_1_MASTER.blend, Yuna_V4_1_FINAL.blend, Yuna_V4_1.glb | Character (static master) | V4.1 | Approved, immutable; modeling complete, no rig | project file storage `characters/yuna/approved/` (not in the repository) | [Yuna PROTECTED_FILES.md](CHARACTERS/YUNA/PROTECTED_FILES.md) | textures packed in the .blend files | [Yuna approval log](CHARACTERS/YUNA/APPROVAL_RECORDS/APPROVAL_LOG.md) (2026-12-23) | No change; work on copies; no rigging or animation yet; not usable in episodes |
| LOCO-IK | loco.py, ik_lock.py, loco_checks.py, loco_export.py, rsetup_loco.py, corr.py, fp_lib.py, hem_candidate.py, thigh.py | Locomotion + IK | accepted | Accepted, immutable | `project root` | frozen/accepted_loco.sha256 (9 files, verified) | MC_01 v3 | frozen manifest; v3 report §20 | No edits |
| ANIM-S1 | MC01_v3_UB_stage1_clips.{blend,glb,json} + tooling | Animation library | Stage 1 | Approved (Nov 2026) | `stage1_approved/` | frozen/stage1_approved.sha256 (15 files, verified) | MC_01 v3 | frozen manifest; project notes | Immutable |
| ANIM-S2 | MC01_v3_UB_stage2.blend, _clips.glb, meta, presets, seeds | Animation library | Stage 2 (33 clips) | Approved per briefs (README says candidate; Q8) | `s2/pkg/` | s2/pkg/STAGE2_ASSET_HASHES.json (47/47 verified); no frozen manifest | Stage 1, MC_01 v3 | Stage 4–6 briefs | Immutable |
| ANIM-S3B | MC01_v3_FACE_s3b_library.blend, _clips.glb, expressions, meta | Face library | Stage 3B (23 clips, 34 keys) | Approved per briefs (manifest named candidate; Q8) | `s3b/pkg/` | s3b/pkg/STAGE3B_ASSET_HASHES.json (35/35 verified) | face candidate s3b | Stage 5.1/6 briefs | Immutable; no lip-sync keys |
| FACE-CAND-S3B | MC01_v3_FACE_CANDIDATE_s3b.blend | Face shape-key carrier | s3b | Approved per briefs (named candidate; Q8) | `s3b/pkg/candidate/MC01_v3_FACE_CANDIDATE_s3b.blend` | `8d15120a3acf1a37946e1783f6455f12b0b3f184490823c18cfe58cfc46034d3` | MC_01 v3 body | frozen/stage3b_candidate.sha256 | Not a new master; v4-Face not authorised |
| FACE-CAND-S3A | MC01_v3_FACE_CANDIDATE_s3a.blend | Face candidate | s3a | Approved feasibility (22 Nov 2026); superseded by 3B? | `s3/pkg/candidate/MC01_v3_FACE_CANDIDATE_s3a.blend` | `2411d9e7fa625e7b6fbd3dda7834b48fa9b1491795d002b09e32c8cc0d296a93` | — | frozen/stage3a_candidate.sha256; project notes | Historical (Q11) |
| ENG-S4 | Stage 4 performance engine | Engine | 4.0 | Approved | `s4/` | frozen/stage4_approved.sha256 (24 files, verified) | Stages 1–3B | frozen manifest | Do not rebuild |
| ENG-S41 | Stage 4.1 timing/camera/performance | Engine | 4.1 | Approved | `s41/` | frozen/stage4_1_approved.sha256 (69 files, verified) | Stage 4 | frozen manifest | Do not rebuild |
| ENG-S5 | Stage 5 scene/environment engine + walking paths | Engine | 5.0 | Approved architecture, frozen | `s5/` | frozen/stage5_approved.sha256 (98 files, verified) | 4.1, locomotion | frozen manifest; Stage 5.1 brief | Do not rebuild |
| ENV-WS-1.0 | ENV_WARM_STUDIO_v1.0 (folder) | Environment release | 1.0.0 | Approved, released, locked | `releases/ENV_WARM_STUDIO_v1.0/` | manifest: 983/983 files verified | Stage 5 deps (inside), MC_01 v3 (referenced, not copied) | release manifest (2026-11-24) | Read-only; changes = new version |
| ENV-WS-1.0-ZIP | ENV_WARM_STUDIO_v1.0.zip | Environment release archive | 1.0.0 | Released, locked | `releases/ENV_WARM_STUDIO_v1.0.zip` | `95fd68eb044002898878922209eeac5b053c9d9083720eb9d62bb74138a30485` | — | computed; matches Stage 5.1 release record | Read-only |
| ENV-WS-MANIFEST | ENV_WARM_STUDIO_v1.0_manifest.json | Release manifest | 1.0.0 | Released | `releases/ENV_WARM_STUDIO_v1.0_manifest.json` | `14b26531612b6209b3d70ef7988dd2dc6744b3ef706daaa023a7e5096ae765d2` | — | release | Read-only |
| ENV-TRAIN-CARRIAGE-1.1 | ENV_TRAIN_CARRIAGE_v1.1 | Environment | 1.1.0 | Candidate (pending owner approval) | `library/environments/ENV_TRAIN_CARRIAGE_v1.1/` | manifest `b116f69d74147b72c15c0e99ee4b0144d666053e1cac4b834a45d16eab0bc9bf` | Warm Studio look code | ENVIRONMENTS/ENV_TRAIN_CARRIAGE_v1.1/APPROVAL_RECORDS/APPROVAL_LOG.md | Read-only; changes = new version |
| ENV-CITY-STREET-1.1 | ENV_CITY_STREET_v1.1 | Environment | 1.1.0 | Candidate (pending owner approval) | `library/environments/ENV_CITY_STREET_v1.1/` | manifest `0f826559241d6d3e789a491d15ac296e14c0d32c4b6ee1cbb568b589351bde99` | Warm Studio look code | ENVIRONMENTS/ENV_CITY_STREET_v1.1/APPROVAL_RECORDS/APPROVAL_LOG.md | Read-only; changes = new version |
| ENV-CORNER-STORE-1.1 | ENV_CORNER_STORE_v1.1 | Environment | 1.1.0 | Candidate (pending owner approval) | `library/environments/ENV_CORNER_STORE_v1.1/` | manifest `00ff9c38baaa6cbb770e811912f214abae56a3944d9cc4e19fd6d923dcf40dad` | Warm Studio look code | ENVIRONMENTS/ENV_CORNER_STORE_v1.1/APPROVAL_RECORDS/APPROVAL_LOG.md | Read-only; changes = new version |
| GYMDAY-5.1-MP4 | MC01_STAGE5_1_GymDay_Refined.mp4 | Approved reference video | 5.1 | Approved final (540×960, 30 fps, 891 f, 29.7 s) | `s51/out/MC01_STAGE5_1_GymDay_Refined.mp4` | `93b98142130d5d31446fc9023ae8045a80c5a38102a3e582c2d1b4b9b9e5175f` | release gym scene | release manifest final_video hash (matches) | Unchanged forever |
| ENG-S6 | Stage 6 episode engine | Engine | dev (2026-11-30) | In production use: EP001 was made with it (the owner published its preview v15) | `s6/engine/` | git history; `tools/run_tests.sh` | Stages 4–5.1, ENV release | Stage 6 brief; STAGE6_QA_REPORT.md | Changed by PR with tests |
| REO-NPC-PACK | REO_NPC_01 to REO_NPC_20 | Character (background) | 1.1.0 | Approved (all 20 rigged and castable) | `library/characters/REO_NPC_NN/` | per file: `library/characters/library_characters.json` | none | CHARACTERS/REO_NPC_PACK/APPROVAL_RECORDS/APPROVAL_LOG.md | Usage rights unverified; changes = new version |

## Reference media
10 curated review and approval visuals (Stage 1/2/3B reels, v3 hem and walk evidence, GymDay final, Warm Studio sheets) with checksums: [`REFERENCE_MEDIA.md`](REFERENCE_MEDIA.md). Working frames and per-clip segments are deliberately not catalogued.

## Not verified / not found (2026-12-02)
| Item | Status |
|---|---|
| EP001 "What If Every Day Lasted 48 Hours?": narration (87.43 s, with BGM), script, storyboard | **NOT FOUND** in the cloud workspace; your PC was not connected (bridge error). Location UNKNOWN |
| Graphics/explainer-card package | **None exists** (no approved graphics asset) |
| Props beyond the Warm Studio gym/office sets | None approved; Stage 5 prototypes are in `s5/stage5_asset_registry.json` (quarantined candidates, now locked inside the release as dependencies) |
| Music/SFX libraries | None approved. Stage 6 synthesises original SFX at runtime; no music bundled |

## Adding environments or characters
New entries come only from a released, owner-approved package. Process (approved 2026-12-04):
[NEW_ENVIRONMENT_PLAYBOOK.md](../DOCUMENTATION/NEW_ENVIRONMENT_PLAYBOOK.md) · [NEW_CHARACTER_PLAYBOOK.md](../DOCUMENTATION/NEW_CHARACTER_PLAYBOOK.md).
Candidates are never listed here as approved.

## Ambiguities flagged (not resolved)
- **"Joe_rigged.glb"** names three different files (`out/`, `out2/`, `out3/`). The frozen v2 baseline is `out3/` (Q9).
- **`cand/Joe_rigged_v3cand.*` and `pkg_loco/candidate/Joe_rigged_v3cand.glb`** are an earlier v3 trial. Their hashes differ from the master, so they are **not** the T2 master.
- **Duplicate master copies:** `pkg_v3/MC01_v3_candidate/` = `MC01_v3/` (identical hashes) and `MC01_v3_candidate_package.zip` (contains the same). No conflict.
- **Stage 4 package** exists twice: `s4/out/` and `frozen/stage4_approved/` (identical hash `d0c79f9d…`).
- **Stage 2 count:** 33 clips = 24 comedic presets + 5 combinations + 4 walking tests (your brief counts the 24 presets).
- **Warm Studio textures:** 41 packaged, 39 referenced (2 superseded Stage 5 posters).
- **"Joe is not in the environment package"** is true for his master files and textures. The two approved scene `.blend` files in the release embed a Joe *instance* (the GymDay reference).
- **Stage 2 and 3B approval labels** (Q8).
- **The 'Wellness Week' EP001 proposal** (removed from the repository 2026-12-25; still in git history) was **not** your EP001. It was an engine test fixture, superseded by your EP001 "What If Every Day Lasted 48 Hours?"
- **Locked release contains an unlisted `code/__pycache__/`** (2 `.pyc` files, created by Stage 6 on 2026-11-29). All manifest files are intact. Proposed fix awaits approval (Q12).
- **Locked release contains an unlisted empty file `scenes/x`** (0 bytes, dated 2026-11-24 21:20). It is not in the manifest or the release zip. Left untouched (Q13).
- **Joe's rigging scripts** (`rig.py`, `fix_legs.py`, `fix_sleeves.py`, `finalize.py`, 2026-11-21) are kept in [`CHARACTERS/MC_01_JOE/rigging_history/`](CHARACTERS/MC_01_JOE/rigging_history/) as history, in no frozen manifest. Whether they reproduce v1 exactly is unverified (Q14).

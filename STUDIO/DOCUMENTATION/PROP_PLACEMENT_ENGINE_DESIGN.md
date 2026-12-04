# Prop Placement: Minimal Engine Design (proposal)

> **Status: PROPOSED design for owner review (2026-12-04). Not approved, not implemented, not tested.** Documentation only.
> No engine, builder, asset or policy has changed. Implementation needs the owner's explicit approval, as a new Stage 6
> version with its own QA.
> Related: [EP001_ENGINE_REQUIREMENTS.md](EP001_ENGINE_REQUIREMENTS.md) · `ASSET_BREADTH_GAP_ANALYSIS.md` (PR #5, unmerged) ·
> [NEW_ENVIRONMENT_PLAYBOOK.md](NEW_ENVIRONMENT_PLAYBOOK.md) · [STAGE6_REFERENCE.md](../ENGINE/STAGE_6/STAGE6_REFERENCE.md)

Tags: **[VERIFIED]** (path and symbol cited) · **[RECOMMENDED]** (proposal) · **[UNCONFIRMED]** · **[USER DECISION]**.
Nothing tagged [RECOMMENDED] has been built or run.

---

## 1. Verified current architecture

All paths are relative to the studio root (`/home/claude/work`). Inspected read-only on 2026-12-04.

| Concern | How it works today | Evidence |
|---|---|---|
| Stage order | 14 stages: INPUT_VALIDATION → ASSET_RESOLUTION → NARRATION_ALIGNMENT → STORY_PLANNING → SCENE_ASSEMBLY → ANIMATION_COMPILATION → CAMERA_VALIDATION → TECHNICAL_QC → PREVIEW_RENDER → PREVIEW_REVIEW → FINAL_RENDER → AUDIO_CAPTION_ASSEMBLY → FINAL_QC → DELIVERY_READY | [VERIFIED] `s6/engine/stage6_episode_runner.py` `STAGES` |
| Scene description | `episode.json`, validated by `stage6_episode_schema.json`; each scene has `id, environment, transition_in, start, legs, marks, stimulus, inserts, viewpoints, establishing_viewpoint, follow_viewpoint, door_point` | [VERIFIED] `s6/engine/stage6_episode_schema.json` |
| Environment selection | `scenes[].environment` is `enum: ["gym","office"]`; `RELEASE_SCENES = dict(gym=…GymDay.blend, office=…Office.blend)` under `ENV_WARM_STUDIO_v1.0` | [VERIFIED] schema; `stage6_scene_assembler.py` line 14 |
| Environment metadata | `ENV_<name>.json` from the release copy of Stage 5: `room, walkable, camera_space, obstacles, props, marks, lighting, asset_resolution` | [VERIFIED] `env_json()` in `stage6_scene_assembler.py`; `releases/ENV_WARM_STUDIO_v1.0/dependencies/stage5/env/ENV_office.json` |
| Prop record (already a placement format) | each prop: `id, asset, asset_version, approval_status, pos, rot_deg, footprint_world, height, mounted, anchors, text` | [VERIFIED] `ENV_office.json` `props`; produced by `place()` inside `build_environment()` in `s5/stage5_environment_builder.py` |
| Placement rules in the builder | floor props get `z = 0.0` and a yaw from `rot` (degrees); wall props are positioned by `wall` + `at` (+ `z_offset`) and always face into the room; **no scale parameter exists**; floor footprints become `obstacles` | [VERIFIED] `place()` in `stage5_environment_builder.py` |
| Placement input format | per environment: floor `{id, asset, pos:[x,y], rot}`; wall `{id, asset, wall, at}` | [VERIFIED] `s5/stage5_scene_config.json` `environments.office.props` |
| Staging | the locked scene is opened, textures relinked to the release's `textures/`, then **saved as a copy** (`copy=True`) to the episode folder; the release scene's SHA-256 is asserted unchanged | [VERIFIED] `staging()` |
| Episode-local overlay precedent | episode `marks` are added to a **deep copy** of the environment JSON after a walkable-floor check; the locked environment is never edited | [VERIFIED] `blocking()`; schema note on `marks` |
| Walking and collisions | Stage 5 spatial blocking + path generator plan legs against `walkable` and `obstacles` | [VERIFIED] `blocking()` → `stage5_spatial_blocking.plan_blocking`, `stage5_path_generator.run` |
| Camera validity | `solid_at()` treats floor props as solid (footprint × height) and walls as solid; `blocked_between()` checks sight lines | [VERIFIED] `s5/stage5_camera_integration.py` |
| Inserts | an insert names `prop` + `anchor` and **must already exist** in `env['props']` | [VERIFIED] `insert_cams()` / `apply_inserts()`; schema `inserts` |
| Characters | single character: object `Joe_Rig`; body from the accepted IK take (`LOCO_BLEND`); face from `s3b/cand/MC01_v3_FACE_CANDIDATE_s3b.blend` (opened, saved as a copy) | [VERIFIED] `compile_scene()`; `s41/stage4_animation_compiler.py` line 13 |
| Scene composition | the face-candidate copy is the base file; the staged environment's `ENV_<name>` collection is **appended**; body and face keyframes are baked; a camera is created | [VERIFIED] `compile_scene()` |
| Prop storage in the release | every approved prop exists only **inside** the two locked scene files, as a child collection of `ENV_<name>` named by prop id (office: `office_door, window_N1, desk, chair, bookshelf, plant, rug, poster, S51_ARCH_office`). There are **no standalone approved prop files** | [VERIFIED] read-only inspection of `scenes/MC01_STAGE5_1_Office.blend` (hash unchanged after opening); manifest lists only 4 `.blend` files |
| Lighting and materials | `stage5_1_lighting_profiles.apply()` (release code) relights the environment collection with the locked style profile; prop materials were assigned at look-dev by asset **type** and object role (`ML.role_for`) | [VERIFIED] `compile_scene()`; `releases/…/code/stage5_1_lookdev.py`, `stage5_1_material_library.py` |
| Look gate | TECHNICAL_QC requires each compiled scene's `look_signature` (lights, world, EEVEE, view, compositor, set of top-level `S51_` material names) to equal the staged release scene's signature | [VERIFIED] `look_signature()`; `stage6_episode_runner.py` TECHNICAL_QC block |
| Character protection | `char_fingerprint()` before and after compile; `unchanged` recorded | [VERIFIED] `compile_scene()` |
| Rendering | per-frame EEVEE renders, 100-frame process chunks, content-keyed cache. The content key includes the staged-environment SHA-256 | [VERIFIED] `stage6_render_manager.py`; `content_key` in `compile_scene()` |
| Asset verification | 7 frozen manifests + the full ENV release manifest, checked at ASSET_RESOLUTION and TECHNICAL_QC | [VERIFIED] `stage6_dependency_manager.py` `FROZEN`, `verify_all()` |
| Approval status | **Stage 6 never reads an approval status.** "Approved" is implied by the hash-verified release. The env JSON copies inside the release still carry `approval_status: quarantined-candidate`; approval is recorded only in `registry/ENV_WARM_STUDIO_v1.0_registry.json` (`status: approved — locked …`, 25 entries) | [VERIFIED] no `approval_status` reference in `s6/engine/*.py`; both registry files |
| Existing placement checks | `footprint_overlaps`, `props_inside_room` (±0.05 m), `wall_mounted_on_wall` (≤ 0.02 m), `hand_clearance` (pad 0.05 m) | [VERIFIED] `s5/stage5_prop_system.py` |

### Hardcoded dependencies

| On | Where |
|---|---|
| Joe MC_01 | `Joe_Rig` in `compile_scene()`, `char_fingerprint()`, `s41/stage4_animation_compiler.py`, `s5/stage5_scene_compiler.py`; `LOCO_BLEND`, `CAND` paths; `FROZEN` list in the dependency manager |
| Warm Studio gym and office | `RELEASE_SCENES`; schema enum; `STYLE['environments'][name]`; `ENV_RELEASE` / `ENV_MANIFEST` in `stage6_dependency_manager.py` |
| Room geometry | `ENV_<name>.json` `room`, `walkable`, `obstacles` (release copy) |
| Existing props | `env['props']` drives stimulus, inserts, door lighting, camera solids |
| Environment manifest | `ENV_WARM_STUDIO_v1.0_manifest.json` (`verify_env_release()`) |

## 2. What a new scene element would require today

| Change | Needed? | Why |
|---|---|---|
| Edit the frozen environment | **No** (and forbidden) | the staging-copy and deep-copy precedents keep it untouched [VERIFIED] |
| Edit the builder | **No** for reusing an approved prop; **yes** for a prop type no generator makes (e.g. a calendar grid) | 17 generators, all interior gym/office types [VERIFIED] |
| Edit the engine | **Yes** | there's no input for extra props, no loader, and the look gate would reject new `S51_` material names [VERIFIED] |
| Add a manifest | **Yes, for any new prop** | approved props exist only inside locked scenes; a new prop needs its own hash-locked package [VERIFIED] (storage); format [RECOMMENDED] |
| New asset package | **Yes, for new props**; no, for reusing an approved one | as above |
| New animation or render capability | **No** | props are static set dressing; Joe never touches them (no hand–prop interaction) [VERIFIED] `STAGE6_LIMITATIONS.md` |

---

## 3. Proposed minimal architecture

### 3.1 Two kinds of prop source

| Source | What it is | Status |
|---|---|---|
| **S1: approved prop inside a locked scene** | a prop collection already in `ENV_WARM_STUDIO_v1.0` (e.g. `plant`, `poster`), reused by copying its collection from the locked scene file at staging | exists now [VERIFIED]; reuse mechanism [RECOMMENDED] |
| **S2: approved prop package** | a new, separately approved, hash-locked package of standalone prop files (e.g. a future `PROPS_CORE_v1.0` with a notice board or calendar), built and approved under the environment playbook's candidate rules | doesn't exist; format [RECOMMENDED]; **contents need separate approval** |

The engine only ever **consumes** S1 or S2. It never generates, edits or approves a prop.

### 3.2 Scene description (extends `episode.json`; no new file format)

[RECOMMENDED] Add one optional array per scene, `placed_props`, whose entries mirror the existing Stage 5 placement input
(`stage5_scene_config.json`) plus explicit source identity:

```json
"placed_props": [
  {"id": "ep_calendar",
   "source": {"package": "PROPS_CORE_v1.0", "asset": "calendar_wall_v1", "version": "1.0.0", "sha256": "<from the package manifest>"},
   "wall": "N", "at": 1.2, "z_offset": 0.0},
  {"id": "ep_plant_2",
   "source": {"package": "ENV_WARM_STUDIO_v1.0", "scene": "office", "collection": "plant"},
   "pos": [-1.8, 1.9], "rot": 0}
]
```

- Placement fields are **the builder's own**: floor `pos` + `rot` (z forced to 0), wall `wall` + `at` (+ `z_offset`). No free
  6-DoF transform, **no scale field**. [VERIFIED convention; RECOMMENDED reuse]
- `id` must be unique within the scene and must not clash with an existing prop id. [RECOMMENDED]
- `inserts[].prop` and `stimulus.prop` may then name a placed prop, because placed props join the scene's prop list (§3.4). [RECOMMENDED]
- Visibility/activation rules are **excluded**: one scene is one continuous take, so a prop is either in the scene or not. A prop
  that appears mid-story belongs in the next scene (a hard cut). [VERIFIED constraint; RECOMMENDED exclusion]

### 3.3 Loading (Blender side, in `staging()`)

[RECOMMENDED] After the release scene is opened and before `save_as_mainfile(copy=True)`:

1. Resolve each `placed_props` source and verify hashes (§3.5). Abort on any failure.
2. **S1:** append the named collection from the locked scene file (read-only library load, the same call `compile_scene()` already
   uses for `ENV_<name>`), rename it to the placed `id`, and apply the placement transform to its objects using the builder's
   `place()` maths (translation + Z rotation only).
3. **S2:** append the prop's collection from its package file and transform it the same way.
4. Link it under `ENV_<name>` so `stage5_1_lighting_profiles.apply()` lights it like every other environment object.
5. Save the staged copy as today, and record each placed prop's source hash and final transform in the staging report.

The release scene is never saved; the existing `assert DM.sha(src) == src_sha` stays and is extended to S1/S2 source files.

### 3.4 Metadata overlay (Python side, in `blocking()`)

[RECOMMENDED] Exactly like episode marks: on the existing deep copy of the environment JSON,

- build each placed prop's record (`pos, rot_deg, footprint_world, height, mounted, anchors`) with the same formulas as the builder's
  `place()`, from the prop's registry collision data (`footprint`, `height`, `mounted`, `anchors`, `extra`);
- append the record to `env['props']`, and for floor props add the footprint (and any `extra` polys) to `env['obstacles']`.

Walking, camera validity, inserts and the stimulus check then see the prop with no further code. [VERIFIED that these consume
`env['props']` / `env['obstacles']`; RECOMMENDED overlay]

### 3.5 Validation (all must pass, or SCENE_ASSEMBLY stops)

| Check | Rule | Basis |
|---|---|---|
| Source exists | package/scene and asset/collection found | [RECOMMENDED] |
| Hash | S1: the locked scene file matches the ENV manifest; S2: the package file matches its manifest **and** the package is in `assets.lock.json` | [RECOMMENDED], using existing `DM.sha` and lock conventions |
| Approval | S1: the source collection's asset has `status` "approved — locked" in the ENV release registry. S2: the package registry marks the asset approved-locked **and** the package release is in the lock file. The `approval_status` field in env JSON copies is **not** used (it reads "quarantined-candidate" for approved props) | [VERIFIED] registry fields; rule [RECOMMENDED] |
| Inside room | `props_inside_room()` on the overlay env (existing ±0.05 m) | [VERIFIED function and tolerance] |
| No overlaps | `footprint_overlaps()` on the overlay env (floor props) | [VERIFIED function] |
| Wall mounting | `wall_mounted_on_wall()` (existing ≤ 0.02 m); wall props only via `wall` + `at` | [VERIFIED function and tolerance] |
| No floating | floor props: z = 0 by construction (builder rule); wall props: z from the asset's params plus `z_offset` | [VERIFIED builder rule] |
| Scale | none accepted; assets keep their authored size | [VERIFIED: no scale in `place()`] |
| Joe's paths | walking legs re-planned on the overlay env; existing path checks must pass (0 collisions) | [VERIFIED mechanism] |
| Hand clearance | `hand_clearance()` against the overlay env, as today | [VERIFIED function] |
| Doors and marks | placed floor footprints must not cover a door threshold anchor or an episode mark | [RECOMMENDED] (the threshold anchor exists in env props [VERIFIED]) |
| Material compatibility | every mesh in the prop has only `S51_` materials from the release material library, or materials the package declares and its approval covered; otherwise reject | [RECOMMENDED]; look-dev assigns `S51_` materials by type and role [VERIFIED] |
| Textures | all images resolve inside the release or package; none point into a working folder or `MC01_v3/` | [RECOMMENDED], same as `staging()`'s missing-image check |

### 3.6 Look gate and character gate

- **Look gate [RECOMMENDED]:** the reference signature becomes "staged release scene + declared materials of the approved placed props".
  Lights, world, EEVEE, view and compositor must still equal the release exactly; placed props may not add lights or change render settings.
- **Character gate:** unchanged; `char_fingerprint()` must stay equal. [VERIFIED existing gate]

### 3.7 Failure behaviour

| Failure | Result |
|---|---|
| Missing package, file, collection or asset | StageFail at SCENE_ASSEMBLY naming the prop; nothing rendered |
| Hash mismatch, or package not in the lock file | StageFail; the episode stops (the same posture as a frozen-manifest failure today) |
| Asset not approved-locked | StageFail: "candidate assets can't be placed" |
| Invalid transform (outside room, overlap, off-wall, unknown wall, covers a door or mark, blocks Joe's path) | StageFail with the failing check and values |
| Unknown or non-library material, unresolved texture | StageFail |
| Look-gate mismatch | TECHNICAL_QC fails, as today |

No automatic fixing, nudging or substitution. [RECOMMENDED]

### 3.8 Reproducibility and versioning

- Placement data lives in `episode.json` `scenes[]`, which the SCENE_ASSEMBLY key already hashes (`k_assembly()` includes
  `E.ep['scenes']`). The staged blend's SHA-256 is already part of the scene key and the render `content_key`, so a placement change
  invalidates exactly the affected caches. [VERIFIED `stage6_episode_runner.py`, `compile_scene()`]
- `engine_version()` is a hash of the engine source files and is part of every stage key, so any engine code change already re-keys
  every stage. [VERIFIED `stage6_episode_runner.py` line 20] A human-readable label (e.g. "Stage 6.1") in the reports is [RECOMMENDED].
- Each placed prop's source hash and resolved transform go into the staging report and the resolved plan. [RECOMMENDED]

### 3.9 Locked-asset protection

The locked scenes and S1/S2 packages are only **read** (library append, hash check). Outputs go only to `s6/episodes/<EPID>/`. The
guard hook, deny rules, CODEOWNERS and CI already protect `releases/`; an S2 package would be added to them in its own approval PR.
[VERIFIED existing protection; RECOMMENDED extension]

---

## 4. Essential vs optional

| Essential (minimum) | Optional, later |
|---|---|
| `placed_props` in the schema; S1 reuse; S2 package loading | extra-prop scale variants (would need an approved asset per size) |
| hash + lock + approval checks | rotation for wall props beyond "face into the room" |
| overlay into `env['props']` / `obstacles` | placing props in multi-location packages (depends on capability C) |
| existing Stage 5 placement checks | per-prop custom lighting |
| material, texture and look-gate rules | an authoring helper that suggests valid positions |
| failure behaviour, reports, a human-readable version label | |

---

## 5. Three separate capabilities (not one update)

| | **A. Prop placement** (this design) | **B. Graphics / fact cards** | **C. Multi-location loading** |
|---|---|---|---|
| Current limitation | no way to add a prop to a locked scene [VERIFIED] | no graphics or overlay module; only captions [VERIFIED] | `environment` enum is gym/office; one hardcoded release [VERIFIED] |
| Minimal change | §3 | a compositing step that places an approved template (image or text layout) over chosen frames, with its own caption-safe rules | resolve `environment` to any approved, hash-locked ENV package; generalise `RELEASE_SCENES`, `STYLE` lookups and `verify_env_release()` |
| Dependencies | for new props: an approved S2 package | an approved graphics style and templates (Q6) | at least one approved new ENV package (environment playbook) |
| Risks | material/look drift; path blocking | readability, caption collisions, look consistency, licensing of imagery | package-format drift; look gate per environment; render cost |
| Regression tests | §6 | Warm Studio scenes unchanged with no cards; card timing, safe area, contrast | gym/office unchanged; package verification; fixture in the new environment |
| Approval gate | design → implementation → fixture QA → owner | style → templates → design → implementation → QA → owner | environment release → design → implementation → QA → owner |
| EP001 needs it? | **Yes** if the calendar or announcement is shown as an object | **Only if** you choose a fact card for §2; Joe-only staging needs nothing | **Only if** you choose montage locations beyond the gym |

[RECOMMENDED] Implement only A, and only after you confirm EP001 shows the calendar and/or announcement as objects.

---

## 6. Fixture and regression test plan (design only, not run)

Convention: an engine fixture episode under `s6/episodes/` plus a QA report, as Stage 6 did (`EP000_FIXTURE`, `EP000_ALT`,
`EP000_DETCHECK`; `s6/STAGE6_QA_REPORT.md`). [VERIFIED convention]

| # | Test | Pass condition |
|---|---|---|
| 1 | Gym scene, no `placed_props` | staged-environment report, plan, timing and walking paths identical to the current engine's output for the same input |
| 2 | Office scene, no `placed_props` | as 1 |
| 3 | Office + one S1 prop (second copy of the approved `plant`) | the prop is in the staged blend at the declared transform; overlay record present; all §3.5 checks pass; look gate passes |
| 4 | Hashes after tests 1–3 | all frozen manifests, the ENV manifest (983 files) and the zip hash unchanged |
| 5 | Placing a prop whose asset isn't approved-locked | StageFail, nothing written outside the episode |
| 6 | Missing package / asset / collection | StageFail naming the reference |
| 7 | Invalid transforms: outside the room, overlapping the desk, off-wall, unknown wall, covering the door threshold or a mark, blocking Joe's route | each a StageFail with the right check |
| 8 | A prop with a non-library material or an unresolved texture | StageFail |
| 9 | Animation and camera unchanged | for tests 1–2: body/face tracks and camera shots identical to the current engine; Joe's fingerprint unchanged |
| 10 | Render comparison | sample frames from tests 1–2 compared with the current engine's renders using the existing benchmark method (`tools/gpu_bench.py`: PSNR, SSIM, difference images). **Pass threshold: [USER DECISION].** The only measured reference is the CPU run-to-run noise floor of 37.22 dB worst-frame, with 7/8 frames identical (`tools/bench_reference/reference.json`) |
| 11 | Determinism | test 3 rebuilt in a separate episode gives identical plans, overlay records, paths and evaluated poses (the `EP000_DETCHECK` criterion); only Blender file metadata may differ |
| 12 | Release hygiene | no file is written into `releases/` or any frozen folder; the release folder's file list equals its manifest (Q12/Q13 items reported, not "fixed") |

---

## 7. Implementation phases (each needs your approval to start)

1. **This design** reviewed and approved (documentation).
2. **Engine 6.1 (A only):** schema field, S1 loading, overlay, validation, look-gate rule, reports; tests 1–12 with S1 only. Delivered as a PR with
   the QA report. **No S2 package exists yet,** so S2 loading is tested only by its failure paths (5, 6).
3. **First S2 package** (e.g. a notice board and, if chosen, a calendar) built under the environment playbook's candidate and approval
   rules, then a fixture placing it. This is the first step that produces new assets, and it needs its own approval.
4. **EP001 use** after its script, storyboard and decisions exist.

## 8. Risks and unresolved decisions

| # | Item | Tag |
|---|---|---|
| 1 | Whether appending an S1 prop collection from a locked scene carries exactly its look-dev materials and bevel modifiers without side effects. Needs the implementation test. | [UNCONFIRMED] |
| 2 | Whether the look signature's material set changes when an S1 prop duplicates existing materials (expected: no change). | [UNCONFIRMED] |
| 3 | Render-comparison pass threshold (test 10). | [USER DECISION] |
| 4 | S2 package format and the first package's contents (notice, calendar). | [USER DECISION] |
| 5 | Calendar representation: grid (needs a new generator, a builder version) vs a text-only wall sign (existing `g_wall_sign`). | [USER DECISION] |
| 6 | Whether wall props may use positions where look-dev added trims or panels (`S51_ARCH_*`); a check against those objects may be needed. | [UNCONFIRMED] |
| 7 | Q8 (Stage 2/3B approval labels), Q12–Q15 remain open; this design doesn't depend on resolving them. | [VERIFIED] open in `WORKFLOW_DISCOVERY.md` |

## 9. Explicit exclusions

Unless separately approved, the prop-placement capability will **not**:

- change Joe's master, rig, weights or face shapes, or the approved animation libraries;
- modify locked Warm Studio geometry, materials, textures, scenes or manifests;
- change Stage 5 builder generators or create any prop, environment or character;
- promote candidates or change approval rules (it only *reads* approval);
- add graphics, fact cards or multi-location loading (capabilities B and C);
- add characters, hand–prop interaction or new animation;
- change render quality, render settings or QC policy (other than the look-gate reference including declared placed-prop materials);
- change EP001's story or narration.

# New Environment Playbook

> **Status: APPROVED policy** (owner, 2026-12-04; PR #3). This playbook is the required process for any new environment.
> Approving the playbook approves no specific asset: every gate below still needs its own explicit owner approval.
> [RECOMMENDED] items are now the standard procedure; [VERIFIED] and [UNCONFIRMED] tags still describe the evidence.

**Reference package:** `ENV_WARM_STUDIO_v1.0` (released and locked 2026-11-24). See
[ENVIRONMENT_MASTER.md](../APPROVED_ASSETS/ENVIRONMENTS/ENV_WARM_STUDIO_v1.0/ENVIRONMENT_MASTER.md).
Related: [APPROVAL_RULES.md](APPROVAL_RULES.md) · [PROTECTED_ASSET_POLICY.md](PROTECTED_ASSET_POLICY.md) ·
[QUALITY_CONTROL.md](QUALITY_CONTROL.md) · [PRODUCTION_PIPELINE.md](PRODUCTION_PIPELINE.md) · [NEW_CHARACTER_PLAYBOOK.md](NEW_CHARACTER_PLAYBOOK.md)

## How to read this document

Every instruction carries one tag:

| Tag | Meaning |
|---|---|
| **[VERIFIED]** | Supported by project files, code, manifests or QC records. The evidence path is given. |
| **[RECOMMENDED]** | Proposed standard procedure for future work. It is not a claim about how Warm Studio was made. |
| **[UNCONFIRMED]** | Information that can't be reliably recovered from the files. Needs the owner's confirmation. |

Inspected for this document (read-only, 2026-12-04): `s5/stage5_environment_builder.py`, `s5/stage5_painter.py`,
`s5/stage5_prop_system.py`, `s5/stage5_scene_config.json`, `s5/stage5_asset_registry.json`, `s5/STAGE5_QA_REPORT.md`,
`releases/ENV_WARM_STUDIO_v1.0/` (manifest, registry, style profile, `code/`, `qc/`, `RELINK_TEXTURES.md`, QA report),
`frozen/stage5_approved.sha256`, and the Stage 6 engine files that load environments.

## Two constraints that shape everything below

1. **[VERIFIED] The Stage 5 builder writes inside its own frozen folder.** `stage5_environment_builder.py` resolves its working
   root as its own directory (`W5 = dirname(__file__)`), then writes generated assets to `assets/candidates/`, textures to
   `assets/textures/` and entries to `stage5_asset_registry.json` there. The builder, painter, prop system, scene config and
   asset registry are all listed in `frozen/stage5_approved.sha256`, and `s5/` is a protected path (guard hook).
   Running the builder in place for a new environment would therefore modify protected files.
   **[RECOMMENDED]** Run a byte-identical *copy* of the Stage 5 sources in an isolated candidate workspace (see §6). The copy
   writes next to itself, so no protected file changes and no engine code changes.
2. **[VERIFIED] Stage 6 can only use the two Warm Studio scenes.** `s6/engine/stage6_scene_assembler.py` hardcodes
   `RELEASE_SCENES = dict(gym=…GymDay.blend, office=…Office.blend)` from `releases/ENV_WARM_STUDIO_v1.0`, and
   `stage6_dependency_manager.py` verifies only that release. **[RECOMMENDED]** Using any new environment in an episode
   needs a separately approved new Stage 6 engine version that can resolve more than one environment release. That engine
   change is outside this playbook and must not be made during episode production.

## Lifecycle at a glance

| # | Phase | Gate |
|---|---|---|
| 1 | Concept and requirements | **Owner approves the brief** |
| 2 | References and visual direction | **Owner approves direction** |
| 3 | Layout and scale | Automatic checks |
| 4 | Modular asset plan (reuse first) | Reported |
| 5 | Candidate build in an isolated workspace | Automatic checks |
| 6 | Joe compatibility and scene integration | Automatic checks + preview |
| 7 | Look development | **Owner reviews previews** |
| 8 | Camera, composition, render and performance tests | Reviewed |
| 9 | Visual consistency review against Warm Studio and Joe | **Owner reviews** |
| 10 | Full QC including saturation | Must pass, or owner-approved narrow exception |
| 11 | Release candidate package, manifest and checksums | Automatic integrity check |
| 12 | Release approval and immutable lock | **Owner approves release** |
| 13 | Post-release change management | New version only |

---

## 1. Concept and requirements

- **[VERIFIED]** New assets start as candidates and are never promoted automatically
  ([APPROVAL_RULES.md](APPROVAL_RULES.md) rule 3; `s5/stage5_asset_registry.json` marks all 19 Stage 5 assets `quarantined-candidate`).
- **[RECOMMENDED]** Write a one-page brief before any build: story purpose (which episodes or formats need it), required
  actions and marks (where Joe stands, walks and reacts), camera needs, props that must read on a phone, and the
  name and version the release will carry (for example `ENV_HOME_LIVING_v1.0`). Owner approves the brief.
- **[RECOMMENDED]** Prefer reusable locations that serve many reels over one-off sets, because each environment needs the
  full QC and release cycle.

## 2. Reference gathering and visual direction

- **[VERIFIED]** The approved look is defined in `releases/ENV_WARM_STUDIO_v1.0/style/environment_style_profile.json`
  (schema `stage5_1_style_profile/1`): palette, hierarchy, material profiles, geometry, lighting profiles, atmosphere,
  texture intensity and composition. Its stated intent: warm cream architecture, muted teal grounding, terracotta trim,
  charcoal equipment, one mustard focal accent per scene, calm floors, soft directional light, painterly backgrounds and a
  crisp untouched character.
- **[UNCONFIRMED]** How the Warm Studio references were gathered and how the palette was chosen. No reference board or
  direction notes were found in the files.
- **[RECOMMENDED]** For a new location in the same series, derive its direction from the existing style profile rather than
  starting fresh: reuse the palette families and the material and lighting profiles, and document every deviation and why.
  Collect a small reference set, keep it in the candidate workspace with sources noted, and present it with 2–3 colour and
  lighting sketches for owner approval.
- **[RECOMMENDED]** Use only references the studio has the right to use, and don't copy a specific copyrighted set design.

## 3. Layout and scale

- **[VERIFIED]** Coordinate system: Z-up, metres; asset origin is the centre of its footprint on the floor (z = 0); asset front
  faces −Y (`stage5_environment_builder.py`, `COORD`).
- **[VERIFIED]** A room is pure configuration under `environments.<name>` in the scene config, with `room` (width, depth,
  height, centre), `style`, `exterior`, `doors`, `windows`, `props`, `marks`, `lighting` and `stimulus`. The office was built
  from configuration only, with no new code (`s5/STAGE5_QA_REPORT.md`, Gate C).
- **[VERIFIED]** Doors cut wall openings and can add a small exterior zone with a painted backdrop for simulated depth.
- **[VERIFIED]** Joe's accepted locomotion envelope limits paths: speed 0.6–1.6 m/s, corners ≤ 120°, turns in place ≤ 90°,
  ≥ 1 s cruise before a turn or stop, ≥ 1 s standing lead-in ([RIG_SPECIFICATION.md](../APPROVED_ASSETS/CHARACTERS/MC_01_JOE/RIG_SPECIFICATION.md)).
- **[RECOMMENDED]** Size rooms so every planned walk fits that envelope, with clear floor around marks. Joe is 1.72 m tall
  (`out/README.txt`); keep door, desk and counter heights realistic against that.

## 4. Modular asset planning and reuse

- **[VERIFIED]** Builder lookup order per asset request: exact approved → compatible approved → approved modular component →
  procedural generation (cached by parameter hash; an identical request reuses the existing candidate) → quarantined
  candidate (`stage5_environment_builder.py` header; registry `lookup_order`).
- **[VERIFIED]** The builder has 19 procedural generator types: treadmill, dumbbell rack, weight bench, plate tree, ball,
  kettlebells, wall sign, poster, window, door, plant, mirror, ceiling light, desk, chair, bookshelf, rug (and variants).
  The office reused 2 cached assets and generated 6 new ones.
- **[VERIFIED]** The released Warm Studio registry holds 25 release-relative, approved-and-locked copies
  (`registry/ENV_WARM_STUDIO_v1.0_registry.json`). The working `s5/` registry entries remain `quarantined-candidate`;
  approval was recorded in the release registry, not by editing the working registry.
- **[RECOMMENDED]** List every asset the new room needs and map it to (a) a locked Warm Studio asset that can be reused
  as-is, (b) an existing generator with new parameters, or (c) something that needs a new generator.
- **[RECOMMENDED]** Option (c) means a change to the frozen builder code. That requires a new builder version (for example
  5.1.0), its own QA and owner approval, before the environment that needs it can proceed.
- **[RECOMMENDED]** Reusing a Warm Studio asset means referencing the locked release copy. Never edit or re-save it.

## 5. Stage 5 builder, painter and prop system usage

- **[VERIFIED]** Builder usage: `python3 -I stage5_environment_builder.py SCENE_CONFIG.json ENV_NAME OUTDIR` (Blender module).
  Builder version `5.0.0`. One asset per `.blend`, registered with collision footprint, height, mount type, interaction anchors,
  content SHA-256 and dependencies (builder version, painter, texture hashes).
- **[VERIFIED]** The painter (`stage5_painter.py`) generates deterministic painterly textures with PIL and numpy (flat colour
  fields, soft brush strokes, gradients, baked edge shading), seeded and cached by recipe hash.
- **[VERIFIED]** The prop system (`stage5_prop_system.py`) is non-contact by design because Joe has no finger bones: grip,
  grasp, finger point and touch map to an open-palm indicate; fist and hand-to-face are refused; lean-on maps to stand-beside.
  It checks footprint overlaps, props inside the room, wall items on walls, approach geometry and hand clearance.
- **[VERIFIED]** Stage 5 environment QA (Gate C) reported 0 footprint overlaps, 0 props outside the room, all wall items on walls,
  0 floating floor props, 0 meshes without materials, 0 missing textures and 0 animated set pieces. A floating office chair
  (2.5 cm) was found and fixed by correcting the generator and rebuilding.
- **[RECOMMENDED]** Use these three modules unchanged, from the isolated copy (§6). Any interaction a story needs that the prop
  system refuses is a story change, not a prop change.

## 6. New asset candidate creation and quarantine

- **[RECOMMENDED]** Create an isolated candidate workspace outside every protected path, for example
  `candidates/ENV_<NAME>/` in a working session (episode or candidate work is not committed to `main`).
  1. Copy the Stage 5 sources it needs from `s5/` (builder, painter, prop system, path tools) and verify each copy's SHA-256
     equals `frozen/stage5_approved.sha256`. Record the hashes in the workspace.
  2. Start the copy's scene config and registry from the frozen versions, then add only the new `environments.<name>` block
     and new `asset_requests`. The frozen originals stay untouched.
  3. Every generated asset stays `quarantined-candidate` until the release (§12).
- **[RECOMMENDED]** Keep a candidate log: what was generated, from which recipe, with which hashes, and each preview shown.
- **[RECOMMENDED]** Never place candidate assets in `releases/`, `s5/`, `s51/` or any frozen folder, and never let an episode use
  a candidate environment as if it were approved.

## 7. Joe compatibility and scene integration

- **[VERIFIED]** Joe is referenced from the protected master, never copied or modified: the Warm Studio registry's
  `character_reference` points to `frozen/mc01_v3_master.sha256`, and the gym scene's Joe textures are referenced from the master.
- **[VERIFIED]** Look-dev records Joe's state before and after (`character_fingerprint_before`, `character_fingerprint_after`,
  `character_untouched` in `scenes/MC01_STAGE5_1_GymDay_lookdev.json`).
- **[VERIFIED]** Stage 5 path tests check walked routes against obstacles (`s5/gateB_path_tests.json`); in the office test Joe
  walked a generated route through the door to the desk mark with 0 collisions (QA report, Gate C).
- **[RECOMMENDED]** For a new room, run Joe through every planned mark and route with the accepted locomotion and IK, and check:
  0 collisions, foot-lock clean on the new floor, no props intersecting Joe in any planned pose, eye-line targets inside the tested
  gaze and head ranges, and hands ≥ 5 cm from props (prop system `hand_clearance` padding).
- **[RECOMMENDED]** Store a character fingerprint before and after every scene step and fail on any change.

## 8. Look development

- **[VERIFIED]** `code/stage5_1_lookdev.py` applies the style profile to a **copy** of a Stage 5 scene without rebuilding Stage 5
  systems. It changes only environment objects: materials (procedural profile materials), bevels, wall trims, ceiling, lights,
  render and colour settings, and environment-only compositing. It never moves navigation geometry (walls, floor, prop footprints,
  door leaf angle), so approved paths stay valid. It writes a look-dev record per scene.
- **[VERIFIED]** Painterly compositing (Kuwahara) is applied to the environment only; Joe stays crisp. Stage 6 scales the
  Kuwahara size with resolution for the final tier (`stage6_render_manager.py`).
- **[RECOMMENDED]** Use look-dev the same way on the new room: copy first, profile second, and keep geometry locked after
  the layout gate. Record every material and light decision in the look-dev JSON.

## 9. Lighting, materials and texture management

- **[VERIFIED]** Lighting presets live in the scene config (`lighting_presets`); the released look uses the lighting profiles in
  the style profile and `code/stage5_1_lighting_profiles.py`; materials come from `code/stage5_1_material_library.py`.
- **[VERIFIED]** Warm Studio packages 41 texture files, of which 39 are referenced, each with an identical filename and hash to its
  working copy. The approved `.blend` files store absolute texture paths into the original working folders; they are kept
  byte-for-byte, so a working copy must be relinked to `textures/` and never saved back (`RELINK_TEXTURES.md`).
- **[RECOMMENDED]** For new releases, store relative texture paths before the release candidate is frozen so the package opens
  without relinking. Every texture used must be inside the package with its hash in the manifest; no texture may point into a
  working folder or another character's master.

## 10. Camera and composition testing

- **[VERIFIED]** The camera system and its rules are part of the frozen engines (`s41/stage4_camera_system.py`,
  `s5/stage5_camera_integration.py`), with Stage 5 Gate F covering camera and continuity.
- **[VERIFIED]** Framing rule: medium or waist-up is fine; no visible limb may be cut at a joint (MASTER_CONTEXT core rules;
  owner preference).
- **[RECOMMENDED]** Render stills from every viewpoint the room offers at 9:16: wide establishing, medium and close-up on each
  mark. Check caption-safe zones, the one-focal-accent rule, readable signage on a phone, and that no shot crops a limb at a joint.

## 11. Render and performance tests

- **[VERIFIED]** Measured cost on the cloud workspace (2 CPU cores, Mesa llvmpipe): Tier A 540×960 at 1 sample ≈ 5.3–8 s/frame;
  approved look at 540×960, 6 samples ≈ 17–21 s/frame; final 1080×1920, 6 samples ≈ 53.3 s/frame
  (GPU benchmark reference, proposed in PR #2). EEVEE memory grows about 30 MB per frame,
  which is why Stage 6 renders in 100-frame chunks.
- **[RECOMMENDED]** Measure the new room at preview and final tiers and record s/frame, peak memory and projected hours per
  45 s reel. A room that renders much slower than Warm Studio needs simplification before release, because daily output depends
  on render time.

## 12. Visual consistency review

- **[VERIFIED]** Reference visuals for consistency checks are listed with hashes in
  [REFERENCE_MEDIA.md](../APPROVED_ASSETS/REFERENCE_MEDIA.md), including the approved Stage 5.1 gym video, contact sheet and
  office still.
- **[RECOMMENDED]** Show the owner a side-by-side contact sheet: the new room next to the approved gym and office, same Joe pose
  and framing. Joe must look identical (lighting may differ, but skin, clothes and proportions may not), and the new room must
  read as the same series.

## 13. QC, saturation checks and exception handling

- **[VERIFIED]** Warm Studio's final technical QC (`qc/stage5_1_final_qc.json`, `code/stage5_1_final_qc.py`) checked: every frame
  readable, no black or blank frames, frame size, stale cache, luminance range, cut-aware flicker and single-frame flicker, MP4
  streams and duration, decode errors, and audio identity against the source.
- **[VERIFIED]** The saturation policy (`qc/stage5_1_saturation_policy_v1_1.json`, version 1.1.0, approved by the owner
  2026-11-24): HSV saturation on encoded 8-bit sRGB frames; global 99th percentile over every pixel of every frame ≤ 0.62;
  designated-accent 99th percentile over verified object-ID mask pixels ≤ 0.75; fail on any missing or changed frame
  (frames manifest hashed).
- **[VERIFIED]** Warm Studio measured global p99 0.5625 (PASS) and accent p99 0.84 (FAIL against 0.75), released under exception
  `EXC-S51-ACCENT-001`. The failed result and audit history were preserved, not rewritten (`qc/…policy1.0.0_FAIL.json`,
  `qc/audit_history/`).
- **[VERIFIED]** `EXC-S51-ACCENT-001` is narrow: it covers exactly what was approved for that release (APPROVAL_RULES rule 5).
  **It does not apply to any new environment.**
- **[VERIFIED]** Owner priority (2026-11-24): visible animation defects, character consistency, storytelling quality and production
  reliability come before arbitrary colour thresholds.
- **[RECOMMENDED]** Run the same technical QC and the same saturation policy (v1.1.0 or a later approved version) on the new
  environment's review render. A failure is reported with its evidence and either fixed or presented to the owner as a new,
  separately numbered exception request that names the environment, frames, masks and measured value. Never reuse or extend
  `EXC-S51-ACCENT-001`.
- **[RECOMMENDED]** Also run an asset-integrity check like `qc/STAGE5_1_ASSET_INTEGRITY_REPORT.json` (frozen manifests, masters
  and approved outputs unchanged) at the end of QC.

## 14. Approval gates

- **[VERIFIED]** The owner approves; nothing is promoted automatically; visuals come before approval; filenames prove nothing
  ([APPROVAL_RULES.md](APPROVAL_RULES.md) rules 3, 4, 6).
- **[RECOMMENDED]** Record each gate decision in the environment's `APPROVAL_RECORDS/APPROVAL_LOG.md` with the date, the evidence
  shown (with hashes) and the owner's words. Gates: brief (§1), direction (§2), look-dev previews (§8), consistency review (§12),
  QC result or exception (§13), release (§16).

## 15. Versioned packaging, manifest and checksums

- **[VERIFIED]** Warm Studio's release layout: `scenes/` (blends + look-dev records), `textures/`, `code/` (look-dev, materials,
  lighting, render, QC scripts), `qc/` (policy, results, masks, reports and history), `registry/`, `style/`,
  `dependencies/stage5/` (frozen Stage 5 source copies), `ENV_WARM_STUDIO_v1.0_QA_REPORT.md` and `RELINK_TEXTURES.md`: 983 files.
- **[VERIFIED]** Its manifest (`releases/ENV_WARM_STUDIO_v1.0_manifest.json`) records `release_id`, `version`, `release_date`,
  `status`, `approved_by`, `contents`, `qc` (results, policy, exception, preserved history), `dependencies` (Stage 5 frozen
  manifest, character master manifest not copied, Blender 5.3, EEVEE profile), `final_video` (approved, with SHA-256, not part of
  the release), `known_limitations`, `file_count` and a SHA-256 for every file. The archive
  `ENV_WARM_STUDIO_v1.0.zip` has SHA-256 `95fd68eb044002898878922209eeac5b053c9d9083720eb9d62bb74138a30485`.
- **[VERIFIED]** Two unlisted items were later found inside the locked folder and left untouched pending the owner's decision:
  `code/__pycache__/` (2 files, created by Stage 6; Q12) and an empty file `scenes/x` (0 bytes; Q13). Neither is in the manifest
  or the zip.
- **[RECOMMENDED]** Package new environments with the same layout and manifest fields under `releases/ENV_<NAME>_vX.Y/`.
  Before locking, fail the package if the folder contains any file the manifest doesn't list, and set
  `PYTHONDONTWRITEBYTECODE=1` for every process that reads the release.
- **[RECOMMENDED]** In the repository, publish the release archive as its own immutable GitHub Release bundle and add it to
  `assets.lock.json`, through a pull request the owner approves (as done for `ENV_WARM_STUDIO_v1.0`).

## 16. Release gate and immutable lock

**Release gate. All must be true, in this order:**

1. Brief and visual direction approved by the owner (recorded).
2. Built from verified copies of the frozen Stage 5 sources; no protected file changed (integrity report PASS).
3. Layout, path, collision, prop and Joe-compatibility checks PASS.
4. Look-dev, camera and consistency previews reviewed by the owner.
5. Technical QC PASS; saturation policy PASS, or a new environment-specific exception explicitly approved by the owner.
6. Render cost measured and recorded.
7. Package complete: every file listed with SHA-256, no unlisted files, relative texture paths, archive hash recorded.
8. Owner's explicit release approval recorded in the approval log.

Then lock:

- **[VERIFIED]** Warm Studio was marked `released, locked, immutable`, approved by the owner, and its files made read-only; it is
  protected by the guard hook, the `.claude` deny rules, CODEOWNERS and CI.
- **[RECOMMENDED]** Add the new release's folder to the guard hook, deny rules and CI protected paths in the same pull request
  that adds it, and verify the bundle from a clean restore before calling it released.

## 17. Post-release change management

- **[VERIFIED]** Approved assets are never modified in place; a change is a new candidate version approved separately, and the
  original stays unchanged (APPROVAL_RULES rule 2).
- **[RECOMMENDED]** Fixes create `ENV_<NAME>_v1.1` from a copy, re-run the gates the change affects, and ship as a new bundle and
  lock entry. Episodes record which environment version they used.
- **[RECOMMENDED]** Using the environment in episodes requires the approved Stage 6 engine change described at the top.

## EP001 impact

**[VERIFIED]** EP001's free-time montage (section 4 of the story) currently has only one approved leisure location, the Warm
Studio gym ([EP001_PRODUCTION_PLAN.md](../EPISODES/EP001/EP001_PRODUCTION_PLAN.md), asset mapping).

The current free-time montage needs additional location options beyond the approved Warm Studio gym. Any new environment must
go through the documented candidate and approval pipeline. Do not silently create or promote a new environment during episode
production. Until a new environment is released and Stage 6 can load it, the montage can only use the approved gym and office.

## Practical checklist

- [ ] Brief approved (purpose, marks, actions, cameras, release name)
- [ ] References and direction approved; deviations from the Warm Studio style profile listed
- [ ] Asset list mapped: reuse locked / existing generator / needs new generator (new builder version)
- [ ] Isolated candidate workspace created; Stage 5 copies hash-verified against `frozen/stage5_approved.sha256`
- [ ] Room config added only in the copy; all assets `quarantined-candidate`
- [ ] Layout QA: 0 overlaps, props in room, wall items on walls, nothing floating, materials and textures complete
- [ ] Joe routes and marks: 0 collisions, foot-lock clean, hand clearance, gaze/head ranges; Joe fingerprint unchanged
- [ ] Look-dev on a copy; navigation geometry unchanged; look-dev JSON written
- [ ] Viewpoint stills at 9:16: no limb cut at a joint, caption-safe, one focal accent, readable on a phone
- [ ] Render cost measured (s/frame, memory, hours per 45 s reel)
- [ ] Side-by-side consistency sheet with the approved gym/office reviewed by the owner
- [ ] Technical QC PASS; saturation policy PASS or a new exception approved (never EXC-S51-ACCENT-001)
- [ ] Asset-integrity check PASS
- [ ] Package with manifest, per-file SHA-256, no unlisted files, relative texture paths, archive hash
- [ ] Owner release approval recorded; protection, bundle and lock-file PR merged; clean restore verified

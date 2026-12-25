# New Character Playbook

> **Status: APPROVED policy** (owner, 2026-12-04; PR #3). This playbook is the required process for any new character.
> Approving the playbook approves no specific asset: every gate below still needs its own explicit owner approval.
> [RECOMMENDED] items are now the standard procedure; [VERIFIED] and [UNCONFIRMED] tags still describe the evidence.

**Reference master:** MC_01 Joe v3 (T2). See [CHARACTER_MASTER.md](../APPROVED_ASSETS/CHARACTERS/MC_01_JOE/CHARACTER_MASTER.md),
[RIG_SPECIFICATION.md](../APPROVED_ASSETS/CHARACTERS/MC_01_JOE/RIG_SPECIFICATION.md),
[ANIMATION_LIBRARY.md](../APPROVED_ASSETS/CHARACTERS/MC_01_JOE/ANIMATION_LIBRARY.md),
[FACE_LIBRARY.md](../APPROVED_ASSETS/CHARACTERS/MC_01_JOE/FACE_LIBRARY.md).
Related: [APPROVAL_RULES.md](APPROVAL_RULES.md) · [PROTECTED_ASSET_POLICY.md](PROTECTED_ASSET_POLICY.md) ·
[QUALITY_CONTROL.md](QUALITY_CONTROL.md) · [NEW_ENVIRONMENT_PLAYBOOK.md](NEW_ENVIRONMENT_PLAYBOOK.md)

## How to read this document

| Tag | Meaning |
|---|---|
| **[VERIFIED]** | Supported by project files, code, manifests or QC records. The evidence path is given. |
| **[RECOMMENDED]** | Proposed standard procedure for future work. It is not a claim about how Joe was made. |
| **[UNCONFIRMED]** | Information that can't be reliably recovered from the files. Needs the owner's confirmation. |

Inspected for this document (read-only, 2026-12-04): the MC_01 v3 master and its frozen manifest, the original upload
`joe-realistic-human-3d-model.zip` (its `source/Joe.fbx` imported in a throwaway session), `out/README.txt`, workspace
scripts `rig.py`, `fix_legs.py`, `fix_sleeves.py`, `finalize.py`, `hem_candidate.py`, `ik_lock.py`, `loco.py`, `loco_checks.py`,
`ub/ub_lib.py`, `s2/s2_lib.py`, `s3/face_candidate.py`, `s3b/s3b_lib.py`, the reports `ub/pkg/RIG_INSPECTION_REPORT.md`,
`ub/pkg/QC_SUMMARY.md`, `s2/pkg/STAGE2_QA_REPORT.md`, `s3/pkg/STAGE3_RIG_ARCHITECTURE.md`, `s3b/pkg/STAGE3B_QA_REPORT.md`,
`IK_TEST_REPORT.md`, `pkg_v3/MC01_v3_validation_report.md`, and the engine files that load the character.

## Non-negotiable rules for any new character

1. **MC_01 Joe v3 (T2) stays the protected reference master.** Never modify, re-save, re-export or re-weight any Joe file to
   accommodate a new character. [VERIFIED: `frozen/mc01_v3_master.sha256`; files are read-only; guard hook and CI protect `MC01_v3/`.]
2. **A new character (e.g. MC_02) gets its own independent master,** rig validation, manifest, protected-file list and approval
   record. Nothing is shared by editing Joe's files. [RECOMMENDED]
3. **A compatible skeleton is not proof of compatibility.** Every animation clip, IK behaviour, facial morph target and limit must be
   validated explicitly on the new character. [RECOMMENDED; see the evidence in §5 and §8 for why.]

## Two constraints that shape everything below

- **[VERIFIED] The engines are single-character and Joe-specific.** The Stage 4.1 compiler loads Joe's accepted IK take
  (`LOCO_BLEND = v3/final/v3_ik.blend`) and Joe's face candidate (`s3b/cand/MC01_v3_FACE_CANDIDATE_s3b.blend`); the Stage 4.1,
  Stage 5 and Stage 6 code addresses the armature object by the name `Joe_Rig`; the Stage 6 dependency manager verifies Joe's
  frozen manifests. **[RECOMMENDED]** A released MC_02 can't appear in an episode until a separately approved new engine version
  supports more than one character. That engine work is outside this playbook and must not happen during episode production.
- **[VERIFIED] Joe's limits were measured on Joe.** Safe ranges come from deformation sweeps of Joe's own mesh and weights
  (`ub/pkg/RIG_INSPECTION_REPORT.md`, `ub/sweep_limits.py`), e.g. head ≈ 4–5° before a jaw/neck weight seam creases, a look-up ceiling
  of ≈ 23° where the neck skin reaches the collar, and a shoe heel weighted to the shin. These are properties of Joe's geometry and
  weights, not of the skeleton, so they can't be assumed for another character.

## Lifecycle at a glance

| # | Phase | Gate |
|---|---|---|
| 1 | Concept and story purpose | **Owner approves the brief** |
| 2 | Visual reference and style match | **Owner approves direction** |
| 3 | Sourcing or modelling | Licence and source recorded |
| 4 | Proportion and silhouette review | **Owner reviews turnaround** |
| 5 | Skeleton compatibility (22 bones) | Automatic checks |
| 6 | Rigging, skinning, deformation sweeps | Measured limits report |
| 7 | Textures and materials | Automatic checks + preview |
| 8 | Face morph planning and build | **Owner reviews expressions** |
| 9 | Library compatibility tests (Stage 1, Stage 2, locomotion, Stage 3B) | Per-clip QC |
| 10 | Foot-lock, deformation and expression tests | Per-clip QC |
| 11 | Preview and consistency review | **Owner reviews** |
| 12 | Candidate quarantine | Ongoing |
| 13 | Master promotion, packaging, manifest | **Owner approves release** |
| 14 | Immutable protection and change management | New version only |

---

## 1. Character concept and story purpose

- **[RECOMMENDED]** Write a brief: the character's role next to Joe, which formats need them, what they must do on screen (walk,
  react, specific expressions), and the ID they will carry (`MC_02`). Owner approves.
- **[RECOMMENDED]** Plan only actions the rig standard supports (see §5): no finger gestures, no hand-to-face, no contact with props.

## 2. Visual reference and style matching

- **[VERIFIED]** Joe is a realistic adult male (short dark hair, white crew-neck T-shirt, khaki shorts, sneakers), 1.72 m tall,
  metres, feet at origin, facing −Y in Blender, about 53k triangles across 9 meshes and 12 materials (`out/README.txt`,
  CHARACTER_MASTER).
- **[VERIFIED]** The environment look keeps the character "crisp and untouched": painterly compositing applies to the environment
  only (Warm Studio style profile intent).
- **[RECOMMENDED]** Match Joe's level of realism, texture resolution and polygon budget so both read as one cast under the same
  lighting. Present a turnaround next to Joe at the same scale before going further.

## 3. Modeling or approved sourcing options

- **[VERIFIED]** Joe was **sourced, not modelled in this studio**: the original upload `joe-realistic-human-3d-model.zip` contains
  `source/Joe.zip` (`Joe.c4d`, `Joe.fbx`, `Joe.usdc`, dated 2024-04-24) and textures. Importing `Joe.fbx` shows 9 meshes,
  **no armature, no vertex groups and no shape keys**, so the rig, weights and morphs were all added here.
- **[VERIFIED]** Joe's 20 textures are byte-identical to the original upload (CHARACTER_MASTER).
- **[UNCONFIRMED]** Where the source model was obtained and under what licence. No licence or source record was found in the files.
- **[RECOMMENDED]** Allowed routes for MC_02: (a) a purchased or licensed model with the licence file stored next to the source,
  (b) a model built for the studio with ownership recorded, (c) a generator only if its terms allow commercial use and the output is
  reviewed like any other source. Keep the untouched source archive and its SHA-256 as the first entry of the character's history.
- **[RECOMMENDED]** Require separate meshes for clothing layers and a clean, closed head mesh suitable for morph targets.

## 4. Proportion and silhouette review

- **[VERIFIED]** Joe's master keeps the original A-pose and scale (`out/README.txt`).
- **[RECOMMENDED]** Normalise scale to metres, feet on z = 0, facing −Y, before rigging; keep the source pose. Review front, side and
  three-quarter silhouettes next to Joe at 9:16 waist-up and medium framing. Check that hands, feet and head proportions read
  clearly at phone size.

## 5. Compatibility with Joe's 22-bone skeleton

- **[VERIFIED]** Joe's rig: armature object `Joe_Rig`, 22 deform bones with Mixamo names (`mixamorig:` prefix): Hips, Spine,
  Spine1, Spine2, Neck, Head, Left/Right Shoulder, Arm, ForeArm, Hand, UpLeg, Leg, Foot, ToeBase. No finger, toe-end, face or IK
  control bones; IK is applied at runtime by `ik_lock.py` (RIG_SPECIFICATION).
- **[VERIFIED]** Bone orientations are **not Mixamo-standard**: the glTF import re-orients rolls, and animation is authored in a
  body frame (RIG_INSPECTION_REPORT §1). Matching bone names alone therefore does not make clips transfer correctly.
- **[RECOMMENDED]** Build MC_02's skeleton with the same 22 names, hierarchy, parent order and roll conventions, verified
  programmatically against Joe's armature data (read-only): names, parents, rest-pose orientation conventions. Record the comparison
  report in MC_02's package.
- **[RECOMMENDED]** Keep MC_02's armature in MC_02's own file. Whether its object name stays `Joe_Rig` or changes is an engine
  decision for the multi-character engine version; don't pre-empt it.

## 6. Rigging, skinning and deformation tests

- **[VERIFIED, partial]** `STUDIO/APPROVED_ASSETS/CHARACTERS/MC_01_JOE/rigging_history/` keeps scripts dated 2026-11-21 whose comments describe Joe's rigging: `rig.py`
  (flatten hierarchy and apply transforms; skeleton with Mixamo names; heat weighting via automatic weights on joined proxy copies,
  transferred to the original meshes and lightly smoothed; skull and jaw locked to Head, throat kept on Neck), `fix_legs.py`
  (knee weight smoothing; shorts follow leg skin), `fix_sleeves.py` (armhole blend) and `finalize.py`.
- **[UNCONFIRMED]** Whether these exact scripts, run in this order, produced the v1 files byte-for-byte. They are not in any frozen
  manifest and were not re-run for this document.
- **[VERIFIED]** Later rig corrections were made as new versions with validation: v2 corrected a rig-test issue and accepted IK
  foot-lock (`IK_TEST_REPORT.md`); v3 (T2) changed only the lower T-shirt weights (144 of 1,085 shirt vertices, 0–8.94 cm above
  the hem) and was validated with shorts penetration 9/266 sampled frames > 2 mm (v2: 173) and 0 shirt-under-shorts intersections
  (`pkg_v3/MC01_v3_validation_report.md`).
- **[VERIFIED]** Joe's known limits found by measurement: jaw/neck seam above ~5° head rotation, look-up ceiling ~23°, heel weighted
  to the shin (lift 3–4.5 mm in weight shifts), a small gap under the sleeves when arms rise above the shoulder (RIG_INSPECTION_REPORT;
  `out/README.txt`).
- **[RECOMMENDED]** For MC_02: rig with a recorded, re-runnable script; then run deformation sweeps per joint (the same method as
  `ub/sweep_limits.py`) and write **MC_02's own measured limits table**. Inspect clothing penetration across the full locomotion and
  Stage 1/2 range, and fix problems as new MC_02 candidate versions with before/after numbers. Never copy Joe's limits as MC_02's.

## 7. Texture and material standards

- **[VERIFIED]** Joe: 20 textures in `MC01_v3/textures/`, each hashed in `frozen/mc01_v3_master.sha256`; the master `.blend`
  references them by relative path (`//textures/…`, read 2026-12-04); 12 materials.
- **[VERIFIED]** Environment scenes reference Joe's textures from the protected master in place, never copied (Stage 6 scene
  assembler; Warm Studio registry `character_reference`).
- **[RECOMMENDED]** MC_02 keeps its textures in its own master folder with relative paths, consistent naming, no texture shared
  with or pointing into `MC01_v3/`, and a resolution similar to Joe's. Test under the Warm Studio lighting profiles for skin and
  clothing that read as the same cast.

## 8. Face expression and shape-key planning

- **[VERIFIED]** Joe's master has **no shape keys**. The 34 morph targets live in a separate candidate file,
  `s3b/cand/MC01_v3_FACE_CANDIDATE_s3b.blend`, created by `s3/face_candidate.py`: it opens the read-only master and adds procedural
  shape keys to the Face, Eyes and Mouth meshes, saving to a new file. Basis = the master's vertex positions; no bones, weights,
  topology, UV or material changes (Stage 3A architecture decision, Option A: morph targets only).
- **[VERIFIED]** Joe's face layers own separate channels: EXPRESSION (brows, lids, cheeks, mouth shapes, LIPS_PART, JAW_OPEN),
  BLINK (BLINK_L/R, BLINK_HALF_L/R), GAZE (EYES_LOOK_*), with LIPSYNC reserved and unused; `JAW_OPEN_TEETH` is coupled to `JAW_OPEN`
  (FACE_LIBRARY).
- **[VERIFIED]** The face library's 12 expressions, 6 transitions and 5 face-body tests drive these morphs by name through
  `s3b/s3b_lib.py`.
- **[RECOMMENDED]** Morph targets are tied to each mesh's vertex order and shape. Joe's morphs can't be copied onto MC_02. Build
  MC_02's morph set on MC_02's own face meshes, in MC_02's own candidate file, with the **same morph names and channel ownership**
  so the expression system can drive it, and verify each morph visually and numerically (§10).

## 9. Facial limits and expression consistency

- **[VERIFIED]** Joe's limits: sustained jaw ≤ 0.4, brief accents ≤ 0.5, quick blinks only (≤ 0.35 s), gaze ±16° yaw, +10°/−12°
  pitch, no lip-sync (FACE_LIBRARY; owner's standing rules).
- **[RECOMMENDED]** Apply the same studio-wide rules to MC_02 as a starting point (no lip-sync, quick blinks, jaw caps), then
  measure MC_02's own gaze range and the weight at which each morph starts to break, and record MC_02-specific limits. Where MC_02's
  measured limit is lower than the studio rule, the lower value wins.
- **[RECOMMENDED]** Check that each of the 12 expressions reads as the same emotion on MC_02 as on Joe at medium close-up on a phone,
  using a side-by-side sheet.

## 10. Compatibility tests against the approved libraries

- **[VERIFIED]** What exists for Joe: Stage 1 upper-body library (21 clips; QC per clip: sole slip, pelvis drift, knee flips, limits,
  peak angular speed, overshoot; `ub/pkg/QC_SUMMARY.md`); Stage 2 comedic layer (33 = 24 presets + 5 combos + 4 walking tests; QA
  covers asset integrity, pass criteria, walking integration, blending and unsafe-combination rejection, determinism, export and
  visual review; `s2/pkg/STAGE2_QA_REPORT.md`); accepted locomotion and IK (`loco.py`, `ik_lock.py`, `loco_checks.py`: slip,
  penetration, stance float, knees, ankle twist, foot spacing, stop stance, speed tracking, hip smoothness, mesh stretch, lock
  correction, asset fingerprint); Stage 3B face (QA covers restrictions on every frame, deformation every 3rd frame, readability,
  export and playback, determinism).
- **[VERIFIED]** The library builders read Joe's approved GLB and are written for Joe's files and limits (`ub/ub_lib.py`,
  `s2/s2_lib.py`, `loco.py` headers).
- **[RECOMMENDED]** Re-run every library on MC_02 into **MC_02's own candidate output files** (never Joe's libraries' folders),
  using copies of the frozen library code pointed at MC_02's candidate master. Each clip gets the same per-clip QC as the Joe
  version. Expect some clips to fail; record them as not available for MC_02 rather than altering the approved library code.
- **[RECOMMENDED]** A clip is available for MC_02 only when it passes on MC_02 and the owner has reviewed it.

## 11. Animation deformation and foot-lock tests

- **[VERIFIED]** Joe's foot-lock pins contacting shoe vertices where they first touch and corrects the foot target from the FK
  ankle (`ik_lock.py`); the accepted envelope is 0.6–1.6 m/s, corners ≤ 120°, turns in place ≤ 90° (RIG_SPECIFICATION).
- **[RECOMMENDED]** On MC_02, run the full locomotion suite (start, accelerate, decelerate, curve, direction change, stop, turn in
  place) and the IK lock with `loco_checks.py` copies; record slip, penetration and stance float per segment. Derive MC_02's own
  speed and turn envelope if the results differ from Joe's.

## 12. Facial and body expression tests

- **[VERIFIED]** Joe's five face-body tests pair approved body clips with face clips without editing either
  (e.g. COMBO3_SARCASTIC_SHRUG = Stage 2 SARC_SHRUG_FULL + deadpan → smirk), because body layers drive bones and face layers drive
  morph weights (STAGE3_RIG_ARCHITECTURE).
- **[RECOMMENDED]** Repeat all five combinations on MC_02 and add a two-character framing test (Joe and MC_02 in one waist-up
  shot) for scale, eye-line and lighting consistency. No limb may be cut at a joint in any test frame.

## 13. Preview and approval gates

- **[VERIFIED]** Visuals come before approval; nothing is promoted automatically; filenames prove nothing (APPROVAL_RULES).
- **[RECOMMENDED]** Gates, each recorded in `APPROVED_ASSETS/CHARACTERS/MC_02_<NAME>/APPROVAL_RECORDS/APPROVAL_LOG.md` with the date,
  the evidence shown (with hashes) and the owner's words: brief (§1), direction (§2), turnaround (§4), rig and measured limits (§6),
  expressions (§8–9), library results (§10–12), release (§15).

## 14. Candidate quarantine

- **[VERIFIED]** Joe's history kept every iteration separate and labelled: source, v1 optimised, an intermediate, v2, an earlier
  v3 trial (`cand/Joe_rigged_v3cand.*`, superseded, **not** the master) and v3 (T2) (CHARACTER_MASTER history table).
- **[VERIFIED]** Joe's facial work also stayed in candidate files (`s3/pkg/candidate/…_s3a.blend`, `s3b/cand/…_s3b.blend`) rather
  than in the master; the frozen face manifest is still named `stage3b_candidate` (Q8).
- **[RECOMMENDED]** Keep all MC_02 work under its own candidate folder (for example `candidates/MC_02/`), never in `MC01_v3/` or any
  library folder, with every candidate version numbered and never overwritten.

## 15. Final master promotion and versioned release packaging

- **[VERIFIED]** Joe's master is a folder (`MC01_v3/`) holding `MC01_v3_Joe_rigged.blend`, `.glb`, `.fbx` and `textures/`, frozen by
  `frozen/mc01_v3_master.sha256`; the validation report and asset hash comparison sit in `pkg_v3/`; the packaged candidate became the
  master byte-for-byte (`MC01_v3/` = `pkg_v3/MC01_v3_candidate/`).
- **[RECOMMENDED]** Promote MC_02 by copying the approved candidate byte-for-byte into `MC02_v1/` (same file set: `.blend`, `.glb`,
  `.fbx`, `textures/`), with a separate face-morph file if morphs stay outside the master, and freeze it with
  `frozen/mc02_v1_master.sha256`. Write `STUDIO/APPROVED_ASSETS/CHARACTERS/MC_02_<NAME>/` with CHARACTER_MASTER, RIG_SPECIFICATION
  (including MC_02's measured limits), ANIMATION_LIBRARY (which clips pass), FACE_LIBRARY and PROTECTED_FILES.
- **[RECOMMENDED]** Publish MC_02's binaries as their own GitHub Release bundle (for example `MC02_v1`) and add them to
  `assets.lock.json`, the guard hook, deny rules, CODEOWNERS and CI protected paths, through a pull request the owner approves;
  verify with a clean restore.

## 16. Manifest, dependencies, checksums and approval evidence

- **[RECOMMENDED]** MC_02's package records: source archive and licence (with SHA-256), every master file's SHA-256, the rig script and
  its hash, the skeleton comparison report, the measured limits, the morph-set file and hash, per-library QC results, the approved
  previews (with hashes), the Blender version, and the approval log. Each dependency on shared code names the frozen manifest it was
  verified against.
- **[RECOMMENDED]** Never invent a value: any field that can't be filled from evidence is written as unknown and raised with the owner.

## 17. Immutable protection and change management

- **[VERIFIED]** Joe's master files are read-only, hash-locked and protected by the guard hook, deny rules, CODEOWNERS and CI; changes
  to an approved asset are new candidate versions approved separately (APPROVAL_RULES rule 2; Joe's v1 → v2 → v3 history).
- **[RECOMMENDED]** The same for MC_02: a fix is `MC02_v1.1` from a copy, re-validated against every library it affects and approved
  separately. Episodes record which character versions they used. `MC01_v4` / `v4-Face` remain unauthorised unless the owner approves them.

## Practical checklist

- [ ] Brief approved; ID assigned (MC_02)
- [ ] Direction approved; turnaround next to Joe reviewed
- [ ] Source archive and licence stored with SHA-256
- [ ] Scale, orientation and pose normalised
- [ ] Skeleton matches Joe's 22 names, hierarchy and roll conventions (report written)
- [ ] Rig built by a recorded script; deformation sweeps done; MC_02 limits table written
- [ ] Clothing penetration checked across locomotion and Stage 1/2 ranges
- [ ] Textures relative, in MC_02's own folder, nothing pointing into `MC01_v3/`
- [ ] Morph set built on MC_02's meshes with Joe's names and channel ownership; each morph verified
- [ ] Facial limits measured; stricter of studio rule and MC_02 limit applied
- [ ] Stage 1, Stage 2, locomotion/IK and Stage 3B re-run on MC_02 into MC_02's own outputs; per-clip QC recorded
- [ ] Face-body combinations and a two-character framing test reviewed; no limb cut at a joint
- [ ] Joe's master and libraries hash-verified unchanged after every step
- [ ] Owner release approval recorded; master frozen, bundled, locked and protected via PR; clean restore verified
- [ ] Episode use waits for an approved multi-character engine version

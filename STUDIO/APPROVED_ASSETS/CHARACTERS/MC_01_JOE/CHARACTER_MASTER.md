# MC_01 — Joe (Character Master)

## Authoritative master: MC_01 v3 (T2)
| File | SHA-256 (verified 2026-12-02 against `frozen/mc01_v3_master.sha256`) |
|---|---|
| `MC01_v3/MC01_v3_Joe_rigged.blend` | `9075078f90279dfd34b6fb310410c8a194e4a7751a4dd732e53cb558ffe3e5c7` |
| `MC01_v3/MC01_v3_Joe_rigged.glb` | `51fba7adb697c30d59b220871552285ff96e97b9972855dcb3a05f816bf001de` |
| `MC01_v3/MC01_v3_Joe_rigged.fbx` | `a26756b0ca5c123aa55375b0b7d02732a3b6660cc8fc0a49bbffddc5621febcf` |
| `MC01_v3/textures/` (20 files) | per file in [PROTECTED_FILES.md](PROTECTED_FILES.md) |

- **Naming:** the files are named "MC01_v3"; "T2" is the hem-weight setting set that shipped ("only the T2 settings are shipped", `pkg_v3/MC01_v3_validation_report.md`). No file carries "T2" in its name.
- **Status:** approved, immutable. Folder and files are read-only. `MC01_v4` / `v4-Face` are **not authorised**.

## What Joe is
A realistic adult male: short dark hair, white crew-neck T-shirt, khaki shorts, sneakers.

| Item | Detail (read from the master, read-only, 2026-12-02) |
|---|---|
| Meshes | Arms 10,332 · Face 6,988 · Hair 3,143 · Legs 3,014 · Shoes 1,202 · Shorts 1,145 · TShirt 1,085 · Mouth 840 · Eyes 764 vertices |
| Materials | Hand, Torso, Eyes, Face, Hair, Legs, Feet, Mouth, Shoes, Shorts, T-shirt, T-shirt_Sleeves |
| Shape keys | **none in the master.** The 34 facial morph targets live in the Stage 3B face candidate file (see FACE_LIBRARY) |
| Rig | `Joe_Rig`, 22 Mixamo deform bones (see RIG_SPECIFICATION) |
| Textures | 20 files, **byte-identical to the original upload** `joe-realistic-human-3d-model.zip` |

## History (verified against files)
| Version | Files | What changed | Status |
|---|---|---|---|
| Source | `/mnt/user-data/uploads/joe-realistic-human-3d-model.zip` | the original model | source, untouched |
| v1 "optimised" | `Joe_rigged_optimized.zip` (= `out/Joe_rigged.*`) | first optimised rigged baseline | superseded |
| (intermediate) | `out2/Joe_rigged.*` | rig iteration, no package | superseded |
| v2 | `Joe_rigged_v2.zip` (= `out3/Joe_rigged.*`) | rig-test issue corrected; IK foot-lock accepted (`IK_TEST_REPORT.md`) | accepted v2 baseline (`frozen/approved.sha256`), superseded as master |
| (trial) | `cand/Joe_rigged_v3cand.*` | earlier v3 trial | superseded; **not** the master |
| **v3 (T2)** | `MC01_v3/` (= `pkg_v3/MC01_v3_candidate/`, `MC01_v3_candidate_package.zip`) | **T-shirt hem correction:** lower T-shirt skin weights only, **144 of 1,085 shirt vertices, 0–8.94 cm above the hem**, blended toward the shorts surface; mesh, bind pose, other weights, skeleton, materials and textures unchanged | **approved master** |

**Validation (v3 report):**
- shorts penetration 9/266 sampled frames > 2 mm (v2: 173)
- 0 shirt-under-shorts intersections
- accepted locomotion scripts hash-identical
- accepted trade-off: the back hem looks slightly "tucked" in hip extension

## Related documents
- [RIG_SPECIFICATION.md](RIG_SPECIFICATION.md)
- [ANIMATION_LIBRARY.md](ANIMATION_LIBRARY.md)
- [FACE_LIBRARY.md](FACE_LIBRARY.md)
- [PROTECTED_FILES.md](PROTECTED_FILES.md)
- [APPROVAL_RECORDS/APPROVAL_LOG.md](APPROVAL_RECORDS/APPROVAL_LOG.md)

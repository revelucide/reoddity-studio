# MC_01 v3 — Pre-production Rig Inspection (Upper Body, Stage 1)

Source: `MC01_v3_Joe_rigged.{glb,blend,fbx}`; SHA-256 checked against the brief before work, and again after. All three OK. Files are read-only and were not changed.

## 1. Skeleton
- 22 bones, Mixamo names (`mixamorig:` prefix). Upper-body chain: Hips → Spine → Spine1 → Spine2 → Neck → Head, plus L/R Shoulder → Arm → ForeArm → Hand.
- No finger, jaw, eye, breathing or twist bones. No shape keys.
- **Bone orientations are not Mixamo-standard.** The glTF import re-orients bone rolls, and the .blend spine chain has local X = character right (−X world), Y = up, Z = back. All animation is authored in a **body-frame** (yaw = world Z, pitch = world X, roll = world Y; character faces −Y) and converted to each bone's real rest matrix at runtime (`ub_lib.apply_rotations`). No local-axis assumptions are made. Full table: `rig_axes.json`.

## 2. Measured safe limits (deformation sweeps, `sweep_limits.py`)
Safe means no strained edges (>30%) beyond baseline and no skin poking through the shirt.

| Bone | Yaw ± | Pitch down | Pitch up | Roll ± | Limiting factor |
|---|---|---|---|---|---|
| Head | **4°** | 4° | 5° | 4° | jaw/neck weight seam (see §3) |
| Neck | 20° | 15° | 8° | 8° | neck-base skin into collar |
| Spine2 | 12° | 15° | 15° | 6° | shirt shoulder strain at 15–20° yaw |
| Spine1 | 20° | 15° | 10° | 8° | shirt side panel strain at 10° roll |
| Spine | 20° | 10° | 8° | 6° | pelvis/shorts waistband |
| Shoulder (clav.) | elevate 6°, depress 4°, retract/protract 8° | | | | shirt strain at 15° elevation |

Resulting full-body ranges with the pelvis still: **head relative to chest ≈ ±24° yaw, chest chain ≈ ±52°, so total look yaw ≈ ±76° (presets use 35°, torso turns 28°), look down ≈ 26°, look up ≈ 23°, tilt ≈ 12°.** Turns wider than this need a coordinated feet/pelvis turn. That belongs to locomotion (turn-in-place), so it was not built here.

## 3. Structural issues (reported and withheld; nothing changed)
1. **Jaw/neck weight seam.** Along the jawline (x ±0.058, z 1.48–1.50) Head weight drops from 0.99 to 0.73 within 7 mm. Rotating the Head bone more than ~5° creases the jaw (+172% edge strain at 15° yaw). The library works around it by routing head turns through the Neck and chest. *Proposed fix (needs approval, would be v4):* smooth the Head/Neck weights on the Face mesh across that 2–3 cm band only. That is a skin-weight change, so it is withheld.
2. **Shoe heel weighted to the shin.** In weight shifts the heel rises ~3–4.5 mm as the knee flexes. The feet are locked (IK target error 1.1 mm max), so this is a weight-painting artifact, not foot slip. Changing it would mean editing approved weights, so it is withheld.
3. **No chest volume expansion.** There are no breathing bones or shape keys. Breathing uses small Spine1/Spine2/shoulder/neck rotations only, with no scaling. Adding a breath bone or shape key would be a structural change.
4. **Look-up ceiling (~23°).** Past that, the neck-base skin reaches the collar. This is a geometry/weight limit, so it is documented rather than fixed.

## 4. Locomotion compatibility
- The accepted `ik_lock.py` was used **unmodified**, run with `IK_POLE=fk`, for the stance clips. Hash checks on all 9 accepted scripts are OK.
- Walking layers (`COMBO_WALK_*`) write only upper bones (Spine–Head, shoulders). Legs, pelvis and shoes differ from `Loco_IK` by **0 mm**.
- The shirt-hem correction (v3 weights) is untouched, and hem poke stayed at 0 in every clip.

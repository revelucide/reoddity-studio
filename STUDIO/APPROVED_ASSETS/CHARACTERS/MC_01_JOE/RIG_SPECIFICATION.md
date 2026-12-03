# MC_01 v3 — Rig Specification

Read from `MC01_v3/MC01_v3_Joe_rigged.blend` on 2026-12-02 (opened read-only; the file's hash was unchanged after reading).

Armature object: **`Joe_Rig`** · **22 bones, all deform** · Mixamo naming (`mixamorig:` prefix) · no finger, toe-end, face or IK-control bones in the master.

## The 22 joints (name → parent)
| # | Bone | Parent |
|---|---|---|
| 1 | mixamorig:Hips | — (root) |
| 2 | mixamorig:Spine | Hips |
| 3 | mixamorig:Spine1 | Spine |
| 4 | mixamorig:Spine2 | Spine1 |
| 5 | mixamorig:Neck | Spine2 |
| 6 | mixamorig:Head | Neck |
| 7 | mixamorig:LeftShoulder | Spine2 |
| 8 | mixamorig:LeftArm | LeftShoulder |
| 9 | mixamorig:LeftForeArm | LeftArm |
| 10 | mixamorig:LeftHand | LeftForeArm |
| 11 | mixamorig:RightShoulder | Spine2 |
| 12 | mixamorig:RightArm | RightShoulder |
| 13 | mixamorig:RightForeArm | RightArm |
| 14 | mixamorig:RightHand | RightForeArm |
| 15 | mixamorig:LeftUpLeg | Hips |
| 16 | mixamorig:LeftLeg | LeftUpLeg |
| 17 | mixamorig:LeftFoot | LeftLeg |
| 18 | mixamorig:LeftToeBase | LeftFoot |
| 19 | mixamorig:RightUpLeg | Hips |
| 20 | mixamorig:RightLeg | RightUpLeg |
| 21 | mixamorig:RightFoot | RightLeg |
| 22 | mixamorig:RightToeBase | RightFoot |

## Consequences of the rig (decided, not limitations to fix)
- **No finger bones**, so no finger gestures; hands are open-hand only (Stage 2 decision).
- **No face bones.** Faces use morph targets only (Stage 3A decision: no facial bones, no weight or topology changes).
- **IK** is applied at runtime by the accepted scripts (`ik_lock.py`, `IK_POLE=fk`), not baked into the master.
- Stage 2 arm limits; no hand-to-face; no backward stepping.

## Accepted locomotion envelope (Stage 5 path rules)
- **Speed:** 0.6–1.6 m/s.
- **Corners:** ≤ 120° (slow down above 95°).
- **Turns in place:** ≤ 90° (larger turns split).
- **Cruise and lead-in:** ≥ 1 s cruise before a turn or stop; ≥ 1 s standing lead-in.
- **Checks:** `loco_checks.py` (slip, stance float, ankle twist).

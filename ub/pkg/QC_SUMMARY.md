# MC_01 Stage 1 — QC Summary

Data: `ub_qc.json`. Every clip is evaluated on the deformed mesh.

| Clip | Sole slip mm | Pelvis drift mm | Knee flips | Within limits | Peak °/s | Overshoot | Result |
|---|---|---|---|---|---|---|---|
| IDLE_NEUTRAL / RELAXED / ATTENTIVE | 0 | 0 | 0 | yes | ≤3.1 | – | PASS |
| SHIFT_LEFT / RIGHT | 4.5 * | 45 (intended shift) | 0 | yes | ≤3.8 | – | PASS* |
| SHIFT_FORWARD / BACK | 0.8 | 22 (intended) | 0 | yes | ≤3.1 | – | PASS |
| RETURN_NEUTRAL | 4.5 * | returns to 0 | 0 | yes | 3.6 | – | PASS* |
| LOOK_LEFT / RIGHT | 0 | 0 | 0 | yes | 85.5 | 0% | PASS |
| LOOK_UP / DOWN / HEAD_TILT | 0 | 0 | 0 | yes | ≤45 | 0% | PASS |
| TORSO_TURN_LEFT / RIGHT | 0 | 0 | 0 | yes | 25.7 | 0% | PASS |
| LOOK_RETURN_NEUTRAL | 0 | 0 | 0 | yes | 75 | – | PASS |
| COMBO_IDLE_LOOK / RELAXED_LOOKAROUND | 0 | 0 | 0 | yes | ≤77 | – | PASS |
| COMBO_IDLE_SHIFT | 3.8 * | intended | 0 | yes | 4.1 | – | PASS* |
| COMBO_WALK_HEAD / WALK_TORSO | legs/pelvis/shoes = locomotion (0 mm diff) | | 0 | yes | ≤127 (walk turn) | – | PASS |

\* Heel vertices rise 3–4.5 mm because the heel is weighted to the shin (approved weights; see the rig report, §3.2). The foot IK target is locked to within 1.1 mm.

**Deformation:** shirt, arm and hem strain is 0 in every clip. Neck skin shows up to 21–24 stretched edges (>30%) at full look/tilt poses, and the collar has 1–2 vertices of contact. Neck close-up renders at those poses look clean. Both come from the limits measured in the rig report.

**Breathing:** inhale 40% / exhale 50% / rest 10%. Period CV is 5.5–6% per cycle and amplitude CV 3.5%, so it does not read as mechanical. High-frequency energy is under 0.05% (no jitter). Feet and pelvis stay at 0 mm.

**Motion quality:** minimum-jerk easing, anticipation, the head leading the chest by 12%, and 0% overshoot on every look. Neutral → state transitions have no snap at clip start.

**Asset integrity:**
- Master GLB/.blend/.fbx SHA-256 OK
- 9 accepted locomotion scripts OK
- Export mesh, weights and materials identical to v3
- Khronos validator: 0 errors
- GLB round-trip: 21 clips, max joint error 0.06 mm

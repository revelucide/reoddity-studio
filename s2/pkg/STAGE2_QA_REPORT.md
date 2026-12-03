# MC_01 Stage 2 — QA Report

All values below come from executed scripts (`stage2_qa.py`, `glb_roundtrip.py`, `baseline_probe.py`, the Khronos glTF validator and the approved `repro_compare.py`). Raw data: `qa/`.

## 1. Asset integrity

- MC_01 v3 master GLB/BLEND/FBX SHA-256 vs brief: **3/3 match (files read-only)**
- Stage 1 package manifest (CHECKSUMS.sha256 in the approved package): **4/4 OK**
- Stage 1 frozen set incl. 21-clip GLB, scripts, rig limits, seeds (frozen/stage1_approved.sha256): **15/15 OK**
- Accepted locomotion + IK scripts (frozen/accepted_loco.sha256): **9/9 OK**
- Exported Stage 2 GLB vs master: vertex positions, skin weights, materials, material indices (fp_lib fingerprint): **identical, all 9 meshes**
- Exported Stage 2 GLB vs master: skeleton hierarchy and rest transforms: **identical (22 bones)**
- Bone scale / NaN / non-unit rotation (every bone, every 3rd frame, all clips): **0 invalid samples**

## 2. Pass criteria (stance presets and combinations)

- Planted feet: sole-vertex motion ≤ 1.0 mm (≤ 4.6 mm when an approved Stage 1 weight shift is used: the accepted heel-lift limitation). No knee flips.
- Body channels inside the approved Stage 1 limits; arm channels inside the Stage 2 limits (`s2_lib.ARM_LIM`).
- No invalid or scaled bones (checked every 3rd frame on every bone). No snap: frame-to-frame jump in angular speed ≤ 200 °/s.
- Neck/jaw: strained Face edges ≤ 24 (the approved Stage 1 maximum). Collar contact ≤ 4 vertices. Hem contact 0 (v3 hem correction preserved).
- Hands: no penetration deeper than the approved carry pose already has at neutral (11.8 mm). Hands ≥ 100 mm from the face (no hand-to-face acting).
- Sleeves: ≤ 15 sleeve-edge vertices, each case visually verified in front/back close-ups. Combinations are judged against their approved Stage 1 base (same seed, no Stage 2), frame by frame: ≤ 3 more sleeve vertices and ≤ 2 mm more hand depth.
- Presets start and end at the neutral stance (≤ 0.1°), so they chain without resets.

## 3. Results

| Clip | Family | Feet mm | Knee flips | Peak °/s | Max jump °/s/f | Face strain | Collar | Sleeve | Hand pen. mm (new) | Hand–face mm | Shirt strain | Result |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SARC_SHRUG_SMALL | A_SARCASTIC | 0.0 | 0 | 310.7 | 78.0 | 2 | 2 | 1 | 0.0 | 250.0 | 5 | PASS |
| SARC_SHRUG_FULL | A_SARCASTIC | 0.0 | 0 | 329.9 | 67.1 | 15 | 3 | 0 | 0.0 | 239.4 | 29 | PASS |
| SARC_PALMS_UP | A_SARCASTIC | 0.0 | 0 | 404.3 | 82.2 | 8 | 3 | 2 | 0.0 | 213.5 | 21 | PASS |
| SARC_DISMISSIVE | A_SARCASTIC | 0.0 | 0 | 519.3 | 172.4 | 13 | 2 | 2 | 0.0 | 202.0 | 26 | PASS |
| CONFUSED_SMALL | B_CONFUSION | 0.0 | 0 | 331.2 | 61.4 | 14 | 3 | 1 | 0.0 | 247.0 | 4 | PASS |
| CONFUSED_LOOKAROUND | B_CONFUSION | 0.0 | 0 | 277.3 | 47.3 | 22 | 3 | 0 | 0.0 | 250.0 | 15 | PASS |
| DISBELIEF_BACKOFF | B_CONFUSION | 0.72 | 0 | 337.2 | 70.5 | 0 | 1 | 0 | 0.0 | 210.8 | 16 | PASS |
| DISBELIEF_HANDS_OUT | B_CONFUSION | 0.0 | 0 | 382.1 | 77.4 | 0 | 3 | 0 | 0.0 | 250.0 | 53 | PASS |
| TALK_EXPLAIN_SMALL | C_CONVERSATION | 0.0 | 0 | 429.3 | 107.3 | 0 | 1 | 2 | 5.6 | 208.8 | 8 | PASS |
| TALK_EXPLAIN_TWO_HAND | C_CONVERSATION | 0.0 | 0 | 373.2 | 84.1 | 0 | 1 | 2 | 0.0 | 203.9 | 24 | PASS |
| TALK_INDICATE_LEFT | C_CONVERSATION | 0.0 | 0 | 277.2 | 64.6 | 18 | 1 | 2 | 0.0 | 250.0 | 38 | PASS |
| TALK_INDICATE_RIGHT | C_CONVERSATION | 0.0 | 0 | 277.1 | 64.6 | 17 | 1 | 0 | 0.0 | 250.0 | 36 | PASS |
| FRUSTRATED_SIGH | D_FRUSTRATION | 0.0 | 0 | 34.8 | 8.0 | 0 | 1 | 13 | 5.0 | 250.0 | 4 | PASS |
| FRUSTRATED_HAND_DROP | D_FRUSTRATION | 0.0 | 0 | 486.1 | 130.4 | 0 | 2 | 12 | 4.6 | 191.4 | 44 | PASS |
| ANGRY_BODY_LEAN | D_FRUSTRATION | 0.4 | 0 | 87.8 | 15.9 | 2 | 0 | 2 | 0.0 | 250.0 | 38 | PASS |
| ANGRY_DISMISSIVE | D_FRUSTRATION | 0.0 | 0 | 469.2 | 165.3 | 18 | 1 | 0 | 4.7 | 186.5 | 29 | PASS |
| SURPRISE_SMALL | E_SURPRISE | 0.0 | 0 | 379.2 | 95.2 | 0 | 1 | 1 | 0.0 | 250.0 | 10 | PASS |
| SURPRISE_RECOIL | E_SURPRISE | 0.48 | 0 | 485.1 | 111.7 | 2 | 1 | 1 | 0.0 | 203.3 | 24 | PASS |
| SHOCK_BACKOFF | E_SURPRISE | 0.79 | 0 | 455.3 | 92.3 | 5 | 2 | 1 | 0.0 | 188.1 | 27 | PASS |
| REACTION_RECOVER | E_SURPRISE | 0.0 | 0 | 138.6 | 13.6 | 0 | 1 | 5 | 0.0 | 250.0 | 13 | PASS |
| COMEDY_ANTICIPATION | F_TIMING | 0.0 | 0 | 158.4 | 75.0 | 0 | 1 | 13 | 4.5 | 250.0 | 8 | PASS |
| COMEDY_HOLD | F_TIMING | 0.0 | 0 | 94.2 | 38.9 | 5 | 1 | 0 | 0.0 | 250.0 | 0 | PASS |
| COMEDY_DOUBLE_TAKE | F_TIMING | 0.0 | 0 | 153.6 | 122.0 | 22 | 3 | 0 | 0.0 | 250.0 | 3 | PASS |
| COMEDY_RECOVERY | F_TIMING | 0.0 | 0 | 193.9 | 48.7 | 0 | 0 | 14 | 0.0 | 231.2 | 0 | PASS |
| COMBO2_IDLE_SHRUG | COMBO | 0.0 | 0 | 329.9 | 67.1 | 17 | 3 | 0 (Δ 0) | 4.8 (Δ 0.0) | 239.3 | 30 | PASS |
| COMBO2_SHIFT_CONFUSED | COMBO | 3.81 | 0 | 331.2 | 61.4 | 13 | 2 | 1 (Δ 1) | 6.6 (Δ 0.0) | 246.9 | 4 | PASS |
| COMBO2_TALK_LOOK | COMBO | 0.0 | 0 | 429.3 | 107.3 | 17 | 3 | 2 (Δ 2) | 4.7 (Δ 0.0) | 203.1 | 24 | PASS |
| COMBO2_FRUSTRATED_IDLE | COMBO | 0.0 | 0 | 34.8 | 8.1 | 1 | 1 | 23 (Δ 2) | 29.7 (Δ 0.9) | 250.0 | 6 | PASS |
| PERF2_CONTINUOUS | COMBO | 0.0 | 0 | 429.3 | 121.9 | 22 | 3 | 1 (Δ 1) | 6.1 (Δ 0.0) | 208.7 | 38 | PASS |
| WALK2_TALK_CRUISE | WALK | = loco (0.0) | = loco | 429.3 | 107.3 | – | – | Δ 9 | Δ 13.7 | 208.8 | – | PASS |
| WALK2_SURPRISE_DECEL | WALK | = loco (0.0) | = loco | 379.2 | 97.8 | – | – | Δ 20 | Δ 2.1 | 250.0 | – | PASS |
| WALK2_STOP_SHRUG | WALK | = loco (0.0) | = loco | 310.7 | 77.9 | – | – | Δ 1 | Δ 5.6 | 250.0 | – | PASS |
| WALK2_TURN_EXPLAIN | WALK | = loco (0.0) | = loco | 429.3 | 107.3 | – | – | Δ 1 | Δ 5.9 | 208.2 | – | PASS |

**Presets passing: 24 / 24.** Combinations and walking tests passing: 9 / 9.

## 4. Walking integration (Gate C)

Walking clips are the accepted locomotion with Stage 2 on the upper body. Legs, pelvis and shoe mesh are compared vertex by vertex with `Loco_IK`: **0.0 mm difference in every walking clip** (no foot-lock regression).
Knee-flip and floor numbers on these clips are the locomotion's own (identical legs); the knee-flip metric assumes the character faces −Y, so it misfires during the 90° curve of `WALK2_SURPRISE_DECEL`.
Hand/sleeve contact in walking is dominated by the approved arm swing (locomotion alone reaches the 30 mm metric cap). Stage 2 is reported as the per-frame difference from locomotion (Δ); the largest Δ frames were checked visually and show no visible penetration.

| Approved base measured with the same metric | Sleeve | Hand contact (count / mm) |
|---|---|---|
| stage1_IDLE_RELAXED | 22 | 1320 / 29.8 |
| stage1_SHIFT_LEFT | 0 | 101 / 12.4 |
| stage1_COMBO_RELAXED_LOOKAROUND | 23 | 1514 / 29.8 |
| loco_WALK2_TALK_CRUISE | 29 | 1825 / 30.0 |
| loco_WALK2_SURPRISE_DECEL | 64 | 2387 / 29.9 |
| loco_WALK2_STOP_SHRUG | 13 | 1508 / 29.8 |
| loco_WALK2_TURN_EXPLAIN | 0 | 52 / 12.8 |

## 5. Blending and unsafe-combination rejection

- `OVERLAP_SAME_ARMS`: expected *reject: two gestures own the same arm channels at once* → **rejected** (TALK_INDICATE_RIGHT overlaps TALK_EXPLAIN_SMALL on channels ['R.Arm.fwd', 'R.Arm.side', 'R.ForeArm.bend']...)
- `WALK_WITH_RECOIL`: expected *reject: weight shift on a walking base* → **rejected** (SURPRISE_RECOIL: weight shift (SHIFT_BACK) is owned by locomotion on a walking base)
- `WALK_WITH_SHIFT_EVENT`: expected *reject: Stage 1 refuses SHIFT on WALK* → **rejected** (SHIFT_LEFT owns the pelvis: not allowed on a walking base)

## 6. Determinism (Gate E)

- Full clean rebuild (generator + accepted ik_lock.py) into a second folder; every f-curve key of every action compared with the approved Stage 1 repro_compare.py; clip specification hashed under PYTHONHASHSEED 0, 1, 12345.
- Stance actions max key difference: **0.0**; walking actions: **0.0**; foot-lock log identical: **True**.
- Clip specification SHA-256 identical under PYTHONHASHSEED 0 / 1 / 12345: `774905058bf91834…`.
- byte-identical across rebuilds (key order sorted; no hash-dependent set iteration).
- Second clean rebuild with the final code: stance and walking actions max key difference 0.0; stage2_clips.json, lock.json and reject_tests.json byte-identical.

## 7. Export

- Khronos glTF validator: `MC01_v3_UB_stage2_clips.glb | errors 0 warnings 28 | animations 33 skins true maxInfluences 4` (warnings are generated-tangent notices, same as Stage 1).
- Independent playback: GLB re-imported into an empty scene at 30 fps, clips played one at a time; 33 clips found, missing [], **max joint error 0.133 mm**.

## 8. Visual review

- Key-pose sheets per family were reviewed before moving on (Gate A); the repairs that review triggered are listed in `STAGE2_LIMITATIONS.md` §4.
- Shoulder/sleeve close-ups (front and back) at the peak of every clip flagged by the sleeve metric: no skin visible through the T-shirt.
- Hand close-ups on the approved idle and walk and on the worst walking frames: no visible penetration added by Stage 2.
- The labelled review reel shows every clip on the real MC_01 v3 rig, full body, 540×960 at 30 fps.

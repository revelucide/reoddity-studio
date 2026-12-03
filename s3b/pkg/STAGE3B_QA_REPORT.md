# MC_01 Stage 3B — Facial QA Report (candidate s3b)

Every number comes from executed scripts. Raw data: `qa/`. A visual review of the rendered reel and the close-ups backs each verdict.

## 1. Asset integrity

- MC_01 v3 GLB/BLEND/FBX against the brief's hashes: **3/3 match**. Stage 1 package and frozen set, locomotion/IK scripts, Stage 2 package, and the frozen 3A candidate: **all unchanged**.
- 3B GLB against master (approved `fp_lib` fingerprint): vertex positions, skin weights, materials and material indices identical on all 9 meshes; skeleton identical: **True**. Added only: morph targets Face 29, Eyes 4, Mouth 1.
- No facial bones, no weight, topology, UV or material change.

## 2. Restrictions (checked on every frame of every clip)

| Clip | Longest full blink (frames ≥0.85) | Max jaw | Frames over 0.4 jaw | Max weight | Result |
|---|---|---|---|---|---|
| COMBO3_AWKWARD | 3 | 0.00 | 0 | 0.99 | PASS |
| COMBO3_DISBELIEF | 3 | 0.31 | 0 | 1.00 | PASS |
| COMBO3_FRUSTRATION | 0 | 0.13 | 0 | 1.00 | PASS |
| COMBO3_SARCASTIC_SHRUG | 3 | 0.00 | 0 | 1.00 | PASS |
| COMBO3_SURPRISE | 3 | 0.50 | 12 | 1.00 | PASS |
| EXP_01_NEUTRAL | 3 | 0.00 | 0 | 1.00 | PASS |
| EXP_02_DEADPAN | 3 | 0.00 | 0 | 1.00 | PASS |
| EXP_03_SARCASTIC_SMIRK | 2 | 0.00 | 0 | 1.00 | PASS |
| EXP_04_CONFUSED | 2 | 0.00 | 0 | 0.97 | PASS |
| EXP_05_DISBELIEF | 3 | 0.30 | 0 | 1.00 | PASS |
| EXP_06_ANNOYED | 0 | 0.00 | 0 | 0.96 | PASS |
| EXP_07_ANGRY | 0 | 0.12 | 0 | 1.00 | PASS |
| EXP_08_SHOCKED | 2 | 0.50 | 8 | 1.00 | PASS |
| EXP_09_PANIC | 2 | 0.37 | 0 | 1.00 | PASS |
| EXP_10_AWKWARD | 2 | 0.00 | 0 | 1.00 | PASS |
| EXP_11_LAUGHING | 0 | 0.38 | 0 | 1.00 | PASS |
| EXP_12_DISGUSTED | 2 | 0.00 | 0 | 1.00 | PASS |
| TR_ANNOYED_TO_ANGRY | 0 | 0.12 | 0 | 1.00 | PASS |
| TR_CONFUSED_TO_SHOCKED | 3 | 0.50 | 6 | 1.00 | PASS |
| TR_DEADPAN_TO_SMIRK | 3 | 0.00 | 0 | 1.00 | PASS |
| TR_NEUTRAL_TO_DISBELIEF | 2 | 0.31 | 0 | 1.00 | PASS |
| TR_PANIC_TO_RECOVERY | 3 | 0.38 | 0 | 1.00 | PASS |
| TR_SMIRK_TO_NEUTRAL | 3 | 0.00 | 0 | 1.00 | PASS |

Limits: blink fully closed for at most 3 frames; jaw ≤ 0.4 sustained and ≤ 0.5 only inside ≤ 0.5 s emphatic windows; gaze clamped to ±16° / +10° / −12°; all weights within 0–1.

## 3. Deformation (sampled every 3rd frame, all clips)

"Folds" are triangles whose orientation inverts. They are split into visible skin vs hidden inner mouth, and into blink frames (approved limitation, at most 3 frames) vs everything else.

| Clip | Folds outside blinks (visible skin) | Folds during blinks | Inner-mouth folds | Neck edges > 15% | Lid in eye (> 0.3 mm) | Teeth through skin | Seam: body + face → combined |
|---|---|---|---|---|---|---|---|
| COMBO3_AWKWARD | 0 | 18 | 0 | 0 | 1 | 0 | 0 + 70 → 70 |
| COMBO3_DISBELIEF | 2 | 19 | 0 | 15 | 1 | 0 | 0 + 29 → 29 |
| COMBO3_FRUSTRATION | 0 | 0 | 0 | 12 | 1 | 0 | 2 + 7 → 8 |
| COMBO3_SARCASTIC_SHRUG | 0 | 18 | 0 | 0 | 2 | 0 | 13 + 30 → 36 |
| COMBO3_SURPRISE | 17 | 18 | 4 | 15 | 1 | 0 | 2 + 61 → 63 |
| EXP_01_NEUTRAL | 0 | 18 | 0 | 0 | 1 | 0 | – |
| EXP_02_DEADPAN | 0 | 18 | 0 | 0 | 1 | 0 | – |
| EXP_03_SARCASTIC_SMIRK | 0 | 18 | 0 | 0 | 2 | 0 | – |
| EXP_04_CONFUSED | 0 | 15 | 0 | 0 | 1 | 0 | – |
| EXP_05_DISBELIEF | 2 | 19 | 0 | 14 | 1 | 0 | – |
| EXP_06_ANNOYED | 0 | 0 | 0 | 0 | 1 | 0 | – |
| EXP_07_ANGRY | 0 | 0 | 0 | 12 | 1 | 0 | – |
| EXP_08_SHOCKED | 13 | 25 | 4 | 14 | 1 | 0 | – |
| EXP_09_PANIC | 7 | 22 | 1 | 14 | 1 | 0 | – |
| EXP_10_AWKWARD | 0 | 18 | 0 | 0 | 1 | 0 | – |
| EXP_11_LAUGHING | 5 | 5 | 2 | 14 | 1 | 0 | – |
| EXP_12_DISGUSTED | 0 | 14 | 0 | 0 | 1 | 0 | – |
| TR_ANNOYED_TO_ANGRY | 0 | 0 | 0 | 12 | 2 | 0 | – |
| TR_CONFUSED_TO_SHOCKED | 13 | 18 | 4 | 14 | 1 | 0 | – |
| TR_DEADPAN_TO_SMIRK | 0 | 18 | 0 | 0 | 2 | 0 | – |
| TR_NEUTRAL_TO_DISBELIEF | 2 | 18 | 0 | 14 | 1 | 0 | – |
| TR_PANIC_TO_RECOVERY | 8 | 23 | 1 | 14 | 1 | 0 | – |
| TR_SMIRK_TO_NEUTRAL | 0 | 18 | 0 | 0 | 2 | 0 | – |

- **Folds outside blinks:** only in clips that open the jaw. All sit under the chin and at the mouth corners, sub-millimetre, and not visible in front, 3/4 or low under-chin close-ups (`qa/visual/`). Lid folds outside blinks: **0** in every clip.
- **Body + face seam:** combined ≤ body + face in every combo. The two add up without amplifying, and approved body clips are only copied, never edited.

## 4. Readability and distinctness

- Judged on the rendered peak frames at **phone size**, at medium-close-up framing (face about 150 px tall): `MC01_v3_FACE_s3b_mobile_readability.png`.

| Expression | Mobile read |
|---|---|
| EXP_01_NEUTRAL | n/a |
| EXP_02_DEADPAN | clear |
| EXP_03_SARCASTIC_SMIRK | moderate |
| EXP_04_CONFUSED | clear |
| EXP_05_DISBELIEF | clear |
| EXP_06_ANNOYED | moderate |
| EXP_07_ANGRY | clear |
| EXP_08_SHOCKED | clear |
| EXP_09_PANIC | clear |
| EXP_10_AWKWARD | moderate |
| EXP_11_LAUGHING | clear |
| EXP_12_DISGUSTED | moderate |

- At **waist-up** framing on a phone, the face is about 30 px tall and no expression is readable. That is a staging rule, not a preset defect: use medium close-up or tighter for facial beats.
- **Distinctness** (RMS face-shape distance between expression peaks, mm): closest pairs 01_NEUTRAL–02_DEADPAN 0.351, 02_DEADPAN–06_ANNOYED 0.566, 06_ANNOYED–12_DISGUSTED 0.699, 07_ANGRY–12_DISGUSTED 0.711.
  - Deadpan is a deliberately minimal change (lids, mouth press, timing).
  - Deadpan vs annoyed is separated mainly by the eye-roll and frown over time.

## 5. Export and independent playback

- Khronos glTF validator: `MC01_v3_FACE_s3b_clips.glb | errors 0 warnings 28 | animations 23 skins true maxInfluences 4`.
- Binary GLB check (no Blender): 23 animations, morph targets {'Eyes': 4, 'Face': 29, 'Mouth': 1}; every clip's morph weights match the source data (max error **0.0**); body channels present only in `COMBO3_*`: **True**.
- Blender re-import into an empty 30 fps scene: max deformation error **0.0005 mm** on the tested clips.
- Note: Blender's glTF importer clamps imported shape keys to 0–1. All library weights are ≤ 1.0 for that reason.

## 6. Determinism

- Clip data identical under different `PYTHONHASHSEED` values. A full rebuild (candidate → clips → bake → export) gives a **byte-identical GLB** and an identical candidate (all 34 morph targets).
- Seeds are explicit in `stage3b_seeds.json`.

## 7. Verdict

**All 12 expressions, 6 transitions and 5 body combos pass** the deformation, restriction, export and playback checks.
- Readability: 8 expressions are clear at phone size; 4 are moderate (smirk, annoyed, awkward, disgusted) and need close-up framing or body support.
- The facial system is **not yet production-ready**: lip-sync (Stage 3C) is outstanding, and the candidate is not promoted.

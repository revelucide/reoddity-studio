# MC_01 Stage 2 — Limitations, substitutions and repairs

None of the 24 presets is marked unsupported. Two requested qualities are delivered in a **simpler, validated form**, explained in §1. Nothing below required a change to the rig, the meshes, the weights, Stage 1, or locomotion.

## 1. Substitutions (reported, not silent)
1. **Palms-up is "palms turned in and up", not flat palms-up.** There are no forearm twist bones. The hand can rotate 105° from the carry pose, which is 45° past the mesh's own bind twist. At that point the palm faces the midline, tilted up roughly 20–35°, so it does not face the sky.
   - Shrugs and presentations read through forearm angle, open hands and head tilt instead.
   - Applies to `SARC_SHRUG_FULL`, `SARC_PALMS_UP`, `DISBELIEF_HANDS_OUT` and `TALK_INDICATE_*`.
2. **No backward step.** The approved locomotion has no backward walking (speed is never below 0). `DISBELIEF_BACKOFF`, `SURPRISE_RECOIL` and `SHOCK_BACKOFF` use the approved Stage 1 `SHIFT_BACK` weight shift instead: 20–22 mm of pelvis travel, feet planted, chest pulled away. A true step-back needs a locomotion extension, which would need your approval.

## 2. Measured deviations from STAGE2_FEASIBILITY.md
- **Forearm twist range is −30° to +105° (feasibility preferred ±30°).** The approved carry pose already pre-twists each forearm by 60°, so turning toward the palm *relieves* strain. Arm-skin strain against the bind mesh:

  | Twist | Strained edges |
  |---|---|
  | carry pose (0) | 364 |
  | +60 | 296 |
  | +105 | 326 |

  Every value up to +105 is below the approved carry pose, and the wrist looked clean in close-ups.
- **Elbow bend capped at 110° (feasibility allowed 135°).** Above about 100°, raised hands come close to the face, and hand-to-face acting is excluded. Every clip keeps the hands at least 188 mm from the face.

## 3. Conditions inherited from approved assets (unchanged)
- **Hand contact in the approved poses.** In the approved carry pose, the back of each hand already sits up to 11.8 mm into the shirt at the hip. In the approved relaxed idle and the locomotion arm swing, fingertips rest into the front of the shorts; the metric reaches its 30 mm cap.
  - Stage 2 is therefore judged against these as baselines: per-frame differences, with visual checks.
  - Fixing the contact would mean changing Stage 1 or locomotion, which is not authorized.
- **Heel lift with weight shifts (accepted Stage 1 limitation).** `COMBO2_SHIFT_CONFUSED` shows 3.8 mm.
- **Weight-shift presets are stance-only.** `DISBELIEF_BACKOFF`, `SURPRISE_RECOIL`, `SHOCK_BACKOFF` and `ANGRY_BODY_LEAN` cannot play over walking, because locomotion owns the pelvis. Such requests are rejected (see QA report §5).
  - Walk-compatible presets are flagged in `stage2_clips_meta.json`.
- **Head turns** go through the approved Stage 1 look system (Head bone ≤ 4–5°). Neck/jaw strain stays at or below the Stage 1 maximum (24); no new jaw creasing.

## 4. Minor visual notes
- **Sleeves:** hanging-arm acting (sigh, anticipation, recovery) touches the sleeve opening edge on up to 14 vertices. Front and back close-ups show no skin through the shirt.
- **Collar:** contact reaches 3–4 vertices in shrugs and startles, against 2 in Stage 1. Not visible in close-ups.
- **Camera:** `TALK_INDICATE_LEFT` looks shorter when the camera sits on his left, because the arm points toward the lens. Stage it from the front or the right; the mirrored right version shows the full gesture.
- **Fastest motion:** the deliberate backhand flicks in `SARC_DISMISSIVE` and `ANGRY_DISMISSIVE`, at up to 519°/s on the forearm. They are eased, with no snapping (largest speed jump 172°/s per frame, limit 200).

## 5. Repairs made during development (one targeted correction each, then rechecked)
| Found by | Problem | Repair |
|---|---|---|
| Axis calibration (palm normal measured) | Supination sign inverted on both arms | Sign mapping corrected in `s2_lib.ARM_AXES` |
| Gate A key poses | Elbow bends ~20° too high: full shrug read as "hands up" | Bend values reduced in all families (horizontal forearm ≈ 60°) |
| QA (hands into shorts, up to 30 mm) | Forward lean swung the hanging hands back into the thighs | Gravity-hang compensation (arms counter-rotate by the Stage 2 lean) plus outward clearance on shoulder drop |
| QA (sleeve 13–24 vertices) | Strong shoulder depression/retraction bunched the sleeves | Depression/retraction values reduced |
| QA (speed jumps 209–268°/s per frame) | Startle "pop" too abrupt | Pops lengthened by 0.06–0.1 s with symmetric easing |
| QA (shirt strain 103) | `SHOCK_BACKOFF` arm raise too high | Raise reduced (strain now 27) |
| QA (`FRUSTRATED_SIGH` 16 mm) | Slumped hands pressing into the shorts | Slight elbow bend in the slump (hands hang loose, forward) |
| Gate A/E key poses | Defensive hands rising in front of the face | Shock/recoil/back-off hands lowered to chest height |
| Determinism rebuild | Channel order depended on Python set/hash order | Sorted; spec hash identical under 3 hash seeds |
| QA development | Hand test confused by the open shirt hem and normals | Normal-independent radial test, hem zone excluded, baseline subtraction |
| GLB playback check | Importer defaulted to 24 fps and left all clips on active NLA tracks | Check imports at 30 fps and plays one clip at a time (export unchanged) |

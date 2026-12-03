# MC_01 Stage 3B — Facial Expression Library (candidate s3b, for approval)

**What it is:** 12 expression presets, 6 transitions and 5 face + approved-body test clips. They run on Joe's real face using **morph targets only**: no facial bones, no weight or topology changes. Built from the approved 3A candidate.
- Weights stay within 0–1 in every clip.
- The output is deterministic, with explicit seeds in `stage3b_seeds.json`.

## Presets
"Mobile read" is judged at medium-close-up framing on a phone-size frame (see QA report §4). Waist-up framing makes the face too small for any expression; there, Stage 2 body acting has to carry the emotion.

| ID | What carries it | Timing signature | Mobile read |
|---|---|---|---|
| EXP_01 Neutral | rest face, natural seeded blinks, tiny gaze drift | — | n/a |
| EXP_02 Deadpan | heavy lids (droop 0.8), pressed flat mouth, straight stare | slow 0.7 s onset, one slow deliberate blink, no spontaneous blinks | **clear** |
| EXP_03 Sarcastic smirk | one-sided smile + mouth pulled left, **opposite** brow up, eyes glance away and back | eyes lead (−0.1 s), mouth lags (+0.18 s) | moderate: reads best in motion and close-up |
| EXP_04 Confused | uneven brows (one raised, one knitted), mouth pushed aside, eyes up-left | eyes lead, mouth lags | **clear** |
| EXP_05 Disbelief | both brows high, eyes widened, small open mouth, corners down | brows lead, recovery blink | **clear** |
| EXP_06 Annoyed | eye-roll (up and across), lowered brows, heavy lids, pressed frowning mouth | the roll comes first, then the face settles | moderate: the eye-roll carries it in motion |
| EXP_07 Angry | hard brow-down, narrowed eyes, bared upper teeth | fast 0.3 s onset, fixed stare (no blinks) | **clear** |
| EXP_08 Shocked | wide eyes, brows high, open mouth with a 0.45 s jaw accent | 0.16 s pop, recovery blink after the hold | **clear** |
| EXP_09 Panic | worried inner brows, wide eyes **darting left and right**, stretched grimace | double blink at onset, seeded saccades | **clear** |
| EXP_10 Awkward | lopsided tight smile, worried brows, glance down and away (twice) | eyes lead, mouth lags | moderate |
| EXP_11 Laughing | full smile, squeezed eyes, raised brows, rhythmic mouth pulses (3.3 Hz) | pulses during the hold | **clear** |
| EXP_12 Disgusted | one-sided sneer (nose and upper lip), knitted brows, squint, look down and away | mouth leads | moderate |

Distinctness was checked so presets don't duplicate each other (QA report §4).
- **Angry vs laughing:** brows down vs up.
- **Shocked vs panic:** brows high vs inner-up, a still stare vs darting eyes.
- **Deadpan vs annoyed:** a neutral stare vs an eye-roll with a frown.

## Transitions (complementary crossfades: no weight build-up)
`TR_NEUTRAL_TO_DISBELIEF`, `TR_DEADPAN_TO_SMIRK`, `TR_CONFUSED_TO_SHOCKED`, `TR_ANNOYED_TO_ANGRY`, `TR_PANIC_TO_RECOVERY` (panic → relief exhale → neutral), `TR_SMIRK_TO_NEUTRAL`.

## Face + body test clips (approved body clips copied unmodified)
| Clip | Body | Face |
|---|---|---|
| COMBO3_SARCASTIC_SHRUG | Stage 2 `SARC_SHRUG_FULL` | deadpan → smirk |
| COMBO3_DISBELIEF | Stage 2 `DISBELIEF_HANDS_OUT` | disbelief |
| COMBO3_FRUSTRATION | Stage 2 `ANGRY_BODY_LEAN` | angry |
| COMBO3_SURPRISE | Stage 2 `SURPRISE_RECOIL` | shocked (face leads the recoil) |
| COMBO3_AWKWARD | Stage 1 `SHIFT_LEFT` | awkward |

## Layers and channel ownership
| Layer | Owns | Rule |
|---|---|---|
| EXPRESSION | brow, lid-shape (WIDE, LID_DROOP, SQUINT), cheek, mouth-shape, LIPS_PART, JAW_OPEN | absolute weights from preset data each frame, clamped 0–1 |
| BLINK | BLINK_L/R, BLINK_HALF_L/R | quick blinks only; while a blink fires, it **overrides** the expression's lid-shape keys |
| GAZE | EYES_LOOK_LEFT/RIGHT/UP/DOWN | clamped to the tested ±16° / +10° / −12° |
| LIPSYNC (Stage 3C) | JAW_OPEN, LIPS_PART, MOUTH_SHIFT/STRETCH, LIP_PRESS | reserved; will win over EXPRESSION on these mouth channels while speaking |
| coupled | JAW_OPEN_TEETH = JAW_OPEN | lower teeth always follow the jaw |

Face clips write only morph weights, and body clips write only bones, so they never conflict.

## How to use
- **GLB** (`MC01_v3_FACE_s3b_clips.glb`): 23 named animations. Face-only clips contain only morph-weight tracks; play them on top of any body clip. `COMBO3_*` clips contain both.
- **Blender** (`MC01_v3_FACE_s3b_library.blend`): every clip is an NLA track on the Face, Eyes and Mouth shape keys (plus the armature for combos).
- **New performances:** add segments to `stage3b_expressions.json` and run `s3b_clips.py` → `s3b_bake.py`. The same seeds give identical output.

# MC_01 — Face Library (Stage 3B)

**23 clips = 12 expressions + 6 transitions + 5 face-body tests · 34 morph targets** (verified 2026-12-02).
- **Method:** morph targets only. No facial bones, no weight or topology changes (Stage 3A decision, approved 22 Nov 2026).
- **Status:** your Stage 5.1/6 briefs treat it as approved and protected. The frozen manifest is named `stage3b_candidate` and the spec says "candidate s3b, for approval" (Q8).
- **No lip-sync:** Stage 3C is skipped/deferred.

| File | Where |
|---|---|
| `MC01_v3_FACE_s3b_library.blend` | `s3b/pkg/` (NLA tracks on Face/Eyes/Mouth shape keys) |
| `MC01_v3_FACE_s3b_clips.glb` | `s3b/pkg/` (23 named animations, 34 morph targets; body unchanged from v3) |
| `stage3b_expressions.json`, `stage3b_clips_meta.json`, `stage3b_seeds.json` | `s3b/pkg/` |
| Face shape-key carrier `MC01_v3_FACE_CANDIDATE_s3b.blend` | `s3b/pkg/candidate/` (frozen `stage3b_candidate.sha256`) |
| Spec / QA | `s3b/pkg/STAGE3B_EXPRESSION_LIBRARY.md`, `STAGE3B_QA_REPORT.md`, `STAGE3B_LIMITATIONS.md` |

## Approved expression set (12)
| ID | Expression | What carries it | Mobile read |
|---|---|---|---|
| EXP_01_NEUTRAL | Neutral | rest face, seeded blinks, tiny gaze drift | n/a |
| EXP_02_DEADPAN | Deadpan | heavy lids, pressed flat mouth, straight stare | clear |
| EXP_03_SARCASTIC_SMIRK | Sarcastic smirk | one-sided smile, opposite brow up, glance away/back | moderate |
| EXP_04_CONFUSED | Confused | uneven brows, mouth pushed aside, eyes up-left | clear |
| EXP_05_DISBELIEF | Disbelief | brows high, eyes widened, small open mouth | clear |
| EXP_06_ANNOYED | Annoyed | eye-roll, lowered brows, pressed frown | moderate |
| EXP_07_ANGRY | Angry | hard brow-down, narrowed eyes, bared upper teeth | clear |
| EXP_08_SHOCKED | Shocked | wide eyes, brows high, open mouth, 0.45 s jaw accent | clear |
| EXP_09_PANIC | Panic | worried brows, darting eyes, stretched grimace | clear |
| EXP_10_AWKWARD | Awkward | lopsided tight smile, worried brows, glance away | moderate |
| EXP_11_LAUGHING | Laughing | full smile, squeezed eyes, rhythmic mouth pulses | clear |
| EXP_12_DISGUSTED | Disgusted | one-sided sneer, knitted brows, squint | moderate |

`stage3b_expressions.json` also defines **RELIEF**. It is the end state of `TR_PANIC_TO_RECOVERY`, not a standalone clip.

## Transitions (6)
- TR_NEUTRAL_TO_DISBELIEF
- TR_DEADPAN_TO_SMIRK
- TR_CONFUSED_TO_SHOCKED
- TR_ANNOYED_TO_ANGRY
- TR_PANIC_TO_RECOVERY
- TR_SMIRK_TO_NEUTRAL

## Face-body tests (5)
| Clip | Body (unchanged approved clip) | Face |
|---|---|---|
| COMBO3_SARCASTIC_SHRUG | Stage 2 SARC_SHRUG_FULL | deadpan → smirk |
| COMBO3_DISBELIEF | Stage 2 DISBELIEF_HANDS_OUT | disbelief |
| COMBO3_FRUSTRATION | Stage 2 ANGRY_BODY_LEAN | angry |
| COMBO3_SURPRISE | Stage 2 SURPRISE_RECOIL | shocked |
| COMBO3_AWKWARD | Stage 1 SHIFT_LEFT | awkward |

## Channel layers and limits
| Layer | Shape keys | Rule |
|---|---|---|
| EXPRESSION | brows, lid shape (WIDE, LID_DROOP, SQUINT), cheeks, mouth shape, LIPS_PART, JAW_OPEN | absolute weights, clamped 0–1 |
| BLINK | BLINK_L/R, BLINK_HALF_L/R | quick blinks only (≤ 0.35 s); overrides lid-shape keys while firing |
| GAZE | EYES_LOOK_LEFT/RIGHT/UP/DOWN | ±16° yaw, +10°/−12° pitch |
| LIPSYNC | JAW_OPEN, LIPS_PART, MOUTH_SHIFT/STRETCH, LIP_PRESS | **reserved, unused** (Stage 3C deferred) |
| coupled | JAW_OPEN_TEETH = JAW_OPEN | lower teeth follow the jaw |

**Jaw:** sustained ≤ 0.4, brief emphatic accents ≤ 0.5. Faces read at medium close-up on a phone; at waist-up the body acting must carry the emotion.

# MC_01 — Body Animation Library

All libraries run on the unchanged MC_01 v3 rig. **Immutable:** don't rebuild, retime or edit without explicit authorisation.
Per-file hashes: [PROTECTED_FILES.md](PROTECTED_FILES.md).

## Locomotion + IK (accepted)
| Item | Detail |
|---|---|
| Scripts | `loco.py`, `ik_lock.py`, `loco_checks.py`, `loco_export.py`, `rsetup_loco.py`, `corr.py`, `fp_lib.py`, `hem_candidate.py`, `thigh.py` (project root), frozen in `frozen/accepted_loco.sha256` |
| Capabilities | walk start/stop, turns, path following (Stage 5 path generator drives `loco.py` through `pkg_v3/scripts/loco_run.py`), IK foot-lock |
| Evidence | `IK_TEST_REPORT.md` (planted-foot slip mean 0.26 mm/frame vs 1.31 FK), `LOCO_TEST_REPORT.md` |

## Stage 1 — upper body (21 clips) · `stage1_approved/` · approved Nov 2026
Files: `MC01_v3_UB_stage1_clips.blend`, `.glb`, `.json` (+ build/QA tooling), frozen in `frozen/stage1_approved.sha256`.

| Group | Clips |
|---|---|
| Idles | IDLE_NEUTRAL, IDLE_RELAXED, IDLE_ATTENTIVE |
| Weight shifts | SHIFT_LEFT, SHIFT_RIGHT, SHIFT_FORWARD, SHIFT_BACK, RETURN_NEUTRAL |
| Looks / turns | LOOK_LEFT, LOOK_RIGHT, LOOK_UP, LOOK_DOWN, HEAD_TILT, TORSO_TURN_LEFT, TORSO_TURN_RIGHT, LOOK_RETURN_NEUTRAL |
| Combinations | COMBO_IDLE_LOOK, COMBO_IDLE_SHIFT, COMBO_RELAXED_LOOKAROUND, COMBO_WALK_HEAD, COMBO_WALK_TORSO |

## Stage 2 — comedic upper body · `s2/pkg/`
**33 clips = 24 comedic presets + 5 combinations + 4 walking tests.** Your brief counts the 24 presets; the package exports all 33.
- **Files:** `MC01_v3_UB_stage2.blend`, `MC01_v3_UB_stage2_clips.glb`, `stage2_clips_meta.json` (layer, bone mask, walk compatibility, blending), `stage2_presets.json`, `stage2_seeds.json`.
- **Hashes:** verified against `STAGE2_ASSET_HASHES.json` (47/47). **No frozen manifest.**
- **Status:** the package README says "candidate for approval"; your Stage 4–6 briefs list it as approved and protected (open question Q8).

| Group | Clips |
|---|---|
| Sarcasm (4) | SARC_SHRUG_SMALL, SARC_SHRUG_FULL, SARC_PALMS_UP, SARC_DISMISSIVE |
| Confusion / disbelief (4) | CONFUSED_SMALL, CONFUSED_LOOKAROUND, DISBELIEF_BACKOFF, DISBELIEF_HANDS_OUT |
| Talking (4) | TALK_EXPLAIN_SMALL, TALK_EXPLAIN_TWO_HAND, TALK_INDICATE_LEFT, TALK_INDICATE_RIGHT |
| Frustration / anger (4) | FRUSTRATED_SIGH, FRUSTRATED_HAND_DROP, ANGRY_BODY_LEAN, ANGRY_DISMISSIVE |
| Surprise / shock (4) | SURPRISE_SMALL, SURPRISE_RECOIL, SHOCK_BACKOFF, REACTION_RECOVER |
| Comedy timing (4) | COMEDY_ANTICIPATION, COMEDY_HOLD, COMEDY_DOUBLE_TAKE, COMEDY_RECOVERY |
| Combinations (5) | COMBO2_IDLE_SHRUG, COMBO2_SHIFT_CONFUSED, COMBO2_TALK_LOOK, COMBO2_FRUSTRATED_IDLE, PERF2_CONTINUOUS |
| Walking tests (4) | WALK2_TALK_CRUISE, WALK2_SURPRISE_DECEL, WALK2_STOP_SHRUG, WALK2_TURN_EXPLAIN |

**Limits:**
- Open-hand gestures only.
- Head turns go through the Stage 1 look system.
- Fastest motion is the eased backhand flicks (≤ 519°/s, speed jump ≤ 200°/s per frame).
- Accepted heel lift with weight shifts (3.8 mm).

## Default standing idle · `library/motions/idles/` · approved 2026-12-23
`JOE_IDLE_RELAXED_V2` (240-frame loop, arms hanging loosely) is Joe's default stance in numbered episodes from EP002. EP001 keeps its own. Stage 6 applies it to the arms, hands and fingers while he stands (`s6/engine/stage6_idle.py`); the Stage 1 idles above are unchanged. Details: `library/motions/idles/README.md`.

## How engines use them
Stage 4/4.1 choose clips by story beat (gesture scoring, no repetition, deliberate stillness). Stage 5/6 layer them on the walking take. Clip choice is deterministic (seeded).

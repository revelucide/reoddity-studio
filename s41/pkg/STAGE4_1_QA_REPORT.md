# MC_01 Stage 4.1 — Refinements QA Report

**Status: refinements complete. Stopped for approval.** No unrestricted 40–60 s production has been started.
Approved Stage 4.0 is untouched and was re-verified: 24/24 files frozen, and the v4.0 engine still re-plans its approved plan byte-for-byte. All results are in `qa/stage4_qa_results.json`, written by `stage4_qa.py`.

**Narration:** synthetic TEST fixture (espeak-ng), bit-exact as before.

## Protected assets
| Set | Result |
|---|---|
| Masters | 3/3 |
| Stage 1 | 15/15 · 4/4 |
| Locomotion | 9/9 scripts · take unchanged |
| Stage 2 | 47/47 |
| Stage 3B | 35/35 · candidate 1/1 |
| Approved metadata files | 5/5 |

## 1. Camera readability (framing only)
**Rule.** Every important expression needs readable time of min(1.0 s, 60 % of its hold). Readable means the face is ≥ 150 px tall on the 960-px frame, turned ≤ 60° to camera, and in frame. Hands that the original framing kept must not be cropped by a fix.

**Resolver.** It runs against the real character pose. For each expression it tries fixes in order and keeps the first that passes:
1. tighter framing
2. a cut at a 3/4 angle (±25/40/55°)
3. rotating the shot

**Fixes applied:**
| Expression | Before | Fix | After |
|---|---|---|---|
| Walk-in smirk ("owned") | 0.0 s readable (profile) | 3/4 front track | 0.97 s |
| Final recovery smirk | 0.0 s readable | cut on the turn at 40° | 3.03 s at 155 px, both hands in frame |

**Result:** all 6 important expressions are readable. The 0.5 s awkward bridge expression is classed as transitional (reported, not enforced). No geometry, shape-key, material or library changes.

## 2. Real narration support
**New `force` mode.** It combines:
- PocketSphinx HMM forced alignment (local, free)
- acoustic-onset refinement
- an independent MFCC-DTW cross-check

**`review` mode** produces a waveform sheet plus a corrections template for each flagged anchor.

**Validation on real voices** (6 speakers, spliced, exact ground truth, 138 words):
| Words | Median error | Worst error | Bad anchors passed |
|---|---|---|---|
| Validated (19 %) | 0.012 s | 0.053 s | 0 |
| Unvalidated (81 %) | 0.029 s | 0.34 s | (never used for punchlines) |

**Policy.** Only exact, validated or manually corrected times may drive word-level beats. Anything else falls back to the phrase onset and is flagged. Strict mode blocks the plan.

**Test on the fixture audio through `force`:**
- 8 flags with fallback
- strict mode blocked
- 0 flags after the corrections file (word-level sync restored, anchors marked `manual`)

**Fixture regression:** the synthetic narration WAV and its timing reproduce bit-exactly.

## 3. Spatial continuity
**Locomotion** is one contiguous window of the approved take (232 → 438), then hold, turn, hold. The **largest hips step is 0.037 m per frame and there are no jumps** (v4.0 had a 7 m jump hidden by a cut). Feet drift 0.0 mm during holds. The path stays ≥ 2.30 m from the props.

**Compiler** now rejects any hidden position jump between locomotion pieces unless it is declared as `location_cut` (rejection test included).

**Shots:**
- The walk-in opens on an establishing pan from a fixed camera position.
- Static, push and reveal shots that start while he is still moving are composed on his settled pose.

## 4. Storytelling
Gestures are chosen by score: intention, emotion, comedic role/energy curve, scene context (stimulus side, walking vs standing), repetition penalties and protected stillness. The demo runs **without any per-beat direction file** (scene/props only).

**Demo choices:**
- **Walk-in:** walk arms only.
- **Reveal:** double take, chosen because a stimulus prop sits before a two-emphasis punchline.
- **Punchline → stare:** protected stillness.
- **"thought":** CONFUSED_SMALL.
- **"went home":** SARC_SHRUG_SMALL.

**Stress story** (5 consecutive "thinking" beats): no gesture repeated, stillness kept on 4 beats, and the variety comes from the scoring.

## Unchanged results
| Check | Result |
|---|---|
| Timing anchors | Double-take snap on "Leg" +0.000 s; reaction-zoom cut on "Every" −0.050 s; shock face +0.080 s; turn on "turned" −0.005 s |
| Jaw | 0.40 sustained / 0.50 emphatic for 0.47 s |
| Gaze | yaw −13.1…+14.4°, pitch −8.5…+8.0° |
| Blinks | 8, each ≤ 0.30 s |
| Lip-sync keys | none |
| Rejection tests | 9/9 (new: hidden world-space jump) |
| Determinism | planner, camera resolver, face and body rebuilds all identical |

## Export
- **MP4:** 540×960, 30 fps, 594 frames, 19.8 s, AAC, TEST label.
- **GLB:** 0 validator errors; morph weights match the blend within 1e-5; head pose exact; camera included.
- **Render cache:** frames are cached by per-frame state signature. Re-checking all 594 frames against the final blend reused all of them (0 re-rendered).

See `STAGE4_1_LIMITATIONS.md` and `STAGE5_READINESS.md`.

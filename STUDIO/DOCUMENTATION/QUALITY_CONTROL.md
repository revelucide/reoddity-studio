# Quality Control

**Principle:** every gate is a numeric comparison against a written limit, and it fails closed. Printing a number is not a pass. A technically passing video still needs a visual review of every shot, every transition and every punchline.

## Limits in force
| Area | Limit | Source |
|---|---|---|
| Face | sustained jaw ≤ 0.4; brief accents ≤ 0.5 (≤ 0.5 s); quick blinks only (≤ 0.35 s); gaze yaw ±16°, pitch +10°/−12°; ≤ 2 overlapping expressions; weights 0–1; no lip-sync keys | Stage 3A/3B; Stage 4 QA |
| Locomotion | accepted `loco_checks.py` envelope (slip, stance float, ankle twist, knee); in-place turns ≤ 90°; corners ≤ 120°; speed 0.6–1.6 m/s; ≥ 1 s cruise before turn/stop | Stage 5 path rules |
| Continuity | hips step ≤ 6 cm/frame inside a scene; no teleport; location changes are declared cuts | Stage 5/6 |
| Camera | face ≥ 150 px for readable expressions; facing ≤ 60°; head in frame ≥ 97%; no shot < 0.6 s; no stray frames; no unresolved environment collisions; 180° rule | Stage 4.1/5/6 |
| Assets | all frozen manifests and the ENV release verify; character fingerprint unchanged; every texture resolves | Stage 5.1/6 |
| Look | each scene's lights, world, render, colour management, compositor and materials equal the locked release | Stage 6 |
| Saturation | global p99 (HSV S on encoded sRGB, every pixel) ≤ 0.62; designated-accent p99 (verified masks) ≤ 0.75 | Policy 1.1.0 (`releases/ENV_WARM_STUDIO_v1.0/qc/stage5_1_saturation_policy_v1_1.json`) |
| Captions | text equals narration; markup valid; lines within the safe width; ≤ 2 lines; no face overlap; final word highlights only from validated or manual timings | Stage 6 |
| Audio | narration correlation > 0.95; −14 LUFS ±1; true peak ≤ −1 dBTP; no unexpected silence > 1.5 s; duration matches | Stage 6 |
| Media | resolution/fps/codec as specified; frame count exact; no black frames; no single-frame flicker; decodes cleanly | Stage 5.1/6 |

## The saturation exception (narrow)
- **EXC-S51-ACCENT-001:** accent p99 **0.840** (frame 154; shadowed sides of the terracotta treadmill rails) is accepted **only** for the exact approved GymDay frames, scene and masks.
- The exception is bound to their hashes. Any new render, frame, scene or mask set is measured against **0.75** again.
- **Global p99 0.5625 passed.**
- Preserved history, never rewritten:
  - original whole-frame audit 0.740 (232 frames > 0.62)
  - policy 1.0.0 accent result 0.840 → FAIL vs 0.75
  - the earlier 0.51/0.721 reporting error and its correction

  Files: `releases/ENV_WARM_STUDIO_v1.0/qc/` and `qc/audit_history/`.

## Anatomy and consistency (owner request 2026-12-26)
`s6/shot_engine/anatomy.py` reads the posed characters and the scene. Joints are read on every frame, contacts and visibility on every tenth. A finding counts only when the camera sees that part.

| Check | Limit | Level |
|---|---|---|
| Wrist bend / twist / total twist from the elbow | 85 / 78 / 115 deg | FAIL |
| Elbow or knee folded too far; knee bent backwards | 152 / 158 deg; 9 deg | FAIL |
| Finger bent backwards or sideways, folded too far; thumb | 28, 30, 112 deg; 72 / 62 / 88 deg per joint | FAIL |
| Head turned or tipped against the chest | 78 / 62 deg | FAIL |
| Finger or arm bone crosses an object; hand sunk into one | any; 6 mm | FAIL |
| Hand does not hold what it carries | thumb and three fingers, four fingers, or a pinch must touch | FAIL if the object moves, else LOOK |
| Caption over a face | 0.06 % of the picture | FAIL |
| Body part jumps in one frame, foot slides, floats or sinks, skin through clothes, face or hand cut by the frame, object vanishes | see `LIM` in the code | LOOK |

FAIL blocks a shot engine final. LOOK must be looked at. Stage 6 runs the same checks in TECHNICAL_QC on every compiled scene and reports them in `qc/anatomy_<scene>.json` without stopping. The checks do not judge taste, acting or whether a hold looks natural: the close-up review stays required.

## Brand visibility (report only, owner decision O10)
Preview QC lists which shots show the REODDITY mark and on what object, and confirms the mark never sits under the caption box or on a face. It reports; it does not fail a preview.

## Camera review (visual, owner 2026-12-24)
Part of the visual review of every preview; it adds no numeric gate and changes no limit. Watch at phone size muted, then with the narration, then frame by frame across the cuts, and check the first and last frame of every shot against `CAMERA_PLAN.md`:
- With the sound off, a viewer can follow each cause to its consequence.
- The reveal isn't given away early by framing, reflections or eye direction.
- Every camera move serves the purpose written in the plan. Nothing drifts just to keep moving.
- Screen direction, eyelines and prop positions hold across cuts.
- Each punchline lands on a settled frame with time to read it.

Report what was actually watched and found. Method: [CAMERA_DIRECTION.md](CAMERA_DIRECTION.md).

## Repair policy
1. Identify the failing stage, the affected scenes and frames, and the defect class.
2. Apply one targeted repair, re-run the dependent checks and re-render only what's affected.
3. If that fails: use a validated simpler shot, a compatible gesture or an approved alternate camera. Otherwise block and report.
4. Never modify approved global assets to hide a defect.

## Visual consistency
Compare representative frames of new work with [`../APPROVED_ASSETS/REFERENCE_MEDIA.md`](../APPROVED_ASSETS/REFERENCE_MEDIA.md). Any visible difference in Joe or the Warm Studio look is a defect until explained.

## Evidence locations
- Per-stage QA reports are inside each package (`*/pkg/*QA_REPORT.md`, `s51/STAGE5_1_*`, `s6/STAGE6_QA_REPORT.md`).
- Warm Studio QC index: [`../APPROVED_ASSETS/ENVIRONMENTS/ENV_WARM_STUDIO_v1.0/QC_RECORDS/QC_INDEX.md`](../APPROVED_ASSETS/ENVIRONMENTS/ENV_WARM_STUDIO_v1.0/QC_RECORDS/QC_INDEX.md).

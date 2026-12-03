# MC_01 Stage 5 — Automated Scene & Environment Production: QA Report

**Status: Gates A–H complete. Stopped for approval.** Nothing has been promoted: every new environment asset and the walking-path system remain candidates.

**Narration:** labelled synthetic TEST narration (espeak-ng). **The real-voice acceptance test is still pending**, because no real recording was supplied.

All numbers in this report come from `stage5_qa.py` (output: `qa/stage5_qa_results.json`).

## Gate A — protected assets
| Set | Result |
|---|---|
| MC_01 v3 masters | 3/3 |
| Stage 1 | 15/15 · 4/4 |
| Accepted locomotion/IK scripts | 9/9 |
| Approved Loco_IK take | unchanged |
| Stage 2 | 47/47 |
| Stage 3B | 35/35 · candidate OK |
| Stage 4.0 frozen | 24/24 |
| Stage 4.1 frozen | 69/69 (new manifest `frozen/stage4_1_approved.sha256`, checked against the delivered 4.1 package) |

Stage 5 writes only under `s5/`. The accepted `loco.py`, `ik_lock.py`, `loco_checks.py` and the approved `loco_run.py` scenario adapter are called unchanged. Details are in `STAGE5_MASTER_HASH_CHECK.json`.

*Process note:* the manifests were read at the start, but the full hash pass was run at the start of QA rather than before implementation. Every hash matched.

## Gate B — walking-path extension (`stage5_path_generator.py`)
**How it works:**
- It plans in marks, waypoints, facing and speed, and produces approved-style (speed, yaw) keys.
- It simulates the exact root integration `loco.py` uses. Simulation vs real take: 0.0 m difference on every test.
- It checks approved limits and collisions, then runs the accepted generator, foot-lock and checks.
- The result is placed in the world by an object transform only.

**Acceptance envelope:** the approved take's own check report.

| Test | Result | Stop error | Slip (mm) | Float (mm) | Knee flips |
|---|---|---|---|---|---|
| T1 straight | PASS | 0.01 m | 4.83 | 3.5 | 0 |
| T2 curved (S-curve) | PASS | 0.00 | 5.49 | 3.4 | 0 |
| T3 90° turn | PASS | 0.00 | 6.78 | 3.5 | 0 |
| T4 120° direction change (approved 1.3 s timing) | PASS | 0.00 (mark shifted 0.12 m, allowed) | 4.92 | 3.9 | 0 |
| T5 walk-and-stop (5 cm tolerance) | PASS | 0.00 | 4.85 | 3.3 | 0 |
| T6 stop-and-face-object | PASS, facing error 0.0° | 0.00 | 4.86 | 3.9 | 0 |
| T7 room entry through a door | PASS, 0 collisions | 0.00 | 5.70 | 3.5 | 0 |
| T8 exit toward doorway (two 78° in-place turns) | PASS, 0 collisions | 0.00 | 4.86 | 3.7 | 0 |
| N1 through a wall | REJECTED (collision) | – | – | – | – |
| N2 150° corner | REJECTED (> approved 120°) | – | – | – | – |
| N3 waypoints too tight | REJECTED | – | – | – | – |

The approved envelope is slip 6.23 mm, float 3.6 mm, ankle twist 22.1°; each check allows a 10% margin, and every passing test is inside it.

**Design faults found by testing and fixed** (before release, all in the new planner only):
1. **Too little steady walking.** Stopping or turning without at least 1 s of steady gait floated or slipped. The planner now requires it.
2. **Stance float on stops.** Stops floated 3.9–5.2 mm depending on the gait phase in which they began.
   - My first fix, nudging the speed by up to ±7%, did not hold up: stops away from 1.1 m/s still floated about 4 mm.
   - Replaced by: walk at the requested speed and move the stop up to the mark tolerance so it begins in the measured low-float phase (3.0–3.2 mm). Every move is reported.
3. **Short curves slipped.** They kept the approved average turn rate but exceeded the approved yaw *acceleration* (6.7–7.0 mm slip). Curve time now honours both. The approved 90°/2.5 s and 120°/1.3 s timings come out unchanged.
4. **Lead-in.** The accepted generator solves the knee pole at frame 5, so every take must open with ≥ 1 s standing, as the approved take does. A 0.2 s lead-in twisted the knees (27°), so this is now enforced.

## Gate C — environments (`stage5_environment_builder.py`, `stage5_painter.py`)
**Library:** 19 procedural assets in five categories: equipment, signage, architecture, decor, furniture. All are `quarantined-candidate`, each in its own .blend with registry entries.

**Lookup order:** approved → compatible → modular → procedural (cached by recipe) → quarantined. A recipe hash covers only that asset's generator, so changing one generator no longer invalidates the others.

**Gym:** room shell with painted walls and colour band, rubber-tile floor, entrance with door and GYM header, exterior vestibule with painted backdrop, two windows with painted city views (simulated depth), 3 treadmills, dumbbell rack, bench, plate tree, ball, kettlebells, mirror, posters, plants, and the **LEG DAY / EVERY DAY** sign. Lighting: reusable `gym_day` preset.

**Office (secondary test):** built from configuration only, no new code. It reused 2 cached assets (plant, window) and generated 6 new ones. MC_01 walks a generated route through its door to the desk mark and turns to face the desk: route PASS, 0 collisions, stop error 0.0 m, facing error 0.0°.

**Environment QA:** 0 footprint overlaps, 0 props outside the room, all wall items on walls, 0 floating floor props, 0 meshes without materials, 0 missing textures, 0 animated set pieces.

*Fixed:* the office chair's feet floated 2.5 cm in an earlier build; the asset generator was fixed and the library rebuilt clean.

## Gate D — props and interaction (`stage5_prop_system.py`)
- **Sign geometry:** at the stop, the sign is 41.5° to his left at 3.41 m, within the double take's look range.
- **Hands:** closest hand-to-prop distance is 0.335 m (treadmill); no contact.
- **Interaction requests:** grip, grasp, finger point and touch map to the open-palm indicate preset; fist and hand-to-face are refused.

## Gate E — performance integration (`stage5_scene_compiler.py`)
The Stage 4.1 engine runs unmodified as the performance controller:
- story analysis, gesture scoring, stillness, timing and face library
- the Stage 2 walk-layer body procedure
- the readability resolver

Stage 5 replaces only the locomotion source (one continuous take) and adds the set.

**Gestures:** COMEDY_DOUBLE_TAKE, CONFUSED_SMALL, SARC_SHRUG_SMALL, all approved.

**Timing:**
| Event | Offset from word |
|---|---|
| Double-take snap on "Leg" | 0.000 s |
| Exit turn on "turned" | 0.000 s |
| Reaction zoom | starts on the "Leg day" beat (−1.0 s before "Every"; the 4.1 planner merges the two cuts for this script) |
| Walk-in settle | 0.69 s after "Then he saw the sign" starts (the take must open standing for 1 s) |

**Face:** jaw 0.40 sustained / 0.50 emphatic; gaze yaw −12.0…+14.4°.

## Gate F — camera and continuity (`stage5_camera_integration.py`)
**Continuity:** one take, played 1:1. The largest hips step is 0.037 m per frame, with no jumps and 0 frames off the walkable floor. The closest hips-to-obstacle distance is 0.49 m (body radius 0.30). The largest character move across any cut is 0.037 m. Props are static and there are no scene transitions (`stage5_continuity_state.json`).

**Cameras:** 0 invalid frames (inside the set, not inside furniture, clear line of sight).
- The resolver fixed two unreadable smirks with 25° readability cuts.
- All 6 important expressions are readable for at least the required time.
- **Sign:** cap height 54.6 px in the reveal and 46.4 px in the medium shot. Both are readable.
- **180° rule:** no violations. The tracking → over-the-shoulder cut establishes the eye line (logged as information). The shoulder side is chosen to match the reaction close-up that follows.

**Fixes found in visual review:**
- An environment correction made one tracking shot jitter (0.47 m / 11 mm steps). Corrections are now applied per shot, never per frame.
- The 4.1 reveal composition cropped the more distant sign, so a new environment over-the-shoulder reveal frames head and sign together.

## Gates G–H — render and package
**MP4:** 540×960, 30 fps, 891/891 frames, 29.7 s, narration track, TEST label.

**GLB:** 0 errors (54 tangent warnings, as in earlier stages). Morph weights match the blend within 1e-5 and the head pose is exact. Includes the camera and the set.

**Determinism:** route solve, saved take scenario, scene plan, body rebuild (max diff 0.0) and all 19 assets regenerated give identical content hashes.

**Render caching:** each later fix re-rendered only the frames it changed (14–91 per pass; the rest were reused).

**Visual review:** the contact sheet and every fixed shot were inspected frame by frame.

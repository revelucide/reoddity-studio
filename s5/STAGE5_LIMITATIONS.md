# MC_01 Stage 5 — Limitations

## Narration
**Real-voice acceptance is pending.** The demo uses labelled synthetic narration, which is exact for that audio only. The Stage 4.1 aligner, correction file and strict mode are used unchanged. The earlier real-voice benchmark still holds: only about 19% of words validate automatically, so punchline words in real narration will usually need the review sheet.

## Walking paths (candidate)
- **Validated envelope only.** Speeds are 0.6–1.6 m/s. The stop is validated from 1.1 m/s. Corners are limited to 120° and must respect both the approved rate and the approved yaw acceleration. In-place turns are limited to 90°; larger turns are split into approved 90° pieces with a settle between them.
  - Anything outside this envelope is rejected, not attempted.
  - There is no backward stepping and no running.
- **Each take opens with 1 s of standing** (the accepted generator solves the knee pole at frame 5).
  - In the demo, this makes Joe settle 0.69 s after "Then he saw the sign" begins.
- **Stops move to the low-float gait phase.** A stop can shift by up to the mark tolerance (default 0.30 m; 0.05 m for precise marks), and every shift is reported.
  - Precise marks keep their position but may float up to about 4 mm, the approved take's level.
- **Ankle twist and stance float are near the approved maximums:** up to 21.4° (approved 22.1°) and 3.9 mm (approved 3.6 mm). Both are within the 10% acceptance margin.
- **Collision checks are 2D.** The hips are tested against footprints with a 0.30 m body radius, and hands against prop volumes. There is no full-body mesh collision.
- **Data-label mismatch (Stage 4/4.1, not fixed).** The Stage 4/4.1 registry labelled the locomotion segments from `loco.py`'s built-in scenario. The approved v3 take was built from `scenario_v3.json`, so its timings differ by 0.3–0.5 s.
  - Stage 4.1's outputs were validated on the real frames and are unaffected. Stage 5 reads the correct scenario.
  - Fixing the label requires changing protected Stage 4.1 data, so it is left for approval.

## Environments (candidates, quarantined)
- **Rendering is Workbench**, because EEVEE renders black and Cycles is too slow here. The painterly look comes from painted textures, studio light and cavity shading rather than real light bounces.
- **There is no ceiling.** High or wide shots can see above the walls into the background colour.
- **Windows and backdrops are painted planes** (simulated depth). The open door leaf is decorative and does not swing.
- **The asset library is small and functional** (19 assets). Shapes are primitive-based rather than modelled.

## Camera
- **The reaction zoom lands on "Leg day", not "Every".** The approved 4.1 planner merged the two cuts for this script. The shock expression still peaks on "Every".
- **One tracking shot is shot closer.** It was dollied in to 47% of its distance (19 mm) to clear a treadmill, which gives wider-angle perspective in that shot.
- **The over-the-shoulder reveal crops the shoulder at the frame edge,** which is standard for that shot. No limb is cut at a joint.

## Not done (needs approval or is out of scope)
- promotion of any Stage 5 asset or of the path system
- daily 40–60 s episode automation
- multiple locations or scene transitions in one demo (the transition metadata path exists but was not exercised)
- local-PC render optimisation
- lip-sync

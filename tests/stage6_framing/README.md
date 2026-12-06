# Stage 6 limb edge-framing gate: tests and evidence

- `test_framing.py`: pure-python unit tests of the cut rules, the held/transit gate and the whole-shot reframe (`python3 tests/stage6_framing/test_framing.py`).
- `results.json`: per-scene before (`main` cameras) / after (gate) numbers for EP_BENCH (gym/office) and EP_HOMEFIX (sandbox fixture), from full runs to CAMERA_VALIDATION / TECHNICAL_QC.
- Before/after sheets (final-tier renders of the worst cut frame of each reframed shot) are not committed (`*.jpg` is git-ignored); they are delivered to the owner with the PR for review (not stored in the repo).

Rule (s6/engine/stage6_framing.py): arms are taken from the baked rig (shoulder, elbow, wrist, fingertip). A frame edge that crosses a hand, or crosses
an arm within 7 cm of the wrist, is a gated cut; 8+ consecutive frames fail camera QC, shorter runs are reported as transits. Edges within 7 cm of an
elbow or shoulder are reported only (the approved waist_up preset frames near elbow height). Shots with gated cuts get one constant reframe for the
whole shot (focal length x0.85-1.30, pan/tilt up to 0.12 of the frame); the camera position never moves.

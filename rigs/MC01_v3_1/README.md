# MC_01 v3.1 (hands): Joe's rig, approved by the owner 2026-12-19 (O23)

| File | sha256 | Status |
|---|---|---|
| MC01_v3_1_Joe_hands.blend | 4c3c102aa0ab653c3568f9edc4daaad5f983e2e349101ecdb1a96e762ebcba86 | approved by the owner 2026-12-19 (O23); in use after this PR merges |

- Built by `tools/finger_rig/build_finger_rig.py` from a copy of `s3b/cand/MC01_v3_FACE_CANDIDATE_s3b.blend` (the
  rig Stage 6 renders, unchanged) with `tools/finger_rig/joints_L.json`.
- Changes: 30 finger bones, the hand weight split into finger groups (each vertex's total unchanged), limits,
  curl/spread sliders. Geometry, materials, face, shape keys and the 22 body bones are unchanged.
- MC_01 v3 files stay unchanged (never edited); v3.1 is the rig going forward. The standard is in
  STUDIO/DOCUMENTATION/HAND_SKELETON_STANDARD.md.

## Known issue (owner decision O23: leave for now)
- Joe's hand texture `Hands_BC.png` (unchanged from v3) has a smear on the inner wrist that reads like a small hole in
  palm-facing close-ups. The geometry has no hole. It isn't visible at full-body size. Tracked as WORKFLOW_DISCOVERY Q17.

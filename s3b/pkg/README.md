# MC_01 Stage 3B: Facial Expression Library (candidate s3b, for approval; not a master)

| File | What it is |
|---|---|
| `MC01_v3_FACE_s3b_review_reel.mp4` | 93 s at 30 fps on the actual face: 12 expressions, 6 transitions, 5 face + body clips (front and 3/4 close-ups; body clips show the body plus a face close-up) |
| `MC01_v3_FACE_s3b_contact_sheet.png` | Peak of every expression, front and 3/4 |
| `MC01_v3_FACE_s3b_mobile_readability.png` | Peaks at phone size (medium close-up) |
| `MC01_v3_FACE_s3b_clips.glb` | 23 named animations, 34 morph targets; body unchanged from MC_01 v3 |
| `MC01_v3_FACE_s3b_library.blend` | Editable project: every clip as NLA tracks on the face shape keys (plus the armature for combos) |
| `stage3b_expressions.json`, `stage3b_seeds.json` | Preset definitions and explicit seeds |
| `stage3b_clips_meta.json` | Per clip: layers, ownership, restrictions, peaks, blink times |
| `candidate/MC01_v3_FACE_CANDIDATE_s3b.blend` | The isolated 3B morph-target candidate |
| `scripts/` | `face_candidate.py` (KEYSET=s3b) → `s3b_clips.py` → `s3b_bake.py`; QA: `s3b_qa.py`, `glb_check.py`, `s3b_playback.py`, `distinct.py`, `fp_compare.py` |
| `STAGE3B_EXPRESSION_LIBRARY.md`, `STAGE3B_QA_REPORT.md`, `STAGE3B_LIMITATIONS.md`, `STAGE3B_MASTER_HASH_CHECK.json`, `STAGE3B_ASSET_HASHES.json`, `qa/` | Reports and evidence |

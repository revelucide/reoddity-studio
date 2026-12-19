# JOE_DANCE_REF_01: animation handoff pack

Reoddity Studio needs a 158-frame (5.27 s, 30 fps) dance for its character **Joe**, matching the reference video
move for move. This pack has everything needed to animate it and to check the result.

**The reference video is internal reference only.** Do not publish it or put it in any deliverable.

## What is in the pack

| Path | What |
|---|---|
| `reference/reference.mp4` | the reference dance (576x1024, 29.97 fps, 158 frames) |
| `reference/frames/f001.png .. f158.png` | every reference frame as PNG (`f001` = frame 1 of the animation) |
| `rig/Joe_v3_1.fbx` | Joe v3.1: rig (52 bones) + mesh, rest pose, metres, Z-up, faces -Y, textures embedded |
| `rig/Joe_v3_1.blend` | the same Joe alone in a Blender file, with the finger curl/spread controls |
| `rig/rig_dump.json`, `rig/hand_poses.json` | machine-readable bone list and the 8 hand poses |
| `RIG_SPEC.md` | bones, parents, rest orientations, rotation mode, limits, finger controls, hand poses, feet, scale, fps |
| `MOTION_FORMAT.md` | the three accepted delivery formats, with examples |
| `format/` | example files: `example_motion_5frames.json`, `example_keys.json`, `example_script.py` |
| `BEAT_TABLE.md`, `beats/reference_beats.json` | the 39 timed beats (snap / hold / flow) and the moves to keep |
| `HAND_MOMENTS.md`, `beats/hand_moments_reference.png` | the four hand moments with frame numbers |
| `tools/import_qa.py` | imports a delivered animation onto a copy of Joe and runs the QA |
| `tools/qa_render.py`, `sbs_v2.py`, `smoothness.py`, `cameras.json` | used by import_qa.py |
| `tools/export_joe.py`, `make_rig_spec.py` | how the rig files and RIG_SPEC.md were made (for the studio) |
| `tools/qa_selftest_v2_SUMMARY.md` | example QA output (self-test on the rejected v2 motion) |

## What to deliver

One file named `JOE_DANCE_REF_01` in one of these forms (details in MOTION_FORMAT.md):

1. `JOE_DANCE_REF_01.keys.json`: sparse key poses (schema `reoddity_keys/1`), easiest for pose-to-pose work;
2. `JOE_DANCE_REF_01.motion.json`: one full pose per frame (schema `reoddity_motion/1`);
3. `JOE_DANCE_REF_01.py`: a Blender Python script that animates `arm` (Joe_Rig) in a copy of `Joe_v3_1.blend`.

Rules: frames 1-158 at 30 fps; rotate any of the 52 bones; move only the Hips; feet stay on the floor without
sliding while planted; hands never touch the face; no changes to the mesh, bone rest positions or materials.
Match the reference timing (BEAT_TABLE.md) and keep the four signature moves listed there.

## Running the QA (the studio does this on return; anyone can run it)

Needs Blender 4.2+ (or the `bpy` Python module), ffmpeg, and a `python3` with numpy and Pillow (for the side-by-sides and smoothness). Run from this folder.

Quick checks (about a minute: feet, hand-to-face, finger limits):

```
python3 -I tools/import_qa.py --input JOE_DANCE_REF_01.keys.json --out qa_out --no-render
```

With Blender instead of the bpy module:

```
blender -b --python tools/import_qa.py -- --input JOE_DANCE_REF_01.keys.json --out qa_out --no-render
```

Full QA (renders 3 cameras x 158 frames with EEVEE; slow on a CPU-only machine, add `--jobs 2` on 4+ cores,
`--resume` after an interruption):

```
python3 -I tools/import_qa.py --input JOE_DANCE_REF_01.keys.json --out qa_out --jobs 2
```

Outputs in `qa_out/`:

- `JOE_DANCE_REF_01.motion.json`: the baked animation in the studio format;
- `JOE_DANCE_REF_01.blend`: a copy of Joe with the baked action;
- `sbs_reference_camera.mp4`: reference | Joe from the reference's low floor camera;
- `sbs_front.mp4`: reference | Joe from a chest-height front camera;
- `joe_front.mp4`, `joe_three_quarter.mp4`: Joe alone;
- `qa.json`, `QA_SUMMARY.md`: feet (lowest shoe point vs floor, slide while planted), hand-to-face distance,
  finger limit violations and smoothness.

Smoothness = frame-difference energy of the render: roughness (lower is smoother) and direction flips, compared with
the reference (roughness 0.176, 56 flips, 38 outside the snap hits, as measured by tools/smoothness.py). Extra flips are expected only on the snap hits.

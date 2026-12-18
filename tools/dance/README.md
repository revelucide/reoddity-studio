# Reference-dance capture and retarget (JOE_DANCE_REF_01)

Turns a short dance reference video into a motion clip on Joe's unchanged MC_01 v3 rig. Joe's master file is only
ever opened read-only; the clip is a new action saved in a copy. Built for the owner's task O21 (EP001, 2026-12-18).

Pose tools are not part of the pinned studio env; they run in a separate venv (cloud sandbox, CPU):
`python3 -m venv venv_pose && venv_pose/bin/pip install mediapipe opencv-python-headless onnxruntime scipy huggingface_hub`
(MediaPipe needs `libegl1 libgles2`). Model files: MediaPipe `pose_landmarker_{heavy,full}.task` (storage.googleapis.com),
DWPose `yzd-v/DWPose/dw-ll_ucoco_384.onnx` (Hugging Face, sha256 724f4ff2...1b843).

| Step | Command (VP = venv python, BP = studio python3 with bpy) |
|---|---|
| frames | `ffmpeg -i reference.mp4 -vsync 0 frames/f%03d.png` |
| silhouette | `VP alien_mask.py frames cap` (colour key -> masks/, bbox.json) |
| MediaPipe (rejected) | `VP capture_mediapipe.py frames pose_landmarker_heavy.task mp.npz --mode video`; `VP eval_mediapipe.py cap/masks mp.npz` |
| DWPose + TTA | `VP capture_dwpose.py frames cap/bbox.json dw-ll_ucoco_384.onnx dw_tta.npz`; `VP fuse_eval.py dw_tta.npz cap/masks dw_fused.npz` |
| manual fixes | `VP apply_annotations.py dw_fused.npz annotations_ref01.json dw_annot2.npz` |
| segment scales | `VP estimate_scales.py dw_fused.npz scales.json [--fit FIT.npz]` |
| 3D fit | `VP fit3d.py joe_rig.json dw_annot2.npz fit.npz --scales scales.json --horizon 965 --warm 3 --elbow-perp 0.1 --twist 4 --root-depth 300 --hand-body 150 --iters 150 [--init prev.npz]` |
| feet | `VP ref_feet.py cap/masks ref_feet.json frames` |
| retarget | `VP retarget.py joe_rig.json fit.npz ref_feet.json dw_annot2.npz joe.npz` |
| clip | `BP -I build_clip.py MC01_v3/MC01_v3_Joe_rigged.blend joe.npz OUT JOE_DANCE_REF_01` (+ GLB, FBX); `VP export_motion.py joe.npz OUT/JOE_DANCE_REF_01.motion.json JOE_DANCE_REF_01` |
| render + QA dump | `BP -I render_joe.py -- releases/ENV_WARM_STUDIO_v1.0/scenes/MC01_STAGE5_1_Office.blend OUT/JOE_DANCE_REF_01.blend joe.npz fit.npz RENDER 1 158 [--dump-only]` |
| metrics | `VP qa_metrics.py dw_annot2.npz ref_feet.json RENDER/joe_qa_dump.json joe.npz qa.json` |
| side-by-side | `VP side_by_side.py frames RENDER dw_annot2.npz RENDER/joe_qa_dump.json qa.json reference.mp4 sbs.mp4` |

`joe_rig.json` is a read-only dump of the rig (bone heads/tails, rest matrices) taken from `MC01_v3/MC01_v3_Joe_rigged.blend`.
The fit's 3D is monocular: depth is set by priors (upright pelvis, limbs near the image plane, hands at body depth when
the 2D wrist is on the pelvis, dancer on one spot), so the QA measures the result in the image, against the reference.

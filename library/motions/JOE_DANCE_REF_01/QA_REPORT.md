# JOE_DANCE_REF_01 — QA report (pending owner review)

Owner task O21 (EP001, 2026-12-18). Joe (MC_01 v3 T2, unchanged) performs the dance in the owner's reference clip.
Every number below was computed by the scripts in `tools/dance/`; `qa.json` holds the full per-frame data.

## Inputs and outputs
- Reference: 5.271 s, 576x1024, 29.97 fps, 158 frames, sha256 `05a892783245ff396adcafcb0cce9ec82f8d5f785826958b997683dca1a58636`. Internal only.
- Clip: 158 frames at 30 fps (5.267 s). The source is 29.97 fps, so frame i of the clip is source frame i; the 0.1 % rate difference adds up to 0.16 frame over the whole clip.
- `JOE_DANCE_REF_01.motion.json` sha256 `d51f9994a4e6cfec76f902cf615259f1fd6c41ea2920a56e00b59733671d2a1c` (quaternions per bone per frame, hips location, foot-plant flags).
- `JOE_DANCE_REF_01.blend` sha256 `a5cb64c39aa1df4e0ac3465063b8227f7529f25fc1da263f88457ce747fbb467` (a copy of Joe with the action; Joe's master `9075078f...e5c7` re-hashed unchanged after every run).
- GLB sha256 `6919616342810d2037a75e407aa162f4257f0d854c0752a0826191c9b28daa41` (Blender's glTF importer shows it as frames 1-126 because it imports at 24 fps; it is the same 5.27 s). FBX sha256 `aa8637268987f4016a3752b594f9e5dc22241dea65336044e1a23c352253cfd1` (imports as frames 2-159).

## Capture tools tried (measured on this clip) and licences
| Tool | Code licence | Weights licence | Result on the CG dancer |
|---|---|---|---|
| MediaPipe Pose Landmarker heavy, video mode (mediapipe 1.4.0) | Apache-2.0 (package metadata) | model card licence not checked (tool rejected) | detected 134/158 frames, but only 5.7 % of landmarks fell on the dancer: it tracked small figures in the background |
| MediaPipe heavy, image mode | same | same | 115/158 frames, 7.0 % on the dancer |
| MediaPipe full, video mode | same | same | 38/158 frames, 89.4 % on the dancer (usable on 24 % of the clip) |
| **DWPose** (RTMPose-l whole-body, 133 keypoints, ONNX via onnxruntime), top-down on a colour-key box, 12 test-time variants | Apache-2.0 (DWPose repo) | Apache-2.0 (Hugging Face card of yzd-v/DWPose) | **158/158 frames; limb segments on the silhouette 98.5 % (best variant per frame), 92.2 % fused median** |
| GVHMR / WHAM | — | need the SMPL body model, whose licence is non-commercial | not run: unusable for a monetized channel |
| MMPose | Apache-2.0 | — | DWPose is an MMPose (RTMPose) model, so this is the MMPose candidate |

Note for the owner: the DWPose weights are published under Apache-2.0. They were trained on COCO-WholeBody and UBody; I did not legally review those datasets' own terms. Only the motion data leaves the pipeline, not the model.

Other runtime pieces: onnxruntime (MIT), OpenCV (Apache-2.0), NumPy/SciPy (BSD), Blender bpy 5.3 (GPL, already the studio's engine).

## How the motion was built
1. Colour-key silhouette of the dancer (box for the pose model, feet tracking, and an independent check of the 2D tracks).
2. DWPose with test-time augmentation; per frame the variant that best agrees with the silhouette.
3. **Manual keyframes where the tracker lost the arms**: shoulders, elbows and wrists read off a 20 px grid on 18 source frames (0, 4, 8, 11, 13, 28, 30, 32, 34, 36, 52, 54, 56, 58, 68, 72, 96, 155), with 23 in-between frames interpolated (1-3, 5-7, 9-10, 12, 29, 31, 33, 35, 53, 55, 57, 66-67, 69-71, 73-74). Leg tracks visibly crossing L/R on frames 10-13, 50-53 and 95-97 were dropped and bridged by the temporal prior. Precision of the manual points is about ±10 px.
4. 3D fit: Joe's 22-bone topology with segment lengths scaled to the dancer, solved jointly over all 158 frames by reprojection (camera fitted once: focal 1122 px, 21.9° upward pitch, camera at floor level, horizon row 965 measured from the scene). Priors: hinge elbows/knees, joint limits, upright pelvis, limbs near the image plane, hands at body depth when the 2D wrist sits on the pelvis, dancer on one spot, temporal smoothness. Median reprojection error 9.5 px (body, on 1024 px frames).
5. Retarget by joint angles: the fitted local rotations go 1:1 onto Joe's bones (same rest orientations, Joe's own lengths; Joe is not stretched). Root path scaled by the leg-length ratio.
6. Feet: the dancer's ball feet never leave the floor (lowest silhouette row 1001-1023 on every frame) but shuffle and swivel. Joe's soles stay flat on the floor every frame; when the reference foot is still (13 left / 12 right plants, 72 / 66 frames) Joe's foot is locked in place with 2-frame blends; leg IK and pelvis compensation (max 2.0 cm drop) keep both feet reachable.

## Measured results (Joe projected through the matching camera vs the reference 2D)
Limb orientation error in the image (degrees). Frames where the limb points at the camera (shorter than 25 px in either image) are excluded because the angle is undefined there.

| Limb | Median | p90 | Max | Frames > 30° | Excluded |
|---|---|---|---|---|---|
| L upper arm | 3.9 | 12.9 | 29.6 | 0 | 0 |
| L forearm | 3.0 | 14.2 | 38.1 | 4 (51, 82, 107, 123) | 39 |
| R upper arm | 5.0 | 15.1 | 29.6 | 0 | 0 |
| R forearm | 3.4 | 16.7 | 87.0 | 6 (81, 92, 95, 121, 143, 146) | 23 |
| L thigh | 5.6 | 11.5 | 24.5 | 0 | 0 |
| L shin | 3.4 | 9.9 | 37.9 | 1 (58) | 0 |
| R thigh | 5.8 | 13.6 | 23.0 | 0 | 1 |
| R shin | 2.7 | 7.6 | 14.2 | 0 | 0 |
| Torso | 1.2 | 3.3 | 14.7 | 0 | 0 |
| Shoulder line | 3.0 | 7.3 | 18.2 | 0 | 3 |
| Hip line | 4.5 | 12.5 | 178.3 | 2 (11, 52) | 1 |

All limbs: median 3.4°. First pass (DWPose only, before the fixes) was 5.1° with forearms at 24° / 15°.

Timing of accents (speed peaks, correlation of speed curves over ±6 frames):
- Wrists: best lag 0 frames on both (r = 0.87 left, 0.94 right). Peaks within 1 frame: left 5/7, right 7/9. Off: left 37 (+7), 101 (-21, a small peak the fit smooths into its neighbour); right 26 (-7), 76 (+5).
- Ankles: best lag 0, but r = 0.39 / 0.51 and 5/7, 2/8 peaks within 1 frame. The reference ankle points sit on blob-shaped ball feet and jitter, so these peaks are mostly tracker noise; foot timing was taken from the silhouette instead (step 6).

Feet (Joe's shoe mesh, evaluated every frame): sole height 0.0-4.7 mm (left), -0.1-4.6 mm (right): no penetration beyond 0.1 mm, no float above 1 cm. Sliding during reference-planted frames: max 4.8 mm left, 2.5 mm right (skin deformation; the ankle itself is locked to 0.0 mm).

Studio rules: no hand-to-face (closest hand-to-face 0.45 m), no backward steps (pelvis stays within -3.7..+2.2 cm front-back and ±11 cm sideways), open hands only.

## Limitations by frame
- **Fingers (D39, no finger bones):** the dancer's three-finger hands spread, point and give thumbs-up; only wrist/hand orientation is copied, and that only approximately (hand keypoints are weak on these hands). Finger shapes are lost on every frame; most visible at 0-19 (left hand raised, fingers up), 28-36 (right thumbs-up), 52-58 (right hand spread, pointing down), 60-76 (right hand raised).
- **Turns (11, 52, and the hip line there):** the dancer turns three-quarter; hip L/R order flips in the 2D tracks and the fit keeps the body facing more frontal than the reference.
- **Forearms foreshortened toward the camera** (62 frames excluded above): their in-image angle can't be measured; depth there comes from the priors.
- **Manual and interpolated frames** (step 3) are only as precise as reading a grid (about ±10 px); the interpolated in-betweens can miss a short accent.
- **Proportions:** the dancer's arms are shorter relative to its torso than Joe's, so Joe's hands reach a little further from the body (wrist position error 0.30-0.32 torso lengths median, measured with each body normalised by its own torso).
- **Head:** the dancer's face has no nose or ears for the tracker; head turn is limited to ±21° and is approximate. Face stays neutral (no lip-sync).
- **Camera:** the reference camera sits almost on the floor looking up; the side-by-side uses that fitted camera, so Joe is seen from very low too.

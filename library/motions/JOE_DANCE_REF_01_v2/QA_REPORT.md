# JOE_DANCE_REF_01 v2: QA report (owner task O22, 2026-12-18)

Status: **pending owner review.** v1 was rejected (jittery, stiff, head pitched back). v2 is a new pose-to-pose clip on
the candidate rig MC_01 v3.1 (hands). The reference video stays internal and never goes in a reel.

## Method
- 30 key poses on the reference beats (BEAT_TABLE.md). Whole body is posed on each key: hip pop (pelvis tilt from the
  reference hip line x1.6), counter-tilted shoulders, soft knees (pelvis 3.7-10.9 cm lower), head forward and 14° down,
  and a hand shape from the v3.1 hand-pose library.
- In-betweens use cubic Hermite splines, eased to a stop on holds and hits, with no linear in-betweens and no per-frame
  solved poses. There are 8 main snap hits (ref frames 4, 28, 52, 61, 88, 101, 127, 139), each with a 3-frame
  anticipation. Overlap: hips lead by 2 frames, torso by 1; hands follow by 1, fingers and head by 2. In-betweens are
  smoothed with a binomial kernel (half-width 3) everywhere except within 1 frame of a hit.
- Feet use one planted stance (27 cm apart, toes out 10°, flat soles), with 2-bone leg IK on every frame. Max ankle
  error 0.5 mm, so there is no slide, float or penetration.
- Arms on gesture keys are solved to wrist targets. Hand twist is capped at 35° (the rest goes to the forearm, max 70°),
  so there is no candy-wrapper wrist.
- DWPose and v1 angles were used only as a guide for timing and angles at the keys.

## Hand moments
| Reference frames | Gesture | Joe |
|---|---|---|
| 0-19 | fingers up (L) | OPEN_PALM, hand up by the shoulder, fingers up |
| 28-36 | thumbs up (R) | THUMBS_UP by the chest |
| 52-58 | spread hand pointing down (R) | SPREAD, low at the side, fingers down, back of the hand to the camera |
| 60-76 | raised hand (R) | hand raised to head height, fingers loosely open |
Close-ups for each moment: review/dance_v2/hand_closeups.png.

## Smoothness (frame-difference energy on the render, same method for the reference)
E_t = mean |gray_t - gray_(t-1)|; roughness = mean|dE| / mean E; flips = sign changes of dE; jerk = mean|d2E| / mean E.

| Clip | Roughness | Flips | Flips outside the 8 hits | Jerk |
|---|---|---|---|---|
| Reference | 0.176 | 57 | 47 | 0.230 |
| v1 (rejected, reference camera) | 0.276 | 94 | 81 | 0.454 |
| **v2, chest-height front** | **0.142** | **54** | **43** | **0.169** |
| **v2, 3/4 camera** | **0.162** | **50** | **40** | **0.188** |
| v2, reference camera (low, near floor) | 0.143 | 62 | 44 | 0.178 |

My numbers don't reproduce the 0.97 / 0.47 roughness from the owner's review (that metric's exact definition is
unknown). Measured the same way, v1 and the reference give 94 flips vs 57 here (the owner's figures were 94 vs 52).
On the two review cameras (front, 3/4), v2 is below the reference on every measure. On the low reference camera,
roughness, jerk and flips outside the hits are below the reference, but total flips are 62 vs 57. The extra flips sit on
the 8 hits, where the low camera exaggerates the feet and knees.

## Fallback on the old rig
On MC_01 v3 (22 bones), the same action plays with the finger channels ignored, so the hands stay relaxed. Compared
over all 158 frames, vertices with no finger weight match the v3.1 rig within 0.59 mm (fallback_old_rig.json). Stills
are in review/dance_v2/old_rig/.

## Interpretations (best-looking reading where the reference is ambiguous or doesn't fit Joe)
1. One planted stance for the whole clip. The reference stays on one spot; v1's per-frame plants crossed and pinched
   Joe's feet. The turn at 22-36 is a body twist on planted feet.
2. The reference's hand-on-crotch rest is played as a hand resting on the front of the thigh.
3. Points are low by the hip, pointing out and forward, instead of straight out from the shoulder.
4. Hand gestures match the gesture, not the alien's three-finger count.
5. Accents other than the 8 main hits play through instead of stopping. This is what makes the clip smoother than the
   reference.

## Known issue (not caused by this clip)
Joe's approved hand texture (Hands_BC.png, unchanged in v3 and v3.1) has a smear on the inner wrist. It reads like a
small hole in palm-facing close-ups (geometry checked: no holes). It isn't visible at full-body size. A texture fix
would change an approved asset, so it is the owner's call.

## Files
JOE_DANCE_REF_01_v2.motion.json, JOE_DANCE_REF_01_v2.blend, keys_v2.json (hashes in library_motions.json),
BEAT_TABLE.md. Tools: tools/dance/keyframe_dance.py, render_v2.py, smoothness.py, beat_table.py, sbs_v2.py,
fallback_old_rig.py.

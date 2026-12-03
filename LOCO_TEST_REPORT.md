# Joe - walk start/stop, acceleration and turning (locomotion test 1)

Approved MC_01 assets untouched: mesh, weights, materials byte-identical to approved Joe_rigged.glb (**True**);
approved files + accepted ik.py/ik_checks.py verified against frozen checksums (approved.sha256). glTF validator: 0 errors.

## Headline
Foot-lock correction still needed after the new generator: **max 5.5 mm** across all transitions
(the accepted stand-to-walk needed **101 mm**). The accepted foot-lock is now a safety net, not a repair.

## Method (loco.py, reads the approved GLB only)
- Speed + heading key curves -> pelvis path. Footsteps planned from the path: cadence rises with speed and turn rate; stance share 61->58%;
  a foot passes under the pelvis 45% into its stance; walking width 10 cm/side, idle 13 cm; closing step after a stop; stepping turn in place.
- Safety rules: no scissor steps (>= 14 cm own side), swing clearance (>= 12 cm, airborne only), ball pivot once a planted foot lags the
  body by > 40 deg, airborne foot never lags > 40 deg.
- Heel strike rolls about the heel; heel-off pivots about the ball joint with the toe bone counter-rotating (toes stay flat).
- Hip height = smooth curve under the reach limit (hip-ankle <= 98.5% leg) -> natural bob, knees reach ~160-166 deg, never lock.
- Legs: same IK configuration as accepted ik.py; knee aimed 60% toward the foot. Then ik_lock.py (generalized accepted ik.py) with IK_POLE=fk.
- Arms carried 36 deg down from the A-pose (40 let the swinging hand clip the hip - also present in the accepted walk).

## Per segment
| Segment [frames] | Slip mean / max mm/frame | Floor pen. mm | Knee max deg | Ankle twist deg | Hip twist deg |
|---|---|---|---|---|---|
| Idle [0-30] | 0.01 / 0.14 | 0 | 158.6 | 4.2 | 6.9 |
| Start [30-66] | 0.41 / 1.98 | -2.5 | 162.2 | 8.4 | 10.5 |
| Cruise [66-111] | 0.8 / 4.83 | -3.1 | 162.3 | 9.3 | 11.3 |
| Accelerate [111-141] | 0.95 / 5.55 | -3.1 | 166.0 | 12.5 | 12.2 |
| Fast cruise [141-171] | 0.87 / 4.96 | -2.8 | 166.4 | 12.8 | 12.5 |
| Decelerate [171-195] | 0.89 / 5.66 | -3.1 | 165.2 | 11.3 | 11.9 |
| Curve turn 90 L [195-270] | 0.92 / 6.23 | -3.6 | 163.7 | 15.0 | 22.1 |
| Slow down [270-288] | 0.43 / 1.98 | -0.5 | 160.3 | 10.1 | 10.8 |
| Direction change 120 R [288-318] | 1.53 / 6.56 | -2.3 | 162.6 | 28.2 | 55.5 |
| Re-accelerate [318-342] | 0.52 / 3.25 | -3.0 | 160.5 | 8.5 | 11.1 |
| Cruise [342-378] | 0.72 / 4.87 | -3.0 | 164.8 | 10.6 | 11.3 |
| Stop [378-408] | 0.27 / 0.95 | -2.2 | 159.9 | 9.3 | 10.4 |
| Settle [408-438] | 0.04 / 0.65 | 0 | 158.6 | 4.4 | 19.6 |
| Turn in place 90 L [438-491] | 0.15 / 1.0 | 0 | 158.8 | 19.7 | 30.7 |
| Settle [491-522] | 0.02 / 0.77 | 0 | 158.6 | 3.5 | 6.9 |

Stop stance: {'width_cm': 25.8, 'foot_yaw_vs_body_deg': [4.0, -4.0], 'fore_aft_offset_cm': 0.8} · After turn in place: {'width_cm': 26.0, 'foot_yaw_vs_body_deg': [4.0, -4.0], 'fore_aft_offset_cm': 0.2}
Knee flips 0 · min foot separation 8.0 cm · hips vertical accel max 5.04 m/s2 · speed tracked exactly on straight segments.

## Needs your decision: shirt hem vs shorts (asset-level)
With natural stride (thigh lift ~36-39 deg at 1.1 m/s, ~47 deg at 1.6 m/s) the shorts' front pokes through the T-shirt hem on the forward leg.
The accepted test walk was clean only because its thigh lift was 27 deg (stiff, short stride). Cause: the approved hem follows only pelvis/spine.
Candidate fix (NOT applied): bottom 9 cm of the shirt blends up to 60% toward the shorts' weights (same technique as the v2 sleeve/shorts fix).
Result: clean at walking speed; a small patch remains only at 1.6 m/s. Evidence: hem_compare.png; candidate file: candidate/Joe_rigged_v3cand.glb
(only TShirt weights differ from MC_01). Until decided: keep hip-height camera framing at walking speed or frame waist-up.

## Other flags
- 120 deg direction change in 1 s peaks at ~55 deg hip twist (edge of natural range): give sharp reversals >= 1.3 s or use a spin-step clip.
- Procedural upper body is deliberately simple; acting comes with the upper-body library.

## Regression
ik_lock.py default settings reproduce accepted ik.py exactly (max pose difference 0.0 on the accepted walk).

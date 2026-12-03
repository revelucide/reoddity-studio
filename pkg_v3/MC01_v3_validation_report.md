# MC_01 v3 candidate - shirt hem correction: validation report

**Status: ALL QC PASS - candidate for final approval. v2 remains the locked master until you approve.**

## Pass/fail QC summary
| Result | Check | Evidence |
|---|---|---|
| PASS | v2 master unchanged (SHA-256) | Joe_rigged.glb/.fbx/.blend + accepted ik.py/ik_checks.py/transfer2.py/anim.py/checks.py all OK |
| PASS | v3 created as a separate version, v2 not overwritten/promoted | MC01_v3/ folder; v2 files untouched |
| PASS | Only TShirt weights changed (source .blend) | all other meshes identical in topology, positions, UVs, material assignment, materials, weights; armature and textures identical |
| PASS | Changed vertices all inside bottom 9 cm hem band | 144 of 1085 shirt vertices, 0.0–8.94 cm above the hem |
| PASS | GLB geometry/UVs/materials unchanged | TShirt positions in the GLB differ by <= 0.19 micrometres on re-weighted vertices: glTF float encoding, not a geometry change (.blend positions are bit-identical) |
| PASS | Smooth hem-to-torso weight transition | steepest hem edge weight change 0.52 <= steepest natural transition already on the v2 shirt 0.53 |
| PASS | 1.6 m/s patch resolved | fast walk: 13/15 sampled frames, max 7.9 mm (v2) -> 1/15, max 2.1 mm (v3); not visible in close-ups |
| PASS | No visible shorts penetration in approved walking motions | v3: 9/266 sampled frames with any contact > 2 mm (v2: 173); worst 3.3 mm on 3 vertices (direction change f298); none visible in front/3-4/side close-ups |
| PASS | No new intersections from the shirt change | shirt buried under shorts: 0 in every segment (v2 up to 28); hand vs shorts identical; hand-vs-shirt ray count rises at idle where the hem tucks behind the forearm - visually checked, no penetration, and v3 removes a v2 forearm/hem tear in the turn in place |
| PASS | No excessive idle stretch/collapse | idle hem: no visible change in close-ups; front of hem sits up to ~14 mm differently from v2 because the locomotion idle uses soft knees; edge strain median 3.3% (v2 1.7%), 1-3 edges up to 25-31% at the front-centre band top |
| PASS | No geometry displacement or masking used | weights only |
| PASS | Foot-lock within accepted limits | identical to v2 in every segment; max lock correction 3.4 mm |
| PASS | Accepted IK + locomotion scripts preserved | loco.py, ik_lock.py, loco_checks.py, loco_export.py, rsetup_loco.py, corr.py, fp_lib.py, hem_candidate.py hash-identical; scenario injected by wrapper |
| PASS | Sharp reversal >= 1.3 s | 120 deg direction change keyed over 1.3 s |
| PASS | Exported GLB validated | Khronos glTF validator: 0 errors (28 warnings = runtime tangents, identical to v2) |

## Visual notes for your decision
- Back hem in hip extension (e.g. curve f236, right side): the v3 back hem follows the glute and reads slightly "tucked" compared with v2's straight hang. Reducing it (tested 30-80% back strength) brought back visible poke specks at the back corner, so v3 keeps full strength. See MC01_v3_backhem_tradeoff.png.
- Idle: the front of the hem sits up to ~14 mm differently from v2 in the locomotion idle (soft knees flex the thighs ~10 deg); no visible stretch or crease in close-ups. Bind pose is identical to v2.
- Residual contacts: 9 of 266 sampled frames show a 2.0-3.3 mm shorts contact on 1-3 vertices (mostly the 120 deg direction change); none visible in the close-ups or the regression video.
- Experimental variants (16 tested, incl. pelvis-led, smoothed and back-attenuated) stay in the working folder; only the T2 settings are shipped.

## What changed
TShirt skin weights only, bottom 9 cm of the shirt (144 vertices). Built by `hem_v3.py`, developed from the frozen `hem_candidate.py`:
- Each hem vertex blends toward the weights of the nearest point on the shorts surface (surface-interpolated, not nearest-vertex averaging, which tore the hem at the centre front/back).
- Front/back: linear ramp over the full 9 cm (spreads strain evenly). Hip sides: follow the thigh higher up the band (needed for thigh rotation in turns).
- Settings: HEM_RAMP=linear, MAXF 1.0, SHAPE 1.0, HEM_SIDE_SHAPE 0.15, HEM_SIDE_X 0.14 m, no smoothing.

## Regression (same motion on v2 and v3: footstep plans byte-identical)
Shorts poke-through = sampled frames with a shorts point > 2 mm outside the shirt (radial ray test from the pelvis axis, normal-independent).
| Segment [frames] | v2 frames · max | v3 frames · max | shirt-under-shorts v2 → v3 |
|---|---|---|---|
| Idle [0-30] | 2/16 · 3.6 mm | 0/16 · 0.0 mm | 4 → 0 |
| Start [30-66] | 16/18 · 5.2 mm | 0/18 · 0.0 mm | 23 → 0 |
| Cruise 1.1 [66-111] | 18/22 · 6.1 mm | 0/22 · 0.0 mm | 14 → 0 |
| Accelerate [111-141] | 13/15 · 8.6 mm | 1/15 · 2.2 mm | 20 → 0 |
| Fast 1.6 [141-171] | 13/15 · 7.9 mm | 1/15 · 2.1 mm | 24 → 0 |
| Decelerate [171-195] | 10/12 · 5.1 mm | 0/12 · 0.0 mm | 12 → 0 |
| Curve turn 90 L [195-270] | 33/38 · 9.6 mm | 1/38 · 2.2 mm | 22 → 0 |
| Slow down [270-288] | 6/9 · 3.2 mm | 0/9 · 0.0 mm | 2 → 0 |
| Direction change 120 R (1.3 s) [288-327] | 19/19 · 20.7 mm | 6/19 · 3.3 mm | 28 → 0 |
| Re-accelerate [327-351] | 8/12 · 6.5 mm | 0/12 · 0.0 mm | 15 → 0 |
| Cruise 1.1 [351-387] | 16/18 · 5.8 mm | 0/18 · 0.0 mm | 14 → 0 |
| Stop [387-417] | 4/15 · 3.1 mm | 0/15 · 0.0 mm | 10 → 0 |
| Settle [417-447] | 2/15 · 2.9 mm | 0/15 · 0.0 mm | 5 → 0 |
| Turn in place 90 L [447-501] | 13/27 · 7.2 mm | 0/27 · 0.0 mm | 7 → 0 |
| Settle [501-531] | 0/15 · 0.0 mm | 0/15 · 0.0 mm | 0 → 0 |

## Weight transition
```
00:00.351  blend            | Read blend: "/home/claude/work/MC01_v3/MC01_v3_Joe_rigged.blend"
v2 whole shirt: max edge weight change 0.53  p99 0.30  (natural transitions elsewhere on the shirt)
v2 hem band edges:      max 0.18  p95 0.10
v3 hem band edges:      max 0.52  p95 0.47   band-top boundary edges: max 0.52 mean 0.36
unchanged outside band: True
```
## Shirt displacement v3 vs v2 (bind pose identical)
```
frame rest: shirt vertex shift v3 vs v2  max   0.0 mm  p99   0.0 mm  verts >3mm: 0
frame 15: shirt vertex shift v3 vs v2  max  14.1 mm  p99  13.3 mm  verts >3mm: 136
frame 430: shirt vertex shift v3 vs v2  max  16.9 mm  p99  14.7 mm  verts >3mm: 137
frame 520: shirt vertex shift v3 vs v2  max  13.9 mm  p99  13.2 mm  verts >3mm: 136
frame 104: shirt vertex shift v3 vs v2  max  40.9 mm  p99  31.9 mm  verts >3mm: 139
frame 162: shirt vertex shift v3 vs v2  max  40.0 mm  p99  33.0 mm  verts >3mm: 137
frame 298: shirt vertex shift v3 vs v2  max  49.6 mm  p99  45.0 mm  verts >3mm: 140
```
## Hashes
v2 (frozen, verified):
```
out3/Joe_rigged.glb: OK
out3/Joe_rigged.fbx: OK
out3/Joe_rigged.blend: OK
ik.py: OK
ik_checks.py: OK
transfer2.py: OK
anim.py: OK
checks.py: OK
```
v3 candidate:
```
51fba7adb697c30d59b220871552285ff96e97b9972855dcb3a05f816bf001de  MC01_v3_Joe_rigged.glb
9075078f90279dfd34b6fb310410c8a194e4a7751a4dd732e53cb558ffe3e5c7  MC01_v3_Joe_rigged.blend
a26756b0ca5c123aa55375b0b7d02732a3b6660cc8fc0a49bbffddc5621febcf  MC01_v3_Joe_rigged.fbx
```

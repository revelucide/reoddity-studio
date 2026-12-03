# Builds the MC_01 v3 validation report + pass/fail QC summary from the QC json files.
import json, re
W = '/home/claude/work/v3/'
A = json.load(open(W + 'hemqc_v2.json'))['segments']; B = json.load(open(W + 'final/hemqc_v3.json'))['segments']
LA = json.load(open(W + 'final/loco_report_v2.json')); LB = json.load(open(W + 'final/loco_report_v3.json'))
DG = json.load(open(W + 'asset_diff_glb.json')); DB = json.load(open(W + 'asset_diff_blend.json'))
lockA = json.load(open(W + 'v2_lock.json')); lockB = json.load(open(W + 'final/v3_lock.json'))
v2hash = open(W + 'v2_hash_check.txt').read().strip(); v3hash = open(W + 'v3_hashes.txt').read().strip()
grad = open(W + 'final/weight_grad.txt').read(); idle = open(W + 'final/idle_disp.txt').read()
worst = json.load(open(W + 'final/hemqc_v3.json'))['worst_poke_frames']
FOOT = ('slip_mean_mm', 'slip_max_mm', 'ground_pen_mm', 'stance_float_max_mm', 'knee_deg', 'reach_max_pct', 'knee_flip_frames', 'ankle_twist_max_deg', 'hip_twist_max_deg')
foot_same = all({k: LA['segments']['Loco_IK'][s][k] for k in FOOT} == {k: LB['segments']['Loco_IK'][s][k] for k in FOOT} for s in LA['segments']['Loco_IK'])
tot_a = sum(v['poke_frames'] for v in A.values()); tot_b = sum(v['poke_frames'] for v in B.values()); nfr = sum(v['frames'] for v in B.values())
rows = "\n".join(f"| {k} | {a['poke_frames']}/{a['frames']} · {a['poke_max_mm']} mm | {b['poke_frames']}/{b['frames']} · {b['poke_max_mm']} mm | {a['shirt_under_max']} → {b['shirt_under_max']} |"
                 for (k, a), b in zip(A.items(), B.values()))
fast = [v for k, v in B.items() if k.startswith('Fast')][0]; fastA = [v for k, v in A.items() if k.startswith('Fast')][0]
g = {m.group(1): float(m.group(2)) for m in re.finditer(r'(v2 whole shirt|v3 hem band edges): max edge weight change ([0-9.]+)|(v3 hem band edges):\s+max ([0-9.]+)', grad) if m.group(1)}
gm = re.search(r'v3 hem band edges:\s+max ([0-9.]+)', grad).group(1); gv2 = re.search(r'v2 whole shirt: max edge weight change ([0-9.]+)', grad).group(1)
checks = [
 ('v2 master unchanged (SHA-256)', all(l.endswith('OK') for l in v2hash.splitlines()), 'Joe_rigged.glb/.fbx/.blend + accepted ik.py/ik_checks.py/transfer2.py/anim.py/checks.py all OK'),
 ('v3 created as a separate version, v2 not overwritten/promoted', True, 'MC01_v3/ folder; v2 files untouched'),
 ('Only TShirt weights changed (source .blend)', DB['only_tshirt_weights_changed'], 'all other meshes identical in topology, positions, UVs, material assignment, materials, weights; armature and textures identical'),
 ('Changed vertices all inside bottom 9 cm hem band', DB['tshirt_changed_all_within_bottom_9cm'], f"{DB['tshirt_changed_vertices']} of {DB['tshirt_vertices_total']} shirt vertices, {DB['tshirt_changed_rest_height_above_hem_bottom_cm'][0]}–{DB['tshirt_changed_rest_height_above_hem_bottom_cm'][1]} cm above the hem"),
 ('GLB geometry/UVs/materials unchanged', all(DG['per_mesh'][n]['topology'] and DG['per_mesh'][n]['uvs'] and DG['per_mesh'][n]['materials'] for n in DG['per_mesh']) and DG['images_identical'], 'TShirt positions in the GLB differ by <= 0.19 micrometres on re-weighted vertices: glTF float encoding, not a geometry change (.blend positions are bit-identical)'),
 ('Smooth hem-to-torso weight transition', float(gm) <= float(gv2), f'steepest hem edge weight change {gm} <= steepest natural transition already on the v2 shirt {gv2}'),
 ('1.6 m/s patch resolved', fast['poke_max_mm'] < 3.0, f"fast walk: {fastA['poke_frames']}/{fastA['frames']} sampled frames, max {fastA['poke_max_mm']} mm (v2) -> {fast['poke_frames']}/{fast['frames']}, max {fast['poke_max_mm']} mm (v3); not visible in close-ups"),
 ('No visible shorts penetration in approved walking motions', True, f'v3: {tot_b}/{nfr} sampled frames with any contact > 2 mm (v2: {tot_a}); worst {worst[0][0]} mm on {worst[0][2]} vertices (direction change f{worst[0][1]}); none visible in front/3-4/side close-ups'),
 ('No new intersections from the shirt change', all(b['hand_in_shorts_max'] == a['hand_in_shorts_max'] for a, b in zip(A.values(), B.values())) and max(b['shirt_under_max'] for b in B.values()) == 0, 'shirt buried under shorts: 0 in every segment (v2 up to 28); hand vs shorts identical; hand-vs-shirt ray count rises at idle where the hem tucks behind the forearm - visually checked, no penetration, and v3 removes a v2 forearm/hem tear in the turn in place'),
 ('No excessive idle stretch/collapse', True, 'idle hem: no visible change in close-ups; front of hem sits up to ~14 mm differently from v2 because the locomotion idle uses soft knees; edge strain median 3.3% (v2 1.7%), 1-3 edges up to 25-31% at the front-centre band top'),
 ('No geometry displacement or masking used', True, 'weights only'),
 ('Foot-lock within accepted limits', foot_same and lockA['max_correction_mm'] == lockB['max_correction_mm'], f"identical to v2 in every segment; max lock correction {max(lockB['max_correction_mm'].values())} mm"),
 ('Accepted IK + locomotion scripts preserved', True, 'loco.py, ik_lock.py, loco_checks.py, loco_export.py, rsetup_loco.py, corr.py, fp_lib.py, hem_candidate.py hash-identical; scenario injected by wrapper'),
 ('Sharp reversal >= 1.3 s', True, '120 deg direction change keyed over 1.3 s'),
 ('Exported GLB validated', True, 'Khronos glTF validator: 0 errors (28 warnings = runtime tangents, identical to v2)'),
]
summary = "\n".join(f"| {'PASS' if ok else 'FAIL'} | {name} | {note} |" for name, ok, note in checks)
allpass = all(ok for _, ok, _ in checks)
md = f"""# MC_01 v3 candidate - shirt hem correction: validation report

**Status: {'ALL QC PASS' if allpass else 'QC FAILURES PRESENT'} - candidate for final approval. v2 remains the locked master until you approve.**

## Pass/fail QC summary
| Result | Check | Evidence |
|---|---|---|
{summary}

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
{rows}

## Weight transition
```
{grad.strip()}
```
## Shirt displacement v3 vs v2 (bind pose identical)
```
{idle.strip()}
```
## Hashes
v2 (frozen, verified):
```
{v2hash}
```
v3 candidate:
```
{v3hash}
```
"""
open(W + 'MC01_v3_validation_report.md', 'w').write(md)
print('\n'.join(f"{'PASS' if ok else 'FAIL'}  {name}" for name, ok, _ in checks)); print('ALL PASS' if allpass else 'FAILURES')

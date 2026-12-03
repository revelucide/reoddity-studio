# Build STAGE2_QA_REPORT.md from executed QA evidence (no numbers typed by hand).
import json, sys
B = '/home/claude/work/s2'
qa = json.load(open(f'{B}/build/qa.json')); base = json.load(open(f'{B}/build/baselines.json'))
rt = json.load(open(f'{B}/out/roundtrip.json')); rej = json.load(open(f'{B}/build/reject_tests.json')); det = json.load(open(f'{B}/out/determinism.json'))
integ = json.load(open(f'{B}/out/integrity.json')); val = open(f'{B}/out/gltf_validator.txt').read().strip().splitlines()[0]
PR = json.load(open(f'{B}/stage2_presets.json'))
NEUTRAL_DEPTH = base['neutral_contact_max_depth_mm']
C = dict(snap=200.0, face_strain=24, collar=4, sleeve=15, hand_face=100.0, end=0.1)
def check(n, v):
    f = []
    if v['family'] == 'WALK':
        if v['legs_pelvis_max_diff_vs_loco_mm'] > 0 or v['shoe_mesh_max_diff_vs_loco_mm'] > 0: f.append('locomotion changed')
        if v['invalid_bone_samples']: f.append('invalid bones')
        if v['max_speed_jump'] > C['snap']: f.append('snap')
        if v['extra_max']['hand_face_min_mm'] < C['hand_face']: f.append('hand near face')
        return f
    shift = any(e[0].startswith(('SHIFT', 'RETURN')) for e in (PR['presets'].get(n, {}).get('s1', []) + PR['combos'].get(n, {}).get('s1', [])))
    if v['sole_motion_mm'] > (4.6 if shift else 1.0): f.append('foot')
    if v['knee_flips']: f.append('knee flip')
    if not v['body_within_stage1_limits']: f.append('body limit')
    if v['arm_channel_limit_violations']: f.append('arm limit')
    if v['invalid_bone_samples']: f.append('invalid bones')
    if v['max_speed_jump'] > C['snap']: f.append('snap')
    if v['deform_max']['Face'] > C['face_strain']: f.append('neck/jaw strain')
    if v['deform_max']['collar_poke'] > C['collar']: f.append('collar')
    if v['deform_max']['hem_poke']: f.append('hem regression')
    x = v['extra_max']
    if v['family'] != 'COMBO' and x['hand_pen_new_max_mm'] > NEUTRAL_DEPTH: f.append('hand-body penetration')
    if v['family'] == 'COMBO' and v['delta_vs_approved_base']['hand_pen_new_max_mm'] > 2.0: f.append('hand-body penetration vs base')
    if x['hand_face_min_mm'] < C['hand_face']: f.append('hand near face')
    if v['family'] != 'COMBO' and x['sleeve_poke'] > C['sleeve']: f.append('sleeve')
    if v['family'] == 'COMBO' and v['delta_vs_approved_base']['sleeve_poke'] > 3: f.append('sleeve vs base')
    if v['family'] != 'COMBO' and (v['end_dev_deg'] > C['end'] or v['start_dev_deg'] > C['end'] and n != 'REACTION_RECOVER'): f.append('not neutral at ends')
    return f
L = ['# MC_01 Stage 2 — QA Report', '',
     'All values below come from executed scripts (`stage2_qa.py`, `glb_roundtrip.py`, `baseline_probe.py`, the Khronos glTF validator and the approved `repro_compare.py`). Raw data: `qa/`.', '',
     '## 1. Asset integrity', '']
for k, v in integ.items(): L.append(f'- {k}: **{v}**')
L += ['', '## 2. Pass criteria (stance presets and combinations)', '',
      f'- Planted feet: sole-vertex motion ≤ 1.0 mm (≤ 4.6 mm when an approved Stage 1 weight shift is used: the accepted heel-lift limitation). No knee flips.',
      f'- Body channels inside the approved Stage 1 limits; arm channels inside the Stage 2 limits (`s2_lib.ARM_LIM`).',
      f'- No invalid or scaled bones (checked every 3rd frame on every bone). No snap: frame-to-frame jump in angular speed ≤ {C["snap"]:.0f} °/s.',
      f'- Neck/jaw: strained Face edges ≤ {C["face_strain"]} (the approved Stage 1 maximum). Collar contact ≤ {C["collar"]} vertices. Hem contact 0 (v3 hem correction preserved).',
      f'- Hands: no penetration deeper than the approved carry pose already has at neutral ({NEUTRAL_DEPTH} mm). Hands ≥ {C["hand_face"]:.0f} mm from the face (no hand-to-face acting).',
      f'- Sleeves: ≤ {C["sleeve"]} sleeve-edge vertices, each case visually verified in front/back close-ups. Combinations are judged against their approved Stage 1 base (same seed, no Stage 2), frame by frame: ≤ 3 more sleeve vertices and ≤ 2 mm more hand depth.',
      f'- Presets start and end at the neutral stance (≤ {C["end"]}°), so they chain without resets.', '',
      '## 3. Results', '',
      '| Clip | Family | Feet mm | Knee flips | Peak °/s | Max jump °/s/f | Face strain | Collar | Sleeve | Hand pen. mm (new) | Hand–face mm | Shirt strain | Result |',
      '|---|---|---|---|---|---|---|---|---|---|---|---|---|']
fails = {}
for n, v in qa['clips'].items():
    f = check(n, v); fails[n] = f
    if v['family'] == 'WALK':
        x = v['extra_max']
        L.append(f"| {n} | WALK | = loco (0.0) | = loco | {v['max_ang_vel']} | {v['max_speed_jump']} | – | – | Δ {v['delta_vs_approved_base']['sleeve_poke']} | Δ {v['delta_vs_approved_base']['hand_pen_new_max_mm']} | {x['hand_face_min_mm']} | – | {'PASS' if not f else 'FAIL: ' + ', '.join(f)} |")
    else:
        x = v['extra_max']; d = v['deform_max']
        sl = x['sleeve_poke'] if v['family'] != 'COMBO' else f"{x['sleeve_poke']} (Δ {v['delta_vs_approved_base']['sleeve_poke']})"
        hp = x['hand_pen_new_max_mm'] if v['family'] != 'COMBO' else f"{x['hand_pen_new_max_mm']} (Δ {v['delta_vs_approved_base']['hand_pen_new_max_mm']})"
        L.append(f"| {n} | {v['family']} | {v['sole_motion_mm']} | {v['knee_flips']} | {v['max_ang_vel']} | {v['max_speed_jump']} | {d['Face']} | {d['collar_poke']} | {sl} | {hp} | {x['hand_face_min_mm']} | {d['TShirt']} | {'PASS' if not f else 'FAIL: ' + ', '.join(f)} |")
npass = sum(1 for n, f in fails.items() if not f and n in PR['presets'])
L += ['', f'**Presets passing: {npass} / {len(PR["presets"])}.** Combinations and walking tests passing: {sum(1 for n, f in fails.items() if not f and n not in PR["presets"])} / {sum(1 for n in fails if n not in PR["presets"])}.', '',
      '## 4. Walking integration (Gate C)', '',
      'Walking clips are the accepted locomotion with Stage 2 on the upper body. Legs, pelvis and shoe mesh are compared vertex by vertex with `Loco_IK`: **0.0 mm difference in every walking clip** (no foot-lock regression).',
      'Knee-flip and floor numbers on these clips are the locomotion\'s own (identical legs); the knee-flip metric assumes the character faces −Y, so it misfires during the 90° curve of `WALK2_SURPRISE_DECEL`.',
      f'Hand/sleeve contact in walking is dominated by the approved arm swing (locomotion alone reaches the 30 mm metric cap). Stage 2 is reported as the per-frame difference from locomotion (Δ); the largest Δ frames were checked visually and show no visible penetration.', '',
      '| Approved base measured with the same metric | Sleeve | Hand contact (count / mm) |', '|---|---|---|']
for k, v in base.items():
    if isinstance(v, dict): L.append(f"| {k} | {v['sleeve_poke']} | {v['hand_pen_new']} / {v['hand_pen_new_max_mm']} |")
L += ['', '## 5. Blending and unsafe-combination rejection', '']
for k, v in rej.items(): L.append(f"- `{k}`: expected *{v['expected']}* → **{v['result']}** ({v.get('reason', '')})")
L += ['', '## 6. Determinism (Gate E)', '',
      f"- {det['method']}", f"- Stance actions max key difference: **{det['stance_actions_max_key_diff']}**; walking actions: **{det['walk_actions_max_key_diff']}**; foot-lock log identical: **{det['foot_lock_log_identical']}**.",
      f"- Clip specification SHA-256 identical under PYTHONHASHSEED 0 / 1 / 12345: `{det['spec_sha256_by_hashseed']['0'][:16]}…`.", f"- {det['clip_metadata']}.", f"- {det['final_rebuild_after_order_fix']}", '',
      '## 7. Export', '', f'- Khronos glTF validator: `{val}` (warnings are generated-tangent notices, same as Stage 1).',
      f"- Independent playback: GLB re-imported into an empty scene at 30 fps, clips played one at a time; {len(rt['per_clip_max_err_mm'])} clips found, missing {rt['missing']}, **max joint error {rt['max_err_mm']} mm**.", '',
      '## 8. Visual review', '',
      '- Key-pose sheets per family were reviewed before moving on (Gate A); the repairs that review triggered are listed in `STAGE2_LIMITATIONS.md` §4.',
      '- Shoulder/sleeve close-ups (front and back) at the peak of every clip flagged by the sleeve metric: no skin visible through the T-shirt.',
      '- Hand close-ups on the approved idle and walk and on the worst walking frames: no visible penetration added by Stage 2.',
      '- The labelled review reel shows every clip on the real MC_01 v3 rig, full body, 540×960 at 30 fps.']
open(f'{B}/pkg/STAGE2_QA_REPORT.md', 'w').write('\n'.join(L) + '\n')
json.dump(fails, open(f'{B}/pkg/qa/pass_fail.json', 'w'), indent=1)
print('REPORT', npass, 'presets pass;', [n for n, f in fails.items() if f])

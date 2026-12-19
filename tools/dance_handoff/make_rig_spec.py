"""Write RIG_SPEC.md for the dance handoff pack from rig_dump.json (export_joe.py) and hand_poses.json.

    python3 -I make_rig_spec.py rig/rig_dump.json rig/hand_poses.json RIG_SPEC.md
"""
import sys, json

dump, hp, out = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), sys.argv[3]
B = dump['bones']
L = []
w = L.append
w('# Joe (MC_01 v3.1 hands): rig spec for the JOE_DANCE_REF_01 animation\n')
w(f"Rig version: `{dump['rig_version']}` (owner-approved 2026-12-19). Files: `rig/Joe_v3_1.blend` (the full rig, "
  "including the finger controls) and `rig/Joe_v3_1.fbx` (rig + mesh only). Both are copies made for this handoff; "
  "the studio master is not touched.\n")
w('## 1. Units, axes, timing\n')
w('- Units: metres (metric, unit scale 1.0). Joe stands about 1.6 m tall; the head bone starts at z = 1.54 m.')
w('- Z is up. Joe faces **-Y** (towards a camera placed at negative Y). Joe\'s **left is +X**.')
w('- The armature object `Joe_Rig` sits at the origin with an identity transform. Do not move, rotate or scale the object; '
  'move Joe only through the Hips bone.')
w('- 30 fps, 158 frames: Blender frames 1-158. Frame 1 = reference frame f001 (0-based frame 0 in the beat table).')
w('- The floor is z = 0. In the rest pose the lowest shoe point is at z = 0.\n')
w('## 2. Rotation mode and what to key\n')
w('- Every pose bone uses **QUATERNION** rotation (w, x, y, z) in the pose-bone basis (the same numbers Blender shows '
  'in the bone\'s Rotation field in Pose Mode). The rest pose = identity quaternion (1, 0, 0, 0) on every bone.')
w('- Key rotation on any of the 52 bones. Key location **only on `mixamorig:Hips`** (root motion and the up/down bounce). '
  'No scale keys.')
w('- Hips pose-bone local axes (rest): local +X = world -X, local +Y = world +Z (up), local +Z = world +Y. '
  'So a Hips location of (0, -0.03, 0) drops Joe 3 cm; (0.02, 0, 0) moves him 2 cm to world -X (his right); '
  '(0, 0, -0.02) moves him 2 cm towards the camera.')
w('- Other bones: their local +Y runs along the bone (head to tail). For finger bones +X is curl toward the palm; '
  'body bones follow the Mixamo rolls listed in section 4 (use the rest quaternions to convert world-space intent).\n')
w('## 3. Joint limits and studio motion rules\n')
w('- Only the 30 finger bones have rig limits (LIMIT_ROTATION, local space, euler order XZY; table below and per bone '
  'in section 4). **Body bones have no rig limits**: keep the body within natural human range.')
w('- Studio rules for Joe (they apply to this dance too): no hand touching the face or head (keep hands > 15 cm from the '
  'face), no backward steps, feet must not slide or sink while planted, no lip-sync (face shapes are not part of this job).')
w('- Feet: the rig has **no foot IK**. Feet are plain FK (UpLeg > Leg > Foot > ToeBase). If you animate with IK, '
  'bake it to FK rotations on the 52 bones before you export. The QA script measures foot slide and floor penetration.\n')
w('| Finger bone | X flex (+) / extend (-) | Z sideways | Y twist |')
w('|---|---|---|---|')
for r in [('Finger 1 (MCP)', '-20 .. 90', '-22 .. 22', '0'), ('Finger 2 (PIP)', '-10 .. 105', '0', '0'),
          ('Finger 3 (DIP)', '-10 .. 80', '0', '0'), ('Thumb 1 (CMC)', '-25 .. 45', '-35 .. 35', '-30 .. 30'),
          ('Thumb 2 (MCP)', '-10 .. 60', '-10 .. 10', '0'), ('Thumb 3 (IP)', '-15 .. 80', '0', '0')]:
    w('| ' + ' | '.join(r) + ' |')
w('\nThe right hand mirrors the left: a left-hand local quaternion (w, x, y, z) is the same pose on the right as '
  '(w, x, -y, -z). Limits are given for both hands in left-hand terms after that mirror; section 4 lists the raw '
  'per-bone values.\n')
w('## 4. Bones (52)\n')
w('Head, tail and rest quaternion are in armature space = world space (the object is at identity). The rest '
  'quaternion is the bone\'s rest orientation (Blender `bone.matrix_local`): it maps the bone\'s local axes into '
  'world. Roll in degrees. Limits: local euler degrees, order XZY, [min, max] per axis.\n')
w('| # | Bone | Parent | Head (m) | Tail (m) | Roll | Rest quat (w,x,y,z) | Limits x / y / z |')
w('|---|---|---|---|---|---|---|---|')
f3 = lambda v: '(' + ', '.join(f'{x:.3f}' for x in v) + ')'
for i, b in enumerate(B, 1):
    lim = b['limits']
    ls = '-' if not lim else ' / '.join(f"{lim[a][0]:g}..{lim[a][1]:g}" for a in 'xyz')
    w(f"| {i} | `{b['name']}` | {('`' + b['parent'] + '`') if b['parent'] else '-'} | {f3(b['head'])} | {f3(b['tail'])} | "
      f"{b['roll_deg']:.1f} | {f3(b['rest_quat_wxyz'])} | {ls} |")
w('\n## 5. Finger controls (in the .blend only)\n')
w('Custom properties on the `Joe_Rig` object drive ACTION constraints on the finger bones (actions `HANDCTL_*`). '
  'With all controls at 0 the hand is at rest (relaxed). These controls exist only in `Joe_v3_1.blend`; '
  '**FBX does not carry them**. In FBX, or in any keyframe JSON, key the finger bone rotations directly '
  '(or name one of the 8 hand poses, section 6).\n')
w('| Control | Range | At the top of the range |')
w('|---|---|---|')
w('| `curl_<L|R>_thumb` | 0..1 | thumb joints 1/2/3 flex 25 / 40 / 65 deg |')
w('| `curl_<L|R>_index` | 0..1 | index 80 / 100 / 70 deg (MCP / PIP / DIP) |')
w('| `curl_<L|R>_middle` | 0..1 | middle 82 / 100 / 70 deg |')
w('| `curl_<L|R>_ring` | 0..1 | ring 84 / 100 / 70 deg |')
w('| `curl_<L|R>_pinky` | 0..1 | pinky 86 / 100 / 70 deg |')
w('| `spread_<L|R>` | -1..1 | +1: fingers spread away from the middle finger (thumb 25, index 14, middle 3, ring 10, '
  'pinky 18 deg); -1: they close 60 % of that amount toward the middle finger |')
w(f"\nControls present: {', '.join('`' + c + '`' for c in dump['controls'])}. If you use them, the QA script bakes "
  'their result into plain bone rotations.\n')
w('## 6. The 8 hand poses\n')
w('Full per-bone quaternions for both hands are in `rig/hand_poses.json` (`poses.<NAME>.bones.Left|Right`). In a '
  'keyframe JSON you can just name a pose per hand and key (see MOTION_FORMAT.md). The tables give the left hand as '
  'bone-local euler degrees [X flex, Y twist, Z sideways] for joints 1 / 2 / 3; the right hand is the mirror. Change '
  'hand pose with a blend over 3-6 frames.\n')
for name, p in hp['poses'].items():
    w(f"### {name}\n\n{p['intent']}\n")
    w('| Finger | Joint 1 | Joint 2 | Joint 3 |')
    w('|---|---|---|---|')
    for fing, js in p['euler_left_deg'].items():
        w(f'| {fing} | ' + ' | '.join('[' + ', '.join(f'{x:g}' for x in j) + ']' for j in js) + ' |')
    w('')
w('## 7. What the QA checks on return\n')
w('Feet (lowest shoe point vs the floor, slide of planted feet), hand-to-face distance, finger limit violations, '
  'the side-by-side against the reference (reference camera and chest-height front), Joe-only front and 3/4 renders, '
  'and smoothness (frame-difference roughness and direction flips vs the reference: 0.176 roughness, 56 direction flips, 38 of them outside the snap hits).\n')
open(out, 'w').write('\n'.join(L))
print(out, len(L), 'lines')

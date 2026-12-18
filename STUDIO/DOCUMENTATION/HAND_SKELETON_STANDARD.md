# Hand skeleton standard (studio-wide)

Status: **candidate, pending owner review** (owner task O22, 2026-12-18). First implementation: Joe, rig version
**MC_01 v3.1 (hands)**. MC_01 v3 (22 bones) stays the approved rig until the owner approves v3.1.

## 1. Skeleton

Every character hand gets 15 finger bones, three joints for each of five fingers, parented to the existing
`mixamorig:<Side>Hand` bone. Nothing else in the skeleton changes (the 22 Mixamo body bones keep their names,
rest pose and weights).

| Finger | Bones (Side = Left / Right) | Joints |
|---|---|---|
| Thumb | `mixamorig:<Side>HandThumb1..3` | CMC, MCP, IP |
| Index | `mixamorig:<Side>HandIndex1..3` | MCP, PIP, DIP |
| Middle | `mixamorig:<Side>HandMiddle1..3` | MCP, PIP, DIP |
| Ring | `mixamorig:<Side>HandRing1..3` | MCP, PIP, DIP |
| Pinky | `mixamorig:<Side>HandPinky1..3` | MCP, PIP, DIP |

Total for a Mixamo-based character: 22 + 30 = 52 bones. These are the standard Mixamo finger names, so Mixamo/GLB
finger data imports without renaming.

**Rest pose = relaxed hand.** Bones are placed into the sculpted hand. The approved hand shape is the rest pose, so a
clip with no finger keys shows the approved relaxed hand. That keeps every older clip backward compatible.

**Bone roll.** Each finger bone's local +X is the flex axis (curl toward the palm is +X for every finger and both
hands), +Y runs along the bone, and Z is sideways (spread). The thumb's Z is tilted toward the palm so that +X
opposes it across the palm. The right hand mirrors the left: a left-hand local quaternion (w, x, y, z) is the
right-hand pose (w, x, -y, -z).

**Joint placement.** Joints sit at the mesh creases. On MC_01 the joint centres were measured from the mesh along
each finger (tools/finger_rig/est_*.py), and the measured values are kept in `joints_L.json`. A new character's
hand needs at least two edge loops at every knuckle before it gets bones. Check this first, and if the loops are
missing, ask the owner before adding any.

## 2. Weights

- Finger weights are split out of the old hand weight. For each vertex, the hand plus finger weights add up to the
  old hand weight, so the arm and wrist deform exactly as before.
- Weights follow the finger surface (geodesic), not straight-line distance, so neighbouring fingers never share
  weight. Each joint blends with a smoothstep over a width set per joint, then gets 3 smoothing passes.
- Checks before approval: no knuckle collapse at full curl, no candy-wrapper twist at the wrist (the wrist keeps
  the old weights), and no finger passing through another in any library pose.

## 3. Limits (bone-local euler degrees, order XZY; LIMIT_ROTATION constraints, local space)

| Bone | X flex (+) / extend (-) | Z sideways | Y twist |
|---|---|---|---|
| Finger 1 (MCP) | -20 .. 90 | -22 .. 22 | 0 |
| Finger 2 (PIP) | -10 .. 105 | 0 | 0 |
| Finger 3 (DIP) | -10 .. 80 | 0 | 0 |
| Thumb 1 (CMC) | -25 .. 45 | -35 .. 35 | -30 .. 30 |
| Thumb 2 (MCP) | -10 .. 60 | -10 .. 10 | 0 |
| Thumb 3 (IP) | -15 .. 80 | 0 | 0 |

## 4. Controls

Custom properties on the armature object drive ACTION constraints (actions `HANDCTL_*`). With every control at 0
the hand stays at rest.
- `curl_<L|R>_<thumb|index|middle|ring|pinky>`, 0..1. At 1 the finger is fully curled: thumb 25/40/65 deg; index
  80/100/70, middle 82/100/70, ring 84/100/70, pinky 86/100/70 (MCP/PIP/DIP).
- `spread_<L|R>`, -1..1. At +1 the fingers spread away from the middle finger: thumb 25, index 14, middle 3, ring 10,
  pinky 18 deg. At -1 they close 60 % of that amount toward the middle finger.
- `armature.data['rig_version']` names the rig version (`MC_01 v3.1 (hands)`).

## 5. Hand-pose library format (Stage 2 clip format)

Files: `library/hand_poses/<RIG>/hand_poses.json` (the data), `hand_poses_meta.json` (one Stage 2 clip record for
each pose), and `<RIG>_hand_poses.blend` (one action and one NLA track for each pose; a GLB copy is kept with the
review files).
- `hand_poses.json` has the schema `reoddity_hand_poses/1`, plus `rig`, `fps`, `convention`, and `poses.<NAME>` =
  {intent, euler_left_deg per finger as [[x, y, z] for joints 1..3], bones.{Left, Right}.{bone: quat wxyz}}. The
  Z values are degrees away from the middle finger.
- Clip records: name `HAND_<NAME>`, family `H_HANDS`, base `ANY`, layer `HANDS` (finger bones only, absolute
  bone-local rotations), `mask_bones` = the 30 finger bones, `walk_compatible` true. Play a pose masked over any body
  clip, or one side only. Change pose with a slerp over 3-6 frames.
- Standard pose set (8): RELAXED (= rest), FIST, POINT, OPEN_PALM, SPREAD, THUMBS_UP, HANDLE_GRIP,
  CONTROLLER_GRIP. Props are held by starting from a grip pose and closing each finger joint by joint onto the
  prop surface with a 1.5-3 mm skin margin (tools/finger_rig/grab.py).

## 6. Engine compatibility

Stage 6 keys only the bones that a clip carries. A clip without finger bones leaves the fingers at rest (relaxed),
so every existing approved clip and episode plays unchanged on the new rig. This is verified per vertex, old vs new
rig, in the regression evidence for v3.1. Rendering an episode on the v3.1 rig still needs owner approval of the
rig.

## 7. Follow-up: boss CH02 (planned, starts only after Joe's v3.1 is approved)

1. Check the CH02 hand mesh: count the loops at each knuckle and check that the fingers are separate. If the
   geometry is short, report it to the owner before adding any loops.
2. Measure the joints from the CH02 mesh with tools/finger_rig/est_*.py, which needs a new `joints_L.json`.
3. Run build_finger_rig.py on a copy of the approved CH02 rig to make a new version id. The approved CH02 file is
   never edited.
4. Reuse this standard unchanged: the same bone names, limits, controls and pose names, with the pose values
   re-tuned for CH02's hand proportions.
5. Collect the same evidence as Joe's: an old/new regression with pixel diff, a hand-pose sheet, and one grip test
   (CH02 holding a mug or a phone), then stop for owner review.

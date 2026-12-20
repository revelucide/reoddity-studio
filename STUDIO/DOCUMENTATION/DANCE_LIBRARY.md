# Dance library (studio-wide category, owner decision O28, 2026-12-20)

Dances are full-body motion clips that any studio character can perform. They live in `library/motions/dances/`,
one folder per dance, stored once in a rig-agnostic form and retargeted onto each character through a bone map.
The first entry and baseline is `JOE_DANCE_REF_01` (approved by the owner 2026-12-20, O27).

## Layout

```
library/motions/dances/
  library_dances.json            index: id, status, frames, card path
  bone_maps/<RIG>.json           one per character rig (reoddity_bone_map/1)
  <DANCE_ID>/
    <DANCE_ID>.dance.json        rig-agnostic motion (reoddity_dance/1)  <- the master
    <DANCE_ID>.motion.json       the approved rig-native motion it came from (reoddity_motion/1), kept for provenance
    card.json, CARD.md           the dance card
    thumbnail.png                270x480 still of the dance
tools/dances/
  export_dance.py                rig-native motion -> reoddity_dance/1
  retarget_dance.py              reoddity_dance/1 + bone map + character .blend -> that rig's motion.json + .blend
  render_pair.py                 side-by-side proof render of two characters (internal review)
  dance_common.py                canonical skeleton and helpers
```

Reference videos and their audio are never stored in the repo. The card records their sha256; the files stay
internal on the owner's side and never appear in a reel.

## Format reoddity_dance/1

- Canonical frame: metres, Z up, the character faces -Y, its left is +X. Frame 1 = reference frame 0. Usually 30 fps.
- `bones`: the canonical humanoid skeleton, 52 names: `hips, spine, chest, upper_chest, neck, head`, and per side
  `<side>_shoulder, _upper_arm, _lower_arm, _hand`, `<side>_<thumb|index|middle|ring|little>_<1|2|3>`,
  `_upper_leg, _lower_leg, _foot, _toes`.
- `rotation[frame][bone]`: world-space rotation relative to the rest pose, quaternion (w, x, y, z):
  D = R_pose_world @ R_rest_world^-1. `null` where the source rig has no such bone.
- `root`: hips head offset from its rest position per frame, divided by the source hip height (so it scales to any
  character); `source_hip_height_m` is kept.
- `source.rest_dir`: each source bone's rest direction. At retarget time the target bone's rest direction is swung
  onto it, so A-pose and T-pose rigs reach the same pose.
- `foot_plants.left/right`: per-frame planted flags (toe and ankle at standing height and still).
- `hand_poses.left/right`: per-frame nearest library hand pose (`library/hand_poses/MC01_v3_1`), with its distance.
  Rigs without finger bones keep their relaxed rest hand; the names are there for their hand upgrade.

## Bone map reoddity_bone_map/1

`{character, rig_version, rig_object, facing, up, units, map: {canonical: rig bone}, notes}`. Map only bones the rig
has. A rig that faces another direction sets `facing` (`-Y`, `+Y`, `+X`, `-X`). Current maps: `MC01_v3_1` (all 52),
`CH02_boss` (22 body bones; no fingers yet).

## Adding a dance

1. Animate it on Joe v3.1 (or any mapped rig) and get it through the dance QA (`tools/dance_handoff/import_qa.py`:
   feet, hand-to-face, finger limits, side-by-sides, smoothness no rougher than the reference) and owner approval.
2. `python3 -I tools/dances/export_dance.py RIG.blend bone_maps/<RIG>.json APPROVED.motion.json library/hand_poses/MC01_v3_1/hand_poses.json <ID>/<ID>.dance.json --id <ID>`
3. Write the card (`card.json` + `CARD.md`): name, duration, frame count, hit and beat frames, hand moments, reference
   sha256 (internal), audio source, approval record, QA numbers, file hashes, and a thumbnail. Add the index line.
4. Check the round trip: retarget onto the source rig must match the approved motion (JOE_DANCE_REF_01: within 0.14°).

## Using a dance on a character

```
python3 -I tools/dances/retarget_dance.py library/motions/dances/<ID>/<ID>.dance.json library/motions/dances/bone_maps/<RIG>.json <CHARACTER>.blend OUT_DIR
```

The output motion.json is in that rig's own pose-bone basis; the .blend is a copy of the character with the action.
A new character needs a bone map first. Retargeting keeps the source's foot-plant timing; if a character's legs are
much longer or shorter than the source's, check foot slide with the dance QA before use.

## Status rules

A dance is `approved` only with the owner's own approval record. Retargets onto an approved character with an
approved dance are delegated (D-059) but are shown in the preview like any other asset.

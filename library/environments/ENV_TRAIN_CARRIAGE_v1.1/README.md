# ENV_TRAIN_CARRIAGE_v1.1

A complete metro carriage at dusk: seats, poles, hanging straps, four door pairs, end walls, ad cards with pictures only, city skyline outside the windows.

- Episode name: `"environment": "train_carriage"`
- Marks: `aisle_south`, `aisle_mid`, `aisle_north`, `door_west`, `door_east`, `strap_east`
- Viewpoints: `tc_south`, `tc_north`
- Suggested places for other characters (`cast_spots` in the room JSON): `standing_north`, `standing_door`, `standing_south`
- Units metres, floor at z = 0, 30 fps, lights and materials prefixed `TC_`. Look and painterly filter: Warm Studio.
- The set holds no people.
- Rebuild: `python3 code/build_train.py <path to ENV_WARM_STUDIO_v1.0> <output folder>` (bpy 5.3).
- v1.1 (2026-12-26), refined at the owner's request: windows show the skyline from every angle, slim ceiling vents and lights in place of black bars, picture-only line map above each door, door sills, window gaskets. Same layout, marks, viewpoints, walkable floor and lighting as v1.0, which was never merged.

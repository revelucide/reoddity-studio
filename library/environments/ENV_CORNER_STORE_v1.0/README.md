# ENV_CORNER_STORE_v1.0

A small neighbourhood shop in the evening: wall of drink fridges, shelves, freezer, magazine rack, counter with till, shop front onto a dusk street.

- Episode name: `"environment": "corner_store"`
- Marks: `aisle_front`, `aisle_mid`, `aisle_back`, `counter_front`, `fridge_front`, `shelf_front`, `entrance_inside`
- Viewpoints: `cs_front`, `cs_back`, `cs_mid`
- Suggested places for other characters (`cast_spots` in the room JSON): `cashier`, `queue`, `browser`
- Units metres, floor at z = 0, 30 fps, lights and materials prefixed `SR_`. Look and painterly filter: Warm Studio.
- The set holds no people.
- Rebuild: `python3 code/build_store.py <path to ENV_WARM_STUDIO_v1.0> <output folder>` (bpy 5.3).

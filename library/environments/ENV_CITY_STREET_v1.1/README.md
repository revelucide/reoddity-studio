# ENV_CITY_STREET_v1.1

A 47 m shopping street in late-afternoon sun: twelve shop fronts with awnings, bus shelter, bus, parked cars, trees, lamps, buildings across the road and towers at both ends.

- Episode name: `"environment": "city_street"`
- Marks: `pavement_start`, `pavement_mid`, `pavement_far`, `bus_stop`, `shop_front`, `crossing_view`
- Viewpoints: `ct_south`, `ct_north`, `ct_road`
- Suggested places for other characters (`cast_spots` in the room JSON): `at_shelter`, `passer_north`, `passer_south`
- Units metres, floor at z = 0, 30 fps, lights and materials prefixed `CS_`. Look and painterly filter: Warm Studio.
- The set holds no people.
- Rebuild: `python3 code/build_street.py <path to ENV_WARM_STUDIO_v1.0> <output folder>` (bpy 5.3).
- v1.1 (2026-12-26), refined at the owner's request: leafy planters with flowers, round picture signs above every awning, fuller clothes-shop windows, bluer sky with soft clouds, bands on the bins. Same layout, marks, viewpoints, walkable floor and lighting as v1.0, which was never merged.

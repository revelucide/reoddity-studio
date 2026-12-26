# ENV_CITY_STREET_v1.0

A 47 m shopping street in late-afternoon sun: twelve shop fronts with awnings, bus shelter, bus, parked cars, trees, lamps, buildings across the road and towers at both ends.

- Episode name: `"environment": "city_street"`
- Marks: `pavement_start`, `pavement_mid`, `pavement_far`, `bus_stop`, `shop_front`, `crossing_view`
- Viewpoints: `ct_south`, `ct_north`, `ct_road`
- Suggested places for other characters (`cast_spots` in the room JSON): `at_shelter`, `passer_north`, `passer_south`
- Units metres, floor at z = 0, 30 fps, lights and materials prefixed `CS_`. Look and painterly filter: Warm Studio.
- The set holds no people.
- Rebuild: `python3 code/build_street.py <path to ENV_WARM_STUDIO_v1.0> <output folder>` (bpy 5.3).

# Joe's standing idles

`library_idles.json` lists the idles Stage 6 may use and names the default. `s6/engine/stage6_idle.py` applies it.

| Idle | Status | Notes |
|---|---|---|
| `JOE_IDLE_RELAXED_V2` | approved by the owner 2026-12-23, default from EP002 | arms hang loosely, soft fingers; 240 frames, loops |

- EP001 and the benchmark fixture keep the stance they were made with.
- In a scene: `"idle": "off"` keeps the walking take's arms; `"idle": "<id>"` picks an approved idle.
- It changes only the arms, hands and fingers while he stands. Walking, gestures, looks, legs and foot-lock are untouched, and held poses (sofa, bed) never use it.
- Not covered: walking, and small gestures that barely lift the arms, still use the approved Stage 2 carry pose (hands in front of the thighs).
- The approved Stage 1 idles in `stage1_approved/` are unchanged.
- `build_idle_motion.py` made the motion file from the approved clip `JOE_IDLE_RELAXED_V2.blend`.
- Test: `python3 tests/stage6_idle/test_idle.py`

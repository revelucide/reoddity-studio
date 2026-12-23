# Joe's standing idles

`library_idles.json` lists the idles Stage 6 may use and names the default. `s6/engine/stage6_idle.py` applies it.

| Idle | Status | Notes |
|---|---|---|
| `JOE_IDLE_RELAXED_V2` | approved by the owner 2026-12-23, default from EP002 | arms hang loosely, soft fingers; 240 frames, loops |

- EP001 and the benchmark fixture keep the stance they were made with.
- In a scene: `"idle": "off"` keeps the walking take's arms; `"idle": "<id>"` picks an approved idle.
- It changes only the arms, hands and fingers. Looks, spine, legs, timing and foot-lock are untouched, and held poses (sofa, bed) never use it. An arm that carries a prop keeps its approved pose.
- `default.arms` is `relaxed` (owner 2026-12-23): he also walks with the approved arm swing on top of the idle, and small gestures start from it. The higher a gesture lifts the arm, the more it keeps its approved pose. `"idle_arms": "standing"` in a scene limits the idle to standing.
- The hands hang lower and wider than before, so a tight walk-in shot can fail the camera check. In the EP001 gym walk-in, `medium_full` fixed it.
- The approved Stage 1 idles in `stage1_approved/` are unchanged.
- `build_idle_motion.py` made the motion file from the approved clip `JOE_IDLE_RELAXED_V2.blend`.
- Test: `python3 tests/stage6_idle/test_idle.py`

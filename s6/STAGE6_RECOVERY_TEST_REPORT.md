# Stage 6 — Recovery & Restart Test Report

All tests ran on the real EP000_FIXTURE production job, not a mock-up. Evidence files are in `episodes/EP000_FIXTURE/qc/` and `logs/`.

| # | Scenario | What happened | Result |
|---|---|---|---|
| R1 | **Hard kill mid-render.** `SIGKILL` to the whole process group (runner + Blender) at SC1 frame 43, mid-frame | Checkpoint had 43 frames, all readable, none half-written (`qc/recovery_kill_snapshot.json`). State showed PREVIEW_RENDER `running`. The restarted runner skipped stages 1–8 and resumed at frame 43 | **PASS**: 0 frames rendered twice (render log audit) |
| R2 | **Out-of-memory kill.** Blender reached 6.1 GB after about 600 frames in one process, and the kernel OOM-killed it at SC2 frame 195 | Runner stopped with a structured failure: `PREVIEW_RENDER: render failed rc=-9`, log path. Cause found in the kernel log (memcg OOM) | **PASS** (fail-closed). Fix: Blender restarts every 150 frames, which bounds memory |
| R3 | **Engine update between runs.** The runner and render manager changed, so the engine-version key changed | Assembly and compilation re-ran. Each scene's content key was identical after recompile (3/3), so 408 SC1 and 195 SC2 frames were reused and SC2 resumed at 195 (`qc/render_cache_migration.json`) | **PASS** |
| R4 | **Unchanged stages.** Re-running after every fix | Unchanged stages print `[skip]`. Changed inputs re-run only their stage and the stages downstream. Takes are reused when the path config is unchanged. Only the edited scene recompiles (16.9 s instead of about 60 s) | **PASS** |
| R5 | **Cache key correctness.** An assembler fix left a stale compiled scene in place | Found in testing: the per-scene compile key didn't include engine code. Fixed: every stage key from assembly onward carries the engine version | **PASS** after fix |
| R6 | **Critical validation failures stop the run** | Take float above envelope, blocked insert sightline, 0.05 s sliver shots, stray frame from a replaced camera, missing textures, duration outside 40–60 s: each one stopped the run at its stage with a reason | **PASS**: no silent continue |
| R7 | **Approval gate.** Fixture at PREVIEW_REVIEW | The gate refuses: an engineering fixture with an unapproved script and synthetic narration can never pass | **PASS** |
| R8 | **One render process at a time** | A machine-wide `flock` lock; a second render process exits with `RENDER BUSY` (code 3) | **PASS** (by design; exercised during sample renders) |

**Correction to an earlier report:** the Stage 5.1 render completion report said the two exit-137 kills were "not out of memory" because memory was free afterwards. Given R2, they were most likely the same per-process memory growth; memory was simply released by the time it was checked. The locked Stage 5.1 report is unchanged; the correction is recorded here.

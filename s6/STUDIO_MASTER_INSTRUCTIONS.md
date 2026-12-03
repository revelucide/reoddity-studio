# MC_01 Studio — Master Instructions (entry point)

> No studio master instruction file existed in this workspace when Stage 6 started. This file is a thin index, not a rewrite of any
> existing rules. If you keep a master file elsewhere, merge these pointers into it and treat yours as canonical.

## Read first (do not load whole libraries into context)
- **Protected releases (verify, never edit):** `frozen/*.sha256`, base folders listed in `s6/engine/stage6_dependency_manager.py` (`FROZEN`).
- **Environment release:** `releases/ENV_WARM_STUDIO_v1.0/ENV_WARM_STUDIO_v1.0_manifest.json` (locked, includes the approved saturation exception EXC-S51-ACCENT-001).
- **Character:** MC_01 v3 master (`frozen/mc01_v3_master.sha256`). No geometry, skeleton, weights, material or texture changes. No v4-Face without approval.
- **Motion:** accepted locomotion/IK, Stage 1 (21), Stage 2 (33), Stage 3B (23) clips. Never rewritten.
- **Engines:** Stage 4/4.1 (timing, analyzer, planner, compiler, camera), Stage 5 (blocking, path generator, scene compiler, camera integration), Stage 5.1 look (inside the ENV release). Stage 6 imports them; it never edits them.

## Standing rules
- Facial: sustained jaw ≤ 0.4, brief accents ≤ 0.5, quick blinks only, gaze within the tested range, **no lip-sync** (Joe reacts; goofy mouth poses are deliberate).
- Body: Stage 2 arm limits, no finger gestures, no hand-to-face, no backward stepping, no unsupported hand–prop contact.
- Framing: medium / waist-up is fine; no visible limb may be cut at a joint.
- Real narration is the timing authority. Phrase timing for scenes and movement; only validated/manual word times for punchlines, reveals, reactions and word captions. Never present estimated word times as precise.
- One scene = one continuous take (no teleporting). Location changes are declared hard cuts.
- New props: registry first, modular build second, episode-local quarantined candidate last. Never auto-promoted.
- Priorities (user, 2026-11-24): visible animation defects, character consistency, storytelling quality and production reliability come before arbitrary colour thresholds.
- Never publish anywhere automatically. Local-PC/GPU optimisation stays in the backlog.

## Producing an episode (Stage 6)
1. `episodes/<EPID>/inputs/`: approved script (Stage 4.1 transcript format with `## SCENE <id> <env> <transition>` markers) + the user's narration WAV/MP3.
2. `episodes/<EPID>/episode.json` (schema `s6/engine/stage6_episode_schema.json`): scenes, staging marks, legs, inserts, punchlines, render tiers, captions, audio.
3. `python3 -I s6/engine/stage6_episode_runner.py run episodes/<EPID>`: restartable; stops at PREVIEW_REVIEW.
4. Review the preview. Approve by writing `approvals/preview_approved.json` with the preview's SHA-256. Re-run to render the final.
5. `... status episodes/<EPID>` shows every stage. A failure names the stage, scene and reason.

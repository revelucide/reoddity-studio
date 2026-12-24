---
description: Start a new Joe episode from an approved script and the owner's narration
argument-hint: <EPISODE_ID>
---
1. Run `python3 tools/verify.py`; continue only on VERIFY PASS (otherwise run `bash tools/restore.sh` first).
2. Read `STUDIO/MASTER_CONTEXT.md`, `STUDIO/DOCUMENTATION/PRODUCTION_PIPELINE.md` and `STUDIO/DOCUMENTATION/CAMERA_DIRECTION.md` (only those).
3. Create `s6/episodes/$ARGUMENTS/inputs/` and ask the owner for the approved script and narration audio if not supplied. Never write narration yourself or generate a voice. The owner may supply a human recording or TTS they generated themselves (owner decision 2026-12-16); record which in `approvals.narration_source` (`human` / `owner_tts`).
4. Write the camera plan before any animation (`CAMERA_DIRECTION.md`, Part 1): align the narration first (`run episodes/$ARGUMENTS --until NARRATION_ALIGNMENT` once a draft `episode.json` exists), review every scene, then fill the shot table in `s6/episodes/$ARGUMENTS/plan/CAMERA_PLAN.md`. Written only: no images, no asset changes. Put the shots into each scene's `directed.shots` (preset, azimuth, span; guide lenses are converted to engine mm).
5. Apply the channel watermark (O10, `STUDIO/DOCUMENTATION/CREATIVE_DIRECTION.md`): approved branded library props or wardrobe in most scenes, one visible branded surface per scene, varied objects, never under captions. Draft `s6/episodes/$ARGUMENTS/episode.json` against `s6/engine/stage6_episode_schema.json`. Show the scene plan and the camera plan to the owner before running.
6. Run `cd s6 && python3 -I engine/stage6_episode_runner.py run episodes/$ARGUMENTS`. It stops at PREVIEW_REVIEW: send the preview, save a copy to `C:\Users\Godwin\Videos\RENDERS` when the GTX 1660 Super desktop is connected (never the RTX 3050 laptop), and wait. Never write `approvals/` files yourself.

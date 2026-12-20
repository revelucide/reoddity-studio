---
description: Start a new Joe episode from an approved script and the owner's narration
argument-hint: <EPISODE_ID>
---
1. Run `python3 tools/verify.py`; continue only on VERIFY PASS (otherwise run `bash tools/restore.sh` first).
2. Read `STUDIO/MASTER_CONTEXT.md` and `STUDIO/DOCUMENTATION/PRODUCTION_PIPELINE.md` (only those).
3. Create `s6/episodes/$ARGUMENTS/inputs/` and ask the owner for the approved script and narration audio if not supplied. Never write narration yourself or generate a voice. The owner may supply a human recording or TTS they generated themselves (owner decision 2026-12-16); record which in `approvals.narration_source` (`human` / `owner_tts`).
4. Apply the channel watermark (O10, `STUDIO/DOCUMENTATION/CREATIVE_DIRECTION.md`): approved branded library props or wardrobe in most scenes, one visible branded surface per scene, varied objects, never under captions. Draft `s6/episodes/$ARGUMENTS/episode.json` against `s6/engine/stage6_episode_schema.json`. Show the scene plan to the owner before running.
5. Run `cd s6 && python3 -I engine/stage6_episode_runner.py run episodes/$ARGUMENTS`. It stops at PREVIEW_REVIEW: send the preview, save a copy to `C:\Users\Godwin\Videos\RENDERS` when the GTX 1660 Super desktop is connected (never the RTX 3050 laptop), and wait. Never write `approvals/` files yourself.

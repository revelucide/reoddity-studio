# Production Pipeline

New episodes use the shot engine: see `SHOT_ENGINE.md` (owner, 2026-12-26). The approval steps below apply to both engines.

## Approval-gated workflow (this brief)
| # | Step | Output | Gate |
|---|---|---|---|
| 1 | Script approval | approved script (Stage 4.1 transcript format with `## SCENE <id> <environment> <transition>` markers) | **You approve** |
| 2 | Narration audio inspection | decode check, duration, channels, loudness, music presence | Automatic; issues reported |
| 3 | Timeline and phrase alignment | `timing.json`; anchor report; review sheet + corrections template for uncertain words | Mandatory punchline anchors must be validated or corrected before the final |
| 4 | Storyboard approval | scene review and camera plan (`CAMERA_PLAN.md`, see [CAMERA_DIRECTION.md](CAMERA_DIRECTION.md)): location, action, emotion, purpose of each camera choice, timing from the real audio. Written only | **You approve** |
| 5 | Approved asset mapping | each shot mapped to registry assets (Joe, clips, expressions, Warm Studio, props) | Automatic, from `ASSET_REGISTRY.md` |
| 6 | Missing asset identification | list of anything not in the registry | Reported |
| 7 | New asset creation and approval | episode-local **candidates** (quarantined) with visual previews | **You approve** each new asset |
| 8 | Scene and shot construction | per-scene take (accepted locomotion), scene plan, compiled scene `.blend` | Automatic QC |
| 9 | Animation tests | short test renders of risky moments | Reviewed |
| 10 | Representative shot review | one frame per shot + transitions + punchlines | **You review** |
| 11 | Full preview | complete episode at Tier A (540×960) | **You review** |
| 12 | QC | numeric + visual (QUALITY_CONTROL.md) | Must pass |
| 13 | Final render approval | native Tier B (720×1280 from EP002, owner 2026-12-21) and final MP4 | **You approve** release; never auto-published |

Approved assets don't need approval again unless they change. New candidates stay separate until you approve them.

Step 7 covers episode-local candidates (a prop, a graphic). A whole new **environment** or **character** is not built inside an
episode: it follows its own lifecycle in [NEW_ENVIRONMENT_PLAYBOOK.md](NEW_ENVIRONMENT_PLAYBOOK.md) or
[NEW_CHARACTER_PLAYBOOK.md](NEW_CHARACTER_PLAYBOOK.md), and an episode can use it only after it is
released and the engine version that loads it is approved.

## How Stage 6 implements it (engine reference: `ENGINE/STAGE_6/`)
- **State machine** `s6/engine/stage6_episode_runner.py`, 14 stages:
  1. INPUT_VALIDATION
  2. ASSET_RESOLUTION
  3. NARRATION_ALIGNMENT
  4. STORY_PLANNING
  5. SCENE_ASSEMBLY
  6. ANIMATION_COMPILATION
  7. CAMERA_VALIDATION
  8. TECHNICAL_QC
  9. PREVIEW_RENDER
  10. **PREVIEW_REVIEW** (hard gate)
  11. FINAL_RENDER
  12. AUDIO_CAPTION_ASSEMBLY
  13. FINAL_QC
  14. DELIVERY_READY
- **Checkpoints:** the runner checkpoints after every stage, skips unchanged stages and re-runs only what an input change invalidates. Renders resume per frame, in 100-frame chunks.
- **Not yet in the engine:** steps 4, 7 and 10 of the table above (storyboard approval, new-asset approval, representative-shot review) are manual today. The engine has one hard gate (PREVIEW_REVIEW).

## Episode folders
- Engine working folders: `s6/episodes/<EPID>/` (inputs, plan, scenes, renders, audio, captions, qc, final, state.json).
- Documentation and planning: `STUDIO/EPISODES/<EPID>/`. Engine outputs stay where the engine writes them; the documentation links to them.
- Previous episodes are never overwritten, and episodes never share mutable temp files.

## Render tiers (measured, cloud CPU, Mesa llvmpipe)
| Tier | Settings | Seconds per frame |
|---|---|---|
| A preview | EEVEE 540×960, 1 sample | 5.3 (office) to 7–8 (gym) |
| Approved Stage 5.1 look | EEVEE 540×960, 6 samples | 17–21 |
| B final | EEVEE native 1080×1920, 6 samples | about 42 |

A preview is never upscaled and called final.

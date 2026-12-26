# Reoddity Studio — Claude operating rules

Automated Blender/Python/FFmpeg studio that makes 9:16 reels starring **Joe (MC_01 v3)**.
Full context: `STUDIO/MASTER_CONTEXT.md`. Read only the docs a task needs (`STUDIO/DOCUMENTATION/TOKEN_EFFICIENCY_POLICY.md`).

## First thing in a fresh session
The repo must be at `/home/claude/work` (the approved engines use that root). If assets are missing, run `bash tools/restore.sh`
(or `--from-dir DIR` with the bundle files). Then `python3 tools/verify.py` must print `VERIFY PASS` before any production work.

## Hard rules (owner's standing instructions)
- Approved assets are immutable: never overwrite, edit, move, rename, delete or regenerate anything under `frozen/`, `MC01_v3/`,
  `stage1_approved/`, `ub/pkg/`, `s2/`, `s3b/`, `s4/`, `s41/`, `s5/`, `v3/`, `pkg_v3/`, `releases/`, the root locomotion scripts,
  or `assets.lock.json`. A hook blocks these. A change means a new version + the owner's explicit approval.
- Never change Joe's geometry, skeleton, skin weights, materials or textures. No MC_01 v4 / v4-Face without approval.
- Facial limits: sustained jaw ≤ 0.4, accents ≤ 0.5, quick blinks, gaze in range, **no lip-sync**.
- Framing: medium/waist-up fine; no visible limb cut at a joint.
- Camera direction (owner, 2026-12-24, every current and future animation project): follow `STUDIO/DOCUMENTATION/CAMERA_DIRECTION.md`. Before animating, review every scene for visual storytelling, spatial continuity, anticipation, escalation and comedic payoff, and write the camera plan timed to the real narration. Every movement, angle and transition needs a stated story or comedy purpose. Planning is written only: no image generation, no asset changes.
- Story and pacing (every new episode): follow `STUDIO/DOCUMENTATION/STORY_PACING.md`. Before the camera plan, write the one-page beat map: what the viewer is waiting to find out, and something new at least every 4 s or a stated reason to hold. Check it with `tools/pacing_report.py` (report only, never a gate). Never reword the owner's script.
- Channel watermark (owner decision O10, 2026-12-17, every reel from EP001 on): the word REODDITY in plain white bold uppercase (caption font), no other words, outline, shadow or second colour, printed IN the scene as a texture/decal on darker or saturated surfaces (clothing, dark props), small and quiet. Never an overlay, never on a face or skin, never under the caption box, never on boss-message screen text. Aim for one branded surface in most scenes, varied object. Branded items are library assets (QC + sha256); Joe's approved assets, Warm Studio and locked rooms stay unchanged (place props with C3). Details: `STUDIO/DOCUMENTATION/CREATIVE_DIRECTION.md`.
- Never auto-publish (YouTube, TikTok, Facebook). Approve or promote only what the delegation in `STUDIO/DOCUMENTATION/APPROVAL_RULES.md` allows (owner decision 2026-12-16: run as automatically as quality allows; the owner keeps inputs, one preview review, the final release and anything that defines the studio). Log every delegated decision in the episode's `DECISIONS.md`. Don't use Higgsfield.
- Verify hashes from the real manifests; never invent hashes, paths, versions, dates or decisions. Record uncertainty in
  `STUDIO/DOCUMENTATION/WORKFLOW_DISCOVERY.md` instead of resolving it with unapproved changes.
- Priorities: visible animation defects, character consistency, storytelling, production reliability, then colour thresholds.
- Reoddity work uses only the owner's GTX 1660 Super desktop (Windows user `Godwin`). Never use or write to the RTX 3050 laptop, which is for the owner's other projects.
- Finished MP4s are also saved to the desktop after owner approval: `C:\Users\Godwin\Videos\RENDERS` (owner decision 2026-12-15; replaces `C:\Users\kingb\Videos\RENDERS`).

## Making an episode
New episodes use the shot engine (owner, 2026-12-26): `python3 s6/shot_engine/runner.py ...`, guide `STUDIO/DOCUMENTATION/SHOT_ENGINE.md`. The Stage 6 commands below are for episodes built with it.

`/new-episode`, `/episode-status`, `/verify-assets`. Engine: `cd s6 && python3 -I engine/stage6_episode_runner.py run episodes/<EPID>`
(restartable; stops at PREVIEW_REVIEW for the owner). Episode work stays in `s6/episodes/` (not committed).
Narration outside 35–65 s needs the owner's `approvals/duration_exception.json`. Finals render at 720×1280 (owner, 2026-12-21).
After any engine change run `bash tools/run_tests.sh --regression` (about 4 min). One-off scripts stay outside the repo (e.g. `/tmp`).

## Git
Branch per change, PR to `main`. PRs that touch no protected path and no QC threshold are merged by Claude once CI is green and tests + regression evidence are in the PR; protected paths still need the owner's `approved-change` label (CODEOWNERS). CI verifies protected hashes. No force-push, no release deletion.

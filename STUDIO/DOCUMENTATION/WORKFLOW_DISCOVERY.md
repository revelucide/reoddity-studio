# Workflow Discovery — established decisions and open questions

Sources:
- your briefs for Stages 1–6, 5.1 QC/release and this documentation task
- project memory notes
- the files inspected on 2026-12-02

Every item gives its source. Nothing here is inferred without saying so.

## 1. Project goals
| Decision | Source |
|---|---|
| Original animated short-form reels | Stage 6 brief; this brief |
| Target: **one reel per day** (long-term; Stage 6 is development and testing only, not unrestricted daily production) | Stage 6 brief |
| Typical length **40–60 s**; exceptions need deliberate approval | Stage 6 brief; this brief |
| You approve the script and supply the narration; production is then automated as far as quality allows | Stage 6 brief; this brief |
| Vertical **9:16**, 30 fps; finals 720×1280 from EP002 on (was 1080×1920), H.264 + stereo AAC | Stage 6 brief; owner 2026-12-21 |
| First full episode stops at preview for your review before expensive final rendering | Stage 6 brief |
| Never auto-publish to YouTube, TikTok or Facebook | Stage 6 brief |

## 2. Content direction
- Relatable comedy, absurd real-life situations, interesting facts, occasional horror.
- Dark humour, sarcasm, unexpected twists, profanity when appropriate to the approved script.
- Don't copy other creators' scripts or recognisable visual assets.

Sources: Stage 6 brief; this brief.

## 3. Narration and performance
- External off-screen narration. The real narration is the timing authority (Stage 4.1, Stage 6).
- **No lip-sync** and no phoneme/viseme animation. Joe reacts through facial expressions and body acting. Keep the deliberately goofy mouth poses (Stage 4 approval).
- **Stage 3C realistic lip-sync is skipped/deferred.** The LIPSYNC channel layer stays reserved in the Stage 3B library (Stage 3B spec; this brief).
- Facial limits (Stage 3A approval, 22 Nov 2026): morph targets only, quick blinks only, sustained jaw ≤ 0.4, brief accents ≤ 0.5, gaze within the tested range.

## 4. Technical direction
- Blender (5.3 as a Python module in the cloud workspace), Python, FFmpeg, Claude Code/Desktop.
- Reusable rigs, animation libraries, environments, props and graphics.
- Modular scene/shot rendering, deterministic operations, caching, checkpoints, resumable jobs.
- **No paid APIs** for facial/narration work (Stage 3 brief).
- **Rendering location (your stated preference, Dec 2026):** your PC shell turned out to be a GPU-less VM, so renders run in the cloud and every finished MP4 is saved to `C:\Users\kingb\Videos\RENDERS`. **Updated 2026-12-15 (owner):** Reoddity work uses only the GTX 1660 Super desktop, and finished MP4s go to `C:\Users\Godwin\Videos\RENDERS` there; the RTX 3050 laptop stays untouched. Local PC/GPU render optimisation stays in the backlog (Stage 4–6 briefs). *Not verified now: your PC was not connected during this inspection.*
- Priority order (24 Nov 2026): visible animation defects, character consistency, storytelling quality and production reliability **before** arbitrary colour thresholds.

## 5. Character and environment history (verified against files)
- `Joe_rigged_optimized.zip`: first optimised rig baseline (contents = `out/`).
- `Joe_rigged_v2.zip`: corrected rig + accepted IK foot-lock (contents = `out3/`, frozen in `frozen/approved.sha256`). The IK test report calls this "approved Joe_rigged.glb (v2)".
- **MC_01 v3 (T2):** shirt-hem correction on lower T-shirt weights only, **144 of 1,085 shirt vertices, 0–8.94 cm above the hem**. "Only the T2 settings are shipped" (`pkg_v3/MC01_v3_validation_report.md`). It supersedes all earlier candidates and is the immutable master.
- ENV_WARM_STUDIO_v1.0: released and locked 2026-11-24.

## 6. Unresolved questions (not answered here; need your decision)
| # | Question | Why it matters |
|---|---|---|
| Q1 | **EP001 length vs the engine:** the Stage 6 engine rejects narration outside 35–65 s. EP001 is 87.43 s. Approve a per-episode duration exception in the engine config? | Without it EP001 fails at INPUT_VALIDATION. Any engine change needs your authorisation |
| Q2 | Where are the EP001 narration file, script and earlier storyboard? | Not found in the cloud workspace. Your PC was not connected (2026-12-02) |
| Q3 | EP001 narration already contains BGM: are sound effects allowed on top? What loudness target applies to a mix that already contains music? | The engine mixes SFX and normalises to −14 LUFS |
| Q4 | Real-voice alignment with music under the voice may validate fewer words than the 19% benchmark. Accept phrase-level timing for non-punchline moments, plus manual corrections for anchors? | Word captions and punchlines need validated anchors |
| Q5 | Captions for EP001: word-by-word captions as in Stage 6, or none? | Was not specified for EP001 |
| Q6 | "Interesting facts" segments (e.g. the planet explanation): what is the approved graphic or explainer-card style? | No approved graphics package exists. `EPISODES/EP001/GRAPHICS/` is empty |
| Q7 | Native 1080×1920 final costs about 16 h per 45 s on the cloud CPU (about 31 h for 87 s). Accept that, render at a lower tier, or prioritise the GPU path? | **Resolved 2026-12-21:** finals are 720×1280 (owner); the desktop GPU renders about 1.3–1.6 s/frame |
| Q8 | Stage 2 and Stage 3B packages are labelled "candidate" in their own READMEs and frozen-manifest names. Your later briefs list them as approved and protected. Confirm, so the registry can say "approved" without a caveat | Approval evidence is a brief statement, not a record file |
| Q9 | Which file is the "Joe_rigged.glb" earlier baseline in the history: `out/`, `out2/` or `out3/`? | Three different files share that name |
| Q10 | Should a copy of `STUDIO/` documentation also live on your PC? | Not verifiable while it is disconnected |
| Q11 | Stage 3A face candidate (`s3/pkg/candidate/MC01_v3_FACE_CANDIDATE_s3a.blend`): keep as historical or retire? | Stage 3B was built from it |
| Q12 | Remove the stray `__pycache__/` that Stage 6 created inside the locked release's `code/` folder, and stop the engine writing bytecode there? | The locked folder contains 2 unlisted files (the manifest files are intact) |
| Q13 | Remove the empty, unlisted file `scenes/x` found inside the locked `ENV_WARM_STUDIO_v1.0` folder? | 0 bytes, not in the manifest or zip; left untouched |
| Q14 | Preserve Joe's original rigging scripts (`rig.py`, `fix_legs.py`, `fix_sleeves.py`, `finalize.py`) as historical evidence in the repository? | **Kept 2026-12-25** in `CHARACTERS/MC_01_JOE/rigging_history/`; not frozen; unverified whether they reproduce v1 exactly |
| Q15 | Where was Joe's source model (`joe-realistic-human-3d-model.zip`) obtained, and under what licence? | No source or licence record found |
| Q16 | ~~Approve the NEW_ENVIRONMENT_PLAYBOOK and NEW_CHARACTER_PLAYBOOK as policy?~~ | **Resolved 2026-12-04: approved by the owner (PR #3)** |
| Q17 | Joe's approved hand texture `Hands_BC.png` (sha256 prefix bcfbcd4ea4d1ec0d, same file in MC_01 v3 and the v3.1 hands candidate) has a smear on the inner wrist that reads like a small hole in palm-facing close-ups. Fix the texture (a change to an approved asset) or keep palms turned from close cameras? | Found 2026-12-18 (O22). Geometry checked: no open edges at the wrist; a plain material hides it, so it is the colour texture. Invisible at full-body size |
| Q18 | The approved MC_01 v3.1 rig file (`rigs/MC01_v3_1/MC01_v3_1_Joe_hands.blend`, sha256 d1dd0fcb…f97c) stores its 19 texture paths relative to the temporary folder it was built in (`//../home/claude/work/MC01_v3/textures/…`), so they do not resolve when the file is opened from `rigs/MC01_v3_1/`. Re-save the rig with correct relative paths (new sha256, a change to an approved file) or keep the engine relink? | Found 2026-12-20 putting the rig into EP001. The images are the unchanged MC_01 v3 master textures; `stage6_hands.relink_textures()` points each missing image at `MC01_v3/textures/<same name>` in memory (rig file untouched), and the compile report lists it |
| Q19 | Where was the source model for Yuna's head obtained (owner upload, sha256 0a2a28a1…58a8), and under what licence? | No source or licence record found. It matters before Yuna appears in a published video |

# MC_01 STUDIO — MASTER CONTEXT
**Read this first.** Then open only the documents your task needs (see the map at the bottom).
Project root (verified 2026-12-02): `/home/claude/work` (cloud workspace). All paths below are relative to it unless absolute.

## What the studio is
An original animated short-form studio. It turns a **user-approved script + user-supplied narration** into a finished vertical reel (9:16), starring the 3D character **Joe (MC_01)**, with as much automation after approval as quality allows.
- **Format:** 9:16 vertical, 30 fps. Finals render at 720×1280 from EP002 on (owner, 2026-12-21; the earlier target was 1080×1920), H.264 + stereo AAC. Typical length is 40–60 s; anything else needs deliberate approval (EP001 is an approved-in-principle 87.43 s pilot, see its plan).
- **Goal:** one reel per day. *Not yet achievable:* measured native-final render cost is about 42 s/frame on the cloud CPU (see ENGINE docs).
- **Content:** relatable comedy, absurd situations, interesting facts, occasional horror. Dark humour, sarcasm, twists, and profanity when the script calls for it.
- **Narration:** external, off-screen. **No lip-sync** (Stage 3C deferred). Joe reacts with face and body acting; his goofy mouth poses are intentional.

## Approved references (protected; never modify)
| Asset | Where | Status |
|---|---|---|
| **MC_01 v3 (T2 hem settings)**: Joe's master | `MC01_v3/` (blend, fbx, glb + 20 textures) | Approved master, immutable |
| **Yuna V4.1**: canonical static character design | [`APPROVED_ASSETS/CHARACTERS/YUNA/`](APPROVED_ASSETS/CHARACTERS/YUNA/CHARACTER_MASTER.md) (records; binaries in project file storage) | Approved 2026-12-23, immutable; no rig yet, not usable in episodes |
| Accepted locomotion + IK foot-lock | root scripts in `frozen/accepted_loco.sha256` | Accepted, immutable |
| Animation libraries | Stage 1 (21 clips), Stage 2 (33 clips = 24 presets + 5 combos + 4 walk tests), Stage 3B face (23 clips, 34 shape keys) | Approved by your later briefs (see APPROVAL_RULES) |
| Production engines | Stage 4, 4.1, 5 (frozen), 5.1 look (inside the release), Stage 6 (development only) | See ENGINE |
| **ENV_WARM_STUDIO_v1.0** | `releases/ENV_WARM_STUDIO_v1.0/` (+ `.zip`) | Approved, released, **locked**, read-only |
| GymDay Stage 5.1 final | `s51/out/MC01_STAGE5_1_GymDay_Refined.mp4` (540×960, 30 fps, 891 frames, 29.7 s) | Approved reference, unchanged |

Joe and Warm Studio are **separate packages**. Never merge them into one replaceable master.

## Core rules (details in DOCUMENTATION/)
1. **Asset-first:** check [`APPROVED_ASSETS/ASSET_REGISTRY.md`](APPROVED_ASSETS/ASSET_REGISTRY.md) before searching, building or regenerating anything.
2. **Protected means untouched:** no edits, re-saves, moves, renames or "fixes" to approved files. Work on episode-local copies. A name containing "final", "master" or "approved" proves nothing: the registry and manifests decide.
3. **New = candidate:** new props, motions, looks and graphics stay quarantined until you explicitly approve them. Nothing is auto-promoted.
4. **Approval gates:** script → narration inspection → alignment → storyboard → asset mapping → new assets → shots → animation tests → representative shots → full preview → QC → final render approval. Always show visuals before asking for approval.
5. **Timing authority:** the real narration audio. Phrase timing drives scenes; only validated word anchors drive punchlines and word captions. Never present estimated timings as precise.
6. **QC is numeric and visual:** every gate compares measured values with written limits. A technically passing video still gets a visual review. Exceptions are narrow, recorded and never generalised (e.g. the 0.840 accent exception).
7. **Token efficiency never lowers quality:** scripts for deterministic work, caches, checkpoints, no repeated discovery.
8. **Never auto-publish.**
9. **Camera direction is storytelling:** every project gets a scene review and a written camera plan before animation, and every camera choice has a stated purpose ([`DOCUMENTATION/CAMERA_DIRECTION.md`](DOCUMENTATION/CAMERA_DIRECTION.md)).

## Where things are
| Need | Open |
|---|---|
| All decisions, goals, open questions | [`DOCUMENTATION/WORKFLOW_DISCOVERY.md`](DOCUMENTATION/WORKFLOW_DISCOVERY.md) |
| Look, tone, acting, editing | [`DOCUMENTATION/CREATIVE_DIRECTION.md`](DOCUMENTATION/CREATIVE_DIRECTION.md) |
| Camera, shot planning, transitions | [`DOCUMENTATION/CAMERA_DIRECTION.md`](DOCUMENTATION/CAMERA_DIRECTION.md) |
| Step-by-step production | [`DOCUMENTATION/PRODUCTION_PIPELINE.md`](DOCUMENTATION/PRODUCTION_PIPELINE.md) |
| QC limits and evidence | [`DOCUMENTATION/QUALITY_CONTROL.md`](DOCUMENTATION/QUALITY_CONTROL.md) |
| Who approves what | [`DOCUMENTATION/APPROVAL_RULES.md`](DOCUMENTATION/APPROVAL_RULES.md) |
| Protected-file rules | [`DOCUMENTATION/PROTECTED_ASSET_POLICY.md`](DOCUMENTATION/PROTECTED_ASSET_POLICY.md) |
| Making a new environment | [`DOCUMENTATION/NEW_ENVIRONMENT_PLAYBOOK.md`](DOCUMENTATION/NEW_ENVIRONMENT_PLAYBOOK.md) |
| Making a new character, e.g. MC_02 | [`DOCUMENTATION/NEW_CHARACTER_PLAYBOOK.md`](DOCUMENTATION/NEW_CHARACTER_PLAYBOOK.md) |
| Working efficiently | [`DOCUMENTATION/TOKEN_EFFICIENCY_POLICY.md`](DOCUMENTATION/TOKEN_EFFICIENCY_POLICY.md) |
| Reference videos/images for consistency checks | [`APPROVED_ASSETS/REFERENCE_MEDIA.md`](APPROVED_ASSETS/REFERENCE_MEDIA.md) |
| Every approved file + checksum | [`APPROVED_ASSETS/ASSET_REGISTRY.md`](APPROVED_ASSETS/ASSET_REGISTRY.md), `APPROVED_ASSETS/asset_inventory.json` |
| Joe | [`APPROVED_ASSETS/CHARACTERS/MC_01_JOE/`](APPROVED_ASSETS/CHARACTERS/MC_01_JOE/CHARACTER_MASTER.md) |
| Warm Studio | [`APPROVED_ASSETS/ENVIRONMENTS/ENV_WARM_STUDIO_v1.0/`](APPROVED_ASSETS/ENVIRONMENTS/ENV_WARM_STUDIO_v1.0/ENVIRONMENT_MASTER.md) |
| EP001 | [`EPISODES/EP001/EP001_PRODUCTION_PLAN.md`](EPISODES/EP001/EP001_PRODUCTION_PLAN.md) |
| Engines and rendering | [`ENGINE/ENGINE_DOCUMENTATION.md`](ENGINE/ENGINE_DOCUMENTATION.md) |

Earlier index: `s6/STUDIO_MASTER_INSTRUCTIONS.md` (Stage 6, 2026-11-30). This file supersedes it as the entry point; that file is left unchanged.

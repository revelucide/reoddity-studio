# Stage 6 — Limitations (honest status)

## Acceptance status
- **No episode has been accepted.** The required inputs, an approved script and your real narration, have not been supplied.
- The engine was built and tested on **EP000_FIXTURE**: the *proposed* "Wellness Week" script with **synthetic espeak narration**. A second fixture, EP000_ALT (gym → office), checked that a new script runs without code changes.
- The fixture stops permanently at PREVIEW_REVIEW. Gates H–J (preview approval, native final, final release QC) have **not run**.
- The following deliverables don't exist yet and are not claimed:
  - `MC01_STAGE6_EP001_Final.mp4`
  - EP001 versions of the captions, performance plan and timeline (fixture versions exist under the EP000_FIXTURE name)

## Rendering cost (measured on this machine: 2 CPU cores, Mesa llvmpipe software OpenGL)
| Tier | Settings | Measured per frame | 45 s episode (1,353 frames) |
|---|---|---|---|
| A preview | EEVEE 540×960, 1 sample, compositor on | 5.3 s office · 7–8 s gym | ≈ 2.3 h |
| B final | EEVEE native 1080×1920, 6 samples (approved look) | ≈ 42 s | ≈ 16 h |

- **One reel per day is not achievable with Tier B in this environment.** Throughput was measured, not assumed.
- The render manager is built for faster hardware later (per-frame cache, resumable chunks, tier settings in the episode file), but local PC/GPU optimisation stays in the backlog as instructed.
- **Tier A at 1 sample shows some grain** on hair and edges. It's meant for judging timing and staging, not the final look.
- **Tier B scales the painterly filter radius with resolution** (`painterly_scale_with_resolution`), so the look matches the approved 540-px reference. This is a render-tier decision for you to confirm at the first native final.
- **Blender's memory grows by about 30 MB per frame** in this setup. Renders restart Blender every 100 frames; a single long process was OOM-killed at 6.1 GB.

## Timing and narration
- With real narration, word timing comes from the Stage 4.1 aligner. Its real-voice benchmark validated only **about 19%** of words automatically.
- Expect review sheets and a short corrections file for the mandatory punchline anchors. The final release is refused until those anchors are validated or corrected.
- Final word-by-word captions accept only `aligned-validated` or `manual` word times. The synthetic `exact-synthetic` times are accepted for the engineering preview only.

## Performance and staging
- **One continuous take per scene.** Location changes and time jumps are hard cuts between scenes; Joe never moves position within a scene except by walking.
- **Camera presets come from Stage 4.1 and Stage 5.** Stage 6 adds:
  - `prop_insert`, a runtime extension, validated against the prop with the Stage 5 sightline test
  - merging of consecutive identical framings
  - inserts snapped to existing cuts
- **No hand–prop interaction** (typing, sitting, holding). Scripts describing these are told by the narrator while Joe reacts. Sitting would need new approved motion.
- **The desk is modelled conservatively** in camera validity: its footprint is treated as solid up to 1.2 m. An over-the-shoulder view of the office chair from Joe's side of the desk is rejected, so the fixture uses look → insert instead.
- **Story analysis uses the approved Stage 4.1 lexicon.** Gesture and shot choices are automatic and deterministic, and some will need your directing notes after a real preview. Example: the final office scene is one long waist-up deadpan, about 10 s.
- **Takes longer than the approved 17.7 s** are padded with the approved standing settle, and the padded take still runs through the approved locomotion checks.

## Audio and captions
- **Sound effects are synthesised locally** (whoosh, reveal sting, accent, awkward sting): original, licence-free and structure-driven, at most one per 1.5 s.
- **No music:** none is bundled. A music request without a licensed track you supply is reported, never improvised.
- **Captions:** Inter ExtraBold, white with black outline, yellow highlight on the spoken word, bottom safe area for the whole reel (owner decision 2026-12-16); captions never move to the top. Face overlap with the caption zone is reported; camera and staging keep the face clear.

## Inherited and recorded
- The Stage 4/4.1 registry segment-label discrepancy (0.3–0.5 s) is unchanged and documented.
- **Correction:** the Stage 5.1 exit-137 kills were most likely out-of-memory, not external (see the recovery report).
- **No studio master instruction file existed here.** `s6/STUDIO_MASTER_INSTRUCTIONS.md` is a thin index; merge it into yours if you have one.

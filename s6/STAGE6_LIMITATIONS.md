# Stage 6 — Limitations (honest status)

## Status (2026-12-25)
- EP001 is the first episode made with the engine. The owner published its 540×960 preview v15, so the engine's own native-final stages have not yet run on a real episode.
- `s6/fixtures/EP_BENCH` is the test episode (synthetic espeak voice). It can never be released.

## Rendering cost
See [RENDER_TOOLS.md](../STUDIO/ENGINE/RENDER_TOOLS/RENDER_TOOLS.md). In short: the GTX 1660 Super desktop makes one reel a day possible (720×1280 in about 1 h 45 min); EEVEE on the cloud CPU does not.
- **Tier A at 1 sample shows some grain** on hair and edges. It's for judging timing and staging, not the final look.
- **Blender's memory grows by about 30 MB per frame** on the cloud CPU, so renders restart Blender every 50 frames.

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
- **Hand–prop contact is limited to approved cases:** the briefcase carry, the game controller grip, and the held sofa and bed poses. Anything else needs a new pose or grip.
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

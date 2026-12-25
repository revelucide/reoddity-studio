# Creative Direction

## Tone and story
- **Content:** relatable situations, absurd developments, sarcastic or darkly funny reactions, a clear twist, a payoff. Interesting-fact episodes are in scope; horror occasionally.
- **The narrator tells, Joe reacts.** The joke lands on Joe's face or body *at* the punchline anchor, never after it.
- **Keep one question open.** The first 3 seconds make the viewer ask why, and the last answer is the punchline. Method and beat map: [STORY_PACING.md](STORY_PACING.md).
- **Don't rewrite the approved script.** Don't add story events. Don't shorten or speed up the narration without approval.

## Character performance (MC_01 Joe)
- **Consistency:** Joe looks identical in every shot and location: same face, proportions, clothes (white T-shirt, khaki shorts, sneakers) and materials.
- **Acting:**
  - body language from the approved Stage 1 and 2 libraries; facial expressions from the 12 Stage 3B presets
  - prefer reuse over new animation
  - deliberate pauses, readable silhouettes, natural transitions
- **Avoid:**
  - repeated identical shrugs
  - random hand movement
  - constant exaggerated reactions
  - mechanical emotion changes
  - unnecessary walking
  - expressions too subtle for the camera
- **Limits:**
  - Stage 2 arm limits
  - no finger gestures
  - no hand-to-face contact
  - no backward stepping
  - no unsupported hand–prop contact (typing, sitting, holding need new approved motion)
  - one scene = one continuous take; no teleporting
- **Faces read at medium close-up on a phone.** At waist-up, body acting must carry the emotion (Stage 3B QA).
- **Anatomy and framing:** medium and waist-up framing are fine; **no visible limb may be cut at a joint** (your standing rule).

## Look: Warm Studio (ENV_WARM_STUDIO_v1.0)
- **Palette:** warm cream architecture, muted teal grounding, terracotta trim, charcoal equipment, one mustard focal accent per frame (`style/environment_style_profile.json`).
- **Avoid:** generic grey, primitive-block look, flat lighting, neon, busy floors, clutter, heavy bloom, AI-template aesthetics.
- **Light:** soft directional light (sun + area keys + cool rim) with AgX colour management. A painterly treatment and depth haze apply to the **environment only**; Joe is never filtered.
- **Accent saturation:** the approved 0.840 exception applies **only** to the GymDay Stage 5.1 frames. New work is measured against 0.75 (QUALITY_CONTROL).

## Channel watermark (owner decision O10, 2026-12-17)
Every reel from EP001 on carries the channel name inside the world, never as an overlay.
- **Mark:** the word `REODDITY`, plain white, bold, uppercase, sans-serif (the caption font). No other words, no logo design, no outline, no shadow, no second colour.
- **In-world:** a texture or decal on a scene surface, so it takes the scene's light, shading, folds and perspective (a sweater chest, a book cover, a mug).
- **Quiet:** small, readable when the eye lands on it, never the focus of a shot.
- **Surfaces:** white only reads on darker or saturated surfaces. Skip pale walls and light props.
- **Never:** on any character's face or skin, under the caption box, or on the boss-message screen text.
- **Frequency:** not every shot. Aim for one branded surface visible somewhere in most scenes, and vary the object from scene to scene.
- **Assets:** every branded texture or prop is an in-style library asset, QC'd with its sha256 recorded. A branded variant of Joe's tee is a new texture variant; the approved original stays untouched. Warm Studio and locked environments are never edited: branded props go in with C3 placed props.
- **QC:** preview QC reports (report only, not a gate) which shots show the mark and on what, and confirms it never sits under the captions or on a face.
- **Design approval:** new branded assets go on a design sheet for the owner, like any new asset.

## Camera and editing
The full method is in [CAMERA_DIRECTION.md](CAMERA_DIRECTION.md) (owner, 2026-12-24): scene review, choosing moves, lenses and transitions by purpose, and the camera plan every project needs before animation. The basics:
- **Camera presets:** establishing wide, full-body action, medium, waist-up, medium close-up, facial close-up, over-the-shoulder reveal, prop insert, tracking, slow push-in, quick comedic zoom.
- **Camera discipline:**
  - Keep spatial continuity, screen direction and the 180° rule; important gestures stay visible; faces stay readable on mobile; preserve headroom.
  - Move the camera only with a reason.
  - Hard cuts are preferred. No unmotivated cuts between identical framings (the Stage 6 merge rule).
- **Captions (Stage 6 style):** Inter ExtraBold, white with a black outline, the spoken word highlighted, fixed in the bottom safe area for the whole reel (owner decision 2026-12-16; never moved to the top). Camera and staging keep Joe's face out of the caption zone.
- **Sound:** narration first, sound effects second, music supporting.
  - Sound effects mark story structure only (location changes, reveals, punchlines, payoff), at most one per 1.5 s.
  - No commercial music without rights. Never a second copy of music that is already in the narration (EP001).

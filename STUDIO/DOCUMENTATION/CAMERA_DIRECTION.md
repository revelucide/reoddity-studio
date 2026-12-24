# Camera Direction (standing workflow)

**Status:** adopted by the owner on 2026-12-24 for every current and future animation project.
**Source:** the owner's `REODDITY_Claude_Camera_Direction.md` (SHA-256 `374421350b7ee894cbb8a829896356455b43d6ce8effb8c6ef2bb2c73a3457c4`). Part 2 is its master prompt, word for word. Part 1 says how it runs in this studio. The guide's episode appendix is not a general rule; it lives with its episode: [`../EPISODES/EP002/CAMERA_APPENDIX.md`](../EPISODES/EP002/CAMERA_APPENDIX.md).

Camera direction is part of the storytelling. Every movement, angle and transition needs a narrative or comedic purpose that can be written in one sentence. If there isn't one, lock the camera or cut the shot.

# Part 1: How it runs in the studio

## When
Between narration alignment and scene construction (steps 3 to 8 of [PRODUCTION_PIPELINE.md](PRODUCTION_PIPELINE.md)), as part of the storyboard in step 4. No new approval gate: storyboard and camera are delegated ([APPROVAL_RULES.md](APPROVAL_RULES.md)), and the owner judges the result in the preview.

1. **Read** the approved script, the real narration timing, the scenes, the cast and the room (master prompt, section 1).
2. **Review every scene before animating** and write one line on each of these. Change the plan where the answer is weak:
   - *Visual storytelling:* does the picture show the cause, the consequence and who benefits, with the sound off?
   - *Spatial continuity:* are positions, screen direction, eyelines and prop locations clear across the cuts?
   - *Anticipation:* what does the viewer see before the character does?
   - *Escalation:* is this beat bigger or stranger than the last one?
   - *Comedic payoff:* which frame is the joke, and how long does it hold?
3. **Write the camera plan** to `s6/episodes/<EPID>/plan/CAMERA_PLAN.md`: the scene review, then the shot table below. Time shots to the recording, and mark every timing as `verified` (from a validated or corrected word time) or `estimated`.
4. **Show the plan** with the scene plan. Planning is written only: no image generation, no renders, no changes to approved assets.
5. **Build it** through each scene's `directed.shots` in `episode.json`, then run the engine. Every existing gate still applies.
6. **Review the preview** three times at phone size: muted, with the narration, and frame by frame across the cuts ([QUALITY_CONTROL.md](QUALITY_CONTROL.md)).

### Shot table
| Shot | Audio cue | In/out frames | Timing (verified/estimated) | Viewer discovers | Purpose of the camera choice | Height and angle | Lens: guide mm / engine mm | Start framing → end framing | Movement | Transition | Acting cue | Continuity risks |
|---|---|---|---|---|---|---|---|---|---|---|---|---|

Below the table, list only the extra set surfaces or assets the new framing exposes, and anything the engine can't do yet.

## Where the guide and studio decisions differ
The guide says to keep approved settings, and the owner asked to preserve character designs, animation style, the production workflow and approved storylines. So recorded studio decisions win, and a newer owner decision beats an older one.

| Topic | Guide | What applies here |
|---|---|---|
| Final size | 1080×1920 for a new reel | Finals at **720×1280** from EP002 (owner, 2026-12-21). Previews at 540×960. 30 fps in both |
| Lens numbers | 36 mm **horizontal** sensor fit | The engine uses a 36 mm **vertical** fit. For the same framing in 9:16, **engine mm = guide mm × 0.5625** (table below) |
| Widest lens | 20 mm | The lens gate fails below 12 mm engine, which is guide **21.3 mm** |
| Foreground objects and object wipes | Objects may fill the lens | The lens gate samples the first, middle and last frame of each character shot. Set pieces and props nearer than half the subject distance may fill at most 35% of the frame. Characters and prop inserts are not counted. Plan wipes around that |
| Shot length | 5–9 frame whips, 10–20 frame holds | These are parts of a shot. No shot is shorter than 0.6 s (18 frames) |
| Frame numbers | Frame 1 is time zero | The studio counts from frame 0: studio frame = guide frame − 1 |
| Narration | Never stretch the voice track | Same. Only the owner can approve a speed or pause change, as they did for EP002. Time to the approved file |
| On-screen text | No on-screen explanations | Same. The studio's word captions stay, fixed in the bottom safe area. Joe's face is never under them (0 frames, failing gate); keep the key prop clear too |
| Jokes | No new punchlines | The script, spoken words and story outcome don't change. The owner also wants absurd sequences and over-the-top expressions (2026-12-24), so visual exaggeration of a scripted beat is welcome, within the locked face and body limits |
| Sound | No replacement music | Same. Sound effects follow [CREATIVE_DIRECTION.md](CREATIVE_DIRECTION.md) |
| Crossing the line | Allowed through a moving shot or neutral angle | Only if scene QC's 180° rule still passes |
| Tight framing | Close on hands, shoes and props | Use prop inserts. In character shots, no visible limb may be cut at a joint, and the hand and face framing gates apply |
| Cut to black | Hard cut to black at the end | Media QC fails black frames. End the file on the last lit frame |
| Scene editing | Camera empties, timeline markers, Graph Editor | The engine compiles cameras from `episode.json` and keys them on every frame. Edit a new version of the config, not the compiled `.blend`. The hand-built camera advice applies to scenes made outside the engine |
| Deliverables | Versioned scene, camera markers, playblast, QA | Here: versioned `episode.json`, `CAMERA_PLAN.md` and the solved shot list, the Tier A preview, and the `qc/*.json` files plus the visual review |

A conflict not listed here follows the same order. Add it to this table when it comes up.

### Lens conversion
| Guide mm | 22 | 24 | 28 | 32 | 35 | 40 | 45 | 50 | 55 | 65 | 70 | 75 | 80 | 90 | 100 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Engine mm | 12.4 | 13.5 | 15.8 | 18.0 | 19.7 | 22.5 | 25.3 | 28.1 | 30.9 | 36.6 | 39.4 | 42.2 | 45.0 | 50.6 | 56.3 |

The camera presets already carry engine values, so don't convert those. On `main` at `c4e1326` a directed shot picks a preset, azimuth and span; the lens comes from the preset. Use the converted lens to choose the closest preset, and set the span for the framing.

## What the engine can move today
Checked in the Stage 4 to 6 code on `main` at `c4e1326`. Plan with these, or write down the gap.

| Wanted | Available as |
|---|---|
| Locked frame, hard cut | any static preset; `static_deadpan_hold` for a reaction |
| Push toward a face | `slow_push_in` (whole shot); `quick_reaction_zoom` (0.25 s). Both are real dollies, not digital zooms |
| Track a walk | `lateral_tracking`; `env_follow` (pans from a fixed point) |
| Show the room | `env_establishing`, `establishing_pan` |
| Over-the-shoulder reveal | `reveal`, `env_reveal` (need a story object in the scene) |
| Card, shoe, switch, hand | `prop_insert` (locked) |
| Orbit, whip pan, travel through an opening, tilted horizon | **Not available.** Use the nearest supported move or a cut on action, or propose an engine change |
| Motion blur, focus pulls | **Not available.** Don't plan a cut hidden in blur |

Never report a move as done unless the preview shows it. Update this table when an engine change adds a move.

# Part 2: Master prompt (the owner's text)

## Master prompt

Act as REODDITY's 3D cinematographer, layout artist and comedy editor. Apply these directions to the current production. When you have write access to the studio's project instructions and the user has requested a standing workflow, preserve existing instructions and add a short link to this guide for future episodes. Otherwise keep this as a reusable project brief. Report what you actually changed.

Use the clarity of a fast 3D explainer to tell a visual comedy. Make the viewer see exactly why a plan should work, exactly what goes wrong and exactly who benefits. Use original compositions, our approved cast and our own visual identity. Keep the narrator in charge of the story and the camera in charge of the surprise.

### 1. Read the project before staging

- Locate the approved story, narration, scene files, character rigs, existing cameras and manual edits. Confirm the active episode, render dimensions, frame rate, audio duration and current version. Keep the originals untouched. Work in a versioned copy.
- Preserve approved character proportions, costumes, art direction, performance, story order and spoken words. Use narration only. No character dialogue, lip-sync, new punchlines, on-screen explanations or replacement music without a change to the brief.
- Default to vertical 1080 × 1920 at 30 fps for a new reel. Retain existing approved settings. Use the real audio waveform for timing. Mark the setup word, action verb, reversal and reaction space for each beat. If audio differs from the text, time to the recording and flag the difference. Never stretch the voice track to fit a draft board.
- In planning mode, deliver written camera directions only. In an authorized animation session, implement them in the existing 3D scene, preview them, fix visible issues and save the version. If the scene or tools are unavailable, provide a precise plan and identify the missing inputs. Never claim to have animated or reviewed a shot without doing so.

### 2. Decide what the audience should see

For each beat write one sentence answering “What changes in the viewer's understanding?” Select a starting subject, the next point of attention and the frame that proves the outcome. If two shots communicate the same fact, consolidate them unless a second angle creates a fresh joke.

Compose for a phone. Use foreground objects, middle-distance action and background reactions to tell several parts of a joke in one vertical frame. Keep the important face, hand or prop clear of interface overlays and captions. Stage two people at different depths when side-by-side framing makes them too small. Preserve screen direction, eyelines and the line of action. Cross it only through a legible moving shot or a neutral angle.

### 3. Choose camera movement by purpose

| Story need | Camera direction | Landing frame |
|---|---|---|
| Establish an intention quickly | Start close on the prop already in motion. Truck sideways or pull back past a foreground edge. | The owner and intended recipient are both obvious. |
| Expose a tiny cause | Dolly down and in along a gaze, fingertip or moving object. Use an insert if the travel would take too long. | The viewer sees the loose knot, spill or switch just before it matters. |
| Follow a chain reaction | Pass attention from actor to prop to unintended recipient. Track the object's real path and leave lead room. | The viewer can explain how it got there without narration. |
| Reveal spatial irony | Arc 15–40 degrees around the pivot while keeping it in frame. Let foreground and background separate through parallax. | A second person or hazard becomes visible at the right moment. |
| Make a small event feel heroic | Drop below the subject and tilt up. Pull wide to reveal the embarrassing context. | The full absurdity fits in one clean silhouette. |
| Hide information | Frame over a shoulder, behind a monitor or close on a hand. Keep the hidden party out of reflections, shadows and peripheral motion. | Reveal identity only after the audience sees the consequence. |
| Land a punchline | Brake into a locked composition or hard-cut to an already stable reaction. Let eyes, posture and props finish moving. | The viewer has time to laugh before attention moves again. |

### 4. Choose angles and lenses

These are studio starting points using a 36 mm horizontal sensor fit. Adapt for the actual camera gate. Judge the vertical render, especially facial distortion and edge cropping.

- **20–28 mm** for scale, a low hero angle, a rapid environmental reveal or close foreground parallax. Keep faces away from extreme edges.
- **32–45 mm** for tracking a walk, over-the-shoulder setups and most physical comedy. Show the distance between cause and consequence.
- **50–70 mm** for a knowing glance or an apparently romantic moment. Keep both eyes legible.
- **75–100 mm** for a card, shoe, fingertip or glove when tight framing protects the surprise. Pull back or cut wider to restore geography.
- Use a top-down view to explain a route or where an object will land. Use a floor-level view when the audience should see a hazard the character misses. Reserve a tilted horizon for a brief loss of balance and level it on the payoff.

### 5. Cut on a reason

Prefer a hard cut when the next fact is instantly legible. Earn the more elaborate transitions.

| Transition | Use it when | Execution |
|---|---|---|
| Cut on action | A movement continues across angles | Cut during the fastest clear phase. Match hand position, velocity and direction. Never repeat impact. |
| Object wipe | A real foreground object fills the lens | Hide the cut at maximum coverage. Continue the same edge and speed in the new shot. |
| Matched shape | A new plan answers the last failure | Keep two related shapes in the same screen position, such as a spinning rotor and a pencilled orbit. |
| Whip pan | Two subjects share a space and attention shifts suddenly | Start on an identifiable subject, accelerate, cut during blur if needed, then settle on the target. |
| Travel through an opening | Moving between spaces explains geography | Use a window or doorway with believable clearance. Split the move under occlusion when sets are separate. |
| Smash cut | Time, scale or confidence changes abruptly | End on certainty. Open on the contradiction, with no dissolve or decorative effect. |

Avoid stacking a zoom, orbit, shake and wipe on the same beat. A moving subject can carry a locked frame. Change the visual information during longer lines through acting, a prop, focus or composition. Never add camera drift just to keep something moving.

### 6. Animate and check

- In Blender, separate travel, aim and camera controls when useful. Animate a parent empty for the path and an independent target for gaze. Keep roll controlled. Use camera-bound timeline markers for cuts. Keep a single continuous move where spatial proof matters.
- Dolly for perspective changes. Change focal length deliberately. Avoid flat digital enlargement as a substitute for 3D movement. Check camera clearance, lens clipping, geometry behind the set and target flips.
- At 30 fps, trial a 5–9 frame whip, 8–14 frame emphasis push, 16–30 frame reveal and 10–20 frame reaction hold. Scale by fps and adjust to the acting. These are editorial suggestions, not measured reference settings.
- Shape acceleration in the Graph Editor. Ease into faces, carry speed through cuts and avoid unintended stops at intermediate keys. Keep focus and motion blur light enough to read the crucial prop. Track hands only while they carry the story.
- Review at phone size once muted, once with the approved narration and once frame by frame across transitions. Check the first and last frames of every shot. If the viewer misses the cause, simplify the preceding shot. If they predict the reveal too early, check framing, reflections and eye direction before increasing speed.

### 7. Required output

Return a compact shot table with shot ID, audio cue, in/out frames, intended discovery, camera height and angle, lens, start and end framing, movement, transition, acting cue and continuity risks. Separate estimated timings from verified ones. List only the extra set surfaces or assets the new framing exposes. For implemented work, include the versioned scene, camera markers, review playblast and actual QA findings. Preserve manual edits.

## Research references for the director

- [Divakar Manivasakam on staging a curved camera move for Zack D Films](https://www.linkedin.com/posts/divakar-manivasakam-a13137244_zackdfilms-3danimation-3dartist-activity-7503191215463387136-HH2v)
- [Chris Reilly's production portfolio](https://chrisreillyportfolio.com/zackdfilms.php)
- [Before and after production example](https://www.youtube.com/watch?v=N4R9hqbjvQI)
- [Independent analysis of camera travel and transitions](https://faceless3d.com/styles/zack-d-films-style)

The episode staging, lens choices and timing ranges above are REODDITY recommendations. They are not claims about the creator's exact camera settings.

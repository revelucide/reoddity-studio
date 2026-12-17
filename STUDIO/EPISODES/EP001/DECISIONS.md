# EP001 — delegated decisions log (D-059)

The owner approved Gate 1 on 2026-12-16 (22:31 SGT) and delegated everything through preview v3 under D-059 (PR #20). Each entry
records what Claude decided, why, and the evidence, so the owner can see and reverse it. Held for the owner, and not decided here:
graphics cards (Q6), Home Kit shots (PR #10), and the owner-reserved list (new characters/rooms/visual style, changes to Joe or Warm
Studio, QC thresholds/policy, the approved-change label, spending money).

| # | Decision | Why | Evidence |
|---|---|---|---|
| D1 | Built **C1 directed shot list** and merged it | The storyboard needs exact shots, gestures and punchline faces; the auto planner can't guarantee them | PR #21 (unit tests, EP_BENCH plans byte-identical, directed fixture through TECHNICAL_QC) |
| D2 | Built **C7 caption-safe tilt**, opt-in, report only; merged | Captions are fixed at the bottom (PR #19); tight shots put the face in the caption box | PR #22: fixture caption overlap 521 -> 122 frames; no QC threshold changed; overlap stays a reported number |
| D3 | C7 may change focal length (x0.85-1.30, refine's range) when tilt alone would add an elbow/shoulder cut | Pure tilt added elbow cuts on close-ups (owner rule: no limb cut at a joint) | PR #22 diagnostics: tilt -0.20 on an MCU added 43 elbow frames; with x1.025 none |
| D4 | Built the 4 props (calendar, poster, clock, globe) in the Warm Studio palette, `approved-delegated` in `library/` | Gate 2 batch G2-B; fits the approved style (Stage 5 palette, approved painter, LIB_ materials, no lights) | PR #23; `library/props/library_props.json` (sha256 per file) |
| D5 | Built the 3 expressions LIB_DELIGHTED, LIB_CONTENT_SMILE, LIB_DREAD, `approved-delegated` | Gate 2 batch G2-A; within the locked facial limits | PR #23: limits check, 0 flipped/collapsed Face triangles at peak, nearest approved peak 0.39-0.65 mm RMS (closest approved pair 0.16 mm) |
| D6 | LIB_DREAD raised above the Gate 1 draft (inner brows 0.85, frown 0.65, lip press 0.55, lids 0.40, gaze -8 deg) | The draft weights read flat next to the approved set (their peaks reach ~0.95) | `library/expressions/library_expressions.json` |
| D7 | Built **C3 prop placement** (library props per scene, env copy + compiled scene copy only) and merged | The new props must sit in the approved office without editing the locked environment | PR #23 (21 placement tests, fixture compile with all 4 props, look signature unchanged) |
| D8 | Prop positions: calendar E wall y=0.7 (centre 1.50 m); poster W wall y=1.0 (1.62 m); clock N wall x=-1.0 (2.05 m); globe on the desk at (0.5, 0.72) | Clear of the window, door, bookshelf, plant and existing poster; globe off the monitor/laptop | `v3/make_episode.py` PLACED; placement validator |
| D9 | Insert cameras: globe from (0.05, 0.25, 1.2); clock from (-0.6, 1.0, 1.75); poster from (-1.6, 0.7, 1.6); calendar from (1.8, 0.3, 1.6) | Inside the room, clear of Joe's marks and the desk volume, frontal to each prop | `v3/make_episode.py` PROPS_ON |
| D10 | **Screen staging: front reaction.** Joe stays at desk_front; no chair-side staging, no shot from behind the monitor | The monitor faces the chair (+y) and the chair blocks stand_front (blockout §7.1); a screen POV needs the notification graphic (Q6, held) | PLAN §7.1; S27/S28 use their fallbacks (desk insert; frontal MCU) |
| D11 | Keep the 6 validated preview-v2 scenes and cuts (frames 0/763/1055/1320/1864/2287) instead of re-staging 7 scenes | They pass every take/pose/occlusion check already; the directed shots realise the storyboard inside them | preview v2 QC (all PASS) |
| D12 | Held items use their group-A fallbacks: S02 desk insert, S27 desk insert, S29 merged, S32 medium_full DISBELIEF, S42 reaction zoom, S43 NW_high establishing (graphics, Q6); S21 dumbbell rack, S22 medium_full (Home Kit, PR #10); S11 day light (night lighting not built) | Owner holds Q6 and PR #10 | `v3/make_episode.py` A{} |
| D13 | Gestures dropped where two would overlap in one continuous take, or where a 2.6-3.4 s clip can't finish before the scene cut (S13, S19, S42 SURPRISE_SMALL; S50 COMEDY_HOLD); the punchline face still peaks on the anchor word | Stage 2 clips share arm channels; a clip may not run past the scene end | `v3/generator_log.txt` |
| D14 | Fixed the directed face layer so an anchored expression right after a scene start absorbs the lead-in (SC4 "Monday.") | The neutral start had no room, so SC4 was rejected | PR #24 |
| D16 | Fixed the Stage 6 scene-plan schema so approved LIB_* expression ids validate (the frozen 4.1 pattern only allows EXP_nn and RELIEF); desktop run 1 stopped at SCENE_ASSEMBLY on this | Runtime widening like the existing prop_insert one; frozen file untouched | PR #25 |
| D17 | Directed establishing wides without an include now frame Joe's path (start, via, stops); desktop run 2 stopped at SC4 compile on a zero-spread 0.6 s wide | Frozen Stage 5 lens maths divides by zero when Joe stands still; fixing it in C1 keeps s5 untouched | PR #26 |
| D18 | Desktop run 3 failed scene QC in all 6 scenes; reproduced byte-exactly in the cloud (owner's duration exception allowed in memory only, no approvals/ file written) and fixed there before re-running on the GPU | Iterating in the cloud is faster than GPU round trips | `v3/cloud_run.py` |
| D19 | Engine: frame-exact shot times, neighbouring forced blinks >= 0.45 s apart, desk-top insert line of sight ignores its host | Root causes of the short shots, 0.6 s blinks and the globe insert | PR #27 |
| D20 | LIB_PANIC_SINGLE_BLINK replaces EXP_09_PANIC at S13 and S44 (same face, one blink) | The approved double blink 0.3 s apart fuses into a 0.6 s blink under face QC | PR #27 |
| D21 | SC1/SC5 (Joe faces the desk): wide presets at az 50, SC5 close-ups at az 35 | Frontal cameras sat in or over the desk/monitor (occlusion, inside-desk) | `v3/generator_log.txt` |
| D22 | S07 globe insert from (-0.45, -0.05, 1.25); S21 rack insert from (1.9, 2.3, 1.3); S23 slow_push_in -> medium_full; S44 quick_reaction_zoom -> medium_close_up; S32 medium_full -> waist_up | Occlusion within 1 m; held face cut / head out of frame while Joe walks; DISBELIEF unreadable | cloud QC: all 6 scenes PASS |
| D23 | Preview v3 run 4 (f457af42…) rejected by preview media QC (blank frames 702-706 in S12); fixed library prop placement in the engine (PRs #28, #29) instead of reframing | Appended wall props kept no mounting height (z=0, behind the wall paint), so the clock, poster and calendar inserts showed blank wall | PR #28/#29 test 4/9 FAIL before, ALL PASS after; ray cast hits each prop from its insert camera; cloud scene QC + TECHNICAL_QC PASS on main 9f5a955 |
| D15 | `captions.safe_tilt` on for EP001 | Uses D2 for this episode | `v3/episode_v3.json` |

Preview v3 itself (path, sha256, QC numbers) is recorded below once rendered.

## Preview v3 (run 5, main 9f5a955)
- File: `C:\Claude work\EP001_review\preview_v3\MC01_STAGE6_EP001_Preview.mp4`, sha256 `1735de9e9a441930e7a7854ff206cfc619549f7d28570e89ffe1c7189df1c14b`; contact sheet sha256 `49d3a833c8d414b4c6fd0513d8ce165566f615ee598e18f26e210d729231d765`.
- 2,806 frames, 93.533 s, 540x960, 30 fps, h264 + AAC stereo 48 kHz. PREVIEW_RENDER 52.6 min (GTX 1660 Super).
- preview_qc PASS: media (no black frames, no flicker, max non-cut step 5.68); captions (55 groups, 182/182 word-timed, bottom fixed; report-only face overlap groups 14,16,17,28,34,44,45,54 = 260 frames); audio (-14.0 LUFS, -4.5 dBTP, correlation 1.0).
- Status: awaiting the owner's preview review. Superseded run 4 output f457af42… (failed media QC).

## Owner decisions after preview v3 review (Regi, 2026-12-17 01:52 UTC)
| ID | Decision | Owner / delegated | Evidence |
|---|---|---|---|
| O1 | Captions must never cover Joe's face. Face band (brows to chin) above the bottom caption box in every captioned shot; full headroom and no limb cut at a joint kept. Face-under-caption overlap becomes a failing gate at 0 frames (prop inserts excluded), replacing the report-only number. Fix framing, not captions. | Owner (QC policy) | Owner message; preview v3 1735de9e had 8 groups / 260 frames |
| O2 | Q6 graphics style approved: boss messages on Joe's monitor screen (email/notification on the screen plane, filmed by the camera, Warm Studio palette, caption font). Build C2. Beats S27, S29, S32, S42, S43; any screen POV / over-the-shoulder staging that passes occlusion. S02 clock card: Claude's call. | Owner (style) | Owner message |
| O3 | Home Kit promotion (PR #10) authorized; Claude prepares release asset + approval evidence, owner adds approved-change. After merge: H1 living room for "his hobbies", H2 bedroom (Joe beside the bed) for "a decent night's sleep". | Owner | Owner message; PR #10 comment 2026-12-17 |
| D24 | PR #10: merged main into the branch, switched the four home records to approved-locked citing O3, added ENV_HOME_KIT_v1.0 APPROVAL_LOG.md; release digest and VERIFY PASS checked | Delegated (D-059) | PR #10 head 4ca61b7 |
| D25 | C7 widened and on by default (PR #30, merged): lens x0.40..x1.30, tilt up to 1.5, crown (head + 0.18 m) kept in frame | O1: preview v3 overlap all in shots outside the old C7 range | EP001 cloud: 260 -> 30 frames before config changes |
| D26 | Caption face gate at 0 frames (PR #31): caption PASS needs 0 overlap; CAMERA_VALIDATION pre-checks before render | O1 (owner QC decision); owner merges | tests: overlap 169 frames fails, clear passes |
| D27 | S13, S26, S31 (snap zoom / tight deadpan hold under captions) -> medium_close_up | Remaining 30 overlap frames (S31) and a 28 mm wide C7 solution (S13); calmer framing keeps the face clear | EP001 cloud precheck: 0 frames |
| D28 | C2 screen layer + 5 screens (PR #32): announcement (S27), "Great news, everyone!" (S29), "16-HOUR SHIFTS" (S32), "New notification" (S42), "MANDATORY TEAM-BUILDING MEETING" (S43); text from the script only; Warm Studio palette, Inter; status approved-delegated | O2 | tests/stage6_screen pass; cloud: all 5 inserts kept |
| D29 | Screen staging: prop_insert on 'screen' from [1.9, 2.3, 1.55] (NE of desk, 1.86 m, framing 0.9 m, lens ~71 mm after the set nudge) | The monitor face points at the chair (north); from due north Joe shows behind the monitor; NE keeps him out of frame with no blocker within 1 m | cloud occlusion PASS, software view check |
| D30 | S32 screen insert ends 1 frame before the S33 "salary" anchor | Otherwise the insert is dropped (anchored EXP_06_ANNOYED peak inside it) | cloud: insert kept |
| D31 | S02 clock card stays on its desk-insert stand-in | Owner left it to Claude; a clock card on a monitor reads oddly at "forty eight hours" | - |

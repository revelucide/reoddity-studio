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
| D32 | Gym scene split for H1/H2: SC3 gym ("He finally has time / for the gym,"), SC4 home_living ("his / hobbies, and"), SC5 home_bedroom ("a decent / night's sleep."), SC6 gym ("For once, / life is actually *good.*"); old SC4-SC6 become SC7-SC9 | O3 | cloud STORY_PLANNING: windows 0/763/1055/1134/1172/1217/1320/1864/2287/2806 |
| D33 | script.txt line breaks changed inside those four scenes and corrections.json phrase numbers re-indexed to match; every word and every timing unchanged (182 words) | Frozen Stage 5 blocking needs 2+ phrases per scene; a scene needs 30+ frames, so "and" stays with "hobbies," (living room 38 frames) | source corrections b4018d61; new script 38f3cacf, corrections bb6e7daf |
| D34 | H1 living room: Joe at [0.9, -0.6], medium_full az 20, content smile. H2 bedroom: Joe at [-1.2, 0.85] beside the bed's left side (0.35 m clear), medium_full az -25 so the bed, pillows and lamp sit behind him. SC6 gym restarts at sign_mark where SC3 ended | Right side of the bed was too tight to the sneakers/backpack for a legal walk path | cloud: all 9 scenes PASS, caption face precheck 0 frames, TECHNICAL_QC PASS |
| D35 | Preview v4 rendered on the desktop GPU (main 1a7cb28, episode.json 51c89e31): sha256 7d0152d0550a54cffeb87cb89873570c1652180f31111a6f8b6bbb91b86b19b5, 2806 frames, 93.533 s, 73.4 min render. All preview QC PASS: caption face overlap 0, 182/182 word-timed, -14.0 LUFS / -4.5 dBTP, no black frames or flicker; 9/9 scenes PASS; all 5 screen inserts kept | Next stop per owner (O1-O3) | desktop C:\Claude work\EP001_review\preview_v4\ (contact sheet eecec5f0); awaiting owner review |

## Owner review of preview v4 (Regi, 2026-12-17 06:01 UTC)
| ID | Decision | Owner / delegated | Evidence |
|---|---|---|---|
| O4 | Replace the three fisheye wides (26.0 s SC2_S00, 44.3 s SC7_S00, 63.0 s SC8_S00): no lens wider than the 0.7 s / 84.0 s model wides, no wall/door/ceiling edge filling the foreground, Joe readable full body. Add a camera check that fails any shot wider than that lens floor or with a large foreground blocker; keep wides out of C7's lens range | Owner (QC decision) | Owner message |
| O5 | New character: the boss. Same realistic style and render look as Joe, office-worker look, clearly a different person; no lip-sync, Joe's facial limits. Design sheet (front, 3/4, side in Warm Studio office light, next to Joe, smug grin + fake-cheerful) approved by the owner before any use. After approval: library, Claude places him (e.g. S27, S29, S32, S43-S45, S48-S50) | Owner approves design | Owner message |
| O6 | Joe office outfit: polo + office trousers + matching shoes as a separate outfit asset; Joe's approved face, body, rig and current outfit untouched; no clipping in approved motions, no collar artifact. Design sheet approved by the owner first. Polo in office scenes, tee/shorts at gym and home | Owner approves design | Owner message |
| O7 | Briefcase prop, in style, in the library; one-hand carry in office walk-ins/standing shots (e.g. "Until Monday."), closed grip, swings with the walk; carry-only C5 if needed, else set it down beside the desk and log it | Delegated | Owner message |
| O8 | Comedy pass, voice only (no SFX): punchlines land visually (time-lapse that barely moves, big gym moment, "SAME SALARY" screen + deadpan hold, quicker cuts into anchors + held beat, stronger reactions, packed calendar reveal). Every new prop/screen/clip QC'd, in the library, shown in the preview; screen text from the script only; caption face gate stays 0 | Delegated | Owner message |
| D36 | Cause of the fisheye wides: the frozen Stage 5 camera step (s5/stage5_camera_integration.py, unchanged) dollies a whole shot in and scales its focal length when the camera starts outside the set or blocked; the v4 establishing shots ended at 2.7 / 2.4 / 3.3 mm. Not C7 (D25) | O4 | cloud compile reports, v4 config |
| D37 | Lens gate (PR #33, owner merges as a QC change): fail below 12 mm (36 mm-equivalent; the 84.0 s model wide is 12 mm) or with > 35 % of the frame non-floor set geometry nearer than half the camera-to-Joe distance (the accepted 84.0 s wide measures 0.29, the 0.7 s wide 0.09); C7 never widens below 12 mm; kept prop inserts skipped | O4 | tests/stage6_lens_gate 10/10, caption_safe pass |
| D38 | EP001 wides: S14 (SC2) and S25 (SC7) -> full_body_wide az 0 (Joe framed in the doorway; az 22 put the door jamb and west wall at 0.48 foreground), S36 (SC8) -> full_body_wide. All three now 35 mm | O4 | cloud v5 config f1f3405a: CAMERA_VALIDATION + TECHNICAL_QC PASS on all 9 scenes with the lens gate, caption face precheck 0 frames; software views checked |
| D39 | Briefcase (O7): built ep_briefcase in the library (PR #34, merged) and stood it on the floor beside the desk instead of carrying it: Joe's rig has no finger bones, so the hand can't close on the handle and the contact check can't pass | O7 fallback | tests/stage6_library ALL PASS; floor mount 5 cm clear of walls, no footprint overlap |
| D40 | Time-lapse wall clock (O8 "forty eight hours"): new library prop ep_wall_clock_tl (second hand 0.6 turns/s, minute hand slow) replaces ep_wall_clock in SC1; S02 and S12 are inserts on it, framed from [-0.6, 1.0, 1.75] | O8 | PR #35 (merged); hands verified rotating |
| D41 | "SAME SALARY" screen (O8): new C2 screen ep_scr_same_salary (script words only, plus "of course." as the sub line from the script) on an insert S33b (frames 1746-1790); S33 and S34 are deadpan holds to camera (az 0, EXP_02_DEADPAN), S35 folded into S34 | O8 | PR #35 (merged); stage6_screen ALL PASS |
| D42 | Stronger reactions on the punch words (O8): S20 gym full_body_wide with LIB_DELIGHTED, S24 medium close-up LIB_DELIGHTED, S31 SURPRISE_SMALL + EXP_08_SHOCKED, S44 COMEDY_DOUBLE_TAKE. SURPRISE_RECOIL was tried on S31/S44 but Stage 2 rejects its weight shift on a walking base | O8 | cloud SCENE_ASSEMBLY |
| D43 | Briefcase placed in SC7-SC9 at [1.9, 1.5, 0] rot 90 (beside the desk, clear of Joe's marks) | O7 | cloud v5 config 7fc5cbe9: all 9 scenes QC PASS with the lens gate, caption face precheck 0 frames, TECHNICAL_QC PASS |

## Owner approval of the character design sheet (Regi, 2026-12-17 09:00 UTC, thread message "i approve this")
| ID | Decision | Evidence |
|---|---|---|
| O9 | Design sheet v9 APPROVED: the boss CH02 (light-blue shirt, red tie, grey hair, moustache, glasses, broader face) and Joe's office outfit (white long-sleeve dress shirt with closed snug collar, tucked, black trousers, black belt, black shoes). Earlier asks on the way: v7 rejected (polo replaced by Regi's white dress-shirt reference; boss face too close to Joe's), v8 collar too loose | branch feat/char-boss-polo 97e4c37; sheet sha256 bcf91424af0e23297ec9c6229dbf937fa9d677a63f834389ecda2d07246af43e (cloud Cycles render, attached in the thread); build outputs MC01_outfit_office.blend d3ba4b0c..., CH02_boss.blend cac53019... |

## Preview v5 build after O9
| ID | Decision | Under | Evidence |
|---|---|---|---|
| D44 | The O9 outfit and boss go into the library (library/characters, status approved, approved_by = O9) and the engine gains scene fields `wardrobe` and `cast` (branch feat/cast-wardrobe, PR to main; owner merges, it adds a QC check). All office scenes SC1/SC2/SC7/SC8/SC9 wear MC01_outfit_office; Joe's own tee, shorts and shoes are hidden, Joe himself is unchanged | O9 | cloud v5 run: scene QC PASS on all 9 scenes |
| D45 | New cast/wardrobe QC (fails the scene): visible skin through cloth <= 1 % of covered skin vertices in every 10th frame, zero see-through gaps between shirt and trousers, extra characters >= 0.70 m from Joe's hips. Skin folded inside a bend with cloth and body closed over it (back of the knee) is not counted because it cannot be seen | O9 ("must not clip") | worst frames: SC1 0.44 %, SC2 0.61 %, SC7/SC8/SC9 0.33 %; gaps 0; boss clearance 1.64 m |
| D46 | Fit pass on the approved outfit (no intended visual change): shirt tail tucked 9 cm inside the trousers so no gap opens when the arms rise; trousers 3-9 mm roomier at the knee front and 4 mm at the hem front. A torso-weight pass was tried and removed (it made the shirt back flare when the arms rose) | O9 | outfit blend sha256 41e95a11...f070; Cycles checks of SC2 frame 70 before/after |
| D47 | Boss in SC7 ("fake-cheerful") and SC9 ("smug grin") at mark [2.1, -1.7] heading -70 (clear of the bookshelf); head-and-shoulders inserts S27 (SC7) and S48 (SC9) from [0.75, -2.05, 1.6], framing 0.62 m on the head centre (1.56 m). S27 replaces the announcement screen there | O5 | inserts kept (valid camera); caption face precheck 0 frames; config episode_v5.json b7456f01 |

## Owner decision: channel watermark (Regi, 2026-12-17 10:14 UTC, thread message; studio-wide)
| ID | Decision | Evidence |
|---|---|---|
| O10 | Every reel from EP001 on carries REODDITY (plain white bold uppercase, caption font, nothing else) printed in-world as a texture/decal on darker or saturated surfaces, small and quiet; never an overlay, on a face/skin, under the caption box or on boss-message screen text; one branded surface in most scenes, varied object; branded items are QC'd library assets with sha256; Joe's approved assets, Warm Studio and locked rooms unchanged (C3 placement); rule in CLAUDE.md + episode workflow; report-only brand-visibility line in preview QC; branded items shown on a design sheet for owner approval. (Regi asked for "O9"; O9 was already the sheet-v9 approval, so this is O10.) | Owner message; docs PR #37 |
| O10a | The white mark is NOT put on the pale office shirts (Joe's white shirt, the boss's light-blue shirt); clothing marks go on the gym tee variant, office scenes get marks on dark props | Decision card 2026-12-17 10:15 UTC, option "Skip the pale shirts" |

## Owner approvals, 2026-12-17 13:21 UTC (Regi, "approve" + decision card "Both")
| ID | Decision | Evidence |
|---|---|---|
| O11 | Preview v5 APPROVED (sha256 ee183400059435d3f75da080007fe42a501fd2ba2c4e97c86b6987f265f50fe4) and brand design sheet v1 APPROVED (sha256 f9b1992719ab85bbf396c494a37ec2ae46a7e8046e38feec32958b7f1881594e: charcoal gym tee, briefcase, mug, notebook, kettlebell, cushion). Because O10 applies from EP001 on, the next step is preview v6 (v5 + the branded items), not a final of v5; the owner's preview approval file will name v6's sha | Thread message "approve"; decision card option "Both" |

## Owner decision: watermark quantity (Regi, 2026-12-17 13:31 UTC, thread message)
| ID | Decision | Evidence |
|---|---|---|
| O10b | A reel needs only 1 to 3 branded items in total, not one per scene (narrows O10's "one branded surface in most scenes") | Owner message "you dont need to place a branded item every scene just 1 two or 3 for video would suffice" |

## Preview v6 (delegated, D-059)
| ID | Decision | Basis | Evidence |
|---|---|---|---|
| D48 | Preview v6 = v5 config + 2 approved branded items: gym tee MC01_tee_gym_brand in both gym scenes (SC3, SC6) and ep_cushion_brand on the living-room sofa at [0.3, 1.72, 0.44] (SC4, right of Joe in S21). Office mug dropped: at the desk it was hidden by the globe in S07 or sat under the captions; at x 0.0 the cushion was behind Joe's arms | O10, O10a, O10b, O11 | Cloud QC: 9/9 scenes PASS, TECHNICAL_QC PASS, caption face precheck 0 frames; brand line SC3 1/1, SC4 1/1, SC6 2/2 shots, under captions never, on a face never; cushion mark unoccluded on all 38 frames of S21; tee clip = baseline (SC3 0.0976, SC6 0.0893), see-through 0; config v6/episode_v6.json 1576804170ee1bdd1cbc5a161eecb592f6d87aa9099317c946a3785ed4629cf2 |

## Owner report + approval: office belt (Regi, 2026-12-17)
| ID | Decision | Evidence |
|---|---|---|
| O12 | Owner reported (14:10 UTC, screenshot) the belt breaking up while Joe walks. Fix: belt, trousers top and tucked shirt share one smooth, mostly-pelvis waist binding (belt stretch 113% -> 11% max in EP001 office walks). Owner approved the fixed outfit with "ok" (15:17 UTC) after the before/after frames and the decision card; the gym close-up tee mark (43.5 s) is kept as rendered. MC01_outfit_office sha256 41e95a11...f070 -> bf6a0dc265f0c62ceb8cb4e94a6c5612f7ca56f7c2a69f52a4854926c9fe56b8. Preview v6 (0722b8d4...5a5f) superseded: the next preview carries the fix | Thread messages; PR #36 19c57a5 + c067e45; review/v6_checks/belt_fix_before_after.png |

## Owner review of preview v6b (Regi, 2026-12-17 16:28 UTC; v6b 725f91d8 not approved)
| ID | Decision | Evidence |
|---|---|---|
| O13 | Three changes: (1) a night filter on "Nights would feel endless" (0:20); (2) Joe actually uses the bed at "a decent night's sleep" (0:39); (3) in the hobbies beat Joe does something instead of standing still. Decision card 16:32 UTC: "Video games on the sofa" (two-palm controller hold = owner-requested exception to "no unsupported hand-prop contact") | Owner thread messages + card |
| O14 | Owner (16:35 UTC, "im going to bed, verify the approvals yourself go with your recommendations") delegated the v7 design approvals: pose library JOE_SIT_SOFA_GAMING + JOE_LIE_BED, props ep_game_controller + ep_duvet_single, expression LIB_ASLEEP, the night look. Not covered: approvals/ files, the preview approval, the final release, QC policy merges | Owner thread message |

## Preview v7 (delegated under O14)
| ID | Decision | Basis | Evidence |
|---|---|---|---|
| D49 | Preview v7 = v6 config + SC1 looks night 19.6667-21.8 s (= shot S11 exactly), SC4 hold_pose JOE_SIT_SOFA_GAMING (controller under both palms, head to the TV), SC5 hold_pose JOE_LIE_BED + ep_duvet_single on the bed at [-0.36, 0.15, 0.57] + LIB_ASLEEP (lids 0.8 cap + squint 1.0, no blinks; truly shut eyes would need blink keys held past the 0.35 s blink limit, left for the owner). Pose sheet v1 approved under O14 | O13, O14 | Cloud QC 9/9 PASS, TECHNICAL_QC PASS, caption face 0 frames; duvet poke test 0 vertices; pose sheet review/pose_sheet_v1/pose_sheet_v1.png fd8828e1...c700; engine PRs #39 (night look) and #40 (poses; includes a QC change for the owner: raised-arms check uses his body axis in a held pose); render branch preview/EP001-v7; config v7/episode_v7.json 785bc68b442dfd105a58c736e60de8607e5e170fdeb7485b57c55ee2206259ef. Brand: cushion out of the new S21 framing, so 1 branded item (gym tee, SC3/SC6), within O10b |
| D50 | Preview v7b = v7 + livelier sofa shot S21: JOE_SIT_SOFA_GAMING leans in 14 deg over the first second with livelier thumb play (bob 0.018 m), expression LIB_CONTENT_SMILE -> LIB_DELIGHTED (grin). No TV glow (would add a light to the locked look). Bed eyes unchanged (closed eyes need the owner's blink-limit exception) | O13, O14, D-059 staging | v7 preview 1af927ff... reviewed: sofa read as static; cloud QC 9/9 PASS; config v7/episode_v7b.json c579938a431c0ac45641d1d156b4a0289cc8e83f6a8df76eb7730c444f0b7bcd; render branch preview/EP001-v7 3050bc4 |

## Owner review of preview v7b (Regi, 2026-12-18 01:28 UTC; preview sha256 3121de1684ed4f59288507f8870df02225b45fb4153524aae97b060e9bd4590f, not approved)
| ID | Decision | Evidence |
|---|---|---|
| O15 | Boss CH02 face rework (owner-approved): clear jaw and chin (no jaw merging into the neck), natural neck, skin tone in the same realistic range as Joe's under the office light (was far more orange), moustache sitting in the skin and shading (looked pasted on; 46.6 s, 88.6 s); match the approved sheet v9 proportions. Before/after still pair to the owner before rendering | Owner message |
| O16 | Joe office shirt material/fit fix (owner-approved, design unchanged): bring the white down so folds and shading show, add cloth wrinkle detail, slim sleeve and shoulder volume onto Joe's arms (29.9 s, 63.0 s, 80.0 s); clip and gap checks keep passing. Before/after still pair to the owner | Owner message |
| O17 | QC exception (owner decision): when a character is asleep the eyes may stay fully closed for the whole shot; exception to the 0.35 s blink limit for sleeping shots only. Use in SC5, and reframe the bed shot closer and from the side so Joe's face, not the duvet, fills the frame | Owner message |
| O18 | Everything else stays as is. Next preview gets full QC, its hash is recorded, and the run stops for the owner's review | Owner message |

## Preview v8 (O15-O18)
| ID | Decision | Basis | Evidence |
|---|---|---|---|
| D51 | Preview v8 = v7b + reworked boss CH02 (O15) and office shirt (O16) from PR #41, + sleep exception in SC5 S22 (LIB_ASLEEP 1.1.0 asleep: eyes closed the whole shot, only on hold_pose kind lie; stage6_sleep.py in PR #40) with a medium close-up from the side (JOE_LIE_BED camera_heading 80, el 45). Nothing else changed | O15, O16, O17, O18 | Cloud QC 9/9 PASS, TECHNICAL_QC PASS, worst clip 0.57%; CH02 d94a7b88...7997, outfit 4faf4f40...db1b; config v8/episode_v8.json 322dbeab64300df661d6f9d52b2b04cb685cc8b945155bf80a4218c6a43f7049; render branch preview/EP001-v8 f75a836; before/after stills review/v8_checks/ shown to the owner before rendering |

## Owner approval of the v8 before/after stills (Regi, 2026-12-18 02:13 UTC, thread message "i approve")
| ID | Decision | Basis |
|---|---|---|
| O19 | Before/after stills approved (review/v8_checks/: boss 46.6 s and 88.6 s, shirt 29.9/63.0/80.0 s, bed 39.8 s): reworked boss CH02 d94a7b88...7997 and office outfit 4faf4f40...db1b (PR #41) go into preview v8 (D51). Preview v8 itself still needs the owner's review | Owner message |

## Preview v8 rendered (desktop, 2026-12-18)
- Preview v8 sha256 75c633781b8fc08c02a9b7063e95fc5f3040640369f1917e4d2ab93fd801c4ae, 2806 frames, 93.5 s; built from preview/EP001-v8 f75a8368 with v8/episode_v8.json 322dbeab...7049; VERIFY PASS. QC all PASS: scenes 9/9, technical, captions 0 face frames, audio -14.0 LUFS / -4.5 dBTP, media (38 GPU-glitched SC1 frames re-rendered, originals kept aside). SC5 sleep_closed 1.5 s, no blink failure. Not approved: waiting for the owner's review.

## Owner tasks after preview v8 (Regi, 2026-12-18 13:25 UTC, thread message; preview v8 75c63378... not approved)
| ID | Decision | Basis |
|---|---|---|
| O20 | Task 1 (first): SC5 bed close-up (~39.8 s) eyes. Left eye doesn't fully close (lid stops short, eye white shows, lid swollen/pinched at outer corner); right lid bulges. Fix in LIB_ASLEEP: both upper lids meet the lower lids along the whole lash line, no eye white or iris, same closure both sides, natural lid shape (no bunching, swelling, brow pushing into the lid). Use the O17 sleep exception; no squint faking. Find and log the cause. New QC check for this sleeping shot: no eye white/iris pixels in either eye region on any frame, zero flipped or collapsed lid triangles. Joe's approved face mesh untouched: fix in expression, shape-key weights or eye placement for this pose only. Before/after close-up still of both eyes at the shot camera | Owner message |
| O21 | Task 2: Joe dance clip JOE_DANCE_REF_01, 1:1 from the owner's reference video (5.27 s, 576x1024, 29.97 fps, 158 frames; internal reference only, never in the reel). Same moves and timing (within 1 source frame where achievable), no substitute/stock/Mixamo moves; Joe mesh/rig/materials/face unchanged, new motion asset only; no finger bones (D39): wrist/hand orientation only, list lost frames; retarget by joint angles; no lip-sync; foot locking, no slide/float/penetration. Pose tools measured on this clip; record code and weight licences (monetized channel: stop and ask if only a non-commercial tool works); else frame-by-frame keyframing checked against the reference. QA: side-by-side MP4, skeleton overlay where practical, measured joint-angle error, accent timing offset, foot-contact/slide; save clip (sha256, status pending owner review), scripts on a feature branch, raw data + FBX/GLB. Stop for owner review (side-by-side, Joe-only Warm Studio render, QA report). After approval (delegated): fit into SC4 hobbies beat (37.07-38.80 s) without moving word timing, caption face gate 0, all QC; then the next preview with the O20 eye fix and the dance, record hash, stop for review | Owner message |

### O20 cause (measured 2026-12-18, SC5 f30, shot camera, ray test at 3x shot resolution)
- In SC5 the eyes are closed only by Joe's approved BLINK_L/BLINK_R morphs at 1.0; the squint and lid caps are zeroed (stage6_sleep). The BLINK morph moves 128 lid vertices per eye by only about 1.5-2.6 mm, so the lids never meet at the outer corner. In the shot, 701 eyeball pixels (at 3x) show through the left eye's outer corner and 0 through the right eye, which faces away from the camera. Even from straight in front, each eye shows an opening.
- Not the cause: gaze (zeroing it changes the count by 0 px) and the eye position. With the eyeball hidden, the opening shows as a dark pocket. Weights on the existing morphs also don't fix it: BLINK 2.0 leaves 465 px, and BLINK 2.5 + LID_DROOP 1.5 leaves 407 px.
- Ordinary blinks (<=0.35 s) hide this. A held close-up from the side exposes it.

## O21 dance clip JOE_DANCE_REF_01 — delegated decisions (build and review stage, 2026-12-18)
IDs use a D-DANCE prefix so they can't collide with the O20 eye-fix entries logged in parallel.
| ID | Decision | Basis | Evidence |
|---|---|---|---|
| D-DANCE-1 | Capture tool: DWPose whole-body (Apache-2.0 code and weights) top-down on a colour-key box of the dancer, 12 test-time variants, best per frame. MediaPipe rejected; GVHMR/WHAM not run (SMPL body model is non-commercial) | O21, D-059 | MediaPipe heavy: 5.7 % of landmarks on the dancer (tracked background figures); full: 38/158 frames. DWPose: 158/158, limbs on silhouette 98.5 % |
| D-DANCE-2 | Manual keyframes where the tracker lost the arms: 18 source frames annotated on a 20 px grid, 23 in-betweens interpolated, leg tracks dropped on 10-13, 50-53, 95-97 (L/R crossing) | O21 (keyframe fallback allowed, checked per frame) | tools/dance/annotations_ref01.json |
| D-DANCE-3 | Monocular 3D fit on Joe's topology with priors (camera from the scene horizon, upright pelvis, hinge joints, dancer on one spot, hands at body depth when on the pelvis); retarget 1:1 by joint angles, Joe's own lengths | O21 | median reprojection 9.5 px; limb angle error median 3.4° (first pass 5.1°) |
| D-DANCE-4 | Feet: the dancer never lifts a foot (shuffles and swivels), so Joe's soles stay flat on the floor every frame and lock in place when the reference foot is still (13 + 12 plants); +5 mm ankle clearance for shoe skinning | O21 (no slide, float or penetration) | sole 0.0-4.7 mm, slide in plants ≤ 4.8 mm, 0 penetration / 0 float frames |
| D-DANCE-5 | Clip at 30 fps, 158 frames = source frame for frame (source 29.97 fps; 0.16 frame drift over the clip). Face neutral. Saved as JOE_DANCE_REF_01, status pending owner review | O21 | motion.json d51f9994...a1c, clip .blend a5cb64c3...467; branch feat/dance-ref-01 aa9d68a |
| D-DANCE-6 | Review renders: Joe-only in the Warm Studio office light (room hidden except the floor, released scene opened read-only, never saved), camera = the camera fitted to the reference so the side-by-side lines up | O21 | tools/dance/render_joe.py |

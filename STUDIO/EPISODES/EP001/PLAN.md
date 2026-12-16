# EP001 "What If Every Day Lasted 48 Hours?": Gate 1 plan

**Status: PROPOSED, for supervisor cross-examination and owner Gate 1 approval (2026-12-16).** This is a plan only. Nothing is built, no asset is created and no preview is rendered from it. Every new item below stays a candidate until Gate 2. This file supersedes `EP001_GATE1_VISUAL_PLAN.md`.
Machine-readable shot list: [`shotlist.json`](shotlist.json), 50 shots.

**Tags.** **[M]** measured (source given). **[E]** estimate, not measured. **[DECISION]** owner decision needed.

## 0. Inputs and constraints

| Item | Value |
|---|---|
| Narration | owner TTS, 93.518 s, sha256 `703eddbc…5e70c0c` [M] |
| Timeline | 93.53 s, 2,806 frames at 30 fps [M] |
| Word timing | `plan/timing.json` on the desktop (PocketSphinx HMM + MFCC-DTW) [M]. 13 of 182 words validated, the rest aligned-uncertain. 8 of the 9 required anchors are uncertain by 0.01–0.20 s, so a corrections file is needed before the final. |
| Preview v2 (pipeline test) | engine file sha256 `8703a965…d8db`, 2,806 frames, all QC PASS [M]. `7fe6ef95…3726` is the 3.9 MB phone re-encode, not the engine preview; a preview approval must name `8703a965…`. |
| Approved world | Joe MC_01 v3; Warm Studio v1.0 office + gym (approved-locked 2026-11-24); Stage 1 (22 clips) + Stage 2 (24 presets) body library; Stage 3B 12 expressions + RELIEF, 6 transitions, 5 combos (verify.py lists Stage 3B as `stage3b_candidate`: see risk R7) |
| Room props | Placed props are approved only as part of the locked rooms. Standalone they are marked `quarantined-candidate` in env.json (open owner point). |
| Fixed rules | no change to Joe, Warm Studio, frozen Stage 4/4.1/5 code or QC thresholds; no approvals/ files; GTX 1660 Super desktop only; no Higgsfield; no lip-sync; open-hand gestures only; no hand-to-face, backward steps or hand–prop contact |
| Style target | fast, prop-driven explainer grammar (a cut every 1–3 s, inserts, reaction payoffs). We borrow the grammar only, never any other channel's characters, look, scripts or assets. |

## 1. Caption change (owner decision 2026-12-16): PR #19

[PR #19](https://github.com/revelucide/reoddity-studio/pull/19) keeps every caption group in the bottom safe area for the whole reel. The Top style is gone and no other styling changes. The per-frame check of face against the caption box stays as a **report** (`face_overlap_groups`, `face_overlap_remaining`). New test `tests/stage6_captions/test_caption_bottom.py`: ALL PASS. It fails on the old generator, as expected.

Keeping the face clear is a camera job, never a caption job:
- **Framing rule for every face shot in this plan:** eyes on the upper third and chin above the top of the caption box. Wides keep Joe in the upper half. Prop inserts carry no face. Each shot's `caption_safe` field in shotlist.json says which rule applies.
- **Preview v2 measurement [M]:** 19 of 55 caption groups would have covered the face at the bottom, so the old generator moved them to the top. Under PR #19 those frames must be fixed by the camera.
- **Engine work needed (C7 below):** a Stage 6 caption-safe reframe that lowers the camera aim (tilt only) for waist-up and close-up shots. It stays inside each preset's existing span and lens bounds and changes no threshold, then reports any residual overlap. Until C7 exists, avoid low-headroom presets. That is why this plan uses `medium_close_up` with headroom instead of `facial_close_up`.

## 2. Beat map (aligned narration)

Anchors are the script's `*emphasis*` words (all mandatory). Times are word starts from `timing.json` [M].

| Beat | Time (s) | Narration (verbatim) | Audience must SEE | Anchor / punchline |
|---|---|---|---|---|
| B01 | 0.06–5.60 | What if every day suddenly lasted forty eight hours instead of twenty four? | Joe in his office; the idea of a day doubling (24H -> 48H) |  |
| B02 | 5.61–7.22 | Sounds amazing, right? | Joe sold on it: sly 'oh yes' reaction |  |
| B03 | 7.22–10.63 | Twice as much time to do whatever you want. | Joe delighted at all that extra time |  |
| B04 | 10.66–17.56 | You see, if Earth rotated slowly enough, our days and nights would become twice as long. | Earth turning slowly; day and night stretching (window light) |  |
| B05 | 17.55–19.66 | The Sun would stay up longer. | the sun staying up: bright window |  |
| B06 | 19.66–21.78 | Nights would feel endless. | endless night (target: dark office) / Joe flat |  |
| B07 | 21.81–25.44 | And your body clock? Completely *screwed.* | a body clock; Joe's panic on 'screwed' | screwed. 24.48 (absurd beat) |
| B08 | 25.42–28.73 | But Joe was absolutely loving it. | Joe happy, walking in |  |
| B09 | 28.73–34.88 | He finishes his eight-hour shift, looks outside, and it's still broad *daylight.* | shift over; Joe looks out the window; it's still daylight | daylight. 34.14 |
| B10 | 35.44–40.56 | He finally has time for the gym, his hobbies, and a decent night's sleep. | gym; hobbies; sleep (target: home/bedroom) |  |
| B11 | 40.58–44.00 | For once, life is actually *good.* | Joe genuinely content on 'good' | good. 43.07 (validated) |
| B12 | 43.98–45.58 | Until *Monday.* | hard tonal cut: Monday dread | Monday. 44.60 (turn) |
| B13 | 45.60–48.79 | His boss sends a company-wide announcement. | the boss's company-wide announcement arriving (notification on screen) |  |
| B14 | 48.83–56.91 | "Great news, everyone! Since days are now twice as long, we're introducing *sixteen* hour shifts!" | the message 'Great news, everyone!' and '16-hour shifts'; Joe's shock on 'sixteen' | sixteen 54.37 |
| B15 | 56.92–58.75 | Same *salary,* of course. | Joe's flat annoyance on 'same salary' | salary, 57.30 (punchline) |
| B16 | 59.55–61.84 | Joe just stares at the screen. | Joe staring at the screen (screen POV) |  |
| B17 | 62.42–65.20 | But here's the best part. | sarcastic set-up |  |
| B18 | 65.17–68.86 | The company calls it a work-life *balance* initiative. | a 'work-life balance' poster/branding; Joe's smirk on 'balance' | balance 67.38 |
| B19 | 69.53–75.81 | And just when Joe thinks things can't possibly get worse, another notification appears. | Joe relaxing, then the notification pop-up |  |
| B20 | 76.66–82.26 | "Mandatory team-building meeting. *Eight* hours. Attendance required." | 'Mandatory team-building meeting, 8 hours' card; Joe's panic on 'Eight' | Eight 79.34 |
| B21 | 83.19–87.10 | Turns out Earth didn't give Joe more free time. | Joe small and alone at the window |  |
| B22 | 88.20–93.52 | It just gave his boss more places to schedule a fucking *meeting.* | a calendar packed with meetings; Joe's deadpan hold on the final word | meeting. 92.08 (final punchline) |

## 3. Storyboard and reel flow

### 3.1 Shape
- **50 shots in 93.53 s:** mean 1.87 s, shortest 0.60 s (S25 "Until"), longest 2.94 s [M, from shotlist.json]. Preview v2 had 18 shots, 12 of them waist-up.
- **Shot mix:** 13 inserts, 9 close-ups, 6 wides, 6 waist-up, 6 medium, 5 reaction zooms, 3 over-the-shoulder, 2 screen-POV.
- **Payoffs:** every one of the 9 anchors lands on a Joe reaction cut (or holds) that starts on the anchor word: S13, S19, S24, S26, S31, S33, S39, S44, S50.
- **Flow:**
  - hook question (Joe in his office) → the sell → the science, carried by the window light and a globe → body-clock panic
  - Joe loving it: walks in, daylight after his shift, gym, "good"
  - hard tonal cut to Monday dread
  - the announcement on screen, the shock on "sixteen", the deadpan on "salary", the screen POV stare
  - sarcastic set-up → the balance poster → the notification → the "Eight hours" panic
  - Joe small at the window → a packed calendar → a deadpan hold on "meeting" to the last frame (no cut to black, so black-frame QC isn't tripped)

### 3.2 Scenes (each scene is one continuous Joe take; inserts cover his walks)

| Scene | Env | Transition | Time (s) | Joe staging |
|---|---|---|---|---|
| SC1 | office | open | 0.00–10.65 | stands mid-office |
| SC2 | office | same_location_cut | 10.65–25.43 | walks mid-office → window during the S07/S08 inserts |
| SC3 | office | time_jump | 25.43–35.17 | door → mid-office → window |
| SC4 | gym | location_change | 35.17–44.00 | entrance → sign mark → mid-gym |
| SC5 | office | time_jump | 44.00–62.13 | at the desk, turns to face it during the S27 insert |
| SC6 | office | time_jump | 62.13–76.23 | door → desk |
| SC7 | office | same_location_cut | 76.23–93.53 | desk → window (S46 wide shows the walk) |

Every scene is under the Stage 5 cap of 31 s (940 frames). Scene cuts fall in phrase pauses, as the engine requires.

### 3.3 Shot table

Body = Stage 1/2 clip id; face = Stage 3B id, or `NEW_*` (a Gate 2 candidate, see §4). **[PUNCH]** = anchor shot. "Grp" is the asset group of the shot as storyboarded (§5); C and B shots name the group-A fallback, so the episode isn't stalled.

| Shot | Time (s) | Words | Type / camera | Joe: body · face | Prop / graphic | Grp |
|---|---|---|---|---|---|---|
| S01 | 0.00–1.42 | What if every day | wide, env_establishing, static | IDLE_NEUTRAL · EXP_01_NEUTRAL | office from office_NW_high | A |
| S02 | 1.42–3.36 | suddenly lasted forty eight | insert, prop_insert, slow push | — | PLACEHOLDER clock card "24H -> 48H" (graphic) / fallback: window_N1 insert (fallback: S02f: insert window_N1 look_at (A)) | C |
| S03 | 3.36–5.60 | hours instead of twenty four? | close-up, medium_close_up, static | CONFUSED_SMALL · EXP_04_CONFUSED |  | A |
| S04 | 5.61–7.22 | Sounds amazing, right? | waist-up, three_quarter, static | SARC_PALMS_UP · EXP_03_SARCASTIC_SMIRK |  | A |
| S05 | 7.22–8.73 | Twice as much time | medium, medium_full, static | TALK_EXPLAIN_TWO_HAND · NEW_DELIGHTED |  (fallback: EXP_11_LAUGHING (A)) | B |
| S06 | 8.73–10.63 | to do whatever you want. | waist-up, slow_push_in, push in | SARC_SHRUG_SMALL · EXP_03_SARCASTIC_SMIRK |  | A |
| S07 | 10.66–13.39 | You see, if Earth rotated slowly enough, | insert, prop_insert, slow orbit | — | PLACEHOLDER desk globe (new prop, slow spin) on desk (fallback: S07f: reveal shot, Joe LOOK_UP toward window (A)) | C |
| S08 | 13.39–15.54 | our days and nights | insert, prop_insert, static | — | window_N1 (city, daylight) | A |
| S09 | 15.54–17.56 | would become twice as long. | close-up, medium_close_up, static | HEAD_TILT · TR_NEUTRAL_TO_DISBELIEF |  | A |
| S10 | 17.55–19.66 | The Sun would stay up longer. | over-the-shoulder, reveal, static | LOOK_UP · EXP_01_NEUTRAL | window_N1 beyond Joe | A |
| S11 | 19.66–21.78 | Nights would feel endless. | close-up, static_deadpan_hold, static | IDLE_NEUTRAL · EXP_02_DEADPAN | target: office at night (lighting variant) (fallback: same shot, day lighting (A)) | C |
| S12 | 21.81–23.54 | And your body clock? | insert, prop_insert, static | — | PLACEHOLDER wall clock (new prop) / fallback bookshelf insert (fallback: S12f: insert bookshelf look_at (A)) | C |
| S13 | 23.54–25.43 | Completely screwed. **[PUNCH]** | reaction, quick_reaction_zoom, snap zoom | SURPRISE_SMALL · EXP_09_PANIC |  | A |
| S14 | 25.43–26.57 | But Joe was | wide, env_establishing, static | walk in · EXP_01_NEUTRAL | office from office_S_west_high | A |
| S15 | 26.57–28.73 | absolutely loving it. | medium, medium_full, lateral track | TALK_EXPLAIN_TWO_HAND (walking) · NEW_DELIGHTED |  (fallback: EXP_11_LAUGHING (A)) | B |
| S16 | 28.73–31.03 | He finishes his eight-hour shift, | medium, medium_full, lateral track | FRUSTRATED_SIGH (release, stretch-like) · RELIEF | desk + closed laptop in frame (target: Joe closes laptop = hand-prop motion) (fallback: no laptop contact (A)) | A |
| S17 | 31.03–32.24 | looks outside, | over-the-shoulder, reveal, static | LOOK_UP · EXP_01_NEUTRAL | window_N1 beyond Joe | A |
| S18 | 32.24–34.14 | and it's still broad | insert, prop_insert, slow push | — | window_N1 bright daylight | A |
| S19 | 34.14–35.17 | daylight. **[PUNCH]** | reaction, medium_close_up, static | SURPRISE_SMALL · NEW_DELIGHTED |  (fallback: EXP_11_LAUGHING (A)) | B |
| S20 | 35.17–37.08 | He finally has time for the gym, | wide, env_establishing, static | walk in · EXP_01_NEUTRAL | gym from gym_corner_SE | A |
| S21 | 37.08–38.79 | his hobbies, | insert, prop_insert, static | — | target: hobby props (guitar, console) in a home room / fallback dumbbell_rack insert (fallback: S21f: insert dumbbell_rack look_at (A)) | C |
| S22 | 38.79–40.56 | and a decent night's sleep. | medium, medium_full, static | IDLE_RELAXED · RELIEF | target: bedroom (new room) / fallback gym near window_S1 (fallback: S22f: gym medium_full near window (A)) | C |
| S23 | 40.58–43.07 | For once, life is actually | waist-up, slow_push_in, push in | COMEDY_RECOVERY · RELIEF |  | A |
| S24 | 43.07–44.00 | good. **[PUNCH]** | reaction, medium_close_up, static | IDLE_RELAXED · NEW_CONTENT_SMILE |  (fallback: EXP_03_SARCASTIC_SMIRK (A)) | B |
| S25 | 44.00–44.60 | Until | wide, env_establishing, static | IDLE_NEUTRAL · EXP_01_NEUTRAL | office from office_NW_high | A |
| S26 | 44.60–45.59 | Monday. **[PUNCH]** | close-up, static_deadpan_hold, static | COMEDY_HOLD · NEW_DREAD | PLACEHOLDER wall calendar 'MONDAY' (new prop) in background (fallback: EXP_02_DEADPAN, no calendar (A)) | B |
| S27 | 45.60–47.53 | His boss sends a company-wide | insert, prop_insert, static | — | PLACEHOLDER notification card on monitor (screen-content graphic) (fallback: S27f: insert desk look_at (monitor back, blank) (A)) | C |
| S28 | 47.53–48.79 | announcement. | POV, medium_close_up, static | LOOK_DOWN · EXP_04_CONFUSED | camera behind the monitor looking at Joe (screen POV) | A |
| S29 | 48.83–50.60 | "Great news, everyone! | insert, prop_insert, static | — | PLACEHOLDER message card 'Great news, everyone!' (graphic) (fallback: S29f: S28 continues (A)) | C |
| S30 | 50.60–53.37 | Since days are now twice as long, | waist-up, waist_up, static | CONFUSED_SMALL · EXP_04_CONFUSED |  | A |
| S31 | 53.37–55.36 | we're introducing sixteen **[PUNCH]** | reaction, quick_reaction_zoom, snap zoom | SURPRISE_SMALL · EXP_08_SHOCKED |  | A |
| S32 | 55.36–56.92 | hour shifts!" | insert, prop_insert, static | — | PLACEHOLDER card '16-HOUR SHIFTS' (graphic) (fallback: S32f: medium_full Joe DISBELIEF_HANDS_OUT (A)) | C |
| S33 | 56.92–58.75 | Same salary, of course. **[PUNCH]** | close-up, medium_close_up, static | COMEDY_HOLD · EXP_06_ANNOYED | keep full head + headroom (preview v2 cropped the head here) | A |
| S34 | 58.75–60.94 | Joe just stares | POV, medium_close_up, slow push | COMEDY_HOLD · EXP_02_DEADPAN | screen POV, from behind the monitor | A |
| S35 | 60.94–62.13 | at the screen. | over-the-shoulder, reveal, static | IDLE_NEUTRAL · EXP_02_DEADPAN | monitor beyond Joe (target: screen shows the message) | A |
| S36 | 62.13–63.81 | But here's the best | wide, env_establishing, static | walk in · EXP_01_NEUTRAL | office from office_S_west_high | A |
| S37 | 63.81–65.20 | part. | waist-up, waist_up, static | COMEDY_ANTICIPATION · EXP_06_ANNOYED |  | A |
| S38 | 65.20–67.38 | The company calls it a work-life | insert, prop_insert, slow push | — | PLACEHOLDER poster 'WORK-LIFE BALANCE' (new text poster) / fallback poster_focus (fallback: S38f: insert poster_focus look_at (A)) | B |
| S39 | 67.38–69.53 | balance initiative. **[PUNCH]** | close-up, medium_close_up, static | SARC_SHRUG_SMALL · EXP_03_SARCASTIC_SMIRK |  | A |
| S40 | 69.53–72.47 | And just when Joe thinks things can't possibly get | medium, medium_full, static | COMEDY_RECOVERY · RELIEF |  | A |
| S41 | 72.47–74.14 | worse, another | close-up, medium_close_up, static | IDLE_NEUTRAL · EXP_10_AWKWARD |  | A |
| S42 | 74.14–76.23 | notification appears. | insert, prop_insert, static | — | PLACEHOLDER notification pop-up (graphic) (fallback: S42f: quick_reaction_zoom Joe SURPRISE_SMALL + EXP_08_SHOCKED (A)) | C |
| S43 | 76.23–78.33 | "Mandatory team-building meeting. | insert, prop_insert, static | — | PLACEHOLDER card 'MANDATORY TEAM-BUILDING MEETING' (graphic) (fallback: S43f: wide office from office_NW_high (A)) | C |
| S44 | 78.33–80.65 | Eight hours. **[PUNCH]** | reaction, quick_reaction_zoom, snap zoom | SURPRISE_SMALL · EXP_09_PANIC |  | A |
| S45 | 80.65–82.73 | Attendance required." | medium, medium_full, static | FRUSTRATED_HAND_DROP · EXP_06_ANNOYED | target: calendar insert with an 8-hour block (new prop) | A |
| S46 | 82.73–85.28 | Turns out Earth didn't give | wide, full_body_wide, static | IDLE_NEUTRAL · EXP_01_NEUTRAL | Joe walks desk -> window, small against window_N1 | A |
| S47 | 85.28–87.10 | Joe more free time. | waist-up, waist_up, static | FRUSTRATED_SIGH · EXP_06_ANNOYED |  | A |
| S48 | 87.10–90.00 | It just gave his boss more places | insert, prop_insert, slow push | — | PLACEHOLDER wall calendar packed with meetings (new prop) / fallback window insert (fallback: S48f: insert window_N1 (A)) | B |
| S49 | 90.00–91.40 | to schedule a | close-up, slow_push_in, push in | IDLE_NEUTRAL · EXP_02_DEADPAN |  | A |
| S50 | 91.40–93.53 | fucking meeting. **[PUNCH]** | close-up, static_deadpan_hold, static | COMEDY_HOLD · EXP_02_DEADPAN | hold to the last frame (no black) | A |

### 3.4 What the engine can do today, and the gap
Today Stage 6 plans shots and acting automatically: Stage 5 `plan_shots` and the Stage 4.1 planner choose the presets, gestures and expressions from the lexicon. An episode can only set environments, marks and walks, establishing viewpoints, a stimulus prop and per-phrase **inserts on existing props** [M: `stage6_episode_schema.json`, `stage6_scene_assembler.py`]. So the storyboard above needs one engine addition, **C1 Directed shot list** (§5C). Without C1, the best group-A cut uses only today's levers: the same 7 scenes, varied viewpoints, inserts on the window, desk, poster, bookshelf, chair and gym props, and a window stimulus. That gives roughly 25–30 cuts [E], but the planner still picks the gestures and faces, so the punchline faces aren't guaranteed.

## 4. Facial expressions (Stage 3B)

| Beat / shot | Moment | Expression (approved) | Body | Note |
|---|---|---|---|---|
| B01 S03 | "instead of twenty four?" | EXP_04_CONFUSED | CONFUSED_SMALL | |
| B02 S04, B03 S06 | "Sounds amazing, right?" / "whatever you want" | EXP_03_SARCASTIC_SMIRK | SARC_PALMS_UP / SARC_SHRUG_SMALL | |
| B04 S09 | "twice as long" | TR_NEUTRAL_TO_DISBELIEF | HEAD_TILT | |
| B06 S11 | "Nights would feel endless" | EXP_02_DEADPAN | IDLE_NEUTRAL | |
| B07 S13 | "screwed." | EXP_09_PANIC | SURPRISE_SMALL | punch |
| B09 S16, B11 S23 | shift over / "for once" | RELIEF | FRUSTRATED_SIGH / COMEDY_RECOVERY | |
| B13 S28, B14 S30 | announcement arrives | EXP_04_CONFUSED | LOOK_DOWN / CONFUSED_SMALL | |
| B14 S31 | "sixteen" | EXP_08_SHOCKED | SURPRISE_SMALL | punch; the jaw accent is a ≤ 0.5 s full-open, approved in 3B |
| B15 S33 | "salary" | EXP_06_ANNOYED | COMEDY_HOLD | punch |
| B16 S34–35, B22 S49–50 | stare / final word | EXP_02_DEADPAN (slow blink) | COMEDY_HOLD | final punch |
| B18 S39 | "balance" | EXP_03_SARCASTIC_SMIRK | SARC_SHRUG_SMALL | punch |
| B19 S41 | "worse, another" | EXP_10_AWKWARD | IDLE_NEUTRAL | |
| B20 S44 | "Eight" | EXP_09_PANIC | SURPRISE_SMALL | punch |
| B20 S45, B21 S47 | "Attendance required" / "more free time" | EXP_06_ANNOYED | FRUSTRATED_HAND_DROP / FRUSTRATED_SIGH | |

Approved transitions also usable: TR_DEADPAN_TO_SMIRK (an option for S49→S50), TR_CONFUSED_TO_SHOCKED (S30→S31, if C1 lets one take carry it), TR_ANNOYED_TO_ANGRY, TR_PANIC_TO_RECOVERY, TR_SMIRK_TO_NEUTRAL.

**Missing: three NEW candidates (Gate 2 batch G2-A).** Each uses only existing morph targets within the locked limits: sustained jaw ≤ 0.4, accents ≤ 0.5 for ≤ 0.5 s, blinks ≤ 0.35 s, gaze ±16° yaw, +10°/−12° pitch, at most 2 overlapping, no lip-sync. LID_DROOP stays ≤ 0.8, the measured fold-free cap. The weights are starting points; the Gate 2 still decides them.

| Candidate | Used at | Why the 12 don't cover it | Proposed peak morph weights | Timing |
|---|---|---|---|---|
| NEW_DELIGHTED | S05, S15, S19 (Joe loving it) | EXP_11 is a pulsing laugh; these beats want an open, happy smile, not laughter | SMILE_L/R 0.80, BROW_UP_L/R 0.45, SQUINT_L/R 0.25, LIPS_PART 0.30, JAW_OPEN 0.20 | onset 0.35, hold 1.2, release 0.4; gaze to camera |
| NEW_CONTENT_SMILE | S24 "good." | warm, settled contentment; the smirk is sarcastic and RELIEF has no smile | SMILE_L/R 0.55, LID_DROOP_L/R 0.30, BROW_INNER_UP_L/R 0.15 | onset 0.5, hold 0.9; one slow blink ≤ 0.35 s |
| NEW_DREAD | S26 "Monday." | a sinking realisation; deadpan is flat and panic too big | BROW_INNER_UP_L/R 0.70, LID_DROOP_L/R 0.35, MOUTH_FROWN_L/R 0.45, LIP_PRESS 0.40 | onset 0.4, hold 0.8; gaze pitch −8° |

Gate 2 delivers one preview still per candidate (medium close-up, office light) plus a 2 s clip, made with the Stage 3B tools. None is made in Gate 1.

## 5. Assets: three groups

### A. Approved and available now
- **Joe** MC_01 v3 (T2 hem).
- **Office:** door, window_N1 (city view), desk with monitor + closed laptop parts, chair, bookshelf, plant, rug, poster_focus.
- **Gym:** entrance + GYM sign, 3 treadmills (with console screens), 2 windows, mirror, kettlebells, ball, bench, plate tree, dumbbell rack, LEG DAY sign, 2 posters, 2 plants.
- **Viewpoints** (tested clear): office_NW_high, office_S_west_high, office_S_mid, office_E_mid, office_SE_high (bookshelf blocks it for desk-side staging), gym_corner_SE, gym_mid_E, gym_near_sign.
- **Motion:** Stage 1 idles, looks, shifts and torso turns; walk with foot-lock; Stage 2 (24 presets; 4 weight-shift presets not allowed on the walk base).
- **Faces:** Stage 3B 12 + RELIEF, 6 transitions, 5 combos.
- **Camera:** presets incl. reaction zoom, deadpan hold, push-in, reveal; prop inserts; stimulus.

These cover 32 of 50 shots as storyboarded, and every fallback.

### B. New and buildable now as candidates (Gate 2)

| Item | Shots | How | Notes |
|---|---|---|---|
| NEW_DELIGHTED, NEW_CONTENT_SMILE, NEW_DREAD | S05 S15 S19 S24 S26 | Stage 3B morph combos (existing targets only), stills + clips | G2-A |
| Wall calendar "MONDAY" + a packed-meetings variant | S26, S48 (S45 option) | Blender, via the existing `g_wall_sign` text-panel generator (text lines only) | needs C3 to place it in the office |
| Text poster "WORK-LIFE BALANCE" | S38 | existing `g_wall_sign` / `g_poster` generator | needs C3 |
| Wall clock (body clock) | S12 | Blender-built (simple disc + hands), Warm Studio palette | needs C3 |
| Desk globe (slow spin) | S07 | Blender-built (sphere + stand, simple texture), or a CC0 model with its licence recorded | needs C3 + a prop rotation channel (in C3 scope) |
| Graphic card templates: "24H → 48H", notification card, message card, "16-HOUR SHIFTS", "MANDATORY MEETING" | S02 S27 S29 S32 S42 S43 | built in Blender or PIL in Inter, in the Warm Studio palette, caption-safe | needs a graphics style approval (Q6) + C2 |

### C. Blocked: needs engine or registry work first

| # | Need | Engine change and PR scope | Effort [E] | Fallback shot (group A) |
|---|---|---|---|---|
| C1 | **Directed shot list**: per-shot preset, viewpoint or azimuth, start/end, Stage 1/2 clip and Stage 3B id | Stage 6 only: optional `shots` per scene in the episode schema, applied after `plan_shots` and before the readability resolver. Every id is validated against the libraries and limits, and all existing framing, pose, occlusion and face QC runs unchanged. No frozen code is touched. | 1–2 days + tests | today's auto-planned shots + inserts (§3.4) |
| C2 | Graphics / screen-content layer (cards, notification, screen UI) | a compositing step in Stage 6 (cards over the frame, or on the monitor's screen plane) + caption-zone rules + QC; graphics style approval first (Q6 / D-080) | 3–5 days + style | S02f window insert; S27f desk insert; S29f/S32f Joe reaction; S42f reaction zoom; S43f wide |
| C3 | Prop placement (adding approved props to a room at runtime) | capability A in `PROP_PLACEMENT_ENGINE_DESIGN.md`: episode-level placements validated against walkable area, obstacles and camera space; the locked env is not edited | 2–3 days | S12f bookshelf insert; S26 without a calendar; S38f poster_focus; S48f window |
| C4 | Night / dusk lighting | a lighting variant is a new Warm Studio version (the lighting is part of the locked package) → environment playbook + owner approval | large | S11 day lighting, deadpan carries it |
| C5 | Hand–prop motion (close laptop, hold phone, type) | new Stage 2 motions + D-015 contact rules | large | S16 with no laptop contact; screen POV instead of typing |
| C6 | New rooms (home, bedroom, for hobbies and sleep) | environment playbook (new package, registry PR with `approved-change`) | large | S21f dumbbell rack insert; S22f gym near window |
| C7 | Caption-safe reframe | Stage 6 camera post-step: tilt-only aim change within each preset's span and lens bounds so the face band clears the bottom caption box; residual overlap reported (gate only if the owner decides) | 0.5–1 day | prefer medium_close_up with headroom; avoid facial_close_up |

## 6. Dependencies, Gate 2 batches, cost and risks

### 6.1 Order
1. PR #19 captions (open).
2. **C1 directed shot list** and **C7 caption-safe reframe** (engine PRs; owner merges).
3. **Preview v3 (group A only):** this storyboard with every B/C shot on its fallback. It shows the pacing and acting with approved assets only. It runs only after Gate 1 approval.
4. **G2-A expressions.** Once approved, the NEW_* faces replace their EXP fallbacks.
5. **C3 prop placement → G2-B props** (calendar, poster, clock, globe).
6. **Graphics style (Q6) → C2 graphics layer → G2-C cards.**
7. Anchor corrections file (owner confirms 8 words), then preview approval, final render, final QC.
C4–C6 are out of EP001's scope unless the owner asks for them; their fallbacks stay.

### 6.2 Gate 2 batches
| Batch | Contents | Evidence at Gate 2 |
|---|---|---|
| G2-A | 3 expressions | one still + one 2 s clip each; limit check (jaw, blink, gaze, droop) |
| G2-B | wall calendar ×2, text poster, wall clock, desk globe | turntable stills in the office light; palette and accent check; sha256 |
| G2-C | graphics style + 5 card templates | frames in context, caption-zone check |
Gate 2 approval of a named batch also adds it to the asset library (D-056). Unapproved items go to the candidate shelf (D-058).

### 6.3 Cost (GTX 1660 Super)
| Step | Time |
|---|---|
| Preview render, 6 samples, 540×960, 2,806 frames | ≈ 63 min [M, preview v2: 1.34 s/frame incl. startup and encode]; inserts are probably no slower [E] |
| Animation compile | 439 s for 6 scenes [M] (≈ 73 s/scene); 7 scenes ≈ 9 min [E] |
| Final 1080×1920 | ≈ 6.7 h projected [E, from bench run 2 (9.14 s/frame), not measured on EP001] |
| Build | C1 1–2 d, C7 0.5–1 d, C3 2–3 d, C2 3–5 d + style; G2-A ≈ half a day; G2-B ≈ 0.5 d per prop [all E] |

### 6.4 Risks
| # | Risk | Mitigation |
|---|---|---|
| R1 | Collar artifact in profile close-ups | no side_profile at close-up size; profiles only at medium_full or wider; S45 uses a 40° three-quarter |
| R2 | Elbow cuts at waist_up (reported, not failed) | gesture shots use medium_full; waist_up only for low-gesture holds; close-ups crop above the elbows |
| R3 | Caption-zone conflicts once captions are fixed at the bottom (19 groups in v2) | framing rule in §1 + C7; report `face_overlap_remaining` for every preview |
| R4 | Short shots: S25 is 0.60 s; the engine has a short-shot check | S25 can merge into S26 if QC flags it (a hold instead of a cut) |
| R5 | COMEDY_DOUBLE_TAKE frame 57 TypeError in frozen code (noted earlier) | not used in this plan |
| R6 | Anchors uncertain (8 of 9) | corrections file before the final; preview cuts use the current times |
| R7 | Stage 3B is listed as `stage3b_candidate` by verify.py | owner to confirm Stage 3B's approval state before final |
| R8 | Room props `quarantined-candidate` standalone | owner decision on the placed-in-room status |
| R9 | Profanity in captions (owner decision: shown in full) | platform policy is the owner's call; no change here |

## 7. Storyboard stills (Tier A blockout)
Blockout stills for key shots are rendered on the desktop from the approved office/gym, with Joe posed from approved clips and approved Stage 3B faces. Missing items appear as grey boxes labelled **PLACEHOLDER**. They are blockouts, not previews or final frames, and the owner passes them to the supervisor. Files: `C:\Claude work\EP001_review\gate1\stills\` (named by shot id).

### 7.1 Blockout findings (17 stills rendered 2026-12-16 on the GTX 1660 Super, 0.8–3.7 s each [M])
- **Caption zone [M]** (engine face band vs the bottom caption box, which is 662–768 px for 2 lines at 540×960): the wides S01, S10, S20 and S46 are clear. **All 8 face close-ups are not clear as framed** (band bottom 794–877 px, with the chin at the top of the box). A tilt-only aim drop of 9 cm (medium_close_up, quick_reaction_zoom) or 11 cm (static_deadpan_hold) clears all 8 (band bottom ≈ 644 px) with the whole head in frame and span/lens unchanged. This confirms C7 is needed and small.
- **The monitor faces the chair (+y).** From desk_front Joe sees the back of the monitor. The screen-POV shots (S27, S28, S34, S35) need Joe on the chair side, but the chair occupies stand_front [1.0, 1.65]. **Rework for Gate 1:** stage Joe beside the chair, at about [0.35, 1.7] facing east, slightly turned to the screen (walkability to be checked at C1). Or, the group-A option: keep him at desk_front and drop the screen POV for a front reaction + over-the-shoulder.
- **S26 calendar:** at 85 mm the wall behind Joe is the window, so a background calendar barely reads. Plan change: S26 becomes a medium_close_up, with the calendar as its own short insert once C3 exists.
- **Subtle poses at close-up size:** SURPRISE_SMALL's hands are out of frame, and LOOK_UP barely reads from behind (S10). Reaction beats should lean on the face, or widen to medium_full where the body carries the beat. NEW_DREAD reads flat at the proposed weights; raise it within the limits at G2-A.
- **S18 window insert is mostly bright sky:** frame lower, to include the sill and the city line.
Stills and the per-shot report: `C:\Claude work\EP001_review\gate1\stills\` (`stills_report.json`).

## 8. Owner decisions requested at Gate 1
1. Approve this storyboard, or mark the shots to change.
2. Approve building C1 + C7 (engine PRs) and a group-A preview v3 after them.
3. Choose which B/C items to pursue for EP001: G2-A expressions, G2-B props (+ C3), G2-C graphics (+ C2, Q6). Everything else stays on its fallback.
4. Confirm Stage 3B's state (R7) and the room-prop status (R8).
5. Screen shots: chair-side staging, or the front-reaction fallback (§7.1).

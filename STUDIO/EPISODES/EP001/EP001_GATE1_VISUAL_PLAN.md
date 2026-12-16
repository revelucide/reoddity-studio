# EP001 "What If Every Day Lasted 48 Hours?": Gate 1 visual plan (PROPOSED, for owner review)

> **Superseded 2026-12-16 by [PLAN.md](PLAN.md) and [shotlist.json](shotlist.json).** Kept for history.

Status: **proposed**. Nothing here is built or approved. Owner review requested by Regi, 2026-12-16 (preview review: REVISION REQUIRED, item 6).
Inputs: owner-approved script (6 scenes, 22 phrases), owner TTS narration 93.53 s (sha256 703eddbc…5e70c0c), duration exception approvals/duration_exception.json (owner).
Preview reviewed: sha256 fc27a609…8f50 (540×960, 2,805 of 2,806 frames; last-frame bug fixed in PR #15).

## 1. Constraints this plan respects
- Joe MC_01 v3 unchanged; Warm Studio look locked; frozen Stage 4/5 unchanged; no QC threshold changed.
- Registered environments only: `office`, `gym` (Warm Studio v1.0). Home Kit v1.0 (bedroom/living/kitchen) is **pending** (PR #10); not usable.
- Stage 6 inserts may frame **existing props only**. Office: door, window (city), desk, chair, bookshelf, plant, rug, poster "Focus". Gym: door, 2 windows (city), 3 treadmills, dumbbell rack, bench, plate tree, ball, kettlebells, 2 plants, sign "Leg day", 2 posters, mirror.
- No graphics, overlays, fact cards or on-screen text other than captions (KNOWN_LIMITATIONS; D-080 design not approved; Q6 open).
- No hand–prop contact (no typing, phone, sitting). Open-hand gestures only. Face presets only, no lip-sync.
- Each scene is one continuous take ≤ 31 s (Stage 5 cap, 940 frames); Joe moves only by walking within the locomotion envelope.

## 2. Beat → visual map
Times: scene boundaries are from plan/scene_windows.json; times inside a scene are approximate (from the alignment anchors).
Sort: **A** = approved asset, usable now · **N** = new asset, buildable now but needs owner approval before use · **B** = blocked by engine or registry.

| # | t (s) | Narration beat | Wanted visual | Best now (A) | Full version needs | Sort |
|---|---|---|---|---|---|---|
| 1 | 0.0–4.4 | "What if every day… 48 hours instead of 24?" | clock / 24H→48H | Joe in office, curious face, establishing wide (clear viewpoint) | 24H→48H title card | A now · graphic **B** (D-080, Q6) |
| 2 | 4.4–8 | "Sounds amazing… twice as much time" | delight | waist-up, open-hand "presenting" gesture, happy face | — | A |
| 3 | 8–15 | "if Earth rotated slowly enough…" | Earth rotation | window insert (city, office) + Joe looks out (stimulus = window) | Earth / rotation diagram | A now · graphic **B** |
| 4 | 15–21 | "Sun up longer. Nights endless." | long day vs long night | window insert in daylight | night variant of the office | A day · night **B** (locked look; new lighting = new look version) |
| 5 | 21–25.4 | "body clock? Completely screwed" | malfunctioning body clock | quick reaction zoom, disbelief face | clock graphic | A |
| 6 | 25.4–28 | "But Joe was absolutely loving it" | joy | medium close-up, happy face | — | A |
| 7 | 28–35.2 | "finishes his eight-hour shift, looks outside… daylight" | shift ends; daylight outside | walk away from desk → double-take at the **window** (stimulus), window insert | wall clock prop | A · clock **N** (new prop) + **B** (props can't be added to rooms) |
| 8 | 35.2–41 | "time for the gym, his hobbies, and a decent night's sleep" | montage: gym / hobby / sleep | gym: walk in, treadmill + mirror inserts | hobby + bed rooms | A gym · rooms **B** (Home Kit pending, PR #10) |
| 9 | 41–44 | "For once, life is actually good" | content | gym medium, happy face, stillness | — | A |
| 10 | 44–45.5 | "Until Monday." | hard cut, mood drop | time-jump hard cut to office, deadpan static hold | — | A |
| 11 | 45.5–50 | "His boss sends a company-wide announcement" | notification / screen | Joe at desk looking down at the desk (stimulus = desk) | monitor or phone prop + UI overlay | A · **N**+**B** |
| 12 | 50–57 | "Great news… sixteen-hour shifts!" | announcement text | slow push-in on Joe reading; captions carry the words | announcement card | A · card **B** |
| 13 | 57–59 | "Same salary, of course." | — | static deadpan hold (pattern A_DEADPAN) | — | A |
| 14 | 59–62 | "Joe just stares at the screen." | stare at screen | side profile at the desk, stillness | monitor prop | A · **N**+**B** |
| 15 | 62–67 | "But here's the best part." | — | three-quarter, eyebrow-raise face | — | A |
| 16 | 67–70 | "work-life balance initiative" | cheerful corporate banner | poster "Focus" insert (ironic) | corporate banner | A · banner **B** |
| 17 | 70–76 | "…another notification appears" | notification | Joe glances at desk (double-take setup) | notification overlay | A · **B** |
| 18 | 76–82 | "Mandatory team-building meeting. Eight hours." | calendar filling | double-take snap on "Eight" (pattern B_DOUBLE_TAKE, stimulus = desk) | calendar overlay | A · **B** |
| 19 | 82–88 | "Earth didn't give Joe more free time" | — | slow push-in | — | A |
| 20 | 88–93.5 | "…schedule a fucking meeting." | stare into camera, cut | facial close-up, gaze to camera (within ±16° yaw), hold to the end; no black frame | — | A |

## 3. Shot variety (Joe-only version)
Target mix per scene instead of mostly waist-up to camera: establishing/full-body wide (from a clear viewpoint, item 3 fix), medium full, waist-up, three-quarter, side profile, medium close-up, facial close-up, slow push-in, quick reaction zoom, reveal (behind-shoulder onto the window/desk), and prop inserts (window, desk, poster, treadmill, mirror). All are existing Stage 4.1 camera presets. Aim: no two consecutive shots with the same preset; ≥ 1 insert per office scene; ≤ 40 % of screen time waist-up.

## 4. What it takes to reach the full storyboard
| Need | Kind | Dependency | Owner decisions |
|---|---|---|---|
| Graphics/overlay layer (24H→48H, Earth, announcement, notification, calendar, banner) | engine + new 2D asset pack | D-080 design approval, Q6 card style, new compositor stage + QC (captions/face must stay clear) | approve design, style, each card |
| Wall clock, desk monitor, phone props | new props | Stage 6 cannot add props to rooms today: new room version (Warm Studio v1.1) or a prop-placement engine feature | approve props and room version |
| Hobby / bedroom scenes | registry | Home Kit v1.0 promotion (PR #10) | approve promotion |
| Night lighting | new look version | lighting variant of Warm Studio | approve look |
| Joe at the desk typing / holding phone | new motion | hand–prop contact (D-015) | approve motion |

## 5. Render time (GTX 1660 Super, measured 2026-12-16 unless marked)
- Pre-render stages (assembly + animation compile): ~8 min.
- Preview 540×960, 1 sample: 2,806 frames in ~50 min (≈ 49 frames/min).
- Preview at 4–6 samples: measurement in progress (item 5); owner decides.
- Final 1080×1920, 6 samples: benchmark 9.14 s/frame → ~7.1 h for 2,806 frames (**estimate**; the preview ran faster than its estimate, so the final will be measured on the first chunk).
- Re-renders are per scene: a fix in one scene re-renders only that scene.

## 6. Recommended order
1. Fix the T-pose leak, clear establishing viewpoints, rest-pose and occlusion QC (items 1–3), new preview.
2. Apply the beat map's **A** column (stimuli at window/desk, inserts, preset variety) and render the Joe-only preview for owner review.
3. Separately decide the **B** dependencies (graphics layer first; it unlocks most of the storyboard).

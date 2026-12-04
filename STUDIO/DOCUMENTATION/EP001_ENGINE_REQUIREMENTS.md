# EP001 Engine Requirements (proposal)

> **Status: PROPOSED, for owner review (2026-12-04).** Documentation only. Nothing here is approved or implemented.
> **EP001's script, narration audio and storyboard are not available** (Q2), so every within-section staging idea below is an
> option, not a confirmed requirement.
> Related: [EP001_PRODUCTION_PLAN.md](../EPISODES/EP001/EP001_PRODUCTION_PLAN.md) · [PROP_PLACEMENT_ENGINE_DESIGN.md](PROP_PLACEMENT_ENGINE_DESIGN.md) ·
> `ASSET_BREADTH_GAP_ANALYSIS.md` (PR #5, unmerged)

Tags: **[VERIFIED]** (path cited) · **[RECOMMENDED]** · **[UNCONFIRMED]** · **[USER DECISION]**.

## 1. Known story beats

[VERIFIED] `STUDIO/EPISODES/EP001/EP001_PRODUCTION_PLAN.md`: title "What If Every Day Lasted 48 Hours?"; narration with BGM ≈ 87.43 s
(from your brief, not measured); an intentional extended pilot; no second copy of the BGM; the calendar betrayal + deadpan is the
central payoff. Sections, in fixed order: 1 the 48-hour question · 2 planet explanation · 3 Joe's optimism · 4 free-time montage ·
5 corporate announcement · 6 work-life balance satire · 7 calendar betrayal + deadpan.

## 2. Existing engine capabilities that EP001 can use as-is

| Capability | Evidence |
|---|---|
| Multi-scene episodes with hard cuts in the gym and office | [VERIFIED] `stage6_episode_schema.json`; `STAGE6_LIMITATIONS.md` |
| Joe walking with foot-lock; Stage 1/2 body clips; Stage 3B faces, including `EXP_02_DEADPAN` and `TR_DEADPAN_TO_SMIRK` | [VERIFIED] library files; EP001 plan asset mapping |
| Camera presets, readability resolver, prop inserts **on existing props** (desk, monitor area, poster, signs, mirror…) | [VERIFIED] `stage6_scene_assembler.py` `insert_cams()` |
| Stimulus: Joe stops and looks at an existing prop | [VERIFIED] schema `stimulus`; `scene_plan()` |
| Word captions, synthesised SFX, loudness, technical and final QC, preview gate | [VERIFIED] `STAGE6_REFERENCE.md` |

## 3. Actual engine blockers (independent of creative choices)

| # | Blocker | Evidence | Resolution path |
|---|---|---|---|
| E1 | Narration over 65 s is rejected | [VERIFIED] `STAGE6_REFERENCE.md` (duration gate 35–65 s); Q1 | [USER DECISION] Q1: an approved per-episode exception (engine-config change) |
| E2 | The mixer assumes clean narration; BGM is already in EP001's audio | [VERIFIED] `STAGE6_LIMITATIONS.md`; Q3 | [USER DECISION] Q3, then a mixer setting |
| E3 | Final render ≈ 53 s/frame on the cloud CPU (≈ 39 h for 2,623 frames) | [VERIFIED] `tools/bench_reference/reference.json`; Q7 | [USER DECISION] Q7 (GPU path, lower tier, or accept) |

Not engine blockers but production blockers: the missing script, narration and storyboard (Q2); captions decision (Q5). [VERIFIED]

## 4. Beat-by-beat minimal viable solution

### §7 Calendar payoff

| Option | What it needs | Cost |
|---|---|---|
| **C0: no calendar object.** Joe in the office, the narrator delivers the betrayal, Joe holds `EXP_02_DEADPAN` in medium close-up | nothing new | none [VERIFIED assets] |
| **C1: text-only calendar sign** (e.g. a board reading the new "date") placed on an office wall | capability A ([PROP_PLACEMENT_ENGINE_DESIGN.md](PROP_PLACEMENT_ENGINE_DESIGN.md)) + an approved sign asset built with the existing `g_wall_sign` generator (text lines only) through the candidate pipeline | engine version + one new approved prop |
| **C2: real calendar grid** | capability A + a new calendar generator (builder version) + an approved prop | highest |
| **C3: calendar as a graphic** | capability B (fact cards) + an approved graphics style | engine version + style |

[VERIFIED] No calendar generator exists (`g_wall_sign` renders text lines; `g_poster` a word plus shapes; `stage5_environment_builder.py`).
[RECOMMENDED] The least expensive *shown* option is **C1**. [USER DECISION] Whether the payoff needs to be shown at all (C0) or
must read as a real calendar (C2) depends on the script.

### §5 Announcement

[VERIFIED] The office has a poster (fixed art) and a desk with a monitor whose look-dev material is plain `equipment_body`
(`stage5_1_material_library.py`, desk roles), so no existing object carries announcement content.

| Option | What it needs |
|---|---|
| **N0:** narration only, Joe reacts (SURPRISE_SMALL / COMEDY_DOUBLE_TAKE → SHOCKED) in the existing office | nothing new |
| **N1:** a notice board via the existing `g_wall_sign` generator, approved as a prop, placed with capability A | capability A + one new approved prop |
| **N2:** announcement on the monitor screen | a screen-content capability that doesn't exist (not part of A) |

[RECOMMENDED] N1 if the announcement must be readable. It shares capability A and the approval path with C1, so both props could be one package.

### §2 Planet explanation

| Option | What it needs | Approval |
|---|---|---|
| **P0: Joe-only staging.** e.g. LOOK_UP / HEAD_TILT / CONFUSED while the narrator explains, in the gym or office | nothing new | storyboard approval only |
| **P1: fact card / diagram** | capability B: a compositing step, plus an approved graphics style, templates, layout rules (caption-safe zones) and QC (Q6) | style → templates → engine design → QA → owner |

[RECOMMENDED] P0 for EP001 unless you want a recurring fact-card format across episodes, in which case B is worth designing
separately. No graphics style is proposed or approved here.

### §4 Free-time montage

[VERIFIED] Approved locations: the gym and office only. The schema allows only those two. A montage = several short scenes with hard cuts
(`STAGE6_LIMITATIONS.md`).

| Option | What it needs |
|---|---|
| **M0: gym-only montage** (several gym scenes from different viewpoints, Joe walking and reacting) | nothing new |
| **M0+: gym montage with extra approved gym props** placed for variety | capability A (S1 reuse only; no new assets) |
| **M1–M3: home, café, street or park** | capability C + each location approved through the environment playbook + new generators. **None of these is approved.** |

[USER DECISION] Montage scope. Activities that require sitting, lying, eating or holding objects aren't supported in any option
(`STAGE6_LIMITATIONS.md`); they can be narrated.

### §1, §3, §6

[VERIFIED] Covered by existing assets (EP001 plan asset mapping). [UNCONFIRMED] Whether the existing clips read as "optimism" in §3
needs a preview check, not an engine change.

## 5. Minimal viable engine scope for EP001

| Combination of choices | Engine work needed |
|---|---|
| C0 + N0 + P0 + M0 | **none** beyond E1–E3 decisions |
| C1 and/or N1, with P0 + M0 | **capability A only** + one small approved prop package |
| plus P1 | + capability B |
| plus M1–M3 | + capability C + new environment packages |

[RECOMMENDED] Decide C, N, P and M first. Build capability A only if C1/C2 or N1 is chosen.

## 6. Dependencies

- Capability A → an approved S2 prop package for any new prop (environment-playbook candidate rules). [RECOMMENDED]
- Capability B → an approved graphics style (Q6). [VERIFIED open question]
- Capability C → at least one approved new environment package. [VERIFIED playbook requirement]
- All → EP001 script, narration and storyboard (Q2). [VERIFIED missing]

## 7. Creative decisions still required

[USER DECISION] Q1, Q3, Q5, Q7; calendar C0–C3; announcement N0–N2; planet P0/P1; montage M0–M3; whether §3's existing clips are
acceptable after a preview.

## 8. Not required for EP001

[RECOMMENDED, based on the outline] A second character; sitting, lying or hand–prop animation; new environments (if M0); fact-card
graphics (if P0); multi-location loading (if M0); changes to Joe, the libraries, Warm Studio or the builder (unless C2 is chosen).

# Asset Breadth Gap Analysis: EP001 + 10 sample "What if…" premises

> **Status: PROPOSED analysis for owner review (2026-12-04).** Documentation only. Nothing here is an approved requirement,
> script, asset, engine version or policy. Premises are proposals, not approved scripts. Proposed IDs (`GAP-…`) are analysis
> labels only; they are not entries in the approved asset registry.
> Summary for review: [ASSET_BREADTH_REVIEW_SUMMARY.md](ASSET_BREADTH_REVIEW_SUMMARY.md).

## Tags

| Tag | Meaning |
|---|---|
| **[VERIFIED]** | Supported by a repository file, manifest, QC record or source artifact (path given) |
| **[RECOMMENDED]** | Suggested priority, procedure or design choice |
| **[UNCONFIRMED]** | Missing evidence, inference or assumption |
| **[USER DECISION]** | A creative or policy choice only the owner can make |

Gap classes used in the tables: **EXISTING APPROVED**, **EXISTING BUT UNCONFIRMED**, **NEW ASSET REQUIRED**,
**ENGINE/BUILDER GAP**, **STORY DECISION REQUIRED**, **NOT VERIFIED**.

## Sources inspected (read-only, 2026-12-04)

- Docs: `STUDIO/MASTER_CONTEXT.md`, `STUDIO/DOCUMENTATION/{PRODUCTION_PIPELINE,APPROVAL_RULES,CREATIVE_DIRECTION,WORKFLOW_DISCOVERY,NEW_ENVIRONMENT_PLAYBOOK,NEW_CHARACTER_PLAYBOOK}.md`,
  `STUDIO/APPROVED_ASSETS/ASSET_REGISTRY.md`, `STUDIO/EPISODES/EP001/EP001_PRODUCTION_PLAN.md`, `STUDIO/ENGINE/STAGE_6/STAGE6_REFERENCE.md`, `s6/STAGE6_LIMITATIONS.md`.
- Engine and builder: `s6/engine/stage6_episode_schema.json`, `s6/engine/stage6_scene_assembler.py`, `s5/stage5_environment_builder.py`,
  `s5/stage5_scene_config.json`, `s5/stage5_lexicon.json`.
- Libraries: `stage1_approved/clips.json`, `s2/stage2_presets.json`, `s3b/stage3b_expressions.json`.
- Story sources: the EP001 plan above; the engine fixtures `s6/proposals/EP001_PROPOSAL.md` ("Wellness Week") and
  `s6/fixtures/EP_BENCH/inputs/script.txt` are engineering tests, not studio scripts (EP001 plan, final note).
- Hashes: `python3 tools/verify.py` → `VERIFY PASS` before and after this work.

**Approval status of the two playbooks:** the owner approved them on 2026-12-04 (Q16 resolved). On `main` their banners still read
"proposed" until PR #4 (which records the approval) is merged.

---

## 1. Current asset and capability baseline

### 1.1 What exists

| Area | Inventory | Evidence |
|---|---|---|
| Character | Joe MC_01 v3 (T2) only | [VERIFIED] `frozen/mc01_v3_master.sha256` |
| Environments | Warm Studio **gym** and **office** (ENV_WARM_STUDIO_v1.0, locked) | [VERIFIED] `releases/ENV_WARM_STUDIO_v1.0_manifest.json` |
| Gym props | 3 treadmills, dumbbell rack, bench, plate tree, ball, kettlebells, 2 plants, "leg day" sign, 2 posters, wide mirror | [VERIFIED] `s5/stage5_scene_config.json` → `environments.gym.props` |
| Office props | desk (with monitor and laptop modelled on it), chair, bookshelf, plant, rug, "focus" poster; 1 window, 1 door, exterior backdrop | [VERIFIED] `stage5_scene_config.json` → `environments.office`; `g_desk` in `stage5_environment_builder.py` |
| Builder generators | 17: treadmill, dumbbell rack, weight bench, plate tree, ball, kettlebells, wall sign, poster, window, door, plant, mirror, ceiling light, desk, chair, bookshelf, rug | [VERIFIED] `def g_*` in `stage5_environment_builder.py` (19 assets are registered; the environment playbook's "19 generator types" wording should read 17 generators / 19 registered assets) |
| Stage 1 body clips (21) | IDLE_NEUTRAL / RELAXED / ATTENTIVE; SHIFT_LEFT / RIGHT / FORWARD / BACK; RETURN_NEUTRAL; LOOK_LEFT / RIGHT / UP / DOWN; HEAD_TILT; TORSO_TURN_LEFT / RIGHT; LOOK_RETURN_NEUTRAL; 5 combos incl. COMBO_WALK_HEAD, COMBO_WALK_TORSO | [VERIFIED] `stage1_approved/clips.json` |
| Stage 2 comedic presets (24) | ANGRY_BODY_LEAN, ANGRY_DISMISSIVE, COMEDY_ANTICIPATION, COMEDY_DOUBLE_TAKE, COMEDY_HOLD, COMEDY_RECOVERY, CONFUSED_LOOKAROUND, CONFUSED_SMALL, DISBELIEF_BACKOFF, DISBELIEF_HANDS_OUT, FRUSTRATED_HAND_DROP, FRUSTRATED_SIGH, REACTION_RECOVER, SARC_DISMISSIVE, SARC_PALMS_UP, SARC_SHRUG_FULL, SARC_SHRUG_SMALL, SHOCK_BACKOFF, SURPRISE_RECOIL, SURPRISE_SMALL, TALK_EXPLAIN_SMALL, TALK_EXPLAIN_TWO_HAND, TALK_INDICATE_LEFT, TALK_INDICATE_RIGHT (+ 5 combos) | [VERIFIED] `s2/stage2_presets.json`; approval label open (Q8) |
| Stage 3B face | 12 expressions (NEUTRAL, DEADPAN, SARCASTIC_SMIRK, CONFUSED, DISBELIEF, ANNOYED, ANGRY, SHOCKED, PANIC, AWKWARD, LAUGHING, DISGUSTED) + RELIEF end state; 6 transitions; 5 face-body combos | [VERIFIED] `s3b/stage3b_expressions.json`; approval label open (Q8) |
| Story lexicon (auto-staging) | actions: walk, stop, turn_leave, look, stare, think, shrug, laugh; emotions: confident, surprised, shocked, deadpan, confused, annoyed, panic, awkward, sarcastic | [VERIFIED] `s5/stage5_lexicon.json` |

### 1.2 Hard limits that shape every story

| Limit | Evidence |
|---|---|
| Stage 6 scenes accept only `environment: gym` or `office` | [VERIFIED] `stage6_episode_schema.json` (`enum: ["gym","office"]`); `stage6_scene_assembler.py` `RELEASE_SCENES` |
| An insert can only frame a prop that already exists in the locked scene (`inserts[].prop`); there is no way to add a new prop to an episode | [VERIFIED] schema `inserts`; `apply_inserts()`; the environment is never edited (schema `marks` note) |
| No full-screen graphics, fact cards or overlay module (only captions) | [VERIFIED] module list in `STAGE6_REFERENCE.md`; Q6 |
| No hand–prop interaction (typing, sitting, holding); no finger gestures; no hand-to-face; no backward stepping | [VERIFIED] `s6/STAGE6_LIMITATIONS.md`; `CREATIVE_DIRECTION.md` |
| One continuous take per scene; locations change only by hard cuts between scenes | [VERIFIED] `STAGE6_LIMITATIONS.md` |
| Narration 35–65 s; EP001 (87.43 s) fails without an exception | [VERIFIED] `STAGE6_REFERENCE.md`; Q1 |
| No music bundled; mixer assumes clean narration | [VERIFIED] `STAGE6_LIMITATIONS.md`; Q3 |
| Single character (Joe) throughout Stages 4.1–6 | [VERIFIED] `NEW_CHARACTER_PLAYBOOK.md` constraints section |
| Final render ≈ 53 s/frame on the cloud CPU | [VERIFIED] `tools/bench_reference/reference.json`; Q7 |

---

## 2. EP001: "What If Every Day Lasted 48 Hours?"

### 2.1 Missing source material

[VERIFIED] The repository holds only the seven-section outline and known facts (`EP001_PRODUCTION_PLAN.md`). Missing:

| Missing | Status |
|---|---|
| Approved script text | not in the repo or workspace (Q2) |
| Narration audio (≈ 87.43 s with BGM) | not in the repo or workspace; length unmeasured (Q2) |
| Earlier storyboard (timings "provisional") | not found (Q2) |
| Exact phrase anchors (question, announcement, satire punchline, calendar reveal) | "TBD from the approved script" (EP001 plan) |

So everything below about *what happens inside* each section is **[UNCONFIRMED]** or **[USER DECISION]**. Only the section order,
intents and the existing asset mapping are verified.

### 2.2 Scene-by-scene breakdown

| § | Beat (verified intent) | Location | Character | Props | Action / gesture | Face | Existing match | Gap class | Gate |
|---|---|---|---|---|---|---|---|---|---|
| 1 | The 48-hour question (hook) | [USER DECISION] office or gym; either works today | Joe | none required | [RECOMMENDED] LOOK_UP or HEAD_TILT, COMEDY_ANTICIPATION | CONFUSED or NEUTRAL→DISBELIEF (`TR_NEUTRAL_TO_DISBELIEF`) | all exist | **EXISTING APPROVED** (body/face labels: Q8) | storyboard |
| 2 | Planet explanation (fact segment) | [USER DECISION] fact card, or Joe in an existing room while the narrator explains | Joe (optional) | planet / diagram visual | LOOK_UP, TALK_EXPLAIN_SMALL (optional) | CONFUSED / DISBELIEF | none for the visual | **ENGINE/BUILDER GAP** (no graphics module) + **STORY DECISION REQUIRED** (graphic style, Q6) | graphics style + capability |
| 3 | Joe's optimism | office or gym | Joe | none required | [UNCONFIRMED] no body clip is named for optimism or excitement; nearest: COMEDY_ANTICIPATION, IDLE_ATTENTIVE, SHIFT_FORWARD | [UNCONFIRMED] no "happy/hopeful" expression; nearest: LAUGHING, SARCASTIC_SMIRK, RELIEF | partial | **EXISTING BUT UNCONFIRMED** (whether existing clips read as optimism; needs a preview) | preview review |
| 4 | Free-time montage (escalation of the fantasy) | [USER DECISION] gym only, or new leisure locations | Joe | depends on activities | walking (approved locomotion), LOOK_*; any sitting, lying, eating or holding needs new motion | LAUGHING, RELIEF | gym only | **STORY DECISION REQUIRED**; new locations = **NEW ASSET REQUIRED** + **ENGINE/BUILDER GAP** | location brief + playbook gates |
| 5 | Corporate announcement (turn) | office | Joe | announcement visual (memo, monitor screen or notice) | LOOK_*, SURPRISE_SMALL, COMEDY_DOUBLE_TAKE | SHOCKED / DISBELIEF | office monitor and poster exist, but without announcement content | **NEW ASSET REQUIRED** + **ENGINE/BUILDER GAP** (no way to add or change a prop in a locked scene) | candidate prop approval |
| 6 | Work-life balance satire | office | Joe | [UNCONFIRMED] none, unless the script names one | SARC_SHRUG_*, FRUSTRATED_SIGH, SARC_PALMS_UP | ANNOYED, SARCASTIC_SMIRK | all exist | **EXISTING APPROVED** (labels: Q8) | storyboard |
| 7 | Calendar betrayal + deadpan (payoff) | office | Joe | **calendar** (the payoff object) | LOOK at calendar → hold; prop insert of the calendar | `EXP_02_DEADPAN` (+ optional `TR_DEADPAN_TO_SMIRK`) | deadpan exists; calendar doesn't | **NEW ASSET REQUIRED** (calendar) + **ENGINE/BUILDER GAP** (episode prop placement; possibly a calendar generator) | candidate prop approval |

### 2.3 Montage location options (no choice made)

[USER DECISION] The storyboard doesn't specify montage locations, so these are options, not requirements:

| Option | What it needs | Cost |
|---|---|---|
| **M0: gym-only montage** (a few hard-cut gym scenes from different viewpoints) | nothing new | none; works with today's engine |
| **M1: + home living room** | new environment kit, Engine multi-environment support, new generators (sofa, TV, lamp…) | high; also the most reusable (see §4) |
| **M2: + café** | kit, engine support, counter / table / coffee-machine generators | high; lower reuse |
| **M3: + street or park** | outdoor kit, engine support, street generators; Stage 5 rooms are interior boxes, so outdoor scale is [UNCONFIRMED] | highest |

Any leisure activity shown *doing* something (sofa lounging, eating, sleeping, holding a phone) also needs new approved motion
and hand–prop support. Shown standing, walking and reacting, it doesn't.

### 2.4 EP001 blockers (in order)

1. **Script, narration and storyboard** missing (Q2). Nothing can be aligned or timed. [VERIFIED]
2. **Duration exception** (Q1), **SFX over BGM** (Q3), **captions** (Q5). [USER DECISION]
3. **Calendar prop** for the payoff: no prop exists, and the engine can't add one to the locked office. [VERIFIED]
4. **Planet explanation visual:** no graphics module and no graphics style (Q6), unless the beat is staged with Joe only. [VERIFIED] / [USER DECISION]
5. **Announcement visual:** same prop/graphic gap as the calendar, unless the story uses existing office items without new content. [USER DECISION]
6. **Montage locations:** blocking only if the owner chooses M1–M3. [USER DECISION]
7. **Render throughput:** ≈ 39 h for the final at 53 s/frame (Q7). [VERIFIED]

---

## 3. Ten sample "What if…" premises (proposals only)

**Format basis.** [VERIFIED] Tone and rules come from `CREATIVE_DIRECTION.md` (relatable situation, absurd development, sarcastic or
darkly funny reaction, clear twist and payoff; the narrator tells, Joe reacts; the joke lands on Joe at the punchline) and EP001's
seven-section structure. **[UNCONFIRMED]** EP001 is the only real studio story and its script isn't available, so this shared
structure is assumed: *question hook → fact or premise → Joe's hope → escalation → turn → payoff on Joe's face*. Target length
40–60 s (the normal target per the EP001 plan; engine gate 35–65 s).

All premises use **Joe only** and stage him standing, walking and reacting. Higher-cost needs are flagged, not hidden.

| # | Working title | Central question | Summary and payoff | Beats | Locations | Props | Actions / faces | Reuse | New needs |
|---|---|---|---|---|---|---|---|---|---|
| P1 | Thought Transparency | What if your boss could hear your thoughts? | A new policy makes thoughts audible at work; Joe trains a perfectly neutral mind. Payoff: the only thought left is the one he's trying not to think. | hook → policy → hope → practice → slip → deadpan | office | none needed | SARC_*, CONFUSED, `TR_SMIRK_TO_NEUTRAL`, DEADPAN | **uses the current library as-is** | none (optional notice prop) |
| P2 | Half-Gravity Gym | What if gravity dropped by half? | Facts about lighter gravity; Joe expects new personal records. Payoff: the weights got lighter too, so nothing changed. | hook → fact → hope → gym test → realisation → deadpan | gym | none needed | LOOK_UP, COMEDY_ANTICIPATION, DISBELIEF, DEADPAN | **uses the current library** if the fact is narrated over Joe; a fact card needs graphics | optional fact card |
| P3 | Ink Only | What if every email needed a handwritten signature? | Office returns to paper; Joe's inbox becomes a paper tower. Payoff: the tower needs his signature to be removed. | hook → rule → hope → escalation → twist → deadpan | office | paper stack, notice | FRUSTRATED_*, SARC_PALMS_UP; signing must be narrated (no holding) | office, clips | paper-stack prop, notice prop, episode prop placement |
| P4 | Sleep Savings | What if you could save up sleep like money? | Joe banks hours all week. Payoff: the bank charges a fee in naps. | hook → fact → hope → saving → statement → deadpan | **bedroom** | bed, lamp | lying down, waking: **new motion** | faces | bedroom kit, bed generator, lying motion: **high cost, defer** |
| P5 | Honest Battery | What if your phone lost battery every time you lied? | Joe's phone dies mid-conversation. Payoff: it was at 100% until he said "I'm fine". | hook → rule → hope → test → twist → deadpan | home living room or office | phone (on a surface), screen content | holding a phone = hand–prop interaction: **high cost**; narrated with an insert of the phone on a desk is cheaper | faces | phone prop, screen-content graphic, episode props |
| P6 | Monday Cancelled | What if Monday was cancelled forever? | The company abolishes Mondays; Joe celebrates. Payoff: Tuesday now has Monday's meetings plus its own. | hook → announcement → hope → week passes → calendar → deadpan | office | **calendar**, notice | COMEDY_ANTICIPATION, SURPRISE, DEADPAN | office, clips, **shares EP001's calendar** | calendar, notice, episode prop placement |
| P7 | Decaf Nation | What if coffee was banned at work? | The coffee machine is removed; Joe stays sharp anyway. Payoff: the machine had been decaf for years. | hook → ban → dread → adaptation → reveal → deadpan | office kitchen or café | coffee machine, counter, mug | standing reactions; drinking = hand–prop (narrate) | clips | kitchen or café kit, generators |
| P8 | Ten-Minute Red | What if traffic lights lasted ten minutes? | Joe waits at a crossing with growing patience. Payoff: it was a cycle-lane light; the pedestrian light was green all along. | hook → fact → patience → escalation → reveal → deadpan | **street crossing** | traffic light, crossing | IDLE_*, LOOK_*, FRUSTRATED_SIGH, DEADPAN (standing only) | clips | outdoor street kit, traffic-light generator, engine multi-environment |
| P9 | Earn Your Weekend | What if weekends had to be earned in steps? | A step quota unlocks Saturday; Joe walks everywhere. Payoff: treadmill steps don't count. | hook → rule → hope → walking → gym reveal → deadpan | gym (+ optional street) | step counter graphic | walking, LOOK_DOWN, DISBELIEF; walking *on* a treadmill is **not** supported | gym, locomotion | step-count graphic; walking on a treadmill would be new motion |
| P10 | Rated at Home | What if your home rated you every evening? | Joe's smart home scores his day. Payoff: the houseplant outscores him again. | hook → device → hope → scoring → plant score → deadpan | **home living room** | TV with score screen, sofa, plant | standing reactions; sitting on the sofa = **new motion** | plant, clips | living-room kit (sofa, TV, lamp generators), screen-content graphic, engine multi-environment |

---

## 4. Consolidated requirements matrix

Usage counts each premise once. "EP001" means used by EP001; "opt" means used only under one of EP001's options.

| Proposed ID | Type | Story / scene use | Existing match | Gap class | Reuse potential | Technical dependency | Priority | Approval required |
|---|---|---|---|---|---|---|---|---|
| GAP-SRC-EP001 | Other production dependency | EP001 script, narration, storyboard | none | NOT VERIFIED (Q2) | — | none | **A** | supply + script approval |
| GAP-DEC-EP001 | Other production dependency | Q1 duration, Q3 SFX/BGM, Q5 captions, Q7 render path | — | STORY DECISION REQUIRED | — | Q1 needs an engine-config exception | **A** | owner decisions |
| GAP-ENG-EPPROP | Engine capability | place an approved library prop into an episode scene without editing the locked environment | none (inserts only reuse existing props) | ENGINE/BUILDER GAP | EP001, P3, P5, P6, P7 (5) + most future stories | new Stage 6 version | **A/B** | engine design + fixture test |
| GAP-PROP-CALENDAR | Prop | EP001 §7 payoff; P6 | none | NEW ASSET REQUIRED | EP001 + 1; any date or time story | GAP-ENG-EPPROP; [VERIFIED] `g_wall_sign` renders only lines of text and `g_poster` a word plus shapes, so a calendar grid needs a new generator (builder version) unless a text-only sign is accepted [USER DECISION] | **A** | candidate prop approval |
| GAP-PROP-NOTICE | Prop (announcement notice / memo board) | EP001 §5; P1 (opt), P3, P6 | office poster (fixed "focus" art) | NEW ASSET REQUIRED | EP001 + 3 | GAP-ENG-EPPROP; [VERIFIED] `g_wall_sign` takes `lines`, `sizes`, `ink` and `board` colour, so a text notice needs only new parameters, no new generator | **A** | candidate prop approval |
| GAP-GFX-CARD | Engine capability + graphics style | EP001 §2 planet; P2, P9 (opt); fact segments in most "What if" stories | none | ENGINE/BUILDER GAP + STORY DECISION (Q6) | EP001 + 2, potentially most episodes | new Stage 6 compositing step; approved style | **A** (or bypass by story) | style approval + engine design |
| GAP-GFX-SCREEN | Graphic (screen content on the monitor, TV or phone) | EP001 §5 (opt), P5, P10 | office monitor exists but is blank | NEW ASSET REQUIRED | EP001 opt + 2 | GAP-ENG-EPPROP or a screen-texture capability [UNCONFIRMED] | B | candidate approval |
| GAP-ANIM-OPTIMISM | Animation + facial | EP001 §3; P2, P6, P9, P10 "hope" beats | COMEDY_ANTICIPATION, LAUGHING, RELIEF, SMIRK | EXISTING BUT UNCONFIRMED (fit for optimism) | EP001 + 4 | none if existing clips work; otherwise a Stage 2.1 clip batch (new library version) | **A** (preview test) / B (new clips) | preview review; batch approval if new |
| GAP-ENG-MULTIENV | Engine capability | any new location: EP001 M1–M3, P4, P5, P7, P8, P10 | none (gym/office enum) | ENGINE/BUILDER GAP | EP001 opt + 5 | new Stage 6 version | B | engine design + fixture test |
| GAP-BLD-GENERATORS | Builder generator | sofa, TV, lamp, side table (home); counter, café table, coffee machine (café/kitchen); traffic light, crossing, bench, street lamp (street); bed (bedroom); calendar (if needed) | 17 interior gym/office generators | ENGINE/BUILDER GAP | per kit | new builder version (5.1) | B (home set first) | generator previews |
| GAP-ENV-HOME | Environment kit (home living room) | EP001 M1; P5 (opt), P10 | none | NEW ASSET REQUIRED | EP001 opt + 2; generic "at home" stories | MULTIENV + GENERATORS | **B** (first kit) | playbook gates |
| GAP-ENV-STREET | Environment kit (street crossing) | EP001 M3; P8, P9 (opt) | none | NEW ASSET REQUIRED | EP001 opt + 2 | MULTIENV + GENERATORS; outdoor scale [UNCONFIRMED] in an interior-room builder | C | playbook gates |
| GAP-ENV-CAFE | Environment kit (café / office kitchen) | EP001 M2; P7 | none | NEW ASSET REQUIRED | EP001 opt + 1 | MULTIENV + GENERATORS | C | playbook gates |
| GAP-ENV-BEDROOM | Environment kit (bedroom) | P4 | none | NEW ASSET REQUIRED | 1 | MULTIENV + GENERATORS + lying motion | C (defer) | playbook gates |
| GAP-ANIM-SIT | Animation (sit, stand, seated idle) | EP001 montage (opt), P7, P10 (opt) | none | NEW ASSET REQUIRED + ENGINE/BUILDER GAP (contact with furniture) | EP001 opt + 2 | new motion library, IK/contact, staging | C | batch approval |
| GAP-ANIM-HANDPROP | Animation (holding, drinking, typing, signing) | P3, P5, P7 | none (and Joe has no finger bones) | ENGINE/BUILDER GAP | 3, but each story can narrate instead | rig limitation; a new rig version would break the protected-master rule | C (defer) | — |
| GAP-ANIM-LYING | Animation (lying down, sleeping, waking) | P4 | none | NEW ASSET REQUIRED | 1 | new motion + bed contact | C (defer) | batch approval |
| GAP-ANIM-TIRED | Animation (exhausted slump, no hand-to-face) | P4, EP001 §6 (opt), P3 (opt) | FRUSTRATED_SIGH, FRUSTRATED_HAND_DROP | EXISTING BUT UNCONFIRMED | 1–3 | Stage 2.1 batch if needed | C | batch approval |
| GAP-ANIM-WAIT | Animation (impatient waiting while standing) | P8, P9 (opt) | IDLE_*, SHIFT_*, FRUSTRATED_SIGH | EXISTING BUT UNCONFIRMED | 2 | none if existing clips work | C | preview review |
| GAP-ANIM-TREADMILL | Animation (walking on a moving treadmill) | P9 (opt) | none | NEW ASSET REQUIRED | 1 | new locomotion mode | C (defer) | batch approval |
| GAP-CHAR-MC02 | Character | none | — | **not required by any story analysed** | 0 | multi-character engine | **not recommended** | — |

---

## 5. Priority scoring

**Scale.** Value and cost are scored separately so an exciting but expensive item can't hide its cost.

| Factor | Scores |
|---|---|
| **V1 EP001 need** | 3 required · 1 option-only · 0 none |
| **V2 premise reuse** (of 10) | 0 none · 1 one · 2 two–three · 3 four+ |
| **V3 cross-format reuse** | 0 single gag · 1 some · 2 most "What if" stories |
| **V4 unlocks a bottleneck** | 0 · 1 · 2 (unblocks many items) |
| **C1 technical risk** | 0 low · 1 medium · 2 high |
| **C2 frozen change** | 0 none · 1 builder version · 2 engine version |
| **C3 QC / maintenance burden** | 0 low · 1 medium · 2 high |

**Net = V1+V2+V3+V4 − (C1+C2+C3).** [RECOMMENDED] Read net with the tier column: a negative net doesn't mean "skip" when it
unblocks EP001.

| Item | V1 | V2 | V3 | V4 | Value | C1 | C2 | C3 | Cost | Net | Tier |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GAP-SRC-EP001 (supply files) | 3 | 0 | 0 | 2 | 5 | 0 | 0 | 0 | 0 | **5** | EP001 blocker |
| GAP-ANIM-OPTIMISM (preview check of existing clips) | 3 | 3 | 1 | 0 | 7 | 0 | 0 | 0 | 0 | **7** | quick win |
| GAP-ENG-EPPROP | 3 | 3 | 2 | 2 | 10 | 1 | 2 | 1 | 4 | **6** | prerequisite |
| GAP-PROP-NOTICE | 3 | 2 | 1 | 0 | 6 | 0 | 0 | 1 | 1 | **5** | EP001 blocker (after EPPROP) |
| GAP-PROP-CALENDAR | 3 | 1 | 1 | 0 | 5 | 1 | 1 | 1 | 3 | **2** | EP001 blocker (after EPPROP) |
| GAP-GFX-CARD | 3 | 2 | 2 | 1 | 8 | 1 | 2 | 1 | 4 | **4** | EP001 blocker or story bypass |
| GAP-ENG-MULTIENV | 1 | 3 | 2 | 2 | 8 | 1 | 2 | 1 | 4 | **4** | prerequisite |
| GAP-BLD-GENERATORS (home set) | 1 | 2 | 1 | 1 | 5 | 1 | 1 | 1 | 3 | **2** | prerequisite |
| GAP-ENV-HOME | 1 | 2 | 2 | 0 | 5 | 1 | 1 | 2 | 4 | **1** | first kit |
| GAP-GFX-SCREEN | 1 | 2 | 1 | 0 | 4 | 1 | 2 | 1 | 4 | **0** | later |
| GAP-ENV-STREET | 1 | 2 | 1 | 0 | 4 | 2 | 1 | 2 | 5 | **−1** | defer |
| GAP-ENV-CAFE | 1 | 1 | 1 | 0 | 3 | 1 | 1 | 2 | 4 | **−1** | defer |
| GAP-ANIM-SIT | 1 | 2 | 2 | 0 | 5 | 2 | 2 | 2 | 6 | **−1** | defer |
| GAP-ANIM-WAIT / TIRED (check existing) | 0 | 2 | 1 | 0 | 3 | 0 | 0 | 0 | 0 | **3** | quick win (preview) |
| GAP-ANIM-HANDPROP | 0 | 2 | 2 | 0 | 4 | 2 | 2 | 2 | 6 | **−2** | defer |
| GAP-ENV-BEDROOM + LYING | 0 | 1 | 0 | 0 | 1 | 2 | 2 | 2 | 6 | **−5** | defer |
| GAP-ANIM-TREADMILL | 0 | 1 | 0 | 0 | 1 | 2 | 1 | 1 | 4 | **−3** | defer |
| GAP-CHAR-MC02 | 0 | 0 | 0 | 0 | 0 | 2 | 2 | 2 | 6 | **−6** | not justified |

[UNCONFIRMED] All cost scores are estimates. Engine-version items are scored as costly because they need their own design, QA and
approval, not because their size is known.

### 5.1 Grouped results

1. **EP001 blockers:** source files (Q2); decisions Q1/Q3/Q5/Q7; calendar and announcement props (both needing GAP-ENG-EPPROP); the planet visual (GAP-GFX-CARD or a story bypass).
2. **High-reuse gaps:** GAP-ENG-EPPROP, GAP-GFX-CARD, GAP-ENG-MULTIENV, GAP-PROP-NOTICE, GAP-ANIM-OPTIMISM.
3. **Engine and builder prerequisites (none approved):** episode prop placement, fact-card compositing, multi-environment loading, builder 5.1 generators.
4. **Low-risk quick wins:** preview-testing existing clips for optimism, waiting and tired beats; staging EP001's montage gym-only (M0) if the owner accepts it.
5. **High-cost or low-reuse, defer:** bedroom and lying, sitting, hand–prop interaction, treadmill walking, street and café kits, MC_02.
6. **Stories that work with today's library:** **P1** fully; **P2** with the fact narrated over Joe. P3 and P6 become possible once episode props exist.

---

## 6. Minimum viable expansion (recommendation)

### A. Needed before EP001 production can continue

| Item | Story need | Reuse | Current gap | Gate | Builder/engine | If deferred |
|---|---|---|---|---|---|---|
| EP001 script, narration, storyboard (Q2) | all of EP001 | — | files missing | script approval → storyboard approval | no | EP001 can't start |
| Decisions Q1, Q3, Q5, Q7 | all of EP001 | — | undecided | owner decisions; Q1 needs an approved engine-config exception | Q1 yes (config) | EP001 fails at INPUT_VALIDATION; mix and captions undefined |
| Montage scope (M0 vs M1–M3) | §4 | — | not specified | [USER DECISION] | only for M1–M3 | choosing M0 removes all location work from EP001 |
| Calendar prop (GAP-PROP-CALENDAR) | §7 payoff | P6 + date stories | no prop, no way to place one | candidate prop approval | **yes**: GAP-ENG-EPPROP; a calendar-grid generator (builder version) unless a text-only sign is accepted | payoff can't be shown; only narrated |
| Announcement visual (GAP-PROP-NOTICE) | §5 | P1, P3, P6 | no content; no placement | candidate prop approval | **yes**: GAP-ENG-EPPROP | turn is narration-only over the existing office |
| Planet visual (GAP-GFX-CARD) **or** a story bypass | §2 | P2, P9 + most fact segments | no graphics module or style | graphics style (Q6) + engine design | **yes** (unless bypassed) | stage §2 with Joe looking up while the narrator explains |
| Optimism read check (GAP-ANIM-OPTIMISM) | §3 | P2, P6, P9, P10 | fit unconfirmed | preview review | no | risk of a flat §3 |

### B. Needed for a small repeatable first batch (P1, P2, P3, P6 + EP001)

| Item | Story need | Reuse | Gate | Dependency | If deferred |
|---|---|---|---|---|---|
| GAP-ENG-EPPROP + a small locked prop library (calendar, notice, paper stack) | EP001, P3, P6 | 5+ | engine design; prop-library release | engine version | stories stay limited to existing gym/office props |
| GAP-GFX-CARD + one approved card style | EP001, P2, P9 | most stories | style + engine design | engine version | fact segments narrated over Joe only |
| Stage 2.1 clip batch **only if** previews show gaps (optimism, waiting, tired) | EP001 §3, P2, P6, P8, P9 | 4+ | batch approval from a contact sheet | new library version (no engine change) | rely on existing clips |

### C. Useful later, not needed now

| Item | Why it can wait | Dependency |
|---|---|---|
| GAP-ENG-MULTIENV + first kit **GAP-ENV-HOME** (with builder 5.1 home generators) | highest-reuse new location, but EP001 can run gym-only (M0) and P1–P3, P6 need no new location | engine + builder versions; playbook gates |
| Street, café, bedroom kits | 1–2 premises each; outdoor scale unproven | as above |
| Sitting, lying, hand–prop, treadmill motion | high risk and cost; stories can narrate these actions | new motion libraries; hand–prop is limited by the rig (no fingers) |
| **New character (MC_02): not recommended.** No analysed story requires a second on-screen character; every premise works with Joe alone. If one is ever needed, it must follow NEW_CHARACTER_PLAYBOOK, and every clip it uses must be validated on it. Joe's clips and limits don't transfer automatically. | multi-character engine + full character pipeline |

---

## 7. Assumptions and unresolved decisions

| # | Item | Tag |
|---|---|---|
| 1 | EP001's in-section content (actions, props beyond calendar and announcement, montage activities) is inferred from the outline only. | [UNCONFIRMED] |
| 2 | The shared story structure used for P1–P10 is assumed from EP001's outline and CREATIVE_DIRECTION. | [UNCONFIRMED] |
| 3 | A text notice fits the existing `g_wall_sign` generator ([VERIFIED] `stage5_environment_builder.py`). A calendar grid doesn't fit either generator ([VERIFIED]); whether a text-only calendar sign would read as the payoff is a story and preview question. | [USER DECISION] |
| 4 | Whether existing clips read as optimism, impatience or tiredness: needs a preview. | [UNCONFIRMED] |
| 5 | Whether outdoor locations fit the Stage 5 room-based builder. | [UNCONFIRMED] |
| 6 | Montage scope M0–M3; graphics style (Q6); Q1, Q3, Q5, Q7. | [USER DECISION] |
| 7 | Stage 2 and 3B approval labels (Q8): treated as usable per the owner's later briefs, labels still open. | [USER DECISION] |
| 8 | Q13–Q15 remain open; this analysis found no new evidence that resolves them. Q16 is resolved (owner approval, 2026-12-04). | [VERIFIED] |
| 9 | Observation: `stage1_approved/__pycache__/ub_lib.cpython-313.pyc` (2026-11-21) sits inside a frozen folder but isn't listed in `frozen/stage1_approved.sha256`. It doesn't affect any hash; left untouched. Similar to Q12. | [VERIFIED] presence · [UNCONFIRMED] origin |
| 10 | Proposed Engine 6.1, Builder 5.1, prop library, card style and kits are dependencies under consideration, not approved plans. | [RECOMMENDED] |

## Cross-references

[EP001_PRODUCTION_PLAN.md](../EPISODES/EP001/EP001_PRODUCTION_PLAN.md) · [NEW_ENVIRONMENT_PLAYBOOK.md](NEW_ENVIRONMENT_PLAYBOOK.md) ·
[NEW_CHARACTER_PLAYBOOK.md](NEW_CHARACTER_PLAYBOOK.md) · [WORKFLOW_DISCOVERY.md](WORKFLOW_DISCOVERY.md) · [CREATIVE_DIRECTION.md](CREATIVE_DIRECTION.md) ·
[STAGE6_REFERENCE.md](../ENGINE/STAGE_6/STAGE6_REFERENCE.md) · [ASSET_REGISTRY.md](../APPROVED_ASSETS/ASSET_REGISTRY.md)

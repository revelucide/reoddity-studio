# EP001 — "What If Every Day Lasted 48 Hours?" · Production Plan

**Status:** planning. **No production has started. The narration has not been inspected or aligned:** the file isn't in the cloud workspace, and your PC was not connected on 2026-12-02.

## Known facts (from your brief)
| Fact | Value |
|---|---|
| Title | What If Every Day Lasted 48 Hours? |
| Final narration | supplied by you, **already includes BGM**, about **87.43 s** (this length is from your brief, not measured) |
| Length policy | an **intentional extended pilot**, not a violation of the 40–60 s target. Do **not** shorten or speed up the narration without approval |
| Music | already in the narration. **Do not add a second copy of the BGM** |
| Central payoff | the final calendar betrayal and Joe's deadpan reaction |
| Earlier storyboard timings | **provisional only.** Final shot timing must come from the real audio |

## Story sections (order fixed; timings TBD from the audio)
| # | Section | Intent | Timing |
|---|---|---|---|
| 1 | The 48-hour question | hook | TBD |
| 2 | Planet explanation | interesting-fact segment | TBD |
| 3 | Joe's optimism | character intention | TBD |
| 4 | Free-time montage | escalation of the fantasy | TBD |
| 5 | Corporate announcement | turn | TBD |
| 6 | Work-life balance satire | comedic escalation | TBD |
| 7 | Final calendar betrayal + deadpan reaction | **central payoff** | TBD |

## Narration and alignment requirements
1. **Inspect the audio file:** decode, measure duration (confirm 87.43 s), channels, sample rate, loudness, music level under the voice.
2. **Align:** run the Stage 4.1 real-voice aligner (phrase level for every phrase). The real audio is the only timing authority.
3. **Validate the important spoken anchors** (word level), at minimum:
   - the question in §1
   - the corporate announcement line in §5
   - the satire punchline(s) in §6
   - the calendar reveal and final punchline in §7

   The exact words are TBD from the approved script.
4. **Expect music to lower automatic validation.** The aligner validated about 19% of words on clean real voice. Plan for a review sheet and a corrections file. **The final release is refused while mandatory anchors are unverified.**
5. **No lip-sync.** Joe reacts with face and body.

## Asset mapping (approved assets first)
| Need | Approved asset | Status |
|---|---|---|
| Joe | MC_01 v3 (T2) + Stage 1, Stage 2 and Stage 3B libraries | ✅ available |
| Deadpan payoff | `EXP_02_DEADPAN` (+ `TR_DEADPAN_TO_SMIRK` if wanted) | ✅ available |
| Optimism / surprise / disbelief beats | Stage 3B: DISBELIEF, SHOCKED, LAUGHING, SARCASTIC_SMIRK; Stage 2 sarcasm, disbelief and comedy-timing clips | ✅ available |
| Office (corporate announcement, work-life satire, calendar) | Warm Studio office | ✅ available (locked) |
| Free-time montage locations | Warm Studio gym (other leisure settings don't exist) | ⚠️ partial. Any new location is a new candidate |
| Planet explanation visuals (fact card, diagram, planet) | **none** | ❌ missing. Needs an approved graphics style (Q6) |
| Calendar prop (the payoff object) | **none** in the office set | ❌ missing. Needs an episode-local candidate prop and approval |
| "Corporate announcement" visual (memo, screen or poster) | office monitor/poster exist, but no announcement graphic | ⚠️ needs a candidate graphic |
| Captions | Stage 6 caption system | ⚠️ decision needed (Q5) |
| SFX | Stage 6 synthesised structural cues | ⚠️ decision needed over the existing BGM (Q3) |

This mapping is **proposed**, not a storyboard. Storyboard approval comes first.

**Montage locations (note, 2026-12-04):** the current free-time montage needs additional location options beyond the approved
Warm Studio gym. Any new environment must go through the documented candidate and approval pipeline
([NEW_ENVIRONMENT_PLAYBOOK.md](../../DOCUMENTATION/NEW_ENVIRONMENT_PLAYBOOK.md), approved 2026-12-04). Do not silently create or promote a new
environment during episode production. Stage 6 currently loads only the Warm Studio gym and office, so a new location also needs an
approved engine version before EP001 can use it.

## Engine compatibility issues found (no engine change made)
- **Duration gate:** Stage 6 INPUT_VALIDATION and NARRATION_ALIGNMENT reject narration outside 35–65 s. EP001 (87.43 s) **will fail** until you authorise a per-episode duration exception (Q1).
- **Music in the narration:** the mixer correlates narration against the mix and normalises to −14 LUFS. With BGM already present, sound-effect levels and the loudness target need your decision (Q3). The mixer must not add music (Stage 6 default `music: false`).
- **Render cost:** about 2,623 frames. Tier A preview is about 4–5 h; native 1080×1920 is about 30 h on the cloud CPU (measured rates). Rendering decision: Q7.
- **Scenes:** Stage 6 needs one continuous take per scene and declared cuts between them. A montage (§4) maps to several short scenes or same-location cuts.

## Workflow for EP001 (see PRODUCTION_PIPELINE)
1. Script approval (confirm the final script text)
2. Narration inspection
3. Alignment + anchor validation
4. Storyboard (timings from the audio) → **your approval**
5. Asset mapping
6. Missing assets (calendar, planet graphics, announcement graphic) as candidates → **your approval**
7. Scenes and shots
8. Animation tests
9. Representative shot review → **you**
10. Full preview → **you**
11. QC
12. Final render approval → **you**

## Folders
| Folder | For | Now |
|---|---|---|
| `AUDIO/` | narration (as supplied, never edited), inspection report, alignment | empty: awaiting file |
| `STORYBOARD/` | storyboard derived from the real audio timings | empty |
| `GRAPHICS/` | candidate fact cards, planet visuals, announcement graphic | empty: no approved style |
| `SCENES/` | links to engine scene files (`s6/episodes/EP001/`) | empty |
| `RENDERS/` | previews and finals (final MP4s are also saved to `C:\Users\Godwin\Videos\RENDERS` on the GTX 1660 Super desktop, per your 2026-12-15 decision) | empty |
| `QC/` | QC reports | empty |

**Note:** the earlier "Wellness Week" proposal (removed 2026-12-25, still in git history) was an engine test proposal. It is **not** this EP001 and is superseded by it.

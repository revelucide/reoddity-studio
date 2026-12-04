# Asset Breadth Review Summary

> **Status: PROPOSED, for owner review (2026-12-04).** Documentation only. Nothing here is approved. Details, evidence and scoring:
> [ASSET_BREADTH_GAP_ANALYSIS.md](ASSET_BREADTH_GAP_ANALYSIS.md). Tags: [VERIFIED] (file cited there), [RECOMMENDED], [UNCONFIRMED], [USER DECISION].

## Executive summary

- **EP001 is blocked first by missing source files, not by assets.** The script, narration and storyboard aren't in the repository
  or workspace (Q2). [VERIFIED]
- **The biggest asset gap is a capability, not a model.** Stage 6 can't add any prop to the locked rooms (inserts can only frame
  props that already exist), can't show a fact card, and can load only the gym and office. [VERIFIED] So even a simple calendar
  needs an approved engine change first.
- **No story analysed needs a second character.** All 10 sample premises and EP001 work with Joe alone. MC_02 is not recommended now. [RECOMMENDED]
- **Two premises already work with today's library** (P1 "Thought Transparency", P2 "Half-Gravity Gym"), and two more (P3, P6) need
  only the episode-prop capability plus simple props. [RECOMMENDED, from the analysis]
- **New locations aren't needed for EP001 if its montage stays in the gym** (option M0). [USER DECISION]

## Highest-priority blockers (EP001)

| # | Blocker | Type |
|---|---|---|
| 1 | Script, narration (~87.43 s) and storyboard missing (Q2) | source material |
| 2 | Duration exception (Q1), SFX over the BGM (Q3), captions (Q5), render path (Q7) | owner decisions |
| 3 | Calendar for the payoff: no prop, and no way to add one to the locked office | new prop + engine capability |
| 4 | Announcement visual: same gap (a text notice fits the existing wall-sign generator) | new prop + engine capability |
| 5 | Planet explanation visual: no graphics module or approved style (Q6), unless staged with Joe only | engine capability + style, or story choice |
| 6 | Montage locations: only if you choose anything beyond the gym | story choice |

## Assets already available

Joe MC_01 v3 (T2); Warm Studio gym and office with their props (desk with monitor and laptop, chair, bookshelf, treadmills,
weights, mirror, posters, sign); 21 Stage 1 clips; 24 Stage 2 presets + 5 combos; 12 Stage 3B expressions + RELIEF, 6 transitions,
5 face-body combos; approved walking with foot-lock; captions; synthesised SFX. [VERIFIED] (Stage 2/3B approval labels: Q8.)
EP001 §1 (question), §6 (satire) and the §7 deadpan are fully covered by these.

## Most reusable gaps

| Rank | Gap | Used by |
|---|---|---|
| 1 | **Episode prop placement** (engine): put an approved library prop into a scene without editing the locked room | EP001 + P3, P5, P6, P7 |
| 2 | **Fact-card graphics** (engine + style) | EP001 §2 + P2, P9; most "What if" fact segments |
| 3 | **Notice / announcement prop** | EP001 §5 + P1, P3, P6 |
| 4 | **Optimism / hope beat**: check whether existing clips read right; add a small clip batch only if not | EP001 §3 + P2, P6, P9, P10 |
| 5 | **Multi-environment loading** (engine) + a first **home living-room kit** | EP001 (option) + P5, P10 and any "at home" story |

## Engine and builder dependencies (none approved)

| Dependency | Unlocks |
|---|---|
| Stage 6 episode prop placement | calendar, notice, paper stack, any future prop |
| Stage 6 fact-card compositing + an approved card style (Q6) | fact segments |
| Stage 6 multi-environment loading | every new location |
| Builder 5.1 generators (calendar grid; sofa, TV, lamp for a home kit) | calendar grid; home kit |
| Sitting, lying, hand–prop and treadmill motion | deferred: high cost, few stories; hand–prop is limited by the rig (no fingers) |

## What I need you to approve or decide next

1. **Supply EP001's script, narration audio and earlier storyboard**, or confirm where they are (Q2).
2. **Decide Q1, Q3, Q5, Q7** for EP001.
3. **Choose the montage scope:** M0 gym-only (no new assets) or M1–M3 (new locations, much later).
4. **Choose how §2 (planet) is shown:** a fact card (needs a style and an engine change) or Joe-only staging (works today).
5. **Calendar look:** a real calendar grid (new generator) or a text-only sign (existing generator).
6. **Accept or reject this analysis**, including the recommendation *not* to build MC_02 now.

## Recommended next step

[RECOMMENDED] Once the EP001 files and decisions are in: write a **design proposal (documentation only) for the Stage 6
episode-prop capability**, because it unblocks EP001's calendar and announcement and three of the sample premises. At the same time,
run a short **preview check of existing clips for EP001's optimism beat**, which costs nothing to build. Location kits, the fact-card
engine change and new clip batches follow in that order only after your approval.

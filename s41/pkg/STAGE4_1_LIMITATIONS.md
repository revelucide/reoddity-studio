# MC_01 Stage 4.1 — Limitations

Stage 4.0 (approved) is frozen and unchanged (`frozen/stage4_approved.sha256`: 24 files verified; v4.0 still re-plans its approved plan byte-for-byte). Everything below is new in 4.1.

**The demo narration is still synthetic.** The "Gym Day" fixture (espeak-ng, labelled TEST) is kept bit-exact as a test fixture; its timing is exact for that audio only. No user narration was supplied, so no real-voice demo exists yet.

**Real-narration word timing: validated only where it can be proven.**
- **Method.** `force` mode uses three independent signals:
  - PocketSphinx HMM forced alignment (CMU en-us model, local, free)
  - acoustic-onset refinement (the energy rise, including weak fricatives)
  - an independent MFCC-DTW cross-check against an espeak rendering

  A word is `aligned-validated` only if all three agree and the onset is clear (≥ 16 dB rise).
- **Real-voice test.** 6 real speakers from the Free Spoken Digit Dataset, spliced with exact ground truth (138 words):
  - Validated anchors: max error 0.053 s, 100 % within 2 frames, **0 bad anchors passed**.
  - Coverage is low: only 19 % of words validate (0 of 36 emphasis words in this test). In practice, **most punchline anchors will need a one-click check** via the review sheet and corrections file.
  - Unvalidated words still have a median error of 0.03 s, but their tail reaches 0.34 s. That is why they never drive a punchline.
- **Test limits.** The ground truth is isolated words spliced together, which is cleaner than connected speech. A proper connected-speech benchmark with hand-labelled real narration is still to do. Best source: a recording of *your* narrator with 10–20 hand-marked words.
- **On the robotic espeak voice,** the HMM is unreliable (0/42 validated). The system correctly flags every word and falls back. This does not affect the synthetic path, which uses exact synthesis timing.
- **Policy.**
  - Uncertain anchors fall back to the phrase onset and are flagged in `timing_flags`.
  - Strict mode refuses to plan.
  - A corrections file restores word-level sync. The QA run shows 8 flags → 0 flags after corrections.

**Locomotion continuity has a cost.** v4.1 plays one contiguous window of the approved take (frames 232–438), so there are no hidden world-space jumps. The trade-off is that the walk-in now includes the take's 120° direction change (covered by an establishing pan from a fixed camera position). The walk path is whatever the approved take contains.

Custom paths, exits and walk-aways still need an approved locomotion extension, which is planned for Stage 5 and needs approval. The turn on "turned around" is still only the approved 90° left turn.

**Camera readability was changed by framing only.** The resolver made two changes:
- The walk-in smirk was unreadable in the side-on tracking shot. That shot was rotated to a 3/4 front track (25° off his face), so it is no longer strictly "lateral".
- The final smirk was 146 px in profile. A cut at 40° on the turn now shows it at 155 px for 3.0 s with both hands in frame.

The brief awkward bridge expression (0.5 s) is classed as transitional: it is reported, not enforced. Close-ups crop the arms at mid-forearm or upper arm by design, never at a joint.

**Storytelling.** The planner now works from rules alone (no per-beat direction file). It scores gestures, keeps protected stillness and penalises repeats. The rules (tags, energy targets, thresholds) are data and will need tuning on more stories; only the demo and one stress story have been tested.

**Unchanged from v4.0:**
- Workbench preview render at 540×960
- props are not exported to GLB
- no lip-sync
- no full-episode automation
- local-PC render optimisation stays in the backlog

# Stage 6 — QA Report (Automated Multi-Scene Episode Engine)

**Status: engine built and validated on engineering fixtures. Stopped at the input gate.**
- **No episode has been accepted.** The approved script and your real narration have not been supplied.
- **Gates G (full technical preview) and H (review package) were exercised on the fixture.**
- **Gates I and J (native final, final release QC) have not run.**

## Gates
| Gate | Result | Evidence |
|---|---|---|
| A — release verification | **PASS** | All 7 frozen manifests OK. ENV_WARM_STUDIO_v1.0: 983/983 files match. Approved engine code hashed (`STAGE6_MASTER_HASH_CHECK.json`) |
| B — episode architecture | **PASS** | Schema-validated `episode.json`, episode isolation, 14-stage restartable state machine, dependency keys. Recovery tests R1–R8 (`STAGE6_RECOVERY_TEST_REPORT.md`) |
| C — multi-scene assembly | **PASS** | Office → gym → office from episode-local staging copies of the locked release (53 gym textures relinked, 0 missing). Look signature equals the locked release in every scene: lights, world, render, colour management, compositor, materials |
| D — timing & narration | **Partial (fixture)** | Stage 4.1 synth timing; 5/5 mandatory anchors are `exact-synthetic`. **Real-voice alignment is not tested**: no narration supplied |
| E — character & camera | **PASS (fixture)** | 3/3 takes pass the approved locomotion checks. Hip-step max 0.037 m (no jumps). Facial limits held: jaw 0.40 sustained / 0.497 accent, blinks ≤ 0.233 s, gaze in range. Head in frame 100%. No stray frames, no shots shorter than 0.6 s |
| F — editing pipeline | **PASS (fixture)** | Timeline 1,353 frames (45.1 s), 2 declared cuts. 6 structure-driven sound effects. 31 caption groups, word-timed, markup valid, lines within width |
| G — full technical preview | **PASS (fixture)** | `MC01_STAGE6_EP000_FIXTURE_Preview.mp4`: 540×960, 30 fps, H.264, AAC stereo 48 kHz, 1,353 frames, no black frames, no flicker, decodes cleanly. Audio −14.4 LUFS, −1.5 dBTP, narration correlation 0.981 |
| H — preview review | **Blocked by design** | The fixture can't be approved (unapproved script, synthetic narration) |
| I / J — native final, release QC | **Not run** | Needs an approved EP001 preview |

## Defects found and fixed during validation
- **Caught by automated checks:**
  - Two walking takes over the stance-float envelope (fixed by restaging)
  - Insert sightline blocked
  - 0.05 s sliver shots
  - A one-frame stray camera at an insert boundary
  - Missing character textures after copying the compile file (Joe rendered magenta)
  - Stale per-scene cache keys
  - Out-of-memory kill in long renders
- **Caught only by visual review (QC then extended to catch them):**
  - Broken caption markup: raw `\N`, raw colour tags, overflowing lines. Caption QC now parses the markup and measures every line.
  - The payoff line was played in profile, because the repair that fixed the turn-in-place float made Joe turn away from camera. The final facing was removed.

## Additional validation
- **Determinism:** a full rebuild in a separate episode gives identical timing, beats, plans and walking paths. Evaluated poses are identical on all three takes. Only Blender file metadata differs.
- **New script without code changes:** EP000_ALT (gym → office, different text) passes stages 1–8. The duration gate correctly rejected the first, 33.8 s, version.
- **Cache efficiency:** after engine updates, 603 rendered frames were reused through content keys.

## What QC does not judge
Whether the story is funny, and the overall acting taste. Representative frames from every shot, every transition and every punchline were reviewed by eye (see the contact sheet). Your review of a real-voice preview is still the acceptance step.

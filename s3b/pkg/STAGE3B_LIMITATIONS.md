# MC_01 Stage 3B — Limitations, repairs and honest status

## 1. Status per expression
| Expression | Status |
|---|---|
| Neutral, Deadpan, Confused, Disbelief, Angry, Shocked, Panic, Laughing | **Pass**: clean deformation, readable at medium close-up on a phone |
| Sarcastic smirk, Annoyed, Awkward, Disgusted | **Pass with a staging condition**: clean deformation, but subtle as a still at phone size. They read through motion (glance, eye-roll, timing) in close-ups, or need Stage 2 body support in wider shots |
| None | **Unsupported**: no expression is marked unsupported |

**Framing rule for production:** facial expressions need medium-close-up or tighter framing. At waist-up framing on a phone, Joe's face is about 30 px tall and no expression is readable. There, the Stage 2 body acting has to carry the emotion.

## 2. Inherited limitations, enforced in code
| Limitation | How it's enforced |
|---|---|
| **Blink** | Quick blinks only (0.10 s close / 0.17 s open; deadpan's slow blink is 0.13 / 0.22). Full closure never lasts more than 3 frames. The 3A fold limitation shows up only in those frames (up to 25 folded lid triangles for 1–3 frames). |
| **Jaw** | Capped at **0.4** sustained and **0.5** for short emphatic accents (≤ 0.5 s; only `SHOCKED`). Inner-lip faceting becomes visible from about 0.6, so the 3A full-open range is not used. Open-mouth reads come from `LIPS_PART`. |
| **Gaze** | Clamped to the tested ±16° / +10° / −12°. Eye-cap rim stays hidden. |

## 3. Remaining measured non-visible artifacts
- **Under the chin and at the mouth corners:** up to 13 folded triangles in shocked (17 in the surprise combo), 7–8 in panic, 5 in laughing and 2 in disbelief, from `JAW_OPEN`. They are sub-millimetre and not visible in front, 3/4 or low under-chin close-ups (`qa/visual/`).
- **Lid integrity:** at most 2 lid vertices pass 0.3 mm inside the eye sphere. Not visible.

## 4. Repairs made (one targeted repair each, then retested)
| Found by | Problem | Repair | Result |
|---|---|---|---|
| New-key check | Squint folded 2 triangles; a 35% blink used as "heavy lids" folded and entered the eye | Dedicated `LID_DROOP` key (upper lid only); squint lower-lid rotation 13° → 10° | 0 folds |
| New-key check | Stretch, sneer, lip-press, inner-brow and shift keys too weak to read | Amplitudes raised within the measured strain headroom | readable, ≤ 35% stretch |
| Deformation QA | Visible folds in shocked, laughing, panic and disbelief, traced by ablation entirely to `JAW_OPEN` (under the chin and at the corners) | Jaw fall-off re-shaped (under-chin follows the chin and fades toward the throat; softened corners) | partial (23 → 20 at jaw 0.6) → **fallback:** jaw capped (above) |
| Visual check | Faceted inner lower lip at jaw 0.6–0.92 | Fallback: sustained 0.4 / emphatic 0.7 | faceting still visible at shock's 0.67 peak → shock repair: emphatic 0.5 → **not visible** |
| Deformation QA | Lid vertices inside the eye during *partial* blinks (morphs move in straight lines, lids should follow an arc) | Two-step arc blink: new `BLINK_HALF` key, driven rest → half → full | deviation about 0.1 mm |
| Deformation QA | Lid folds when a blink fired during wide eyes or droop | Blink layer overrides lid-shape keys while firing (fade 3× the blink amount) | 0 lid folds |
| Readability check | 6 presets unreadable at phone size | Stronger, more contrasting key mixes; extended morph range (×1.4 brow/mouth translation keys, ×1.2 smile) | 8 clear, 4 moderate (see §1) |
| GLB check | Weights above 1.0 clamped by Blender (slider range and the glTF importer) | Range moved into the 3B morphs; all weights 0–1 | GLB error 0.0, playback 0.0005 mm |
| Deformation QA | Deadpan lid droop at 0.92 folded 3–5 lid triangles | Droop key 13° → 11.5° | still 5 at 0.92 → **fallback:** droop capped at 0.8 → **0 folds** |

## 5. What changed versus the 3A candidate
- **3A file** (`MC01_v3_FACE_CANDIDATE_s3a.blend`): unchanged and hash-frozen.
- **3B candidate:** adds 19 morph targets, for 34 total:
  - Face: `BLINK_HALF_L/R`, `SQUINT_L/R`, `WIDE_L/R`, `LID_DROOP_L/R`, `BROW_INNER_UP_L/R`, `MOUTH_FROWN_L/R`, `MOUTH_STRETCH_L/R`, `SNEER_L/R`, `MOUTH_SHIFT_L/R`, `LIP_PRESS`
- **Changed in 3B, documented:**
  - `JAW_OPEN` uses the re-shaped fall-off.
  - `BROW_UP/DOWN` and `SMILE` carry ×1.4 / ×1.2 range, so weights never exceed 1.0.
- **Unchanged:** mesh, weights, skeleton, UVs and materials are identical to MC_01 v3.

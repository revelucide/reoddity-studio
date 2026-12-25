# Story and Pacing (standing workflow)

**Status:** added 2026-12-25 on the owner's request to study a Zack D Films style skill and use its principles to improve the studio.
**Source:** [zack-d-films-ai-video-generator](https://github.com/Anil-matcha/zack-d-films-ai-video-generator) at `24fe4cc`, a third-party skill. It isn't by Zack D Films, and its retention claims cite no data. We use the ideas as planning aids, not as proven numbers. No text or code was copied.

[CAMERA_DIRECTION.md](CAMERA_DIRECTION.md) decides *how* a shot is filmed. This page decides *what the viewer is waiting to find out* and *when they get something new*. Do it first; it takes one page.

## The five rules
1. **Open a question in the first 3 seconds.** The first picture already shows the odd thing, and the first line makes the viewer ask why. No intro, no establishing shot without a problem in it.
2. **Always leave one question open.** Before one is answered, the next has opened. The last answer is the punchline. When it lands, end quickly.
3. **Give the viewer something new at least every 4 seconds.** A cut counts only if it shows a new fact. A reveal, a prop change or a reaction inside one shot counts too. A longer hold is fine when it is the joke or the feeling: write the reason down.
4. **Pair the wide with the cause.** Show who and where, then cut to the exact thing that makes it happen: the loose lace, the digit changing, the hand on the stems. Don't show the same size of picture three times in a row.
5. **Hit once, on the word.** One short push of 8 to 14 frames on the key word, at most one per scene. If everything is emphasised, nothing is.

## The beat map
Write `s6/episodes/<EPID>/plan/beat_map.json` after narration alignment and before `CAMERA_PLAN.md`. Copy [the template](../TEMPLATES/beat_map.json). Times are seconds from the start of the reel, taken from the real recording.

| Field | Meaning |
|---|---|
| `questions[]` | `asks`: what the viewer wonders, in their words. `opens`, `answered`: seconds |
| `looks[]` | One picture. `start`, `end`, `kind`, `line` (spoken words), `new` (what the viewer learns) |
| `looks[].kind` | `wide`, `medium`, `close`, `insert` (a prop or detail), `graphic` |
| `looks[].also[]` | Something new inside the same look: `at` (seconds), `new` |
| `looks[].hold` | Why this look may run past 4 seconds |

Check it, then check what was really built:
```bash
python3 tools/pacing_report.py map   s6/episodes/<EPID>/plan/beat_map.json
python3 tools/pacing_report.py shots s6/episodes/<EPID>/episode.json
python3 tools/pacing_report.py video preview.mp4      # cuts found in the picture; soft cuts can be missed
```
The report **never fails an episode**. Each note is answered by a change or by a `hold` reason. The numbers (3 s, 4 s) are guides, not QC thresholds.

## Weak hook or script
The script is the owner's. If the first line opens no question, say so when the script arrives, in one or two sentences, with the time it happens. Never reword it, move lines or change the recording. Pictures can open the question earlier than the words do, and that part is ours to decide.

## What we don't take from the skill
| Skill | Here | Why |
|---|---|---|
| Pictures, motion and voice made by paid AI services | Our Blender characters, rooms and engine; the owner's narration | Studio rules: no paid APIs for this, no generated voice. Real models can't drift between shots |
| Fade, wipe, slide and circle transitions in rotation | Hard cuts, and transitions with a reason | CAMERA_DIRECTION, section 5 |
| Enlarging the picture for impact, screen shake | A real camera push | The picture loses sharpness when enlarged. Shake isn't in the engine |
| No shot over 4 seconds, ever | Something new every 4 seconds, holds with a reason | Comedy needs time to land |
| Labels and titles in the picture | Word captions only | No on-screen explanations |
| A fixed cycle of push, pan, tilt, still | A purpose for every move | CAMERA_DIRECTION |
| Cutaway views inside bodies and machines | Not used yet | A new graphics style needs the owner's approval first |

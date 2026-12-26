# Shot engine (the standard way to make an episode)

Owner decision 2026-12-26: EP003's production method is the standard for new episodes. Code: `s6/shot_engine/`. The Stage 6 scene engine stays for the episodes built with it.

## Order of work
Approved script and narration, beat map, camera plan (`CAMERA_DIRECTION`), approved characters, then: sets and one file per shot, checks on stills, all shots drawn in parallel, close-up review, one whole-episode preview, owner review, final.

## Episode folder
| Path | Content |
|---|---|
| `shots.json` | `episode`, `fps`, `shots: [{id, start, end, waive}]`, back to back, seconds |
| `shots/shot_<ID>.py` | `build()` once, `pose(t)` per frame, `main(id, seconds, build, pose)` |
| `sets/`, `tex/` | rooms, props, screens |
| `captions.json`, `audio/mix.wav` | cards with a checked time per word; the finished mix |
| `frames_<width>/`, `qc/` | made by the runner |

Private character files live in the folder named by `REODDITY_PRIVATE`. They are never committed.

A fresh copy of the repository can use Joe (`casual`, `office`, `gym`), the background characters, the library props and the registered rooms. Yuna, the newborn, transformed Joe and the episode-only outfits need the private folder or the episode's `chars/` folder.

## Commands (`python3 s6/shot_engine/runner.py ...`)
| Command | Does |
|---|---|
| `check FOLDER` | anatomy and consistency checks on the real scene, per shot |
| `draw FOLDER` | every frame, three shots at a time; resumes; redraws a shot when its code or a set it uses changed |
| `sheets FOLDER` | close-ups of every visible hand and every flagged frame |
| `reviewed FOLDER SHOT "what was seen"` | records that the close-ups were looked at |
| `status FOLDER` | everything still open |
| `preview FOLDER OUT.mp4` | joins the preview and lists open items |
| `final FOLDER OUT.mp4` | refuses while anything is open |

Check before drawing: a check takes about a minute per shot, a redraw many times that.

## Standards
- Previews draw every frame at 540x960, 30 fps. Never hold frames.
- Captions: one line, white with a black outline, the spoken word in yellow, fixed in the bottom safe area.
- Hands: place the arm, then call `snug()` so that the palm rests on the object and each finger closes until it touches. `FIT` lets the elbow move to keep the wrist healthy. `holds.py` has ready-made holds that passed: phone, swaddled baby.
- A waiver needs the finding, the character and a reason, written after looking at the frame at full size.

The list of checks and limits is in `QUALITY_CONTROL.md`.

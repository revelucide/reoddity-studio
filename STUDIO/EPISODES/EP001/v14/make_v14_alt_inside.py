"""EP001 config v14 = v13 + owner review of v13 (2026-12-20 22:53 UTC, screenshot of SC3 S20b at ~38.3 s): "this frame angle looks
weird and isnt purposeful at all replace it". S20b becomes a straight-on waist-up shot from inside the gym as Joe walks in
(door, GYM sign, posters and treadmills behind/around him), like SC6's front framing. Joe now starts just inside the gym door (was outside) so he is in the middle of the gym by 2.8 s. Everything else as v13."""
import json, sys
src, out = sys.argv[1:3]; e = json.load(open(src))
AZ = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
PRESET = sys.argv[4] if len(sys.argv) > 4 else 'medium_full'
for s in e['scenes']:
    if s['id'] == 'SC3':
        s['start'] = dict(mark=[-1.5, 3.4], heading=26)   # starts just inside the door (was outside, 4.95) so he is in the gym for S20b
        s['legs'][0]['via'] = []   # straight line to sign_mark (heading 26 = towards it)
        sh = s['directed']['shots'][1]; assert sh['id'] == 'S20b'
        sh.update(preset=PRESET, az=AZ, why='straight-on from inside the gym as Joe walks in (door, GYM sign, posters, treadmills): his hobbies,')
e['_notes'] = e['_notes'] + ['v14: SC3 S20b replaced by a straight-on shot from inside the gym (owner v13 review)']
json.dump(e, open(out, 'w'), indent=1)

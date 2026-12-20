"""EP001 config v14 = v13 + owner review of v13 (2026-12-20 22:53 UTC, screenshot of SC3 S20b at ~38.3 s): "this frame angle looks
weird and isnt purposeful at all replace it". S20b becomes a waist-up shot from behind Joe as he steps into the gym (az 180):
we see what he walks into (treadmills, kettlebells, windows). Joe's walk and S20 are unchanged. Everything else as v13.
(Alternative kept in make_v14_alt_inside.py: Joe starts inside the door, S20b az 40 front-side with treadmills behind.)"""
import json, sys
src, out = sys.argv[1:3]; e = json.load(open(src))
for s in e['scenes']:
    if s['id'] == 'SC3':
        sh = s['directed']['shots'][1]; assert sh['id'] == 'S20b'
        sh.update(preset='medium_full', az=180, why='from behind as he steps into the gym (treadmills, kettlebells, windows ahead of him): his hobbies,')
e['_notes'] = e['_notes'] + ['v14: SC3 S20b replaced by a from-behind shot into the gym (owner v13 review)']
json.dump(e, open(out, 'w'), indent=1)

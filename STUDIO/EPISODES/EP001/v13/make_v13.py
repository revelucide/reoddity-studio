"""EP001 config v13 = v12 + owner O33 (2026-12-20 16:51 UTC, card "Cut to the room as the dance starts"): the cut into the living room
lands on the dance's first frame (narration_gap.cut_in_at_gap), so "his hobbies," plays in the gym and there is no wait before the dance;
SC3 gets a second shot framed like SC6 (treadmills / GYM sign behind Joe) for "his hobbies,". Everything else as v12."""
import json, sys
src, out = sys.argv[1:3]; e = json.load(open(src))
e['narration_gap']['cut_in_at_gap'] = True
for s in e['scenes']:
    if s['id'] == 'SC3':
        s['directed']['shots'] = [dict(id='S20', start=0.0, end=2.8, preset='full_body_wide', why='wide: He finally has time for the gym,'),
                                  dict(id='S20b', start=2.8, end=3.6, preset='medium_full', az=-25, why='waist-up from his right-front: bench, dumbbell rack and posters behind him: his hobbies,')]
    if s['id'] == 'SC4':
        s.pop('cut_after_caption', None)
        s['directed']['shots'] = [dict(id='S21', start=0.0, end=5.2667, preset='full_body_wide', az=0,
                                       why='full body, front, living room (sofa, window, cushion) from the dance\'s first frame')]
e['_notes'] = e['_notes'] + ['v13: O33 cut to the living room on the dance\'s first frame; SC3 second shot at the GYM sign']
json.dump(e, open(out, 'w'), indent=1)

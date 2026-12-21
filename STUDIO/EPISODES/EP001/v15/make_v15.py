"""EP001 config v15 = v14 + owner 2026-12-20 23:26-2026-12-21 00:37 UTC:
- O35: Joe's office outfit replaced by MC01_outfit_office_v2 (owner reference; approved 'i approve this' 00:37 UTC).
- O36: "his hobbies," = Joe in the white tee walking into the living room, straight into the dance (card "Walk in, with a rule
  exception"): SC3 ends after "for the gym," (one shot), SC4 starts on "his hobbies," (cut_after_caption) with take_preroll_s so
  the walk is already under way on its first frame; the dance blends in as he arrives.
Usage: make_v15.py v14.json out.json PREROLL_S"""
import json, sys
src, out = sys.argv[1:3]; PRE = float(sys.argv[3]); e = json.load(open(src))
n = 0
for s in e['scenes']:
    if s.get('wardrobe') == 'MC01_outfit_office': s['wardrobe'] = 'MC01_outfit_office_v2'; n += 1
    if s['id'] == 'SC3':
        s['directed']['shots'] = [dict(id='S20', start=0.0, end=2.7, preset='full_body_wide', why='wide: He finally has time for the gym,')]
    if s['id'] == 'SC4':
        s['cut_after_caption'] = True; s['take_preroll_s'] = PRE
        s['start'] = dict(mark=[-1.9, 1.5], heading=0)                     # back left, past the coffee table; heading 0 = the dance's facing
        s['legs'] = [dict(name='walk_in', via=[], stop='dance_spot', speed=0.9, mark_tolerance=0.3, t_start=1.0)]
        s['marks']['dance_spot'] = [-0.65, -0.35]                          # 0.2 m west of v14 so the walk clears the coffee table
        s['dance']['lead_in'] = 'blend'
        s['directed']['shots'] = [dict(id='S21', start=0.0, end=6.1667, preset='full_body_wide', az=-34, why='full body, front: he walks into the living room (sofa, window, cushion) and dances')]
assert n == 5, n
e['narration_gap']['cut_in_at_gap'] = False
e['_notes'] = e['_notes'] + ['v15: office outfit v2 (O35); living-room walk-in for his hobbies, with take pre-roll (O36)']
json.dump(e, open(out, 'w'), indent=1)

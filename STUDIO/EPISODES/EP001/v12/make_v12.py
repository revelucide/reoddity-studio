"""EP001 config v12 = v11 + owner O32 (preview v11 review, 2026-12-20): the gym -> living room cut moves after "for the gym,"'s caption
(cut_after_caption), the dance is staged in front of the sofa/window/cushion, Joe holds the dance's first pose from the cut (lead_in
hold) so nothing moves while "hobbies," is on screen; LIB_ASLEEP 1.3.0 (library) relaxes the sleeping face. Everything else as v11."""
import json, sys
src, out = sys.argv[1:3]; e = json.load(open(src))
for s in e['scenes']:
    if s['id'] == 'SC3': s['directed']['shots'][-1]['end'] = 2.7          # SC3 grows by 2 frames (37.8 -> 37.8667)
    if s['id'] == 'SC4':
        s['cut_after_caption'] = True
        s['marks']['dance_spot'] = [-0.45, -0.35]                        # on the rug, sofa + window behind, cushion (x 0.3) to his left
        s['dance']['lead_in'] = 'hold'
        s['start'] = dict(mark='dance_spot', heading=0)                   # heading 0 = facing -Y (the room's open side): the camera sees the sofa wall behind him
        s['legs'][0]['stop'] = [-0.45, -2.0]; s['legs'][0]['speed'] = 0.6                           # the unused late leg (t_start 8 s > scene) must still path-plan from the new spot
        s['directed']['shots'] = [dict(id='S21', start=0.0, end=6.1667, preset='full_body_wide', az=0,
                                       why='full body, front, living room set (sofa, window, cushion) from the cut: his hobbies, + the dance')]
e['_notes'] = e['_notes'] + ['v12: O32 gym line stays in the gym, dance in front of the sofa, still lead-in, relaxed sleeping face']
json.dump(e, open(out, 'w'), indent=1)

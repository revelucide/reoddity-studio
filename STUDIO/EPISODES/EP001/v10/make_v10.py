"""EP001 config v10 = v8 config + O23 hands: every scene on MC_01 v3.1 (hands); SC7 carries the briefcase (O7, replaces the floor case
there; SC8/SC9 keep it beside the desk = he set it down); SC4 sofa gaming with the controller finger grip."""
import json, sys
src, out = sys.argv[1:3]; e = json.load(open(src))
for s in e['scenes']:
    s['character_rig'] = 'MC01_v3_1'
    if s['id'] == 'SC7':
        s['placed_props'] = [p for p in s['placed_props'] if p['id'] != 'ep_briefcase']; s['carry'] = dict(prop='ep_briefcase')
    if s['id'] == 'SC4': s['hold_pose'] = dict(s['hold_pose'], grip='CONTROLLER_GRIP')
e.setdefault('_notes', []); e['_notes'] = (e['_notes'] if isinstance(e['_notes'], list) else [e['_notes']]) + ['v10: O23 hands (MC_01 v3.1 on all scenes, SC7 briefcase carry, SC4 controller grip)']
json.dump(e, open(out, 'w'), indent=1)

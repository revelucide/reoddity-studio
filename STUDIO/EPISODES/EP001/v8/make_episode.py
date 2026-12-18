# EP001 preview v8 = preview v7b + owner review O15-O18 (boss face, office shirt, sleep eyes closed + closer side bed shot). Was: EP001 preview v7 = preview v6b + owner review O13 (2026-12-17 16:28 UTC): night look on 'Nights would feel endless' (SC1 S11), Joe sleeps in bed (SC5 S22), Joe plays video games on the sofa (SC4 S21). Was: EP001 preview v6 = approved preview v5 (O11) + the channel watermark (O10, brand sheet v1 approved O11). Was: EP001 preview v5 (owner review of v4 2026-12-17, O4-O8): v4 generator + O4 wide replacements. Uses v4 base_episode.py and inputs.
import json, copy, sys
sys.path.insert(0, '/home/claude/g1/v4'); from base_episode import EP
USE_PROPS = '--props' in sys.argv; USE_LIB = '--lib' in sys.argv
RETIME = {'S20': (1055, 1133), 'S21': (1134, 1171), 'S22': (1172, 1216)}
SL = json.load(open('/home/claude/g1/shotlist.json'))['shots']
for _s in SL:                                                    # H1/H2 scene split: the runner cuts at the word boundaries (scene_windows)
    if _s['id'] in RETIME: _s['f0'], _s['f1'] = RETIME[_s['id']]
# O8 comedy pass: "salary," lands on a deadpan hold to camera, "of course." on the SAME SALARY screen, then Joe stares (held beat)
_S = {x['id']: x for x in SL}; _S['S33']['f1'] = 1745
_b = dict(_S['S33'], id='S33b', f0=1746, f1=1790, preset='prop_insert', shot_type='insert', words='of course.', body=None, expression=None,
          anchor_word_start_s=None, punchline=None, prop_or_graphic='ep_scr_same_salary')
_S['S34'].update(f0=1791, f1=1863, words='Joe just stares at the screen.')
SL = [x for x in SL if x['id'] != 'S35']; SL.insert(SL.index(_S['S34']), _b)
SCF = [0, 763, 1055, 1134, 1172, 1217, 1320, 1864, 2287, 2806]   # preview v4 scene cuts (scene_windows; gym split for Home Kit H1/H2)
OFFICE_VP = {"office_NW_high": [-2.6, 2.2, 2.1], "office_S_west_high": [-0.8, -2.3, 2.0], "office_S_mid": [0.4, -2.25, 1.6], "office_E_mid": [2.7, 0.3, 1.65]}
# group-A realisation of every shot whose storyboard needs a held item (graphics Q6, Home Kit PR #10) or a prop not yet in the library
A = {
 'S14': dict(preset='full_body_wide', az=0), 'S25': dict(preset='full_body_wide', az=0), 'S36': dict(preset='full_body_wide'),   # O4: no fisheye wides (v4 had 2.4-3.3 mm)
 'S02': dict(preset='prop_insert', prop='desk', anchor='look_at', **{'from': [2.5, 0.0, 1.45]}, framing_m=1.1),
 'S07': dict(preset='reveal', body=None, gaze=(0, 8)),
 'S08': dict(preset='prop_insert', prop='window_N1', anchor='look_at'),
 'S12': dict(preset='prop_insert', prop='bookshelf', anchor='look_at'),
 'S18': dict(preset='prop_insert', prop='window_N1', anchor='look_at', **{'from': [0.2, 1.2, 1.15]}, framing_m=1.0),
 'S21': dict(preset='medium_full', body='IDLE_RELAXED', expr='LIB_DELIGHTED', az=20),   # v7b: grin while he plays   # H1: Joe in the Home Kit living room (owner 2026-12-17)
 'S23': dict(preset='medium_full'),                                # slow_push_in reached his face while he walks (held face cut)
 'S44': dict(preset='medium_close_up', body='COMEDY_DOUBLE_TAKE'),   # quick_reaction_zoom lost his head while he walks in; O8: double take on "Eight" (SURPRISE_RECOIL's weight shift is rejected on a walking base)
 'S22': dict(preset='medium_close_up', body='IDLE_RELAXED', expr='LIB_ASLEEP', az=-25),   # O17: closer, from the side   # O13: Joe asleep in bed (held pose JOE_LIE_BED)   # H2: Joe beside the bed, Home Kit bedroom (owner 2026-12-17)
 'S27': dict(preset='prop_insert', prop='desk', anchor='look_at'),
 'S32': dict(preset='waist_up', body='DISBELIEF_HANDS_OUT', expr='EXP_05_DISBELIEF'),   # medium_full left DISBELIEF unreadable
 'S38': dict(preset='prop_insert', prop='poster', anchor='look_at'),
 'S42': dict(preset='quick_reaction_zoom', body='SURPRISE_SMALL', expr='EXP_08_SHOCKED'),
 'S43': dict(preset='env_establishing', viewpoint='office_NW_high'),
 'S48': dict(preset='prop_insert', prop='chair', anchor='look_at', **{'from': [2.35, 1.85, 1.2]}, framing_m=1.0),
 # O8 comedy pass (delegated): stronger reactions on the punch words, deadpan holds to camera, gym played big
 'S20': dict(preset='full_body_wide', expr='LIB_DELIGHTED'),
 'S24': dict(preset='medium_close_up', body='IDLE_RELAXED', expr='LIB_DELIGHTED'),
 'S31': dict(preset='medium_close_up', body='SURPRISE_SMALL', expr='EXP_08_SHOCKED'),   # he is walking: SURPRISE_RECOIL's weight shift is rejected there
 'S33': dict(preset='static_deadpan_hold', az=0, body='COMEDY_HOLD', expr='EXP_02_DEADPAN'),
 'S34': dict(preset='static_deadpan_hold', az=0, body='IDLE_NEUTRAL', expr='EXP_02_DEADPAN'),
}
SCREEN_FROM = dict(preset='prop_insert', prop='screen', anchor='read_center', **{'from': [1.9, 2.3, 1.55]}, framing_m=0.62)   # NE of the desk, 1.86 m: Joe out of frame, no blocker within 1 m
SCREENS = {'S33b': 'ep_scr_same_salary', 'S29': 'ep_scr_great_news', 'S32': 'ep_scr_16h_shifts', 'S42': 'ep_scr_notification', 'S43': 'ep_scr_meeting'}   # C2 (Q6 approved)
CALM = {'S13', 'S26', 'S31'}   # snap zoom / tight deadpan hold under a caption: medium close-up so the face clears the caption box (owner 2026-12-17)
PROPS_ON = {   # library props placed with C3 (PLACED below); camera points chosen inside the room, clear of Joe's marks and the desk volume
 'S02': dict(preset='prop_insert', prop='ep_wall_clock_tl', anchor='look_at', **{'from': [-0.6, 1.0, 1.75]}, framing_m=0.8),   # O8: time-lapse that barely moves
 'S07': dict(preset='prop_insert', prop='ep_globe', anchor='look_at', **{'from': [-0.45, -0.05, 1.25]}, framing_m=0.6),   # >1 m from globe/desk/monitor (occlusion gate)
 'S12': dict(preset='prop_insert', prop='ep_wall_clock_tl', anchor='look_at', **{'from': [-0.6, 1.0, 1.75]}, framing_m=0.8),   # SC1 carries the time-lapse clock (O8)
 'S38': dict(preset='prop_insert', prop='ep_poster_wlb', anchor='look_at', **{'from': [-1.6, 0.7, 1.6]}, framing_m=1.3),
 'S48': dict(preset='prop_insert', prop='ep_calendar', anchor='read_center', **{'from': [1.8, 0.3, 1.6]}, framing_m=1.0),
}
# O9 (owner approved design sheet v9): Joe wears the office outfit in every office scene; the boss stands in the SE corner by the bookshelf in
# SC7 (fake-cheerful: "Great news, everyone!") and SC9 (smug grin: the meeting / final joke). Boss inserts replace the S27
# announcement screen ("His boss sends a company-wide announcement") and the S48 calendar insert ("...gave his boss more places
# to schedule"), as the owner suggested.
WARDROBE = 'MC01_outfit_office'
BOSS = {'SC7': 'fake-cheerful', 'SC9': 'smug grin'}; BOSS_MARK = [2.1, -1.7]; BOSS_HEADING = -70
BOSS_INS = dict(preset='prop_insert', prop='CH02_boss', anchor='face', **{'from': [0.75, -2.05, 1.6]}, framing_m=0.62)
BOSS_SHOTS = {'S27', 'S48'}
PLACED = [dict(id='ep_calendar', wall='E', at=0.7), dict(id='ep_poster_wlb', wall='W', at=1.0), dict(id='ep_wall_clock', wall='N', at=-1.0), dict(id='ep_globe', on='desk', pos=[0.5, 0.72, 0.76])]
BRAND_PROPS = {                                                    # O10 (approved O11) + O10b (owner 2026-12-17: 1-3 branded items per video):
 'SC4': [dict(id='ep_cushion_brand', on='sofa', pos=[0.3, 1.72, 0.44], rot=0)],   # dark cushion on the sofa right of Joe in S21 (x 0.0 sat behind his arms; SC1 mug was hidden by the globe)
}                                                                   # + the charcoal gym tee in SC3/SC6 = 2 branded items
BRAND_REPLACES = set()
# O13 (owner review of v6b): night look on S11 'Nights would feel endless' (19.667-21.8 s of SC1 = the whole shot)
LOOKS = {'SC1': [dict(look='night', start=19.6667, end=21.8)]}
HOLD = {'SC4': 'JOE_SIT_SOFA_GAMING', 'SC5': 'JOE_LIE_BED'}           # O13 + card 'Video games on the sofa'; poses approved under O14
HOLD_PROPS = {'SC5': [dict(id='ep_duvet_single', on='bed', pos=[-0.36, 0.15, 0.57], rot=0)]}
SWAP = {'EXP_09_PANIC': 'LIB_PANIC_SINGLE_BLINK'}                  # approved double blink fuses into a 0.6 s blink under face QC
WIDE_DESK = {'medium_full', 'full_body_wide', 'three_quarter', 'waist_up'}   # SC1/SC5: Joe faces the desk; these sit the camera in/over it
CLOSE = {'medium_close_up', 'quick_reaction_zoom', 'static_deadpan_hold', 'slow_push_in', 'facial_close_up'}
NEW = {'NEW_DELIGHTED': 'EXP_11_LAUGHING', 'NEW_CONTENT_SMILE': 'EXP_03_SARCASTIC_SMIRK', 'NEW_DREAD': 'EXP_02_DEADPAN'}
LIBNAME = {'NEW_DELIGHTED': 'LIB_DELIGHTED', 'NEW_CONTENT_SMILE': 'LIB_CONTENT_SMILE', 'NEW_DREAD': 'LIB_DREAD'}
GAZE = {'LOOK_UP': (0, 8), 'LOOK_DOWN': (0, -10)}
STAGE1 = {'IDLE_NEUTRAL', 'IDLE_RELAXED', 'LOOK_UP', 'LOOK_DOWN', 'HEAD_TILT', 'walk', 'walk in'}
P2 = json.load(open('/home/claude/work/s2/stage2_presets.json'))['presets']
ep = copy.deepcopy(EP); log = []
for k, sc in enumerate(ep['scenes']):
    f0s, f1s = SCF[k], SCF[k + 1]; dur = (f1s - f0s) / 30
    if sc['environment'] == 'office': sc['viewpoints'] = dict(OFFICE_VP, **sc['viewpoints'])
    if USE_PROPS and sc['environment'] == 'office': sc['placed_props'] = copy.deepcopy(PLACED)
    if USE_PROPS and sc['id'] == 'SC1': sc['placed_props'] = [dict(p, id='ep_wall_clock_tl') if p['id'] == 'ep_wall_clock' else p for p in sc['placed_props']]
    if USE_PROPS and sc['environment'] == 'office' and sc['id'] in ('SC7', 'SC8', 'SC9'): sc['placed_props'].append(dict(id='ep_briefcase', pos=[1.9, 1.5, 0.0], rot=90))   # O7
    if sc['environment'] == 'office': sc['wardrobe'] = WARDROBE
    if USE_PROPS and sc['id'] in BRAND_PROPS:                          # O10/O10b channel mark: gym tee (SC3/SC6) + one cushion (SC4)
        sc.setdefault('placed_props', [])
        sc['placed_props'] = [p for p in sc['placed_props'] if p['id'] not in BRAND_REPLACES] + copy.deepcopy(BRAND_PROPS[sc['id']])
    if sc['environment'] == 'gym': sc['wardrobe'] = 'MC01_tee_gym_brand'    # O10/O10a: the mark on clothing only on the charcoal gym tee
    if sc['id'] in BOSS: sc['cast'] = [dict(id='CH02_boss', pos=BOSS_MARK, heading=BOSS_HEADING, expression=BOSS[sc['id']])]
    if sc['id'] in LOOKS: sc['looks'] = copy.deepcopy(LOOKS[sc['id']])
    if sc['id'] in HOLD: sc['hold_pose'] = dict(pose=HOLD[sc['id']])
    if USE_PROPS and sc['id'] in HOLD_PROPS: sc.setdefault('placed_props', []); sc['placed_props'] += copy.deepcopy(HOLD_PROPS[sc['id']])
    shots, body, face, gaze, scr = [], [], [], [], []
    for s in [x for x in SL if f0s <= x['f0'] < f1s]:
        o = A.get(s['id'], {})
        if USE_PROPS and s['id'] in PROPS_ON: o = PROPS_ON[s['id']]
        if s['id'] in SCREENS: o = dict(SCREEN_FROM)
        if s['id'] in BOSS_SHOTS: o = dict(BOSS_INS)
        if s['id'] in CALM: o = dict(o, preset='medium_close_up'); log.append(f"{s['id']}: {s['preset']} -> medium_close_up (face clear of the captions)")
        t0 = (s['f0'] - f0s) / 30; t1 = (s['f1'] + 1 - f0s) / 30
        if o == 'merge': shots[-1]['end'] = round(t1, 4); log.append(f'{s["id"]} merged into the previous shot (group-A fallback)'); continue
        pr = o.get('preset', s['preset'])
        sh = dict(id=s['id'], start=round(t0, 4), end=round(t1, 4), preset=pr, why=f"{s['shot_type']}: {s['words']}")
        if pr == 'prop_insert':
            sh.update({kk: o[kk] for kk in ('prop', 'anchor', 'from', 'framing_m') if kk in o})
            if s['id'] in SCREENS: scr.append(dict(graphic=SCREENS[s['id']], start=round(t0, 4), end=round(t1, 4)))
            face.append(dict(expr='EXP_01_NEUTRAL', t=round(t0, 4), onset_s=0.3, why=f'{s["id"]} insert: face off screen'))
            shots.append(sh); continue
        if pr == 'env_establishing':
            vp = o.get('viewpoint') or next((v for v in OFFICE_VP if v in (s['prop_or_graphic'] or '')), None) or ('gym_corner_SE' if sc['environment'] == 'gym' else 'office_NW_high')
            sh['viewpoint'] = vp
        elif 'az' in o: sh['az'] = o['az']
        elif s['cam_azimuth_deg'] is not None and pr not in ('reveal',): sh['az'] = s['cam_azimuth_deg']
        if sc['id'] == 'SC8' and pr in CLOSE and sh.get('az', 0) < 30: log.append(f'{s["id"]}: {pr} az {sh.get("az", 0)} -> 35 (camera clear of the desk edge)'); sh['az'] = 35
        if sc['id'] in ('SC1', 'SC8') and pr in WIDE_DESK and sh.get('az', 0) < 45: log.append(f'{s["id"]}: {pr} az {sh.get("az", 0)} -> 50 (open floor side, off the desk)'); sh['az'] = 50
        shots.append(sh)
        b = o['body'] if 'body' in o else s['body']
        b = (b or '').split(' ')[0] or None
        if b in GAZE: g = GAZE[b]; gaze.append(dict(t=round(t0 + 0.1, 3), yaw=g[0], pitch=g[1], dur=0.35)); gaze.append(dict(t=round(t1 - 0.3, 3), yaw=0, pitch=0, dur=0.3))
        elif 'gaze' in o: g = o['gaze']; gaze.append(dict(t=round(t0 + 0.1, 3), yaw=g[0], pitch=g[1], dur=0.35)); gaze.append(dict(t=round(t1 - 0.3, 3), yaw=0, pitch=0, dur=0.3))
        elif b and b not in STAGE1 and b in P2:
            tb = round(t0, 3) if s.get('anchor_word_start_s') is None else round(max(0.0, s['anchor_word_start_s'] - f0s / 30 - 0.3), 3)
            body.append(dict(preset=b, t=tb, _anchor=s.get('anchor_word_start_s') is not None, _id=s['id']))
        e = o.get('expr', s['expression'])
        if e and e.startswith('TR_'): e = {'TR_NEUTRAL_TO_DISBELIEF': 'EXP_05_DISBELIEF'}.get(e, 'EXP_01_NEUTRAL')
        if e in NEW: e = LIBNAME[e] if USE_LIB else NEW[e]
        if USE_LIB and e in SWAP: e = SWAP[e]
        if e:
            if s.get('anchor_word_start_s') is not None: face.append(dict(expr=e, peak_at=round(s['anchor_word_start_s'] - f0s / 30, 3), word=s['punchline'], why=f'{s["id"]} anchor'))
            elif not face or face[-1]['expr'] != e or face[-1].get('why', '').endswith('insert: face off screen'): face.append(dict(expr=e, t=round(t0, 4), why=s['id']))
    sel = []
    for c in sorted(body, key=lambda c: (not c['_anchor'], c['t'])):
        L = P2[c['preset']]['length']
        if c['t'] + L > dur:                                          # pull it earlier so it ends with the scene, if it still covers the word
            t2 = round(dur - L - 0.05, 3); K = P2[c['preset']]['keys']
            pk = max((k for k in K if k[0] != 'hold'), key=lambda k: sum(abs(v) for v in k[2].values() if isinstance(v, (int, float))))[0]
            he = next((k[1] for k in K if k[0] == 'hold'), pk + 0.4); aw = c['t'] + 0.3   # the word lands 0.3 s after the planned start
            if c['_anchor'] and t2 >= 0 and t2 + pk - 0.15 <= aw <= t2 + he:   # the word still lands between the gesture's peak and the end of its hold
                log.append(f'{c["_id"]}: {c["preset"]} moved {c["t"]:.2f}->{t2:.2f} s to end inside the scene'); c['t'] = t2
            else: log.append(f'{c["_id"]}: {c["preset"]} dropped (would run past the scene end)'); continue
        if any(c['t'] < x['t'] + P2[x['preset']]['length'] and x['t'] < c['t'] + L for x in sel): log.append(f'{c["_id"]}: {c["preset"]} dropped (overlaps a kept gesture)'); continue
        sel.append(c)
    body = [dict(preset=c['preset'], t=c['t']) for c in sorted(sel, key=lambda c: c['t'])]
    # thin out face changes that cannot fit (onset + release + 0.15 s): keep anchors, drop the earlier non-anchor
    def start(f): return f['peak_at'] - 0.4 if 'peak_at' in f else f['t']
    face.sort(key=start); out = []
    for f in face:
        if out and start(f) - start(out[-1]) < 0.95:
            if 'peak_at' in out[-1] and 'peak_at' not in f: log.append(f'{sc["id"]}: {f["expr"]} at {start(f):.2f} dropped (too close after an anchor)'); continue
            log.append(f'{sc["id"]}: {out[-1]["expr"]} at {start(out[-1]):.2f} dropped (no room before {f["expr"]})'); out.pop()
        if out and out[-1]['expr'] == f['expr'] and 'peak_at' not in f: continue
        out.append(f)
    for i, sh in enumerate(shots[:-1]):                                # an insert must end before an anchored expression's peak (it would be dropped as face-critical)
        pk = [f['peak_at'] for f in out if 'peak_at' in f and sh['start'] < f['peak_at'] <= sh['end'] + 1e-6]
        if sh['preset'] == 'prop_insert' and pk:
            e = round(round((min(pk) - 1 / 30) * 30) / 30, 4); log.append(f"{sh['id']}: insert ends 1 frame before the {shots[i + 1]['id']} anchor ({sh['end']} -> {e})")
            sh['end'] = e; shots[i + 1]['start'] = e
            for w in scr:
                if abs(w['end'] - (e + 1 / 30)) < 0.02 or w['graphic'] == SCREENS.get(sh['id']): w['end'] = min(w['end'], e)
    sc['directed'] = dict(shots=shots, body=body, face=out, gaze=sorted(gaze, key=lambda g: g['t']))
    if scr: sc['screen'] = dict(host='office_monitor', show=scr)
ep['captions']['safe_tilt'] = True                               # C7: shots reframe so the face clears the bottom caption box (gate: 0 frames)
ep['title'] = 'What If Every Day Lasted 48 Hours? (Joe cut, on-screen boss messages)'
ep['_notes'] = ['preview v4: owner decisions O1-O3 2026-12-17; preview v3: scenes keep the validated preview-v2 stagings and cuts (f 0/763/1055/1320/1864/2287); the Gate 1 storyboard is applied with the C1 directed shot list. Decisions: STUDIO/EPISODES/EP001/DECISIONS.md']
json.dump(ep, open(sys.argv[1], 'w'), indent=1)
print('\n'.join(log)); print({sc['id']: (len(sc['directed']['shots']), len(sc['directed']['body']), len(sc['directed']['face'])) for sc in ep['scenes']})

# MC_01 Stage 4 — approved-asset registry (capabilities only; built from approved METADATA files, never from animation data).
# usage: stage4_registry.py OUT.json
import json, re, sys, hashlib, os
W = '/home/claude/work'
def h(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def build():
    R = {'sources': {}, 'locomotion': {}, 'stage1': {}, 'stage2': {}, 'stage3b': {}, 'constraints': {}}
    # locomotion: accepted foot-locked take (Loco_IK) and its segment table, parsed as text from the approved loco.py
    src = open(f'{W}/loco.py').read(); seg = re.search(r'SEGMENTS = \[(.*?)\]\n', src, re.S).group(1)
    segs = [dict(name=n, start=float(a), end=float(b)) for n, a, b in re.findall(r"\('([^']+)', ([\d.]+), ([\d.]+)\)", seg)]
    R['locomotion'] = dict(blend='v3/final/v3_ik.blend', action='Loco_IK', fps=30, segments=segs,
                           note='accepted foot-locked take; the approved loco.py hardcodes this scenario, so new paths need an approved loco extension. '
                                'Supported here: play approved ranges, hold a settled standing frame (feet stay planted).',
                           standing_frames=[s for s in segs if s['name'] in ('Idle', 'Settle')])
    R['sources']['locomotion_blend_sha256'] = h(f'{W}/v3/final/v3_ik.blend')
    # Stage 1 (upper body events usable on any base): idle breathing, looks/tilts; shifts are stance-only
    R['stage1'] = dict(events={'IDLE_NEUTRAL': 'breathing', 'IDLE_RELAXED': 'breathing + relaxed posture', 'IDLE_ATTENTIVE': 'breathing + upright attentive posture',
                               'LOOK': 'head-led look (yaw +left, pitch +down/-up, roll +tilt left, torso)', 'SHIFT_LEFT/RIGHT/FORWARD/BACK': 'stance only (owned by locomotion when walking)'},
                       look_limits=dict(head_yaw_rel_chest=24, total_yaw=76, look_up=23, look_down=26, tilt=12),
                       clips=[c['name'] for c in json.load(open(f'{W}/stage1_approved/clips.json'))['clips']])
    m2 = json.load(open(f'{W}/s2/pkg/stage2_clips_meta.json')); p2 = json.load(open(f'{W}/s2/pkg/stage2_presets.json'))['presets']
    R['stage2'] = {c['name']: dict(family=c['family'], seconds=c['seconds'], intent=c.get('intent'), walk_compatible=c.get('walk_compatible', False))
                   for c in m2['clips'] if c['name'] in p2}
    m3 = json.load(open(f'{W}/s3b/pkg/stage3b_clips_meta.json')); e3 = json.load(open(f'{W}/s3b/pkg/stage3b_expressions.json'))['expressions']
    read = {'EXP_03_SARCASTIC_SMIRK': 'moderate', 'EXP_06_ANNOYED': 'moderate', 'EXP_10_AWKWARD': 'moderate', 'EXP_12_DISGUSTED': 'moderate', 'EXP_01_NEUTRAL': 'n/a'}
    R['stage3b'] = {n: dict(intent=e.get('intent'), onset=e['onset'], hold=e['hold'], release=e['release'], mobile_read=read.get(n, 'clear'))
                    for n, e in e3.items()}
    R['constraints'] = dict(jaw_sustain_max=0.4, jaw_emphatic_max=0.5, blink='quick only', gaze_deg=dict(yaw=16, up=10, down=12),
                            unsupported=['finger gestures (no finger bones)', 'hand-to-face contact', 'true backward step', 'lip-sync (not wanted)',
                                         'Stage 2 weight-shift presets on a locomotion base (DISBELIEF_BACKOFF, SURPRISE_RECOIL, SHOCK_BACKOFF, ANGRY_BODY_LEAN)'],
                            face_min_px_for_subtle=150, face_px_unreadable=30)
    for k, p in (('stage2_meta', 's2/pkg/stage2_clips_meta.json'), ('stage2_presets', 's2/pkg/stage2_presets.json'), ('stage3b_meta', 's3b/pkg/stage3b_clips_meta.json'),
                 ('stage3b_expressions', 's3b/pkg/stage3b_expressions.json'), ('stage1_clips', 'stage1_approved/clips.json')):
        R['sources'][k] = dict(path=p, sha256=h(f'{W}/{p}'))
    return R
if __name__ == '__main__':
    R = build(); json.dump(R, open(sys.argv[1], 'w'), indent=1)
    print('REGISTRY', len(R['locomotion']['segments']), 'loco segments,', len(R['stage2']), 'stage2 presets,', len(R['stage3b']), 'face presets;',
          'walk-compatible stage2:', sum(v['walk_compatible'] for v in R['stage2'].values()))

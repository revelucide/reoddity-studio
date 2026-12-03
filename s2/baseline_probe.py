# Measure Stage 2 extra metrics on APPROVED material (Stage 1 stance clips, accepted locomotion) for baselines. Read-only.
import sys, json
sys.argv = [sys.argv[0], '/home/claude/work/s2/build/stage2_stance_ik.blend', '-', '/home/claude/work/v3/final/v3_ik.blend', '/home/claude/work/s2/build/stage2_clips.json', '/tmp/x.json']
src = open('/home/claude/work/s2/stage2_qa.py').read().split("for c in stance_clips:")[0]
exec(src)
out = {'neutral_contact_max_depth_mm': None}
fl = {}
sc.frame_set(gap_f); e = extra(arm)
# depth of the approved neutral contact itself
BASE_SAVE = BASE_PEN; BASE_PEN = set(); e0 = extra(arm); out['neutral_contact_max_depth_mm'] = e0['hand_pen_new_max_mm']; BASE_PEN = BASE_SAVE
# Stage 1 approved stance clips
arm, sc = setup('/home/claude/work/stage1_approved/../ub/ub_stance_ik.blend', 'UB_STANCE_IK')
m1 = {c['name']: c for c in json.load(open('/home/claude/work/stage1_approved/clips.json'))['clips']}
for n in ('IDLE_RELAXED', 'SHIFT_LEFT', 'COMBO_RELAXED_LOOKAROUND'):
    c = m1[n]; setup_extra(arm, sc, m1['SHIFT_LEFT']['start'] + 2); mx = {}
    for i in range(0, c['frames'], 3):
        sc.frame_set(c['start'] + i); x = extra(arm)
        for k in ('sleeve_poke', 'hand_pen_new', 'hand_pen_new_max_mm'): mx[k] = max(mx.get(k, 0), x[k])
    out['stage1_' + n] = mx
# accepted locomotion over the walk-clip ranges (baseline = its first frame, as in the Stage 2 walk check)
arm, sc = setup('/home/claude/work/v3/final/v3_ik.blend', 'Loco_IK')
for n, c in json.load(open('/home/claude/work/s2/stage2_presets.json'))['walk'].items():
    a, b = c['loco_frames']; setup_extra(arm, sc, a); mx = {}
    for f in range(a, b + 1, 3):
        sc.frame_set(f); x = extra(arm)
        for k in ('sleeve_poke', 'hand_pen_new', 'hand_pen_new_max_mm'): mx[k] = max(mx.get(k, 0), x[k])
    out['loco_' + n] = mx
json.dump(out, open('/home/claude/work/s2/build/baselines.json', 'w'), indent=1); print(json.dumps(out, indent=0))

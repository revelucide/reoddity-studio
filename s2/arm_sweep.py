# Stage 2 Gate A feasibility: arm/hand range sweep. Reuses the approved sweep_limits.py functions (lines 1-75) unmodified.
import sys
src = open('/home/claude/work/stage1_approved/sweep_limits.py').read().split('# body-frame axes')[0]
exec(compile(src, 'sweep_limits.py', 'exec'))
TESTS = [('LeftArm', 'abduct_up', 'Y', range(0, -125, -15)), ('LeftArm', 'flex_fwd', 'X', range(0, -125, -15)),
         ('LeftArm', 'cross_body', 'Z', range(0, 75, 15)), ('LeftForeArm', 'elbow_flex', 'X', range(0, -150, -15)),
         ('LeftForeArm', 'twist', 'TWIST', range(-90, 91, 30)), ('LeftHand', 'wrist_flex', 'X', range(-60, 61, 15)),
         ('LeftHand', 'wrist_dev', 'Z', range(-40, 41, 10)),
         ('RightArm', 'abduct_up', 'Y', range(0, 125, 15)), ('RightForeArm', 'elbow_flex', 'X', range(0, -150, -15))]
base(); COVER = covered_set(); B0 = measure(); print('baseline', B0['Face'], B0['TShirt'], B0['Arms'], B0['skin_poke'])
res = {}
for bone, name, ax, angles in TESTS:
    rows = []
    for a in angles:
        base(); rot(bone, ax, a); r = measure(); rows.append((a, r['TShirt'], r['Arms'], r['skin_poke']))
    res[f'{bone}.{name}'] = rows; print(f'{bone}.{name}:', ' '.join(f'{a}:{t}/{m}|{p}' for a, t, m, p in rows))
import json; json.dump(res, open(OUT, 'w'), indent=1); print('S2 SWEEP DONE')

# Deterministic reproduction of approved Stage 1 using recorded seeds; runs the approved ub_build.py UNMODIFIED.
# usage: repro_stage1.py LOCO_BASE.blend OUT_STANCE.blend OUT_WALK.blend CLIPS.json
import json, sys, builtins
SEEDS = json.load(open('/home/claude/work/ub/stage1_seeds.json'))
_h = builtins.hash
def stable_hash(x): return SEEDS[x] if isinstance(x, str) and x in SEEDS else (0 if isinstance(x, str) else _h(x))
g = {'__name__': '__main__', 'hash': stable_hash}
exec(compile(open('/home/claude/work/ub/ub_build.py').read(), 'ub_build.py', 'exec'), g)

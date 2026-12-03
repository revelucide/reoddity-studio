# Runs the accepted loco.py UNCHANGED except for the scenario key lists, injected in memory from a JSON file.
# usage: loco_run.py SCENARIO.json IN.glb OUT.blend PLAN.json
import sys, json, re
SCN, *rest = sys.argv[-4:]
src = open('/home/claude/work/loco.py').read()
s = json.load(open(SCN))
a = src.index('SPEED = ['); b = src.index('T_END = '); b = src.index('\n', b)
block = (f"SPEED = {[tuple(x) for x in s['SPEED']]}\nYAW = {[tuple(x) for x in s['YAW']]}\n"
         f"SEGMENTS = {[tuple(x) for x in s['SEGMENTS']]}\nT_END = {s['T_END']}; NF = int(round(T_END * FPS)) + 1")
code = src[:a] + block + src[b:]
sys.argv = ['loco.py'] + rest
exec(compile(code, 'loco.py[scenario]', 'exec'), {'__name__': '__main__'})

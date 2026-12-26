"""One shot in its own Blender process (called by runner.py): draw its frames, or check it.
  worker.py draw  FOLDER SHOT OUT WIDTH SAMPLES THREADS [f,f,...]
  worker.py check FOLDER SHOT OUT.json STEP"""
import sys, os, json, time, importlib
HERE = os.path.dirname(os.path.abspath(__file__)); cmd, D, SH, OUT = sys.argv[1:5]; ARG = sys.argv[5:]; sys.argv = sys.argv[:1]
D = os.path.abspath(D); os.environ['REODDITY_SHOTS'] = D; R = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, f'{D}/shots', f'{D}/sets', D, f'{R}/library/props']
PLAN = json.load(open(f'{D}/shots.json')); os.environ['REODDITY_FIT'] = str(PLAN.get('fit', 60))     # elbow freedom for healthy wrists; an episode begun before the rule sets 0
import bpy, kit; sys.modules['ep3'] = kit                                # shot files made for EP003 say "from ep3 import *"
import snug, anatomy as AN
ROW = next(s for s in PLAN['shots'] if s['id'] == SH); FPS = PLAN.get('fps', 30)
F0 = round(ROW['start'] * FPS); N = round(ROW['end'] * FPS) - F0; CAP = {}; ACT = []
def _main(shot, seconds, build, pose): CAP['fn'] = (build, pose)
kit.main = _main; _init = kit.Actor.__init__
def init(s, rig, meshes, kind): _init(s, rig, meshes, kind); ACT.append(s)
kit.Actor.__init__ = init
def load():
    m = importlib.import_module(f'shot_{SH}'); b, p = CAP.get('fn') or (m.build, m.pose); b(); return p
def alive(o):
    try: return o.name in bpy.context.scene.objects
    except ReferenceError: return False
def draw():
    w, s, th = map(int, ARG[:3]); F = [int(x) for x in ARG[3].split(',')] if len(ARG) > 3 else range(N); os.makedirs(OUT, exist_ok=True); todo = [f for f in F if f < N and not os.path.exists(f'{OUT}/f{f:04d}.png')]
    if not todo: return
    pose = load(); kit.setup(w, s, th); sc = bpy.context.scene
    for f in todo:
        t = time.time(); pose(f / FPS); bpy.context.view_layer.update(); tmp = f'{OUT}/.tmp{os.getpid()}.png'; sc.render.filepath = tmp; bpy.ops.render.render(write_still=True); os.replace(tmp, f'{OUT}/f{f:04d}.png'); print('F', SH, f, round(time.time() - t, 1), flush=True)
def check():
    step = int(ARG[0]); t0 = time.time(); pose = load(); pose(0); kit.setup(540, 1); sc = bpy.context.scene; B = []
    for a in ACT:
        if not alive(a.rig): continue
        ms = [o for o in a.meshes if alive(o)]
        if any(o.type == 'MESH' for o in ms): B.append(AN.Body(a.rig.name if a.kind != 'npc' else ms[0].users_collection[0].name, a.rig, ms))
    caps = json.load(open(f'{D}/captions.json')) if os.path.exists(f'{D}/captions.json') else []
    import captions as CP
    A = AN.Inspector(sc, B, captions=[(a - F0, b - F0, x) for a, b, x in CP.boxes(caps, FPS) if b > F0 and a < F0 + N], waive=[tuple(w) for w in ROW.get('waive', [])])
    A.begin(); A.learn_cover(bpy.context.evaluated_depsgraph_get); look = sorted(set(range(0, N, step)) | {N - 1})
    for f in range(N):
        pose(f / FPS); bpy.context.view_layer.update()
        for o in sc.objects:
            if o.hide_viewport != o.hide_render: o.hide_viewport = o.hide_render
        A.pose_frame(f)
        if f in look: A.look_frame(f)
    r = A.report(); os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(dict(schema='shot_check/1', checker=AN.VERSION, shot=SH, frames=N, looked=look, bodies=[b.name for b in B], findings=r, crops=A.crops, seconds=round(time.time() - t0)), open(OUT, 'w'), indent=0)
    n = {l: sum(x['level'] == l for x in r) for l in ('FAIL', 'LOOK', 'WAIVED')}; print('CHECK', SH, n, round(time.time() - t0), 's')
if __name__ == '__main__': dict(draw=draw, check=check)[cmd]()

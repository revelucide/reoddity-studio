"""Anatomy and consistency checks on a finished .blend (a compiled Stage 6 scene): every character in it, the scene's own camera.
  python3 blend_check.py SCENE.blend OUT.json [STEP]"""
import sys, os, json, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, anatomy as AN
def check(blend, out, step=15):
    t0 = time.time(); bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend)); S = bpy.context.scene; B = AN.find_bodies(S); A = AN.Inspector(S, B); f0, f1 = S.frame_start, S.frame_end; look = sorted(set(range(f0, f1 + 1, step)) | {f1})
    S.frame_set(f0); A.begin(); A.learn_cover(bpy.context.evaluated_depsgraph_get)
    for f in range(f0, f1 + 1):
        S.frame_set(f)
        for o in S.objects:
            if o.hide_viewport != o.hide_render: o.hide_viewport = o.hide_render
        A.pose_frame(f)
        if f in look: A.look_frame(f)
    r = A.report(); os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    json.dump(dict(schema='blend_check/1', checker=AN.VERSION, blend=os.path.basename(blend), frames=[f0, f1], looked=look, bodies=[b.name for b in B], findings=r, seconds=round(time.time() - t0)), open(out, 'w'), indent=1)
    print('BLEND_CHECK', os.path.basename(blend), len(B), 'bodies', {l: sum(x['level'] == l for x in r) for l in ('FAIL', 'LOOK')}, round(time.time() - t0), 's'); return r
if __name__ == '__main__': check(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 15)

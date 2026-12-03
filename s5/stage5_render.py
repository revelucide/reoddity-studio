# Stage 5 render (from the approved 4.1 renderer; signature also covers every environment object)
# Render frames of the compiled Stage 4 blend (Workbench, 540x960). Reads the blend, never saves it.
# usage: python3 -I stage4_render.py BLEND OUTDIR [all | f1,f2,... | a-b]
# Per-frame cache: a frame is re-rendered only if its evaluated state (bone matrices, shape-key values, camera, render settings,
# prop transforms) changed since its PNG was written -> unchanged shots are never re-rendered.
import bpy, sys, os, json, hashlib
BL, OUTD, SEL = sys.argv[-3:]
bpy.ops.wm.open_mainfile(filepath=BL); sc = bpy.context.scene; os.makedirs(OUTD, exist_ok=True)
sigp = f'{OUTD}/.frame_sigs.json'; SIG = json.load(open(sigp)) if os.path.exists(sigp) else {}
arm = bpy.data.objects['Joe_Rig']; keys = [o.data.shape_keys for o in bpy.data.objects if o.type == 'MESH' and o.data.shape_keys]
static = repr(sorted((o.name, [round(x, 5) for r in o.matrix_world for x in r], [m.name for m in getattr(o.data, 'materials', [])]) for o in bpy.data.objects if o.type == 'MESH' and (not o.parent or o.parent.name != 'Joe_Rig')))
static += repr((sc.render.resolution_x, sc.render.resolution_y, sc.display.shading.color_type, sc.display.shading.show_specular_highlight, sc.display.render_aa))
def sig(f):
    sc.frame_set(f); m = hashlib.sha256(static.encode())
    for pb in arm.pose.bones: m.update(repr([round(x, 5) for r in pb.matrix for x in r]).encode())
    for k in keys: m.update(repr([round(kb.value, 5) for kb in k.key_blocks]).encode())
    m.update(repr([round(x, 5) for r in sc.camera.matrix_world for x in r] + [round(sc.camera.data.lens, 4)]).encode()); return m.hexdigest()
if SEL == 'all': frames = range(sc.frame_start, sc.frame_end + 1)
elif '-' in SEL: a, b = map(int, SEL.split('-')); frames = range(a, b + 1)
else: frames = [int(x) for x in SEL.split(',')]
n = k = 0
for f in frames:
    p = f'{OUTD}/f{f:04d}.png'; s = sig(f)
    if os.path.exists(p) and SIG.get(str(f)) == s: k += 1; continue
    sc.render.filepath = p; bpy.ops.render.render(write_still=True); n += 1; SIG[str(f)] = s
    if n % 20 == 0: json.dump(SIG, open(sigp, 'w'))
json.dump(SIG, open(sigp, 'w'))
print('RENDERED', n, 'new frames; reused', k)

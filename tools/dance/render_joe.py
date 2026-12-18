"""Joe-only render of the dance in the Warm Studio office light (released scene opened read-only, never saved):
room geometry hidden except the floor, Joe's action swapped for the dance clip, camera = the camera fitted to the
reference (scaled to Joe), so the frames line up with the reference for the side-by-side.
usage: blender-python -I render_joe.py -- OFFICE_SCENE.blend CLIP.blend RETARGET.npz FIT.npz OUT_DIR [first last] [--dump-only]"""
import bpy, sys, os, numpy as np, mathutils
a = [x for x in sys.argv[sys.argv.index('--') + 1:] if x != '--dump-only']
scene_f, clip_f, rt_f, fit_f, out = a[:5]; rng = (int(a[5]), int(a[6])) if len(a) > 6 else None
bpy.ops.wm.open_mainfile(filepath=scene_f)
sc = bpy.context.scene; joe = bpy.data.objects['Joe_Rig']
with bpy.data.libraries.load(clip_f) as (src, dst): dst.actions = ['JOE_DANCE_REF_01']
act = dst.actions[0]
joe.animation_data.action = act
if hasattr(joe.animation_data, 'action_slot') and act.slots: joe.animation_data.action_slot = act.slots[0]   # Blender 5 slotted actions
for pb in joe.pose.bones: pb.rotation_mode = 'QUATERNION'
keep = {'floor'} | {c.name for c in joe.children}
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name not in keep: o.hide_render = True; o.hide_viewport = True
joe.rotation_euler = (0, 0, 0)                     # rig faces -Y; camera on the -Y side
rt = np.load(rt_f); fit = np.load(fit_f); g = fit['g']
k = float(np.linalg.norm(rt['root_p'][:, :2] - rt['root_p'][:, :2].mean(0), axis=1).max() / max(np.linalg.norm(fit['Pw'][:, 0, :2] - fit['Pw'][:, 0, :2].mean(0), axis=1).max(), 1e-9))
amean = fit['Pw'][:, 0, :2].mean(0)
f_px, h, pitch, roll = np.exp(g[0]), g[1], g[2], g[3]
def rodr(v):
    v = np.asarray(v, float); th = np.linalg.norm(v)
    if th < 1e-12: return np.eye(3)
    kx = v / th; K = np.array([[0, -kx[2], kx[1]], [kx[2], 0, -kx[0]], [-kx[1], kx[0], 0]]); return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K
base = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
R = rodr([0, 0, roll]) @ rodr([-pitch, 0, 0]) @ base          # world -> cam (x right, y down, z fwd)
Rb = np.diag([1, -1, -1]) @ R                                   # world -> blender camera local
cam = bpy.data.objects['c']; sc.camera = cam; sc.render.resolution_x, sc.render.resolution_y = 540, 960
cpos = np.array([(0 - amean[0]) * k, (-4.0 - amean[1]) * k, max(h * k, 0.03)]) + np.array(joe.location)
cam.matrix_world = mathutils.Matrix.Translation(cpos) @ mathutils.Matrix(Rb.T.tolist()).to_4x4()
cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36.0; cam.data.lens = f_px / 576.0 * 36.0; cam.data.clip_start = 0.02
cam.data.shift_x = cam.data.shift_y = 0.0
# match framing: scale the lens and shift so Joe's mean ankle and shoulder rows land where the dancer's are
bpy.context.view_layer.update()
from bpy_extras.object_utils import world_to_camera_view
uv = fit['uv']; ref_sh, ref_an = uv[:, 5:7, 1].mean() / 1024, uv[:, 15:17, 1].mean() / 1024
ORD = list(rt['order']); P = rt['Pw'] + np.array(joe.location)
def rows():
    bpy.context.view_layer.update()
    sh = np.mean([1 - world_to_camera_view(sc, cam, mathutils.Vector(P[t, ORD.index(b)])).y for t in range(0, len(P), 5) for b in ('LeftArm', 'RightArm')])
    an = np.mean([1 - world_to_camera_view(sc, cam, mathutils.Vector(P[t, ORD.index(b)])).y for t in range(0, len(P), 5) for b in ('LeftFoot', 'RightFoot')])
    return sh, an
for _ in range(3):
    sh, an = rows(); cam.data.lens *= (ref_an - ref_sh) / (an - sh); sh, an = rows()
    cam.data.shift_y -= ((an + sh) / 2 - (ref_an + ref_sh) / 2)        # shift is in units of the longer (vertical) side
sh, an = rows(); print('framing rows joe sh/an %.3f %.3f ref %.3f %.3f' % (sh, an, ref_sh, ref_an))
sc.render.fps = 30; sc.render.fps_base = 1.0
sc.frame_start, sc.frame_end = rng if rng else (1, act.frame_range[1])
sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = f'{out}/joe_'
os.makedirs(out, exist_ok=True)
print('camera', [round(v, 3) for v in cpos], 'lens %.1f mm' % cam.data.lens, 'k %.3f' % k, 'frames', sc.frame_start, sc.frame_end)
import json
dump = dict(camera=dict(location=list(cpos), lens=cam.data.lens, shift_y=cam.data.shift_y), frames=[])
shoes = bpy.data.objects['Shoes']; dg = bpy.context.evaluated_depsgraph_get()
rest = np.array([v.co for v in shoes.data.vertices]); restw = np.array([shoes.matrix_world @ v.co for v in shoes.data.vertices])
SOLE = [np.nonzero((rest[:, 2] < rest[:, 2].min() + 0.015) & (sg * (rest[:, 0]) > 0))[0] for sg in (1, -1)]   # fixed sole vertex sets, Joe's left (+X) / right
for t in range(1, len(P) + 1):                    # per frame: Joe joints in image px (540x960), sole heights, sole centres
    sc.frame_set(t); dg = bpy.context.evaluated_depsgraph_get()
    J = {b: list(world_to_camera_view(sc, cam, joe.matrix_world @ joe.pose.bones['mixamorig:' + b].head)[:2]) for b in ORD}
    me = shoes.evaluated_get(dg).to_mesh(); V = np.array([shoes.matrix_world @ v.co for v in me.vertices]); shoes.evaluated_get(dg).to_mesh_clear()
    fl = np.array(joe.matrix_world @ joe.pose.bones['mixamorig:LeftFoot'].head); fr = np.array(joe.matrix_world @ joe.pose.bones['mixamorig:RightFoot'].head)
    left = np.linalg.norm(V - fl, axis=1) < np.linalg.norm(V - fr, axis=1)
    dump['frames'].append(dict(joints={b: [v[0] * 540, (1 - v[1]) * 960] for b, v in J.items()},
                               sole_min_z=[float(V[left, 2].min()), float(V[~left, 2].min())],
                               sole_xy=[V[SOLE[0], :2].mean(0).tolist(), V[SOLE[1], :2].mean(0).tolist()]))
json.dump(dump, open(f'{out}/joe_qa_dump.json', 'w'))
print('QA dump written')
if '--dump-only' not in sys.argv: bpy.ops.render.render(animation=True)

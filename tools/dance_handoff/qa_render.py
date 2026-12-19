"""QA renders of a Joe v3.1 dance clip (handoff pack). SCENE is the studio office scene (Warm Studio light, opened
read-only, never saved; its Joe is replaced in memory, room hidden except the floor) or the word `neutral` (a plain grey
studio built in memory, for use outside the studio). CLIP.blend holds Joe_Rig with the dance action assigned.

    python3 -I qa_render.py SCENE.blend|neutral CLIP.blend OUT_DIR --cam floor|front|three_quarter|hand_L|hand_R
            [--frames 1-158 | --frames 1,5,9] [--res 540x960] [--cam-json cameras.json]
            [--fit FIT.npz --guide GUIDE.npz] [--dump-cam FILE]
floor = the camera fitted to the reference video (fixed values from cameras.json, or solved from --fit/--guide).
front / three_quarter = static chest-height cameras that frame the whole clip.
"""
import sys, os, math, json
import bpy, numpy as np, mathutils
from mathutils import Vector, Matrix


def neutral_face():
    """Joe's face/eye/mouth morphs are stored at 1.0 in the rig file; Stage 6 keys every one per frame (default 0).
    Review renders outside the engine set them to 0 = the neutral face."""
    for o in bpy.data.objects:
        k = o.data.shape_keys if o.type == 'MESH' else None
        if k:
            if k.animation_data: k.animation_data.action = None
            for kb in k.key_blocks[1:]: kb.value = 0.0

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OFFICE, CLIP, OUT = a[:3]
CAM = a[a.index('--cam') + 1]
RX, RY = map(int, (a[a.index('--res') + 1] if '--res' in a else '540x960').split('x'))
fr_s = a[a.index('--frames') + 1] if '--frames' in a else '1-158'
FR = list(range(int(fr_s.split('-')[0]), int(fr_s.split('-')[1]) + 1)) if '-' in fr_s else [int(x) for x in fr_s.split(',')]
os.makedirs(OUT, exist_ok=True)
if OFFICE == 'neutral':
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
    sc.eevee.taa_render_samples = 16                     # QA renders: 16 samples keep noise far below motion energy
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.42, 0.40, 0.38, 1)
    bpy.ops.mesh.primitive_plane_add(size=12); fl = bpy.context.object; fl.name = 'floor'
    m = bpy.data.materials.new('floor'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (0.62, 0.45, 0.32, 1); fl.data.materials.append(m)
    for nm, e, loc in (('key', 600, (-2, -3, 3.5)), ('fill', 250, (3, -2, 2.5)), ('rim', 300, (0, 3, 3))):
        L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, 'AREA')); L.data.energy = e; L.data.size = 2; L.location = loc
        L.rotation_euler = (Vector((0, 0, 1)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(L)
else:
    bpy.ops.wm.open_mainfile(filepath=OFFICE); sc = bpy.context.scene
    old = bpy.data.objects.get('Joe_Rig')
    if old:
        for o in [old] + list(old.children_recursive): bpy.data.objects.remove(o, do_unlink=True)
with bpy.data.libraries.load(CLIP, link=False) as (s_, d_):
    d_.objects = [n for n in s_.objects if n in ('Joe_Rig', 'Arms', 'Eyes', 'Face', 'Hair', 'Legs', 'Mouth', 'Shoes', 'Shorts', 'TShirt')]
for o in d_.objects: sc.collection.objects.link(o)
joe = bpy.data.objects['Joe_Rig']
act = joe.animation_data.action if joe.animation_data and joe.animation_data.action else bpy.data.actions['JOE_DANCE_REF_01']
joe.animation_data_create(); joe.animation_data.action = act
if act.slots: joe.animation_data.action_slot = act.slots[0]
keep = {'floor'} | {c.name for c in joe.children}
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name not in keep: o.hide_render = True; o.hide_viewport = True
cam = bpy.data.objects.get('c') or bpy.data.objects.new('c', bpy.data.cameras.new('c'))
if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
sc.camera = cam; sc.render.resolution_x, sc.render.resolution_y = RX, RY; sc.render.image_settings.file_format = 'PNG'
cam.data.clip_start = 0.02; cam.data.shift_x = cam.data.shift_y = 0
sc.render.fps = 30; sc.render.fps_base = 1.0
CJ = json.load(open(a[a.index('--cam-json') + 1])) if '--cam-json' in a else {}
if CAM == 'floor' and 'floor' in CJ:
    c_ = CJ['floor']; cam.matrix_world = Matrix(c_['matrix_world']); cam.data.sensor_fit = c_['sensor_fit']
    cam.data.sensor_width = c_['sensor_width']; cam.data.sensor_height = c_['sensor_height']; cam.data.lens = c_['lens']
    cam.data.shift_x, cam.data.shift_y = c_['shift']
elif CAM == 'floor':
    fit = np.load(a[a.index('--fit') + 1]); rt = np.load(a[a.index('--guide') + 1]); g = fit['g']
    k = float(np.linalg.norm(rt['root_p'][:, :2] - rt['root_p'][:, :2].mean(0), axis=1).max() / max(np.linalg.norm(fit['Pw'][:, 0, :2] - fit['Pw'][:, 0, :2].mean(0), axis=1).max(), 1e-9))
    amean = fit['Pw'][:, 0, :2].mean(0); f_px, h, pitch, roll = np.exp(g[0]), g[1], g[2], g[3]
    def rodr(v):
        v = np.asarray(v, float); th = np.linalg.norm(v)
        if th < 1e-12: return np.eye(3)
        kx = v / th; K = np.array([[0, -kx[2], kx[1]], [kx[2], 0, -kx[0]], [-kx[1], kx[0], 0]]); return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K
    base = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
    R = rodr([0, 0, roll]) @ rodr([-pitch, 0, 0]) @ base; Rb = np.diag([1, -1, -1]) @ R
    cpos = np.array([(0 - amean[0]) * k, (-4.0 - amean[1]) * k, max(h * k, 0.03)]) + np.array(joe.location)
    cam.matrix_world = mathutils.Matrix.Translation(cpos) @ mathutils.Matrix(Rb.T.tolist()).to_4x4()
    cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36.0; cam.data.lens = f_px / 576.0 * 36.0
    from bpy_extras.object_utils import world_to_camera_view
    uv = fit['uv']; ref_sh, ref_an = uv[:, 5:7, 1].mean() / 1024, uv[:, 15:17, 1].mean() / 1024
    def rows():
        sh, an = [], []
        for t in range(1, 159, 5):
            sc.frame_set(t)
            for b in ('LeftArm', 'RightArm'): sh.append(1 - world_to_camera_view(sc, cam, joe.matrix_world @ joe.pose.bones['mixamorig:' + b].head).y)
            for b in ('LeftFoot', 'RightFoot'): an.append(1 - world_to_camera_view(sc, cam, joe.matrix_world @ joe.pose.bones['mixamorig:' + b].head).y)
        return np.mean(sh), np.mean(an)
    for _ in range(3):
        sh, an = rows(); cam.data.lens *= (ref_an - ref_sh) / (an - sh); sh, an = rows()
        cam.data.shift_y -= ((an + sh) / 2 - (ref_an + ref_sh) / 2)
elif CAM.startswith('hand_'):
    # hand close-up: follows the wrist each frame, from the front and a little to that side, 50 mm lens
    side = 'Left' if CAM == 'hand_L' else 'Right'
    cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24; cam.data.lens = 50
else:
    # readable cameras: chest height, whole body in frame over the clip, static
    P = []
    for t in range(1, 159, 4):
        sc.frame_set(t); P += [joe.matrix_world @ pb.head for pb in joe.pose.bones if pb.name.count(':') and not pb.name[-1].isdigit()]
        P.append(joe.matrix_world @ joe.pose.bones['mixamorig:Head'].tail)
    P = np.array(P); c = (P.min(0) + P.max(0)) / 2
    yaw = 0 if CAM == 'front' else 35                     # three_quarter: 35 deg to his left
    d = Vector((math.sin(math.radians(yaw)), -math.cos(math.radians(yaw)), 0))
    chest = joe.matrix_world @ joe.pose.bones['mixamorig:Spine2'].head
    cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24; cam.data.lens = 50
    tv = 12 / 50; th = tv * RX / RY
    z = -d; x = z.cross(Vector((0, 0, 1))).normalized(); y = x.cross(z)
    tgt = Vector((c[0], c[1], c[2]))
    Q = P - np.array(tgt); px, py, pz = Q @ np.array(x), Q @ np.array(y), Q @ np.array(-d)
    dist = max(np.abs(px).max() * 1.15 / th, np.abs(py).max() * 1.10 / tv) + pz.max()
    loc = Vector((tgt.x, tgt.y, chest.z)) + d * dist          # camera at chest height, looking level-ish at the body centre
    cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
if '--dump-cam' in a:
    json.dump({CAM: dict(matrix_world=[list(r) for r in cam.matrix_world], lens=cam.data.lens, sensor_fit=cam.data.sensor_fit,
                         sensor_width=cam.data.sensor_width, sensor_height=cam.data.sensor_height, shift=[cam.data.shift_x, cam.data.shift_y],
                         resolution=[RX, RY])}, open(a[a.index('--dump-cam') + 1], 'w'), indent=1)
print('camera', CAM, [round(v, 3) for v in cam.location], 'lens %.1f' % cam.data.lens)
for t in FR:
    if '--resume' in sys.argv and os.path.exists(f'{OUT}/joe_{t:04d}.png') and os.path.getsize(f'{OUT}/joe_{t:04d}.png') > 0: continue
    sc.frame_set(t)
    if CAM.startswith('hand_'):
        hb = joe.pose.bones['mixamorig:' + side + 'Hand']; hc = joe.matrix_world @ ((hb.head + hb.tail * 2) / 3)
        sgn = 1 if side == 'Left' else -1; loc = hc + Vector((0.12 * sgn, -0.55, 0.05))
        cam.location = loc; cam.rotation_euler = (hc - loc).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'{OUT}/joe_{t:04d}.png'; neutral_face(); bpy.ops.render.render(write_still=True)
print('RENDERED', len(FR))

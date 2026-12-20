"""Render the regression motion set on one rig in the Warm Studio office light (released scene opened read-only, never saved;
room hidden except the floor). The scene's own Joe is replaced in memory by Joe appended from RIG.blend, so the old and new
rigs go through exactly the same steps. Also dumps every deformed vertex of every Joe mesh per frame (float32) for the
numeric check.

    python3 -I regress_render.py RIG.blend BODIES.pkl OUTDIR [--clips A,B] [--res 360x640] [--no-render]
"""
import sys, os, pickle, math
import bpy, numpy as np
from mathutils import Matrix, Vector


def neutral_face():
    """Joe's face/eye/mouth morphs are stored at 1.0 in the rig file; Stage 6 keys every one per frame (default 0).
    Review renders outside the engine set them to 0 = the neutral face."""
    for o in bpy.data.objects:
        k = o.data.shape_keys if o.type == 'MESH' else None
        if k:
            if k.animation_data: k.animation_data.action = None
            for kb in k.key_blocks[1:]: kb.value = 0.0

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
RIG, BOD, OUT = a[:3]
CLIPS = a[a.index('--clips') + 1].split(',') if '--clips' in a else None
RX, RY = map(int, (a[a.index('--res') + 1] if '--res' in a else '360x640').split('x'))
OFFICE = '/home/claude/work/releases/ENV_WARM_STUDIO_v1.0/scenes/MC01_STAGE5_1_Office.blend'
bpy.ops.wm.open_mainfile(filepath=OFFICE)
sc = bpy.context.scene
old = bpy.data.objects['Joe_Rig']
for o in [old] + list(old.children_recursive): bpy.data.objects.remove(o, do_unlink=True)
with bpy.data.libraries.load(RIG, link=False) as (src, dst):
    dst.objects = [n for n in src.objects if n in ('Joe_Rig', 'Arms', 'Eyes', 'Face', 'Hair', 'Legs', 'Mouth', 'Shoes', 'Shorts', 'TShirt')]
for o in dst.objects: sc.collection.objects.link(o)
arm = bpy.data.objects['Joe_Rig']; joe = [o for o in arm.children if o.type == 'MESH']
for o in bpy.data.objects:
    if o.type == 'MESH' and o not in joe and o.name != 'floor': o.hide_render = True; o.hide_viewport = True
cam = bpy.data.objects.get('c') or bpy.data.objects.new('c', bpy.data.cameras.new('c'))
if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
sc.camera = cam; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24; cam.data.clip_start = 0.05; cam.data.shift_x = cam.data.shift_y = 0
sc.render.resolution_x, sc.render.resolution_y = RX, RY; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
order = sorted(arm.pose.bones, key=lambda b: len(b.parent_recursive))
for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
B = pickle.load(open(BOD, 'rb'))
VIEW = {'WALK': (25, 8), 'GESTURE': (0, 5), 'GESTURE2': (25, 5), 'IDLE': (-25, 5), 'SOFA': (20, 12), 'BED': (75, 40)}   # yaw off his front, elevation


def pose(fr):
    for pb in order:
        if pb.name in fr: pb.matrix = Matrix(fr[pb.name]) @ pb.bone.matrix_local
        bpy.context.view_layer.update()


for clip, body in B.items():
    if CLIPS and clip not in CLIPS: continue
    od = f'{OUT}/{clip}'; os.makedirs(od, exist_ok=True)
    arm.matrix_world = Matrix(body['M'])
    pts = []
    for fr in body['mats'][::5]:
        pose(fr); pts += [arm.matrix_world @ pb.head for pb in arm.pose.bones if pb.name in fr] + [arm.matrix_world @ arm.pose.bones['mixamorig:Head'].tail]
    P = np.array(pts); c = (P.min(0) + P.max(0)) / 2
    fr = body['mats'][len(body['mats']) // 2]; pose(fr)
    L = arm.matrix_world @ arm.pose.bones['mixamorig:LeftUpLeg'].head - arm.matrix_world @ arm.pose.bones['mixamorig:RightUpLeg'].head
    L.z = 0; L.normalize(); F = L.cross(Vector((0, 0, 1)))            # his forward (rig faces -Y with left = +X)
    yaw, el = VIEW.get(clip, (0, 5)); d = Matrix.Rotation(math.radians(yaw), 3, 'Z') @ F
    d = (d * math.cos(math.radians(el)) + Vector((0, 0, math.sin(math.radians(el))))).normalized()
    cam.data.lens = 50; tv = 12 / 50; th = tv * RX / RY                 # tan of half fov (vertical sensor 24 mm)
    z = -d; x = z.cross(Vector((0, 0, 1))).normalized(); y = x.cross(z)  # camera right / up / forward(-d)
    Q = P - np.array(c); px, py, pz = Q @ np.array(x), Q @ np.array(y), Q @ np.array(-d)
    dist = max(np.abs(px).max() * 1.12 / th, np.abs(py).max() * 1.12 / tv) + pz.max()
    loc = Vector(c) + d * dist; cam.location = loc; cam.rotation_euler = (Vector(c) - loc).to_track_quat('-Z', 'Y').to_euler()
    verts = []
    for i, fr in enumerate(body['mats']):
        pose(fr); dg = bpy.context.evaluated_depsgraph_get()
        vs = []
        for o in sorted(joe, key=lambda o: o.name):
            e = o.evaluated_get(dg); me = e.to_mesh(); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
            vs.append(co.reshape(-1, 3)); e.to_mesh_clear()
        verts.append(np.concatenate(vs))
        if '--no-render' not in a:
            sc.render.filepath = f'{od}/f{i:03d}.png'; neutral_face(); bpy.ops.render.render(write_still=True)
    np.save(f'{od}/verts.npy', np.array(verts))
    print('CLIP', clip, len(body['mats']), 'frames', flush=True)
print('DONE')

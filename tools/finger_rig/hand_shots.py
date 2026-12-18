"""Close-up hand renders (Cycles, CPU) on the v3.1 rig. Opens the rig blend read-only (nothing saved).

    python3 -I hand_shots.py RIG.blend SPEC.json OUTDIR [--res 480] [--spp 16]

SPEC: {"shots": [{"name": str, "side": "Left"|"Right", "views": ["back","palm","side","front"],
                  "sliders": {prop: value}, "pose": {bone: [w,x,y,z]}, "pose_file": path (hand_poses.json), "pose_name": str}]}
Only the Arms mesh is shown (the body would block palm views). The hand stays where the rest pose puts it.
"""
import sys, json, os, math
import bpy, numpy as np
from mathutils import Vector, Quaternion, Matrix

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
RIG, SPEC, OUT = args[:3]
RES = int(args[args.index('--res') + 1]) if '--res' in args else 480
SPP = int(args[args.index('--spp') + 1]) if '--spp' in args else 16
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=RIG)
sc = bpy.context.scene; arm = bpy.data.objects['Joe_Rig']
for o in bpy.data.objects:
    if o.type == 'MESH': o.hide_render = o.name not in ('Arms',)
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.render.resolution_x = sc.render.resolution_y = RES; sc.render.film_transparent = False
w = sc.world or bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.52, 0.5, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.6
key = bpy.data.objects.new('key', bpy.data.lights.new('key', 'AREA')); key.data.energy = 60; key.data.size = 0.6; sc.collection.objects.link(key)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.lens = 50; cam.data.clip_start = 0.01; sc.collection.objects.link(cam); sc.camera = cam
FINGER = [pb for pb in arm.pose.bones if pb.name[-1].isdigit() and 'Hand' in pb.name]
PROPS = [k for k in arm.keys() if k.startswith(('curl_', 'spread_'))]


def palm_frame(side):
    bpy.context.view_layer.update()
    m = {f: arm.matrix_world @ arm.pose.bones[f'mixamorig:{side}Hand{f}1'].head for f in ('Index', 'Middle', 'Ring', 'Pinky')}
    H = arm.matrix_world @ arm.pose.bones[f'mixamorig:{side}Hand'].head
    fwd = (sum(m.values(), Vector()) / 4 - H).normalized(); lat = m['Index'] - m['Pinky']; lat = (lat - lat.dot(fwd) * fwd).normalized()
    nrm = fwd.cross(lat) if side == 'Left' else lat.cross(fwd)        # palmar in both hands
    rl = lat if side == 'Left' else lat                                # radial (thumb side)
    return H, fwd, rl, nrm, (sum(m.values(), Vector()) / 4)


def look(obj, loc, tgt, up=Vector((0, 0, 1))):
    obj.location = loc; d = (tgt - loc).normalized()
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def apply(shot):
    for pb in FINGER: pb.rotation_quaternion = Quaternion()
    for p in PROPS: arm[p] = 0.0
    pose = dict(shot.get('pose', {}))
    if shot.get('pose_file'):
        lib = json.load(open(shot['pose_file'])); P = lib['poses'][shot['pose_name']]
        for side in ([shot['side']] if shot.get('one_side') else ['Left', 'Right']):
            for b, q in P['bones'][side].items(): pose[b] = q
    for b, q in pose.items(): arm.pose.bones[b].rotation_quaternion = Quaternion(q)
    for p, v in shot.get('sliders', {}).items(): arm[p] = v
    for b, q in shot.get('body', {}).items(): arm.pose.bones[b].rotation_mode = 'QUATERNION'; arm.pose.bones[b].rotation_quaternion = Quaternion(q)
    arm.update_tag(); bpy.context.view_layer.update()


spec = json.load(open(SPEC)); done = []
for shot in spec['shots']:
    apply(shot); side = shot.get('side', 'Left')
    H, fwd, lat, nrm, mc = palm_frame(side); C = H + (mc - H) * 1.15
    dist = shot.get('dist', 0.42)
    for view in shot.get('views', ['back', 'palm', 'side']):
        dirv = {'back': -nrm, 'palm': nrm, 'side': lat, 'front': fwd, 'ulnar': -lat}[view]
        if view == 'front': up = -nrm
        cl = C + dirv * dist + Vector((0, 0, 0.0001)); look(cam, cl, C)
        # roll the camera so the fingers point up in the image (fingers = fwd), except front view
        upv = fwd if view != 'front' else -nrm
        d = (C - cl).normalized(); x = upv.cross(-d)
        if x.length > 1e-6:
            x.normalize(); y = (-d).cross(x); cam.matrix_world = Matrix((x, y, -d)).transposed().to_4x4() @ Matrix.Identity(4); cam.location = cl
        look(key, C + (dirv * 0.6 + Vector((0, 0, 0.5))).normalized() * 0.9, C)
        fn = f'{OUT}/{shot["name"]}_{side[0]}_{view}.png'; sc.render.filepath = fn
        bpy.ops.render.render(write_still=True); done.append(fn)
print('RENDERED', len(done))

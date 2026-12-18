"""Controller grip test on MC_01 v3.1 (hands): the approved held pose JOE_SIT_SOFA_GAMING (built by stage6_pose_hold.apply
from the approved Stage 2 idle, exactly as the engine does) in the Home Kit living room, the approved game controller placed
by the pose's own pad matrices, and both hands closed on it with the contact solver (fingers wrap the grips, thumbs rest on
top). Released scene and library files are opened read-only; nothing is saved.

    python3 -I grip_controller.py RIG.blend CONTROLLER.blend POSE_HOLD.py LIBRARY_POSES.json OUTDIR [--frames 60] [--no-render] [--res 540x960]
"""
import sys, os, json, math, importlib.util
import bpy, numpy as np
from mathutils import Matrix, Vector, Quaternion, Euler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grab


def neutral_face():
    """Joe's face/eye/mouth morphs are stored at 1.0 in the rig file; Stage 6 keys every one per frame (default 0).
    Review renders outside the engine set them to 0 = the neutral face."""
    for o in bpy.data.objects:
        k = o.data.shape_keys if o.type == 'MESH' else None
        if k:
            if k.animation_data: k.animation_data.action = None
            for kb in k.key_blocks[1:]: kb.value = 0.0

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
RIG, PAD, PHP, LIB, OUT = a[:5]
NF = int(a[a.index('--frames') + 1]) if '--frames' in a else 60
RX, RY = map(int, (a[a.index('--res') + 1] if '--res' in a else '720x720').split('x'))
W = '/home/claude/work'; os.makedirs(f'{OUT}/frames', exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=f'{W}/s2/pkg/MC01_v3_UB_stage2.blend'); src = bpy.data.objects['Joe_Rig']
ad = src.animation_data or src.animation_data_create(); act = bpy.data.actions['COMBO2_IDLE_SHRUG']; ad.action = act
if act.slots: ad.action_slot = act.slots[0]
idle = []
for f in range(NF):
    bpy.context.scene.frame_set(f); idle.append({pb.name: [list(r) for r in (pb.matrix @ pb.bone.matrix_local.inverted())] for pb in src.pose.bones})
M0 = [list(r) for r in src.matrix_world]
rest = {b.name: dict(head=list(b.head_local), tail=list(b.tail_local), parent=b.parent.name if b.parent else None) for b in src.data.bones}
sp = importlib.util.spec_from_file_location('stage6_pose_hold', PHP); PH = importlib.util.module_from_spec(sp); sp.loader.exec_module(PH)
spec = dict(json.load(open(LIB))['poses']['JOE_SIT_SOFA_GAMING'], pose='JOE_SIT_SOFA_GAMING')
OVR = {}
if '--spec' in a:                                   # pose parameter overrides for the finger-grip variant, e.g. hand_roll_deg=-70,pad_lift_m=0.03
    for kv in a[a.index('--spec') + 1].split(','): k, v = kv.split('='); OVR[k] = float(v)
spec.update(OVR)
body, pads, rep_pose = PH.apply(dict(mats=idle, states=[{} for _ in idle], key='idle'), spec, M0, rest, fps=30)

bpy.ops.wm.open_mainfile(filepath=f'{W}/releases/ENV_HOME_KIT_v1.0/scenes/HK_living.blend'); sc = bpy.context.scene
old = bpy.data.objects.get('Joe_Rig')
if old:
    for o in [old] + list(old.children_recursive): bpy.data.objects.remove(o, do_unlink=True)
with bpy.data.libraries.load(RIG, link=False) as (s_, d_):
    d_.objects = [n for n in s_.objects if n in ('Joe_Rig', 'Arms', 'Eyes', 'Face', 'Hair', 'Legs', 'Mouth', 'Shoes', 'Shorts', 'TShirt')]
for o in d_.objects: sc.collection.objects.link(o)
arm = bpy.data.objects['Joe_Rig']; arm.matrix_world = Matrix(M0); arms = bpy.data.objects['Arms']
with bpy.data.libraries.load(PAD, link=False) as (s_, d_): d_.objects = list(s_.objects)
padE = bpy.data.objects.new('HOLD_controller', None); sc.collection.objects.link(padE)
for o in d_.objects:
    sc.collection.objects.link(o)
    if o.parent is None: o.parent = padE
PADS = list(d_.objects)
order = sorted(arm.pose.bones, key=lambda b: len(b.parent_recursive))
for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'


def pose(i):
    fr = body['mats'][i]
    for pb in order:
        if pb.name in fr: pb.matrix = Matrix(fr[pb.name]) @ pb.bone.matrix_local
        bpy.context.view_layer.update()
    global BASIS0
    if BASIS0 is None: BASIS0 = {n: arm.pose.bones[n].matrix_basis.copy() for n in ARMCHAIN}
    elif LOCK_ARMS:                                   # holding a pad, the arms keep their frame-0 pose relative to the torso
        for n in ARMCHAIN: arm.pose.bones[n].matrix_basis = BASIS0[n]
        bpy.context.view_layer.update()
    padE.matrix_world = pad_at(i); bpy.context.view_layer.update()


LOCK_ARMS = '--free-arms' not in a
BASIS0 = None
ARMCHAIN = [f'mixamorig:{sd}{b}' for sd in ('Left', 'Right') for b in ('Shoulder', 'Arm', 'ForeArm', 'Hand')]
FOLLOW = '--pad-mount' not in a          # default: the pad rides with the hands (held), not with the pose's own mount
H0 = None


def hands_frame():
    L = arm.matrix_world @ arm.pose.bones['mixamorig:LeftHand'].matrix; R = arm.matrix_world @ arm.pose.bones['mixamorig:RightHand'].matrix
    q = L.to_quaternion().slerp(R.to_quaternion(), 0.5); M = q.to_matrix().to_4x4(); M.translation = (L.translation + R.translation) / 2
    return M


def pad_at(i):
    global H0
    if not FOLLOW: return Matrix(pads[i])
    if H0 is None: H0 = hands_frame()
    return hands_frame() @ H0.inverted() @ Matrix(pads[0])


pose(0); bvh = grab.prop_bvh(PADS); fingers = {}; solver = {}
F4 = ('Index', 'Middle', 'Ring', 'Pinky')
for side in ('Left', 'Right'):
    flip = (lambda e: (e[0], -e[1], -e[2])) if side == 'Right' else (lambda e: e)
    st = {f: [flip((0, 0, 0))] * 3 for f in F4}; st['Thumb'] = [flip((-25, 0, 30)), flip((-10, 0, 0)), flip((-10, 0, 0))]
    mx = {f: [flip((85, 0, 0)), flip((105, 0, 0)), flip((80, 0, 0))] for f in F4}; mx['Thumb'] = [flip((15, 0, -30)), flip((45, 0, 0)), flip((60, 0, 0))]
    p, r = grab.close_on(arm, arms, side, bvh, st, mx, fingers=F4 + ('Thumb',), margin=0.002); fingers.update(p); solver.update(r)
print('SOLVER', json.dumps(solver))
rep = dict(arms_locked_to_torso=LOCK_ARMS, pad_follows_hands=FOLLOW, pose=rep_pose['pose'], spec_overrides=OVR, frames=[], solver=solver, fingers=fingers)
# camera: in front of him, a little to the side, chest height, framing torso + hands + controller
pose(0)
hips = arm.matrix_world @ arm.pose.bones['mixamorig:Hips'].head; head = arm.matrix_world @ arm.pose.bones['mixamorig:Head'].head
hw = math.radians(spec['heading']); Fw = Vector((math.sin(hw), -math.cos(hw), 0))
tgt = Vector((pads[0][0][3], pads[0][1][3], pads[0][2][3])) + Vector((0, 0, 0.04))   # close-up on the hands and the controller
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24; cam.data.lens = 50; cam.data.clip_start = 0.05
view = (Matrix.Rotation(math.radians(-25), 3, 'Z') @ Fw).normalized()
loc = tgt + view * 0.75 + Vector((0, 0, 0.45)); cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
sc.render.resolution_x, sc.render.resolution_y = RX, RY; sc.render.image_settings.file_format = 'PNG'
for b, q in fingers.items(): arm.pose.bones[b].rotation_quaternion = Quaternion(q)
for i in range(NF):
    pose(i); bv = grab.prop_bvh(PADS)
    con = {sd: grab.contact_report(arms, bv, sd) for sd in ('Left', 'Right')}
    rep['frames'].append(dict(frame=i, contact={sd: {f: v['min_mm'] for f, v in c.items()} for sd, c in con.items()}))
    if '--no-render' not in a and ('--still' not in a or i == 0): sc.render.filepath = f'{OUT}/frames/f{i:03d}.png'; neutral_face(); bpy.ops.render.render(write_still=True)
mins = {sd: {f: min(fr_['contact'][sd][f] for fr_ in rep['frames']) for f in ('Thumb',) + F4} for sd in ('Left', 'Right')}
maxs = {sd: {f: max(fr_['contact'][sd][f] for fr_ in rep['frames']) for f in ('Thumb',) + F4} for sd in ('Left', 'Right')}
rep['summary'] = dict(min_mm=mins, max_mm=maxs, camera=dict(loc=list(loc), lens=50))
json.dump(rep, open(f'{OUT}/controller_report.json', 'w'), indent=1)
print('SUMMARY', json.dumps(rep['summary']))

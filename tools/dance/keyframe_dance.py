"""JOE_DANCE_REF_01 v2: pose-to-pose keyframe animation timed to the reference (owner O22 redo).

Key poses (KEYS below, 0-based reference frames) are built on Joe's rig: arms/wrists/torso angles start from the v1 capture
(used only as a guide for angles at the key frames), then the body is posed by hand-set rules per key: hip pop (pelvis
tilt from the reference hip line, amplified), counter-tilted shoulders, soft knees + pelvis drop, head looking forward/down,
and a hand shape from the v3.1 hand-pose library. Between keys the animation is a spline (cubic Hermite, Catmull-Rom tangents,
eased to a stop on holds and snap hits) with overlap: hips lead, torso, arms on the beat, then hands, fingers and head
follow. Snap hits get a small anticipation. Legs: feet stay on v1's locked plants (no slide, flat soles), 2-bone IK with
the knees bent forward, pelvis lowered where a leg cannot reach. The rig file is opened read-only; outputs are new files.

    python3 -I keyframe_dance.py RIG.blend JOE_A7.npz DW.npz HAND_POSES.json OUT_DIR [--no-fingers]
Outputs: OUT_DIR/JOE_DANCE_REF_01.blend (action JOE_DANCE_REF_01, frames 1..158), dance_v2.npz (per-frame local quats),
         keys_v2.json (the key list with every per-key value used).
"""
import sys, os, json, math
import bpy, numpy as np
from mathutils import Matrix, Vector, Quaternion, Euler

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
RIG, GUIDE, DW, HP, OUT = a[:5]
FINGERS = '--no-fingers' not in a
os.makedirs(OUT, exist_ok=True)
N = 158; PFX = 'mixamorig:'

# ------------------------------------------------------------------ key list (reference frame, type, hands, overrides)
# type: flow = keeps moving through the key; snap = hit (accelerates in, lands on the frame, anticipation before);
#       hold:n = arrives and holds n frames.  Hands: shape names from the hand library (+ CUP = relaxed, slightly curled).
#       head = (yaw, pitch_down, roll) deg added to the rule; tilt = extra pelvis tilt deg; drop = extra pelvis drop m.
KEYS = [
    dict(f=0, t='flow', R='CUP', L='RELAXED', head=(0, 0, 8), note='R hand rests on the front of the thigh (reference: on the crotch), L hand out low, head tilted to his right'),
    dict(f=4, t='snap', R='CUP', L='OPEN_UP', note='L hand flicks up, fingers up'),
    dict(f=9, t='flow', R='CUP', L='OPEN_UP', drop=0.03, note='knees bend, hand stays up'),
    dict(f=14, t='flow', R='CUP', L='OPEN_UP', note='fingers up, hip pops to his left'),
    dict(f=19, t='snap', R='CUP', L='OPEN_UP', note='fingers up end (stop, then the turn)'),
    dict(f=22, t='flow', R='CUP', L='POINT', head=(10, 0, 0), note='turn starts: L hand at the chest, R hand to the hip'),
    dict(f=25, t='flow', R='RELAXED', L='RELAXED', head=(15, 0, 0), note='turned to his left, both arms out low'),
    dict(f=28, t='snap', R='THUMBS_UP', L='CUP', head=(15, 0, 0), note='thumbs-up comes up'),
    dict(f=32, t='flow', R='THUMBS_UP', L='CUP', head=(10, 0, -5), note='thumbs-up'),
    dict(f=36, t='snap', R='THUMBS_UP', L='CUP', drop=0.03, note='knees knock in, thumbs-up hit'),
    dict(f=40, t='flow', R='CUP', L='SPREAD', note='front again, L hand out spread'),
    dict(f=45, t='snap', R='CUP', L='OPEN_UP', note='L hand up, fingers up'),
    dict(f=49, t='flow', R='CUP', L='OPEN_UP', head=(0, 0, -6)),
    dict(f=52, t='snap', R='SPREAD_DOWN', L='CUP', note='R hand spread, fingers pointing down'),
    dict(f=55, t='flow', R='SPREAD_DOWN', L='CUP'),
    dict(f=58, t='flow', R='SPREAD_DOWN', L='CUP'),
    dict(f=61, t='snap', R='RAISED', L='CUP', note='R hand raised'),
    dict(f=67, t='flow', R='RAISED', L='CUP'),
    dict(f=71, t='flow', R='RAISED', L='CUP', note='raised hand highest'),
    dict(f=74, t='flow', R='RAISED', L='CUP'),
    dict(f=77, t='snap', R='THUMBS_UP', L='CUP', head=(0, 0, 0), note='faces front, hand at the shoulder'),
    dict(f=80, t='flow', R='CUP', L='CUP', note='both hands down to the thighs (reference: crotch)'),
    dict(f=84, t='hold:1', R='CUP', L='CUP'),
    dict(f=88, t='snap', R='CUP', L='POINT', note='L hand points out'),
    dict(f=96, t='flow', R='CUP', L='CUP', drop=0.02, note='both hands low'),
    dict(f=101, t='snap', R='POINT', L='CUP', note='R hand points out'),
    dict(f=106, t='flow', R='CUP', L='CUP'),
    dict(f=110, t='snap', R='CUP', L='POINT_DOWN', note='L hand points down'),
    dict(f=114, t='flow', R='CUP', L='POINT'),
    dict(f=117, t='snap', R='CUP', L='POINT_DOWN'),
    dict(f=121, t='flow', R='CUP', L='POINT_DOWN'),
    dict(f=127, t='snap', R='CUP', L='POINT', note='L hand points out'),
    dict(f=131, t='flow', R='CUP', L='CUP'),
    dict(f=136, t='flow', R='CUP', L='RELAXED'),
    dict(f=139, t='snap', R='POINT', L='CUP', drop=0.03, note='knees bow, R hand points out'),
    dict(f=145, t='flow', R='CUP', L='CUP'),
    dict(f=149, t='snap', R='CUP', L='POINT_DOWN', note='L hand points down'),
    dict(f=153, t='snap', R='CUP', L='POINT', note='L hand points out'),
    dict(f=157, t='flow', R='CUP', L='CUP'),
]
DROP_KEYS = [int(x) for x in os.environ.get('DANCE_DROP', '9,49,55,67,74,114,121,131,145').split(',') if x]   # flow keys left out (fewer mid-move bumps)
KEYS = [k for k in KEYS if k['f'] not in DROP_KEYS]
TILT_GAIN, SH_GAIN = 1.6, 1.0           # hip pop amplified for Joe's human proportions
BASE_DROP = 0.035                        # soft knees everywhere (pelvis lowered 3.5 cm from straight-leg height)
HEAD_PITCH = 14.0                        # looks forward and a little down
OFF = dict(json.loads(os.environ['DANCE_OFF'])) if 'DANCE_OFF' in os.environ else dict(hips=2, torso=1, arms=0, hands=-1, fingers=-2, head=-2)   # overlap: + = earlier (leads), - = later (follows)

# ------------------------------------------------------------------ guide + measured signals
G = np.load(GUIDE); QG = G['quat']; ORDER = list(G['order']); HL = G['hips_loc']
from scipy.ndimage import gaussian_filter1d
kp = gaussian_filter1d(np.load(DW)['kp'].astype(float), 1.2, axis=0)
def img_ang(a_, b_):
    v = kp[:, b_] - kp[:, a_]; return np.degrees(np.arctan2(-v[:, 1], v[:, 0])) - 1.3   # camera roll 1.3 deg
HIP_T = img_ang(12, 11); SH_T = img_ang(6, 5)
anc = (kp[:, 15] + kp[:, 16]) / 2; hc = (kp[:, 11] + kp[:, 12]) / 2; LL = np.linalg.norm(hc - anc, axis=1)
COMP = np.clip(1 - LL / np.percentile(LL, 95), 0, 0.12)
HPL = json.load(open(HP))['poses']
JL = {'_palm': {'nrm': [-0.8368889573008502, -0.16462338551234681, -0.5220306639368505]}}   # left palmar normal at rest, from tools/finger_rig/joints_L.json (MC_01 v3.1)

bpy.ops.wm.open_mainfile(filepath=RIG)
arm = bpy.data.objects['Joe_Rig']; P = arm.pose.bones; assert arm.matrix_world == Matrix.Identity(4)
for pb in P: pb.rotation_mode = 'QUATERNION'
UPPER = ['Hips', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head', 'LeftShoulder', 'LeftArm', 'LeftForeArm', 'LeftHand',
         'RightShoulder', 'RightArm', 'RightForeArm', 'RightHand']
LEGS = ['LeftUpLeg', 'LeftLeg', 'LeftFoot', 'LeftToeBase', 'RightUpLeg', 'RightLeg', 'RightFoot', 'RightToeBase']
FING = [pb.name for pb in P if pb.name[-1].isdigit() and 'Hand' in pb.name]
CHAIN = {'Hips': 'hips', 'Spine': 'torso', 'Spine1': 'torso', 'Spine2': 'torso', 'Neck': 'head', 'Head': 'head',
         'LeftShoulder': 'arms', 'LeftArm': 'arms', 'LeftForeArm': 'arms', 'RightShoulder': 'arms', 'RightArm': 'arms',
         'RightForeArm': 'arms', 'LeftHand': 'hands', 'RightHand': 'hands'}


def upd(): bpy.context.view_layer.update()
def W(b): return arm.matrix_world @ P[PFX + b].head
def qavg(qs):
    q0 = qs[0]; acc = np.zeros(4)
    for q in qs: acc += q if np.dot(q, q0) >= 0 else -q
    return acc / np.linalg.norm(acc)


def set_guide(f, legs=True):
    for i, b in enumerate(ORDER):
        if not legs and b in LEGS: continue
        P[PFX + b].rotation_quaternion = qavg([QG[min(N - 1, max(0, g)), i] for g in (f - 1, f, f + 1)])
    P[PFX + 'Hips'].location = HL[max(0, f - 1):f + 2].mean(0).tolist()
    for n in FING: P[n].rotation_quaternion = Quaternion()
    upd()


def rot_world(b, pivot, R):
    """rotate bone b (and so its children) by world rotation R about pivot."""
    pb = P[PFX + b]; M = Matrix.Translation(pivot) @ R.to_matrix().to_4x4() @ Matrix.Translation(-pivot)
    pb.matrix = M @ pb.matrix; upd()


def line_angle(a_, b_):
    v = W(b_) - W(a_); return math.degrees(math.atan2(v.z, v.x))


def tilt_to(b_rot, a_, b_, target, axis=Vector((0, 1, 0))):
    """turn bone b_rot about the camera axis so the a_->b_ line (Joe's right->left) reads at target deg on screen."""
    piv = W(b_rot); cur = line_angle(a_, b_); d = target - cur
    rot_world(b_rot, piv, Quaternion(axis, math.radians(-d)))
    if abs(line_angle(a_, b_) - target) > abs(d):         # wrong way round: undo twice
        rot_world(b_rot, piv, Quaternion(axis, math.radians(2 * d)))


def hand_shape(side, name):
    if name in ('CUP',): base, k = 'FIST', 0.28
    elif name == 'OPEN_UP': base, k = 'OPEN_PALM', 1.0
    elif name == 'SPREAD_DOWN': base, k = 'SPREAD', 1.0
    elif name == 'RAISED': base, k = 'FIST', 0.18
    elif name == 'POINT_DOWN': base, k = 'POINT', 1.0
    else: base, k = name, 1.0
    out = {}
    for b, q in HPL[base]['bones'][side].items(): out[b] = list(Quaternion().slerp(Quaternion(q), k))
    return out


def qlerp(qa, qb, t):
    """slerp that also extrapolates (t < 0 or > 1)."""
    qa, qb = Quaternion(qa), Quaternion(qb)
    if qa.dot(qb) < 0: qb = -qb
    d = qa.inverted() @ qb; ax, ang = d.to_axis_angle()
    return qa @ Quaternion(ax, ang * t)


def torso_yaw():
    v = W('LeftArm') - W('RightArm'); return math.degrees(math.atan2(v.y, v.x))     # 0 = square to the camera


def set_head(yaw, pitch, roll):
    """head (60%) + neck (40%) to a world look direction: forward = -Y turned by yaw, pitched down, rolled."""
    R_t = Euler((0, 0, math.radians(yaw)), 'XYZ').to_quaternion() @ Quaternion((1, 0, 0), math.radians(pitch)) @ Quaternion((0, 1, 0), math.radians(roll))
    for b, w_ in (('Neck', 0.4), ('Head', 1.0)):
        pb = P[PFX + b]; rest = (arm.matrix_world @ pb.bone.matrix_local).to_quaternion()
        cur = (arm.matrix_world @ pb.matrix).to_quaternion(); par_delta = cur @ rest.inverted()
        tgt = par_delta.slerp(R_t, w_) if b == 'Neck' else R_t
        M = (tgt @ rest).to_matrix().to_4x4(); M.translation = (arm.matrix_world @ pb.matrix).translation
        pb.matrix = arm.matrix_world.inverted() @ M; upd()


# ------------------------------------------------------------------ explicit arm targets for the gesture keys (hand moments + points)
# hand = wrist position from the shoulder in Joe's body frame (out = away from the body on that side, fwd, up), metres;
# fingers / palm = directions in the same frame. Solved with 2-bone IK (elbow down and back), then the wrist is aimed.
ARM_T = {
    'OPEN_UP':     dict(hand=(0.16, 0.22, -0.08), fingers=(0.1, 0.0, 1.0), palm=(-1.0, 0.35, 0.0)),  # hand up by the shoulder, fingers up, palm turned in (inner wrist away from camera)
    'SPREAD_DOWN': dict(hand=(0.20, 0.26, -0.44), fingers=(0.45, 0.3, -1.0), palm=(0.0, -1.0, 0.0)), # out low at the side, fingers down, back of the hand to camera
    'POINT':       dict(hand=(0.16, 0.24, -0.40), fingers=(1.0, 0.6, -0.25), palm=(0.0, 0.0, -1.0)),  # low by the hip, points out and forward
    'CUP':         dict(hand=(0.03, 0.17, -0.50), fingers=(-0.3, 0.2, -1.0), palm=(-0.3, -1.0, 0.0)),    # resting hand on the front of the thigh (interpretation: not the crotch)
    'POINT_DOWN':  dict(hand=(0.20, 0.24, -0.42), fingers=(0.25, 0.3, -1.0), palm=(-1.0, 0.0, 0.0)),  # points down in front
}
HAND_TWIST_MAX, FOREARM_TWIST_MAX = 35.0, 70.0   # deg; Joe's rig has no twist bones
TWISTS = []


def body_frame(side):
    lat = (W('LeftArm') - W('RightArm')).normalized(); up = (W('Neck') - W('Spine')).normalized()
    fwd = lat.cross(up).normalized(); up = fwd.cross(lat).normalized()
    out = lat if side == 'Left' else -lat
    return lambda v: (out * v[0] + fwd * v[1] + up * v[2])


def hand_axes_local(side):
    """local (finger, palm) axes of the Hand bone, from the rest pose: fingers = bone Y, palm = palmar normal."""
    bn = arm.data.bones[PFX + side + 'Hand']; R = (arm.matrix_world @ bn.matrix_local).to_3x3()
    n = Vector(JL['_palm']['nrm']); n = n if side == 'Left' else Vector((-n.x, n.y, n.z))
    y = R.col[1].normalized(); n = (n - y * n.dot(y)).normalized()
    return R.inverted() @ y, R.inverted() @ n


def arm_ik(side, spec):
    F = body_frame(side); S = W(side + 'Arm'); T = S + F(spec['hand'])
    a_ = (P[PFX + side + 'ForeArm'].bone.head_local - P[PFX + side + 'Arm'].bone.head_local).length
    b_ = (P[PFX + side + 'Hand'].bone.head_local - P[PFX + side + 'ForeArm'].bone.head_local).length
    d = T - S; dist = min(d.length, (a_ + b_) * 0.999); dn = d.normalized()
    pole = F((0.35, -0.35, -1.0)); pole = (pole - dn * pole.dot(dn)).normalized()
    ca = (a_ * a_ + dist * dist - b_ * b_) / (2 * a_ * dist); sa = math.sqrt(max(0.0, 1 - ca * ca))
    E = S + dn * (a_ * ca) + pole * (a_ * sa); T = S + dn * dist
    for b, tgt, piv in ((side + 'Arm', E, S), (side + 'ForeArm', T, E)):
        pb = P[PFX + b]; y = (arm.matrix_world @ pb.matrix).to_3x3().col[1].normalized()
        rot_world(b, piv, y.rotation_difference((tgt - piv).normalized()))
    fy, fn_ = hand_axes_local(side)
    dy = F(spec['fingers']).normalized(); dp = F(spec['palm']); dp = (dp - dy * dp.dot(dy)).normalized()
    Rl = Matrix((fy, fn_, fy.cross(fn_))).transposed(); Rw = Matrix((dy, dp, dy.cross(dp))).transposed()
    pb = P[PFX + side + 'Hand']
    def aim():
        M = (Rw @ Rl.inverted()).to_4x4(); M.translation = (arm.matrix_world @ pb.matrix).translation
        pb.matrix = arm.matrix_world.inverted() @ M; upd()
    def twist():                                       # hand twist about its own bone axis, relative to the forearm (deg)
        q = pb.rotation_quaternion; return math.degrees(2 * math.atan2(q.y, q.w))
    aim(); tw = twist()
    if abs(tw) > HAND_TWIST_MAX:                       # no candy-wrapper wrist: the rest of the twist goes to the forearm
        fa = P[PFX + side + 'ForeArm']; ax = (arm.matrix_world @ fa.matrix).to_3x3().col[1].normalized()
        extra = max(-FOREARM_TWIST_MAX, min(FOREARM_TWIST_MAX, tw - math.copysign(HAND_TWIST_MAX, tw)))
        for sg in (1, -1):
            rot_world(side + 'ForeArm', W(side + 'ForeArm'), Quaternion(ax, math.radians(sg * extra))); aim()
            if abs(twist()) < abs(tw) - 1: break
            rot_world(side + 'ForeArm', W(side + 'ForeArm'), Quaternion(ax, math.radians(-sg * extra))); aim()
        if abs(twist()) > HAND_TWIST_MAX:              # still too much: keep the fingers' direction, let the palm roll back
            q = pb.rotation_quaternion; t = twist(); cl = math.copysign(HAND_TWIST_MAX, t)
            pb.rotation_quaternion = q @ Quaternion((0, 1, 0), math.radians(cl - t)); upd()
    TWISTS.append((side, round(twist(), 1)))
    return round((W(side + 'Hand') - T).length, 4)


ARM_FRONT_MIN = 0.04     # hand centre at least 4 cm in front of the chest centre (no arms behind the back)
def arm_in_front(side):
    """swing the upper arm forward about the shoulder line until the hand is in front of the torso; returns degrees swung."""
    lat = (W('LeftArm') - W('RightArm')).normalized(); up = (W('Neck') - W('Spine')).normalized()
    fwd = lat.cross(up).normalized(); piv = W(side + 'Arm'); swung = 0.0
    depth = lambda: (W(side + 'Hand') - W('Spine2')).dot(fwd)
    if depth() >= ARM_FRONT_MIN: return 0.0
    d0 = depth(); rot_world(side + 'Arm', piv, Quaternion(lat, math.radians(5)))
    sg = 1 if depth() > d0 else -1; rot_world(side + 'Arm', piv, Quaternion(lat, math.radians(-5)))
    while depth() < ARM_FRONT_MIN and swung < 120:
        rot_world(side + 'Arm', piv, Quaternion(lat, math.radians(sg * 5))); swung += 5
    return swung


KEYPOSE = []
for K in KEYS:
    f = K['f']; set_guide(f, legs=False)
    tilt_to('Hips', 'RightUpLeg', 'LeftUpLeg', TILT_GAIN * float(HIP_T[f]) + K.get('tilt', 0.0))
    tilt_to('Spine1', 'RightArm', 'LeftArm', SH_GAIN * float(SH_T[f]))
    ty = torso_yaw(); hy, hp, hr = K.get('head', (0, 0, 0))
    set_head(float(np.clip(0.4 * ty, -30, 30)) + hy, HEAD_PITCH + hp, -0.4 * float(SH_T[f]) + hr)
    swing, ikerr = {}, {}
    for sd, hk in (('Left', 'L'), ('Right', 'R')):
        spec = K.get('arm' + hk) or ARM_T.get(K[hk])
        if spec: ikerr[sd] = arm_ik(sd, spec); swing[sd] = 0.0
        else: swing[sd] = arm_in_front(sd)
    pose = {b: list(P[PFX + b].rotation_quaternion) for b in UPPER}
    if FINGERS:
        pose.update(hand_shape('Right', K['R'])); pose.update(hand_shape('Left', K['L']))
    drop = BASE_DROP + 0.5 * float(COMP[f]) + K.get('drop', 0.0)
    KEYPOSE.append(dict(f=f, t=K['t'], pose=pose, hips=list(P[PFX + 'Hips'].location), drop=drop,
                        measured=dict(hip_tilt=round(float(HIP_T[f]), 1), shoulder_tilt=round(float(SH_T[f]), 1), torso_yaw=round(ty, 1), arm_front_swing=swing, arm_ik_err=ikerr)))

# main hits keep the snap treatment (stop + anticipation); the other snap keys play as flow keys (smoother energy, O22 smoothness)
MAIN_HITS = [int(x) for x in os.environ.get('DANCE_HITS', '4,28,52,61,88,101,127,139').split(',')]
SMOOTH_HALF = int(os.environ.get('DANCE_SMOOTH', '3'))     # in-between smoothing: binomial kernel half-width (frames), off within 1 frame of a hit
for k in KEYPOSE:
    if k['t'] == 'snap' and k['f'] not in MAIN_HITS: k['t'] = 'flow'
# expand holds and anticipation into the timing list
TL = []
for i, k in enumerate(KEYPOSE):
    if k['t'] == 'snap' and i > 0:
        pf = KEYPOSE[i - 1]; fa = k['f'] - 3
        if fa > pf['f'] + 1:                               # anticipation: 3 frames before, a little back past the previous pose
            ant = {b: list(qlerp(pf['pose'][b], k['pose'][b], -0.12 if CHAIN.get(b) == 'arms' else 0.55)) for b in k['pose']}
            TL.append(dict(f=fa, pose=ant, hips=[p + 0.55 * (q - p) for p, q in zip(pf['hips'], k['hips'])], drop=pf['drop'] + 0.55 * (k['drop'] - pf['drop']), stop=False, anticip=True))
    stop = k['t'] != 'flow'
    TL.append(dict(f=k['f'], pose=k['pose'], hips=k['hips'], drop=k['drop'], stop=stop))
    if k['t'].startswith('hold'):
        n = int(k['t'].split(':')[1]); TL.append(dict(f=k['f'] + n, pose=k['pose'], hips=k['hips'], drop=k['drop'], stop=True))
TL.sort(key=lambda x: x['f'])
KF = np.array([k['f'] for k in TL], float)


def herm(t, vals, stops):
    """cubic Hermite through (KF, vals) at time t; Catmull-Rom tangents, zero tangent at stop keys."""
    t = min(max(t, KF[0]), KF[-1]); i = int(np.searchsorted(KF, t, side='right') - 1); i = min(i, len(KF) - 2)
    t0, t1 = KF[i], KF[i + 1]; u = (t - t0) / (t1 - t0); h = t1 - t0
    def tan(j):
        if stops[j] or j == 0 or j == len(KF) - 1: return np.zeros_like(vals[j])
        return (vals[j + 1] - vals[j - 1]) / (KF[j + 1] - KF[j - 1])
    m0, m1 = tan(i) * h, tan(i + 1) * h
    h00, h10, h01, h11 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u, -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
    return h00 * vals[i] + h10 * m0 + h01 * vals[i + 1] + h11 * m1


STOPS = [k['stop'] for k in TL]
BONES = list(TL[0]['pose'].keys())
QV = {}
for b in BONES:
    q = np.array([TL[j]['pose'][b] for j in range(len(TL))])
    for j in range(1, len(q)):
        if np.dot(q[j], q[j - 1]) < 0: q[j] = -q[j]
    QV[b] = q
HV = np.array([k['hips'] for k in TL]); DV = np.array([[k['drop']] for k in TL])


def chain_of(b):
    if b in CHAIN: return CHAIN[b]
    return 'fingers'


# ------------------------------------------------------------------ feet: one planted stance for the whole clip (interpretation:
# the reference stays on one spot; v1's per-frame plants crossed and pinched the feet). Hip-width-plus stance, toes out, flat soles.
STANCE_X, STANCE_Y, TOE_OUT = 0.135, 0.02, 10.0
FOOT = {s: [] for s in ('Left', 'Right')}; TOE = {s: [] for s in ('Left', 'Right')}
for s in ('Left', 'Right'):
    sg = 1 if s == 'Left' else -1; bn = arm.data.bones[PFX + s + 'Foot']
    M = Matrix.Rotation(math.radians(sg * TOE_OUT), 4, 'Z') @ (arm.matrix_world @ bn.matrix_local)
    M.translation = Vector((sg * STANCE_X, STANCE_Y, (arm.matrix_world @ bn.head_local).z + 0.005))
    FOOT[s] = [M.copy()] * N; TOE[s] = [Quaternion()] * N

LA = {s: (P[PFX + s + 'Leg'].bone.head_local - P[PFX + s + 'UpLeg'].bone.head_local).length for s in ('Left', 'Right')}
LB = {s: (P[PFX + s + 'Foot'].bone.head_local - P[PFX + s + 'Leg'].bone.head_local).length for s in ('Left', 'Right')}


KERN = np.array([math.comb(2 * SMOOTH_HALF, i) for i in range(2 * SMOOTH_HALF + 1)], float); KERN /= KERN.sum()
def sm(vals, t):
    """spline value at t, smoothed with the binomial kernel except next to a main hit (hits stay crisp)."""
    if SMOOTH_HALF == 0 or any(abs(t - h) <= 1 for h in MAIN_HITS): return herm(t, vals, STOPS)
    return sum(w * herm(t + i - SMOOTH_HALF, vals, STOPS) for i, w in enumerate(KERN))


def pose_upper(f):
    for b in BONES:
        t = f + OFF[chain_of(b)]; q = sm(QV[b], t); q = q / np.linalg.norm(q)
        P[(PFX + b) if not b.startswith(PFX) else b].rotation_quaternion = q
    P[PFX + 'Hips'].location = sm(HV, f + OFF['hips']).tolist(); upd()
    return float(sm(DV, f + OFF['hips'])[0])


def leg_ik(s, f):
    H = W(s + 'UpLeg'); T = FOOT[s][f].translation; a_, b_ = LA[s], LB[s]
    d = T - H; dist = min(d.length, a_ + b_ - 1e-4); dn = d.normalized()
    side = 1 if s == 'Left' else -1
    ff = FOOT[s][f].to_3x3().col[1]; ff.z = 0; ff.normalize()                                 # foot points along its own Y (toes)
    pole = ff + Vector((side * 0.25, 0, 0))                                                       # knee over the toes, a little outward
    pole = (pole - dn * pole.dot(dn)).normalized()
    ca = (a_ * a_ + dist * dist - b_ * b_) / (2 * a_ * dist); sa = math.sqrt(max(0.0, 1 - ca * ca))
    K = H + dn * (a_ * ca) + pole * (a_ * sa)
    for b, tgt, piv in ((s + 'UpLeg', K, H), (s + 'Leg', T, K)):
        pb = P[PFX + b]; y = (arm.matrix_world @ pb.matrix).to_3x3().col[1].normalized()
        rot_world(b, piv, y.rotation_difference((tgt - piv).normalized()))
    pb = P[PFX + s + 'Foot']; M = FOOT[s][f].copy(); pb.matrix = arm.matrix_world.inverted() @ M; upd()
    P[PFX + s + 'ToeBase'].rotation_quaternion = TOE[s][f]; upd()
    return (W(s + 'Foot') - T).length


# pass 1: drop needed for reach; pass 2: pose with the drop
need = np.zeros(N); want = np.zeros(N)
for f in range(N):
    want[f] = pose_upper(f)
    for s in ('Left', 'Right'):
        H = W(s + 'UpLeg') - Vector((0, 0, want[f])); T = FOOT[s][f].translation; reach = (LA[s] + LB[s]) * 0.995
        dxy = math.hypot(T.x - H.x, T.y - H.y); hz = math.sqrt(max(reach * reach - dxy * dxy, 0))
        need[f] = max(need[f], (H.z - T.z) - hz)
from scipy.ndimage import maximum_filter1d, uniform_filter1d
extra = uniform_filter1d(maximum_filter1d(np.maximum(need, 0), 5), 5)
DROP = want + extra
ad = arm.animation_data or arm.animation_data_create()
act = bpy.data.actions.new('JOE_DANCE_REF_01'); act.use_fake_user = True; ad.action = act
QOUT = np.zeros((N, len(P), 4)); NAMES = [pb.name for pb in P]; HLOC = np.zeros((N, 3)); IKERR = []
for f in range(N):
    pose_upper(f)
    hp = P[PFX + 'Hips']; M = hp.matrix.copy(); M.translation = M.translation - Vector((0, 0, DROP[f])); hp.matrix = M; upd()
    for s in ('Left', 'Right'):
        for b in (s + 'UpLeg', s + 'Leg', s + 'Foot', s + 'ToeBase'): P[PFX + b].rotation_quaternion = QG[f, ORDER.index(b)]
        upd(); IKERR.append(leg_ik(s, f))
    for i, pb in enumerate(P):
        QOUT[f, i] = pb.rotation_quaternion
        pb.keyframe_insert('rotation_quaternion', frame=f + 1, group=pb.name)
    hp.keyframe_insert('location', frame=f + 1, group=hp.name); HLOC[f] = hp.location
print('IK ankle error max %.4f m' % max(IKERR), 'drop range %.3f..%.3f m' % (DROP.min(), DROP.max()))
sc = bpy.context.scene; sc.render.fps = 30; sc.frame_start, sc.frame_end = 1, N
np.savez(f'{OUT}/dance_v2.npz', quat=QOUT, names=np.array(NAMES), hips_loc=HLOC, drop=DROP)
json.dump(dict(clip='JOE_DANCE_REF_01', version='v2 keyframed', rig='MC_01 v3.1 (hands)', keys=[dict(K, built=dict(played_as=kp_['t'], drop=round(kp_['drop'], 3), **kp_['measured'])) for K, kp_ in zip(KEYS, KEYPOSE)],
               timing=[dict(f=k['f'], stop=k['stop'], anticipation=k.get('anticip', False)) for k in TL],
               rules=dict(main_hits=MAIN_HITS, smooth_half_width=SMOOTH_HALF, tilt_gain=TILT_GAIN, shoulder_gain=SH_GAIN, base_drop_m=BASE_DROP, head_pitch_deg=HEAD_PITCH, overlap_frames=OFF)),
          open(f'{OUT}/keys_v2.json', 'w'), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/JOE_DANCE_REF_01.blend', copy=True, relative_remap=True)
print('WROTE', OUT, 'keys', len(KEYS), 'timing keys', len(TL))

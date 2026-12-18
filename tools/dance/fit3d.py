"""Fit a Joe-topology skeleton with free (alien) segment lengths to the 2D DWPose tracks: monocular 3D by
reprojection + priors (joint limits, hinge knees/elbows, ground, temporal smoothness), solved jointly over all frames.

usage: python fit3d.py JOE_RIG.json DW_FUSED.npz OUT.npz [--smooth 2.0] [--iters 60]
Pose params are rotation vectors in each bone's Blender rest-local frame (= pose-bone basis), so the fitted local
rotations transfer 1:1 to Joe's bones (same topology and rest orientations; only lengths differ)."""
import json, sys, argparse, time, numpy as np
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix

ap = argparse.ArgumentParser(); ap.add_argument('rig'); ap.add_argument('kp'); ap.add_argument('out')
ap.add_argument('--smooth', type=float, default=2.0); ap.add_argument('--iters', type=int, default=60)
ap.add_argument('--upright', type=float, default=60.0); ap.add_argument('--depth', type=float, default=15.0); ap.add_argument('--depth-legs', type=float, default=25.0)
ap.add_argument('--horizon', type=float, default=None, help='image row of the ground horizon (scene cue)')
ap.add_argument('--warm', type=float, default=1.0, help='data weight of elbows and wrists'); ap.add_argument('--elbow-perp', type=float, default=0.5); ap.add_argument('--twist', type=float, default=12.0)
ap.add_argument('--root-depth', type=float, default=0.0, help='weight pulling the pelvis depth (world Y) to its median: the dancer stays on one spot')
ap.add_argument('--hand-body', type=float, default=0.0, help='weight pulling a wrist to body depth when its 2D position is on the hips/torso')
ap.add_argument('--init', default=None); ap.add_argument('--scales', default=None, help='json {segment: scale}; fixes the segment scales')
A = ap.parse_args()
rig = json.load(open(A.rig))['bones']
P = 'mixamorig:'
ORDER = ['Hips', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head', 'LeftShoulder', 'LeftArm', 'LeftForeArm', 'LeftHand',
         'RightShoulder', 'RightArm', 'RightForeArm', 'RightHand', 'LeftUpLeg', 'LeftLeg', 'LeftFoot', 'LeftToeBase',
         'RightUpLeg', 'RightLeg', 'RightFoot', 'RightToeBase']
IDX = {b: i for i, b in enumerate(ORDER)}
PAR = [IDX[rig[P + b]['parent'][len(P):]] if rig[P + b]['parent'] else -1 for b in ORDER]
ML = np.array([np.array(rig[P + b]['matrix_local']) for b in ORDER])          # rest, armature space
RREL = np.zeros((22, 3, 3)); OFF = np.zeros((22, 3))
for i, p in enumerate(PAR):
    if p < 0: RREL[i] = ML[i][:3, :3]; OFF[i] = ML[i][:3, 3]; continue
    rel = np.linalg.inv(ML[p]) @ ML[i]; RREL[i] = rel[:3, :3]; OFF[i] = rel[:3, 3]
SEG = ['spine', 'neck', 'head', 'clav', 'uarm', 'farm', 'hand', 'hipw', 'thigh', 'shin', 'foot']
SEGOF = {'Spine': 'spine', 'Spine1': 'spine', 'Spine2': 'spine', 'Neck': 'spine', 'Head': 'neck', 'LeftShoulder': 'spine', 'RightShoulder': 'spine',
         'LeftArm': 'clav', 'RightArm': 'clav', 'LeftForeArm': 'uarm', 'RightForeArm': 'uarm', 'LeftHand': 'farm', 'RightHand': 'farm',
         'LeftUpLeg': 'hipw', 'RightUpLeg': 'hipw', 'LeftLeg': 'thigh', 'RightLeg': 'thigh', 'LeftFoot': 'shin', 'RightFoot': 'shin',
         'LeftToeBase': 'foot', 'RightToeBase': 'foot'}
SEGI = np.array([SEG.index(SEGOF[b]) if b in SEGOF else -1 for b in ORDER])
def to_local(bone, world_off):  # rest world-space offset from the bone head -> bone-local
    return ML[IDX[bone]][:3, :3].T @ np.array(world_off)
# virtual points (bone, local offset, segment scale) <- DWPose keypoint index; offsets from Joe's rest mesh proportions
VP = [('Head', to_local('Head', [0, -0.13, 0.10]), 'head', 0), ('Head', to_local('Head', [0.035, -0.11, 0.14]), 'head', 1),
      ('Head', to_local('Head', [-0.035, -0.11, 0.14]), 'head', 2), ('Head', to_local('Head', [0.085, -0.01, 0.10]), 'head', 3),
      ('Head', to_local('Head', [-0.085, -0.01, 0.10]), 'head', 4),
      ('LeftArm', 0, None, 5), ('RightArm', 0, None, 6), ('LeftForeArm', 0, None, 7), ('RightForeArm', 0, None, 8),
      ('LeftHand', 0, None, 9), ('RightHand', 0, None, 10), ('LeftUpLeg', 0, None, 11), ('RightUpLeg', 0, None, 12),
      ('LeftLeg', 0, None, 13), ('RightLeg', 0, None, 14), ('LeftFoot', 0, None, 15), ('RightFoot', 0, None, 16),
      ('LeftToeBase', to_local('LeftToeBase', [0, -0.08, -0.01]), 'foot', 17), ('LeftToeBase', to_local('LeftToeBase', [0.03, -0.06, -0.01]), 'foot', 18),
      ('LeftFoot', to_local('LeftFoot', [0, 0.03, -0.09]), 'foot', 19),
      ('RightToeBase', to_local('RightToeBase', [0, -0.08, -0.01]), 'foot', 20), ('RightToeBase', to_local('RightToeBase', [-0.03, -0.06, -0.01]), 'foot', 21),
      ('RightFoot', to_local('RightFoot', [0, 0.03, -0.09]), 'foot', 22)]
for s, b in ((91, 'LeftHand'), (112, 'RightHand')):   # hand: middle MCP along the bone, index/pinky MCP toward/away from the thumb (rest: forward)
    VP += [(b, np.array([0, 0.09, 0]), 'hand', s + 9), (b, np.array([0, 0.085, 0]) + to_local(b, [0, -0.03, 0]), 'hand', s + 5),
           (b, np.array([0, 0.08, 0]) + to_local(b, [0, 0.03, 0]), 'hand', s + 17)]
WARM = A.warm
KW = np.array([0.4, 0.3, 0.3, 0.3, 0.3] + [1.0, 1.0, WARM, WARM, WARM, WARM] + [1.0] * 6 + [0.6] * 6 + [0.25] * 6)  # data weights per virtual point
FOOTPTS = {'L': [17, 18, 19], 'R': [20, 21, 22]}  # rows in VP (ordered like kp 17-22 at VP rows 17..22)

d = np.load(A.kp); KP = d['kp']; SC = d['score']; N = KP.shape[0]
OBS = np.stack([KP[:, v[3]] for v in VP], 1)                      # (N, V, 2)
W = np.stack([np.where(SC[:, v[3]] <= 0, 0.0, np.clip(SC[:, v[3]], 0.05, 1.0)) for v in VP], 1) * KW   # score 0 = dropped
CX, CY = 288.0, 512.0
_tor = np.linalg.norm((KP[:, 5] + KP[:, 6]) / 2 - (KP[:, 11] + KP[:, 12]) / 2, axis=-1)
HB = {}                                                           # wrist on hip/crotch in 2D -> hand rests on the body (constant weights)
for wk, b in ((9, 'LeftHand'), (10, 'RightHand')):
    a_ = (KP[:, 5] + KP[:, 6]) / 2; h_ = (KP[:, 11] + KP[:, 12]) / 2; e_ = h_ + 0.3 * (h_ - a_)          # torso centre line, extended below the hips
    t_ = np.clip(np.sum((KP[:, wk] - a_) * (e_ - a_), -1) / np.sum((e_ - a_) ** 2, -1), 0.35, 1)     # lower torso / pelvis only
    dmin = np.linalg.norm(KP[:, wk] - (a_ + t_[:, None] * (e_ - a_)), axis=-1)
    HB[b] = np.clip((0.85 - dmin / _tor) / 0.2, 0, 1)

POSE_B = ['Spine', 'Neck', 'LeftShoulder', 'LeftArm', 'LeftForeArm', 'LeftHand', 'RightShoulder', 'RightArm', 'RightForeArm', 'RightHand',
          'LeftUpLeg', 'LeftLeg', 'LeftFoot', 'RightUpLeg', 'RightLeg', 'RightFoot']
SPLIT = {'Spine': ['Spine', 'Spine1', 'Spine2'], 'Neck': ['Neck', 'Head']}   # one rotvec shared equally along the chain
NPF = 6 + 3 * len(POSE_B)                                           # per frame: root pos, root rotvec, bone rotvecs
NG = 4 + len(SEG)                                                   # global: log f, cam height, pitch, roll, log segment scales

def rodr(v):
    th = np.linalg.norm(v, axis=-1, keepdims=True); k = v / np.maximum(th, 1e-12); th = th[..., None]
    K = np.zeros(v.shape[:-1] + (3, 3)); K[..., 0, 1] = -k[..., 2]; K[..., 0, 2] = k[..., 1]; K[..., 1, 0] = k[..., 2]
    K[..., 1, 2] = -k[..., 0]; K[..., 2, 0] = -k[..., 1]; K[..., 2, 1] = k[..., 0]
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * (K @ K)

def unpack(x):
    g = x[:NG]; F = x[NG:].reshape(N, NPF); return g, F

def fk(g, F, return_mats=False):
    scale = np.exp(g[4:]); n = F.shape[0]
    loc = {}
    for b in POSE_B:
        j = 6 + 3 * POSE_B.index(b)
        for bb in SPLIT.get(b, [b]): loc[bb] = rodr(F[:, j:j + 3] / len(SPLIT.get(b, [b])))
    Rw = np.zeros((n, 22, 3, 3)); Pw = np.zeros((n, 22, 3))
    for i, b in enumerate(ORDER):
        Rl = loc.get(b, np.broadcast_to(np.eye(3), (n, 3, 3)))
        if PAR[i] < 0:
            Rw[:, i] = rodr(F[:, 3:6]) @ RREL[i] @ Rl; Pw[:, i] = F[:, 0:3]
        else:
            p = PAR[i]; s = scale[SEGI[i]]
            Rw[:, i] = Rw[:, p] @ RREL[i] @ Rl; Pw[:, i] = Pw[:, p] + (Rw[:, p] @ (OFF[i] * s))
    pts = np.zeros((n, len(VP), 3))
    for k, (b, off, sg, _) in enumerate(VP):
        i = IDX[b]; o = np.zeros(3) if sg is None else np.asarray(off) * scale[SEG.index(sg)]
        pts[:, k] = Pw[:, i] + Rw[:, i] @ o
    fk.last_Pw = Pw
    return (pts, Rw, Pw) if return_mats else pts

def cam(g):
    f = np.exp(g[0]); h, pitch, roll = g[1], g[2], g[3]
    base = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)      # world -> cam (x right, y down, z forward = +Y world)
    R = rodr(np.array([0, 0, roll])) @ rodr(np.array([-pitch, 0, 0])) @ base
    C = np.array([0, -4.0, h]); return f, R, C

def project(g, pts):
    f, R, C = cam(g); pc = (pts - C) @ R.T
    z = np.maximum(pc[..., 2], 0.05); return np.stack([f * pc[..., 0] / z + CX, f * pc[..., 1] / z + CY], -1)

def fwd_h(g):
    _, Rc, _ = cam(g); v = Rc[2] * np.array([1, 1, 0]); return v / np.linalg.norm(v)
def hinge_axes():
    ax = {}
    for side, sx in (('Left', 1), ('Right', -1)):
        ax[side + 'Leg'] = ML[IDX[side + 'Leg']][:3, :3].T @ np.array([1.0, 0, 0])          # knee flex: shin moves back (+Y)
        dfa = ML[IDX[side + 'ForeArm']][:3, 1]                                                # forearm direction (bone Y)
        a = np.cross(dfa, [0, -1.0, 0]); ax[side + 'ForeArm'] = ML[IDX[side + 'ForeArm']][:3, :3].T @ (a / np.linalg.norm(a))
    return ax
HAX = hinge_axes()
FREE = ('thigh', 'shin', 'uarm', 'farm')
LIMBS = [(IDX[s + a], IDX[s + b]) for s in ('Left', 'Right') for a, b in (('Arm', 'ForeArm'), ('ForeArm', 'Hand'), ('UpLeg', 'Leg'), ('Leg', 'Foot'))]
REG = {'Spine': 2.0, 'Neck': 1.5, 'LeftShoulder': 3.0, 'RightShoulder': 3.0, 'LeftHand': 0.6, 'RightHand': 0.6, 'LeftFoot': 0.8, 'RightFoot': 0.8}

def residuals(x):
    g, F = unpack(x); pts = fk(g, F); uv = project(g, pts)
    r = [((uv - OBS) * W[..., None]).ravel()]
    for b in POSE_B:                                               # pose priors (px-equivalent scale)
        j = 6 + 3 * POSE_B.index(b); v = F[:, j:j + 3]
        if b in HAX:
            a = HAX[b]; along = v @ a; perp = v - along[:, None] * a
            r.append(40 * perp.ravel() * (A.elbow_perp if 'Fore' in b else 1.0)); r.append(60 * np.minimum(along + 0.08, 0))
        elif b in REG: r.append(REG[b] * 15 * v.ravel())
        else:
            yax = np.array([0, 1.0, 0]); r.append(A.twist * (v @ yax))    # limit twist about the bone axis (arms, thighs)
    for side in 'LR':                                              # ground: feet never below z=0, soft pull of the lowest point to 0
        z = pts[:, FOOTPTS[side], 2]
        r.append(400 * np.minimum(z, 0).ravel()); r.append(60 * np.min(z, 1))
    if A.root_depth > 0: r.append(A.root_depth * (F[:, 1] - Y0))
    if A.hand_body > 0:
        for b in ('LeftHand', 'RightHand'):
            r.append(A.hand_body * HB[b] * ((fk.last_Pw[:, IDX[b]] - fk.last_Pw[:, 0]) @ fwd_h(g)))
    up = rodr(F[:, 3:6])[:, :, 2]                                 # pelvis stays near upright (dancer never leans far)
    r.append(A.upright * up[:, :2].ravel())
    f_, Rc, _ = cam(g); fwd = Rc[2] * np.array([1, 1, 0]); fwd = fwd / np.linalg.norm(fwd); Pw = fk.last_Pw   # horizontal viewing direction
    for a, b in LIMBS:                                             # monocular depth prior: limbs prefer the image plane
        v = Pw[:, b] - Pw[:, a]; w = A.depth_legs if 'Leg' in ORDER[a] else A.depth
        r.append(w * (v @ fwd) / np.maximum(np.linalg.norm(v, axis=-1), 1e-6))
    if A.smooth > 0:                                               # temporal: 2nd differences of every per-frame param
        acc = F[2:] - 2 * F[1:-1] + F[:-2]; wv = np.r_[np.full(3, 40.0), np.full(NPF - 3, 15.0)] * A.smooth
        r.append((acc * wv).ravel())
    if A.horizon is not None:                                      # far ground point projects onto the measured horizon row
        hv = project(g, np.array([[0.0, 2000.0, 0.0]]))[0, 1]; r.append(np.array([5.0 * (hv - A.horizon)]))
    r.append(np.r_[2 * g[4:], 5 * g[3]])                           # scales stay plausible, roll ~0
    return np.concatenate(r)

Y0 = 0.0
def sparsity():
    x0 = np.zeros(NG + N * NPF); m = len(residuals(x0)); S = lil_matrix((m, len(x0)), dtype=np.int8)
    row = 0; V = len(VP)
    S[:, :NG] = 1
    for i in range(N):                                             # data rows of frame i
        S[row + i * V * 2: row + (i + 1) * V * 2, NG + i * NPF: NG + (i + 1) * NPF] = 1
    row += N * V * 2
    for b in POSE_B:
        j = 6 + 3 * POSE_B.index(b); cnt = (3 if b not in HAX else 4) if (b in HAX or b in REG) else 1
        if b in HAX:
            for i in range(N): S[row + i * 3: row + i * 3 + 3, NG + i * NPF + j: NG + i * NPF + j + 3] = 1
            row += 3 * N
            for i in range(N): S[row + i, NG + i * NPF + j: NG + i * NPF + j + 3] = 1
            row += N
        elif b in REG:
            for i in range(N): S[row + i * 3: row + i * 3 + 3, NG + i * NPF + j: NG + i * NPF + j + 3] = 1
            row += 3 * N
        else:
            for i in range(N): S[row + i, NG + i * NPF + j: NG + i * NPF + j + 3] = 1
            row += N
    for side in 'LR':
        for rep in (3, 1):
            for i in range(N): S[row + i * rep: row + (i + 1) * rep, NG + i * NPF: NG + (i + 1) * NPF] = 1
            row += N * rep
    if A.root_depth > 0:
        for i in range(N): S[row + i, NG + i * NPF + 1] = 1
        row += N
    if A.hand_body > 0:
        for _ in range(2):
            for i in range(N): S[row + i, NG + i * NPF: NG + (i + 1) * NPF] = 1
            row += N
    for rep in (2,) + (1,) * len(LIMBS):
        for i in range(N): S[row + i * rep: row + (i + 1) * rep, NG + i * NPF: NG + (i + 1) * NPF] = 1
        row += N * rep
    if A.smooth > 0:
        for i in range(N - 2):
            for k in range(NPF):
                for t in range(3): S[row + i * NPF + k, NG + (i + t) * NPF + k] = 1
        row += (N - 2) * NPF
    if A.horizon is not None: row += 1
    assert row + len(SEG) + 1 == m, (row, m)
    return S

if __name__ == '__main__':
    if A.init:
        x0 = np.load(A.init)['x']
    else:
        g0 = np.zeros(NG); g0[0] = np.log(1100.0); g0[1] = 0.4; g0[2] = 0.35
        F0 = np.zeros((N, NPF)); F0[:, 2] = 0.93
        x0 = np.r_[g0, F0.ravel()]
    Y0 = float(np.median(x0[NG:].reshape(N, NPF)[:, 1]))
    S = sparsity(); t = time.time()
    lb = np.full_like(x0, -np.inf); ub = np.full_like(x0, np.inf)
    lb[0], ub[0] = np.log(300), np.log(4000); lb[1], ub[1] = 0.0, 2.0; lb[2], ub[2] = -1.0, 1.0
    lb[4:NG], ub[4:NG] = np.log(0.3), np.log(3.5)
    if A.scales:
        sc = json.load(open(A.scales))
        for k, v in sc.items():
            j = 4 + SEG.index(k); x0[j] = np.log(v)
            if k in FREE: lb[j] = x0[j] - 0.4; ub[j] = x0[j] + 0.15        # limbs may shorten (2D lengths over-read), barely lengthen
            else: lb[j] = x0[j] - 1e-6; ub[j] = x0[j] + 1e-6
    x0 = np.clip(x0, lb + 1e-9, ub - 1e-9)
    res = least_squares(residuals, x0, jac_sparsity=S, loss='soft_l1', f_scale=10.0, max_nfev=A.iters, x_scale='jac', bounds=(lb, ub), verbose=1)
    g, F = unpack(res.x); pts, Rw, Pw = fk(g, F, True); uv = project(g, pts)
    err = np.linalg.norm(uv - OBS, axis=-1)
    print('time %.0fs cost %.1f' % (time.time() - t, res.cost), 'f=%.0f h=%.2f pitch=%.1fdeg roll=%.1fdeg' % (np.exp(g[0]), g[1], np.degrees(g[2]), np.degrees(g[3])))
    print('scales', dict(zip(SEG, np.round(np.exp(g[4:]), 2))))
    print('median reproj px body(5-16) %.1f feet %.1f hands %.1f' % (np.median(err[:, 5:17]), np.median(err[:, 17:23]), np.median(err[:, 23:])))
    np.savez(A.out, x=res.x, uv=uv, pts=pts, Rw=Rw, Pw=Pw, err=err, F=F, g=g, POSE_B=np.array(POSE_B), ORDER=np.array(ORDER))

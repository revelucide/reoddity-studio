"""Retarget the fitted reference motion onto Joe's proportions: same local joint rotations, root motion scaled by
leg length, feet on the floor (flat sole, never below z=0, never floating), planted feet locked in place, 2-bone leg IK
with pelvis compensation. Output: per-frame Blender pose-bone basis (quaternion per bone, hips location).

usage: python retarget.py JOE_RIG.json FIT.npz REF_FEET.json DW_FUSED.npz OUT.npz [--plant-speed 2.5]"""
import json, sys, argparse, numpy as np
from scipy.ndimage import median_filter, uniform_filter1d
ap = argparse.ArgumentParser(); ap.add_argument('rig'); ap.add_argument('fit'); ap.add_argument('feet'); ap.add_argument('kp'); ap.add_argument('out')
ap.add_argument('--plant-speed', type=float, default=2.5); ap.add_argument('--blend', type=int, default=2)
A = ap.parse_args()
import types                                      # reuse the fitter's skeleton definitions and FK helpers (its __main__ is not run)
_src = open(__file__.replace('retarget.py', 'fit3d.py')).read().split("if __name__ == '__main__':")[0]
FT = types.ModuleType('fit3d_lib'); _argv = sys.argv; sys.argv = [_argv[0], A.rig, A.kp, '/dev/null']
exec(compile(_src, 'fit3d.py', 'exec'), FT.__dict__); sys.argv = _argv
ORDER, IDX, PAR, ML, RREL, OFF, rodr = FT.ORDER, FT.IDX, FT.PAR, FT.ML, FT.RREL, FT.OFF, FT.rodr
fit = np.load(A.fit); F = fit['F'].copy(); N = F.shape[0]; POSE_B = list(fit['POSE_B']); SPLIT = FT.SPLIT
ascale = dict(zip(FT.SEG, np.exp(fit['g'][4:])))

def local_rots(F):
    L = np.broadcast_to(np.eye(3), (N, 22, 3, 3)).copy()
    for b in POSE_B:
        j = 6 + 3 * POSE_B.index(b); ch = SPLIT.get(b, [b])
        for bb in ch: L[:, IDX[bb]] = rodr(F[:, j:j + 3] / len(ch))
    return L
def fk(Lr, root_R, root_p):                       # Joe's own lengths (scale 1)
    Rw = np.zeros((N, 22, 3, 3)); Pw = np.zeros((N, 22, 3))
    for i in range(22):
        p = PAR[i]
        if p < 0: Rw[:, i] = root_R @ RREL[i] @ Lr[:, i]; Pw[:, i] = root_p
        else: Rw[:, i] = Rw[:, p] @ RREL[i] @ Lr[:, i]; Pw[:, i] = Pw[:, p] + Rw[:, p] @ OFF[i]
    return Rw, Pw
def align(a, b):                                   # minimal rotation taking unit a onto unit b (batched)
    a = a / np.linalg.norm(a, axis=-1, keepdims=True); b = b / np.linalg.norm(b, axis=-1, keepdims=True)
    v = np.cross(a, b); c = np.sum(a * b, -1); s = np.linalg.norm(v, axis=-1)
    ang = np.arctan2(s, c); return rodr(v / np.maximum(s, 1e-12)[..., None] * ang[..., None])

Lr = local_rots(F); root_R = rodr(F[:, 3:6])
# root translation: alien root path scaled by leg length ratio; vertical from the alien's hip drop (same ratio)
joe_leg = np.linalg.norm(OFF[IDX['LeftLeg']]) + np.linalg.norm(OFF[IDX['LeftFoot']])
alien_leg = np.linalg.norm(OFF[IDX['LeftLeg']]) * ascale['thigh'] + np.linalg.norm(OFF[IDX['LeftFoot']]) * ascale['shin']
k = joe_leg / alien_leg
ar = fit['Pw'][:, 0]; root_p = np.zeros((N, 3))
root_p[:, :2] = (ar[:, :2] - ar[:, :2].mean(0)) * k
REST_HIP = ML[0][2, 3]
root_p[:, 2] = REST_HIP
Rw, Pw = fk(Lr, root_R, root_p)
ANK_Z = ML[IDX['LeftFoot']][2, 3] + 0.005         # ankle height of a flat foot (sole at z=0 at rest) + 5 mm: shoe skinning dips up to ~5 mm
# pelvis height from Joe's own legs: the lower ankle sits at flat-foot height (the dancer never leaves the floor)
low = np.minimum(Pw[:, IDX['LeftFoot'], 2], Pw[:, IDX['RightFoot'], 2])
root_p[:, 2] += ANK_Z - low
Rw, Pw = fk(Lr, root_R, root_p)

# reference contacts (dancer's left foot = image-right blob); median-filtered speed below threshold, runs >= 3 frames
fd = json.load(open(A.feet)); C = np.array(fd['centroid'])[:, :, :2]
C = median_filter(C, size=(5, 1, 1), mode='nearest'); sp = np.linalg.norm(np.gradient(C, axis=0), axis=-1)
plant = {'Left': sp[:, 1] < A.plant_speed, 'Right': sp[:, 0] < A.plant_speed}
for s in plant:
    c = plant[s]; i = 0
    while i < N:
        j = i
        while j < N and c[j] == c[i]: j += 1
        if c[i] and j - i < 3: c[i:j] = False
        i = j

def flat_foot(Rfoot_fk, side):                     # keep the foot's heading, sole flat on the floor
    rest = ML[IDX[side + 'Foot']][:3, :3]; fwd_rest = np.array([0, -1.0, 0])
    fwd = (Rfoot_fk @ rest.T @ fwd_rest)[:, :2]; yaw = np.arctan2(-fwd[:, 0], -fwd[:, 1])
    return rodr(np.c_[np.zeros(N), np.zeros(N), yaw]) @ rest
target = {}; Rfoot = {}; locks = {}
for s in ('Left', 'Right'):
    fi = IDX[s + 'Foot']; Rf = flat_foot(Rw[:, fi], s); T = Pw[:, fi].copy(); T[:, 2] = ANK_Z
    c = plant[s]; w = np.zeros(N); i = 0; Tl = T.copy(); Rl = Rf.copy(); runs = []
    while i < N:
        j = i
        while j < N and c[j] == c[i]: j += 1
        if c[i]:
            Tl[i:j, :2] = T[i:j, :2].mean(0); Rl[i:j] = Rf[(i + j) // 2]; runs.append((i, j - 1))
        i = j
    for i0, i1 in runs:                             # lock weight with short ramps into/out of each plant
        for t in range(i0, i1 + 1): w[t] = 1
        for d in range(1, A.blend + 1):
            for t, ww in ((i0 - d, 1 - d / (A.blend + 1)), (i1 + d, 1 - d / (A.blend + 1))):
                if 0 <= t < N and not c[t]: w[t] = max(w[t], ww); Tl[t, :2] = Tl[i0 if t < i0 else i1, :2]; Rl[t] = Rl[i0 if t < i0 else i1]
    target[s] = T * (1 - w[:, None]) + Tl * w[:, None]
    Rfoot[s] = np.where(w[:, None, None] > 0.5, Rl, Rf); locks[s] = runs

# pelvis compensation: lower the hips where a leg cannot reach its target
a_len = np.linalg.norm(OFF[IDX['LeftLeg']]); b_len = np.linalg.norm(OFF[IDX['LeftFoot']]); reach = (a_len + b_len) * 0.995
drop = np.zeros(N)
for s in ('Left', 'Right'):
    hip = Pw[:, IDX[s + 'UpLeg']]; d = target[s] - hip; hz = np.sqrt(np.maximum(reach ** 2 - np.sum(d[:, :2] ** 2, -1), 0))
    drop = np.maximum(drop, (hip[:, 2] - target[s][:, 2]) - hz)
from scipy.ndimage import maximum_filter1d
drop = uniform_filter1d(maximum_filter1d(np.maximum(drop, 0), 5), 5)   # smooth but never below what reach needs
root_p[:, 2] -= drop; Rw, Pw = fk(Lr, root_R, root_p)

# 2-bone IK per leg keeping the fitted knee plane
Wrot = Rw.copy()
for s in ('Left', 'Right'):
    u, l, f = IDX[s + 'UpLeg'], IDX[s + 'Leg'], IDX[s + 'Foot']
    H = Pw[:, u]; K0 = Pw[:, l]; T = target[s]
    d = T - H; dist = np.clip(np.linalg.norm(d, axis=-1), 1e-6, a_len + b_len - 1e-5); dn = d / np.linalg.norm(d, axis=-1, keepdims=True)
    pole = K0 - H; pole = pole - np.sum(pole * dn, -1, keepdims=True) * dn
    pole = pole / np.maximum(np.linalg.norm(pole, axis=-1, keepdims=True), 1e-9)
    ca = (a_len ** 2 + dist ** 2 - b_len ** 2) / (2 * a_len * dist); sa = np.sqrt(np.maximum(1 - ca ** 2, 0))
    K = H + dn * (a_len * ca)[:, None] + pole * (a_len * sa)[:, None]
    Wrot[:, u] = align(Rw[:, u][:, :, 1], K - H) @ Rw[:, u]
    Rl_parent = Wrot[:, u]; leg_fk = Rl_parent @ RREL[l] @ Lr[:, l]
    Wrot[:, l] = align(leg_fk[:, :, 1], T - K) @ leg_fk
    Wrot[:, f] = Rfoot[s]
# back to Blender basis (local) rotations, then quaternions with sign continuity
basis = np.zeros((N, 22, 4)); Lnew = Lr.copy()
for i in range(22):
    p = PAR[i]
    if p < 0: Lnew[:, i] = np.linalg.inv(RREL[i]) @ root_R @ RREL[i]
    elif i in (IDX['LeftUpLeg'], IDX['LeftLeg'], IDX['LeftFoot'], IDX['RightUpLeg'], IDX['RightLeg'], IDX['RightFoot']):
        Lnew[:, i] = np.linalg.inv(RREL[i]) @ np.linalg.inv(Wrot[:, p]) @ Wrot[:, i]
    Wrot[:, i] = (RREL[i] @ Lnew[:, i]) if p < 0 else Wrot[:, p] @ RREL[i] @ Lnew[:, i]
def mat2quat(M):
    q = np.zeros(M.shape[:-2] + (4,)); t = M[..., 0, 0] + M[..., 1, 1] + M[..., 2, 2]
    q[..., 0] = np.sqrt(np.maximum(1 + t, 0)) / 2
    q[..., 1] = np.sqrt(np.maximum(1 + M[..., 0, 0] - M[..., 1, 1] - M[..., 2, 2], 0)) / 2 * np.sign(M[..., 2, 1] - M[..., 1, 2] + 1e-15)
    q[..., 2] = np.sqrt(np.maximum(1 - M[..., 0, 0] + M[..., 1, 1] - M[..., 2, 2], 0)) / 2 * np.sign(M[..., 0, 2] - M[..., 2, 0] + 1e-15)
    q[..., 3] = np.sqrt(np.maximum(1 - M[..., 0, 0] - M[..., 1, 1] + M[..., 2, 2], 0)) / 2 * np.sign(M[..., 1, 0] - M[..., 0, 1] + 1e-15)
    return q / np.linalg.norm(q, axis=-1, keepdims=True)
Q = mat2quat(Lnew)
for t in range(1, N):
    flip = np.sum(Q[t] * Q[t - 1], -1) < 0; Q[t, flip] *= -1
hips_loc = (np.linalg.inv(ML[0][:3, :3]) @ (root_p - ML[0][:3, 3]).T).T   # basis location in the hips' rest frame
_, Pchk = fk(Lnew, np.broadcast_to(np.eye(3), (N, 3, 3)) @ np.eye(3), root_p)
for s in ('Left', 'Right'):
    e = np.linalg.norm(Pchk[:, IDX[s + 'Foot']] - target[s], axis=-1)
    print(s, "IK ankle error max %.4f m at frame %d, p95 %.4f" % (e.max(), e.argmax(), np.percentile(e, 95)), "plants", locks[s])
print('k (Joe/alien leg) %.3f, max pelvis drop %.3f m' % (k, drop.max()))
np.savez(A.out, quat=Q, hips_loc=hips_loc, order=np.array(ORDER), Pw=Pchk, plantL=plant['Left'], plantR=plant['Right'], root_p=root_p)

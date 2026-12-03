# Footstep-planned locomotion for Joe: start / accelerate / decelerate / curve / direction change / stop / turn in place.
# Reads the approved GLB (never modified). Writes a new .blend with action 'Loco' + a plan JSON for QA and charts.
# Legs use the same IK configuration as the accepted ik.py (2-bone chain, no stretch, pole target, auto-solved pole angle).
import bpy, sys, math, json, os, numpy as np
from mathutils import Matrix, Vector, Quaternion
GLB, OUT, PLAN = sys.argv[-3:]
FPS = 30; DT = 1 / FPS; P = 'mixamorig:'

# ---------------- scenario (time s, value) - smoothstep between keys
SPEED = [(0, 0), (1.0, 0), (2.2, 1.1), (3.7, 1.1), (4.7, 1.6), (5.7, 1.6), (6.5, 1.1), (9.0, 1.1),
         (9.6, 0.6), (10.6, 0.6), (11.4, 1.1), (12.6, 1.1), (13.6, 0.0), (17.4, 0.0)]
YAW = [(0, 0), (6.5, 0), (9.0, 90), (9.6, 90), (10.6, -30), (14.6, -30), (16.4, 60), (17.4, 60)]
SEGMENTS = [('Idle', 0, 1.0), ('Start', 1.0, 2.2), ('Cruise', 2.2, 3.7), ('Accelerate', 3.7, 4.7), ('Fast cruise', 4.7, 5.7),
            ('Decelerate', 5.7, 6.5), ('Curve turn 90 L', 6.5, 9.0), ('Slow down', 9.0, 9.6), ('Direction change 120 R', 9.6, 10.6),
            ('Re-accelerate', 10.6, 11.4), ('Cruise', 11.4, 12.6), ('Stop', 12.6, 13.6), ('Settle', 13.6, 14.6),
            ('Turn in place 90 L', 14.6, 16.4), ('Settle', 16.4, 17.4)]
T_END = 17.4; NF = int(round(T_END * FPS)) + 1

def ss(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def keyed(K, t):
    if t <= K[0][0]: return K[0][1]
    for (t0, v0), (t1, v1) in zip(K, K[1:]):
        if t <= t1: return v0 + (v1 - v0) * ss((t - t0) / (t1 - t0))
    return K[-1][1]
v_of = lambda t: keyed(SPEED, t)
yaw_of = lambda t: math.radians(keyed(YAW, t))
def fwd(y): return Vector((math.sin(y), -math.cos(y), 0))
def right(y): return Vector((-math.cos(y), -math.sin(y), 0))
# root path (integrated finely)
sub = 8; ts = np.arange(0, T_END + 2, DT / sub); px = [0.0]; py = [0.0]
for i in range(1, len(ts)):
    t = ts[i - 1] + DT / sub / 2; d = fwd(yaw_of(t)) * v_of(t) * (DT / sub)
    px.append(px[-1] + d.x); py.append(py[-1] + d.y)
px, py = np.array(px), np.array(py)
def root(t): i = min(int(round(t / (DT / sub))), len(px) - 1); return Vector((px[i], py[i], 0))
def yawrate(t): return (yaw_of(t + 0.02) - yaw_of(t - 0.02)) / 0.04
def accel(t): return (v_of(t + 0.05) - v_of(t - 0.05)) / 0.1

# ---------------- gait parameters
cad = lambda v: 1.3 + 0.62 * v                   # steps per second (2.29 at 1.6 m/s)
stance_frac = lambda v: 0.61 - 0.03 * min(v, 1.6) / 1.6   # share of the gait cycle a foot is planted
PLANT_AT = float(os.environ.get('LOCO_PLANT_AT', '0.45'))   # foot passes under the pelvis this far into its stance
W_WALK, W_IDLE, TOE_OUT = 0.10, 0.13, math.radians(4)
MIN_SEP = 0.14
TURN_CAD = 0.010          # extra steps/s per deg/s of turning
YAW_LEAD = 0.15           # s: footsteps aim slightly ahead into the turn
PIVOT_MAX = math.radians(40)   # planted foot pivots on the ball once it lags the body by more than this
PIVOT_AXIS = 0.15             # m ahead of the ankle: centre of the forefoot contact patch
REACH = 0.985                 # max hip-ankle distance as a fraction of leg length
import os
LEAN_K = float(os.environ.get('LOCO_LEAN_K', '1'))
TWIST_K = float(os.environ.get('LOCO_TWIST_K', '1'))
SWING_SKEW = 0.6             # swing height peaks ~30% into the swing
ARM_DOWN = 36.0               # deg lowered from the A-pose (40 lets the swinging hand clip the hip)
KNEE_TO_FOOT = 0.6        # knee aims 60% toward the foot, 40% toward the body
CLEAR = 0.12
ANKLE_Z = 0.091                                  # flat-foot ankle height (sole on ground)
BALL = (0.125, -0.07); HEEL = (-0.06, -0.091)    # ball = ToeBase joint (toes counter-rotate flat); heel = sole
SIDE = {'L': -1, 'R': 1}                          # lateral sign along right(yaw)
def width(v): return W_IDLE + (W_WALK - W_IDLE) * ss(v / 0.8)
def foot_yaw(s, y): return y + (TOE_OUT if s == 'L' else -TOE_OUT)
def spot(s, t):
    y = yaw_of(t); yl = yaw_of(t + YAW_LEAD)
    return root(t) + right(y) * (SIDE[s] * width(v_of(t))), foot_yaw(s, yl)

# ---------------- phase / footstep events
feet = {s: {'pos': spot(s, 0)[0], 'yaw': spot(s, 0)[1]} for s in 'LR'}
phi = 0.999; k = 0; events = []; swing_until = {'L': -1, 'R': -1}
for fi in range(NF + 60):
    t = fi * DT; v = v_of(t); f = cad(v) + TURN_CAD * abs(math.degrees(yawrate(t)))
    swinging = any(swing_until[s] > t for s in 'LR')
    need = v > 0.05
    if not need:
        for s in 'LR':
            sp, sy = spot(s, t + 0.5)
            if (feet[s]['pos'] - sp).length > 0.03 or abs(feet[s]['yaw'] - sy) > math.radians(8): need = True
    if need or swinging:
        phi_new = phi + f * DT
        while math.floor(phi_new) > math.floor(phi):
            k = math.floor(phi) + 1; s = 'L' if k % 2 == 0 else 'R'
            sf = stance_frac(v); D = 2 * (1 - sf) / f; t_land = t + D
            fl = cad(v_of(t_land)); t_mid = t_land + PLANT_AT * 2 * stance_frac(v_of(t_land)) / fl
            tgt, ty = spot(s, t_mid)
            # no scissor steps: land at least MIN_SEP on own side of the planted foot (in that foot's frame)
            o = 'R' if s == 'L' else 'L'; side_dir = right(feet[o]['yaw']) * SIDE[s]
            lat = (tgt - feet[o]['pos']).dot(side_dir)
            if lat < MIN_SEP: tgt = tgt + side_dir * (MIN_SEP - lat)
            events.append(dict(k=k, foot=s, t_lift=t, t_land=t_land, f=f, v=v, frm=feet[s]['pos'].copy(), frm_yaw=feet[s]['yaw'],
                               to=tgt.copy(), to_yaw=ty, v_land=v_of(t_land)))
            feet[s]['pos'] = tgt; feet[s]['yaw'] = ty; swing_until[s] = t_land
            phi = math.floor(phi) + 1
        phi = phi_new
    else:
        phi = math.floor(phi) + 0.999
events = [e for e in events if e['t_lift'] <= T_END]
by_foot = {s: [e for e in events if e['foot'] == s] for s in 'LR'}

# ---------------- per-frame foot pose (ankle position, yaw, pitch) with heel-toe roll
def pivot_pose(flat_xy, fy, pitch, pivot):
    """ankle world position for a foot whose flat pose is flat_xy/fy, pitched by `pitch` about a sole pivot"""
    fw, up = fwd(fy), Vector((0, 0, 1)); rt = fw.cross(up)
    ankle = Vector((flat_xy.x, flat_xy.y, ANKLE_Z))
    pv = ankle + fw * pivot[0] + up * pivot[1]
    R = Matrix.Rotation(pitch, 3, rt)
    return pv + R @ (ankle - pv)
def wrap(a): return (a + math.pi) % (2 * math.pi) - math.pi
def planted(s, base, yw, t):
    """ball pivot: if the planted foot lags the body heading by > PIVOT_MAX, rotate it about the ball joint (heel lifted)"""
    d = wrap(yw - foot_yaw(s, yaw_of(t)))
    if abs(d) <= PIVOT_MAX: return base, yw, 0.0
    ex = abs(d) - PIVOT_MAX; ny = yw - math.copysign(ex, d)
    ball = base + fwd(yw) * PIVOT_AXIS; Rz = Matrix.Rotation(ny - yw, 3, 'Z')
    nb = ball + Rz @ (base - ball)
    return Vector((nb.x, nb.y, 0)), ny, -math.radians(7) * ss(ex / math.radians(8))
def toe_off(v): return -math.radians(8 + 24 * min(v, 1.6) / 1.6)
def heel_strike(v): return math.radians(3 + 15 * min(v, 1.6) / 1.6)
def foot_state(s, t):
    ev = by_foot[s]
    prev = [e for e in ev if e['t_land'] <= t]; nxt = [e for e in ev if e['t_lift'] > t]
    cur = [e for e in ev if e['t_lift'] <= t < e['t_land']]
    if cur:                                                     # swing
        e = cur[0]; u = (t - e['t_lift']) / (e['t_land'] - e['t_lift'])
        fb, fy0, hp0 = planted(s, e['frm'], e['frm_yaw'], e['t_lift'])
        p0, p1 = min(toe_off(e['v']), hp0), heel_strike(e['v_land'])
        a0 = pivot_pose(fb, fy0, p0, BALL); a1 = pivot_pose(e['to'], e['to_yaw'], p1, HEEL)
        eh = u * u * u * (u * (u * 6 - 15) + 10)                   # smootherstep
        pos = a0.lerp(a1, eh)
        H = 0.025 + 0.030 * min(e['v'], 1.6) / 1.6 + 0.010 * ((e['to'] - e['frm']).length > 0.15)
        pos.z += H * math.sin(math.pi * u ** SWING_SKEW)          # lift early (heel kicks up), reach forward low
        ep = ss((u - 0.1) / 0.8); pitch = p0 * (1 - ep) + p1 * ep
        yw = fy0 + wrap(e['to_yaw'] - fy0) * ss((u - 0.2) / 0.6)   # rotate only once airborne
        dl = wrap(yw - foot_yaw(s, yaw_of(t)))                     # airborne foot never lags the body by > PIVOT_MAX
        if abs(dl) > PIVOT_MAX:
            k_ = ss(u / 0.25) * ss((1 - u) / 0.15)
            yw = yw - math.copysign(abs(dl) - PIVOT_MAX, dl) * k_
        toe = -p0 * (1 - ss(u / 0.45))                     # toes peel off the ground gradually
        return pos, yw, pitch, 'swing', toe
    # stance
    if prev: e = prev[-1]; base, yw = e['to'], e['to_yaw']; since = t - e['t_land']; roll_v = e['v_land']; f_land = e['f']
    else: base, yw = spot(s, 0); since = 9; roll_v = 0; f_land = 1
    base, yw, hp = planted(s, base, yw, t)
    pitch = 0.0; piv = HEEL
    R_in = 0.12 / max(f_land, 1.3)
    if since < R_in: pitch = heel_strike(roll_v) * (1 - ss(since / R_in)); piv = HEEL
    if nxt:
        n = nxt[0]; H_off = min(0.3 / n['f'], 0.6 * max(n['t_lift'] - (prev[-1]['t_land'] if prev else 0), 0.05))
        till = n['t_lift'] - t
        if till < H_off:
            pitch = toe_off(n['v']) * ss(1 - till / H_off); piv = BALL
    if hp < 0 and hp < pitch: pitch, piv = hp, BALL      # pivoting: heel lifted, roll on the ball
    toe = -pitch if piv == BALL else 0.0                    # heel-off: toes stay flat on the floor
    return pivot_pose(base, yw, pitch, piv), yw, pitch, 'stance', toe

# ---------------- import approved asset
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = NF - 1
bpy.ops.import_scene.gltf(filepath=GLB)
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
arm = bpy.data.objects['Joe_Rig']; PB = arm.pose.bones; MW = arm.matrix_world
for pb in PB: pb.rotation_mode = 'QUATERNION'
B = arm.data.bones
REST_W = {b.name: (MW @ b.matrix_local) for b in B}
L_LEG = B[P + 'LeftUpLeg'].length + B[P + 'LeftLeg'].length
HIP_OFF = {s: (REST_W[P + nm + 'UpLeg'].translation - REST_W[P + 'Hips'].translation) for s, nm in (('L', 'Left'), ('R', 'Right'))}

# ---------------- body plan per frame
frames = []
for fi in range(NF):
    t = fi * DT; v = v_of(t); y = yaw_of(t); a = max(-1.2, min(1.2, accel(t))); yr = math.degrees(yawrate(t))
    st = {s: foot_state(s, t) for s in 'LR'}
    # swing clearance: keep the swinging ankle >= CLEAR to its own side of the planted foot
    for a_, b_ in (('L', 'R'), ('R', 'L')):
        if st[a_][3] == 'swing' and st[b_][3] == 'stance':
            sd = right(st[b_][1]) * SIDE[a_]; lat = (st[a_][0] - st[b_][0]).dot(sd)
            if lat < CLEAR:
                e = [e for e in by_foot[a_] if e['t_lift'] <= t < e['t_land']][0]
                u = (t - e['t_lift']) / (e['t_land'] - e['t_lift'])
                wgt = ss(u / 0.3) * ss((1 - u) / 0.3)          # only while the foot is clearly airborne
                p = st[a_][0] + sd * (CLEAR - lat) * wgt; st[a_] = (p, st[a_][1], st[a_][2], st[a_][3], st[a_][4])
    # gait phase for body oscillation: from the most recent lift
    lifts = [e for e in events if e['t_lift'] <= t]
    if lifts:
        e = lifts[-1]; frac = min(1, (t - e['t_lift']) / (1 / e['f'])); sw = 1 if e['foot'] == 'R' else -1
        phase = (e['k'] + frac)
    else: frac, sw, phase = 0, 1, 0.999
    amp = min(v, 1.2) / 1.2
    twist = TWIST_K * math.radians(5 + 3 * min(v, 1.6) / 1.6) * amp * math.sin(math.pi * phase)
    sway = right(y) * (-sw * 0.012 * max(amp, 0.4 if st['L'][3] == 'swing' or st['R'][3] == 'swing' else 0) * math.sin(math.pi * frac))
    bob = -0.011 * amp * math.cos(2 * math.pi * frac)
    z_nom = 0.93 - 0.012 * min(v, 1.6) / 1.6 + bob
    lean = math.radians(LEAN_K * (2.5 * v + 5.0 * a))
    bank = math.radians(max(-6, min(6, 0.05 * v * yr)))
    su = {}
    for s_ in 'LR':
        cur = [e for e in by_foot[s_] if e['t_lift'] <= t < e['t_land']]
        su[s_] = (t - cur[0]['t_lift']) / (cur[0]['t_land'] - cur[0]['t_lift']) if cur else 1.0
    frames.append(dict(swing_u=su, t=t, v=v, yaw=y, twist=twist, xy=root(t) + sway, z_nom=z_nom, lean=lean, bank=bank, yr=yr,
                       phase=phase, amp=amp, feet={s: (tuple(st[s][0]), st[s][1], st[s][2], st[s][3], st[s][4]) for s in 'LR'}))
# hip height reach solve: keep hip-ankle distance <= 97% of leg length
def body_rot(fr):
    return Matrix.Rotation(fr['yaw'] + fr['twist'], 3, 'Z') @ Matrix.Rotation(fr['bank'], 3, 'Y') @ Matrix.Rotation(fr['lean'], 3, 'X')
zmax = []
for fr in frames:
    R = body_rot(fr); lim = fr['z_nom']
    for s in 'LR':
        an = Vector(fr['feet'][s][0]); hj_off = R @ HIP_OFF[s]
        hx = fr['xy'] + Vector((hj_off.x, hj_off.y, 0)); dh = (Vector((hx.x, hx.y, 0)) - Vector((an.x, an.y, 0))).length
        reach = REACH * L_LEG
        if dh < reach: lim = min(lim, an.z + math.sqrt(reach ** 2 - dh ** 2) - hj_off.z)
    zmax.append(lim)
z = np.array(zmax); zm = np.array(zmax)
gk = np.exp(-0.5 * (np.arange(-4, 5) / 1.6) ** 2); gk /= gk.sum()
for _ in range(10):
    z = np.minimum(np.convolve(np.pad(z, 4, mode='edge'), gk, mode='valid'), zm)
z = np.convolve(np.pad(z, 3, mode='edge'), np.array([1, 6, 15, 20, 15, 6, 1]) / 64, mode='valid') - 0.002
for fr, zz in zip(frames, z): fr['hz'] = float(zz)

# ---------------- pose helpers (same conventions as the accepted test scripts)
def rot(n, ax, d):
    if abs(d) < 1e-6: return
    bpy.context.view_layer.update()
    pb = PB[P + n]; h = MW @ pb.head
    if ax == 'TWIST': ax = (MW.to_3x3() @ (pb.tail - pb.head)).normalized()
    R = Matrix.Translation(h) @ Matrix.Rotation(math.radians(d), 4, ax) @ Matrix.Translation(-h)
    m = MW.inverted() @ R @ MW @ pb.matrix
    pb.matrix = Matrix.LocRotScale(m.translation, m.to_quaternion(), (1, 1, 1)); pb.scale = (1, 1, 1)
def upper_body(fr):
    """children-first rotations in the rest-facing frame; hips transform is applied afterwards and carries them"""
    g = math.cos(math.pi * fr['phase']); A = 22 * min(fr['v'], 1.4) / 1.1
    head_yaw = max(-35, min(35, 0.3 * fr['yr']))
    L = [('LeftForeArm', 'TWIST', 60), ('RightForeArm', 'TWIST', -60),
         ('LeftArm', 'Y', ARM_DOWN), ('RightArm', 'Y', -ARM_DOWN),
         ('LeftArm', 'X', -A * g), ('RightArm', 'X', A * g),
         ('LeftForeArm', 'X', -12 - 10 * max(0, g) * fr['amp']), ('RightForeArm', 'X', -12 - 10 * max(0, -g) * fr['amp']),
         ('Spine1', 'Z', -math.degrees(fr['twist']) * 1.1), ('Spine', 'X', -math.degrees(fr['lean']) * 0.3),
         ('Neck', 'Z', head_yaw * 0.4), ('Head', 'Z', head_yaw * 0.6 - math.degrees(fr['twist']) * 0.1)]
    depth = lambda n: len(PB[P + n].parent_recursive)
    for n, ax, d in sorted(L, key=lambda e: -depth(e[0])): rot(n, ax, d)
def set_hips(fr):
    hb = PB[P + 'Hips']; Rr = REST_W[P + 'Hips'].to_3x3()
    M = Matrix.Translation(Vector((fr['xy'].x, fr['xy'].y, fr['hz']))) @ (body_rot(fr) @ Rr).to_4x4()
    m = MW.inverted() @ M
    hb.matrix = Matrix.LocRotScale(m.translation, m.to_quaternion(), (1, 1, 1)); hb.scale = (1, 1, 1)
def reset():
    for pb in PB: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)

# ---------------- IK rig: same config as accepted ik.py
def empty(n):
    e = bpy.data.objects.new(n, None); sc.collection.objects.link(e); e.rotation_mode = 'QUATERNION'; return e
cons = {}
for s, nm in (('L', 'Left'), ('R', 'Right')):
    tg, po, fr_, tr_ = empty('IK_target_' + s), empty('IK_pole_' + s), empty('FootRot_' + s), empty('ToeRot_' + s)
    Rf = REST_W[P + nm + 'Foot'].to_3x3(); Rt = REST_W[P + nm + 'ToeBase'].to_3x3()
    for fi, fr in enumerate(frames):
        an, yw, pitch, _, toe = fr['feet'][s]
        tg.location = an; tg.keyframe_insert('location', frame=fi)
        R = body_rot(fr); hj = Vector((fr['xy'].x, fr['xy'].y, fr['hz'])) + R @ HIP_OFF[s]
        by = fr['yaw'] + fr['twist']; dy = (yw - by + math.pi) % (2 * math.pi) - math.pi
        po.location = (hj + Vector(an)) / 2 + fwd(by + KNEE_TO_FOOT * dy) * 0.6; po.keyframe_insert('location', frame=fi)
        rt = fwd(yw).cross(Vector((0, 0, 1)))
        q = (Matrix.Rotation(pitch, 3, rt) @ Matrix.Rotation(yw, 3, 'Z') @ Rf).to_quaternion()
        fr_.rotation_quaternion = q; fr_.keyframe_insert('rotation_quaternion', frame=fi)
        tr_.rotation_quaternion = (Matrix.Rotation(pitch + toe, 3, rt) @ Matrix.Rotation(yw, 3, 'Z') @ Rt).to_quaternion()
        tr_.keyframe_insert('rotation_quaternion', frame=fi)
    c = PB[P + nm + 'Leg'].constraints.new('IK'); c.target = tg; c.pole_target = po; c.chain_count = 2; c.use_stretch = False; c.use_tail = True
    cr = PB[P + nm + 'Foot'].constraints.new('COPY_ROTATION'); cr.target = fr_; cr.target_space = 'WORLD'; cr.owner_space = 'WORLD'
    ct = PB[P + nm + 'ToeBase'].constraints.new('COPY_ROTATION'); ct.target = tr_; ct.target_space = 'WORLD'; ct.owner_space = 'WORLD'
    cons[s] = (c, cr, ct)

def pose_frame(fi):
    sc.frame_set(fi); reset(); upper_body(frames[fi]); set_hips(frames[fi]); bpy.context.view_layer.update()
# pole angle auto-solve at the idle frame (knee should land where the rest knee is, relative to the hip)
def knee_err(s, ang):
    cons[s][0].pole_angle = math.radians(ang); pose_frame(5); nm = 'Left' if s == 'L' else 'Right'
    k = MW @ PB[P + nm + 'Leg'].head; h = MW @ PB[P + nm + 'UpLeg'].head
    rk = REST_W[P + nm + 'Leg'].translation - REST_W[P + nm + 'UpLeg'].translation
    return ((k - h) - Matrix.Rotation(frames[5]['yaw'], 3, 'Z') @ rk).length
pole = {}
for s in 'LR':
    best = min(range(-180, 180, 5), key=lambda a: knee_err(s, a))
    pole[s] = min([best + d * 0.5 for d in range(-10, 11)], key=lambda a: knee_err(s, a)); cons[s][0].pole_angle = math.radians(pole[s])

# ---------------- pass 1: evaluate with constraints, store clean leg matrices
clean = lambda m: Matrix.LocRotScale(m.translation, m.to_quaternion(), (1, 1, 1))
store = {}; reach_err = 0
for fi in range(NF):
    pose_frame(fi)
    for s, nm in (('L', 'Left'), ('R', 'Right')):
        store[(s, fi)] = [clean(PB[P + nm + b].matrix) for b in ('UpLeg', 'Leg', 'Foot', 'ToeBase')]
        reach_err = max(reach_err, ((MW @ PB[P + nm + 'Foot'].head) - Vector(frames[fi]['feet'][s][0])).length)
for s, nm in (('L', 'Left'), ('R', 'Right')):
    PB[P + nm + 'Leg'].constraints.remove(cons[s][0]); PB[P + nm + 'Foot'].constraints.remove(cons[s][1]); PB[P + nm + 'ToeBase'].constraints.remove(cons[s][2])
for o in list(bpy.data.objects):
    if o.name.startswith(('IK_', 'FootRot_', 'ToeRot_')): bpy.data.objects.remove(o)
# ---------------- pass 2: key everything as plain FK
act = bpy.data.actions.new('Loco'); arm.animation_data_create(); arm.animation_data.action = act
for fi in range(NF):
    pose_frame(fi)
    for s, nm in (('L', 'Left'), ('R', 'Right')):
        for b, m in zip(('UpLeg', 'Leg', 'Foot', 'ToeBase'), store[(s, fi)]):
            bpy.context.view_layer.update(); PB[P + nm + b].matrix = m; PB[P + nm + b].scale = (1, 1, 1); PB[P + nm + b].location = (0, 0, 0)
    bpy.context.view_layer.update()
    for pb in PB:
        pb.keyframe_insert('rotation_quaternion', frame=fi)
    PB[P + 'Hips'].keyframe_insert('location', frame=fi)
reset()
bpy.ops.wm.save_as_mainfile(filepath=OUT)
json.dump(dict(fps=FPS, frames=NF, segments=SEGMENTS, pole_angle_deg=pole, ik_reach_error_mm=round(reach_err * 1000, 2),
               leg_length=L_LEG,
               events=[dict(k=e['k'], foot=e['foot'], lift=round(e['t_lift'] * FPS, 2), land=round(e['t_land'] * FPS, 2),
                            to=[e['to'].x, e['to'].y], to_yaw=math.degrees(e['to_yaw']), frm=[e['frm'].x, e['frm'].y],
                            step_len=(e['to'] - e['frm']).length, v=e['v']) for e in events],
               per_frame=[dict(f=i, v=fr['v'], yaw=math.degrees(fr['yaw']), root=[root(fr['t']).x, root(fr['t']).y], hz=fr['hz'],
                               z_nom=fr['z_nom'], stance={s: fr['feet'][s][3] == 'stance' for s in 'LR'},
                               foot_yaw={s: math.degrees(fr['feet'][s][1]) for s in 'LR'}, ankle={s: list(fr['feet'][s][0]) for s in 'LR'}, body_yaw=math.degrees(fr['yaw'] + fr['twist'])) for i, fr in enumerate(frames)]),
          open(PLAN, 'w'))
print('LOCO DONE frames', NF, 'steps', len(events), 'pole', pole, 'reach err mm', round(reach_err * 1000, 2))

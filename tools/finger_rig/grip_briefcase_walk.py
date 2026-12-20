"""Briefcase walk test on MC_01 v3.1 (hands): the approved Loco_IK walk, Joe's right hand closed on the briefcase handle
(grip from grip_briefcase_solve.py), the case hanging from the handle and swinging about the handle axis as a damped pendulum
driven by the hand's motion. Rendered in the Warm Studio office light (released scene opened read-only, never saved).

    python3 -I grip_briefcase_walk.py RIG.blend BRIEFCASE.blend GRIP.json OUTDIR [--frames 150 270] [--abduct DEG] [--no-render] [--res 540x960]
Writes OUTDIR/frames/f###.png, OUTDIR/briefcase_walk_report.json (contact + clearance per frame).
"""
import sys, os, json, math
import bpy, numpy as np
from mathutils import Matrix, Vector, Quaternion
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
RIG, CASE, GRIP, OUT = a[:4]
F0, F1 = (int(a[a.index('--frames') + 1]), int(a[a.index('--frames') + 2])) if '--frames' in a else (150, 270)
ABD = float(a[a.index('--abduct') + 1]) if '--abduct' in a else 0.0
RX, RY = map(int, (a[a.index('--res') + 1] if '--res' in a else '540x960').split('x'))
W = '/home/claude/work'; G = json.load(open(GRIP)); SIDE = G['side']
os.makedirs(f'{OUT}/frames', exist_ok=True)

# 1. approved walk, sampled at every frame (read-only)
bpy.ops.wm.open_mainfile(filepath=f'{W}/v3/final/v3_ik.blend'); src = bpy.data.objects['Joe_Rig']
MATS = []
for f in range(F0, F1):
    bpy.context.scene.frame_set(f)
    MATS.append({pb.name: pb.matrix @ pb.bone.matrix_local.inverted() for pb in src.pose.bones})
M_TAKE = src.matrix_world.copy()

# 2. office scene, Joe v3.1 swapped in (in memory), briefcase appended
bpy.ops.wm.open_mainfile(filepath=f'{W}/releases/ENV_WARM_STUDIO_v1.0/scenes/MC01_STAGE5_1_Office.blend'); sc = bpy.context.scene
old = bpy.data.objects['Joe_Rig']
for o in [old] + list(old.children_recursive): bpy.data.objects.remove(o, do_unlink=True)
with bpy.data.libraries.load(RIG, link=False) as (s_, d_):
    d_.objects = [n for n in s_.objects if n in ('Joe_Rig', 'Arms', 'Eyes', 'Face', 'Hair', 'Legs', 'Mouth', 'Shoes', 'Shorts', 'TShirt')]
for o in d_.objects: sc.collection.objects.link(o)
arm = bpy.data.objects['Joe_Rig']; arm.matrix_world = M_TAKE; JOE = [o for o in arm.children if o.type == 'MESH']
with bpy.data.libraries.load(CASE, link=False) as (s_, d_): d_.objects = list(s_.objects)
case = bpy.data.objects.new('BRIEFCASE', None); sc.collection.objects.link(case)
for o in d_.objects:
    sc.collection.objects.link(o)
    if o.parent is None: o.parent = case
CASE_OBJS = list(d_.objects); HANDLE = [o for o in CASE_OBJS if o.name.startswith('handle') and 'mount' not in o.name]
for o in bpy.data.objects:
    if o.type == 'MESH' and o not in JOE and o not in CASE_OBJS and o.name != 'floor': o.hide_render = True; o.hide_viewport = True
fl = bpy.data.objects.get('floor')
if fl:                                                   # walk on the office floor: move the take so its mid-point sits on the floor centre
    bb = [fl.matrix_world @ Vector(c) for c in fl.bound_box]; fc = sum(bb, Vector()) / 8
    hr = arm.data.bones['mixamorig:Hips'].head_local
    hm = sum((M_TAKE @ (m['mixamorig:Hips'] @ hr) for m in MATS), Vector()) / len(MATS)
    arm.matrix_world = Matrix.Translation(Vector((fc.x - hm.x, fc.y - hm.y, 0))) @ M_TAKE
    print('floor centre', tuple(round(v, 2) for v in fc), 'walk shifted by', round(fc.x - hm.x, 2), round(fc.y - hm.y, 2))
order = sorted(arm.pose.bones, key=lambda b: len(b.parent_recursive))
for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
for b, q in G['fingers'].items(): arm.pose.bones[b].rotation_quaternion = Quaternion(q)
REST = {b.name: b for b in arm.data.bones}


TWIST = None
C_IN_H0 = None


def carry(fr):
    """carry layer for the carrying arm (whole arm subtree, about the shoulder): turn the arm about its own upper-arm axis by
    TWIST so the handle (knuckle line) runs forward-back, then lift it sideways by ABD deg so the case clears his leg."""
    sh = fr[f'mixamorig:{SIDE}Arm'] @ REST[f'mixamorig:{SIDE}Arm'].head_local
    el = fr[f'mixamorig:{SIDE}ForeArm'] @ REST[f'mixamorig:{SIDE}ForeArm'].head_local
    sub = [n for n in fr if n.startswith(f'mixamorig:{SIDE}') and any(k in n for k in ('Arm', 'ForeArm', 'Hand'))]
    if TWIST:
        T = Matrix.Translation(sh) @ Matrix.Rotation(TWIST, 4, (el - sh).normalized()) @ Matrix.Translation(-sh)
        fr = {n: (T @ m if n in sub else m) for n, m in fr.items()}
    if ABD:
        L = fr['mixamorig:LeftUpLeg'] @ REST['mixamorig:LeftUpLeg'].head_local - fr['mixamorig:RightUpLeg'] @ REST['mixamorig:RightUpLeg'].head_local
        L.z = 0; L.normalize(); F = L.cross(Vector((0, 0, 1)))
        ang = math.radians(ABD) * (1 if SIDE == 'Left' else -1)
        T = Matrix.Translation(sh) @ Matrix.Rotation(ang, 4, F) @ Matrix.Translation(-sh)
        fr = {n: (T @ m if n in sub else m) for n, m in fr.items()}
    return level_wrist(fr)


WRIST_LEVEL = float(a[a.index('--wrist-level') + 1]) if '--wrist-level' in a else 0.9
WRIST_MAX = 45.0


def level_wrist(fr):
    """a hand carrying a case keeps its knuckle line near level: bend the wrist (hand + fingers, about the wrist) by
    WRIST_LEVEL of the handle axis's tilt, capped at WRIST_MAX deg."""
    if C_IN_H0 is None or not WRIST_LEVEL: return fr
    hn = f'mixamorig:{SIDE}Hand'; Ha = fr[hn] @ REST[hn].matrix_local; Ra = arm.matrix_world.to_3x3()
    Xw = (Ra @ (Ha.to_3x3() @ C_IN_H0.to_3x3()).col[0]).normalized(); tgt = Vector((Xw.x, Xw.y, 0)).normalized()
    q = Xw.rotation_difference(tgt); ax, ang = q.to_axis_angle(); ang = min(ang * WRIST_LEVEL, math.radians(WRIST_MAX))
    axa = (Ra.inverted() @ ax).normalized(); piv = fr[hn] @ REST[hn].head_local
    T = Matrix.Translation(piv) @ Matrix.Rotation(ang, 4, axa) @ Matrix.Translation(-piv)
    return {n: (T @ m if n.startswith(hn) else m) for n, m in fr.items()}


ARC_C, ARC_R, TUBE_R = Vector((0, 0, 0.2943)), 0.0727, 0.009          # handle centreline: arc in the case's XZ plane (fitted to the mesh)
BOX = ((-0.21, 0.21), (-0.055, 0.055), (0.0, 0.30))                    # case body


def sd_handle(pl):
    v = Vector((pl.x, 0, pl.z)) - ARC_C
    if v.z < 0.012: q = Vector((math.copysign(ARC_R * 0.98, pl.x), 0, 0.012)) + ARC_C    # arc ends (inside the mounts)
    else: q = ARC_C + v.normalized() * ARC_R
    return (pl - q).length - TUBE_R


def sd_box(pl):
    q = [max(lo - c, 0, c - hi) for c, (lo, hi) in zip(pl, BOX)]
    out = Vector(q).length
    if out > 0: return out
    return -min(min(c - lo, hi - c) for c, (lo, hi) in zip(pl, BOX))


def skin(o, dg, idx=None):
    e = o.evaluated_get(dg); me = e.to_mesh(); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); e.to_mesh_clear()
    co = co.reshape(-1, 3); co = co if idx is None else co[idx]
    M = np.array(o.matrix_world); return co @ M[:3, :3].T + M[:3, 3]


def inside(bvh, p):
    n, o, d = 0, Vector(p), Vector((0.0123, 0.0071, 1.0)).normalized()
    for _ in range(20):
        loc, _, _, dist = bvh.ray_cast(o, d)
        if loc is None: break
        n += 1; o = loc + d * 1e-5
    return n % 2 == 1


def pose(fr):
    for pb in order:
        if pb.name in fr: pb.matrix = fr[pb.name] @ pb.bone.matrix_local
        bpy.context.view_layer.update()


# 3. simulate: rigid grip placement, then the case turns about the handle axis (local X) as a damped pendulum
C_IN_H0 = Matrix(G['case_in_hand'])


def handle_axis(fr):
    pose(fr); Hm = arm.matrix_world @ arm.pose.bones[f'mixamorig:{SIDE}Hand'].matrix
    return (Hm @ C_IN_H0).to_3x3().col[0].normalized()


def fwd_of(fr):
    L = (fr['mixamorig:LeftUpLeg'] @ REST['mixamorig:LeftUpLeg'].head_local - fr['mixamorig:RightUpLeg'] @ REST['mixamorig:RightUpLeg'].head_local)
    L = arm.matrix_world.to_3x3() @ L; L.z = 0; L.normalize(); return L.cross(Vector((0, 0, 1)))


best = None
for deg in range(-120, 121, 4):
    TWIST = math.radians(deg); err = []
    for fr in MATS[::6]:
        X = handle_axis(carry(fr)); F = fwd_of(fr); err.append(1 - abs(X.dot(F)) + abs(X.z))
    e = float(np.mean(err))
    if best is None or e < best[0]: best = (e, deg)
TWIST = math.radians(best[1]); print('carry twist', best[1], 'deg, misalignment', round(best[0], 3))
C_IN_H = Matrix(G['case_in_hand']); HZ = G['handle_z']; dt = 1 / 30; Lp = 0.20; g = 9.81; zeta = float(a[a.index('--zeta') + 1]) if '--zeta' in a else 1.2; wn = math.sqrt(g / Lp)   # a fist on the handle has friction: well damped
placements, pivots, axes = [], [], []
for fr in MATS:
    fr = carry(fr); pose(fr)
    Hm = arm.matrix_world @ arm.pose.bones[f'mixamorig:{SIDE}Hand'].matrix
    R = Hm @ C_IN_H; pivots.append(np.array(R @ Vector((0, 0, HZ)))); axes.append(np.array(R.to_3x3().col[0].normalized()))
P = np.array(pivots); A = np.array(axes)
# gravity levels the case: the handle may rock inside the loose fist, so only LEVEL x the hand's tilt of the handle axis is kept
LEVEL = float(a[a.index('--level') + 1]) if '--level' in a else 1.0
tz = np.degrees(np.arcsin(np.clip(A[:, 2], -1, 1))); print('handle axis tilt from the hand, deg: %.1f..%.1f' % (tz.min(), tz.max()))
A[:, 2] *= LEVEL; A /= np.linalg.norm(A, axis=1, keepdims=True)
acc = np.gradient(np.gradient(P, dt, axis=0), dt, axis=0)
th, om, TH = 0.0, 0.0, []
for rep in range(2):                                   # second pass starts from the first pass's end state (steady swing)
    TH = []
    for i in range(len(P)):
        X = A[i]; up = np.array([0, 0, 1.0]); Z0 = up - X * (up @ X); Z0 /= np.linalg.norm(Z0); E = np.cross(Z0, X)   # hanging frame
        aE = acc[i] @ E
        for _ in range(10):
            al = -(wn ** 2) * math.sin(th) - aE / Lp * math.cos(th) - 2 * zeta * wn * om
            om += al * dt / 10; th += om * dt / 10
        TH.append(th)
# the handle turns inside the fist as the case hangs; close the fingers on it at the median hanging angle of the walk
psi = []
for i, fr in enumerate(MATS):
    pose(carry(fr)); Hm = arm.matrix_world @ arm.pose.bones[f'mixamorig:{SIDE}Hand'].matrix; Rr = (Hm @ C_IN_H).to_3x3()
    X = Vector(A[i]); up = Vector((0, 0, 1)); Z0 = (up - X * up.dot(X)).normalized(); Zh = Quaternion(X, TH[i]) @ Z0
    psi.append(math.atan2(Rr.col[2].cross(Zh).dot(X), Rr.col[2].dot(Zh)))
psi = np.array(psi); k_mid = int(np.argmin(np.abs(psi - np.median(psi))))
pose(carry(MATS[k_mid])); Hm = arm.matrix_world @ arm.pose.bones[f'mixamorig:{SIDE}Hand'].matrix
Rr = Hm @ C_IN_H; piv = Rr @ Vector((0, 0, HZ)); Xr = Rr.to_3x3().col[0]
case.matrix_world = Matrix.Translation(piv) @ Matrix.Rotation(float(np.median(psi)), 4, Xr) @ Matrix.Translation(-piv) @ Rr
bpy.context.view_layer.update()
hb = grab.prop_bvh([o for o in CASE_OBJS if o.name.startswith('handle') and 'mount' not in o.name])
flip = (lambda e: (e[0], -e[1], -e[2])) if SIDE == 'Right' else (lambda e: e)
F4 = ('Index', 'Middle', 'Ring', 'Pinky')
st = {f: [flip((-5, 0, 0))] * 3 for f in F4}; st['Thumb'] = [flip((-5, 0, 10)), flip((0, 0, 0)), flip((0, 0, 0))]
mx = {f: [flip((95, 0, 0)), flip((110, 0, 0)), flip((90, 0, 0))] for f in F4}; mx['Thumb'] = [flip((10, 0, -25)), flip((30, 0, 0)), flip((55, 0, 0))]
fp, frep = grab.close_on(arm, bpy.data.objects['Arms'], SIDE, hb, st, mx, fingers=F4 + ('Thumb',), margin=0.003)
G['fingers'] = fp; print('refit fingers at median handle turn %.1f deg' % math.degrees(float(np.median(psi))), json.dumps(frep))
rep = dict(frames=[], level_keep=LEVEL, wrist_level=WRIST_LEVEL, abduct_deg=ABD, carry_twist_deg=best[1], pendulum=dict(length_m=Lp, damping=zeta), grip=G['contact'])
legs = [o for o in JOE if o.name in ('Legs', 'Shorts', 'Shoes', 'TShirt')]
FIDX = {f: grab.follower_verts(bpy.data.objects['Arms'], {f'mixamorig:{SIDE}Hand{f}{i}' for i in (1, 2, 3)}) for f in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')}
os.makedirs(OUT, exist_ok=True)
sc.render.resolution_x, sc.render.resolution_y = RX, RY; sc.render.image_settings.file_format = 'PNG'
cam = bpy.data.objects.get('c') or bpy.data.objects.new('c', bpy.data.cameras.new('c'))
if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
sc.camera = cam; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24; cam.data.lens = 40; cam.data.shift_x = cam.data.shift_y = 0
HIPS = []
for i, fr in enumerate(MATS):
    fr = carry(fr); pose(fr); HIPS.append(np.array(arm.matrix_world @ arm.pose.bones['mixamorig:Hips'].head))
HIPS = np.array(HIPS); k = 9; HS = np.array([HIPS[max(0, i - k):i + k + 1].mean(0) for i in range(len(HIPS))])
fwd_dir = HIPS[-1] - HIPS[0]; fwd_dir[2] = 0; fwd_dir /= np.linalg.norm(fwd_dir)
side_dir = np.cross(fwd_dir, [0, 0, 1]) * (1 if SIDE == 'Right' else -1)      # towards the carrying side
view = fwd_dir * 0.55 + side_dir * 0.85; view /= np.linalg.norm(view)
for i, fr in enumerate(MATS):
    fr = carry(fr); pose(fr)
    X = Vector(A[i]); up = Vector((0, 0, 1)); Z0 = (up - X * up.dot(X)).normalized()
    Z = Quaternion(X, TH[i]) @ Z0; Y = Z.cross(X)
    case.matrix_world = Matrix.Translation(Vector(P[i])) @ Matrix((X, Y, Z)).transposed().to_4x4() @ Matrix.Translation((0, 0, -HZ))
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); Ci = case.matrix_world.inverted()
    con = grab.contact_report(bpy.data.objects['Arms'], grab.prop_bvh(HANDLE), SIDE)   # signed distance to the handle mesh
    clear = 1e9; floor_gap = 1e9
    worst = None
    for o in legs:
        for p in skin(o, dg)[::2]:
            d_ = sd_box(Ci @ Vector(p))
            if d_ < clear: clear, worst = d_, (o.name, [round(x, 3) for x in (Ci @ Vector(p))])
    for o in CASE_OBJS:
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]; floor_gap = min(floor_gap, min(v.z for v in bb))
    rep['frames'].append(dict(frame=F0 + i, swing_deg=round(math.degrees(TH[i]), 2), body_clearance_mm=round(clear * 1000, 1),
                              case_bottom_z_mm=round(floor_gap * 1000, 1), worst=worst, fingers_min_mm={f: v['min_mm'] for f, v in con.items()}))
    tgt = Vector(HS[i]) + Vector((0, 0, -0.05)); loc = tgt + Vector(view) * 3.4 + Vector((0, 0, 0.35))
    cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
    if '--no-render' not in a:
        sc.render.filepath = f'{OUT}/frames/f{i:03d}.png'; neutral_face(); bpy.ops.render.render(write_still=True)
fr_ = rep['frames']
rep['summary'] = dict(frames=len(fr_), min_body_clearance_mm=min(f['body_clearance_mm'] for f in fr_),
                      frames_penetrating=sum(f['body_clearance_mm'] < 0 for f in fr_), min_case_bottom_mm=min(f['case_bottom_z_mm'] for f in fr_),
                      swing_deg_range=[min(f['swing_deg'] for f in fr_), max(f['swing_deg'] for f in fr_)],
                      finger_min_mm={k: min(f['fingers_min_mm'][k] for f in fr_) for k in fr_[0]['fingers_min_mm']})
json.dump(rep, open(f'{OUT}/briefcase_walk_report.json', 'w'), indent=1)
print('SUMMARY', json.dumps(rep['summary']))

# Build all stage-1 clips. usage: ub_build.py LOCO_BASE.blend OUT_STANCE.blend OUT_WALK.blend CLIPS.json
# LOCO_BASE.blend = accepted locomotion run on MC_01 v3 (rig imported from the v3 GLB, action 'Loco_IK').
import bpy, sys, math, json
from mathutils import Matrix, Vector
sys.path.insert(0, '/home/claude/work/ub'); from ub_lib import *
BASE, OUT_STANCE, OUT_WALK, CLIPS = sys.argv[-4:]
G = 2.0   # gap between stance clips in the shared timeline (s)

def ev(preset, t, transition=0.8, intensity=1.0, **k): return dict(preset=preset, t=t, transition=transition, intensity=intensity, **k)
STILL = [ev('IDLE_NEUTRAL', 0, 0.01, intensity=0.0)]          # isolated preset clips: no breathing underneath (pure layer)
CL = []   # (name, length_s, events, base)
for n in ('IDLE_NEUTRAL', 'IDLE_RELAXED', 'IDLE_ATTENTIVE'): CL.append((n, 8.0, [ev(n, 0, 0.01)], 'STANCE'))
for n in ('SHIFT_LEFT', 'SHIFT_RIGHT', 'SHIFT_FORWARD', 'SHIFT_BACK'): CL.append((n, 3.0, STILL + [ev(n, 0.3, 1.1)], 'STANCE'))
CL.append(('RETURN_NEUTRAL', 2.5, STILL + [ev('SHIFT_LEFT', 0, 0.01), ev('RETURN_NEUTRAL', 0.3, 1.1)], 'STANCE'))
for n in ('LOOK_LEFT', 'LOOK_RIGHT', 'LOOK_UP', 'LOOK_DOWN', 'HEAD_TILT'): CL.append((n, 2.5, STILL + [ev(n, 0.3, 0.7)], 'STANCE'))
for n in ('TORSO_TURN_LEFT', 'TORSO_TURN_RIGHT'): CL.append((n, 3.0, STILL + [ev(n, 0.3, 1.0)], 'STANCE'))
CL.append(('LOOK_RETURN_NEUTRAL', 2.5, STILL + [ev('LOOK_LEFT', 0, 0.01), ev('LOOK_RETURN_NEUTRAL', 0.3, 0.8)], 'STANCE'))
# blend combinations
CL.append(('COMBO_IDLE_LOOK', 10.0, [ev('IDLE_NEUTRAL', 0, 0.01), ev('LOOK_LEFT', 1.5, 0.7, 0.8), ev('LOOK_RETURN_NEUTRAL', 3.6, 0.8),
                                      ev('LOOK_RIGHT', 5.2, 0.7, 0.9), ev('LOOK_DOWN', 6.6, 0.6, 0.5, yaw=-30), ev('LOOK_RETURN_NEUTRAL', 8.3, 0.9)], 'STANCE'))
CL.append(('COMBO_IDLE_SHIFT', 10.0, [ev('IDLE_NEUTRAL', 0, 0.01), ev('SHIFT_LEFT', 1.2, 1.2, 0.8), ev('SHIFT_RIGHT', 4.2, 1.6, 0.8),
                                       ev('RETURN_NEUTRAL', 7.4, 1.2)], 'STANCE'))
CL.append(('COMBO_RELAXED_LOOKAROUND', 10.0, [ev('IDLE_RELAXED', 0, 0.01), ev('LOOK_LEFT', 1.4, 0.9, 0.7), ev('TORSO_TURN_LEFT', 2.6, 1.1, 0.6),
                                               ev('LOOK_RETURN_NEUTRAL', 4.6, 1.0), ev('LOOK_RIGHT', 6.0, 0.8, 0.8), ev('LOOK_UP', 7.4, 0.7, 0.5, yaw=-25),
                                               ev('LOOK_RETURN_NEUTRAL', 8.8, 0.9)], 'STANCE'))
WALK_CL = [('COMBO_WALK_HEAD', 66, 216, [ev('IDLE_NEUTRAL', 0, 0.01, intensity=0.6), ev('LOOK_LEFT', 0.8, 0.6, 0.8), ev('LOOK_RETURN_NEUTRAL', 2.0, 0.7),
                                          ev('LOOK_RIGHT', 3.0, 0.6, 0.7), ev('LOOK_RETURN_NEUTRAL', 4.1, 0.6)]),
           ('COMBO_WALK_TORSO', 66, 216, [ev('IDLE_NEUTRAL', 0, 0.01, intensity=0.6), ev('TORSO_TURN_LEFT', 0.6, 0.9, 0.55), ev('LOOK_RETURN_NEUTRAL', 2.2, 0.9),
                                           ev('TORSO_TURN_RIGHT', 3.1, 0.9, 0.55), ev('LOOK_RETURN_NEUTRAL', 4.2, 0.7)])]

bpy.ops.wm.open_mainfile(filepath=BASE); sc = bpy.context.scene; sc.render.fps = FPS
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; PB = arm.pose.bones; MW = arm.matrix_world; B = arm.data.bones
loco = bpy.data.actions['Loco_IK']
for pb in PB: pb.rotation_mode = 'QUATERNION'
REST_W = {b.name: (MW @ b.matrix_local) for b in B}
L_LEG = B[P + 'LeftUpLeg'].length + B[P + 'LeftLeg'].length
HIP_OFF = {s: REST_W[P + nm + 'UpLeg'].translation - REST_W[P + 'Hips'].translation for s, nm in (('L', 'Left'), ('R', 'Right'))}
W_IDLE, TOE_OUT, ANKLE_Z = 0.13, math.radians(4), 0.091
FOOT = {'L': (Vector((W_IDLE, 0.0, ANKLE_Z)), TOE_OUT), 'R': (Vector((-W_IDLE, 0.0, ANKLE_Z)), -TOE_OUT)}
def fwd(y): return Vector((math.sin(y), -math.cos(y), 0))
def reset():
    for pb in PB: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
ARMS = {('LeftArm', 'Y'): ARM_DOWN, ('RightArm', 'Y'): -ARM_DOWN}
def arm_carry():
    for b, ax, d in (('LeftForeArm', 'TWIST', 60), ('RightForeArm', 'TWIST', -60), ('LeftArm', 'Y', ARM_DOWN), ('RightArm', 'Y', -ARM_DOWN),
                     ('LeftForeArm', 'X', -12), ('RightForeArm', 'X', -12)):
        bpy.context.view_layer.update(); pb = PB[P + b]; h = MW @ pb.head
        axis = (MW.to_3x3() @ (pb.tail - pb.head)).normalized() if ax == 'TWIST' else ax
        R = Matrix.Translation(h) @ Matrix.Rotation(math.radians(d), 4, axis) @ Matrix.Translation(-h)
        m = MW.inverted() @ R @ MW @ pb.matrix; pb.matrix = Matrix.LocRotScale(m.translation, m.to_quaternion(), (1, 1, 1))
def hips_rot(h): return Matrix.Rotation(math.radians(h['yaw']), 3, 'Z') @ Matrix.Rotation(math.radians(h['roll']), 3, 'Y') @ Matrix.Rotation(math.radians(h['pitch']), 3, 'X')
def hips_height(h):
    """support leg nearly straight (99.5 %), unloaded leg <= 98.5 % (its knee softens), neutral 99.3 %"""
    R = hips_rot(h); side = h['dx'] / 0.045 if h['dx'] else 0.0
    lim = []
    for s in 'LR':
        sup = (side > 0 and s == 'L') or (side < 0 and s == 'R'); k = abs(side)
        reach = (0.993 + 0.002 * k) if sup else (0.993 - 0.008 * k)
        hj = R @ HIP_OFF[s]; an = FOOT[s][0]
        dh = Vector((h['dx'] + hj.x - an.x, h['dy'] + hj.y - an.y, 0)).length
        lim.append(an.z + math.sqrt(max(1e-6, (reach * L_LEG) ** 2 - dh * dh)) - hj.z)
    return min(lim)
def set_hips(h):
    hb = PB[P + 'Hips']; Rr = REST_W[P + 'Hips'].to_3x3()
    M = Matrix.Translation(Vector((h['dx'], h['dy'], hips_height(h)))) @ (hips_rot(h) @ Rr).to_4x4()
    m = MW.inverted() @ M; hb.matrix = Matrix.LocRotScale(m.translation, m.to_quaternion(), (1, 1, 1)); hb.scale = (1, 1, 1)

# ---------------- stance clips: one shared timeline, legs by IK to fixed feet
timeline = []; t0 = 0.0
for name, L, events, base in CL:
    comp = Composer(events, L, seed=abs(hash(name)) % 1000)
    timeline.append((name, int(round(t0 * FPS)), int(round(L * FPS)), comp)); t0 += L + G
NF = timeline[-1][1] + timeline[-1][2] + 1
frames = {}
for name, f0, n, comp in timeline:
    for i in range(n + 1): frames[f0 + i] = comp.frame(i)
neutral = Composer(STILL, 1).frame(0)
def pose_at(f):
    fr = frames.get(f, neutral); reset(); arm_carry(); apply_rotations(arm, fr['rot'], 0.0); set_hips(fr['hips']); bpy.context.view_layer.update()
def empty(n):
    e = bpy.data.objects.new(n, None); sc.collection.objects.link(e); e.rotation_mode = 'QUATERNION'; return e
cons = {}
for s, nm in (('L', 'Left'), ('R', 'Right')):
    an, fy = FOOT[s]; tg, po, fr_, tr_ = empty('IK_t' + s), empty('IK_p' + s), empty('FR' + s), empty('TR' + s)
    tg.location = an
    fr_.rotation_quaternion = (Matrix.Rotation(fy, 3, 'Z') @ REST_W[P + nm + 'Foot'].to_3x3()).to_quaternion()
    tr_.rotation_quaternion = (Matrix.Rotation(fy, 3, 'Z') @ REST_W[P + nm + 'ToeBase'].to_3x3()).to_quaternion()
    po.location = an + Vector((0, 0, 0.45)) + fwd(0.6 * fy) * 0.6
    c = PB[P + nm + 'Leg'].constraints.new('IK'); c.target = tg; c.pole_target = po; c.chain_count = 2; c.use_stretch = False; c.use_tail = True
    cr = PB[P + nm + 'Foot'].constraints.new('COPY_ROTATION'); cr.target = fr_
    ct = PB[P + nm + 'ToeBase'].constraints.new('COPY_ROTATION'); ct.target = tr_
    cons[s] = (c, cr, ct)
def knee_err(s, ang):
    cons[s][0].pole_angle = math.radians(ang); pose_at(-1); nm = 'Left' if s == 'L' else 'Right'
    k = MW @ PB[P + nm + 'Leg'].head; h = MW @ PB[P + nm + 'UpLeg'].head
    rk = REST_W[P + nm + 'Leg'].translation - REST_W[P + nm + 'UpLeg'].translation
    return ((k - h).normalized() - rk.normalized()).length
pole = {}
for s in 'LR':
    best = min(range(-180, 180, 5), key=lambda a: knee_err(s, a))
    pole[s] = min([best + d * 0.5 for d in range(-10, 11)], key=lambda a: knee_err(s, a)); cons[s][0].pole_angle = math.radians(pole[s])
clean = lambda m: Matrix.LocRotScale(m.translation, m.to_quaternion(), (1, 1, 1))
LEGB = ('UpLeg', 'Leg', 'Foot', 'ToeBase'); store = {}
for f in range(NF):
    sc.frame_set(f); pose_at(f)
    for s, nm in (('L', 'Left'), ('R', 'Right')): store[(s, f)] = [clean(PB[P + nm + b].matrix) for b in LEGB]
for s, nm in (('L', 'Left'), ('R', 'Right')):
    PB[P + nm + 'Leg'].constraints.remove(cons[s][0]); PB[P + nm + 'Foot'].constraints.remove(cons[s][1]); PB[P + nm + 'ToeBase'].constraints.remove(cons[s][2])
for o in list(bpy.data.objects):
    if o.name.startswith(('IK_', 'FR', 'TR')) and o.type == 'EMPTY': bpy.data.objects.remove(o)
act = bpy.data.actions.new('UB_STANCE'); arm.animation_data.action = act
for f in range(NF):
    sc.frame_set(f); pose_at(f)
    for s, nm in (('L', 'Left'), ('R', 'Right')):
        for b, m in zip(LEGB, store[(s, f)]):
            bpy.context.view_layer.update(); PB[P + nm + b].matrix = m; PB[P + nm + b].scale = (1, 1, 1); PB[P + nm + b].location = (0, 0, 0)
    bpy.context.view_layer.update()
    for pb in PB: pb.keyframe_insert('rotation_quaternion', frame=f)
    PB[P + 'Hips'].keyframe_insert('location', frame=f)
reset(); sc.frame_start, sc.frame_end = 0, NF - 1
bpy.ops.wm.save_as_mainfile(filepath=OUT_STANCE)
meta = dict(fps=FPS, stance_frames=NF, pole_angle=pole,
            clips=[dict(name=n, start=f0, frames=k + 1, base='STANCE') for n, f0, k, _ in timeline])

# ---------------- walking combos: additive look/torso on top of the accepted locomotion (hips + legs untouched)
bpy.ops.wm.open_mainfile(filepath=BASE); sc = bpy.context.scene
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; PB = arm.pose.bones
for pb in PB: pb.rotation_mode = 'QUATERNION'
loco = bpy.data.actions['Loco_IK']
for name, a, b, events in WALK_CL:
    comp = Composer(events, (b - a) / FPS, seed=5, base='WALK'); vals = []
    for f in range(a, b + 1):
        arm.animation_data.action = loco; sc.frame_set(f)
        hb = PB[P + 'Hips']; R = arm.matrix_world.to_3x3() @ hb.matrix.to_3x3() @ arm.data.bones[P + 'Hips'].matrix_local.to_3x3().inverted()
        fv = R @ Vector((0, -1, 0)); heading = math.atan2(fv.x, -fv.y)
        fr = comp.frame(f - a)
        for k in fr['rot']: assert k[0] not in ('Hips',) and 'Leg' not in k[0] and 'Foot' not in k[0]
        apply_rotations(arm, fr['rot'], heading); bpy.context.view_layer.update()
        vals.append({pb.name: (pb.rotation_quaternion.copy(), pb.location.copy()) for pb in PB})
    na = bpy.data.actions.new(name); na.use_fake_user = True; arm.animation_data.action = na
    for i, v in enumerate(vals):
        for pb in PB:
            pb.rotation_quaternion, pb.location = v[pb.name]; pb.keyframe_insert('rotation_quaternion', frame=i); pb.keyframe_insert('location', frame=i)
    meta['clips'].append(dict(name=name, start=0, frames=len(vals), base='WALK', loco_frames=[a, b]))
arm.animation_data.action = None
bpy.ops.wm.save_as_mainfile(filepath=OUT_WALK)
json.dump(meta, open(CLIPS, 'w'), indent=1)
print('UB BUILD DONE', NF, 'stance frames;', len(meta['clips']), 'clips; pole', pole)

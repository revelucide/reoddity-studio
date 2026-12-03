# ik_lock.py - generalized copy of the accepted ik.py (identical algorithm), frame range + action names as arguments.
# usage: ik_lock.py IN.blend OUT.blend LOG.json F0 F1 OUT_ACTION_NAME   (ik.py == F0 270, F1 389, RigTest_IK)
# 1) FK pass: per foot, shoe contact verts + FK ankle/knee/foot transforms
# 2) Lock: each contacting vertex is pinned to where it first touched; foot target = FK ankle + mean correction
#    (heel-to-toe roll is preserved because the pin follows whichever verts are on the ground)
# 3) Blender IK constraint (chain 2) + per-frame pole target, pole angle auto-solved
# 4) Bake: UpLeg/Leg from IK, Foot keeps its FK world rotation; keyed into a copy of the action
import bpy, sys, json, math, numpy as np
from mathutils import Vector, Matrix
IN, OUT, LOG, _F0, _F1, OUT_ACTION = sys.argv[-6:]
bpy.ops.wm.open_mainfile(filepath=IN)
sc = bpy.context.scene
arm = bpy.data.objects['Joe_Rig']; PB = arm.pose.bones; P = 'mixamorig:'
shoes = bpy.data.objects['Shoes']
F0, F1 = int(_F0), int(_F1)
CONTACT_Z = 0.004       # m: vertex counts as touching the ground
import os
RELEASE = int(os.environ.get('IK_RELEASE', '4'))
POLE_MODE = os.environ.get('IK_POLE', 'hips')       # 'hips' = accepted ik.py behaviour, 'fk' = keep incoming knee aim  # frames to ease the correction back to zero after lift-off
SIDES = {'L': ('Left', 1), 'R': ('Right', -1)}

def shoe_world():
    dg = bpy.context.evaluated_depsgraph_get(); ev = shoes.evaluated_get(dg)
    c = np.empty(len(ev.data.vertices) * 3); ev.data.vertices.foreach_get('co', c)
    M = np.array(ev.matrix_world); return c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
MW = arm.matrix_world
side_mask = None
# ---------- 1. FK pass
fk = {s: {} for s in SIDES}
for f in range(F0, F1 + 1):
    sc.frame_set(f); c = shoe_world()
    if side_mask is None: side_mask = {'L': c[:, 0] > 0, 'R': c[:, 0] <= 0}
    hips = PB[P + 'Hips']
    for s, (nm, _) in SIDES.items():
        fk[s][f] = dict(co=c[side_mask[s]].copy(),
                        ankle=(MW @ PB[P + nm + 'Foot'].head).copy(),
                        knee=(MW @ PB[P + nm + 'Leg'].head).copy(),
                        hip=(MW @ PB[P + nm + 'UpLeg'].head).copy(),
                        foot_m=(PB[P + nm + 'Foot'].matrix).copy(),
                        hips_rot=(MW.to_3x3() @ hips.matrix.to_3x3()).copy())
hips_rest_rot = (MW.to_3x3() @ arm.data.bones[P + 'Hips'].matrix_local.to_3x3())

# ---------- 2. lock targets
targets = {s: {} for s in SIDES}; contact = {s: {} for s in SIDES}
for s in SIDES:
    pinned = {}; corr = Vector((0, 0)); last_corr = Vector((0, 0)); since_off = 99
    for f in range(F0, F1 + 1):
        co = fk[s][f]['co']; on = np.where(co[:, 2] < CONTACT_Z)[0]
        contact[s][f] = len(on) > 0
        # forget pins for verts that left the ground
        for v in list(pinned):
            if co[v, 2] >= CONTACT_Z: del pinned[v]
        for v in on:
            if v not in pinned:
                # a vertex touching down is pinned where it lands, already shifted by the current correction
                pinned[int(v)] = co[v, :2] + np.array(corr if len(pinned) else (0, 0))
        if len(on):
            d = np.mean([pinned[int(v)] - co[v, :2] for v in on], axis=0)
            corr = Vector(d); last_corr = corr.copy(); since_off = 0
        else:
            since_off += 1
            k = max(0.0, 1 - since_off / RELEASE); k = k * k * (3 - 2 * k)
            corr = last_corr * k
        a = fk[s][f]['ankle']
        targets[s][f] = Vector((a.x + corr.x, a.y + corr.y, a.z))

# ---------- 3. IK rig (temporary)
def add_empty(name):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); return e
cons = {}
for s, (nm, sx) in SIDES.items():
    tgt = add_empty(f'IK_target_{s}'); pole = add_empty(f'IK_pole_{s}')
    for f in range(F0, F1 + 1):
        tgt.location = targets[s][f]; tgt.keyframe_insert('location', frame=f)
        fwd = (fk[s][f]['hips_rot'] @ hips_rest_rot.inverted()) @ Vector((0, -1, 0))
        if POLE_MODE == 'fk':   # keep the incoming knee direction (falls back to hips forward when the leg is straight)
            kd = fk[s][f]['knee'] - (fk[s][f]['hip'] + fk[s][f]['ankle']) / 2
            if kd.length > 0.01: fwd = kd.normalized()
        pole.location = fk[s][f]['knee'] + fwd * 0.6; pole.keyframe_insert('location', frame=f)
    c = PB[P + nm + 'Leg'].constraints.new('IK')
    c.target = tgt; c.pole_target = pole; c.chain_count = 2; c.use_stretch = False; c.use_tail = False
    # use_tail=False -> IK drives the Leg bone's HEAD? no: chain end is the bone's tail with use_tail True.
    c.use_tail = True
    cons[s] = c

# auto-solve pole angle: with target = FK ankle (frame with zero correction), match FK knee
def knee_err(s, ang, frames):
    cons[s].pole_angle = math.radians(ang); e = 0
    for f in frames:
        sc.frame_set(f); e += ((MW @ PB[P + SIDES[s][0] + 'Leg'].head) - fk[s][f]['knee']).length
    return e
probe = [F0 + 2, F0 + 9, F0 + 17]
for s in SIDES:
    for fr in probe: targets_saved = None
    best = min(range(-180, 180, 5), key=lambda a: knee_err(s, a, probe))
    fine = min([best + d * 0.5 for d in range(-10, 11)], key=lambda a: knee_err(s, a, probe))
    cons[s].pole_angle = math.radians(fine)

# ---------- 4. bake
solved = {}
for f in range(F0, F1 + 1):
    sc.frame_set(f); bpy.context.view_layer.update()
    for s, (nm, _) in SIDES.items():
        clean = lambda m: Matrix.LocRotScale(m.translation, m.to_quaternion(), (1, 1, 1))
        up = clean(PB[P + nm + 'UpLeg'].matrix); lg = clean(PB[P + nm + 'Leg'].matrix)
        ft = clean(fk[s][f]['foot_m'])
        ft.translation = (lg @ Matrix.Translation((0, PB[P + nm + 'Leg'].length, 0))).translation
        solved[(s, f)] = (up, lg, ft, (MW @ lg.translation), (MW @ ft.translation))
reach = {s: max((solved[(s, f)][4] - targets[s][f]).length for f in range(F0, F1 + 1)) for s in SIDES}
pole_deg = {s: round(math.degrees(cons[s].pole_angle), 1) for s in SIDES}
for s, (nm, _) in SIDES.items():
    PB[P + nm + 'Leg'].constraints.remove(cons[s])
for o in list(bpy.data.objects):
    if o.name.startswith('IK_'): bpy.data.objects.remove(o)
fk_act = arm.animation_data.action
ik_act = fk_act.copy(); ik_act.name = OUT_ACTION; arm.animation_data.action = ik_act
fk_act.use_fake_user = True
for f in range(F0, F1 + 1):
    sc.frame_set(f)
    for s, (nm, _) in SIDES.items():
        up, lg, ft = solved[(s, f)][:3]
        for b, m in ((nm + 'UpLeg', up), (nm + 'Leg', lg), (nm + 'Foot', ft)):
            bpy.context.view_layer.update(); PB[P + b].matrix = m
            PB[P + b].scale = (1, 1, 1); PB[P + b].location = (0, 0, 0)
        bpy.context.view_layer.update()
        for b in (nm + 'UpLeg', nm + 'Leg', nm + 'Foot'):
            PB[P + b].keyframe_insert('rotation_quaternion', frame=f)
# guard: no stray scale/location left on any non-root bone
for pb in PB:
    pb.scale = (1, 1, 1)
    if pb.parent is not None: pb.location = (0, 0, 0)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
json.dump({'pole_angle_deg': pole_deg, 'max_reach_error_mm': {s: round(v * 1000, 2) for s, v in reach.items()},
           'max_correction_mm': {s: round(max((targets[s][f] - fk[s][f]['ankle']).length for f in range(F0, F1 + 1)) * 1000, 1) for s in SIDES},
           'contact_frames': {s: sum(contact[s].values()) for s in SIDES}}, open(LOG, 'w'), indent=1)
print('IK DONE', open(LOG).read())

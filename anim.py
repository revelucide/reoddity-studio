# Rig test animation on the exported GLB.
# Sections (30 fps): A 0-89 turn | B 90-179 arms | C 180-269 legs | D 270-389 walk
import bpy, sys, math
from mathutils import Matrix, Vector
GLB, OUT = sys.argv[-2:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
sc = bpy.context.scene; sc.render.fps = 30; sc.frame_start = 0; sc.frame_end = 389
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
P = 'mixamorig:'
PB = arm.pose.bones
for pb in PB: pb.rotation_mode = 'QUATERNION'
shoes = bpy.data.objects['Shoes']

def ss(x): x = max(0., min(1., x)); return x * x * (3 - 2 * x)
def seg(f, a, b): return ss((f - a) / (b - a))
def rot(n, ax, d):
    if abs(d) < 1e-6: return
    bpy.context.view_layer.update()
    pb = PB[P + n]; h = arm.matrix_world @ pb.head
    if ax == 'TWIST': ax = (arm.matrix_world.to_3x3() @ (pb.tail - pb.head)).normalized()
    R = Matrix.Translation(h) @ Matrix.Rotation(math.radians(d), 4, ax) @ Matrix.Translation(-h)
    m = arm.matrix_world.inverted() @ R @ arm.matrix_world @ pb.matrix
    pb.matrix = Matrix.LocRotScale(m.translation, m.to_quaternion(), (1, 1, 1))
    pb.scale = (1, 1, 1)

TW = float(sys.argv[-3]) if len(sys.argv) > 3 and sys.argv[-3].lstrip('-').isdigit() else 0.0
def pose(f):
    L0 = [("LeftForeArm", "TWIST", TW), ("RightForeArm", "TWIST", -TW)]
    """returns dict: hips_loc, list of (bone, axis, deg) in parent-first order"""
    L = list(L0); hz = 0.0; turn = 0.0
    down = 40.0                                     # A-pose -> relaxed arms
    if f < 90:                                       # A: full-body turn
        a = seg(f, 0, 15) * down
        turn = 360 * seg(f, 15, 85)
        arms = dict(LY=a, RY=-a)
        L += [('Hips', 'Z', turn)]
        L += [('LeftArm', 'Y', a), ('RightArm', 'Y', -a), ('LeftForeArm', 'X', -10 * seg(f, 0, 15)), ('RightForeArm', 'X', -10 * seg(f, 0, 15))]
        return hz, L, turn
    if f < 180:                                      # B: arms
        t = f
        fwd = 85 * (seg(t, 95, 110) - seg(t, 115, 125))          # both arms forward to shoulder height
        side = 50 * (seg(t, 125, 135) - seg(t, 140, 150))         # out to T
        over = 115 * (seg(t, 140, 150) - seg(t, 158, 168))         # left arm overhead (limit test)
        curl = 120 * (seg(t, 150, 158) - seg(t, 166, 174))        # right elbow curl
        wave = 25 * math.sin((t - 145) / 30 * 2 * math.pi * 2) * (seg(t, 145, 150) - seg(t, 162, 168))
        L += [('Spine1', 'Z', 0)]
        L += [('LeftArm', 'Y', down - side - over), ('LeftArm', 'X', -fwd),
              ('LeftForeArm', 'X', -10 - 0.4 * fwd), ('LeftForeArm', 'Y', wave)]
        L += [('RightArm', 'Y', -down + side), ('RightArm', 'X', -fwd),
              ('RightForeArm', 'X', -10 - 0.4 * fwd - curl), ('RightHand', 'X', -20 * seg(t, 150, 158) + 20 * seg(t, 166, 174))]
        L += [('Head', 'Z', 15 * math.sin((t - 90) / 90 * 2 * math.pi))]
        return hz, L, 0
    if f < 270:                                      # C: legs
        t = f
        kl = seg(t, 185, 195) - seg(t, 200, 210)                  # left knee raise
        kr = seg(t, 210, 220) - seg(t, 225, 235)                  # right knee raise
        sq = seg(t, 235, 248) - seg(t, 255, 266)                  # squat
        ab = seg(t, 240, 248) * 0                                  # (reserved)
        L += [('Hips', 'X', 0)]
        L += [('Spine', 'X', -18 * sq)]
        L += [('LeftUpLeg', 'X', -75 * kl - 70 * sq), ('LeftLeg', 'X', 95 * kl + 110 * sq), ('LeftFoot', 'X', -20 * kl - 40 * sq)]
        L += [('RightUpLeg', 'X', -75 * kr - 70 * sq), ('RightLeg', 'X', 95 * kr + 110 * sq), ('RightFoot', 'X', -20 * kr - 40 * sq)]
        L += [('LeftArm', 'Y', down), ('RightArm', 'Y', -down),
              ('LeftArm', 'X', -60 * sq), ('RightArm', 'X', -60 * sq),
              ('LeftForeArm', 'X', -15), ('RightForeArm', 'X', -15)]
        return hz, L, 0
    # D: walk cycle, 1 s per 2 steps
    w = seg(f, 270, 280)
    p = (f - 270) / 30 * 2 * math.pi
    s, c = math.sin(p), math.cos(p)
    kL = 5 + 50 * max(0, c) ** 1.3; kR = 5 + 50 * max(0, -c) ** 1.3
    L += [('Hips', 'Z', 5 * s * w), ('Spine1', 'Z', -8 * s * w), ('Spine', 'X', -4 * w)]
    L += [('LeftUpLeg', 'X', -25 * s * w), ('LeftLeg', 'X', kL * w), ('LeftFoot', 'X', (-0.35 * kL + 8 * s) * w)]
    L += [('RightUpLeg', 'X', 25 * s * w), ('RightLeg', 'X', kR * w), ('RightFoot', 'X', (-0.35 * kR - 8 * s) * w)]
    L += [('LeftArm', 'Y', down), ('RightArm', 'Y', -down),
          ('LeftArm', 'X', 22 * s * w), ('RightArm', 'X', -22 * s * w),
          ('LeftForeArm', 'X', (-15 - 8 * max(0, -s)) ), ('RightForeArm', 'X', (-15 - 8 * max(0, s)))]
    L += [('Head', 'Z', -3 * s * w)]
    return hz, L, 0

import numpy as np
def shoe_co():
    dg = bpy.context.evaluated_depsgraph_get(); ev = shoes.evaluated_get(dg)
    c = np.empty(len(ev.data.vertices) * 3); ev.data.vertices.foreach_get('co', c)
    M = np.array(ev.matrix_world); return c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
rest_hips = PB[P + 'Hips'].location.copy()
root_y = 0.0; root_x = 0.0; prev = None; log = []
for f in range(0, 390):
    sc.frame_set(f)
    for pb in PB: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()
    hz, L, turn = pose(f)
    depth = lambda n: len(PB[P + n].parent_recursive)
    for n, ax, d in sorted(L, key=lambda e: -depth(e[0])): rot(n, ax, d)
    bpy.context.view_layer.update()
    # ground lock: lowest shoe point sits on z=0 (pipeline-style auto contact)
    c = shoe_co(); Lm = c[:, 0] > 0
    lz, rz = c[Lm, 2].min(), c[~Lm, 2].min(); dz = -min(lz, rz)
    hb = PB[P + 'Hips']
    if f >= 270:
        side = 'L' if lz < rz else 'R'; sm = Lm if side == 'L' else ~Lm
        ids = np.where(sm & (c[:, 2] < c[sm, 2].min() + 0.005))[0]
        if prev and prev[0] == side:
            pid, pc = prev[1], prev[2]
            d = (c[pid, :2] - pc[pid, :2]).mean(0); root_x -= d[0]; root_y -= d[1]
        prev = (side, ids, c)
    off_w = Vector((root_x, root_y, dz))
    M = hb.matrix.copy(); M.translation += arm.matrix_world.inverted().to_3x3() @ off_w
    hb.matrix = Matrix.LocRotScale(M.translation, M.to_quaternion(), (1, 1, 1)); hb.scale = (1, 1, 1)
    for pb in PB:
        pb.scale = (1, 1, 1)
        if pb.parent is not None: pb.location = (0, 0, 0)
    bpy.context.view_layer.update()
    for pb in PB:
        pb.keyframe_insert('rotation_quaternion', frame=f)
    hb.keyframe_insert('location', frame=f)
    log.append((f, root_y, dz))
for fc in (arm.animation_data.action.fcurves if hasattr(arm.animation_data.action, 'fcurves') else []):
    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
arm.animation_data.action.name = 'RigTest'
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('ANIM DONE', 'walk distance m', round(-log[-1][1], 3) if log[-1][1] else 0)

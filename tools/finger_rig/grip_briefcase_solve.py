"""Briefcase grip, step 1 (static): put the approved briefcase's handle bar across Joe's right palm at rest, close the fingers on it
with the contact solver, and store the grip in the hand bone's space. Rig and prop files are opened read-only.

    python3 -I grip_briefcase_solve.py RIG.blend BRIEFCASE.blend OUT.json [--render DIR]
"""
import sys, json, math, os
import bpy, numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grab

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
RIG, CASE, OUT = a[:3]
SIDE = 'Right'; HANDLE_Z = 0.367; HANDLE_R = 0.009
bpy.ops.wm.open_mainfile(filepath=RIG)
arm = bpy.data.objects['Joe_Rig']; arms = bpy.data.objects['Arms']
with bpy.data.libraries.load(CASE, link=False) as (src, dst): dst.objects = list(src.objects)
case = bpy.data.objects.new('BRIEFCASE', None); bpy.context.scene.collection.objects.link(case)
for o in dst.objects:
    bpy.context.scene.collection.objects.link(o)
    if o.parent is None: o.parent = case
handle = [o for o in dst.objects if o.name.startswith('handle') and not o.name.startswith('handle_mount')]
bpy.context.view_layer.update()


def palm(side):
    m = {f: arm.matrix_world @ arm.pose.bones[f'mixamorig:{side}Hand{f}1'].head for f in ('Index', 'Middle', 'Ring', 'Pinky')}
    H = arm.matrix_world @ arm.pose.bones[f'mixamorig:{side}Hand'].head
    fwd = (sum(m.values(), Vector()) / 4 - H).normalized(); lat = m['Index'] - m['Pinky']; lat = (lat - lat.dot(fwd) * fwd).normalized()
    nrm = fwd.cross(lat) if side == 'Left' else lat.cross(fwd)
    return H, fwd, lat, nrm, sum(m.values(), Vector()) / 4


H, fwd, lat, nrm, mc = palm(SIDE)
# palmar skin under the proximal phalanges: highest projection on the palm normal near the knuckle line, 2.5 cm towards the fingers
V = np.array([arms.matrix_world @ v.co for v in arms.data.vertices]); SHIFT = float(a[a.index('--shift') + 1]) if '--shift' in a else 0.010
P0 = np.array(mc + fwd * 0.015 - lat * SHIFT)
Q = V - P0; near = (np.abs(Q @ np.array(fwd)) < 0.008) & (np.abs(Q @ np.array(lat)) < 0.02)
skin = float((Q[near] @ np.array(nrm)).max())
C = Vector(P0) + nrm * (skin + HANDLE_R + 0.0015)
ROT = float(a[a.index('--rot') + 1]) if '--rot' in a else 0.0     # handle runs diagonally across the palm (deg about the palm normal)
X = Matrix.Rotation(math.radians(ROT), 3, nrm) @ lat; Z = (-fwd); Z = (Z - Z.dot(X) * X).normalized(); Y = Z.cross(X)
case.matrix_world = Matrix.Translation(C) @ Matrix((X, Y, Z)).transposed().to_4x4() @ Matrix.Translation((0, 0, -HANDLE_Z))
bpy.context.view_layer.update()
bvh = grab.prop_bvh(handle)
flip = (lambda e: (e[0], -e[1], -e[2])) if SIDE == 'Right' else (lambda e: e)
F4 = ('Index', 'Middle', 'Ring', 'Pinky')
start = {f: [flip((-5, 0, 0))] * 3 for f in F4}; start['Thumb'] = [flip((-5, 0, 10)), flip((0, 0, 0)), flip((0, 0, 0))]
mx = {f: [flip((95, 0, 0)), flip((110, 0, 0)), flip((90, 0, 0))] for f in F4}
pose, rep = grab.close_on(arm, arms, SIDE, bvh, start, mx, fingers=F4)
# thumb: closes from open towards the fist thumb (over the index finger) until it meets the handle
tp, trep = grab.close_on(arm, arms, SIDE, bvh, {'Thumb': [flip((-5, 0, 10)), flip((0, 0, 0)), flip((0, 0, 0))]},
                         {'Thumb': [flip((10, 0, -25)), flip((30, 0, 0)), flip((55, 0, 0))]}, fingers=('Thumb',))
pose.update(tp); rep.update(trep); bpy.context.view_layer.update()
contact = grab.contact_report(arms, bvh, SIDE)
hand = arm.pose.bones[f'mixamorig:{SIDE}Hand']; Hm = arm.matrix_world @ hand.matrix
grip = dict(side=SIDE, prop='ep_briefcase', handle_z=HANDLE_Z, handle_r=HANDLE_R,
            case_in_hand=[list(r) for r in (Hm.inverted() @ case.matrix_world)], fingers=pose, solver=rep, contact=contact,
            note='case_in_hand = briefcase root in the hand bone frame with the handle bar across the palm; the case may turn about the bar axis (its local X)')
json.dump(grip, open(OUT, 'w'), indent=1)
print('SOLVER', json.dumps(rep)); print('CONTACT', json.dumps(contact))
if '--render' in a:
    d = a[a.index('--render') + 1]; os.makedirs(d, exist_ok=True); sc = bpy.context.scene
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.parent == arm: o.hide_render = o.name != 'Arms'
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.cycles.device = 'CPU'; sc.render.resolution_x = sc.render.resolution_y = 420
    w = sc.world or bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3; sc.collection.objects.link(sun); sun.rotation_euler = (0.6, 0.2, 0.8)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
    tgt = C + (-fwd) * 0.0
    for name, dv in (('palmar', nrm), ('dorsal', -nrm), ('radial', lat), ('ulnar', -lat)):
        loc = tgt + dv * 0.45 + Vector((0, 0, 0.0001)); cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = f'{d}/briefcase_grip_{name}.png'; bpy.ops.render.render(write_still=True)

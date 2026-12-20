"""Hide the arm skin that sits fully under Joe's T-shirt sleeves, so it cannot poke through the shirt at the armpit
when an arm is raised (owner request 2026-12-20, O26).

    python3 -I fix_underarm_mask.py RIG_IN.blend RIG_OUT.blend [--margin 0.015]

The skin mesh `Arms` gets a vertex group `HIDE_UNDER_SHIRT` (skin vertices inside the T-shirt in the rest pose and at
least MARGIN metres from any open edge of the shirt: the sleeve hems, neck and waist) and a Mask modifier
`HideUnderShirt` (inverted, after the Armature modifier) that hides them at render time. Geometry, skin weights,
materials, textures and the skeleton are not changed: deleting the modifier and the group gives back the exact
previous mesh.
"""
import sys
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
RIG, OUT = a[0], a[1]
MARGIN = float(a[a.index('--margin') + 1]) if '--margin' in a else 0.015
DEPTH = 0.08                                   # only skin within 8 cm of the shirt counts as "under" it

bpy.ops.wm.open_mainfile(filepath=RIG)
arm = bpy.data.objects['Joe_Rig']; A = bpy.data.objects['Arms']; T = bpy.data.objects['TShirt']
assert 'HIDE_UNDER_SHIRT' not in A.vertex_groups, 'already applied'
if arm.animation_data: arm.animation_data.action = None
for pb in arm.pose.bones:
    pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()

et = T.evaluated_get(dg); bm = bmesh.new(); bm.from_mesh(et.to_mesh()); bm.transform(T.matrix_world); et.to_mesh_clear()
bvh = BVHTree.FromBMesh(bm)
edge = [v.co.copy() for v in bm.verts if any(e.is_boundary for e in v.link_edges)]
kd = KDTree(len(edge))
for i, c in enumerate(edge): kd.insert(c, i)
kd.balance()

ea = A.evaluated_get(dg); ma = ea.to_mesh()
assert len(ma.vertices) == len(A.data.vertices)
hide = []
for v in ma.vertices:
    p = A.matrix_world @ v.co
    loc, n, _, dist = bvh.find_nearest(p, DEPTH)
    if loc is None or (p - loc).dot(n) > 0: continue          # not under the shirt
    if kd.find(p)[2] < MARGIN: continue                         # too close to a hem/neck/waist opening: keep
    hide.append(v.index)
ea.to_mesh_clear()

g = A.vertex_groups.new(name='HIDE_UNDER_SHIRT'); g.add(hide, 1.0, 'REPLACE')
m = A.modifiers.new('HideUnderShirt', 'MASK'); m.vertex_group = g.name; m.invert_vertex_group = True
print(f'HIDE_UNDER_SHIRT: {len(hide)} of {len(A.data.vertices)} Arms vertices (margin {MARGIN * 100:.1f} cm); modifiers:',
      [x.type for x in A.modifiers])
bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, relative_remap=True)

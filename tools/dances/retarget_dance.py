"""Apply a studio dance (reoddity_dance/1) to any rig that has a bone map (reoddity_bone_map/1).

    python3 -I retarget_dance.py DANCE.json BONE_MAP.json RIG.blend OUT_DIR [--hand-poses HAND_POSES.json]

For every mapped bone: target world rotation = D @ A @ R_rest_target, where D is the dance's rest-relative
rotation and A swings the target's rest bone direction onto the source's (so A-pose and T-pose rigs both land on
the same pose). Pose-bone rotations are solved parents-first; unmapped bones (e.g. missing fingers or an extra
spine bone) keep their rest relation to their parent. Root motion is scaled by the target's hip height.
Fingers: rigs with finger bones get the dance's finger rotations; rigs without them keep their rest hand
(relaxed) - the per-frame hand-pose names in the dance stay available for when they get hands.

Outputs in OUT_DIR: <ID>__<character>.motion.json (reoddity_motion/1, the rig's own pose-bone basis) and
<ID>__<character>.blend (a copy of the character with the action <ID>). The input .blend is opened read-only.
"""
import sys, os, json
import bpy
from mathutils import Matrix, Quaternion, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dance_common as DC

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
DANCE, MAP, RIG, OUT = a[:4]
os.makedirs(OUT, exist_ok=True)
D = DC.load(DANCE); M = DC.load(MAP)
bpy.ops.wm.open_mainfile(filepath=RIG)
sc = bpy.context.scene
for o in bpy.data.objects:                                   # library-style files keep objects outside the scene
    if not o.users_scene: sc.collection.objects.link(o)
arm = bpy.data.objects[M['rig_object']]; P = arm.pose.bones
Fc = DC.facing_matrix(M['facing']) @ arm.matrix_world.to_3x3()   # rig armature space -> canonical
Fi = Fc.inverted()
N = int(D['frames']); col = {c: i for i, c in enumerate(D['bones'])}
bmap = {v: k for k, v in M['map'].items() if k in col}       # rig bone -> canonical (only bones the dance has)
src_dir = D['source']['rest_dir']

hips = P[M['map']['hips']]
rest_hips = hips.bone.head_local.copy(); hip_h = (Fc @ rest_hips).z
scale = hip_h / D['root']['source_hip_height_m']
order = DC.ordered_bones(arm)
Rr = {pb.name: pb.bone.matrix_local.to_3x3() for pb in P}    # rest, armature space
A = {}
for b, c in bmap.items():
    tdir = Fc @ (P[b].bone.tail_local - P[b].bone.head_local)
    A[b] = DC.swing(tdir, src_dir[c]) if c in src_dir else Matrix.Identity(3)

act = bpy.data.actions.new(D['id']); arm.animation_data_create(); arm.animation_data.action = act
if act.slots: arm.animation_data.action_slot = act.slots[0]
for pb in P: pb.rotation_mode = 'QUATERNION'
names = [pb.name for pb in order]
rows, hloc = [], []
prev = {}
for f in range(N):
    Rp = {}; row = {}
    for pb in order:
        b = pb.name; par = pb.parent.name if pb.parent else None
        q = D['rotation'][f][col[bmap[b]]] if b in bmap else None
        if q is not None:
            Dw = Fi @ Quaternion(q).to_matrix() @ Fc              # canonical delta -> armature space
            Rpose = Dw @ (Fi @ A[b] @ Fc) @ Rr[b]
        else:
            Rpose = (Rp[par] @ Rr[par].transposed() @ Rr[b]) if par else Rr[b]
        Rp[b] = Rpose
        basis = (Rr[b].transposed() @ (Rr[par] @ Rp[par].transposed() if par else Matrix.Identity(3)) @ Rpose).to_quaternion()
        if b in prev and basis.dot(prev[b]) < 0: basis.negate()
        prev[b] = basis; row[b] = basis
        pb.rotation_quaternion = basis; pb.keyframe_insert('rotation_quaternion', frame=f + 1)
    off = Fi @ (Vector(D['root']['offset'][f]) * hip_h)
    hips.location = Rr[hips.name].transposed() @ off; hips.keyframe_insert('location', frame=f + 1)
    rows.append([[round(x, 7) for x in row[b]] for b in names]); hloc.append([round(x, 6) for x in hips.location])

sc.render.fps, sc.render.fps_base = D['fps'], 1; sc.frame_start, sc.frame_end = 1, N
for o in bpy.data.objects:                                   # review renders outside the engine: neutral face
    if o.type == 'MESH' and o.data.shape_keys:
        for k in o.data.shape_keys.key_blocks[1:]: k.value = 0.0
tag = M['character'].replace(' ', '_').replace('/', '_')
mot = dict(schema='reoddity_motion/1', id=D['id'], version=f"retargeted from {D['schema']} by retarget_dance.py", fps=D['fps'], frames=N,
           skeleton=M['rig_version'], rotation_mode='QUATERNION (w,x,y,z), pose-bone basis', bones=names, rotation=rows, hips_location=hloc,
           contacts=dict(left_planted=D['foot_plants']['left'], right_planted=D['foot_plants']['right']))
json.dump(mot, open(f'{OUT}/{D["id"]}__{tag}.motion.json', 'w'), separators=(',', ':'))
bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/{D["id"]}__{tag}.blend', copy=True)
print('RETARGETED', D['id'], '->', M['character'], 'bones mapped', len(bmap), 'of', len(P), 'scale', round(scale, 4))

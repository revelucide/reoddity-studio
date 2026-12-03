# Export the stage-1 clips onto a COPY of the MC_01 v3 master (master is only read) as named glTF animations.
import bpy, sys, json, hashlib
sys.path.insert(0, '/home/claude/work/ub'); from ub_lib import OWN
STANCE, WALK, MASTER, CLIPS, OUT_GLB, OUT_BLEND, OUT_META = sys.argv[-7:]
meta = json.load(open(CLIPS)); P = 'mixamorig:'
def sample(fn, act, f0, n):
    bpy.ops.wm.open_mainfile(filepath=fn); a = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; a.animation_data.action = bpy.data.actions[act]
    sc = bpy.context.scene; out = []
    for f in range(f0, f0 + n):
        sc.frame_set(f); out.append({b.name: (b.matrix @ a.data.bones[b.name].matrix_local.inverted()) for b in a.pose.bones})
    return out
D = {}
for c in meta['clips']:
    D[c['name']] = sample(STANCE, 'UB_STANCE_IK', c['start'], c['frames']) if c['base'] == 'STANCE' else sample(WALK, c['name'], 0, c['frames'])
bpy.ops.wm.open_mainfile(filepath=MASTER); sc = bpy.context.scene; sc.render.fps = 30
a = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; a.animation_data_create()
order = sorted(a.pose.bones, key=lambda b: len(b.parent_recursive))
for pb in a.pose.bones: pb.rotation_mode = 'QUATERNION'
for c in meta['clips']:
    act = bpy.data.actions.new(c['name']); act.use_fake_user = True; a.animation_data.action = act
    for f, fr in enumerate(D[c['name']]):
        sc.frame_set(f)
        for pb in order:
            pb.matrix = fr[pb.name] @ a.data.bones[pb.name].matrix_local; pb.scale = (1, 1, 1); bpy.context.view_layer.update()
        for pb in a.pose.bones:
            pb.keyframe_insert('rotation_quaternion', frame=f); pb.keyframe_insert('location', frame=f)
    a.animation_data.action = None
    tr = a.animation_data.nla_tracks.new(); tr.name = c['name']; st = tr.strips.new(c['name'], 0, act); st.name = c['name']
for pb in a.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
for o in bpy.data.objects: o.select_set(o.type in ('MESH', 'ARMATURE'))
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='NLA_TRACKS',
                          export_image_format='WEBP', export_image_quality=90, export_force_sampling=True, export_yup=True)
# metadata for the runtime: which layer each clip is, which bones it owns (mask), how to blend it
LAYER = lambda n: ('IDLE' if n.startswith('IDLE') else 'SHIFT' if n.startswith(('SHIFT', 'RETURN_NEUTRAL')) else 'LOOK' if n.startswith(('LOOK', 'HEAD', 'TORSO'))
                   else 'COMBO')
mask = {'IDLE': sorted(OWN['POSTURE'] | OWN['BREATH']), 'SHIFT': sorted(OWN['SHIFT'] | {'Hips', 'LeftUpLeg', 'LeftLeg', 'LeftFoot', 'LeftToeBase', 'RightUpLeg', 'RightLeg', 'RightFoot', 'RightToeBase'}),
        'LOOK': sorted(OWN['LOOK']), 'COMBO': ['ALL']}
out = {'fps': 30, 'skeleton': 'MC_01 v3 (mixamorig: names)', 'clips': []}
for c in meta['clips']:
    L = LAYER(c['name'])
    out['clips'].append(dict(name=c['name'], frames=c['frames'], seconds=round(c['frames'] / 30, 2), layer=L,
                             mask_bones=[P + b for b in mask[L]] if mask[L] != ['ALL'] else 'ALL',
                             blend=('base pose clip (play as the base layer)' if L in ('IDLE', 'COMBO') else
                                    'isolated layer on a static neutral stance: play masked to mask_bones, or additive with frame 0 as reference'),
                             base=c['base']))
json.dump(out, open(OUT_META, 'w'), indent=1); print('UB EXPORT DONE', len(out['clips']), 'clips')

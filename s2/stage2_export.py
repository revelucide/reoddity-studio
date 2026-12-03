# Export Stage 2 clips onto a COPY of the MC_01 v3 master (master is only read). Same procedure as the approved ub_export.py.
# usage: stage2_export.py STANCE_IK.blend WALK.blend MASTER.blend CLIPS.json OUT.glb OUT.blend OUT_META.json
import bpy, sys, json
D = '/home/claude/work/s2'; sys.path.insert(0, D); sys.path.insert(0, '/home/claude/work/stage1_approved')
import s2_lib as S
from ub_lib import OWN
STANCE, WALK, MASTER, CLIPS, OUT_GLB, OUT_BLEND, OUT_META = sys.argv[-7:]
meta = json.load(open(CLIPS)); P = 'mixamorig:'; PR = json.load(open(f'{D}/stage2_presets.json'))
clips = [c for c in meta['clips'] if not c['name'].startswith('_REF_')]
def sample(fn, act, f0, n):
    bpy.ops.wm.open_mainfile(filepath=fn); a = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; a.animation_data.action = bpy.data.actions[act]
    sc = bpy.context.scene; out = []
    for f in range(f0, f0 + n):
        sc.frame_set(f); out.append({b.name: (b.matrix @ a.data.bones[b.name].matrix_local.inverted()) for b in a.pose.bones})
    return out
DATA = {}
for c in clips:
    DATA[c['name']] = sample(STANCE, 'UB2_STANCE_IK', c['start'], c['frames']) if c['base'] == 'STANCE' else sample(WALK, c['name'], 0, c['frames'])
bpy.ops.wm.open_mainfile(filepath=MASTER); sc = bpy.context.scene; sc.render.fps = 30
a = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; a.animation_data_create()
order = sorted(a.pose.bones, key=lambda b: len(b.parent_recursive))
for pb in a.pose.bones: pb.rotation_mode = 'QUATERNION'
for c in clips:
    act = bpy.data.actions.new(c['name']); act.use_fake_user = True; a.animation_data.action = act
    for f, fr in enumerate(DATA[c['name']]):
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
# runtime metadata: bones each clip writes (mask), layer, how to blend, walk compatibility
LEGS = ['Hips', 'LeftUpLeg', 'LeftLeg', 'LeftFoot', 'LeftToeBase', 'RightUpLeg', 'RightLeg', 'RightFoot', 'RightToeBase']
def mask_of(p):
    m = set()
    for k in p['keys']:
        if isinstance(k[0], str): continue
        for c in k[2]:
            if c == '@neutral': continue
            for x in S._expand_ch(c):
                m.add(x.split('|')[0] if '|' in x else {'L': 'Left', 'R': 'Right'}[x[0]] + x.split('.')[1])
    for e in p.get('s1', []):
        if e[0] == 'LOOK': m |= OWN['LOOK']
        else: m |= OWN['SHIFT'] | set(LEGS)
    if any(k.startswith(('Spine', 'B.Shoulder', 'L.Shoulder', 'R.Shoulder')) for kk in p['keys'] if not isinstance(kk[0], str) for k in kk[2]):
        m |= {'LeftArm', 'RightArm'}                                         # gravity-hang compensation touches both upper arms
    return sorted(m)
out = {'fps': 30, 'skeleton': 'MC_01 v3 (mixamorig: names, unchanged)', 'stage': 2, 'clips': []}
for c in clips:
    n = c['name']; rec = dict(name=n, frames=c['frames'], seconds=round(c['frames'] / 30, 2), base=c['base'], family=c.get('family'))
    if n in PR['presets']:
        p = S.resolve(PR, n); rec.update(layer='GESTURE (isolated, neutral stance underneath, no breathing)', intent=p['intent'],
                                             mask_bones=[P + b for b in mask_of(p)],
                                             walk_compatible=not any(e[0] != 'LOOK' for e in p.get('s1', [])),
                                             blend='play masked to mask_bones over an idle or stance; arms are absolute (carry-pose based), body is additive with frame 0 as reference')
    else:
        rec.update(layer='COMBINATION / TEST (full-body base clip)', mask_bones='ALL', blend='play as the base layer')
    out['clips'].append(rec)
json.dump(out, open(OUT_META, 'w'), indent=1); print('S2 EXPORT DONE', len(out['clips']), 'clips')

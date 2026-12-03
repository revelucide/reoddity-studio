# Independent GLB playback check: import the exported GLB into an EMPTY scene and compare joint world positions with the source.
# usage: glb_roundtrip.py OUT.glb STANCE_IK.blend WALK.blend CLIPS.json OUT.json
import bpy, sys, json, numpy as np
GLB, ST, WK, CJ, OUT = sys.argv[-5:]
clips = [c for c in json.load(open(CJ))['clips'] if not c['name'].startswith('_REF_')]
def joints(arm, sc, f):
    sc.frame_set(f); return np.array([list(arm.matrix_world @ pb.head) for pb in sorted(arm.pose.bones, key=lambda b: b.name)])
src = {}
for fn in (ST, WK):
    bpy.ops.wm.open_mainfile(filepath=fn); sc = bpy.context.scene; a = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
    for c in clips:
        if (c['base'] == 'STANCE') != (fn == ST): continue
        a.animation_data.action = bpy.data.actions['UB2_STANCE_IK' if c['base'] == 'STANCE' else c['name']]
        f0 = c['start'] if c['base'] == 'STANCE' else 0
        src[c['name']] = [joints(a, sc, f0 + i) for i in (0, c['frames'] // 2, c['frames'] - 1)]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 30; bpy.ops.import_scene.gltf(filepath=GLB)
a = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; acts = {x.name.split('_Joe_Rig')[0].split('|')[0]: x for x in bpy.data.actions}
res = {'clips_in_glb': len(bpy.data.actions), 'per_clip_max_err_mm': {}, 'missing': []}
if a.animation_data is None: a.animation_data_create()
for t in a.animation_data.nla_tracks: t.mute = True          # play one clip at a time (the importer leaves every clip on an NLA track)
OFF = None
for c in clips:
    act = acts.get(c['name']) or next((x for k, x in acts.items() if k.startswith(c['name'])), None)
    if act is None: res['missing'].append(c['name']); continue
    a.animation_data.action = act
    if hasattr(a.animation_data, 'action_slot') and act.slots: a.animation_data.action_slot = act.slots[0]
    if OFF is None:   # importer frame offset (determined once on the first clip)
        OFF = min((0, 1), key=lambda o: max(float(np.abs(joints(a, sc, f + o) - s).max()) for f, s in zip((0, c['frames'] // 2, c['frames'] - 1), src[c['name']])))
        res['import_frame_offset'] = OFF
    e = max(float(np.abs(joints(a, sc, f + OFF) - s).max()) for f, s in zip((0, c['frames'] // 2, c['frames'] - 1), src[c['name']]))
    res['per_clip_max_err_mm'][c['name']] = round(e * 1000, 3)
res['max_err_mm'] = max(res['per_clip_max_err_mm'].values()); json.dump(res, open(OUT, 'w'), indent=1)
print('ROUNDTRIP', res['clips_in_glb'], 'actions; missing', res['missing'], '; max joint error mm', res['max_err_mm'])

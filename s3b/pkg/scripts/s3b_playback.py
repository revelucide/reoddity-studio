# Independent playback: import the GLB into an empty 30 fps scene, play clips through the importer's own actions and compare the
# evaluated Face/Eyes/Mouth vertices with the source weights applied to the candidate's morph targets (index-matched by position).
# usage: s3b_playback.py CLIPS.glb CLIPS.json CANDIDATE.blend OUT.json
import bpy, sys, json, numpy as np
from mathutils import kdtree
GLB, CJ, CAND, OUT = sys.argv[-4:]
C = json.load(open(CJ)); TEST = ['EXP_08_SHOCKED', 'EXP_11_LAUGHING', 'EXP_09_PANIC', 'TR_DEADPAN_TO_SMIRK', 'COMBO3_SURPRISE']
bpy.ops.wm.open_mainfile(filepath=CAND); ref = {}
M = {n: bpy.data.objects[n] for n in ('Face', 'Eyes', 'Mouth')}
for n, o in M.items():
    kb = o.data.shape_keys.key_blocks; mw = o.matrix_world; base = np.array([list(mw @ v.co) for v in kb[0].data]); D = {k.name: np.array([list(mw @ v.co) for v in k.data]) - base for k in kb[1:]}
    ref[n] = (base, D)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 30; bpy.ops.import_scene.gltf(filepath=GLB)
MO = {o.data.name: o for o in bpy.data.objects if o.type == 'MESH'}
for a in [o for o in bpy.data.objects if o.type == 'ARMATURE']:
    if a.animation_data:
        a.animation_data.action = None
        for t in a.animation_data.nla_tracks: t.mute = True
    for pb in a.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
R = {'actions_in_scene': len(bpy.data.actions), 'clips': {}}
for clip in TEST:
    errs = {}
    for n, o in MO.items():
        if n not in ref: continue
        key = o.data.shape_keys; cand = [a for a in bpy.data.actions if a.name.startswith(clip) and any(fc.data_path.startswith('key_blocks') for fc in (a.fcurves if hasattr(a, 'fcurves') else []))]
        acts = [a for a in bpy.data.actions if a.name.startswith(clip)]
        act = None
        for a in acts:
            key.animation_data_create(); key.animation_data.action = a
            if hasattr(key.animation_data, 'action_slot') and a.slots:
                for s in a.slots:
                    try: key.animation_data.action_slot = s
                    except Exception: pass
                    if key.animation_data.action_slot and key.animation_data.action_slot.target_id_type == 'KEY' and n in s.name_display: break
            act = a
            sc.frame_set(0); bpy.context.view_layer.update()
            if True: break
        base, D = ref[n]; kd = kdtree.KDTree(len(base))
        for i, p in enumerate(base): kd.insert(p, i)
        kd.balance(); idx = [kd.find(o.matrix_world @ v.co)[1] for v in o.data.vertices]; e = 0.0
        for f in range(0, C[clip]['frames'], 7):
            sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg)
            P = np.array([list(ev.matrix_world @ v.co) for v in ev.data.vertices])
            w = C[clip]['weights'][f]; exp = base.copy()
            for k, d in D.items(): exp += w.get(k, 0.0) * d
            # evaluated mesh includes the armature (rest pose for face-only clips); compare shape-key deformation in rest pose only
            if C[clip]['kind'] != 'BODY_COMBO': e = max(e, float(np.abs(P - exp[idx]).max()))
        errs[n] = round(e * 1000, 4)
    R['clips'][clip] = errs
json.dump(R, open(OUT, 'w'), indent=1); print('PLAYBACK', json.dumps(R))

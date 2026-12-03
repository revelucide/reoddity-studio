# Bake Stage 3B facial clips into the s3b candidate (a COPY; master untouched) and export GLB.
# usage: s3b_bake.py CANDIDATE.blend CLIPS.json STAGE1.blend STAGE2.blend OUT.blend OUT.glb
# Each clip = one shape-key action per face mesh (Face/Eyes/Mouth) on an NLA track named after the clip. Body combos add a COPY of the
# approved Stage 1/2 body action (appended read-only, renamed to the combo) on the armature with the same track name.
import bpy, sys, json
CAND, CJ, S1, S2, OUT_BLEND, OUT_GLB = sys.argv[-6:]
C = json.load(open(CJ))
bpy.ops.wm.open_mainfile(filepath=CAND); sc = bpy.context.scene; sc.render.fps = 30
MESH = {n: bpy.data.objects[n] for n in ('Face', 'Eyes', 'Mouth')}; arm = bpy.data.objects['Joe_Rig']; arm.animation_data_create()
need = {}
for n, c in C.items():
    if c['kind'] == 'BODY_COMBO': need.setdefault(c['body'][0], []).append((c['body'][1], n))
for src, rows in need.items():
    with bpy.data.libraries.load({'stage1': S1, 'stage2': S2}[src], link=False) as (a, b): b.actions = sorted({r[0] for r in rows})
for src, rows in need.items():
    for act_name, combo in rows:
        src_act = [a for a in bpy.data.actions if a.name == act_name and not a.library][0]
        cp = src_act.copy(); cp.name = combo; cp.use_fake_user = True
for o in MESH.values():
    k = o.data.shape_keys; k.animation_data_create()
start = 0
for n, c in C.items():
    for mn, o in MESH.items():
        key = o.data.shape_keys; act = bpy.data.actions.new(n); act.use_fake_user = True; key.animation_data.action = act
        names = [kb.name for kb in key.key_blocks[1:]]
        for f, w in enumerate(c['weights']):
            for kn in names:
                kb = key.key_blocks[kn]; kb.value = float(w.get(kn, 0.0)); kb.keyframe_insert('value', frame=f)
        key.animation_data.action = None
        tr = key.animation_data.nla_tracks.new(); tr.name = n; st = tr.strips.new(n, 0, act); st.name = n; tr.mute = True
    if c['kind'] == 'BODY_COMBO':
        tr = arm.animation_data.nla_tracks.new(); tr.name = n; st = tr.strips.new(n, 0, bpy.data.actions[n]); st.name = n; tr.mute = True
for o in MESH.values():
    for kb in o.data.shape_keys.key_blocks[1:]: kb.value = 0.0
for a in list(bpy.data.actions):                         # drop the appended originals (only the renamed copies are used)
    if a.users == 0 and not a.use_fake_user: bpy.data.actions.remove(a)
for a in list(bpy.data.actions):
    if a.name in {r[0] for rows in need.values() for r in rows}: bpy.data.actions.remove(a)
sc.frame_start, sc.frame_end = 0, max(c['frames'] for c in C.values()) - 1
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
for t in [t for o in MESH.values() for t in o.data.shape_keys.animation_data.nla_tracks] + list(arm.animation_data.nla_tracks): t.mute = False
for o in bpy.data.objects: o.select_set(o.type in ('MESH', 'ARMATURE'))
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='NLA_TRACKS',
                          export_morph=True, export_morph_animation=True, export_force_sampling=True, export_image_format='WEBP',
                          export_image_quality=90, export_yup=True)
print('BAKED', len(C), 'clips ->', OUT_BLEND, OUT_GLB)

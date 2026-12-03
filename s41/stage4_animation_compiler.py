# MC_01 Stage 4.1 — Modules D + F (v4.1: continuity validation, head-facing states, camera readability resolve step)
# MC_01 Stage 4 — Modules D + F: layered blending and plan -> Blender timeline compiler.
# usage:
#   python3 stage4_animation_compiler.py validate PLAN.json                      (no Blender needed; exit 1 on rejection)
#   python3 -I stage4_animation_compiler.py resolve PLAN.json OUTDIR OUT_PLAN.json   (camera readability pass on real character states)
#   python3 -I stage4_animation_compiler.py compile PLAN.json OUTDIR             (Blender as a module)
# Protected inputs are only READ: v3/final/v3_ik.blend (approved Loco_IK) and the Stage 3B face candidate. The output blend is a
# NEW file (candidate copied first, then opened) — the approved files are never saved over. Body frames are cached by plan hash.
import sys, os, json, math, hashlib, shutil, pickle
W = '/home/claude/work'; S4 = f'{W}/s41'; sys.path[:0] = [S4, f'{W}/s2', f'{W}/stage1_approved', f'{W}/s3b']
import s2_lib as S, s3b_lib as F, stage4_camera_system as CAM
P2 = json.load(open(f'{W}/s2/stage2_presets.json')); X3 = json.load(open(f'{W}/s3b/stage3b_expressions.json'))
LOCO_BLEND = f'{W}/v3/final/v3_ik.blend'; CAND = f'{W}/s3b/cand/MC01_v3_FACE_CANDIDATE_s3b.blend'
SEEDS = json.load(open(f'{S4}/stage4_seeds.json'))['seeds'] if os.path.exists(f'{S4}/stage4_seeds.json') else {'body': 40417, 'face': 40418}
FORBIDDEN = ('viseme', 'phoneme', 'lipsync', 'lip_sync', 'talk_mouth', 'speech_jaw')

class PlanRejected(ValueError): pass
def validate(plan):
    import jsonschema
    jsonschema.validate(plan, json.load(open(f'{S4}/stage4_performance_schema.json')))
    errs = []; fps = plan['fps']; NF = plan['frames']
    txt = json.dumps({k: plan[k] for k in ('body', 'face', 'camera', 'locomotion', 'layers')}).lower()
    for w in FORBIDDEN:
        if w in txt and not ('reserved' in txt and w == 'lipsync'): errs.append(f'lip-sync request ({w}) is out of scope')
    tl = plan['locomotion']['timeline']; prev = 0; lastf = None
    for seg in tl:                                                    # contiguous, approved ranges only
        a, b = seg['out']
        if a != prev: errs.append(f'locomotion gap/overlap at out frame {a}')
        if seg['mode'] == 'play' and seg['loco'][1] - seg['loco'][0] != b - a: errs.append(f'{seg["clip"]}: retiming not supported (approved take plays 1:1)')
        if seg['mode'] == 'hold' and seg['loco'][0] not in (438, 522, 0): errs.append(f'hold on non-standing loco frame {seg["loco"][0]}')
        if lastf is not None and seg['loco'][0] != lastf and not seg.get('location_cut'):
            errs.append(f'hidden position jump: loco frame {lastf} -> {seg["loco"][0]} at out frame {a} (declare location_cut with an establishing shot)')
        lastf = seg['loco'][1] if seg['mode'] == 'play' else seg['loco'][0]
        prev = b
    if prev != NF: errs.append(f'locomotion covers {prev} of {NF} frames')
    for p in plan['body']['placements']:
        if p['preset'] not in P2['presets']: errs.append(f'unknown Stage 2 preset {p["preset"]}')
        elif p['t'] + P2['presets'][p['preset']]['length'] > plan['duration'] + 1e-6: errs.append(f'{p["preset"]} runs past the end')
    try: S.build_clip(P2, SEEDS['body'], plan['duration'], [(p['preset'], p['t']) for p in plan['body']['placements']], plan['body']['s1'], base=plan['body']['base'])
    except (S.RejectedCombination, ValueError, KeyError) as e: errs.append(f'body combination rejected: {e}')
    for s in plan['face']['segments']:
        if s['expr'] not in X3['expressions']: errs.append(f'unknown expression {s["expr"]}')
    sh = plan['camera']['shots']
    if abs(sh[0]['start']) > 1e-6 or abs(sh[-1]['end'] - plan['duration']) > 1e-6: errs.append('shots do not cover the timeline')
    for a, b in zip(sh, sh[1:]):
        if abs(a['end'] - b['start']) > 1e-6: errs.append(f'shot gap {a["id"]}->{b["id"]}')
    if errs: raise PlanRejected('; '.join(errs))
    return True

def loco_map(plan):
    m = [None] * plan['frames']
    for seg in plan['locomotion']['timeline']:
        for f in range(*seg['out']): m[f] = seg['loco'][0] + (f - seg['out'][0] if seg['mode'] == 'play' else 0)
    return m
def gaze_story(ev, t):                                                # sequential eye targets with smooth ramps (Stage 4 story-gaze layer)
    y = p = 0.0
    for e in ev:
        if t < e['t']: break
        u = F.mj((t - e['t']) / e['dur']); y += (e['yaw'] - y) * u; p += (e['pitch'] - p) * u
    return y, p
def face_frames(plan):
    spec = dict(length=plan['duration'], segments=[{k: s[k] for k in ('expr', 't', 'hold', 'release', 'onset_s', 'release_s') if k in s} for s in plan['face']['segments']])
    perf = F.Performance(X3, spec, SEEDS['face']); out, info = [], []
    forced = [sg.t0 + sg.on + x for sg in perf.segs for x in sg.p.get('blinks_at', [])]       # an expression's own (approved) blink wins:
    perf.blinks = [b for b in perf.blinks if b in forced or all(abs(b - x) > 0.45 for x in forced)]   # drop seeded blinks that would fuse with it
    G = F.GAZE_RANGE
    for f in range(plan['frames']):
        w, inf = perf.frame(f); y0, p0 = inf['gaze']; ys, ps = gaze_story(plan['face']['gaze_events'], f / plan['fps'])
        y = max(-G['yaw'], min(G['yaw'], y0 + ys)); p = max(-G['down'], min(G['up'], p0 + ps))
        w['EYES_LOOK_LEFT'] = max(0.0, y) / 16.0; w['EYES_LOOK_RIGHT'] = max(0.0, -y) / 16.0
        w['EYES_LOOK_UP'] = max(0.0, p) / 10.0; w['EYES_LOOK_DOWN'] = max(0.0, -p) / 12.0
        assert w['JAW_OPEN'] <= (0.5 if inf['emphatic'] else 0.4) + 1e-9
        out.append(w); info.append(dict(inf, gaze=(round(y, 3), round(p, 3))))
    return out, info, perf.blinks

def body_frames(plan, cache):
    """Approved Stage 2 walk-layer procedure (stage2_generator.py, walking section) driven by a per-frame Loco_IK frame map."""
    key = hashlib.sha256(json.dumps([plan['locomotion'], plan['body'], plan['frames'], SEEDS['body'], 'states-v2'], sort_keys=True).encode()).hexdigest()
    if os.path.exists(cache):
        c = pickle.load(open(cache, 'rb'))
        if c['key'] == key: print('body: cache hit'); return c
    import bpy, s2_rig
    from mathutils import Vector
    from ub_lib import P as PFX, FPS, apply_rotations
    clip = S.build_clip(P2, SEEDS['body'], plan['duration'], [(p['preset'], p['t']) for p in plan['body']['placements']], plan['body']['s1'], base='WALK')
    bpy.ops.wm.open_mainfile(filepath=LOCO_BLEND); sc = bpy.context.scene
    arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; PB = arm.pose.bones
    for pb in PB: pb.rotation_mode = 'QUATERNION'
    loco = bpy.data.actions['Loco_IK']; arm.animation_data.action = None; RIG = s2_rig.Rig(arm)
    pf = S.Performer(clip, base='WALK'); LM = loco_map(plan); mats, states = [], []
    for f in range(plan['frames']):
        arm.animation_data.action = loco; sc.frame_set(LM[f]); bpy.context.view_layer.update()
        hb = PB[PFX + 'Hips']; R = arm.matrix_world.to_3x3() @ hb.matrix.to_3x3() @ arm.data.bones[PFX + 'Hips'].matrix_local.to_3x3().inverted()
        fv = R @ Vector((0, -1, 0)); heading = math.atan2(fv.x, -fv.y)
        fr = pf.frame(f)
        for k in fr['rot']: assert 'Leg' not in k[0] and 'Foot' not in k[0] and k[0] != 'Hips'
        loco_q = {s + bb: PB[PFX + s + bb].rotation_quaternion.copy() for s in ('Left', 'Right') for bb in ('Arm', 'ForeArm', 'Hand')}
        w = S.side_weight(clip['env'], f / FPS)
        arm.animation_data.action = None
        S.apply_arms(arm, RIG.carry_q, RIG.axes, fr['arms'], weight={s: w.get(s, 0.0) for s in ('Left', 'Right')}, loco_q=loco_q)
        bpy.context.view_layer.update(); apply_rotations(arm, fr['rot'], heading); bpy.context.view_layer.update()
        mats.append({b.name: [list(r) for r in (b.matrix @ arm.data.bones[b.name].matrix_local.inverted())] for b in PB})
        MW = arm.matrix_world; hd = MW @ PB[PFX + 'Head'].head; hp = MW @ hb.head
        fl = {s: tuple(MW @ PB[PFX + s + 'Foot'].head) for s in ('Left', 'Right')}
        RH = MW.to_3x3() @ PB[PFX + 'Head'].matrix.to_3x3() @ arm.data.bones[PFX + 'Head'].matrix_local.to_3x3().inverted(); hv = RH @ Vector((0, -1, 0))
        states.append(dict(hips=tuple(hp), head=tuple(hd), heading=heading, feet=fl, loco_frame=LM[f], hands=[tuple(MW @ PB[PFX + sd + 'Hand'].tail) for sd in ('Left', 'Right')], head_fwd=(hv.x / max(1e-6, math.hypot(hv.x, hv.y)), hv.y / max(1e-6, math.hypot(hv.x, hv.y)))))
    c = dict(key=key, mats=mats, states=states); pickle.dump(c, open(cache, 'wb')); print('body: built', len(mats), 'frames'); return c

def place_props(plan, body):
    """props are anchored to the first standing hold after the approach (the settled pose)."""
    hold = next(s for s in plan['locomotion']['timeline'] if s['mode'] == 'hold' and s['loco'][0] != 0)['out'][0]; st = body['states'][hold]
    for p in plan['props']:
        a = st['heading'] + math.radians(p['azimuth_deg']); dx, dy = CAM.rot(CAM.fwd(st['heading']), math.radians(p['azimuth_deg']))
        p['_world'] = (st['hips'][0] + dx * p['distance'], st['hips'][1] + dy * p['distance'], p['height']); p['_yaw'] = a
    return st
def resolve_plan(plan, OUT):
    """Module E readability pass on the real character states (camera framing only); writes a new, versioned plan."""
    validate(plan); os.makedirs(OUT, exist_ok=True); body = body_frames(plan, f'{OUT}/cache_body.pkl'); P = json.loads(json.dumps(plan)); place_props(P, body)
    RU = json.load(open(f'{S4}/stage4_planner_rules.json'))
    gw = [(p['t'], p['t'] + P2['presets'][p['preset']]['length']) for p in plan['body']['placements']]
    shots, rep = CAM.resolve(plan['camera']['shots'], body['states'], P['props'], plan['fps'], plan['face']['segments'], RU['readability'], RU['min_shot_s'], gw)
    out = json.loads(json.dumps(plan)); out['camera']['shots'] = shots; out['camera']['resolved'] = True; out['camera']['readability'] = rep
    validate(out); return out
def compile_plan(plan, OUT):
    import bpy
    from mathutils import Matrix, Vector
    validate(plan); os.makedirs(OUT, exist_ok=True)
    body = body_frames(plan, f'{OUT}/cache_body.pkl'); faces, finfo, blinks = face_frames(plan); NF = plan['frames']; fps = plan['fps']
    st = place_props(plan, body)
    cams = CAM.solve(plan['camera']['shots'], body['states'], plan['props'], fps)
    blend = f'{OUT}/MC01_STAGE4_Performance.blend'
    shutil.copyfile(CAND, blend)                                      # work on a COPY; the candidate file is never written
    bpy.ops.wm.open_mainfile(filepath=blend); sc = bpy.context.scene; sc.render.fps = fps; sc.frame_start, sc.frame_end = 0, NF - 1
    arm = bpy.data.objects['Joe_Rig']; arm.animation_data_create(); order = sorted(arm.pose.bones, key=lambda b: len(b.parent_recursive))
    for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
    act = bpy.data.actions.new('STAGE4_BODY'); act.use_fake_user = True; arm.animation_data.action = act
    for f in range(NF):
        fr = body['mats'][f]
        for pb in order:
            pb.matrix = Matrix(fr[pb.name]) @ arm.data.bones[pb.name].matrix_local; pb.scale = (1, 1, 1); bpy.context.view_layer.update()
        for pb in arm.pose.bones: pb.keyframe_insert('rotation_quaternion', frame=f); pb.keyframe_insert('location', frame=f)
    for mn in ('Face', 'Eyes', 'Mouth'):
        key = bpy.data.objects[mn].data.shape_keys; key.animation_data_create(); fa = bpy.data.actions.new('STAGE4_FACE_' + mn); fa.use_fake_user = True
        key.animation_data.action = fa; names = [kb.name for kb in key.key_blocks[1:]]
        for f, w in enumerate(faces):
            for kn in names: kb = key.key_blocks[kn]; kb.value = float(w.get(kn, 0.0)); kb.keyframe_insert('value', frame=f)
    # environment: neutral staging (ground, one wall panel, the sign) — props are not character assets
    def mat(name, rgb):
        m = bpy.data.materials.new(name); m.diffuse_color = (*rgb, 1); return m
    bpy.ops.mesh.primitive_plane_add(size=60, location=(st['hips'][0], st['hips'][1], 0)); g = bpy.context.object; g.name = 'S4_Ground'; g.data.materials.append(mat('S4_floor', (0.36, 0.37, 0.40)))
    for p in plan['props']:
        x, y, z = p['_world']; face_yaw = math.atan2(st['hips'][1] - y, st['hips'][0] - x)          # board normal points at the character
        rz = face_yaw - math.pi / 2
        bpy.ops.mesh.primitive_plane_add(size=1, location=(x, y, 1.6)); wl = bpy.context.object; wl.name = 'S4_WallPanel'
        wl.scale = (3.2, 3.2, 1); wl.rotation_euler = (math.pi / 2, 0, rz); wl.location = (x - 0.06 * math.cos(face_yaw), y - 0.06 * math.sin(face_yaw), 1.6)
        wl.data.materials.append(mat('S4_wall', (0.62, 0.66, 0.70)))
        bpy.ops.mesh.primitive_plane_add(size=1, location=(x, y, z)); bd = bpy.context.object; bd.name = 'S4_SignBoard'
        bd.scale = (p['width'], p['width'] * 0.62, 1); bd.rotation_euler = (math.pi / 2, 0, rz); bd.data.materials.append(mat('S4_board', (0.97, 0.86, 0.18)))
        for i, line in enumerate(p['text']):
            bpy.ops.object.text_add(location=(x + 0.02 * math.cos(face_yaw), y + 0.02 * math.sin(face_yaw), z + 0.16 - i * 0.33)); t = bpy.context.object
            t.name = f'S4_SignText{i}'; t.data.body = line; t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'; t.data.size = 0.25 if i == 0 else 0.19
            t.rotation_euler = (math.pi / 2, 0, rz + math.pi); t.data.materials.append(mat(f'S4_ink{i}', (0.55, 0.04, 0.04) if i == 0 else (0.08, 0.08, 0.08)))
    # camera: keyed every frame, CONSTANT interpolation -> exact hard cuts
    cd = bpy.data.cameras.new('S4_Cam'); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = CAM.SENSOR_H; cd.clip_start = 0.05
    co = bpy.data.objects.new('S4_Cam', cd); sc.collection.objects.link(co); sc.camera = co
    for f, c in enumerate(cams):
        co.location = c['loc']; co.rotation_euler = (Vector(c['target']) - Vector(c['loc'])).to_track_quat('-Z', 'Y').to_euler(); cd.lens = c['lens']
        co.keyframe_insert('location', frame=f); co.keyframe_insert('rotation_euler', frame=f); cd.keyframe_insert('lens', frame=f)
    for idb in (co, cd):
        ad = idb.animation_data
        for fc in getattr(ad.action, 'fcurves', []) if ad and ad.action else []:
            for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
    # render settings (Workbench textured; matches the approved review renders)
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x, sc.render.resolution_y = 540, 960; sc.render.resolution_percentage = 100
    sc.display.render_aa = '8'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_cavity = False; sh.show_specular_highlight = False
    sh.background_type = 'VIEWPORT'; sh.background_color = (0.80, 0.82, 0.85); sh.show_shadows = True; sh.shadow_intensity = 0.35
    sc['stage4_plan_sha256'] = hashlib.sha256(json.dumps(plan, sort_keys=True, default=str).encode() + open(__file__, 'rb').read() + open(CAM.__file__, 'rb').read()).hexdigest()   # plan + engine code
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    json.dump(dict(cams=[{k: c[k] for k in ('shot', 'preset', 'span', 'face_px', 'facing_deg', 'lens', 'loc', 'target')} for c in cams], states=body['states'], face=finfo, blinks=blinks,
                   props=[{k: v for k, v in p.items()} for p in plan['props']]), open(f'{OUT}/stage4_compiled_tracks.json', 'w'), default=list)
    print('COMPILED', blend, NF, 'frames')
    return blend

if __name__ == '__main__':
    mode, PLAN = sys.argv[1], json.load(open(sys.argv[2]))
    if mode == 'validate':
        try: validate(PLAN); print('PLAN VALID')
        except Exception as e: print('PLAN REJECTED:', e); sys.exit(1)
    elif mode == 'resolve':
        out = resolve_plan(PLAN, sys.argv[3]); json.dump(out, open(sys.argv[4], 'w'), indent=1, sort_keys=True)
        for r in out['camera']['readability']: print('  readability', r)
        for s_ in out['camera']['shots']: print(' ', s_['id'], s_['preset'], s_['start'], s_['end'], {k: s_[k] for k in ('az', 'span') if k in s_})
    else: compile_plan(PLAN, sys.argv[3])

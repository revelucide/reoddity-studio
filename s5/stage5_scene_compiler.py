# MC_01 Stage 5 — scene compiler (integration sequence 1-10): approved Stage 4.1 performance plan + environment + blocking take
# -> Stage 5 scene plan (validated) -> Blender scene. The 4.1 engine is the performance controller and is called, never edited:
# its body layer (approved Stage 2 walk-layer procedure), face layer (approved 3B library), camera presets and readability resolver
# are reused as library functions; only the locomotion source (the Stage 5 take) and the environment are new.
# usage: python3 -I stage5_scene_compiler.py plan   SCENE_CONFIG STORY ENV_JSON BLOCKING_JSON OUT_PLAN
#        python3 -I stage5_scene_compiler.py compile PLAN5 ENV_BLEND OUTDIR
import sys, os, json, math, copy, hashlib, shutil
W = '/home/claude/work'; S5 = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [S5, f'{W}/s41', f'{W}/s2', f'{W}/stage1_approved', f'{W}/s3b']
import stage4_animation_compiler as C41, stage4_camera_system as CAM
import stage5_camera_integration as CI, stage5_prop_system as PS
import s2_lib as S
P2 = C41.P2; X3 = C41.X3; FPS = 30
def schema5():
    sc = json.load(open(f'{W}/s41/stage4_performance_schema.json')); p = sc['properties']
    sc['$id'] = 'stage5_scene_plan/1'; p['schema'] = {'const': 'stage5_scene_plan/1'}; p['duration']['maximum'] = 31; p['frames']['maximum'] = 940
    p['locomotion'] = {'type': 'object', 'required': ['action', 'take', 'timeline'], 'properties': {'action': {'const': 'Loco_IK'}, 'take': {'type': 'object', 'required': ['blend', 'sha256', 'status']},
                       'timeline': {'type': 'array', 'minItems': 1, 'maxItems': 1}}}
    p['camera']['properties']['shots']['items']['properties']['preset']['enum'] += ['env_establishing', 'env_follow', 'env_reveal']
    p['environment'] = {'type': 'object', 'required': ['name', 'blend', 'json_sha256']}; sc['required'] += ['environment']
    return sc
def validate5(plan):
    import jsonschema
    jsonschema.validate(plan, schema5()); errs = []
    tl = plan['locomotion']['timeline'][0]
    if tl['out'] != [0, plan['frames']] or tl['loco'][0] != 0 or tl['mode'] != 'play': errs.append('Stage 5 plays its continuous take 1:1 from frame 0 (no splices)')
    if plan['locomotion']['take']['status'] != 'PASS': errs.append('locomotion take did not pass the accepted locomotion checks')
    try: S.build_clip(P2, C41.SEEDS['body'], plan['duration'], [(p['preset'], p['t']) for p in plan['body']['placements']], plan['body']['s1'], base='WALK')
    except (S.RejectedCombination, ValueError, KeyError) as e: errs.append(f'body combination rejected: {e}')
    for s in plan['face']['segments']:
        if s['expr'] not in X3['expressions']: errs.append(f'unknown expression {s["expr"]}')
    txt = json.dumps({k: plan[k] for k in ('body', 'face', 'camera')}).lower()
    for w in ('viseme', 'phoneme', 'lip_sync'):
        if w in txt: errs.append('lip-sync request')
    sh = plan['camera']['shots']
    if abs(sh[-1]['end'] - plan['duration']) > 1e-6 or sh[0]['start'] != 0: errs.append('shots do not cover the timeline')
    if errs: raise C41.PlanRejected('; '.join(errs))
    return True
def make_plan(cfg, story, env, blocking):
    St = cfg['stories'][story]; P = json.load(open(St['performance_plan'])); T = json.load(open(St['timing']))
    assert blocking['status'] == 'PASS', 'blocking take failed'
    path = blocking['path_world']; lt = blocking['legs_timing']
    door = cfg['environments'][St['environment']]['doors'][0]; wall_y = env['room']['bounds'][3]
    cross = next((k for k in range(int(lt[0]['stopped_at'] * FPS), len(path)) if path[k][1] > wall_y + 0.2), len(path) - 1) / FPS
    dur = round(min(St['end']['max_s'], cross + St['end']['tail_s']), 3); NF = int(round(dur * FPS))
    P5 = copy.deepcopy(P); P5['schema'] = 'stage5_scene_plan/1'; P5['engine_version'] = '4.1+stage5'; P5['duration'] = dur; P5['frames'] = NF
    P5['locomotion'] = dict(action='Loco_IK', take=dict(blend=blocking['blend'], sha256=hashlib.sha256(open(blocking['blend'], 'rb').read()).hexdigest(), status=blocking['status'],
                            frames=blocking['frames'], start=blocking['config']['start'], start_heading=blocking['config']['start_heading']),
                            timeline=[dict(clip='S5_TAKE', out=[0, NF], mode='play', loco=[0, NF])])
    last = P5['face']['segments'][-1]; last['hold'] = round(dur - last['t'] - last['onset_s'], 3)       # recovery expression carries to the end
    stim = env['props'][[p['id'] for p in env['props']].index(St['stimulus']['prop'])]
    sx, sy, sz = stim['anchors'][St['stimulus']['anchor']]; hd = blocking['heading_leg0_deg']; stop = blocking['stop_world_leg0']
    az = (math.degrees(math.atan2(sx - stop[0], -(sy - stop[1]))) - hd + 180) % 360 - 180
    P5['props'] = [dict(id=stim['id'], type='sign', text=stim['text']['lines'], anchor='env', azimuth_deg=round(az, 2), distance=round(math.dist(stop, (sx, sy)), 3), height=sz,
                        cap_height_m=stim['text']['cap_height_m'], _world=[sx, sy, sz], size=[cfg['asset_requests'][stim['asset']]['params']['width'], cfg['asset_requests'][stim['asset']]['params']['height']])]
    St2 = dict(St, door_point=[door['at'], wall_y, 1.0], stimulus_prop=St['stimulus']['prop'])
    P5['camera'] = dict(width=540, height=960, shots=CI.plan_shots(P, dict(blocking, segments=blocking['segments']), St2, FPS, dur), resolved=False)
    P5['environment'] = dict(name=St['environment'], blend=f'{S5}/env/ENV_{St["environment"]}.blend', json_sha256=hashlib.sha256(json.dumps(env, sort_keys=True).encode()).hexdigest())
    P5['blocking'] = dict(legs=lt, notes=blocking['notes'], stimulus=blocking['stimulus'], exit_crosses_door_s=round(cross, 3))
    return P5
def resolve5(P5, env, viewpoints, OUT):
    """body states (cached) -> environment-aware cameras -> 4.1 readability resolver on the constrained cameras."""
    C41.LOCO_BLEND = P5['locomotion']['take']['blend']
    body = C41.body_frames(P5, f'{OUT}/cache_body_s5.pkl'); CI.set_environment(env, viewpoints); CI.install()
    RU = json.load(open(f'{W}/s41/stage4_planner_rules.json'))
    gw = [(p['t'], p['t'] + P2['presets'][p['preset']]['length']) for p in P5['body']['placements']]
    shots, rep = CAM.resolve(P5['camera']['shots'], body['states'], P5['props'], FPS, P5['face']['segments'], RU['readability'], RU['min_shot_s'], gw)
    P5['camera']['shots'] = shots; P5['camera']['resolved'] = True; P5['camera']['readability'] = rep
    cams = CI.solve5(shots, body['states'], P5['props'], FPS); P5['camera']['environment_log'] = list(CI.LOG)
    return P5, body, cams
def compile5(P5, env, viewpoints, OUT):
    import bpy
    from mathutils import Matrix, Vector
    validate5(P5); os.makedirs(OUT, exist_ok=True)
    P5, body, cams = resolve5(P5, env, viewpoints, OUT); validate5(P5)
    faces, finfo, blinks = C41.face_frames(P5); NF = P5['frames']
    # take placement (rigid object transform) from the take blend
    bpy.ops.wm.open_mainfile(filepath=P5['locomotion']['take']['blend']); M_take = [list(r) for r in bpy.data.objects['Joe_Rig'].matrix_world]
    blend = f'{OUT}/MC01_STAGE5_GymDay.blend'; shutil.copyfile(C41.CAND, blend)            # copy of the 3B candidate; candidate never written
    bpy.ops.wm.open_mainfile(filepath=blend); sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start, sc.frame_end = 0, NF - 1
    arm = bpy.data.objects['Joe_Rig']; arm.matrix_world = Matrix(M_take)
    with bpy.data.libraries.load(P5['environment']['blend'], link=False) as (src, dst): dst.collections = [f'ENV_{P5["environment"]["name"]}']
    sc.collection.children.link(dst.collections[0])
    arm.animation_data_create(); order = sorted(arm.pose.bones, key=lambda b: len(b.parent_recursive))
    for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
    act = bpy.data.actions.new('STAGE5_BODY'); act.use_fake_user = True; arm.animation_data.action = act
    for f in range(NF):
        fr = body['mats'][f]
        for pb in order: pb.matrix = Matrix(fr[pb.name]) @ arm.data.bones[pb.name].matrix_local; pb.scale = (1, 1, 1); bpy.context.view_layer.update()
        for pb in arm.pose.bones: pb.keyframe_insert('rotation_quaternion', frame=f); pb.keyframe_insert('location', frame=f)
    for mn in ('Face', 'Eyes', 'Mouth'):
        key = bpy.data.objects[mn].data.shape_keys; key.animation_data_create(); fa = bpy.data.actions.new('STAGE5_FACE_' + mn); fa.use_fake_user = True
        key.animation_data.action = fa; names = [kb.name for kb in key.key_blocks[1:]]
        for f, w in enumerate(faces[:NF]):
            for kn in names: kb = key.key_blocks[kn]; kb.value = float(w.get(kn, 0.0)); kb.keyframe_insert('value', frame=f)
    cd = bpy.data.cameras.new('S5_Cam'); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = CAM.SENSOR_H; cd.clip_start = 0.05
    co = bpy.data.objects.new('S5_Cam', cd); sc.collection.objects.link(co); sc.camera = co
    for f, c in enumerate(cams[:NF]):
        co.location = c['loc']; co.rotation_euler = (Vector(c['target']) - Vector(c['loc'])).to_track_quat('-Z', 'Y').to_euler(); cd.lens = c['lens']
        co.keyframe_insert('location', frame=f); co.keyframe_insert('rotation_euler', frame=f); cd.keyframe_insert('lens', frame=f)
    import stage5_environment_builder as EB
    EB.apply_lighting(sc, env['lighting'])
    sc['stage5_plan_sha256'] = hashlib.sha256(json.dumps(P5, sort_keys=True, default=str).encode()).hexdigest()
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    json.dump(P5, open(f'{OUT}/stage5_scene_plan_resolved.json', 'w'), indent=1, sort_keys=True, default=list)
    json.dump(dict(cams=[{k: c[k] for k in ('shot', 'preset', 'span', 'face_px', 'facing_deg', 'lens', 'loc', 'target')} for c in cams[:NF]], states=body['states'][:NF], face=finfo[:NF], blinks=blinks),
              open(f'{OUT}/stage5_compiled_tracks.json', 'w'), default=list)
    print('COMPILED', blend, NF, 'frames;', len(P5['camera']['shots']), 'shots; env camera fixes', len(P5['camera']['environment_log']))
    return blend
if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'plan':
        CF, STORY, EJ, BJ, OUTP = sys.argv[2:7]; cfg = json.load(open(CF)); env = json.load(open(EJ)); P5 = make_plan(cfg, STORY, env, json.load(open(BJ)))
        validate5(P5); json.dump(P5, open(OUTP, 'w'), indent=1, sort_keys=True); print('PLAN5', P5['duration'], 's', P5['frames'], 'frames;', [(s['id'], s['preset'], s['start']) for s in P5['camera']['shots']])
    else:
        PL, CF, STORY, OUT = sys.argv[2:6]; cfg = json.load(open(CF)); P5 = json.load(open(PL)); St = cfg['stories'][STORY]
        env = json.load(open(P5['environment']['blend'].replace('.blend', '.json'))); compile5(P5, env, St['viewpoints'], OUT)

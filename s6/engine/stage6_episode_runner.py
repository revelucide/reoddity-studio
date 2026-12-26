# MC_01 Stage 6 — episode production runner: restartable state machine over the 14 production stages.
# * every stage has an input key (content hashes of its inputs + upstream keys + approved code); unchanged + complete -> skipped
# * a changed input re-runs that stage and, through the key chain, invalidates everything downstream
# * checkpoint (state.json, atomic write) after every successful stage; failures stop the run with a structured diagnostic
# * PREVIEW_REVIEW is a hard approval gate; an engineering fixture can never pass it
# * Blender work runs in one subprocess per scene/stage (isolated bpy state); renders are resumable per frame (stage6_render_manager)
# usage: python3 -I stage6_episode_runner.py run EPISODE_DIR [--until STAGE]
#        python3 -I stage6_episode_runner.py status EPISODE_DIR
import os, sys, json, math, time, traceback, subprocess, shutil, copy
ENGINE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ENGINE)
import stage6_dependency_manager as DM, stage6_environments as ENVS
def env_manifests(E): return sorted({os.path.realpath(ENVS.get(e)['manifest']) for e in E.env_names()})          # Warm Studio-only episodes: [DM.ENV_MANIFEST], as before
def verify_packages(E):
    """full hash check of every environment package the episode uses besides Warm Studio (Warm Studio is checked by DM.verify_all)."""
    out = {}
    for e in E.env_names():
        R = ENVS.get(e)
        if os.path.realpath(R['manifest']) != os.path.realpath(DM.ENV_MANIFEST) and R['package'] not in out: out[R['package']] = ENVS.verify_package(e)
    return out
STAGES = ['INPUT_VALIDATION', 'ASSET_RESOLUTION', 'NARRATION_ALIGNMENT', 'STORY_PLANNING', 'SCENE_ASSEMBLY', 'ANIMATION_COMPILATION', 'CAMERA_VALIDATION',
          'TECHNICAL_QC', 'PREVIEW_RENDER', 'PREVIEW_REVIEW', 'FINAL_RENDER', 'AUDIO_CAPTION_ASSEMBLY', 'FINAL_QC', 'DELIVERY_READY']
class StageFail(Exception): pass
class GateStop(Exception): pass
def jload(p): return json.load(open(p))
def jdump(o, p): os.makedirs(os.path.dirname(p) or '.', exist_ok=True); t = p + '.tmp'; json.dump(o, open(t, 'w'), indent=1, default=list); os.replace(t, p)
ENGINE_FILES = [f'{ENGINE}/{f}' for f in sorted(os.listdir(ENGINE)) if f.endswith('.py') or f.endswith('.json')]
def code_key(): return DM.sha_obj({k: DM.sha(v) for k, v in DM.APPROVED_CODE.items()})
def engine_version(): return DM.sha_obj([DM.sha(f) for f in ENGINE_FILES])
class Episode:
    def __init__(self, d):
        self.d = os.path.abspath(d); self.ep = jload(f'{self.d}/episode.json'); self.sp = f'{self.d}/state.json'
        self.st = jload(self.sp) if os.path.exists(self.sp) else dict(episode=self.ep['episode_id'], stages={})
        for sub in ('inputs', 'plan', 'scenes', 'previews', 'renders', 'audio', 'captions', 'qc', 'final', 'logs'): os.makedirs(f'{self.d}/{sub}', exist_ok=True)
    def p(self, *a): return os.path.join(self.d, *a)
    def save(self): jdump(self.st, self.sp)
    def done(self, name): return self.st['stages'].get(name, {}).get('status') == 'done'
    def out(self, name): return self.st['stages'][name].get('result', {})
    def env_names(self): return sorted({s['environment'] for s in self.ep['scenes']})
    def bpy(self, *args, log='blender.log'):
        """run a Blender-side runner subcommand in its own process."""
        with open(self.p('logs', log), 'a') as lg:
            r = subprocess.run(['python3', '-I', os.path.abspath(__file__), *args], stdout=lg, stderr=subprocess.STDOUT)
        if r.returncode != 0: raise StageFail(f'{args[0]} failed (rc={r.returncode}); see logs/{log}')
DURATION_WINDOW = (35.0, 65.0)                                       # 40-60 s episode target +-5 s tolerance (studio default)
DURATION_CEILING = 120.0                                             # no exception may go past this
def duration_exception_file(E): return E.p('approvals', 'duration_exception.json')
def duration_window(E):
    """(min, max, source). The default window, unless the OWNER recorded a per-episode exception in approvals/duration_exception.json:
    {"episode_id": "<EPID>", "max_duration_s": <float>, "approved_by": "user", "reason": "..."}. Claude never writes this file.
    Only the maximum can be raised (the minimum stays 35 s), never past DURATION_CEILING, and the record must name this episode."""
    f = duration_exception_file(E)
    if not os.path.exists(f): return DURATION_WINDOW + ('default',)
    try: X = jload(f)
    except Exception as x: raise StageFail(f'approvals/duration_exception.json is not valid JSON: {x}')
    if X.get('episode_id') != E.ep['episode_id']: raise StageFail(f'approvals/duration_exception.json names episode {X.get("episode_id")!r}, not {E.ep["episode_id"]!r}')
    if X.get('approved_by') != 'user': raise StageFail('approvals/duration_exception.json must say "approved_by": "user"')
    mx = X.get('max_duration_s')
    if not isinstance(mx, (int, float)) or isinstance(mx, bool) or not DURATION_WINDOW[1] < mx <= DURATION_CEILING:
        raise StageFail(f'approvals/duration_exception.json max_duration_s must be a number in ({DURATION_WINDOW[1]:g}, {DURATION_CEILING:g}]')
    return (DURATION_WINDOW[0], float(mx), 'owner exception')
def duration_files(E): return [duration_exception_file(E)] if os.path.exists(duration_exception_file(E)) else []
# ------------------------------------------------------------------ stage implementations: each returns (key_inputs, fn)
def k_input(E):
    files = [E.p('episode.json'), E.p(E.ep['inputs']['script'])] + ([E.p(E.ep['inputs']['narration'])] if E.ep['inputs']['narration'] else [])
    return DM.key('input', files=files + duration_files(E))
def s_input(E):
    import jsonschema, stage6_episode_planner as EPL
    jsonschema.validate(E.ep, jload(f'{ENGINE}/stage6_episode_schema.json'))
    sp = E.p(E.ep['inputs']['script'])
    if not os.path.exists(sp) or not open(sp).read().strip(): raise StageFail('script missing or empty')
    parsed = EPL.parse_script(sp); ids = [s['id'] for s in parsed['scenes']]
    if ids != [s['id'] for s in E.ep['scenes']]: raise StageFail(f'script scenes {ids} != episode scenes {[s["id"] for s in E.ep["scenes"]]}')
    for a, b in zip(parsed['scenes'], E.ep['scenes']):
        if a['environment'] != b['environment'] or a['transition_in'] != b['transition_in']: raise StageFail(f'{a["id"]}: script marker and episode spec disagree on environment/transition')
    for e in E.env_names():                                          # only registered, approved-locked, manifest-pinned environments
        try: ENVS.get(e)
        except ENVS.EnvError as x: raise StageFail(f'environment: {x}')
    nar = E.ep['inputs']['narration']; info = None
    if nar:
        if not os.path.exists(E.p(nar)): raise StageFail(f'narration file missing: {nar}')
        r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration:stream=codec_name,channels,sample_rate', '-of', 'json', E.p(nar)], capture_output=True, text=True)
        if r.returncode: raise StageFail('narration cannot be decoded')
        info = json.loads(r.stdout); dur = float(info['format']['duration'])
        lo, hi, src = duration_window(E)
        if not lo <= dur <= hi: raise StageFail(f'narration {dur:.1f}s is outside the allowed {lo:g}-{hi:g} s ({src}); the default is the 40-60 s episode target +-5 s')
    elif not E.ep['approvals'].get('fixture'): raise StageFail('no narration supplied (only engineering fixtures may run without it)')
    return dict(phrases=len(parsed['phrases']), scenes=ids, narration=info, approvals=E.ep['approvals'],
                acceptance_possible=bool(E.ep['approvals']['script_approved'] and E.ep['approvals']['narration_real'] and not E.ep['approvals'].get('fixture')))
def k_assets(E): return DM.key('assets', E.env_names(), files=env_manifests(E))
def s_assets(E):
    v = DM.verify_all()
    if not v['PASS']: raise StageFail(f'approved release verification failed: {json.dumps({k: x for k, x in v["frozen"].items() if x != "OK"})} env={v["env_release"]["mismatched"][:5]}')
    pk = verify_packages(E)
    if not all(x['PASS'] for x in pk.values()): raise StageFail(f'environment package verification failed: {json.dumps({k: x["mismatched"][:5] for k, x in pk.items() if not x["PASS"]})}')
    st = {}
    for e in E.env_names():
        E.bpy('_staging', E.d, e); st[e] = jload(E.p('scenes', 'staging', f'ENV_{e}_staging.json'))
        if not st[e]['PASS']: raise StageFail(f'{e}: textures do not resolve: {st[e]["missing"][:5]}')
    jdump(dict(verify=v, staging=st), E.p('qc', 'STAGE6_MASTER_HASH_CHECK.json')); return dict(frozen=v['frozen'], env_release=v['env_release']['release'], staging={k: x['staged_sha256'] for k, x in st.items()})
def k_align(E):
    c = E.ep['inputs'].get('corrections'); files = [E.p(E.ep['inputs']['script'])] + ([E.p(E.ep['inputs']['narration'])] if E.ep['inputs']['narration'] else []) + ([E.p(c)] if c else [])
    return DM.key('align', E.ep.get('punchlines', []), code_key(), files=files + duration_files(E))
def s_align(E):
    import stage6_episode_planner as EPL
    T, audio = EPL.align(E.ep, E.d, E.p('plan', 'timing.json')); parsed = EPL.parse_script(E.p(E.ep['inputs']['script'])); AR = EPL.anchor_report(E.ep, T, parsed)
    jdump(AR, E.p('plan', 'anchor_report.json'))
    lo, hi, src = duration_window(E)
    if not lo <= T['duration'] <= hi: raise StageFail(f'narration duration {T["duration"]}s outside the allowed {lo:g}-{hi:g} s ({src})')
    if E.ep['inputs']['narration'] and AR['unverified']:
        import stage4_narration_timing as NA
        NA.review(audio, E.p('plan', 'timing.json'), E.p('plan', 'anchor_review.png'), E.p('plan', 'corrections_template.json'))
    return dict(duration=T['duration'], audio=audio, audio_sha256=DM.sha(audio), real=bool(T.get('is_real_narration')), anchors_required=AR['required'], anchors_verified=AR['verified'],
                unverified=[f"{a['phrase']}:{a['word']}({a['confidence']})" for a in AR['unverified']])
def k_story(E): return DM.key('story', E.st['stages']['NARRATION_ALIGNMENT']['key'], E.ep['scenes'], E.ep.get('narration_gap'), code_key())
def s_story(E):
    import stage6_episode_planner as EPL, stage6_scene_assembler as SA
    T = jload(E.p('plan', 'timing.json')); parsed = EPL.parse_script(E.p(E.ep['inputs']['script'])); W = EPL.scene_windows(T, parsed); out = []
    W = gap_cuts(E.ep, W)                                                # O29: the scene before a narration gap ends exactly where the gap ends
    W = caption_cuts(E.ep, W, T)                                         # O32: opt-in, the previous scene keeps its last caption
    for sc, w in zip(E.ep['scenes'], W):
        L = EPL.local_timing(T, w); env = SA.env_json(sc['environment']); B, P = EPL.plan_scene(L, EPL.scene_context(sc, env))
        d = E.p('plan', sc['id']); jdump(L, f'{d}/timing.json'); jdump(B, f'{d}/beats.json'); jdump(P, f'{d}/plan41_pass1.json')
        out.append(dict(scene=sc['id'], window=w, beats=len(B['beats']), roles=[b['story_role'] for b in B['beats']], flags=P['timing_flags']))
    jdump(W, E.p('plan', 'scene_windows.json')); return dict(scenes=out)
def gap_cuts(ep, W):
    """episode narration_gap {after_phrase, start_s, frames}: the scene whose last phrase is after_phrase ends (and the next starts) on the
    gap's last frame, so the inserted beat plays whole in that scene and the narration resumes on the next scene's first frame."""
    g = ep.get('narration_gap')
    if not g: return W
    k = next((i for i, w in enumerate(W) if w['last'] == g['after_phrase']), None)
    if k is None or k + 1 >= len(W): raise StageFail(f"narration_gap: phrase {g['after_phrase']} does not end a scene that has a next scene")
    end = round((round(g['start_s'] * 30) + g['frames']) / 30, 4)
    if not W[k]['t0'] < g['start_s'] < end <= W[k + 1]['t1']: raise StageFail('narration_gap: gap does not sit between the two scenes')
    W = [dict(w) for w in W]; W[k]['t1'] = W[k + 1]['t0'] = end
    if g.get('cut_in_at_gap'):                                         # O33: cut into the gap scene on the gap's first frame (no wait before the beat)
        c = round(round(g['start_s'] * 30) / 30, 4)
        if not W[k - 1]['t0'] < c < W[k]['t1']: raise StageFail('narration_gap.cut_in_at_gap: cut outside the scenes')
        W[k - 1]['t1'] = W[k]['t0'] = c
    return W
def caption_cuts(ep, W, T):
    """scenes with cut_after_caption: the cut into the scene moves (later only) to the first frame after the previous phrase's caption
    ends -- min(this scene's first word start, the previous phrase's last word end + 0.35 s), the caption generator's hold rule."""
    W = [dict(w) for w in W]; byid = {s['id']: s for s in ep['scenes']}
    for k in range(1, len(W)):
        if not byid[W[k]['id']].get('cut_after_caption'): continue
        P = T['phrases']; end = min(P[W[k]['first']]['words'][0]['start'], P[W[k]['first'] - 1]['words'][-1]['end'] + 0.35)
        c = round(math.ceil(round(end * 30, 6)) / 30, 4)
        if c > W[k]['t0']:
            if c >= W[k]['t1'] - 1.0: raise StageFail(f"cut_after_caption: {W[k]['id']} would be shorter than 1 s")
            W[k]['t0'] = W[k - 1]['t1'] = c
    return W
def library_files(): R = os.path.dirname(os.path.dirname(ENGINE)); return [f for f in (f'{R}/library/expressions/library_expressions.json', f'{R}/library/props/library_props.json', f'{R}/library/graphics/library_graphics.json', f'{R}/library/characters/library_characters.json', f'{R}/library/poses/library_poses.json', f'{R}/library/motions/idles/library_idles.json') if os.path.exists(f)]
def k_assembly(E): return DM.key('assembly', engine_version(), E.st['stages']['STORY_PLANNING']['key'], E.st['stages']['ASSET_RESOLUTION']['key'], E.ep['scenes'], files=library_files())
def s_assembly(E):
    import stage6_episode_planner as EPL, stage6_scene_assembler as SA
    res = []; W = jload(E.p('plan', 'scene_windows.json'))
    for sc, w in zip(E.ep['scenes'], W):
        d = E.p('plan', sc['id']); L = jload(f'{d}/timing.json'); P0 = jload(f'{d}/plan41_pass1.json'); env = SA.env_json(sc['environment'])
        B, envx = SA.blocking(sc, P0, L, E.p('scenes', sc['id'], 'take'))
        if B['status'] != 'PASS': raise StageFail(f'{sc["id"]}: walking take failed the accepted locomotion checks: {B.get("fails")} {B.get("reason", "")}')
        side = (B.get('stimulus') or {}).get('side'); Bt, P1 = EPL.plan_scene(L, EPL.scene_context(sc, env, side))
        if sc.get('stimulus') and not B['stimulus']['reachable_by_double_take']: raise StageFail(f'{sc["id"]}: stimulus at {B["stimulus"]["azimuth_deg_from_facing"]} deg is outside the approved look range')
        jdump(P1, f'{d}/plan41.json'); jdump(Bt, f'{d}/beats.json')
        P = SA.scene_plan(sc, P1, B, envx, L, E.p('scenes', 'staging', f'ENV_{sc["environment"]}_staged.blend'))
        if sc.get('placed_props'):                                       # C3: asset-library props placed in this scene (env copy only)
            import stage6_library as LIBP
            try: placed = LIBP.resolve(sc, envx)
            except LIBP.PlacementRejected as e: raise StageFail(f'{sc["id"]}: placed prop rejected: {e}')
            LIBP.add_to_env(envx, placed); P['stage6']['placed_props'] = [dict({k: v for k, v in p.items() if k != 'record'}, anchors=p['record'].get('anchors', {})) for p in placed]
        if sc.get('screen'):                                             # C2: library screen graphics on a display surface of the set (env copy only)
            import stage6_screen as SCR
            try: splan = SCR.resolve(sc, envx, L['duration'])
            except SCR.ScreenRejected as e: raise StageFail(f'{sc["id"]}: screen graphics rejected: {e}')
            SCR.add_to_env(envx, splan); P['stage6']['screen'] = splan
        if sc.get('wardrobe') or sc.get('cast'):                         # O9: library outfit for Joe / extra library characters
            import stage6_cast as CAST
            try: P['stage6']['cast_plan'] = CAST.resolve(sc, envx)
            except CAST.CastRejected as e: raise StageFail(f'{sc["id"]}: cast/wardrobe rejected: {e}')
            CAST.add_to_env(envx, P['stage6']['cast_plan'])
        if sc.get('hold_pose'):                                          # O13: held library pose for Joe (sit on the sofa, lie in bed)
            import stage6_pose_hold as PH
            try: P['stage6']['hold_pose'] = PH.resolve(sc)
            except PH.PoseRejected as e: raise StageFail(f'{sc["id"]}: hold pose rejected: {e}')
        import stage6_idle as IDLE                                       # his default standing idle (new episodes), or the scene's own choice
        try: idle = IDLE.resolve(sc, E.ep['episode_id'])
        except IDLE.IdleRejected as e: raise StageFail(f'{sc["id"]}: idle rejected: {e}')
        if idle: P['stage6']['idle'] = idle
        if sc.get('character_rig') or sc.get('carry') or (sc.get('hold_pose') or {}).get('grip'):   # O23: MC_01 v3.1 hands (rig, carry, finger grips)
            import stage6_hands as HANDS
            try: P['stage6']['hands'] = HANDS.resolve(sc)
            except HANDS.HandsRejected as e: raise StageFail(f'{sc["id"]}: hands rejected: {e}')
        if sc.get('dance'):                                              # O29: approved dance clip over the scene's last frames
            import stage6_dance as DANCE
            try: P['stage6']['dance'] = DANCE.resolve(sc, E.d)
            except DANCE.DanceRejected as e: raise StageFail(f'{sc["id"]}: dance rejected: {e}')
        if sc.get('directed'):                                           # C1: the storyboard's shots/body/face replace the auto plan; every gate still runs
            import stage6_directed as DIR, stage4_camera_system as CAM, stage4_animation_compiler as C41
            SA.ensure_library()
            try: drep = DIR.apply(P, sc, set(CAM.PRESETS), C41.P2, C41.X3, envx)
            except DIR.DirectedRejected as e: raise StageFail(f'{sc["id"]}: directed shot list rejected: {e}')
            P['stage6']['directed_report'] = drep
        if (E.ep.get('captions') or {}).get('safe_tilt', True):                 # C7: caption box geometry for the compile-time caption-safe tilt
            import stage6_caption_safe as CSAFE
            P['stage6']['caption_box'] = CSAFE.caption_box(E.ep['captions'])
        SA.validate6(dict(P, camera=dict(P['camera'])))
        jdump(P, f'{d}/scene_plan.json'); jdump(envx, f'{d}/env.json')
        res.append(dict(scene=sc['id'], take=os.path.basename(B['blend']), take_frames=B['frames'], scene_frames=P['frames'], stimulus=B.get('stimulus'), notes=B['notes'],
                        gestures=[p['preset'] for p in P['body']['placements']], shots=[s['preset'] for s in P['camera']['shots']]))
    return dict(scenes=res)
def k_compile(E):
    files = [E.p('plan', s['id'], 'scene_plan.json') for s in E.ep['scenes']] + [E.p('scenes', 'staging', f'ENV_{e}_staged.blend') for e in E.env_names()]
    return DM.key('compile', engine_version(), E.st['stages']['SCENE_ASSEMBLY']['key'], code_key(), DM.sha_obj([DM.sha(f) for f in ENGINE_FILES if 'scene_assembler' in f]), files=files)
COMPILE_GB = 1.5                                                    # memory kept free per compiling scene
def compile_jobs(n):
    """how many scenes to compile side by side: REODDITY_JOBS if set, else what the cores (2 per scene) and the free memory allow."""
    if os.environ.get('REODDITY_JOBS'): return max(1, min(n, int(os.environ['REODDITY_JOBS'])))
    try: gb = os.sysconf('SC_AVPHYS_PAGES') * os.sysconf('SC_PAGE_SIZE') / 2 ** 30
    except (ValueError, OSError): gb = COMPILE_GB
    return max(1, min(n, (os.cpu_count() or 1) // 2, int(gb // COMPILE_GB)))
def s_compile(E):
    from concurrent.futures import ThreadPoolExecutor
    out, keys, todo = [], {}, []
    for sc in E.ep['scenes']:
        sk = keys[sc['id']] = DM.key('scene', engine_version(), code_key(), files=[E.p('plan', sc['id'], 'scene_plan.json'), E.p('scenes', 'staging', f'ENV_{sc["environment"]}_staged.blend')])
        cj = E.p('scenes', sc['id'], f'{sc["id"]}_compile.json'); prev = jload(cj) if os.path.exists(cj) else {}
        if prev.get('_scene_key') != sk or not os.path.exists(E.p('scenes', sc['id'], f'{sc["id"]}.blend')): todo.append(sc['id'])
    def compile_one(sid):                                            # own Blender process, own folder, own log; keyed as soon as it is done, so a
        E.bpy('_compile', E.d, sid, log=f'compile_{sid}.log')        # failure in another scene never costs this one its result
        cj = E.p('scenes', sid, f'{sid}_compile.json'); jdump(dict(jload(cj), _scene_key=keys[sid]), cj)
    if todo:
        with ThreadPoolExecutor(compile_jobs(len(todo))) as ex: done = [ex.submit(compile_one, sid) for sid in todo]
        for d in done: d.result()
    for sc in E.ep['scenes']:
        sk = keys[sc['id']]; cj = E.p('scenes', sc['id'], f'{sc["id"]}_compile.json')
        rep = jload(cj); rep['_scene_key'] = sk; jdump(rep, cj)
        if not rep['character_fingerprint']['unchanged']: raise StageFail(f'{sc["id"]}: character data changed during compile')
        out.append(dict(scene=sc['id'], frames=rep['frames'], shots=rep['shots'], inserts=rep['inserts'], blend_sha256=DM.sha(rep['blend'])))
    return dict(scenes=out)
def k_camera(E): return DM.key('camera', engine_version(), E.st['stages']['ANIMATION_COMPILATION']['result'], code_key(), files=[f for f in ENGINE_FILES if 'qc' in f or 'timeline' in f])
def s_camera(E):
    import stage6_qc as QC, stage6_timeline_compiler as TL, stage6_scene_assembler as SA
    SA.ensure_library()                                                  # library expressions are needed by the face QC also on a resumed run
    reps = {sc['id']: QC.qc_scene(E.p('scenes', sc['id']), sc['id']) for sc in E.ep['scenes']}; jdump(reps, E.p('qc', 'scene_qc.json'))
    bad = {k: [x for x in ('take', 'continuity', 'character', 'face', 'camera') if not (v[x]['PASS'] if x != 'take' else v['take']['status'] == 'PASS')] for k, v in reps.items() if not v['PASS']}
    if bad: raise StageFail(f'scene QC failed: {bad}')
    T = jload(E.p('plan', 'timing.json')); W = jload(E.p('plan', 'scene_windows.json')); AR = jload(E.p('plan', 'anchor_report.json'))
    creps = [jload(E.p('scenes', s['id'], f'{s["id"]}_compile.json')) for s in E.ep['scenes']]; plans = [jload(E.p('scenes', s['id'], f'{s["id"]}_plan_resolved.json')) for s in E.ep['scenes']]
    tl = TL.compile_timeline(E.ep, W, creps, plans, T, AR); jdump(tl, E.p('plan', f'MC01_STAGE6_{E.ep["episode_id"]}_Timeline.json'))
    # owner QC decision 2026-12-17: captions never cover Joe's face (0 frames). Judge it now from the compiled cameras, before any render.
    import stage6_caption_generator as CG, stage6_episode_planner as EPL
    tier = _tier(E, 'A'); tracks = {s['id']: jload(E.p('scenes', s['id'], f'{s["id"]}_tracks.json')) for s in tl['scenes']}
    pre = CG.build(E.ep, T, tl, tracks, EPL.WORD_OK, tier['width'], tier['height'], E.p('qc', 'caption_face_precheck.ass'))
    face = dict(face_overlap_remaining=pre['face_overlap_remaining'], face_overlap_groups=pre['face_overlap_groups'], max_frames=CG.FACE_OVERLAP_MAX,
                groups=[dict(group=g['group'], text=g['text'], t=g['t'], frames=g['face_overlap_frames_bottom']) for g in pre['detail'] if g['face_overlap_frames_bottom']])
    jdump(face, E.p('qc', 'caption_face_precheck.json'))
    if face['face_overlap_remaining'] > CG.FACE_OVERLAP_MAX: raise StageFail(f'caption face gate: Joe\'s face is under the captions on {face["face_overlap_remaining"]} frames {[(g["text"], g["frames"]) for g in face["groups"]]}: reframe (C7/staging), never move the captions')
    perf = dict(schema='stage6_performance_plan/1', episode=E.ep['episode_id'], scenes=[dict(scene=s['id'], environment=s['environment'], transition_in=s['transition_in'],
                beats=jload(E.p('plan', s['id'], 'beats.json'))['beats'], gestures=p['body']['placements'], gesture_choices=p.get('gesture_choices'), face=p['face']['segments'],
                shots=p['camera']['shots'], inserts=p['camera'].get('inserts_log'), blocking=p['blocking']) for s, p in zip(E.ep['scenes'], plans)])
    jdump(perf, E.p('plan', f'MC01_STAGE6_{E.ep["episode_id"]}_PerformancePlan.json'))
    return dict(scenes={k: dict(face=v['face']['PASS'], continuity=v['continuity']['max_hips_step_m'], head_in_frame=v['camera']['head_in_frame_frac']) for k, v in reps.items()},
                frames=tl['frames'], cuts=[(c['frm'], c['to'], c['transition']) for c in tl['cuts']], sfx=len(tl['sfx']))
def k_tqc(E): return DM.key('tqc', E.st['stages']['CAMERA_VALIDATION']['key'], files=env_manifests(E))
def anatomy_report(E, jobs=2):
    """Hands, joints, grips, feet, faces and captions on every compiled scene (s6/shot_engine/anatomy.py, owner request 2026-12-26).
    Reported in qc/anatomy_<scene>.json and technical_qc.json; it does not stop this engine, the final review has to clear what it lists."""
    from concurrent.futures import ThreadPoolExecutor
    tool = os.path.join(os.path.dirname(ENGINE), 'shot_engine', 'blend_check.py')
    def one(sc):
        o = E.p('qc', f'anatomy_{sc["id"]}.json')
        with open(E.p('logs', f'anatomy_{sc["id"]}.log'), 'w') as lg: rc = subprocess.run(['python3', '-I', tool, E.p('scenes', sc['id'], f'{sc["id"]}.blend'), o], stdout=lg, stderr=subprocess.STDOUT).returncode
        if rc: return sc['id'], dict(ran=False, log=f'logs/anatomy_{sc["id"]}.log')
        L = jload(o)['findings']; return sc['id'], dict(ran=True, fail=[f"{x['kind']}, {x['who']}, frames {x['frames'][0]}-{x['frames'][1]}: {x['text']}" for x in L if x['level'] == 'FAIL'], look=sum(x['level'] == 'LOOK' for x in L))
    with ThreadPoolExecutor(jobs) as ex: r = dict(ex.map(one, E.ep['scenes']))
    for k, x in r.items():
        print(f'  anatomy {k}: ' + ('could not run, see ' + x['log'] if not x['ran'] else f"{len(x['fail'])} FAIL, {x['look']} LOOK"), flush=True)
        for y in x.get('fail', []): print('     ' + y, flush=True)
    return r
def s_tqc(E):
    import stage6_scene_assembler as SA
    v = DM.verify_all(); pk = verify_packages(E); looks = {}
    for e in E.env_names(): E.bpy('_looksig', E.d, e)
    for sc in E.ep['scenes']:
        ref = jload(E.p('scenes', 'staging', f'ENV_{sc["environment"]}_looksig.json')); sig = jload(E.p('scenes', sc['id'], f'{sc["id"]}_compile.json'))['look_signature']
        looks[sc['id']] = {k: sig[k] == ref[k] for k in ref}
    tl = jload(E.p('plan', f'MC01_STAGE6_{E.ep["episode_id"]}_Timeline.json'))
    r = dict(assets=dict(frozen=v['frozen'], env_release=v['env_release']['PASS'], **({'env_packages': {k: x['PASS'] for k, x in pk.items()}} if pk else {})), look_matches_locked_release=looks,
             timeline=dict(frames=tl['frames'], scenes=[(s['id'], s['frames']) for s in tl['scenes']], cuts=tl['cuts']),
             env_changes_declared=all(c['transition'] in ('location_change', 'time_jump') for c in tl['cuts'] if c['environment_change']))
    r['anatomy'] = anatomy_report(E)
    r['PASS'] = v['PASS'] and all(x['PASS'] for x in pk.values()) and all(all(x.values()) for x in looks.values()) and r['env_changes_declared']
    jdump(r, E.p('qc', 'technical_qc.json'))
    if not r['PASS']: raise StageFail(f'technical QC failed: {json.dumps({k: r[k] for k in ("look_matches_locked_release", "env_changes_declared")})}')
    return dict(PASS=True)
def _tier(E, name): return E.ep['render']['preview' if name == 'A' else 'final']
def k_preview(E): return DM.key('preview', E.st['stages']['TECHNICAL_QC']['key'], E.ep['render']['preview'], E.ep['captions'], E.ep['audio'], E.ep.get('narration_gap'), [sc.get('looks') for sc in E.ep['scenes']], files=[f for f in ENGINE_FILES if any(x in f for x in ('caption', 'audio', 'render'))])
def build_media(E, tier_name, accepted_conf, out_mp4, final=False):
    import stage6_render_manager as RM, stage6_caption_generator as CG, stage6_audio_mixer as AM, stage6_qc as QC
    tier = _tier(E, tier_name); tl = jload(E.p('plan', f'MC01_STAGE6_{E.ep["episode_id"]}_Timeline.json')); dirs = {}
    for s in tl['scenes']:
        od = E.p('renders', tier_name, s['id']); dirs[s['id']] = od; n = s['frames'][1] - s['frames'][0] + 1
        ck = jload(E.p('scenes', s['id'], f"{s['id']}_compile.json")).get('content_key')
        RM.run_scene(s['blend'], od, tier, n, E.p('logs', f'render_{tier_name}_{s["id"]}.log'), content_key=ck)
    T = jload(E.p('plan', 'timing.json')); tracks = {s['id']: jload(E.p('scenes', s['id'], f'{s["id"]}_tracks.json')) for s in tl['scenes']}
    ass = E.p('captions', f'MC01_STAGE6_{E.ep["episode_id"]}_Captions{"" if final else "_preview"}.ass')
    cap = CG.build(E.ep, T, tl, tracks, accepted_conf, tier['width'], tier['height'], ass); jdump(cap, ass.replace('.ass', '_report.json'))
    audio = E.out('NARRATION_ALIGNMENT')['audio']
    g = E.ep.get('narration_gap'); mc, gap = [], None
    if g:                                                                # O29: music under the gap only, from its first frame to its last
        t0 = round(g['start_s'] * 30) / 30; gap = (t0, t0 + g['frames'] / 30)
        if g.get('music'): mc = [dict(file=E.p(g['music']['file']), sha256=g['music']['sha256'], t=t0, duration=g['frames'] / 30, fade_s=g['music'].get('fade_ms', 20) / 1000,
                                      below_narration_lu=g['music'].get('below_narration_lu', 3.0))]
    mix = AM.mix(audio, tl['sfx'] if E.ep['audio'].get('sfx', True) else [], tl['duration'], E.p('audio'), E.ep['audio'].get('target_lufs', -14.0), E.ep['audio'].get('music'), music_cues=mc)
    RM.assemble(tl, dirs, mix['mix'], ass, out_mp4, tier['width'], tier['height'], grades=look_windows(E.ep, tl))
    med = QC.media_checks(out_mp4, tl, tier['width'], tier['height']); aud = QC.audio_checks(mix['mix'], audio, tl['duration'])
    r = dict(mp4=out_mp4, sha256=DM.sha(out_mp4), captions=dict({k: v for k, v in cap.items() if k != 'detail'}), audio=aud, media=med, music=mix['music'])
    if mix.get('mix_muted'):                                             # O29 publishing copy: same picture, music muted, the gap kept silent
        mp = out_mp4.replace('.mp4', '_MusicMuted.mp4'); RM.assemble(tl, dirs, mix['mix_muted'], ass, mp, tier['width'], tier['height'], grades=look_windows(E.ep, tl))
        r['muted'] = dict(mp4=mp, sha256=DM.sha(mp), media=QC.media_checks(mp, tl, tier['width'], tier['height']), audio=QC.audio_checks(mix['mix_muted'], audio, tl['duration'], declared_gap=gap))
    return r
def look_windows(ep, tl, fps=30, snap_s=0.5):
    """Scene looks (scene-local seconds) -> [(f0, f1, look)] global frames; each edge snaps to the nearest cut (shot start)
    within snap_s, so a look starts and ends on a cut."""
    cuts = sorted({int(round(s['start'] * fps)) for s in tl['shots']} | {tl['frames']})
    def snap(f):
        c = min(cuts, key=lambda x: abs(x - f)); return c if abs(c - f) <= snap_s * fps else f
    out = []
    for sc in ep['scenes']:
        if not sc.get('looks'): continue
        f0s = next(x for x in tl['scenes'] if x['id'] == sc['id'])['frames']
        for lk in sc['looks']:
            a = snap(f0s[0] + int(round(lk['start'] * fps))); b = snap(f0s[0] + int(round(lk['end'] * fps))) - 1
            a, b = max(a, f0s[0]), min(b, f0s[1])
            if b >= a: out.append((a, b, lk['look']))
    return out
def contact_sheet(E, tier_name, out_png):
    from PIL import Image, ImageDraw, ImageFont
    tl = jload(E.p('plan', f'MC01_STAGE6_{E.ep["episode_id"]}_Timeline.json')); picks = []
    for s in tl['shots']:
        sc = next(x for x in tl['scenes'] if x['id'] == s['scene']); g = int(round((s['start'] + s['end']) / 2 * 30)); picks.append((g, f"{s['id']} {s['preset']}", sc))
    F = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-SemiBold.otf', 15); cols = 8; w, h = 180, 320; rows = (len(picks) + cols - 1) // cols
    im = Image.new('RGB', (cols * (w + 8) + 8, rows * (h + 30) + 8), (243, 238, 230)); d = ImageDraw.Draw(im)
    for i, (g, lab, sc) in enumerate(picks):
        x, y = 8 + (i % cols) * (w + 8), 8 + (i // cols) * (h + 30); fr = Image.open(E.p('renders', tier_name, sc['id'], f"f{g - sc['frames'][0]:04d}.png")).convert('RGB').resize((w, h))
        im.paste(fr, (x, y)); d.text((x, y + h + 4), f'{g / 30:5.1f}s {lab}'[:26], font=F, fill=(30, 34, 38))
    im.save(out_png); return out_png
def s_preview(E):
    import stage6_episode_planner as EPL
    out = E.p('previews', f'MC01_STAGE6_{E.ep["episode_id"]}_Preview.mp4')
    r = build_media(E, 'A', EPL.WORD_OK, out); r['contact_sheet'] = contact_sheet(E, 'A', E.p('previews', f'MC01_STAGE6_{E.ep["episode_id"]}_ContactSheet.png'))
    jdump(r, E.p('qc', 'preview_qc.json'))
    if not r['media']['PASS']: raise StageFail(f'preview media QC failed: {json.dumps({k: v for k, v in r["media"].items() if k != "probe"})}')
    if not r['audio']['PASS']: raise StageFail(f'preview audio QC failed: {r["audio"]}')
    if r.get('muted') and not (r['muted']['media']['PASS'] and r['muted']['audio']['PASS']): raise StageFail(f"muted copy QC failed: {json.dumps({k: r['muted'][k] for k in ('audio',)})}")
    if not r['captions']['PASS']: raise StageFail(f'preview caption QC failed: {json.dumps({k: r["captions"][k] for k in ("markup_errors", "lines_too_wide", "text_matches_narration", "face_overlap_remaining", "face_overlap_groups")})}')
    return dict(mp4=out, sha256=r['sha256'], captions_word_timed=r['captions']['all_word_timed'], audio=r['audio'], media_pass=r['media']['PASS'], muted=r.get('muted'))
def k_review(E): return DM.key('review', E.st['stages']['PREVIEW_RENDER']['key'], files=[E.p('approvals', 'preview_approved.json')])
def s_review(E):
    if E.ep['approvals'].get('fixture') or not E.ep['approvals']['script_approved'] or not E.ep['approvals']['narration_real']:
        raise GateStop('PREVIEW_REVIEW blocked: engineering fixture / unapproved script / synthetic narration cannot be accepted. Supply the approved script and real narration as a new episode.')
    ap = E.p('approvals', 'preview_approved.json')
    if not os.path.exists(ap): raise GateStop(f'AWAITING USER REVIEW of {E.out("PREVIEW_RENDER")["mp4"]}: write approvals/preview_approved.json {{"preview_sha256": "...", "approved_by": "user"}}')
    a = jload(ap)
    if a.get('preview_sha256') != E.out('PREVIEW_RENDER')['sha256']: raise GateStop('approval refers to a different preview (sha mismatch): review the current preview')
    return dict(approved_by=a.get('approved_by'), preview_sha256=a['preview_sha256'])
def k_final(E): return DM.key('final', E.st['stages']['PREVIEW_REVIEW']['key'], E.ep['render']['final'])
def s_final(E):
    import stage6_render_manager as RM
    tl = jload(E.p('plan', f'MC01_STAGE6_{E.ep["episode_id"]}_Timeline.json')); tier = _tier(E, 'B')
    for s in tl['scenes']: RM.run_scene(s['blend'], E.p('renders', 'B', s['id']), tier, s['frames'][1] - s['frames'][0] + 1, E.p('logs', f'render_B_{s["id"]}.log'),
                                        content_key=jload(E.p('scenes', s['id'], f"{s['id']}_compile.json")).get('content_key'))
    return dict(tier=tier, frames=tl['frames'])
def k_avfinal(E): return DM.key('avfinal', E.st['stages']['FINAL_RENDER']['key'], E.ep['captions'], E.ep['audio'])
def s_avfinal(E):
    AR = jload(E.p('plan', 'anchor_report.json'))
    if AR['unverified']: raise StageFail(f'final release refused: mandatory anchors unverified {[(a["phrase"], a["word"], a["confidence"]) for a in AR["unverified"]]} — supply corrections')
    accepted = {'aligned-validated', 'manual'}                                   # final word captions: real-voice validated or manual only
    out = E.p('final', f'MC01_STAGE6_{E.ep["episode_id"]}_Final.mp4'); r = build_media(E, 'B', accepted, out, final=True); jdump(r, E.p('qc', 'final_media.json'))
    return dict(mp4=out, sha256=r['sha256'], captions_word_timed=r['captions']['all_word_timed'])
def k_fqc(E): return DM.key('fqc', E.st['stages']['AUDIO_CAPTION_ASSEMBLY']['key'])
def s_fqc(E):
    r = jload(E.p('qc', 'final_media.json')); v = DM.verify_all(); pk = verify_packages(E); ok = r['media']['PASS'] and r['audio']['PASS'] and r['captions']['PASS'] and r['captions']['all_word_timed'] and v['PASS'] and all(x['PASS'] for x in pk.values())
    jdump(dict(r, assets=v['frozen'], PASS=ok), E.p('qc', 'final_qc.json'))
    if not ok: raise StageFail('final QC failed (see qc/final_qc.json)')
    return dict(PASS=True)
def k_deliver(E): return DM.key('deliver', E.st['stages']['FINAL_QC']['key'])
def s_deliver(E): return dict(ready=True, note='DELIVERY_READY: stop for final user approval; nothing is published')
IMPL = dict(INPUT_VALIDATION=(k_input, s_input), ASSET_RESOLUTION=(k_assets, s_assets), NARRATION_ALIGNMENT=(k_align, s_align), STORY_PLANNING=(k_story, s_story),
            SCENE_ASSEMBLY=(k_assembly, s_assembly), ANIMATION_COMPILATION=(k_compile, s_compile), CAMERA_VALIDATION=(k_camera, s_camera), TECHNICAL_QC=(k_tqc, s_tqc),
            PREVIEW_RENDER=(k_preview, s_preview), PREVIEW_REVIEW=(k_review, s_review), FINAL_RENDER=(k_final, s_final), AUDIO_CAPTION_ASSEMBLY=(k_avfinal, s_avfinal),
            FINAL_QC=(k_fqc, s_fqc), DELIVERY_READY=(k_deliver, s_deliver))
def run(d, until=None):
    E = Episode(d)
    for name in STAGES:
        kf, fn = IMPL[name]; key = kf(E); rec = E.st['stages'].get(name, {})
        if rec.get('status') == 'done' and rec.get('key') == key: print(f'[skip] {name} (unchanged)'); continue
        t = time.time(); print(f'[run ] {name}', flush=True)
        E.st['stages'][name] = dict(status='running', key=key, started=time.strftime('%Y-%m-%dT%H:%M:%S')); E.save()
        try: res = fn(E)
        except GateStop as g:
            E.st['stages'][name] = dict(status='blocked', key=key, reason=str(g)); E.st['status'] = f'STOPPED_AT_{name}'; E.save(); print(f'[gate] {name}: {g}'); return 2
        except Exception as e:
            E.st['stages'][name] = dict(status='failed', key=key, error=str(e)[:800], trace=traceback.format_exc()[-1500:]); E.st['status'] = f'FAILED_AT_{name}'; E.save()
            print(f'[FAIL] {name}: {e}'); return 1
        E.st['stages'][name] = dict(status='done', key=key, seconds=round(time.time() - t, 1), result=res, finished=time.strftime('%Y-%m-%dT%H:%M:%S'))
        E.st['status'] = f'DONE_{name}'; E.save(); print(f'[done] {name} {round(time.time() - t, 1)}s', flush=True)
        if until and name == until: return 0
    return 0
# ------------------------------------------------------------------ Blender-side subcommands (run in their own process)
def _staging(d, env):
    import stage6_scene_assembler as SA
    r = SA.staging(env, f'{d}/scenes/staging'); jdump(r, f'{d}/scenes/staging/ENV_{env}_staging.json')
def _looksig(d, env):
    import stage6_scene_assembler as SA
    jdump(SA.staged_look_signature(f'{d}/scenes/staging/ENV_{env}_staged.blend', env), f'{d}/scenes/staging/ENV_{env}_looksig.json')
def _compile(d, sid):
    import stage6_scene_assembler as SA
    P = jload(f'{d}/plan/{sid}/scene_plan.json'); env = jload(f'{d}/plan/{sid}/env.json'); SA.compile_scene(P, env, f'{d}/scenes/{sid}', f'{d}/plan/{sid}/timing.json')
if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'run':
        u = sys.argv[sys.argv.index('--until') + 1] if '--until' in sys.argv else None; sys.exit(run(sys.argv[2], u))
    if cmd == 'status':
        st = jload(f'{sys.argv[2]}/state.json'); print(st.get('status'))
        for n in STAGES: r = st['stages'].get(n, {}); print(f'  {n:24s} {r.get("status", "-"):8s} {r.get("seconds", "")} {r.get("error", r.get("reason", ""))[:140]}')
    if cmd == '_staging': _staging(sys.argv[2], sys.argv[3])
    if cmd == '_looksig': _looksig(sys.argv[2], sys.argv[3])
    if cmd == '_compile': _compile(sys.argv[2], sys.argv[3])

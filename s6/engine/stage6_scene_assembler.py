# MC_01 Stage 6 — Module D: multi-scene environment assembly.
#  Environments are resolved by name through stage6_environments (registry of approved, hash-locked packages); the Warm Studio gym and
#  office resolve to the same files, code and settings as before.
#  * staging(): episode-local copies of the LOCKED environment package scenes, textures relinked to the package's packaged textures
#    (RELINK_TEXTURES.md), every image verified to resolve. The release itself is never written.
#  * blocking(): Stage 5 spatial blocking + path generator (accepted loco/IK underneath) per scene, episode-local marks validated.
#  * scene_plan(): Stage 5 make_plan generalised for episode scenes (any env, optional stimulus, no door-exit rule) + prop inserts.
#  * compile_scene(): Stage 5 compile sequence with the styled environment collection appended from the staged release scene and the
#    release's own lighting/compositor code (stage5_1_lighting_profiles.apply) driven by the locked style profile.
# One scene = one continuous take played 1:1 (no hidden relocation). Scenes are joined only by declared hard cuts.
import os, sys, json, math, copy, hashlib, shutil, importlib.util
W = '/home/claude/work'; ENGINE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [ENGINE, f'{W}/s5', f'{W}/s41', f'{W}/s2', f'{W}/stage1_approved', f'{W}/s3b']
import stage6_dependency_manager as DM, stage6_environments as ENVS, stage6_framing as FRAME
FPS = 30
def env_json(name): return ENVS.env_json(name)
def _asset_type(env_name, asset_id): return ENVS.asset(env_name, asset_id)['type']
def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m
# ------------------------------------------------------------------ staging (Blender)
def staging(env_name, out_dir):
    import bpy
    R = ENVS.get(env_name); src = R['scene']; os.makedirs(out_dir, exist_ok=True); dst = f'{out_dir}/ENV_{env_name}_staged.blend'
    src_sha = DM.sha(src)
    if src_sha != R['files'][os.path.relpath(src, R['release_dir'])]['sha256']: raise ENVS.EnvError(f'{env_name}: package scene does not match its manifest')
    bpy.ops.wm.open_mainfile(filepath=src)
    idx = {}
    for d in R['texture_dirs']:
        for f in os.listdir(d): idx[f] = f'{d}/{f}'
    rel, kept, missing = [], [], []
    for im in bpy.data.images:
        if not im.filepath or im.packed_file: continue
        p = bpy.path.abspath(im.filepath); b = os.path.basename(p)
        if '/MC01_v3/' in p:                                   # protected character master textures: referenced in place (read-only)
            (kept if os.path.exists(p) else missing).append(p); continue
        if b in idx: im.filepath = idx[b]; rel.append(b)
        else: missing.append(p)
    for im in bpy.data.images:
        if im.filepath and not im.packed_file and not os.path.exists(bpy.path.abspath(im.filepath)): missing.append(im.filepath)
    bpy.ops.wm.save_as_mainfile(filepath=dst, copy=True)        # copy=True: the open file stays the release scene; nothing saved over it
    assert DM.sha(src) == src_sha, 'release scene changed during staging'
    return dict(env=env_name, release_scene=os.path.relpath(src, R['release_dir']), release_sha256=src_sha, staged=dst, staged_sha256=DM.sha(dst), relinked=len(rel),
                character_textures_in_place=len(kept), missing=sorted(set(missing)), PASS=not missing)
# ------------------------------------------------------------------ blocking (pure python; path generator runs the accepted loco tools)
def blocking(scene, P41, L, out_dir):
    import stage5_spatial_blocking as SB, stage5_path_generator as G
    env = copy.deepcopy(env_json(scene['environment'])); os.makedirs(out_dir, exist_ok=True)
    for k, v in scene.get('marks', {}).items():                 # episode-local marks: must be on walkable floor
        if not any(G.inside_poly(v[:2], poly) for poly in env['walkable']): raise ValueError(f'{scene["id"]}: mark {k} {v} is not on walkable floor')
        env['marks'][k] = list(v)
    sid = scene['id']; pp = f'{out_dir}/{sid}_plan41.json'; tp = f'{out_dir}/{sid}_timing.json'
    json.dump(P41, open(pp, 'w'), indent=1, sort_keys=True); json.dump(L, open(tp, 'w'), indent=1)
    st = dict(environment=scene['environment'], performance_plan=pp, timing=tp, start_mark=scene['start']['mark'], start_heading=scene['start']['heading'],
              legs=[dict(l, via=l.get('via', [])) for l in scene['legs']])
    if scene.get('stimulus'): st['stimulus'] = scene['stimulus']
    min_take = max(17.7, round(L['duration'] + scene.get('take_preroll_s', 0.0) + 0.05, 2))   # raised only when the scene outlasts the approved take (extra = standing settle); O36 pre-roll counts
    G.LIMITS['min_take_s'] = min_take                                    # runtime parameter only; the approved file is unchanged
    pc, notes = SB.plan_blocking({'stories': {sid: st}}, sid, env); pc['_min_take_s'] = min_take
    bj = f'{out_dir}/{sid}_blocking.json'
    if os.path.exists(bj):
        old = json.load(open(bj))
        if old.get('_path_config_sha') == DM.sha_obj(pc) and os.path.exists(old.get('blend', '')) and old.get('_take_sha') == DM.sha(old['blend']):
            old['_cache'] = 'reused'; old['stimulus'] = SB.stimulus_check(env, st, old, pc); old['notes'] = notes
            json.dump(old, open(bj, 'w'), indent=1); return old, env
    res, plan = G.run(pc, out_dir, dict(walkable=env['walkable'], obstacles=env['obstacles']), pc['name'])
    if plan:
        lg = plan['legs']; pl = json.load(open(f'{out_dir}/{pc["name"]}_plan.json'))['per_frame']
        f0 = int(round(lg[0]['stopped_at'] * FPS)); res['stop_world_leg0'] = G.to_world(pl[f0]['root'], pc['start'], pc['start_heading'])
        res['heading_leg0_deg'] = G.wrapd(pc['start_heading'] + pl[f0]['yaw']); res['stimulus'] = SB.stimulus_check(env, st, res, pc)
        res['legs_timing'] = [dict(start=round(l['stop_start'], 3), stopped_at=round(l['stopped_at'], 3), end_t=round(l['end_t'], 3)) for l in lg]
    res['notes'] = notes; res['_path_config_sha'] = DM.sha_obj(pc); res['_take_sha'] = DM.sha(res['blend']) if res.get('blend') and os.path.exists(res['blend']) else None
    json.dump(res, open(f'{out_dir}/{sid}_blocking.json', 'w'), indent=1)
    return res, env
# ------------------------------------------------------------------ scene plan (Stage 5 make_plan, generalised)
def scene_plan(scene, P41, B, env, L, staged_blend):
    import stage5_camera_integration as CI
    dur = round(L['duration'], 3); NF = int(round(dur * FPS))
    if B['status'] != 'PASS': raise ValueError(f'{scene["id"]}: blocking take failed {B.get("fails")}')
    PF = int(round(scene.get('take_preroll_s', 0.0) * FPS))            # O36 (owner exception): the scene opens PF frames into its take (hidden standing start)
    if B['frames'] < NF + PF: raise ValueError(f'{scene["id"]}: take has {B["frames"]} frames, scene needs {NF} + pre-roll {PF}')
    P = copy.deepcopy(P41); P['schema'] = 'stage5_scene_plan/1'; P['engine_version'] = '4.1+stage5+stage6'; P['duration'] = dur; P['frames'] = NF
    P['locomotion'] = dict(action='Loco_IK', take=dict(blend=B['blend'], sha256=DM.sha(B['blend']), status=B['status'], frames=B['frames'], start=B['config']['start'],
                           start_heading=B['config']['start_heading']), timeline=[dict(clip='S5_TAKE', out=[0, NF], mode='play', loco=[PF, PF + NF])])
    last = P['face']['segments'][-1]; last['hold'] = round(max(0.0, dur - last['t'] - last['onset_s']), 3)
    P['props'] = []
    if scene.get('stimulus'):
        st = scene['stimulus']; pr = next(p for p in env['props'] if p['id'] == st['prop']); sx, sy, sz = st.get('point') or pr['anchors'][st['anchor']]   # episode aim point (env untouched)
        hd = B['heading_leg0_deg']; stop = B['stop_world_leg0']; az = (math.degrees(math.atan2(sx - stop[0], -(sy - stop[1]))) - hd + 180) % 360 - 180
        prm = ENVS.asset(scene['environment'], pr['asset'])['params']
        P['props'].append(dict(id=pr['id'], type='sign', object_kind='sign' if pr.get('text') else 'object', text=(pr.get('text') or {}).get('lines', []), anchor='env', azimuth_deg=round(az, 2),
                               distance=round(math.dist(stop, (sx, sy)), 3), height=sz, cap_height_m=(pr.get('text') or {}).get('cap_height_m', 0.2), _world=[sx, sy, sz],
                               size=[prm.get('width', 1.0), prm.get('height', 1.0)]))
    door = next((p for p in env['props'] if _asset_type(scene['environment'], p['asset']) == 'door'), None)
    St2 = dict(viewpoints=scene['viewpoints'], establishing_viewpoint=scene.get('establishing_viewpoint'), follow_viewpoint=scene.get('follow_viewpoint'),
               exit_viewpoint=scene.get('follow_viewpoint'), door_point=scene.get('door_point') or ([*door['anchors']['threshold'][:2], 1.0] if door else [*B['config']['start'], 1.0]),
               stimulus_prop=(scene.get('stimulus') or {}).get('prop'))
    shots = CI.plan_shots(P41, dict(B, segments=B['segments']), St2, FPS, dur)
    merged = []                                                          # editing rule: no unmotivated cut between identical character framings
    for s_ in shots:
        if merged and s_['preset'] == merged[-1]['preset'] and s_['preset'] in ('waist_up', 'medium_full', 'medium_closeup', 'full_body_wide'):
            merged[-1]['end'] = s_['end']; merged[-1]['why'] = merged[-1].get('why', '') + ' + merged (same framing)'; continue
        merged.append(s_)
    shots = merged
    for i, s_ in enumerate(shots): s_['id'] = f'S{i:02d}'
    for s_ in shots:
        if s_['preset'] == 'env_establishing': s_['why'] = f"establishing: the {scene['environment']}, {scene['transition_in'].replace('_', ' ')}"
    P['camera'] = dict(width=540, height=960, shots=shots, resolved=False)
    P['environment'] = dict(name=scene['environment'], blend=staged_blend, json_sha256=DM.sha_obj(env))
    P['blocking'] = dict(legs=B['legs_timing'], notes=B['notes'], stimulus=B.get('stimulus'))
    P['stage6'] = dict(scene=scene['id'], transition_in=scene['transition_in'], episode_offset_s=L['episode_offset_s'], phrases=L['scene_phrases'],
                       inserts=[dict(i, local_phrase=i['phrase'] - L['scene_phrases'][0]) for i in scene.get('inserts', [])], viewpoints=scene['viewpoints'])
    if PF: P['stage6']['take_preroll_frames'] = PF
    return P
_SCHEMA5 = None
def schema6():
    global _SCHEMA5
    import stage5_scene_compiler as SC5
    if _SCHEMA5 is None: _SCHEMA5 = SC5.schema5
    s = _SCHEMA5(); s['$id'] = 'stage6_scene_plan/1'; s['properties']['camera']['properties']['shots']['items']['properties']['preset']['enum'] += ['prop_insert']
    s['properties']['stage6'] = {'type': 'object', 'required': ['scene', 'transition_in', 'episode_offset_s']}; s['required'] = s['required'] + ['stage6']
    import stage6_directed as DIR                                       # approved library expressions (D-056) are valid ids too; frozen schema file untouched
    lib = sorted(DIR.library_expressions())
    ex = s['properties']['face']['properties']['segments']['items']['properties']['expr']
    if lib and 'pattern' in ex: ex['anyOf'] = [{'pattern': ex.pop('pattern')}, {'enum': lib}]
    return s
def ensure_library():
    """approved asset-library expressions (D-056) merged into the in-memory Stage 3B tables (files untouched); idempotent."""
    import stage4_animation_compiler as C41, stage5_scene_compiler as SC5, stage6_directed as DIR
    return DIR.install_expressions(DIR.library_expressions(), [C41, SC5])
MAX_PREROLL_F = 180                                                 # 6 s
def validate6(P):
    import jsonschema, stage5_scene_compiler as SC5
    ensure_library()
    jsonschema.validate(P, schema6())
    orig = _SCHEMA5; SC5.schema5 = schema6                        # Stage 5 semantic checks, with the Stage 6 schema (runtime only)
    PF = P.get('stage6', {}).get('take_preroll_frames', 0); tl = P['locomotion']['timeline']
    if PF:                                                         # O36 (owner exception 2026-12-21): a scene may open PF frames into its continuous take,
        if not (0 < PF <= MAX_PREROLL_F) or len(tl) != 1 or tl[0]['mode'] != 'play' or tl[0]['out'] != [0, P['frames']] or tl[0]['loco'] != [PF, PF + P['frames']]:
            raise ValueError(f'take pre-roll must be one 1:1 play segment starting at take frame {PF} (<= {MAX_PREROLL_F})')   # hiding only its approved standing start
        P5 = copy.deepcopy(P); P5['locomotion']['timeline'][0]['loco'] = [0, P['frames']]   # every other Stage 5 check unchanged
    else: P5 = P
    try: SC5.validate5(P5)
    finally: SC5.schema5 = orig
    return True
# ------------------------------------------------------------------ prop inserts (runtime camera extension, approved files unchanged)
def insert_cams(P, env, states):
    import stage5_camera_integration as CI, stage4_camera_system as CAM
    out = {}
    todo = [(i, None) for i in P['stage6']['inserts']] + [(i, (i['t0'], i['t1'])) for i in P['stage6'].get('directed_inserts', [])]
    for ins, win in todo:
        if win: t0, t1 = win                                              # directed shot list: the storyboard's exact window
        else:
            ph = json.load(open(P['_timing_path']))['phrases'][ins['local_phrase']]
            t0 = max(0.0, ph['start'] - 0.15); t1 = min(P['duration'], ph['end'] + 0.35)
        pr = next(p for p in env['props'] if p['id'] == ins['prop']); A = pr['anchors'][ins['anchor']]
        frm = ins.get('from') or [A[0], A[1] - 1.6, A[2] + 0.55]; fr = ins.get('framing_m', 1.2)
        d = math.dist(frm, A); lens = max(18.0, min(85.0, (CAM.SENSOR_H / 2) * d / (fr / 2)))
        c = dict(loc=tuple(frm), target=tuple(A), lens=lens, span=fr, dist=d); ign = (ins['prop'],) + ((pr['host'],) if pr.get('host') else ()); why = CI.valid(c, [tuple(A)], ign)   # a prop ON a desk is seen over it, not through it
        if why: c, note = CI.constrain(c, [tuple(A)], ign)
        else: note = 'valid'
        out[ins['prop'] + (f'@{ins["id"]}' if win else f'@{ins["local_phrase"]}')] = dict(t0=round(t0, 3), t1=round(t1, 3), cam=c, note=note, prop=ins['prop'], anchor=A, directed=bool(win))
    return out
def apply_inserts(P, cams, states, env):
    """after the 4.1 readability resolver: split shots for each insert window, keep the insert only if no readability-critical
    (non-neutral, non-transitional) expression needs his face inside it; replace those frames' cameras."""
    import stage4_camera_system as CAM
    RD = json.load(open(f'{W}/s41/stage4_planner_rules.json'))['readability']; log = []
    for k, v in insert_cams(P, env, states).items():
        crit = [s for s in P['face']['segments'] if s['expr'] != 'EXP_01_NEUTRAL' and s['hold'] >= RD['transitional_hold_s']
                and s['t'] + s['onset_s'] < v['t1'] and s['t'] + s['onset_s'] + s['hold'] > v['t0']]
        if crit or str(v['note']).startswith('UNRESOLVED'):
            log.append(dict(insert=k, kept=False, why=('face-critical expression ' + crit[0]['expr']) if crit else v['note'])); continue
        sh = P['camera']['shots']; new = []
        for s in sh:                                                      # snap to an existing cut rather than leave a sliver (< 0.5 s) shot
            if v.get('directed'): break                                   # directed windows are frame-exact by construction
            if s['start'] < v['t0'] < s['end'] and v['t0'] - s['start'] < 0.5: v['t0'] = s['start']
            if s['start'] < v['t1'] < s['end'] and s['end'] - v['t1'] < 0.5: v['t1'] = s['end']
        for s in sh:
            if s['end'] <= v['t0'] or s['start'] >= v['t1']: new.append(s); continue
            if s['start'] < v['t0']: new.append(dict(s, end=v['t0']))
            if s['end'] > v['t1']: new.append(dict(s, start=v['t1']))
        new.append(dict(preset='prop_insert', start=v['t0'], end=v['t1'], beat=next(s['beat'] for s in sh if s['start'] <= v['t0'] < s['end']), why=f'object insert: {v["prop"]}', prop=v['prop']))
        new.sort(key=lambda s: s['start']); new = [s for s in new if s['end'] - s['start'] > 1e-6]
        for i, s in enumerate(new): s['id'] = f'S{i:02d}'
        P['camera']['shots'] = new; sid = next(s['id'] for s in new if s['preset'] == 'prop_insert' and abs(s['start'] - v['t0']) < 1e-6)
        f0, f1 = int(round(v['t0'] * FPS)), min(len(cams), int(round(v['t1'] * FPS)))
        for f in range(f0, f1): cams[f] = dict(v['cam'], shot=sid, preset='prop_insert', face_px=0, facing_deg=None)
        for f, c in enumerate(cams):                                     # re-label shot ids after the split (same rounding as Stage 5: int(round(t*fps)))
            s = next((x for x in new if int(round(x['start'] * FPS)) <= f < int(round(x['end'] * FPS))), new[-1]); c['shot'] = s['id']
        log.append(dict(insert=k, kept=True, shot=sid, frames=[f0, f1 - 1], note=v['note']))
    import re as _re
    ins_frames = {f for l in log if l.get('kept') for f in range(l['frames'][0], l['frames'][1] + 1)}
    keep = []
    for e in P['camera'].get('environment_log', []):
        m = _re.search(r'at frame (\d+)', e.get('note', ''))
        if m and int(m.group(1)) in ins_frames: continue                 # superseded: those frames belong to a validated insert now
        keep.append(e)
    P['camera']['environment_log'] = keep; P['camera']['inserts_log'] = log; return cams
# ------------------------------------------------------------------ fingerprint (same algorithm as the Stage 5.1 look-dev check)
def char_fingerprint():
    import bpy
    h = hashlib.sha256(); arm = bpy.data.objects['Joe_Rig']
    for o in sorted([o for o in bpy.data.objects if o.parent == arm], key=lambda o: o.name):
        h.update(o.name.encode()); h.update(str(len(o.data.vertices)).encode()); h.update(repr([round(v, 5) for v in o.data.vertices[0].co]).encode())
        for m in o.data.materials:
            h.update(m.name.encode())
            for n in sorted(m.node_tree.nodes, key=lambda n: n.name):
                h.update(n.bl_idname.encode())
                for i in n.inputs:
                    if hasattr(i, 'default_value'):
                        try: h.update(repr([round(x, 5) for x in i.default_value]).encode())
                        except TypeError: h.update(repr(round(i.default_value, 5) if isinstance(i.default_value, float) else i.default_value).encode())
                if n.bl_idname == 'ShaderNodeTexImage' and n.image: h.update((os.path.realpath(bpy.path.abspath(n.image.filepath)) if n.image.filepath else n.image.name).encode())
    return h.hexdigest()
def look_signature(sc, material_prefix='S51_'):
    """render/lighting state that must equal the locked release scene (camera/character excluded)."""
    import bpy
    L = sorted((o.name, o.data.type, round(o.data.energy, 4), [round(x, 4) for x in o.data.color], [round(x, 3) for x in o.location]) for o in bpy.data.objects if o.type == 'LIGHT')
    w = sc.world.node_tree.nodes['Background']; e = sc.eevee; v = sc.view_settings
    return dict(lights=L, world=[[round(x, 4) for x in w.inputs['Color'].default_value], round(w.inputs['Strength'].default_value, 4)], engine=sc.render.engine,
                eevee=[e.taa_render_samples, e.use_shadows, e.shadow_ray_count, e.shadow_step_count, e.use_fast_gi], view=[v.view_transform, v.look, round(v.exposure, 3), round(v.gamma, 3)],
                compositor=bool(sc.compositing_node_group), env_materials=sorted({m.name.split('.')[0] for o in bpy.data.objects if o.type == 'MESH' and o.parent is None for m in o.data.materials if m and m.name.startswith(material_prefix)}))
import contextlib
@contextlib.contextmanager
def carry_pose_at_heading_0():
    """The approved Stage 2 carry pose (s2_rig.Rig.arm_carry) lowers the arms about the WORLD Y axis, which is only correct when the
    armature object faces heading 0 (as in the approved v3_ik.blend). Stage 6 walking takes rotate Joe_Rig by the scene's start heading
    (EP001/EP_BENCH: 90 and 172 deg), which turned "arms down" into arms raised towards the rest pose. Build the Rig (carry_q + axes, both
    bone-local) with the object rotation temporarily removed, so every scene gets the heading-0 local quaternions. Frozen s2/s41 files are
    not edited: only the Rig the frozen body compiler constructs is wrapped, for the duration of this call."""
    import bpy, s2_rig
    from mathutils import Matrix
    base = s2_rig.Rig
    class RigAtHeading0(base):
        def __init__(self, arm):
            mw = arm.matrix_world.copy()
            arm.matrix_world = Matrix.LocRotScale(mw.to_translation(), None, mw.to_scale()); bpy.context.view_layer.update()
            try: super().__init__(arm)
            finally: arm.matrix_world = mw; bpy.context.view_layer.update()
    s2_rig.Rig = RigAtHeading0
    try: yield
    finally: s2_rig.Rig = base
def compile_scene(P, env, OUT, timing_path):
    import bpy
    from mathutils import Matrix, Vector, Quaternion
    import stage4_animation_compiler as C41, stage5_camera_integration as CI, stage4_camera_system as CAM
    R = ENVS.get(P['environment']['name']); STYLE = ENVS.style(P['environment']['name'])
    _load('stage5_1_material_library', f'{R["look_code_dir"]}/stage5_1_material_library.py')
    LP = _load('stage5_1_lighting_profiles', f'{R["look_code_dir"]}/stage5_1_lighting_profiles.py')   # release code; its sibling material library loads from code/
    os.makedirs(OUT, exist_ok=True); sid = P['stage6']['scene']; P['_timing_path'] = timing_path; ensure_library()
    validate6(P)
    C41.LOCO_BLEND = P['locomotion']['take']['blend']
    import stage6_idle as IDLE; idle = P['stage6'].get('idle')                    # owner 2026-12-23: the library idle carries his arms while he stands
    with carry_pose_at_heading_0(), IDLE.arm_layer(idle, P): body = C41.body_frames(P, f'{OUT}/{sid}_body_v2{IDLE.cache_tag(idle)}.pkl')   # v2: cache built with the heading-independent carry pose
    hold, pad, hold_rep = P['stage6'].get('hold_pose'), None, None
    import stage6_hands as HANDS; HP = P['stage6'].get('hands') or {}; CHAR = HANDS.rig_file(P, C41.CAND)   # O23: MC_01 v3.1 (hands) when the scene names it
    if hold:                                                             # O13: held library pose (sit/lie) built from his idle; bone matrices only
        import stage6_pose_hold as PH
        bpy.ops.wm.open_mainfile(filepath=CHAR); rest = {b.name: dict(head=list(b.head_local), tail=list(b.tail_local), parent=b.parent.name if b.parent else None) for b in bpy.data.objects['Joe_Rig'].data.bones if b.name in body['mats'][0]}   # body bones only (v3.1 fingers are posed by stage6_hands)
        bpy.ops.wm.open_mainfile(filepath=P['locomotion']['take']['blend']); M0 = [list(r) for r in bpy.data.objects['Joe_Rig'].matrix_world]
        body, pad, hold_rep = PH.apply(body, hold, M0, rest, FPS)
        if hold.get('lock_arms'): body = dict(body, mats=HANDS.lock_arms(body['mats']))   # O23 finger grip: arms keep their frame-0 pose on the torso
    dance, dtrack, dance_rep = P['stage6'].get('dance'), None, None
    if dance:                                                            # O29: an approved dance clip fills the scene's last frames (bone matrices only)
        import stage6_dance as DANCE
        bpy.ops.wm.open_mainfile(filepath=P['locomotion']['take']['blend']); M0 = [list(r) for r in bpy.data.objects['Joe_Rig'].matrix_world]
        bpy.ops.wm.open_mainfile(filepath=CHAR)
        body, dtrack, dance_rep = DANCE.apply(body, dance, bpy.data.objects['Joe_Rig'], P['frames'], math.radians(P['locomotion']['take']['start_heading']), M0)
    CI.set_environment(PH.refine_host(env, hold) if hold else env, P['stage6']['viewpoints']); CI.install()   # O13: Joe on the bed/sofa: camera checks use the host's measured profile
    RU = json.load(open(f'{W}/s41/stage4_planner_rules.json'))
    gw = [(p['t'], p['t'] + C41.P2['presets'][p['preset']]['length']) for p in P['body']['placements']]
    shots, rep = CAM.resolve(P['camera']['shots'], body['states'], P['props'], FPS, P['face']['segments'], RU['readability'], RU['min_shot_s'], gw)
    P['camera']['shots'] = shots; P['camera']['resolved'] = True; P['camera']['readability'] = rep
    cams = CI.solve5(shots, body['states'], P['props'], FPS); P['camera']['environment_log'] = list(CI.LOG)
    if hold and hold.get('camera'): cams, P['camera']['hold_camera_log'] = PH.hold_cameras(cams, body['states'], hold, CI, CAM)   # O13: raised camera over a held pose
    cams = apply_inserts(P, cams, body['states'], env); P.pop('_timing_path'); validate6(P)   # (apply_inserts also prunes superseded env-log entries)
    faces, finfo, blinks = C41.face_frames(P); NF = P['frames']
    import stage6_sleep as SLEEP; sleep_frames = SLEEP.apply(P, faces, finfo, FPS)   # O17: a sleeping Joe keeps his eyes closed
    bpy.ops.wm.open_mainfile(filepath=P['locomotion']['take']['blend']); M_take = [list(r) for r in bpy.data.objects['Joe_Rig'].matrix_world]
    blend = f'{OUT}/{sid}.blend'
    bpy.ops.wm.open_mainfile(filepath=CHAR); tex_rep = HANDS.relink_textures() if CHAR != C41.CAND else None
    bpy.ops.wm.save_as_mainfile(filepath=blend, copy=True, relative_remap=True)   # candidate read-only; texture paths remapped
    bpy.ops.wm.open_mainfile(filepath=blend); sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start, sc.frame_end = 0, NF - 1
    fp0 = char_fingerprint()
    arm = bpy.data.objects['Joe_Rig']; arm.matrix_world = Matrix(M_take)
    with bpy.data.libraries.load(P['environment']['blend'], link=False) as (src, dst): dst.collections = [R['collection']]
    sc.collection.children.link(dst.collections[0])
    placed_rep = []
    if P['stage6'].get('placed_props'):                                  # C3: asset-library props join the environment collection (lit like it)
        import stage6_library as LIBP
        placed_rep = LIBP.append_into_scene(P['stage6']['placed_props'], dst.collections[0])
    screen_rep = []
    if P['stage6'].get('screen'):                                        # C2: screen graphics on the set's display surface
        import stage6_screen as SCR
        screen_rep = SCR.build_in_scene(P['stage6']['screen'], dst.collections[0], FPS, NF)
    cast_plan = P['stage6'].get('cast_plan') or {}; worn, extras, cast_rep = [], [], dict(wardrobe=None, cast=[])
    if cast_plan:                                                        # O9: library outfit on Joe_Rig, extra characters at marks
        import stage6_cast as CAST
        if cast_plan.get('wardrobe'): worn, cast_rep['wardrobe'] = CAST.apply_wardrobe(cast_plan['wardrobe'], sc, arm)
        for C in cast_plan.get('cast', []):
            nm, xr, r_ = CAST.apply_cast(C, sc, NF, FPS); extras += nm; cast_rep['cast'].append(dict(r_, _rig=xr.name))
    hands_rep, fingers, grips, case, ftrack = None, {}, [], None, dtrack
    if HP.get('rig'):                                                    # O23: fingers with no data hold the library RELAXED pose (= sculpted rest)
        for sd in ('Left', 'Right'): fingers.update(HANDS.hand_pose(HP['rig']['hand_poses'], HP['rig']['default_hand_pose'], sd))
        if idle and not (dance or HP.get('carry')): fingers.update(IDLE.fingers(idle))   # soft idle fingers (a dance or carry drives its own)
        hands_rep = dict(rig=HP['rig']['id'], rig_sha256=HP['rig']['sha256'], textures=tex_rep, finger_bones=len(HANDS.finger_bones(arm)), default_hand_pose=HP['rig']['default_hand_pose'])
    if pad and hold.get('pad_follows_hands'): pad = HANDS.pads_follow_hands(arm, body['mats'], pad)   # O23: the pad rides with the hands
    held = []
    if pad:                                                              # the pose's held prop follows his palms frame by frame
        held, hold_rep['prop_report'] = PH.attach_prop(hold, pad, dst.collections[0], NF)
    if HP.get('carry'):                                                  # O7: carried case (carry layer on the arm + pendulum case)
        import stage6_pose_hold as PH; C = HP['carry']; mats, case_m, hands_rep['carry'] = HANDS.carry_layer(body['mats'], arm, C, FPS); body = dict(body, mats=mats)
        cn, hands_rep['carry']['prop_report'] = PH.attach_prop(dict(prop=C['prop'], prop_file=C['prop_file'], prop_sha256=C['prop_sha256'], prop_collection=C['prop_collection']), case_m, dst.collections[0], NF)
        held = held + cn; case = (bpy.data.objects[f"HOLD_{C['prop']}"], [bpy.data.objects[n] for n in cn])
    arm.animation_data_create(); order = sorted(arm.pose.bones, key=lambda b: len(b.parent_recursive))
    for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
    if case:                                                             # fingers close on the handle at the scene's median hanging angle
        ftrack, hands_rep['carry']['solver'] = HANDS.carry_finger_track(sc, arm, order, body['mats'], fingers, C['side'], HANDS.handle_objects(case[1]), NF)
        grips.append((C['side'], HANDS.handle_objects(case[1])))
    if hold and hold.get('grip') and held:                               # O23: both hands close on the pad (frame 0; arms are locked, so it holds)
        sc.frame_set(0); HANDS.pose_armature(arm, body['mats'][0], order, fingers); pobj = [bpy.data.objects[n] for n in held if bpy.data.objects[n].type == 'MESH']
        hands_rep['hold_grip'] = dict(grip=hold['grip'], solver={})
        for sd in ('Left', 'Right'):
            fp, sv = HANDS.close_fingers(arm, sd, pobj, 'pad', 0.002); fingers.update(fp); hands_rep['hold_grip']['solver'].update(sv); grips.append((sd, pobj))
    for b, q in fingers.items(): arm.pose.bones[b].rotation_quaternion = Quaternion(q)
    act = bpy.data.actions.new(f'S6_{sid}_BODY'); act.use_fake_user = True; arm.animation_data.action = act; J = []; FC = []
    FR_RIG = FRAME.face_rig(arm, bpy.data.objects['Face'], bpy.data.objects['Eyes'])   # face landmarks from the real Face mesh, at rest (read only)
    for f in range(NF):
        fr = body['mats'][f]
        if ftrack:                                                       # O7 carrying hand / O29 dance fingers, per frame (None = the scene's default hands)
            for b, q in (ftrack[f] or fingers).items(): arm.pose.bones[b].rotation_quaternion = Quaternion(q)
        for pb in order:
            if pb.name in fr: pb.matrix = Matrix(fr[pb.name]) @ arm.data.bones[pb.name].matrix_local; pb.scale = (1, 1, 1); bpy.context.view_layer.update()
        for pb in arm.pose.bones: pb.keyframe_insert('rotation_quaternion', frame=f); pb.keyframe_insert('location', frame=f)
        J.append(FRAME.arm_points(arm)); FC.append(FRAME.face_points(arm, FR_RIG))   # baked arm joints + face landmarks (what renders) for the framing gates
    states6 = [dict(body['states'][f], arms=J[f], face=FC[f]) for f in range(NF)]
    cams, P['camera']['framing_log'] = FRAME.refine(cams, states6, P['props'], RU['readability'], CAM.FACE_H)   # owner rule: no limb cut at a joint by the frame edge
    csafe = None
    if P['stage6'].get('caption_box'):                                   # C7 (opt-in): tilt tight shots so the face clears the bottom caption box
        import stage6_caption_safe as CSAFE
        cams, P['camera']['caption_safe_log'] = CSAFE.apply(cams, states6, P['props'], P['stage6']['caption_box'], RU['readability'], CAM.FACE_H)
        csafe = CSAFE.summary(cams[:NF], states6, P['stage6']['caption_box'], P['camera']['caption_safe_log'])
    lid_w = SLEEP.lid_windows(P, FPS); sleep_rep = None
    if lid_w:                                                            # O20: sleep-only lid corrective + eye placement keys (compiled scene only)
        relax = bool(SLEEP.lid_windows(P, FPS, names=SLEEP.lid_relax_exprs()))   # O32: smooth closed lids for lid_relax expressions
        sleep_rep = dict(shapes=SLEEP.add_sleep_shapes(bpy.data.objects['Face'], bpy.data.objects['Eyes'], relax=relax))
    for mn in ('Face', 'Eyes', 'Mouth'):
        key = bpy.data.objects[mn].data.shape_keys; key.animation_data_create(); fa = bpy.data.actions.new(f'S6_{sid}_FACE_' + mn); fa.use_fake_user = True
        key.animation_data.action = fa; names = [kb.name for kb in key.key_blocks[1:]]
        for f, w in enumerate(faces[:NF]):
            for kn in names: kb = key.key_blocks[kn]; kb.value = float(w.get(kn, 0.0)); kb.keyframe_insert('value', frame=f)
    cd = bpy.data.cameras.new(f'S6_{sid}_Cam'); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = CAM.SENSOR_H; cd.clip_start = 0.05
    co = bpy.data.objects.new(f'S6_{sid}_Cam', cd); sc.collection.objects.link(co); sc.camera = co
    for f, c in enumerate(cams[:NF]):
        co.location = c['loc']; co.rotation_euler = (Vector(c['target']) - Vector(c['loc'])).to_track_quat('-Z', 'Y').to_euler(); cd.lens = c['lens']
        co.keyframe_insert('location', frame=f); co.keyframe_insert('rotation_euler', frame=f); cd.keyframe_insert('lens', frame=f)
    for fc in (co.animation_data.action.fcurves if hasattr(co.animation_data.action, 'fcurves') else []):
        for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'          # hard cuts stay hard (no interpolation across a cut)
    if sleep_frames:                                                     # O20 QC data: eyeball pixels through the lids + lid triangles, every asleep frame
        sleep_rep = dict(sleep_rep or {}, **SLEEP.measure(sc, co, bpy.data.objects['Face'], bpy.data.objects['Eyes'], sleep_frames))
    if grips:                                                            # O7/O23 QC data: finger contact, case clearance to Joe and the set
        bodyo = [o for o in bpy.data.objects if o.type == 'MESH' and ((o.parent == arm and o.name not in ('Face', 'Eyes', 'Mouth', 'Hair')) or o.name in worn) and not o.hide_render]
        envo = [o for o in dst.collections[0].all_objects if o.type == 'MESH' and o.name not in held and not o.hide_render]
        hands_rep['frames'] = HANDS.measure(sc, arm, NF, grips, case, bodyo, envo)
    # locked Warm Studio look: release lighting/compositor code + locked style profile (same calls as the approved look-dev)
    E = env
    envc = next(c for c in bpy.data.collections if c.name == R['collection']); EV = STYLE['environments'][R['style_key']]
    x0, y0, x1, y1 = E['room']['bounds']; chars = [o.name for o in bpy.data.objects if o.parent and o.parent.name == 'Joe_Rig'] + worn
    st = copy.deepcopy(STYLE)
    LP.apply(sc, st, EV['lighting'], (x0, y0, x1, y1), list(envc.all_objects), painterly=True, char_names=chars + extras)
    for pr in E['props']:
        if not pr.get('library') and _asset_type(P['environment']['name'], pr['asset']) == 'door' and EV.get('exterior_light'):
            X = EV['exterior_light']; ax, ay = pr['anchors']['outside'][:2]; LP._light(sc, f'S51_exterior_{pr["id"]}', 'AREA', X['color'], X['power_w'], loc=(ax, ay, 2.9), size=X['size_m'])
    if R['light_prefix'] != 'S51_':                                      # release look code names what it creates S51_*; other packages keep their own prefix
        for col in (bpy.data.objects, bpy.data.lights, bpy.data.worlds, bpy.data.node_groups):
            for idb in col:
                if idb.name.startswith('S51_') and (col is not bpy.data.objects or idb.type == 'LIGHT'): idb.name = R['light_prefix'] + idb.name[4:]
    import stage6_occlusion as OCC                                        # foreground blockers in front of the lens (QC judges it)
    occ = OCC.measure(sc, co, OCC.sample_frames(P['camera']['shots'], FPS, NF), exclude={'Joe_Rig', *chars, *held})
    import stage6_lens_gate as LG                                         # lens floor + foreground set geometry (owner O4, QC judges it)
    rig = bpy.data.objects['Joe_Rig']; hips = lambda f: rig.matrix_world @ rig.pose.bones['mixamorig:Hips'].head
    lens_gate = LG.measure(sc, co, LG.sample_frames(P['camera']['shots'], FPS, NF, P['camera'].get('inserts_log', [])), {'Joe_Rig', *chars, *held}, hips)
    if cast_plan:
        if worn: cast_rep['wardrobe']['clip'] = CAST.wardrobe_clip(cast_rep['wardrobe'], worn, NF)
        if worn: cast_rep['wardrobe']['band_stretch'] = CAST.band_stretch([n for n in worn if n.endswith('_Belt')], NF)   # report only
        for c in cast_rep['cast']: c['min_clear_m'] = CAST.cast_clearance(bpy.data.objects['Joe_Rig'], bpy.data.objects[c.pop('_rig')], NF); c['limit_m'] = CAST.CAST_CLEAR_M
    import stage6_brand as BRANDQ                                         # O10: report only (which shots show the channel mark, never under captions/on a face)
    brand_rep = BRANDQ.measure(sc, cams, states6, P['camera']['shots'], FPS, NF, P['stage6'].get('caption_box'))
    fp1 = char_fingerprint(); sig = look_signature(sc, R['material_prefix'])
    missing_img = sorted({im.filepath for im in bpy.data.images if im.filepath and not im.packed_file and not os.path.exists(bpy.path.abspath(im.filepath))})
    sc['stage6_scene'] = sid; sc['stage6_plan_sha256'] = DM.sha_obj(P)
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    tracks = dict(cams=[{k: c.get(k) for k in ('shot', 'preset', 'span', 'face_px', 'facing_deg', 'lens', 'loc', 'target')} for c in cams[:NF]], states=states6, face=finfo[:NF], blinks=blinks)
    json.dump(P, open(f'{OUT}/{sid}_plan_resolved.json', 'w'), indent=1, sort_keys=True, default=list); json.dump(tracks, open(f'{OUT}/{sid}_tracks.json', 'w'), default=list)
    vol = copy.deepcopy(P); vol['locomotion']['take'].pop('sha256', None); vol['locomotion']['take'].pop('blend', None); vol['environment'].pop('blend', None)
    import stage6_directed as DIR
    content_key = DM.sha_obj(dict(plan=vol, tracks=DM.sha_obj(tracks), staged=DM.sha(P['environment']['blend']), character=fp1, look=sig,
                                  face=face_signature(), expressions=DM.sha_obj(DIR.library_expressions())))   # render cache identity (face: O32 fix)
    rep = dict(scene=sid, blend=blend, frames=NF, content_key=content_key, shots=len(P['camera']['shots']), inserts=P['camera'].get('inserts_log', []), env_camera_fixes=P['camera']['environment_log'], framing_fixes=P['camera']['framing_log'], hand_framing=FRAME.summary(cams[:NF], states6),
               readability=P['camera']['readability'], character_fingerprint=dict(candidate=fp0, compiled=fp1, unchanged=fp0 == fp1), missing_images=missing_img, look_signature=sig,
               occlusion=occ, lens_gate=lens_gate, caption_safe=csafe, placed_props=placed_rep, screen=screen_rep, cast=cast_rep if cast_plan else None, brand=brand_rep, hold_pose=hold_rep, sleep_eyes=sleep_rep, hands=hands_rep, dance=dance_rep)
    json.dump(rep, open(f'{OUT}/{sid}_compile.json', 'w'), indent=1, default=list); return rep
def face_signature():
    """hash of the compiled face: every shape key's geometry on Face/Eyes/Mouth (incl. runtime keys such as SLEEP_LID_FIX) and the
    keyed face action. Without it a change to an expression's weights or to a corrective reused stale rendered frames (EP001 v12 SC5)."""
    import bpy, hashlib, numpy as np
    h = hashlib.sha256()
    for mn in ('Face', 'Eyes', 'Mouth'):
        o = bpy.data.objects.get(mn); k = o and o.data.shape_keys
        if not k: continue
        for kb in k.key_blocks:
            a = np.empty(len(kb.data) * 3, dtype=np.float32); kb.data.foreach_get('co', a); h.update(kb.name.encode()); h.update(np.round(a, 6).tobytes())
        act = k.animation_data and k.animation_data.action
        if act:
            for layer in getattr(act, 'layers', []):
                for strip in layer.strips:
                    for bag in getattr(strip, 'channelbags', []):
                        for fc in bag.fcurves:
                            v = np.empty(len(fc.keyframe_points) * 2, dtype=np.float32); fc.keyframe_points.foreach_get('co', v); h.update(fc.data_path.encode()); h.update(np.round(v, 5).tobytes())
            for fc in getattr(act, 'fcurves', []) or []:
                v = np.empty(len(fc.keyframe_points) * 2, dtype=np.float32); fc.keyframe_points.foreach_get('co', v); h.update(fc.data_path.encode()); h.update(np.round(v, 5).tobytes())
    return h.hexdigest()
def staged_look_signature(staged_blend, env_name=None):
    import bpy
    bpy.ops.wm.open_mainfile(filepath=staged_blend); return look_signature(bpy.context.scene, ENVS.get(env_name)['material_prefix'] if env_name else 'S51_')

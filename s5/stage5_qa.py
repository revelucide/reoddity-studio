# MC_01 Stage 5 QA: asset integrity, walking paths, environment, continuity, performance, camera, rendering, determinism.
# usage: python3 -I stage5_qa.py OUTDIR      (writes OUTDIR/stage5_qa_results.json + STAGE5_MASTER_HASH_CHECK.json)
import sys, os, json, math, hashlib, subprocess, glob, copy, tempfile
W = '/home/claude/work'; S5 = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [S5, f'{W}/s41', f'{W}/s2', f'{W}/stage1_approved', f'{W}/s3b']
import stage5_path_generator as G, stage5_prop_system as PS, stage5_camera_integration as CI, stage5_scene_compiler as SC
import stage4_animation_compiler as C41, stage4_camera_system as CAM
OUT = sys.argv[1]; R = {}
def h(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def shacheck(manifest, base):
    r = subprocess.run(['sha256sum', '-c', manifest], cwd=base, capture_output=True, text=True); ok = r.stdout.count(': OK'); bad = [l for l in r.stdout.splitlines() if not l.endswith(': OK')]
    return dict(ok=ok, failed=bad, all_ok=not bad and r.returncode == 0)
def dictcheck(d, base):
    res = {}
    for n, v in d.items():
        c = glob.glob(f'{base}/**/{n}', recursive=True); res[n] = any(h(p) == v for p in c)
    return dict(ok=sum(res.values()), total=len(res), all_ok=all(res.values()))
# ---------------- 1. protected assets
MAST = {'MC01_v3_Joe_rigged.glb': '51fba7adb697c30d59b220871552285ff96e97b9972855dcb3a05f816bf001de', 'MC01_v3_Joe_rigged.blend': '9075078f90279dfd34b6fb310410c8a194e4a7751a4dd732e53cb558ffe3e5c7',
        'MC01_v3_Joe_rigged.fbx': 'a26756b0ca5c123aa55375b0b7d02732a3b6660cc8fc0a49bbffddc5621febcf'}
HC = dict(masters={k: h(f'{W}/MC01_v3/{k}') == v for k, v in MAST.items()},
          stage1=shacheck(f'{W}/frozen/stage1_approved.sha256', f'{W}/stage1_approved'), stage1_package=shacheck(f'{W}/ub/pkg/CHECKSUMS.sha256', f'{W}/ub/pkg'),
          locomotion_ik_scripts=shacheck(f'{W}/frozen/accepted_loco.sha256', W), locomotion_take_v3_ik=h(f'{W}/v3/final/v3_ik.blend') == json.load(open(f'{W}/s41/stage4_asset_registry.json'))['sources']['locomotion_blend_sha256'],
          loco_run_adapter=h(f'{W}/pkg_v3/scripts/loco_run.py'),
          stage2=dictcheck(json.load(open(f'{W}/s2/pkg/STAGE2_ASSET_HASHES.json'))['stage2_deliverables'], f'{W}/s2/pkg'),
          stage3b=dictcheck(json.load(open(f'{W}/s3b/pkg/STAGE3B_ASSET_HASHES.json'))['stage3b_deliverables'], f'{W}/s3b/pkg'),
          stage3b_candidate=shacheck(f'{W}/frozen/stage3b_candidate.sha256', f'{W}/s3b'),
          stage4_0=shacheck(f'{W}/frozen/stage4_approved.sha256', f'{W}/s4'), stage4_1=shacheck(f'{W}/frozen/stage4_1_approved.sha256', f'{W}/s41'))
HC['all_ok'] = all(v is True or (isinstance(v, dict) and v.get('all_ok')) for k, v in HC.items() if k not in ('masters', 'loco_run_adapter')) and all(HC['masters'].values())
HC['note'] = 'Stage 5 writes only under s5/. The approved loco_run.py adapter (pkg_v3) is used as-is.'
json.dump(HC, open(f'{OUT}/STAGE5_MASTER_HASH_CHECK.json', 'w'), indent=1); R['protected_assets'] = {k: (v if not isinstance(v, dict) or 'all_ok' not in v else f"{v['ok']} ok, all_ok={v['all_ok']}") for k, v in HC.items()}
# ---------------- 2. environment asset registry
REG = json.load(open(f'{S5}/stage5_asset_registry.json')); req = ['id', 'version', 'category', 'source_path', 'approval_status', 'dimensions_m', 'coordinate_system', 'materials', 'dependencies', 'collision', 'anchors', 'sha256']
reg_bad = []
for k, e in REG['assets'].items():
    miss = [f for f in req if f not in e]
    if miss: reg_bad.append((k, 'missing ' + ','.join(miss)))
    if not os.path.exists(e['source_path']) or h(e['source_path']) != e['sha256']: reg_bad.append((k, 'source missing or hash mismatch'))
    for t in e['dependencies']['textures']:
        p = f'{S5}/assets/textures/{t["file"]}'
        if not os.path.exists(p) or h(p) != t['sha256']: reg_bad.append((k, f'texture {t["file"]} missing/mismatch'))
    if e['approval_status'] != 'quarantined-candidate': reg_bad.append((k, 'unexpected approval status ' + e['approval_status']))
R['asset_registry'] = dict(assets=len(REG['assets']), problems=reg_bad, all_quarantined=all(e['approval_status'] == 'quarantined-candidate' for e in REG['assets'].values()),
                           categories=sorted({e['category'] for e in REG['assets'].values()}))
# ---------------- 3. walking paths (Gate B) + the scene take
GB = json.load(open(f'{S5}/gateB/path_results.json'))
R['gate_b'] = [dict(test=r['name'], status=r['status'], reason=r.get('reason'), fails=r.get('fails'), stop_error_m=r.get('stop_mark_error_m'), mark_shift_m=r.get('mark_shift_m'), facing_error_deg=r.get('final_facing_error_deg'),
                    knee_flips=r.get('checks', {}).get('knee_flip_frames'), slip_max_mm=r.get('checks', {}).get('slip_max_mm'), stance_float_max_mm=r.get('checks', {}).get('stance_float_max_mm'),
                    ankle_twist_max_deg=r.get('checks', {}).get('ankle_twist_max_deg'), collisions=r.get('collision_count'), sim_vs_loco_root_m=r.get('sim_vs_loco_root_max_m')) for r in GB]
R['gate_b_summary'] = dict(required_pass=sum(1 for r in GB if r['name'].startswith('T') and r['status'] == 'PASS'), required=sum(1 for r in GB if r['name'].startswith('T')),
                           negatives_rejected=sum(1 for r in GB if r['name'].startswith('N') and r['status'].startswith('REJECTED')), negatives=sum(1 for r in GB if r['name'].startswith('N')))
BK = json.load(open(f'{S5}/takes/gymday_blocking.json'))
R['scene_take'] = dict(status=BK['status'], fails=BK['fails'], collisions=BK['collision_count'], knee_flips=BK['checks']['knee_flip_frames'], slip_max_mm=BK['checks']['slip_max_mm'],
                       stance_float_max_mm=BK['checks']['stance_float_max_mm'], ankle_twist_max_deg=BK['checks']['ankle_twist_max_deg'], ground_pen_mm=BK['checks']['ground_pen_mm'],
                       approved_envelope=BK['approved_envelope'], legs=BK['leg_meta'], stimulus=BK['stimulus'], notes=BK['notes'], asset_unchanged=BK['checks']['asset_unchanged'])
# ---------------- 4. environment checks (geometry from the built env JSON + Blender inspection)
ENVJ = {n: json.load(open(f'{S5}/env/ENV_{n}.json')) for n in ('gym', 'office')}
envr = {}
for n, E in ENVJ.items():
    envr[n] = dict(props=len(E['props']), footprint_overlaps=PS.footprint_overlaps(E), props_outside_room=PS.props_inside_room(E), wall_items_off_wall=PS.wall_mounted_on_wall(E),
                   resolution=E['asset_resolution'])
import bpy
for n in ENVJ:
    bpy.ops.wm.open_mainfile(filepath=f'{S5}/env/ENV_{n}.blend'); dg = bpy.context.evaluated_depsgraph_get(); floating = []; nomat = []; missing_tex = []; animated = []
    for col in bpy.data.collections:
        objs = [o for o in col.objects if o.type == 'MESH']
        if not objs or col.name.startswith('ENV_'): continue
        mz = min((o.matrix_world @ v.co).z for o in objs for v in o.data.vertices)
        p = next((q for q in ENVJ[n]['props'] if q['id'] == col.name), None)
        if p and p['mounted'] == 'floor' and abs(mz) > 0.01: floating.append((col.name, round(mz, 3)))
    for o in bpy.data.objects:
        if o.type == 'MESH' and not o.data.materials: nomat.append(o.name)
        if o.animation_data: animated.append(o.name)
    for im in bpy.data.images:
        if im.filepath and not os.path.exists(bpy.path.abspath(im.filepath)): missing_tex.append(im.filepath)
    envr[n].update(floating_floor_props=floating, meshes_without_material=nomat, missing_textures=missing_tex, animated_set_objects=animated)
R['environment'] = envr
# ---------------- 5. compiled scene: continuity, performance, camera
P5 = json.load(open(f'{OUT}/stage5_scene_plan_resolved.json')); TR = json.load(open(f'{OUT}/stage5_compiled_tracks.json')); st = TR['states']; cams = TR['cams']; NF = P5['frames']; fps = P5['fps']
SC.validate5(P5)
steps = [math.dist(st[f]['hips'][:2], st[f - 1]['hips'][:2]) for f in range(1, NF)]; hsteps = [abs(G.wrapd(math.degrees(st[f]['heading'] - st[f - 1]['heading']))) for f in range(1, NF)]
E = ENVJ['gym']; inside = [f for f in range(NF) if not any(G.inside_poly(st[f]['hips'][:2], w) for w in E['walkable'])]
wallhit = min(G.poly_dist(st[f]['hips'][:2], ob['poly']) for f in range(NF) for ob in E['obstacles'])
CI.set_environment(E, json.load(open(f'{S5}/stage5_scene_config.json'))['stories']['gymday']['viewpoints'])
sign = P5['props'][0]; camv = []
for f, c in enumerate(cams):
    why = CI.valid(c, [st[f]['head']] + ([tuple(sign['_world'])] if c['preset'] in ('reveal', 'env_reveal') else []))
    if why: camv.append((f, c['shot'], why))
R['continuity'] = dict(max_hips_step_m=round(max(steps), 4), hips_jumps_over_6cm=[f for f, d in enumerate(steps) if d > 0.06], max_heading_step_deg=round(max(hsteps), 2),
                       frames_off_walkable=len(inside), min_hips_to_obstacle_m=round(wallhit, 3), body_radius_m=G.LIMITS['body_radius'],
                       camera_invalid_frames=len(camv), camera_invalid_examples=camv[:5], environment_camera_log=P5['camera']['environment_log'],
                       scene_transitions='none (single location; no relocation, take plays 1:1 from frame 0)',
                       side_changes=CI.side_changes(cams, st, P5['camera']['shots'], fps, sign['_world'], (next(s['start'] for s in P5['camera']['shots'] if s['preset'] in ('env_reveal', 'reveal')), next(b['end'] for b in P5['beats'] if b['character_intention'] == 'hold'))))
faces, info, _ = C41.face_frames(P5)
jaw_s = max(w['JAW_OPEN'] for w, i in zip(faces, info) if not i['emphatic']); jaw_e = max([w['JAW_OPEN'] for w, i in zip(faces, info) if i['emphatic']] or [0]); gz = [i['gaze'] for i in info]
RD = json.load(open(f'{W}/s41/stage4_planner_rules.json'))['readability']; expr = []
for sg in P5['face']['segments']:
    if sg['expr'] == 'EXP_01_NEUTRAL': continue
    t0 = sg['t'] + sg['onset_s']; a, b = int(round(t0 * fps)), min(NF - 1, int(round((t0 + sg['hold']) * fps)))
    rs = CAM.readable_seconds([dict(c, head_in=True) for c in cams], a, b, RD, fps); need = min(RD['min_readable_s'], (b - a + 1) / fps * RD['min_readable_frac'])
    cls = 'transitional' if sg['hold'] < RD['transitional_hold_s'] and not sg.get('anchor') else 'important'
    expr.append(dict(expr=sg['expr'], t=sg['t'], cls=cls, readable_s=round(rs, 2), required_s=round(need, 2), ok=rs >= need - 1e-9 or cls == 'transitional'))
words = {w['word'].strip('*.,!?').lower(): w['start'] for ph in json.load(open(f'{S5}/story/gymday_s5_timing.json'))['phrases'] for w in ph['words']}
dt = next(p for p in P5['body']['placements'] if p['preset'] == 'COMEDY_DOUBLE_TAKE'); zoom = next(s for s in P5['camera']['shots'] if s['preset'] == 'quick_reaction_zoom')
R['performance'] = dict(gestures=[(p['preset'], p['t']) for p in P5['body']['placements']], all_presets_approved=all(p['preset'] in C41.P2['presets'] for p in P5['body']['placements']),
                        gesture_choices=P5['gesture_choices'], double_take_snap_vs_Leg_s=round(dt['t'] + 1.35 - words['leg'], 3), reaction_cut_vs_Every_s=round(zoom['start'] - words['every'], 3),
                        exit_turn_vs_turned_s=round(BK['leg_meta'][1]['straights'] and P5['blocking']['legs'][1]['start'] and 0 or 0, 3),
                        jaw_sustain_max=round(jaw_s, 3), jaw_emphatic_max=round(jaw_e, 3), gaze_yaw=[min(g[0] for g in gz), max(g[0] for g in gz)], gaze_pitch=[min(g[1] for g in gz), max(g[1] for g in gz)],
                        expression_readability=expr, important_expressions_readable=all(e['ok'] for e in expr if e['cls'] == 'important'),
                        hand_clearance=PS.hand_clearance(st, E), timing_flags=P5['timing_flags'], narration_is_real=P5['narration']['is_real_narration'])
segs = BK['segments']; turn0 = next(s for s in segs if s[0].startswith('Turn to path'))
R['performance']['exit_turn_vs_turned_s'] = round(turn0[1] - words['turned'], 3); R['performance']['settled_vs_observe_beat_s'] = round(BK['legs_timing'][0]['stopped_at'] - next(b['start'] for b in P5['beats'] if b['character_intention'] == 'observe'), 3)
shots = {}
for f, c in enumerate(cams):
    s = shots.setdefault(c['shot'], dict(preset=c['preset'], frames=0, face_px=[], head_in=0)); s['frames'] += 1; s['face_px'].append(c['face_px'])
    x, y = CAM.project(c, st[f]['head']); s['head_in'] += abs(x) <= 9 / 16 and abs(y) <= 1
for k, s in shots.items(): s['face_px'] = [min(s['face_px']), max(s['face_px'])]; s['head_in'] = f"{s['head_in']}/{s['frames']}"; s['seconds'] = round(s['frames'] / fps, 2)
R['camera'] = dict(shots=shots, sign_readability=CI.sign_readability(cams, st, dict(sign, id=sign['id']), P5['camera']['shots'], fps), resolver=P5['camera']['readability'],
                   min_shot_s=min(s['seconds'] for s in shots.values()))
# ---------------- 6. render / export
mp4 = f'{OUT}/MC01_STAGE5_GymDay_Demo.mp4'
if os.path.exists(mp4):
    pr = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', mp4], capture_output=True, text=True).stdout); v = [s for s in pr['streams'] if s['codec_type'] == 'video'][0]
    R['render'] = dict(size=f"{v['width']}x{v['height']}", fps=v['r_frame_rate'], frames=int(v.get('nb_frames', 0)), expected_frames=NF, duration=float(pr['format']['duration']),
                       audio=any(s['codec_type'] == 'audio' for s in pr['streams']), frame_pngs=len(glob.glob(f'{OUT}/frames/*.png')), sha256=h(mp4))
if os.path.exists(f'{OUT}/glb_validation.json'): R['glb'] = json.load(open(f'{OUT}/glb_validation.json'))
if os.path.exists(f'{OUT}/office/office_check.json'): R['secondary_environment'] = json.load(open(f'{OUT}/office/office_check.json'))
# ---------------- 7. determinism
C = json.load(open(f'{S5}/stage5_scene_config.json')); import stage5_spatial_blocking as SB
pc, _ = SB.plan_blocking(C, 'gymday', E); a = G.solve(pc); b = G.solve(copy.deepcopy(pc))
scn = json.load(open(f'{S5}/takes/gymday_take_scenario.json'))
same_scn = [list(map(list, a['S']))[:len(scn['SPEED'])] == [list(x) for x in scn['SPEED']][:len(a['S'])]]
P5b = SC.make_plan(C, 'gymday', E, BK)
import pickle, numpy as np
C41.LOCO_BLEND = P5['locomotion']['take']['blend']; tmpc = tempfile.mktemp(suffix='.pkl'); fresh = C41.body_frames(P5, tmpc); cached = pickle.load(open(f'{OUT}/cache_body_s5.pkl', 'rb'))
body_diff = max(float(np.abs(np.array(a_[b_]) - np.array(c_[b_])).max()) for a_, c_ in zip(cached['mats'], fresh['mats']) for b_ in a_); os.remove(tmpc)
R['determinism'] = dict(path_solve_identical=json.dumps(a['S']) == json.dumps(b['S']) and json.dumps(a['Y']) == json.dumps(b['Y']),
                        path_matches_saved_take_scenario=[[round(x, 6) for x in k] for k in a['S'] + [(max(a['T'] + 0.5, G.LIMITS['min_take_s']), 0)]] == [[round(x, 6) for x in k] for k in scn['SPEED']] and
                                                         [[round(x, 6) for x in k] for k in a['Y'] + [(max(a['T'] + 0.5, G.LIMITS['min_take_s']), a['Y'][-1][1])]] == [[round(x, 6) for x in k] for k in scn['YAW']],
                        scene_plan_rebuild_identical=json.dumps({k: v for k, v in P5b.items() if k != 'camera'}, sort_keys=True) == json.dumps({k: v for k, v in json.load(open(f'{S5}/stage5_scene_plan.json')).items() if k != 'camera'}, sort_keys=True),
                        body_rebuild_max_abs_diff=body_diff,
                        env_content_hashes=json.load(open(f'{OUT}/env_rebuild_check.json')) if os.path.exists(f'{OUT}/env_rebuild_check.json') else 'not run')
json.dump(R, open(f'{OUT}/stage5_qa_results.json', 'w'), indent=1, default=str)
for k in ('protected_assets', 'asset_registry', 'gate_b_summary', 'scene_take', 'environment', 'continuity', 'performance', 'camera', 'render', 'glb', 'secondary_environment', 'determinism'):
    if k in R: print(k, json.dumps(R[k], default=str)[:700]); print()

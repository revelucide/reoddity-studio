"""Import an outside animator's JOE_DANCE_REF_01 and run the QA (handoff pack, owner decision O25).

Run with Blender's Python (bpy module) or `blender -b --python import_qa.py -- ARGS`:

    python3 -I tools/import_qa.py [--joe rig/Joe_v3_1.blend] --input ANIM.(json|py) --out OUT_DIR
        [--ref-frames reference_frames/] [--ref-video reference.mp4] [--scene OFFICE.blend|neutral]
        [--cameras cameras.json] [--hand-poses hand_poses.json] [--res 540x960] [--no-render] [--jobs 2] [--resume]

--resume reuses frames already rendered in OUT_DIR (same input only), e.g. after a crash.

ANIM may be:
  * a keyframe JSON, schema "reoddity_keys/1" (sparse keys, see MOTION_FORMAT.md section 2),
  * a dense motion JSON, schema "reoddity_motion/1" (one pose per frame, MOTION_FORMAT.md section 1),
  * a Blender Python script (.py). It runs inside a copy of Joe_v3_1.blend with `bpy`, `arm` (the Joe_Rig object),
    `FPS` = 30 and `FRAMES` = 158 defined, and must leave an action assigned to `arm` covering frames 1-158.
    Whatever it builds (IK, constraints, drivers) is baked to plain per-frame bone rotations (visual transform).

Joe's file is opened and copied, never saved over. Outputs in OUT_DIR:
  JOE_DANCE_REF_01.motion.json (baked, the studio import format), JOE_DANCE_REF_01.blend (a copy of Joe with the
  baked action), qa.json + QA_SUMMARY.md (feet, hand-to-face, finger limits, smoothness), and with rendering on:
  renders/{floor,front,three_quarter}/, sbs_reference_camera.mp4, sbs_front.mp4, joe_front.mp4, joe_three_quarter.mp4.
"""
import sys, os, json, math, subprocess, shutil
import bpy, numpy as np
from mathutils import Matrix, Quaternion, Euler, Vector

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.dirname(HERE)
INP, OUT = opt('--input'), opt('--out')
JOE = opt('--joe', os.path.join(PACK, 'rig', 'Joe_v3_1.blend'))
if not INP or not OUT: sys.exit(__doc__)
REF_FRAMES = opt('--ref-frames', os.path.join(PACK, 'reference', 'frames'))
REF_VIDEO = opt('--ref-video', os.path.join(PACK, 'reference', 'reference.mp4'))
SCENE = opt('--scene', 'neutral'); CAMS = opt('--cameras', os.path.join(HERE, 'cameras.json'))
HP = opt('--hand-poses', os.path.join(PACK, 'rig', 'hand_poses.json'))
RES = opt('--res', '540x960'); JOBS = int(opt('--jobs', '1'))
N, FPS = 158, 30
os.makedirs(OUT, exist_ok=True)
PY = sys.executable if 'python' in os.path.basename(sys.executable).lower() else 'python3'   # sbs/smoothness: numpy + Pillow
IN_BLENDER = 'python' not in os.path.basename(bpy.app.binary_path or 'python').lower()
RENDER = [bpy.app.binary_path, '-b', '--python'] if IN_BLENDER else [PY, '-I']   # qa_render needs bpy

bpy.ops.wm.open_mainfile(filepath=JOE)
arm = bpy.data.objects['Joe_Rig']; P = arm.pose.bones; sc = bpy.context.scene
sc.render.fps, sc.render.fps_base = FPS, 1; sc.frame_start, sc.frame_end = 1, N
for pb in P: pb.rotation_mode = 'QUATERNION'
NAMES = [pb.name for pb in P]; HIPS = 'mixamorig:Hips'
HPL = json.load(open(HP))['poses'] if os.path.exists(HP) else {}


def q_of(v, mode, order='XYZ'):
    if mode == 'euler_xyz_deg': return Euler([math.radians(x) for x in v], order).to_quaternion()
    return Quaternion(v)


# ------------------------------------------------------------------ 1. load the animation onto Joe (as an action)
ad = arm.animation_data or arm.animation_data_create()
src_kind = None
if INP.endswith('.py'):
    src_kind = 'blender_script'
    ns = dict(bpy=bpy, arm=arm, FPS=FPS, FRAMES=N, __name__='__animation__')
    exec(compile(open(INP).read(), INP, 'exec'), ns)
    assert arm.animation_data and arm.animation_data.action, 'the script must leave an action assigned to arm'
else:
    D = json.load(open(INP)); sch = D.get('schema', '')
    act = bpy.data.actions.new('IMPORT'); ad.action = act
    if sch.startswith('reoddity_motion'):
        src_kind = 'dense_motion_json'
        assert int(D.get('frames', N)) == N, 'expected 158 frames'
        for f in range(N):
            for i, b in enumerate(D['bones']): P[b].rotation_quaternion = D['rotation'][f][i]; P[b].keyframe_insert('rotation_quaternion', frame=f + 1)
            P[HIPS].location = D['hips_location'][f]; P[HIPS].keyframe_insert('location', frame=f + 1)
    elif sch.startswith('reoddity_keys'):
        src_kind = 'keyframe_json'; mode = D.get('rotation', 'quaternion_wxyz'); order = D.get('euler_order', 'XYZ')
        interp = D.get('interpolation', 'BEZIER').upper()
        for k in D['keys']:
            f = int(k['frame'])
            for side, pose in (k.get('hands') or {}).items():
                if pose not in HPL: sys.exit(f'hand pose {pose!r} not found: pass --hand-poses rig/hand_poses.json (have: {sorted(HPL)})')
                for b, q in HPL[pose]['bones'][side].items(): P[b].rotation_quaternion = q; P[b].keyframe_insert('rotation_quaternion', frame=f)
            for b, v in (k.get('bones') or {}).items():
                if 'rot' in v: P[b].rotation_quaternion = q_of(v['rot'], mode, order); P[b].keyframe_insert('rotation_quaternion', frame=f)
                if 'loc' in v: P[b].location = v['loc']; P[b].keyframe_insert('location', frame=f)
        fcs = act.fcurves if hasattr(act, 'fcurves') and len(getattr(act, 'fcurves', [])) else [fc for l in act.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
        for fc in fcs:
            for kp in fc.keyframe_points:
                kp.interpolation = interp
                if interp == 'BEZIER': kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
            fc.update()
    else:
        raise SystemExit('unknown input schema: ' + sch)
act = arm.animation_data.action
if hasattr(arm.animation_data, 'action_slot') and act.slots and arm.animation_data.action_slot is None: arm.animation_data.action_slot = act.slots[0]

# ------------------------------------------------------------------ 2. bake: visual local transform of every bone, every frame
Q = np.zeros((N, len(NAMES), 4)); HL = np.zeros((N, 3)); dg = bpy.context.evaluated_depsgraph_get()
for f in range(N):
    sc.frame_set(f + 1)
    for i, pb in enumerate(P):
        M = arm.convert_space(pose_bone=pb, matrix=pb.matrix, from_space='POSE', to_space='LOCAL')
        Q[f, i] = M.to_quaternion()
        if pb.name == HIPS: HL[f] = M.translation
for i in range(len(NAMES)):                                   # keep quaternion signs continuous
    for f in range(1, N):
        if np.dot(Q[f, i], Q[f - 1, i]) < 0: Q[f, i] = -Q[f, i]
motion = dict(schema='reoddity_motion/1', id='JOE_DANCE_REF_01', version=f'outside animator import ({src_kind})', fps=FPS, frames=N,
              skeleton='MC_01 v3.1 (hands): 22 mixamorig body bones + 30 finger bones', rotation_mode='QUATERNION (w,x,y,z), pose-bone basis',
              bones=NAMES, rotation=[[[round(float(v), 6) for v in Q[f, i]] for i in range(len(NAMES))] for f in range(N)],
              hips_location=[[round(float(v), 6) for v in HL[f]] for f in range(N)])
json.dump(motion, open(f'{OUT}/JOE_DANCE_REF_01.motion.json', 'w'), separators=(',', ':'))

# a clean copy of Joe with the baked action only (the script's helpers, IK and constraints are dropped)
bpy.ops.wm.open_mainfile(filepath=JOE)
arm = bpy.data.objects['Joe_Rig']; P = arm.pose.bones; sc = bpy.context.scene
sc.render.fps, sc.render.fps_base = FPS, 1; sc.frame_start, sc.frame_end = 1, N
for pb in P: pb.rotation_mode = 'QUATERNION'
ad = arm.animation_data or arm.animation_data_create(); act = bpy.data.actions.new('JOE_DANCE_REF_01'); act.use_fake_user = True; ad.action = act
for f in range(N):
    for i, n in enumerate(NAMES):
        P[n].rotation_quaternion = Q[f, i]; P[n].keyframe_insert('rotation_quaternion', frame=f + 1, group=n)
    P[HIPS].location = HL[f]; P[HIPS].keyframe_insert('location', frame=f + 1, group=HIPS)
if hasattr(ad, 'action_slot') and act.slots: ad.action_slot = act.slots[0]
if os.path.exists(f'{OUT}/JOE_DANCE_REF_01.blend'): os.remove(f'{OUT}/JOE_DANCE_REF_01.blend')   # no .blend1 backups
bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/JOE_DANCE_REF_01.blend', copy=True)

# ------------------------------------------------------------------ 3. checks on the baked clip
W = lambda n: arm.matrix_world @ P[n].head
shoes = bpy.data.objects['Shoes']; vg = {g.index: g.name for g in shoes.vertex_groups}
side_of = []
for v in shoes.data.vertices:
    w = {'Left': 0.0, 'Right': 0.0}
    for g in v.groups:
        n = vg.get(g.group, '')
        for s in w:
            if n.startswith('mixamorig:' + s): w[s] += g.weight
    side_of.append('Left' if w['Left'] >= w['Right'] else 'Right')
side_of = np.array(side_of)
low = {s: [] for s in ('Left', 'Right')}; hand_face = []; lim_viol = 0; lim_worst = 0.0
LIMS = {pb.name: c for pb in P for c in pb.constraints if c.type == 'LIMIT_ROTATION'}
for f in range(N):
    sc.frame_set(f + 1); dg = bpy.context.evaluated_depsgraph_get()
    e = shoes.evaluated_get(dg); m = e.to_mesh(); co = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', co); e.to_mesh_clear()
    co = co.reshape(-1, 3) @ np.array(shoes.matrix_world)[:3, :3].T + np.array(shoes.matrix_world)[:3, 3]
    for s in low:                                     # lowest shoe point (penetration/float) + ankle and toe joints (slide)
        c = co[side_of == s]; low[s].append([float(c[:, 2].min())] + list(W(f'mixamorig:{s}Foot')) + list(W(f'mixamorig:{s}ToeBase')))
    head = W('mixamorig:Head') + (arm.matrix_world.to_3x3() @ Vector((0, 0, 0.09)))     # about the face centre
    hand_face.append(min((W(f'mixamorig:{s}Hand') - head).length for s in ('Left', 'Right')))
    for n, c in LIMS.items():
        eul = P[n].rotation_quaternion.to_euler(c.euler_order if hasattr(c, 'euler_order') and c.euler_order != 'AUTO' else 'XYZ')
        for ax, use, lo, hi in (('x', c.use_limit_x, c.min_x, c.max_x), ('y', c.use_limit_y, c.min_y, c.max_y), ('z', c.use_limit_z, c.min_z, c.max_z)):
            v = getattr(eul, ax)
            if use and (v < lo - 1e-3 or v > hi + 1e-3): lim_viol += 1; lim_worst = max(lim_worst, math.degrees(max(lo - v, v - hi)))
feet = {}
REST_Z = {s: (arm.matrix_world @ arm.data.bones[f'mixamorig:{s}ToeBase'].head_local).z for s in ('Left', 'Right')}
for s, L in low.items():
    L = np.array(L); z = L[:, 0]; ank, toe = L[:, 1:4], L[:, 4:7]
    # slide = travel of the foot's least-moving joint: a pivot on the heel or the ball keeps one joint still, a real slide moves both
    sp = np.r_[0, np.minimum(np.linalg.norm(np.diff(ank[:, :2], axis=0), axis=1), np.linalg.norm(np.diff(toe[:, :2], axis=0), axis=1))]
    down = (toe[:, 2] < REST_Z[s] + 0.012) & (z < 0.012)             # toe joint near its standing height and the sole on the floor
    planted = down & np.r_[down[1:], False] & np.r_[False, down[:-1]]  # grounded this frame and both neighbours (lift-off/landing frames excluded)
    feet[s] = dict(lowest_point_z_mm=[round(float(z.min()) * 1000, 1), round(float(z.max()) * 1000, 1)],
                   frames_below_floor_5mm=int((z < -0.005).sum()), frames_planted=int(planted.sum()),
                   slide_while_planted_max_mm_per_frame=round(float(sp[planted].max() * 1000), 1) if planted.any() else 0.0,
                   slide_while_planted_total_mm=round(float(sp[planted].sum() * 1000), 1) if planted.any() else 0.0)
qa = dict(input=os.path.abspath(INP), input_kind=src_kind, frames=N, fps=FPS, feet=feet,
          hand_to_face=dict(min_distance_m=round(float(min(hand_face)), 3), frames_under_0_15m=int(sum(d < 0.15 for d in hand_face))),
          finger_limits=dict(violations=lim_viol, worst_deg=round(lim_worst, 1)))

# ------------------------------------------------------------------ 4. renders, side-by-sides, smoothness (separate processes)
if '--no-render' not in a:
    R = os.path.join(HERE, 'qa_render.py'); clip = f'{OUT}/JOE_DANCE_REF_01.blend'; procs = []
    for cam in ('floor', 'front', 'three_quarter'):
        cmd = RENDER + [R] + (['--'] if IN_BLENDER else []) + [SCENE, clip, f'{OUT}/renders/{cam}', '--cam', cam, '--frames', f'1-{N}', '--res', RES, '--cam-json', CAMS] + (['--resume'] if '--resume' in a else [])
        procs.append(subprocess.Popen(cmd, stdout=open(f'{OUT}/render_{cam}.log', 'w'), stderr=subprocess.STDOUT))
        if len(procs) >= JOBS:
            for p in procs: p.wait()
            procs = []
    for p in procs: p.wait()
    SB, SM = os.path.join(HERE, 'sbs_v2.py'), os.path.join(HERE, 'smoothness.py')
    keys = os.path.join(PACK, 'beats', 'reference_beats.json')   # reference beats: markers + the snap-hit exception
    for cam, lab, out in (('floor', 'reference camera', 'sbs_reference_camera.mp4'), ('front', 'chest-height front', 'sbs_front.mp4')):
        subprocess.run([PY, SB, REF_FRAMES, f'{OUT}/renders/{cam}', keys, REF_VIDEO, lab, f'{OUT}/{out}'], check=True)
    for cam in ('front', 'three_quarter'):
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', str(FPS), '-i', f'{OUT}/renders/{cam}/joe_%04d.png', '-c:v', 'libx264',
                        '-crf', '18', '-pix_fmt', 'yuv420p', f'{OUT}/joe_{cam}.mp4'], check=True)
    subprocess.run([PY, SM, keys, f'{OUT}/smoothness.json', f'reference={REF_FRAMES}/f*.png'] +
                   [f'{c}={OUT}/renders/{c}/joe_*.png' for c in ('floor', 'front', 'three_quarter')], check=True)
    qa['smoothness'] = json.load(open(f'{OUT}/smoothness.json'))['results']

json.dump(qa, open(f'{OUT}/qa.json', 'w'), indent=1)
lines = ['# JOE_DANCE_REF_01 import QA', '', f'Input: `{os.path.basename(INP)}` ({src_kind}), {N} frames at {FPS} fps.', '',
         '## Feet (z = lowest shoe point, floor = 0; slide = ankle/toe joint travel on planted frames)', '| Foot | z range mm | frames > 5 mm below floor | planted frames | max slide mm/frame (planted) | total slide mm (planted) |', '|---|---|---|---|---|---|']
for s, v in feet.items():
    lines.append(f"| {s} | {v['lowest_point_z_mm'][0]} .. {v['lowest_point_z_mm'][1]} | {v['frames_below_floor_5mm']} | {v['frames_planted']} | {v['slide_while_planted_max_mm_per_frame']} | {v['slide_while_planted_total_mm']} |")
lines += ['', f"Hand to face: closest {qa['hand_to_face']['min_distance_m']} m; frames under 0.15 m: {qa['hand_to_face']['frames_under_0_15m']} (studio rule: no hand-to-face).",
          f"Finger limits: {qa['finger_limits']['violations']} violations (worst {qa['finger_limits']['worst_deg']} deg)."]
if 'smoothness' in qa:
    lines += ['', '## Smoothness (frame-difference energy on the render; target: no higher than the reference)', '| Clip | roughness | flips | flips outside snap hits | jerk |', '|---|---|---|---|---|']
    for k, v in qa['smoothness'].items(): lines.append(f"| {k} | {v['roughness']} | {v['flips']} | {v['flips_outside_snap_hits']} | {v['jerk']} |")
open(f'{OUT}/QA_SUMMARY.md', 'w').write('\n'.join(lines) + '\n')
print('QA DONE', OUT); print(json.dumps(qa, indent=1)[:2000])

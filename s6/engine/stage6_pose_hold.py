"""Owner O13 (EP001 v6b review): held library poses for Joe, built from his approved standing idle (Stage 5 body frames).
Only bone matrices change (rotations about his own joints, plus one rigid placement); his model, skeleton, weights,
materials and face are untouched. Poses: library/poses/library_poses.json (status approved or approved-delegated).

  JOE_SIT_SOFA_GAMING  seated on a sofa seat, thighs forward, shins down, slight recline, head turned to the TV, both
                       palms resting on a game controller held over his lap (Joe has no finger bones: no grip).
  JOE_LIE_BED          lying on his back on a bed, head on the pillow, arms along his sides (his standing idle laid down,
                       so the idle's breathing and small sway carry over).

Everything here works on the Stage 4.1 body cache: mats[f][bone] = pose_matrix @ rest_matrix^-1 in armature space."""
import json, math, os, hashlib
W = '/home/claude/work'; LIB_POSES = f'{W}/library/poses/library_poses.json'; LIB_PROPS = f'{W}/library/props/library_props.json'
PFX = 'mixamorig:'
class PoseRejected(ValueError): pass

def library(path=LIB_POSES):
    lib = json.load(open(path))['poses']; return {k: v for k, v in lib.items() if v.get('status') in ('approved', 'approved-delegated')}

def resolve(scene, env_name=None, path=LIB_POSES, props_path=LIB_PROPS):
    """scene['hold_pose'] = {pose} -> the resolved spec (library parameters), plus the held prop's file + sha256 when the pose holds one."""
    hp = scene['hold_pose']; lib = library(path)
    if hp['pose'] not in lib: raise PoseRejected(f"{hp['pose']}: not an approved library pose")
    spec = dict(lib[hp['pose']], pose=hp['pose'])
    env_name = env_name or scene.get('environment')
    if spec.get('env') and env_name != spec['env']: raise PoseRejected(f"{hp['pose']}: made for {spec['env']}, scene is in {env_name}")
    if spec['kind'] == 'sit' and spec.get('prop'):
        L = json.load(open(props_path))['props'].get(spec['prop'])
        if not L or L.get('status') not in ('approved', 'approved-delegated'): raise PoseRejected(f"{spec['prop']}: held prop not approved in the asset library")
        if L.get('mount') != 'held': raise PoseRejected(f"{spec['prop']}: not a held prop (mount {L.get('mount')})")
        f = os.path.join(os.path.dirname(os.path.dirname(props_path)), L['file'])
        if not os.path.exists(f) or hashlib.sha256(open(f, 'rb').read()).hexdigest() != L['sha256']: raise PoseRejected(f"{spec['prop']}: file missing or sha256 mismatch")
        spec['prop_file'], spec['prop_sha256'], spec['prop_collection'] = f, L['sha256'], L['collection']
    if hp.get('grip'):                                                   # O23: finger-grip variant of the pose (MC_01 v3.1 rig), library parameters
        fg = spec.get('finger_grip')
        if not fg or fg.get('grip') != hp['grip']: raise PoseRejected(f"{hp['pose']}: no approved finger grip {hp['grip']}")
        spec.update({k: v for k, v in fg.items() if k not in ('grip', 'note')}); spec['grip'] = hp['grip']
    spec.pop('finger_grip', None)
    return spec

def hold_cameras(cams, states, spec, CI, CAM):
    """Character shots of a held pose whose library entry sets camera {el_deg, toward_hips_m}: the preset's span, lens and horizontal
    side are kept; the camera rises to el_deg above his upper body (lying flat, a standing-height camera sees only the duvet).
    One placement per shot (from its first frame), checked against the set like every camera. Every later gate runs on the result."""
    import math
    hc = spec.get('camera')
    if not hc: return cams, []
    out, log, by_shot = list(cams), [], {}
    for f, c in enumerate(cams): by_shot.setdefault(c['shot'], []).append(f)
    for sid, frs in by_shot.items():
        c0 = cams[frs[0]]
        if c0.get('preset') not in CAM.PRESETS or CAM.PRESETS[c0['preset']].get('move') in ('establish', 'reveal'): continue
        st = states[frs[0]]; hd, hp = st['head'], st['hips']; v = [hp[i] - hd[i] for i in range(3)]; n = math.sqrt(sum(x * x for x in v))
        tgt = tuple(hd[i] + v[i] / n * hc.get('toward_hips_m', 0.0) for i in range(3))
        dx, dy = c0['loc'][0] - c0['target'][0], c0['loc'][1] - c0['target'][1]; m = math.hypot(dx, dy); dx, dy = dx / m, dy / m
        fov = 2 * math.atan(CAM.SENSOR_H / 2 / c0['lens']); d = (c0['span'] / 2) / math.tan(fov / 2); e = math.radians(hc['el_deg'])
        c = dict(c0, loc=(tgt[0] + dx * d * math.cos(e), tgt[1] + dy * d * math.cos(e), tgt[2] + d * math.sin(e)), target=tgt, dist=d)
        why = CI.valid(c, [tuple(hd)]); note = 'valid'
        if why: c, note = CI.constrain(c, [tuple(hd)])
        if CI.valid(c, [tuple(hd)]): raise PoseRejected(f"{spec['pose']}: no valid raised camera for {sid}: {why}")
        for f in frs: out[f] = dict(c, shot=c0['shot'], preset=cams[f]['preset'], face_px=cams[f]['face_px'], facing_deg=round(CAM.facing(states[f], c['loc']), 1))
        log.append(dict(shot=sid, el_deg=hc['el_deg'], loc=[round(x, 3) for x in c['loc']], target=[round(x, 3) for x in tgt], note=note))
    return out, log

def refine_host(env, spec):
    """camera-placement copy of the set: the host furniture's single footprint x height box becomes the pose's measured profile
    (e.g. the bed = mattress + pillows up to 0.64 m, headboard strip to 1.1 m), so a camera can see Joe lying on top of it.
    The env used for everything else is unchanged; cameras still may not stand inside any box."""
    import copy
    prof = spec.get('host_profile')
    if not prof: return env
    E = copy.deepcopy(env); host = next((p for p in E['props'] if p['id'] == spec['host']), None)
    if host is None: raise PoseRejected(f"{spec['pose']}: host {spec['host']} not in the set")
    xs = [q[0] for q in host['footprint_world']]; ys = [q[1] for q in host['footprint_world']]
    parts = []
    for pr in prof:
        x0, x1 = pr.get('x', [min(xs), max(xs)]); y0, y1 = pr.get('y', [min(ys), max(ys)])
        if not (min(xs) - 1e-6 <= x0 < x1 <= max(xs) + 1e-6 and min(ys) - 1e-6 <= y0 < y1 <= max(ys) + 1e-6): raise PoseRejected(f"{spec['pose']}: host profile leaves the {spec['host']} footprint")
        if pr['height'] > host['height'] + 1e-6: raise PoseRejected(f"{spec['pose']}: host profile taller than {spec['host']}")
        parts.append(dict(host, footprint_world=[[x0, y0], [x1, y0], [x1, y1], [x0, y1]], height=pr['height']))
    i = E['props'].index(host); E['props'][i:i + 1] = parts
    return E

def attach_prop(spec, pad, env_collection, NF):
    """Blender side: append the held prop (hash checked again), parent its roots to one empty keyed to the pad matrix per frame.
    Returns (object names, report)."""
    import bpy
    from mathutils import Matrix
    if hashlib.sha256(open(spec['prop_file'], 'rb').read()).hexdigest() != spec['prop_sha256']: raise RuntimeError(f"{spec['prop']}: library file changed")
    with bpy.data.libraries.load(spec['prop_file'], link=False) as (src, dst): dst.collections = [spec['prop_collection']]
    c = dst.collections[0]; env_collection.children.link(c)
    if [o for o in c.all_objects if o.type == 'LIGHT']: raise RuntimeError(f"{spec['prop']}: library props may not add lights")
    mats = sorted({m.name for o in c.all_objects if o.type == 'MESH' for m in o.data.materials if m})
    if any(not m.startswith('LIB_') for m in mats): raise RuntimeError(f"{spec['prop']}: non-library materials {mats}")
    E = bpy.data.objects.new(f"HOLD_{spec['prop']}", None); c.objects.link(E)
    for o in list(c.all_objects):
        if o.parent is None and o is not E: B = o.matrix_basis.copy(); o.parent = E; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = B
    E.rotation_mode = 'QUATERNION'
    for f in range(NF):
        loc, rot, _ = Matrix(pad[f]).decompose(); E.location = loc; E.rotation_quaternion = rot
        E.keyframe_insert('location', frame=f); E.keyframe_insert('rotation_quaternion', frame=f)
    return [o.name for o in c.all_objects], dict(id=spec['prop'], sha256=spec['prop_sha256'], objects=len(c.all_objects), materials=mats)

# ------------------------------------------------------------------ matrix helpers (mathutils, inside Blender)
def _M(m):
    from mathutils import Matrix
    return Matrix(m)

def _children(rest):
    kids = {b: [] for b in rest}
    for b, r in rest.items():
        if r['parent']: kids[r['parent']].append(b)
    def sub(b):
        out = [b]
        for c in kids[b]: out += sub(c)
        return out
    return sub

def _joint(fr, rest, b):
    from mathutils import Vector
    return fr[b] @ Vector(rest[b]['head'])

def _tail(fr, rest, b):
    from mathutils import Vector
    return fr[b] @ Vector(rest[b]['tail'])

def _rot_about(fr, bones, pivot, Q):
    from mathutils import Matrix
    T = Matrix.Translation(pivot) @ Q.to_matrix().to_4x4() @ Matrix.Translation(-pivot)
    for b in bones: fr[b] = T @ fr[b]

def _align(fr, bones, pivot, v_from, v_to):
    if v_from.length < 1e-9 or v_to.length < 1e-9: return
    _rot_about(fr, bones, pivot, v_from.normalized().rotation_difference(v_to.normalized()))

def _two_bone(S, W_, a, b, pole):
    """elbow position for shoulder S, wrist target W_, bone lengths a, b, bending toward pole (a direction)."""
    d_ = W_ - S; d = min(d_.length, a + b - 1e-4); u = d_.normalized(); x = (a * a - b * b + d * d) / (2 * d); h = math.sqrt(max(0.0, a * a - x * x))
    p = pole - u * pole.dot(u); p = p.normalized() if p.length > 1e-6 else u.orthogonal().normalized()
    return S + u * x + p * h, S + u * d

# ------------------------------------------------------------------ poses
def sit_sofa_gaming(fr, rest, M, spec, t):
    from mathutils import Vector, Quaternion, Matrix
    sub = _children(rest); Mi = M.inverted(); up = Vector((0, 0, 1))
    L = (_joint(fr, rest, PFX + 'LeftUpLeg') - _joint(fr, rest, PFX + 'RightUpLeg')); L.z = 0; L.normalize(); F = L.cross(up).normalized()
    for side in ('Left', 'Right'):                                         # thighs forward, shins down
        _rot_about(fr, sub(PFX + side + 'UpLeg'), _joint(fr, rest, PFX + side + 'UpLeg'), Quaternion(L, -math.radians(spec['hip_flex_deg'])))
        _rot_about(fr, sub(PFX + side + 'Leg'), _joint(fr, rest, PFX + side + 'Leg'), Quaternion(L, math.radians(spec['knee_deg'])))
    u = min(1.0, t / spec['lean_s']) if spec.get('lean_s') else 0.0; u = u * u * (3 - 2 * u)   # leans in toward the game as the shot plays
    _rot_about(fr, sub(PFX + 'Spine'), _joint(fr, rest, PFX + 'Spine'), Quaternion(L, -math.radians(spec['recline_deg'] - spec.get('lean_deg', 0.0) * u)))
    # rigid placement: hips joint onto the seat point, facing the requested heading (forward(h) = (sin h, -cos h) in the world)
    hw = math.radians(spec['heading']); Fw = Vector((math.sin(hw), -math.cos(hw), 0)); Fa = (Mi.to_3x3() @ Fw); Fa.z = 0; Fa.normalize()
    yaw = F.rotation_difference(Fa); hips = _joint(fr, rest, PFX + 'Hips'); tgt = Mi @ Vector(spec['pos'])
    G = Matrix.Translation(tgt) @ yaw.to_matrix().to_4x4() @ Matrix.Translation(-hips)
    for b in fr: fr[b] = G @ fr[b]
    F = Fa; L = (yaw @ L).normalized()
    _rot_about(fr, sub(PFX + 'Neck'), _joint(fr, rest, PFX + 'Neck'), Quaternion(Mi.to_3x3() @ up, math.radians(spec.get('head_yaw_deg', 0.0))))
    _rot_about(fr, sub(PFX + 'Head'), _joint(fr, rest, PFX + 'Head'), Quaternion(L, math.radians(spec.get('head_pitch_deg', 0.0))))
    # controller over the lap; small thumb-play bob; palms rest on it (two-bone arm solve toward the pad's ends)
    hz = _joint(fr, rest, PFX + 'Hips'); upA = (Mi.to_3x3() @ up).normalized()
    bob = spec.get('bob_m', 0.0)
    C = hz + F * spec['pad_fwd_m'] + upA * (spec['pad_up_m'] + bob * math.sin(2 * math.pi * 2.1 * t)) + L * (0.4 * bob * math.sin(2 * math.pi * 1.3 * t))
    for side, s in (('Left', 1), ('Right', -1)):
        S = _joint(fr, rest, PFX + side + 'Arm'); a = (Vector(rest[PFX + side + 'ForeArm']['head']) - Vector(rest[PFX + side + 'Arm']['head'])).length
        b = (Vector(rest[PFX + side + 'Hand']['head']) - Vector(rest[PFX + side + 'ForeArm']['head'])).length
        Wt = C + L * s * spec['pad_half_m'] - F * spec['wrist_back_m'] + upA * spec.get('wrist_up_m', 0.02)
        E, Wt = _two_bone(S, Wt, a, b, -upA + L * s * 0.8 - F * 0.2)
        _align(fr, sub(PFX + side + 'Arm'), S, _joint(fr, rest, PFX + side + 'ForeArm') - S, E - S)
        _align(fr, sub(PFX + side + 'ForeArm'), E, _joint(fr, rest, PFX + side + 'Hand') - E, Wt - E)
        Hh = _joint(fr, rest, PFX + side + 'Hand')
        _align(fr, [PFX + side + 'Hand'], Hh, _tail(fr, rest, PFX + side + 'Hand') - Hh, F * spec.get('hand_fwd', 0.8) - L * s * spec.get('hand_in', 0.45) - upA * spec.get('hand_down', 0.25))
        if spec.get('hand_roll_deg'):                                    # turn the palms up under the pad (both forearm and hand share the twist)
            ax = (_tail(fr, rest, PFX + side + 'Hand') - Hh).normalized(); r_ = math.radians(spec['hand_roll_deg']) * s
            _rot_about(fr, [PFX + side + 'Hand'], Hh, Quaternion(ax, r_ * 0.6))
            axf = (Hh - E).normalized(); _rot_about(fr, [PFX + side + 'ForeArm', PFX + side + 'Hand'], E, Quaternion(axf, r_ * 0.4))
    # the pad sits ON the posed palms (palm centre = wrist + palm_frac along the hand), so it is always in his hands
    pc = {sd: _joint(fr, rest, PFX + sd + 'Hand') + (_tail(fr, rest, PFX + sd + 'Hand') - _joint(fr, rest, PFX + sd + 'Hand')) * spec.get('palm_frac', 0.4) for sd in ('Left', 'Right')}
    X = (pc['Left'] - pc['Right']); X = (X - upA * X.dot(upA)).normalized(); Y = upA.cross(X).normalized()          # Y: from the pad toward Joe
    Cp = (pc['Left'] + pc['Right']) / 2 + upA * spec.get('pad_lift_m', 0.025)
    pad = Matrix.Translation(Cp) @ Matrix((X, Y, upA)).transposed().to_4x4() @ Matrix.Rotation(math.radians(spec.get('pad_tilt_deg', 0.0)), 4, 'X')
    return fr, M @ pad

def lie_bed(fr, rest, M, spec, t, base=None):
    """base = the frame-0 placement, so the idle's sway rides on one rigid transform."""
    from mathutils import Vector, Matrix
    Mi = M.inverted()
    if spec.get('straight_arms'):                                        # forearms + hands follow the upper arm: arms rest straight along his sides
        K = _children(rest)
        for sd in ('Left', 'Right'):
            S_, E_, W_ = (_joint(fr, rest, PFX + sd + b) for b in ('Arm', 'ForeArm', 'Hand'))
            _align(fr, K(PFX + sd + 'ForeArm'), E_, W_ - E_, E_ - S_)
    if spec.get('head_tuck_deg'):                                        # chin toward his chest on the pillow (his idle head points at the headboard)
        from mathutils import Quaternion
        Lx = _joint(fr, rest, PFX + 'LeftUpLeg') - _joint(fr, rest, PFX + 'RightUpLeg'); Lx.z = 0; Lx.normalize()
        _rot_about(fr, _children(rest)(PFX + 'Neck'), _joint(fr, rest, PFX + 'Neck'), Quaternion(Lx, math.radians(spec['head_tuck_deg'])))
    if base is None:
        hips, head = _joint(fr, rest, PFX + 'Hips'), _joint(fr, rest, PFX + 'Head')
        L = (_joint(fr, rest, PFX + 'LeftUpLeg') - _joint(fr, rest, PFX + 'RightUpLeg')); L.z = 0; L.normalize(); up = Vector((0, 0, 1)); F = L.cross(up).normalized()
        Ht, Pt = Mi @ Vector(spec['head_at']), Mi @ Vector(spec['hips_at'])
        u1 = (Ht - Pt).normalized(); f1 = (Mi.to_3x3() @ Vector((0, 0, 1))); f1 = (f1 - u1 * f1.dot(u1)).normalized()
        B0 = Matrix((F, up, F.cross(up))).transposed(); B1 = Matrix((f1, u1, f1.cross(u1))).transposed()
        R = (B1 @ B0.inverted()).to_4x4(); base = Matrix.Translation(Pt) @ R @ Matrix.Translation(-hips)
    for b in fr: fr[b] = base @ fr[b]
    return fr, base

def states_of(fr, rest, M, heading, face_up=False):
    """face_up (lying): his face points at the ceiling, so it reads from any raised side; the camera side is the pose's camera_heading."""
    from mathutils import Vector
    J = lambda b: tuple(M @ _joint(fr, rest, PFX + b)); T = lambda b: tuple(M @ _tail(fr, rest, PFX + b))
    RH = (M @ fr[PFX + 'Head']).to_3x3(); hv = RH @ Vector((0, -1, 0)); n = max(1e-6, math.hypot(hv.x, hv.y))
    if face_up: hv, n = Vector((math.sin(heading), -math.cos(heading), 0)), 1.0
    return dict(hips=J('Hips'), head=J('Head'), heading=heading, feet={s: J(s + 'Foot') for s in ('Left', 'Right')},
                hands=[T('LeftHand'), T('RightHand')], head_fwd=(hv.x / n, hv.y / n))

def apply(body, spec, M_list, rest, fps=30):
    """body: the Stage 4.1 cache {mats, states}; spec: resolved hold spec; M_list: Joe_Rig matrix_world; rest: {bone: head, tail, parent}.
    Returns (new body, per-frame world matrices of the held prop or None, report)."""
    from mathutils import Matrix
    M = Matrix(M_list); mats, states, props = [], [], []; base = None
    for f, fr0 in enumerate(body['mats']):
        fr = {b: Matrix(m) for b, m in fr0.items()}; t = f / fps
        if spec['kind'] == 'sit': fr, pad = sit_sofa_gaming(fr, rest, M, spec, t); props.append([list(r) for r in pad])
        elif spec['kind'] == 'lie': fr, base = lie_bed(fr, rest, M, spec, t, base)
        else: raise PoseRejected(f"unknown pose kind {spec['kind']}")
        mats.append({b: [list(r) for r in m] for b, m in fr.items()})
        st = dict(body['states'][f], **states_of(fr, rest, M, math.radians(spec['camera_heading']), spec['kind'] == 'lie')); st['hold_pose'] = spec['pose']; states.append(st)
    rep = dict(pose=spec['pose'], frames=len(mats), prop=spec.get('prop'), hips_first=states[0]['hips'], head_first=states[0]['head'])
    return dict(body, mats=mats, states=states, key=f"{body.get('key')}+{spec['pose']}"), (props or None), rep

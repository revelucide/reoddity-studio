# MC_01 Stage 6 — Joe's hands on the MC_01 v3.1 (hands) rig (owner O23, 2026-12-19: after the rig PR merges, the briefcase carry (O7)
# and the controller grip go into EP001).
#  * Rig: a scene may name `character_rig: "MC01_v3_1"`. The compiler then opens the approved v3.1 file (sha256 checked) instead of the
#    MC_01 v3 face candidate. v3.1 = v3 + 30 finger bones (geometry, materials, face and the 22 body bones unchanged). Fingers with no
#    data hold the library RELAXED pose (= the sculpted rest), so a scene without hand work looks exactly as before.
#  * Carry (O7): `carry: {prop}` = Joe carries a library prop by its handle in one hand for the whole scene. The stored grip
#    (library/hand_poses/MC01_v3_1/grips/<prop>.json, made by tools/finger_rig/grip_briefcase_solve.py, rig + prop sha256 pinned) puts the
#    handle across his palm. A carry layer turns the carrying arm about its own upper-arm axis so the handle runs forward-back, keeps the
#    knuckle line near level, and the case hangs from the handle as a damped pendulum driven by the hand's motion (same model as the
#    approved O22 grip test, tools/finger_rig/grip_briefcase_walk.py). Fingers close on the handle with the contact solver.
#  * Controller: `hold_pose: {pose, grip: "CONTROLLER_GRIP"}` = the held pose's finger-grip variant (library pose `finger_grip` block:
#    pad tilt/lift, arms locked to the torso, the pad rides with the hands); both hands close on the pad with the contact solver.
#  * QC data per sampled frame (stage6_qc.hands_verdict judges it): finger skin vs the prop (no finger through it, grip closed), case vs
#    Joe's legs/outfit, case vs the set, case above the floor.
import os, json, math, hashlib
W = '/home/claude/work'
RIGS = {'MC01_v3_1': dict(file='rigs/MC01_v3_1/MC01_v3_1_Joe_hands.blend',
                          sha256='d1dd0fcbdf0524ee99a81bbac8da6395126824aea12afc75215cd8a21102f97c',
                          hand_poses='library/hand_poses/MC01_v3_1/hand_poses.json', grips='library/hand_poses/MC01_v3_1/grips',
                          status='approved by the owner 2026-12-19 (O23) + underarm fix 2026-12-20 (O26)')}
LIB_PROPS = f'{W}/library/props/library_props.json'
FINGERS = ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')
CARRY = dict(turn_in_fist_deg=15.0, wrist_level=0.9, wrist_max_deg=45.0, pendulum_length_m=0.20, damping=1.2, twist_search_deg=(-120, 121, 4))   # O22 grip-test values
SAMPLE_EVERY = 5                                       # QC frames: every 5th frame + the last
TOUCH_MM = 3.0                                         # a digit "touches" the prop when its skin is within 3 mm
GRIP_MIN_DIGITS = 3                                    # a closed grip: at least 3 digits touching on every sampled frame


class HandsRejected(Exception): pass


def _sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def resolve(scene, props_path=LIB_PROPS):
    """episode scene -> plan block (pure python). Raises HandsRejected."""
    out = {}; rid = scene.get('character_rig')
    if rid:
        R = RIGS.get(rid)
        if not R: raise HandsRejected(f'{rid}: not an approved rig ({sorted(RIGS)})')
        f = f'{W}/{R["file"]}'
        if not os.path.exists(f) or _sha(f) != R['sha256']: raise HandsRejected(f'{rid}: rig file missing or sha256 mismatch')
        out['rig'] = dict(id=rid, file=f, sha256=R['sha256'], hand_poses=f'{W}/{R["hand_poses"]}', default_hand_pose='RELAXED')
    c = scene.get('carry')
    if c:
        if not rid: raise HandsRejected('carry needs a rig with finger bones (character_rig)')
        L = json.load(open(props_path))['props'].get(c['prop'])
        if not L or L.get('status') not in ('approved', 'approved-delegated'): raise HandsRejected(f"{c['prop']}: not approved in the asset library")
        pf = f"{W}/library/{L['file']}"
        if not os.path.exists(pf) or _sha(pf) != L['sha256']: raise HandsRejected(f"{c['prop']}: prop file missing or sha256 mismatch")
        gf = f"{W}/{RIGS[rid]['grips']}/{c['prop']}.json"
        if not os.path.exists(gf): raise HandsRejected(f"{c['prop']}: no stored grip for {rid} ({os.path.relpath(gf, W)})")
        G = json.load(open(gf))
        if G.get('rig_sha256') != RIGS[rid]['sha256'] or G.get('prop_sha256') != L['sha256']: raise HandsRejected(f"{c['prop']}: grip was solved for another rig/prop file")
        if any(p.get('id') == c['prop'] for p in scene.get('placed_props', [])): raise HandsRejected(f"{c['prop']}: carried and also placed in the set (one case only)")
        out['carry'] = dict(prop=c['prop'], prop_file=pf, prop_sha256=L['sha256'], prop_collection=L['collection'], grip=G, grip_file=os.path.relpath(gf, W),
                            side=G['side'], abduct_deg=float(c.get('abduct_deg', 0.0)), **CARRY)
    hp = scene.get('hold_pose') or {}
    if hp.get('grip'):
        if not rid: raise HandsRejected('a finger grip needs a rig with finger bones (character_rig)')
        out['hold_grip'] = hp['grip']
    return out


# ------------------------------------------------------------------ Blender side
def rig_file(P, default):
    """the character file the compiler opens: the scene's approved rig (hash checked again) or the default (MC_01 v3 candidate)."""
    R = (P['stage6'].get('hands') or {}).get('rig')
    if not R: return default
    if _sha(R['file']) != R['sha256']: raise RuntimeError(f"{R['id']}: rig file changed")
    return R['file']


def relink_textures():
    """the approved v3.1 file stores its texture paths relative to the folder it was built in ('//../home/claude/work/MC01_v3/...'),
    so they don't resolve from rigs/MC01_v3_1/. They are the unchanged MC_01 v3 master textures: point each missing image at
    MC01_v3/textures/<same file name> (read in place, never written; in memory only, the rig file is not changed)."""
    import bpy
    done, missing = [], []
    for im in bpy.data.images:
        if not im.filepath or im.packed_file or os.path.exists(bpy.path.abspath(im.filepath)): continue
        f = f'{W}/MC01_v3/textures/{os.path.basename(bpy.path.abspath(im.filepath))}'
        if os.path.exists(f): im.filepath = f; done.append(os.path.basename(f))
        else: missing.append(im.filepath)
    return dict(relinked=len(done), missing=missing)


def finger_bones(arm): return [b.name for b in arm.data.bones if any(f'Hand{f}' in b.name for f in FINGERS)]


def hand_pose(path, pose, side):
    """library hand pose -> {bone: quaternion (w,x,y,z)} for one side."""
    return {b: list(q) for b, q in json.load(open(path))['poses'][pose]['bones'][side].items()}


def _flip(side): return (lambda e: (e[0], -e[1], -e[2])) if side == 'Right' else (lambda e: e)


def _limits_handle(side):
    """briefcase handle (O22 grip test): four fingers wrap from nearly open to a fist, the thumb closes over the index."""
    fl = _flip(side); F4 = FINGERS[1:]
    st = {f: [fl((-5, 0, 0))] * 3 for f in F4}; st['Thumb'] = [fl((-5, 0, 10)), fl((0, 0, 0)), fl((0, 0, 0))]
    mx = {f: [fl((95, 0, 0)), fl((110, 0, 0)), fl((90, 0, 0))] for f in F4}; mx['Thumb'] = [fl((10, 0, -25)), fl((30, 0, 0)), fl((55, 0, 0))]
    return st, mx


def _limits_pad(side):
    """game controller (O22 grip test): fingers wrap the grips, thumbs come to rest on top."""
    fl = _flip(side); F4 = FINGERS[1:]
    st = {f: [fl((0, 0, 0))] * 3 for f in F4}; st['Thumb'] = [fl((-25, 0, 30)), fl((-10, 0, 0)), fl((-10, 0, 0))]
    mx = {f: [fl((85, 0, 0)), fl((105, 0, 0)), fl((80, 0, 0))] for f in F4}; mx['Thumb'] = [fl((15, 0, -30)), fl((45, 0, 0)), fl((60, 0, 0))]
    return st, mx


def _grab():
    import sys
    p = f'{W}/tools/finger_rig'
    if p not in sys.path: sys.path.insert(0, p)
    import grab
    return grab


def pose_armature(arm, fr, order, fingers=None):
    from mathutils import Matrix, Quaternion
    import bpy
    for pb in order:
        if pb.name in fr: pb.matrix = Matrix(fr[pb.name]) @ pb.bone.matrix_local; bpy.context.view_layer.update()
    for b, q in (fingers or {}).items(): arm.pose.bones[b].rotation_quaternion = Quaternion(q)
    bpy.context.view_layer.update()


# ---- carry layer (matrices only; same maths as tools/finger_rig/grip_briefcase_walk.py)
def _carry_fns(arm, C):
    from mathutils import Matrix, Vector
    side = C['side']; REST = arm.data.bones; Ra = arm.matrix_world.to_3x3(); Cin = Matrix(C['grip']['case_in_hand']); hn = f'mixamorig:{side}Hand'
    sub = lambda fr: [n for n in fr if n.startswith(f'mixamorig:{side}') and any(k in n for k in ('Arm', 'ForeArm', 'Hand'))]
    head = lambda fr, n: fr[n] @ REST[n].head_local

    def fwd_of(fr):
        L = Ra @ (head(fr, 'mixamorig:LeftUpLeg') - head(fr, 'mixamorig:RightUpLeg')); L.z = 0; L.normalize(); return L.cross(Vector((0, 0, 1)))

    def level_wrist(fr):
        Ha = fr[hn] @ REST[hn].matrix_local
        Xw = (Ra @ (Ha.to_3x3() @ Cin.to_3x3()).col[0]).normalized(); tgt = Vector((Xw.x, Xw.y, 0)).normalized()
        ax, ang = Xw.rotation_difference(tgt).to_axis_angle(); ang = min(ang * C['wrist_level'], math.radians(C['wrist_max_deg']))
        axa = (Ra.inverted() @ ax).normalized(); piv = head(fr, hn)
        T = Matrix.Translation(piv) @ Matrix.Rotation(ang, 4, axa) @ Matrix.Translation(-piv)
        return {n: (T @ m if n.startswith(hn) else m) for n, m in fr.items()}

    def carry(fr, twist):
        sh, el = head(fr, f'mixamorig:{side}Arm'), head(fr, f'mixamorig:{side}ForeArm'); S = set(sub(fr))
        T = Matrix.Translation(sh) @ Matrix.Rotation(twist, 4, (el - sh).normalized()) @ Matrix.Translation(-sh)
        fr = {n: (T @ m if n in S else m) for n, m in fr.items()}
        if C['abduct_deg']:
            F = fwd_of(fr); F = (Ra.inverted() @ F).normalized(); ang = math.radians(C['abduct_deg']) * (1 if side == 'Left' else -1)
            T = Matrix.Translation(sh) @ Matrix.Rotation(ang, 4, F) @ Matrix.Translation(-sh)
            fr = {n: (T @ m if n in S else m) for n, m in fr.items()}
        return level_wrist(fr)

    def hand_world(fr): return arm.matrix_world @ (fr[hn] @ REST[hn].matrix_local)
    return carry, fwd_of, hand_world


def carry_layer(mats, arm, C, fps):
    """mats (list of {bone: 4x4 list}) -> carried mats, case root matrices per frame, report. Pure maths on the take's bone matrices."""
    import numpy as np
    from mathutils import Matrix, Vector, Quaternion
    if C.get('lock_arm', True): mats = lock_arms(mats, (C['side'],))   # a carried case keeps the arm hanging: gestures/walk swing don't lift it
    M = [{n: Matrix(m) for n, m in fr.items()} for fr in mats]
    carry, fwd_of, hand_world = _carry_fns(arm, C); Cin = Matrix(C['grip']['case_in_hand']); HZ = C['grip']['handle_z']
    best = None
    for deg in range(*C['twist_search_deg']):                   # the twist that runs the handle forward-back (and level) over the scene
        e = []
        for fr in M[::6]:
            X = (hand_world(carry(fr, math.radians(deg))) @ Cin).to_3x3().col[0].normalized(); e.append(1 - abs(X.dot(fwd_of(fr))) + abs(X.z))
        e = float(np.mean(e))
        if best is None or e < best[0]: best = (e, deg)
    tw = math.radians(best[1]); M = [carry(fr, tw) for fr in M]
    Rs = [hand_world(fr) @ Cin for fr in M]
    P = np.array([list(R @ Vector((0, 0, HZ))) for R in Rs]); A = np.array([list(R.to_3x3().col[0].normalized()) for R in Rs])
    dt = 1 / fps; Lp = C['pendulum_length_m']; zeta = C['damping']; wn = math.sqrt(9.81 / Lp)
    acc = np.gradient(np.gradient(P, dt, axis=0), dt, axis=0); th = om = 0.0; TH = []
    for _ in range(2):                                         # second pass starts from the first pass's end state (steady swing)
        TH = []
        for i in range(len(P)):
            X = A[i]; up = np.array([0, 0, 1.0]); Z0 = up - X * (up @ X); Z0 /= np.linalg.norm(Z0); E = np.cross(Z0, X); aE = acc[i] @ E
            for _ in range(10):
                al = -(wn ** 2) * math.sin(th) - aE / Lp * math.cos(th) - 2 * zeta * wn * om; om += al * dt / 10; th += om * dt / 10
            TH.append(th)
    psi = []                                                   # how far the hanging case turns the handle inside his fist
    for i in range(len(P)):
        X = Vector(A[i]); up = Vector((0, 0, 1)); Z0 = (up - X * up.dot(X)).normalized(); Z = Quaternion(X, TH[i]) @ Z0
        Rr = Rs[i].to_3x3(); psi.append(math.atan2(Rr.col[2].cross(Z).dot(X), Rr.col[2].dot(Z)))
    psi = np.array(psi); med = float(np.median(psi)); lim = math.radians(C['turn_in_fist_deg'])
    psc = np.clip(psi, med - lim, med + lim); k_mid = int(np.argmin(np.abs(psi - med)))   # a closed fist lets the handle turn only so far
    cases = []
    for i in range(len(P)):
        Rr = Rs[i].to_3x3(); X = Rr.col[0].normalized(); Z = (Quaternion(X, float(psc[i])) @ Rr.col[2]).normalized(); Y = Z.cross(X)
        cases.append(Matrix.Translation(Vector(P[i])) @ Matrix((X, Y, Z)).transposed().to_4x4() @ Matrix.Translation((0, 0, -HZ)))
    out = [{n: [list(r) for r in m] for n, m in fr.items()} for fr in M]
    rep = dict(prop=C['prop'], side=C['side'], arm_locked=C.get('lock_arm', True), grip_file=C['grip_file'], carry_twist_deg=best[1], twist_misalignment=round(best[0], 3), abduct_deg=C['abduct_deg'],
               wrist_level=C['wrist_level'], pendulum=dict(length_m=Lp, damping=zeta), swing_deg=[round(math.degrees(min(TH)), 2), round(math.degrees(max(TH)), 2)],
               finger_fit_frame=k_mid, handle_turn_in_fist_deg=round(math.degrees(med), 2), turn_limit_deg=C['turn_in_fist_deg'],
               frames_at_turn_limit=int((np.abs(psi - psc) > 1e-6).sum()))
    return out, [[list(r) for r in c] for c in cases], rep


import contextlib
@contextlib.contextmanager
def full_skin():
    """the v3.1 underarm Mask modifier (O26) drops hidden skin vertices from the evaluated mesh; the contact maths index the whole
    skin, so masks are off (viewport evaluation only, render untouched) while measuring."""
    import bpy
    ms = [m for m in bpy.data.objects['Arms'].modifiers if m.type == 'MASK' and m.show_viewport]
    for m in ms: m.show_viewport = False
    bpy.context.view_layer.update()
    try: yield
    finally:
        for m in ms: m.show_viewport = True
        bpy.context.view_layer.update()


def close_fingers(arm, side, prop_objs, kind, margin):
    """contact solver on the current pose -> ({bone: quat}, solver report)."""
    grab = _grab(); st, mx = _limits_handle(side) if kind == 'handle' else _limits_pad(side)
    with full_skin():
        _, rep = grab.close_on(arm, __import__('bpy').data.objects['Arms'], side, grab.prop_bvh(prop_objs), st, mx, fingers=FINGERS[1:] + ('Thumb',), margin=margin)
    # every joint of that hand as the solver left it (a joint already touching at its start angle keeps the start angle)
    return {f'mixamorig:{side}Hand{f}{i}': list(arm.pose.bones[f'mixamorig:{side}Hand{f}{i}'].rotation_quaternion) for f in FINGERS for i in (1, 2, 3)}, rep


HANDLE_MARGIN = 0.0015                                 # finger skin stops 1.5 mm off the handle (O22 static grip)
FIT_EVERY = 4                                          # carry: fingers re-closed on the handle every 4th frame (QC samples every 5th)


def carry_finger_track(sc, arm, order, mats, base, side, handle_objs, NF):
    """the handle turns inside the hand as the case hangs and swings, so the fingers are closed on it at key frames (every FIT_EVERY
    frames + the last) and slerped between keys -> per-frame {bone: quat} for the carrying hand, + a solver summary."""
    from mathutils import Quaternion
    keys = sorted(set(range(0, NF, FIT_EVERY)) | {NF - 1}); sol = {}
    for f in keys:
        sc.frame_set(f); pose_armature(arm, mats[f], order, base); sol[f], _ = close_fingers(arm, side, handle_objs, 'handle', HANDLE_MARGIN)
    track = []
    for f in range(NF):
        k0 = max(k for k in keys if k <= f); k1 = min(k for k in keys if k >= f); t = 0.0 if k1 == k0 else (f - k0) / (k1 - k0)
        track.append({b: list(Quaternion(sol[k0][b]).slerp(Quaternion(sol[k1][b]), t)) for b in sol[k0]})
    return track, dict(fit_frames=len(keys), every=FIT_EVERY, margin_mm=HANDLE_MARGIN * 1000)


def handle_objects(objs): return [o for o in objs if o.name.split('.')[0] == 'handle']


# ---- controller: arms locked to the torso, pad rides with the hands
ARMCHAIN = [f'mixamorig:{sd}{b}' for sd in ('Left', 'Right') for b in ('Shoulder', 'Arm', 'ForeArm', 'Hand')]
PARENT = {'Shoulder': 'mixamorig:Spine2', 'Arm': 'Shoulder', 'ForeArm': 'Arm', 'Hand': 'ForeArm'}


def lock_arms(mats, sides=('Left', 'Right')):
    """holding a pad (or carrying a case), each arm bone keeps its frame-0 pose relative to its parent:
    M_c(f) = M_p(f) @ M_p(0)^-1 @ M_c(0) (rest cancels)."""
    import numpy as np
    out = [dict(fr) for fr in mats]; f0 = {n: np.array(m) for n, m in mats[0].items()}
    for fr in out:
        for sd in sides:
            for b in ('Shoulder', 'Arm', 'ForeArm', 'Hand'):
                n = f'mixamorig:{sd}{b}'; p = PARENT[b] if b == 'Shoulder' else f'mixamorig:{sd}{PARENT[b]}'
                fr[n] = (np.array(fr[p]) @ np.linalg.inv(f0[p]) @ f0[n]).tolist()
    return out


def pads_follow_hands(arm, mats, pads):
    """the pad keeps its frame-0 place between the palms: pad(f) = H(f) @ H(0)^-1 @ pad(0), H = the mean of both hand frames."""
    from mathutils import Matrix
    REST = arm.data.bones

    def H(fr):
        L = arm.matrix_world @ (Matrix(fr['mixamorig:LeftHand']) @ REST['mixamorig:LeftHand'].matrix_local)
        R = arm.matrix_world @ (Matrix(fr['mixamorig:RightHand']) @ REST['mixamorig:RightHand'].matrix_local)
        q = L.to_quaternion().slerp(R.to_quaternion(), 0.5); m = q.to_matrix().to_4x4(); m.translation = (L.translation + R.translation) / 2; return m
    H0i = H(mats[0]).inverted(); p0 = Matrix(pads[0])
    return [[list(r) for r in (H(fr) @ H0i @ p0)] for fr in mats]


# ---- QC data (after the scene is keyed)
BOX = ((-0.21, 0.21), (-0.055, 0.055), (0.0, 0.30))           # briefcase body in its root frame (ep_briefcase dims 0.43 x 0.13 x 0.375 incl. handle)


def _sd_box(p):
    q = [max(lo - c, 0, c - hi) for c, (lo, hi) in zip(p, BOX)]; out = math.sqrt(sum(x * x for x in q))
    return out if out > 0 else -min(min(c - lo, hi - c) for c, (lo, hi) in zip(p, BOX))


def _sd_box_np(q):
    import numpy as np
    lo = np.array([b[0] for b in BOX]); hi = np.array([b[1] for b in BOX])
    d = np.maximum(np.maximum(lo - q, q - hi), 0); out = np.linalg.norm(d, axis=1)
    inside = -np.minimum(q - lo, hi - q).min(axis=1)
    return np.where(out > 0, out, inside)


def _skin(o, dg):
    import numpy as np
    e = o.evaluated_get(dg); me = e.to_mesh(); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); e.to_mesh_clear()
    M = np.array(o.matrix_world); return co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]


def _static_bvh(objs):
    import bpy
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); V, F = [], []
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh(); off = len(V)
        V += [tuple(o.matrix_world @ v.co) for v in me.vertices]; F += [tuple(off + i for i in p.vertices) for p in me.polygons]; e.to_mesh_clear()
    return BVHTree.FromPolygons(V, F) if F else None


def sample_frames(NF): return sorted(set(range(0, NF, SAMPLE_EVERY)) | {NF - 1})


def measure(sc, arm, NF, grips, case=None, body_objs=(), env_objs=()):
    """grips: [(side, prop objects)] whose finger contact is measured; case: (root empty, case objects) for a carried case.
    Per sampled frame: finger skin min distance (mm) + touching digits per side, and for a carried case its clearance to Joe's
    legs/outfit, overlap with the set, and its lowest point above the floor."""
    import bpy, numpy as np
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    with full_skin(): return _measure(sc, arm, NF, grips, case, body_objs, env_objs)


def _measure(sc, arm, NF, grips, case, body_objs, env_objs):
    import bpy, numpy as np
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    grab = _grab(); arms = bpy.data.objects['Arms']; env_bvh = _static_bvh(env_objs) if case else None; out = []
    for f in sample_frames(NF):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); r = dict(frame=f)
        for side, objs in grips:
            con = grab.contact_report(arms, grab.prop_bvh(objs), side)
            r[side] = dict(min_mm={k: v['min_mm'] for k, v in con.items()}, touching=[k for k, v in con.items() if v['min_mm'] <= TOUCH_MM])
        if case:
            root, cobj = case; Ci = np.array(root.matrix_world.inverted()); clear = 1e9
            for o in body_objs:
                q = _skin(o, dg) @ Ci[:3, :3].T + Ci[:3, 3]; clear = min(clear, float(_sd_box_np(q).min()))
            r['body_clearance_mm'] = round(clear * 1000, 1)
            r['case_bottom_mm'] = round(min((o.matrix_world @ Vector(c)).z for o in cobj if o.type == 'MESH' for c in o.bound_box) * 1000, 1)
            if env_bvh:
                Mw = root.matrix_world; (x0, x1), (y0, y1), (z0, z1) = BOX
                V = [tuple(Mw @ Vector((x, y, z))) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
                Fq = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
                r['set_overlap'] = len(BVHTree.FromPolygons(V, Fq).overlap(env_bvh))
        out.append(r)
    return out

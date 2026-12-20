# MC_01 Stage 6 — owner-approved dance clips inside a scene (owner O27-O29, 2026-12-20: JOE_DANCE_REF_01 approved; in EP001 it
# replaces the hobbies beat, played whole and uninterrupted after "his hobbies,").
#  * Scene field `dance: {motion, file, sha256}`: a reoddity_motion/1 clip (quaternion pose-bone basis per bone + Hips location, MC_01
#    v3.1 skeleton incl. fingers) played 1:1 over the LAST `frames` frames of the scene, so the scene cut lands on the dance's last frame.
#  * Joe keeps his place: the clip is moved (horizontally, in armature space) so its hips start where his idle hips are.
#  * The idle eases into the clip's first pose over BLEND frames before it starts (joint-space slerp); the clip itself is untouched.
#  * Fingers follow the clip; before it they hold RELAXED and ease into its first pose with the body.
#  * lead_in "hold" (owner O32, preview v11 review: nothing may move while the last caption before the dance is up): no blend; from the
#    scene's first frame (a cut) Joe already stands in the clip's first pose and holds it still until the clip starts.
import os, json, hashlib
BLEND = 12                                              # frames of idle -> first dance pose before the dance starts


class DanceRejected(Exception): pass


def resolve(scene, epdir):
    d = scene['dance']; f = d['file'] if os.path.isabs(d['file']) else os.path.join(epdir, d['file'])
    if not os.path.exists(f) or hashlib.sha256(open(f, 'rb').read()).hexdigest() != d['sha256']: raise DanceRejected(f"{d['motion']}: motion file missing or sha256 mismatch")
    M = json.load(open(f))
    if M.get('schema') != 'reoddity_motion/1' or M.get('id') != d['motion'] or M.get('fps') != 30: raise DanceRejected(f"{d['motion']}: not a 30 fps reoddity_motion/1 clip of that id")
    if scene.get('character_rig') != 'MC01_v3_1' or 'MC_01 v3.1' not in M.get('skeleton', ''): raise DanceRejected(f"{d['motion']}: needs the MC_01 v3.1 rig (character_rig) it was made for")
    if scene.get('hold_pose') or scene.get('carry'): raise DanceRejected(f"{d['motion']}: a dance can't share the scene with a held pose or a carry")
    if d.get('lead_in', 'blend') not in ('blend', 'hold'): raise DanceRejected(f"{d['motion']}: lead_in must be blend or hold")
    return dict(motion=d['motion'], file=f, sha256=d['sha256'], frames=M['frames'], approval=d.get('approval'), lead_in=d.get('lead_in', 'blend'))


def apply(body, spec, arm, NF, heading_rad, M_take):
    """Blender side, on an armature of the scene's rig (any object transform: matrices are armature space).
    body: Stage 4.1 cache {mats, states}. Returns (body with the dance in its last frames, per-frame finger quats, report)."""
    import bpy, math
    from mathutils import Matrix, Vector, Quaternion
    import stage6_pose_hold as PH
    D = json.load(open(spec['file'])); n = D['frames']
    if n > NF: raise DanceRejected(f"{spec['motion']}: {n} frames, scene has {NF}")
    d0 = NF - n; bones = D['bones']; order = sorted(arm.pose.bones, key=lambda b: len(b.parent_recursive))
    for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
    body_names = list(body['mats'][0])
    fingers = [b for b in bones if b not in body['mats'][0]]

    def set_basis(rot, loc):
        for b, q in zip(bones, rot): arm.pose.bones[b].rotation_quaternion = Quaternion(q)
        arm.pose.bones['mixamorig:Hips'].location = Vector(loc); bpy.context.view_layer.update()

    def mats_now(): return {b: arm.pose.bones[b].matrix @ arm.data.bones[b].matrix_local.inverted() for b in body_names}

    def set_mats(fr):
        for pb in order:
            if pb.name in fr: pb.matrix = Matrix(fr[pb.name]) @ pb.bone.matrix_local; bpy.context.view_layer.update()

    def basis_now(): return {b: (arm.pose.bones[b].rotation_quaternion.copy(), arm.pose.bones[b].location.copy()) for b in body_names}
    for pb in arm.pose.bones: pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0)
    dm = []
    for f in range(n): set_basis(D['rotation'][f], D['hips_location'][f]); dm.append(mats_now())
    hips = lambda fr: fr['mixamorig:Hips'] @ arm.data.bones['mixamorig:Hips'].head_local
    hold = spec.get('lead_in') == 'hold'
    i0 = 0 if hold else max(0, d0 - BLEND); off = hips({k: Matrix(v) for k, v in body['mats'][i0].items()}) - hips(dm[0]); off.z = 0
    T = Matrix.Translation(off); dm = [{b: T @ m for b, m in fr.items()} for fr in dm]
    mats = [dict(fr) for fr in body['mats']]
    for f in range(n): mats[d0 + f] = {b: [list(r) for r in m] for b, m in dm[f].items()}
    set_mats(dm[0]); b1 = basis_now(); blend = [] if hold else list(range(i0, d0)); held = list(range(d0)) if hold else []
    for f in held: mats[f] = {b: [list(r) for r in m] for b, m in dm[0].items()}
    for k, f in enumerate(blend):                                     # idle -> first dance pose, joint space, smoothstep
        u = (k + 1) / (len(blend) + 1); u = u * u * (3 - 2 * u)
        set_mats({b: Matrix(m) for b, m in body['mats'][f].items()}); b0 = basis_now()
        for b in body_names:
            pb = arm.pose.bones[b]; pb.rotation_quaternion = b0[b][0].slerp(b1[b][0], u); pb.location = b0[b][1].lerp(b1[b][1], u)
        bpy.context.view_layer.update(); mats[f] = {b: [list(r) for r in m] for b, m in mats_now().items()}
    rest = {b.name: dict(head=list(b.head_local), tail=list(b.tail_local), parent=b.parent.name if b.parent else None) for b in arm.data.bones if b.name in body['mats'][0]}
    M = Matrix(M_take); states = list(body['states'])
    for f in held + blend + list(range(d0, NF)):
        fr = {b: Matrix(m) for b, m in mats[f].items()}
        states[f] = dict(body['states'][f], **PH.states_of(fr, rest, M, heading_rad)); states[f]['dance'] = spec['motion'] if f >= d0 else None
    fq0 = {b: q for b, q in zip(bones, D['rotation'][0]) if b in fingers}; ftrack = []
    for f in range(NF):
        if f >= d0: ftrack.append({b: q for b, q in zip(bones, D['rotation'][f - d0]) if b in fingers})
        elif f in held: ftrack.append(dict(fq0))
        elif f in blend:
            u = (blend.index(f) + 1) / (len(blend) + 1); u = u * u * (3 - 2 * u)
            ftrack.append({b: list(Quaternion((1, 0, 0, 0)).slerp(Quaternion(q), u)) for b, q in fq0.items()})
        else: ftrack.append(None)
    rep = dict(motion=spec['motion'], sha256=spec['sha256'], frames=n, scene_frames=[d0, NF - 1], lead_in=spec.get('lead_in', 'blend'), blend_frames=len(blend), held_frames=len(held), offset_m=[round(off.x, 3), round(off.y, 3)])
    return dict(body, mats=mats, states=states, key=f"{body.get('key')}+{spec['motion']}"), ftrack, rep

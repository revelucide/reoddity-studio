"""Stage 6 cast and wardrobe (owner O9, 2026-12-17): library characters and outfits in a scene.

A scene may list
    "wardrobe": "MC01_outfit_office"                       Joe wears this library outfit (his tee, shorts and sneakers are hidden)
    "cast": [{"id": "CH02_boss", "pos": [x, y], "heading": deg, "expression": "smug grin"}]
                                                           extra library characters standing at a mark with a small idle;
                                                           a prop_insert with prop=<id>, anchor face|look_at|body frames them
Library: library/characters/library_characters.json. Only status approved entries whose sha256 matches are used. Joe's own
objects are never edited: the outfit's meshes are separate objects deformed by Joe_Rig (not parented, so the character
fingerprint is unchanged), and his tee/shorts/sneakers are only hidden.
QC numbers this module reports (stage6_qc judges them):
  wardrobe.clip_max_frac  largest share, over sampled frames, of the skin vertices the outfit covers at rest that end up
                          outside it and visible (cloth within 3 cm behind it, or nothing within 10 cm in front of
                          it); skin folded inside a bend under closed cloth is not counted
  wardrobe.see_through    sampled frames where a horizontal ray at waist..chest height passes through Joe (a gap between
                          garments over a part of the body the base model leaves open)
  cast[i].min_clear_m     closest approach of Joe's hips to the extra character's mark over the scene
"""
import json, math, os, hashlib

ENGINE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(ENGINE))
LIB = f'{ROOT}/library/characters'
OK_STATUS = ('approved',)
HIDE_WITH_OUTFIT = ('TShirt', 'Shorts', 'Shoes')
CLIP_MAX = 0.01          # report threshold used by stage6_qc (1 % of covered skin vertices in any sampled frame)
CLIP_TOL = 0.002          # an outfit built on Joe's own garment meshes may clip this much more than his approved clothes
CAST_CLEAR_M = 0.70      # Joe's hips never come closer than this to an extra character's mark
POKE_DEPTH = 0.03        # m: cloth this close behind an uncovered skin vertex = skin through the cloth
OPEN_M = 0.10            # m: nothing in front of an uncovered skin vertex within this = it shows


class CastRejected(Exception): pass


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def library():
    f = f'{LIB}/library_characters.json'
    return json.load(open(f))['entries'] if os.path.exists(f) else {}


def _entry(lib, cid, kind):
    L = lib.get(cid)
    if not L: raise CastRejected(f'{cid}: not in the character library')
    if L.get('kind') != kind: raise CastRejected(f'{cid}: is a {L.get("kind")}, not a {kind}')
    if L.get('status') not in OK_STATUS: raise CastRejected(f'{cid}: status {L.get("status")!r} (only owner-approved designs)')
    f = f'{LIB}/{L["file"]}'
    if not os.path.exists(f): raise CastRejected(f'{cid}: file missing {L["file"]}')
    if sha(f) != L['sha256']: raise CastRejected(f'{cid}: sha256 mismatch for {L["file"]}')
    return dict(L, path=f)


def _inside(p, poly):
    x, y = p; c = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / ((y2 - y1) or 1e-12) + x1: c = not c
    return c


def resolve(scene, env, lib=None):
    """Validated wardrobe/cast for a scene: dict(wardrobe=..., cast=[...]) (paths + sha), or {} when the scene uses neither."""
    lib = library() if lib is None else lib; out = {}
    if scene.get('wardrobe'):
        W = _entry(lib, scene['wardrobe'], 'outfit')
        out['wardrobe'] = dict(id=scene['wardrobe'], file=W['path'], sha256=W['sha256'], collection=W['collection'], hides=W.get('hides', list(HIDE_WITH_OUTFIT)),
                              same_geometry_as=list(W.get('same_geometry_as', [])))
    x0, y0, x1, y1 = env['room']['bounds']; cast = []
    for c in scene.get('cast', []):
        C = _entry(lib, c['id'], 'character'); x, y = (float(v) for v in c['pos'][:2])
        if not (x0 + 0.35 <= x <= x1 - 0.35 and y0 + 0.35 <= y <= y1 - 0.35): raise CastRejected(f'{c["id"]}: ({x}, {y}) is outside the room or against a wall')
        for p in env['props']:
            fw = p.get('footprint_world') or []
            if fw and p.get('mounted') != 'wall':
                ring = [(x + 0.25 * math.cos(a), y + 0.25 * math.sin(a)) for a in [k * math.pi / 4 for k in range(8)]] + [(x, y)]
                if any(_inside(q, [tuple(v) for v in fw]) for q in ring): raise CastRejected(f'{c["id"]}: stands in {p["id"]}')
        ex = c.get('expression', 'neutral')
        if ex not in C['expressions']: raise CastRejected(f'{c["id"]}: expression {ex!r} not in {sorted(C["expressions"])}')
        rec = dict(id=c['id'], asset=c['id'], library=True, type='character', pos=[x, y, 0.0], rot_deg=float(c.get('heading', 0.0)), height=1.85, mounted='floor',
                   anchors={'face': [x, y, 1.56], 'look_at': [x, y, 1.45], 'body': [x, y, 1.05]},
                   footprint_world=[[round(x + dx, 4), round(y + dy, 4)] for dx, dy in ((-0.25, -0.25), (0.25, -0.25), (0.25, 0.25), (-0.25, 0.25))])
        cast.append(dict(id=c['id'], record=rec, file=C['path'], sha256=C['sha256'], collection=C['collection'], rig=C['rig'], faces=C['faces'],
                         pos=[x, y], heading=float(c.get('heading', 0.0)), expression=ex, shape_keys=C['expressions'][ex],
                         head=C.get('head_attitude', {}).get(ex, [0.0, 0.0])))
    if cast: out['cast'] = cast
    return out


def add_to_env(env, plan):
    """Extra characters become env floor items (id = library id, anchors face/look_at/body): cameras keep clear of them and a
    prop_insert can frame them like any prop."""
    for c in plan.get('cast', []): env['props'].append(c['record'])


def _append(path, coll):
    import bpy
    with bpy.data.libraries.load(path, link=False) as (src, dst): dst.collections = [coll]
    return dst.collections[0]


def apply_wardrobe(W, sc, arm):
    """Link the outfit collection into the scene, drive its meshes with the scene's Joe_Rig, hide Joe's own clothes."""
    import bpy
    from mathutils import Matrix
    if sha(W['file']) != W['sha256']: raise RuntimeError(f'{W["id"]}: library file changed since SCENE_ASSEMBLY')
    before = set(bpy.data.objects); c = _append(W['file'], W['collection']); sc.collection.children.link(c)
    extra = [o for o in set(bpy.data.objects) - before if o not in set(c.all_objects)]   # the library's own copy of the rig
    names = []
    for o in c.all_objects:
        o.parent = None; o.matrix_world = arm.matrix_world.copy()         # authored in Joe_Rig's rest space: sit where the rig sits
        for md in o.modifiers:
            if md.type == 'ARMATURE': md.object = arm
        names.append(o.name)
    for o in extra:
        if o.type == 'ARMATURE': bpy.data.objects.remove(o)
    for n in W['hides']:
        o = bpy.data.objects.get(n)
        if o: o.hide_render = o.hide_viewport = True
    mats = sorted({m.name for o in c.all_objects if o.type == 'MESH' for m in o.data.materials if m})
    if any(not m.startswith('LIB_') for m in mats): raise RuntimeError(f'{W["id"]}: non-library materials {mats}')
    kept = [n for n in HIDE_WITH_OUTFIT if n not in W['hides'] and n in bpy.data.objects]   # Joe's own clothes still worn
    return names, dict(id=W['id'], sha256=W['sha256'], objects=len(names), hidden=list(W['hides']), materials=mats, kept=kept,
                       same_geometry_as=list(W.get('same_geometry_as', [])))


def wardrobe_clip(rep, worn, NF):
    """clip_measure of what Joe wears in the scene (the outfit plus any of his own clothes it leaves on). An outfit that
    reuses Joe's approved garment meshes unchanged (same_geometry_as) is held to what his own clothes measure in the same
    scene: it may not be worse than the approved look (+ CLIP_TOL), even where that is above CLIP_MAX."""
    cl = clip_measure(('Legs', 'Arms'), list(worn) + rep['kept'], NF)
    if rep.get('same_geometry_as'):
        import bpy
        own = [bpy.data.objects[n] for n in HIDE_WITH_OUTFIT if n in bpy.data.objects]; was = [o.hide_viewport for o in own]
        for o in own: o.hide_viewport = False                          # hidden objects are not posed by the depsgraph
        try: base = clip_measure(('Legs', 'Arms'), [o.name for o in own], NF)
        finally:
            for o, h in zip(own, was): o.hide_viewport = h
        cl['baseline'] = dict(of=list(HIDE_WITH_OUTFIT), max_frac=base['max_frac'], see_through=base['see_through'])
        cl['limit'] = round(max(CLIP_MAX, base['max_frac'] + CLIP_TOL), 5)
    return cl


def apply_cast(C, sc, NF, fps):
    """One extra character at its mark: the library rig placed and given a slow idle (breathing, small head turns) plus
    its expression (shape keys within the face limits, set in the library entry)."""
    import bpy
    from mathutils import Matrix
    if sha(C['file']) != C['sha256']: raise RuntimeError(f'{C["id"]}: library file changed since SCENE_ASSEMBLY')
    c = _append(C['file'], C['collection']); sc.collection.children.link(c)
    rig = next(o for o in c.all_objects if o.name.startswith(C['rig']))
    rig.matrix_world = Matrix.Translation((C['pos'][0], C['pos'][1], 0.0)) @ Matrix.Rotation(math.radians(C['heading']), 4, 'Z')
    rig.animation_data_create(); act = bpy.data.actions.new(f'S6_CAST_{C["id"]}'); act.use_fake_user = True; rig.animation_data.action = act
    sp, hd = rig.pose.bones['mixamorig:Spine1'], rig.pose.bones['mixamorig:Head']
    for pb in (sp, hd): pb.rotation_mode = 'XYZ'
    p0, r0 = (math.radians(v) for v in C['head'])
    for f in range(0, NF, 4):
        t = f / fps
        sp.rotation_euler = (math.radians(1.0) * math.sin(2 * math.pi * t / 4.2), 0.0, 0.0); sp.keyframe_insert('rotation_euler', frame=f)
        hd.rotation_euler = (p0, math.radians(4.0) * math.sin(2 * math.pi * t / 7.5), r0); hd.keyframe_insert('rotation_euler', frame=f)
    faces = [o for o in c.all_objects if o.name in C['faces']]
    for o in faces:
        if o.data.shape_keys:
            for kb in o.data.shape_keys.key_blocks[1:]: kb.value = float(C['shape_keys'].get(kb.name, 0.0))
    bpy.context.view_layer.update()
    names = [o.name for o in c.all_objects]
    return names, rig, dict(id=C['id'], sha256=C['sha256'], pos=C['pos'], heading=C['heading'], expression=C['expression'], objects=len(names))


def cast_clearance(rig_joe, rig_x, NF, step=5):
    """Closest horizontal distance of Joe's hips to the extra character's root over the scene (baked action)."""
    import bpy
    sc = bpy.context.scene; best = 1e9; px, py = rig_x.matrix_world.translation[:2]
    for f in range(0, NF, step):
        sc.frame_set(f); h = rig_joe.matrix_world @ rig_joe.pose.bones['mixamorig:Hips'].head
        best = min(best, math.hypot(h.x - px, h.y - py))
    return round(best, 3)


BAND_STRETCH_NOTE = 0.20 # report: a worn band (belt) whose edges stretch more than this on any sampled frame is flagged for review


def band_stretch(names, NF, step=2):
    """Report only (v5 review: the belt tore on a walk). Worst edge-length change of each worn band (belt) against its rest
    mesh over the scene, every `step` frames: a stiff band that stretches a lot is splitting or shearing on screen."""
    import bpy
    sc = bpy.context.scene; out = {}
    for n in names:
        o = bpy.data.objects[n]; E = [tuple(e.vertices) for e in o.data.edges]; R = [v.co.copy() for v in o.data.vertices]
        L0 = [(R[i] - R[j]).length or 1e-6 for i, j in E]; worst = (0.0, 0)
        hid = o.hide_viewport; o.hide_viewport = False
        for f in range(0, NF, step):
            sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh()
            P = [v.co.copy() for v in me.vertices][:len(R)]; e.to_mesh_clear()
            r = max(abs((P[i] - P[j]).length / L0[k] - 1) for k, (i, j) in enumerate(E))
            if r > worst[0]: worst = (r, f)
        o.hide_viewport = hid; out[n] = dict(max=round(worst[0], 3), frame=worst[1], note_above=BAND_STRETCH_NOTE)
    return out


def clip_measure(skin_names, cloth_names, NF, step=10, reach=0.05):
    """Skin through cloth: skin vertices the outfit covers at rest (a ray along the vertex normal meets the cloth within
    `reach`) that are no longer covered in a sampled frame AND show: either the cloth lies just behind the skin (poked
    through, within POKE_DEPTH) or nothing (cloth or skin) is in front of it within OPEN_M. Skin folded deep inside a bend
    (back of the knee) with cloth and body closing over it is not counted: it cannot be seen. Returns dict(max_frac, worst_frame, covered, frames)."""
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    skins = [bpy.data.objects[n] for n in skin_names if n in bpy.data.objects]
    cloth = [bpy.data.objects[n] for n in cloth_names if bpy.data.objects[n].type == 'MESH']
    rig = bpy.data.objects['Joe_Rig']
    def holes(t, sk):
        """see-through: horizontal rays aimed at the hips axis (waist to chest) that pass through cloth and skin both"""
        h = rig.matrix_world @ rig.pose.bones['mixamorig:Hips'].head; n = 0
        for z in [h.z + 0.05 * k for k in range(-1, 8)]:
            for a in range(24):
                o = Vector((math.cos(a * math.pi / 12), math.sin(a * math.pi / 12), 0)); st = Vector((h.x, h.y, z)) + o * 0.6
                if t.ray_cast(st, -o, 1.2)[0] is None and sk.ray_cast(st, -o, 1.2)[0] is None: n += 1
        return n
    def state():
        dg.update(); V, Fc = [], []
        for o in cloth:
            e = o.evaluated_get(dg); me = e.to_mesh(); M = e.matrix_world; k = len(V)
            V += [M @ v.co for v in me.vertices]; Fc += [[k + i for i in p.vertices] for p in me.polygons]; e.to_mesh_clear()
        S = []
        for o in skins:
            e = o.evaluated_get(dg); me = e.to_mesh(); M = e.matrix_world; R = M.to_3x3()
            S += [(M @ v.co, (R @ v.normal).normalized()) for v in me.vertices]; e.to_mesh_clear()
        SV, SF = [], []
        for o in skins:
            e = o.evaluated_get(dg); me = e.to_mesh(); M = e.matrix_world; k = len(SV)
            SV += [M @ v.co for v in me.vertices]; SF += [[k + i for i in p.vertices] for p in me.polygons]; e.to_mesh_clear()
        return BVHTree.FromPolygons(V, Fc), S, BVHTree.FromPolygons(SV, SF)
    cur = sc.frame_current; sc.frame_set(0)
    for o in [bpy.data.objects[n] for n in ('Joe_Rig',) if n in bpy.data.objects]:
        pp = o.data.pose_position; o.data.pose_position = 'REST'
    t, S, _ = state(); cov = [i for i, (p, n) in enumerate(S) if t.ray_cast(p + n * 1e-4, n, reach)[0] is not None]
    for o in [bpy.data.objects[n] for n in ('Joe_Rig',) if n in bpy.data.objects]: o.data.pose_position = pp
    worst, wf, frames, hole_frames = 0.0, None, 0, []
    for f in range(0, NF, step):
        sc.frame_set(f); t, S, sk = state(); frames += 1
        out = 0
        for i in cov:
            p, n = S[i]
            if t.ray_cast(p + n * 1e-4, n, reach)[0] is not None: continue        # still under the cloth
            shallow = t.ray_cast(p - n * 1e-4, -n, POKE_DEPTH)[0] is not None    # cloth just behind it: skin poked through
            open_ = t.ray_cast(p + n * 2e-3, n, OPEN_M)[0] is None and sk.ray_cast(p + n * 2e-3, n, OPEN_M)[0] is None
            if shallow or open_: out += 1                                         # else: deep inside a fold (back of the
                                                                                  # knee, elbow), enclosed by cloth/body
        hn = holes(t, sk)
        if hn: hole_frames.append((f, hn))
        fr = out / max(1, len(cov))
        if fr > worst: worst, wf = fr, f
    sc.frame_set(cur)
    return dict(max_frac=round(worst, 5), worst_frame=wf, covered=len(cov), frames=frames, limit=CLIP_MAX, see_through=hole_frames[:20])

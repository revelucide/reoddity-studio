# MC_01 Stage 6 — C2 screen graphics (owner decision 2026-12-17, Q6: boss messages appear on Joe's monitor, filmed by the camera).
# A scene may list
#   "screen": {"host": "office_monitor", "show": [{"graphic": "ep_scr_great_news", "start": s, "end": s}, ...]}   (scene-local seconds)
# Graphics come from library/graphics/library_graphics.json (status approved / approved-delegated, sha256 checked). The host names a display
# surface of an approved environment (its object, face, centre and size); at compile time the object's real bounds must match the record,
# so a changed set can never receive a misplaced screen. Each graphic becomes an emissive plane just in front of the screen face,
# visible only inside its windows (keyframed, constant). The host also joins the env copy as prop 'screen' (anchors look_at/read_center
# at the screen centre, host = the furniture it stands on), so a directed prop_insert can film it and every insert/occlusion gate applies.
import os, json, math, hashlib
ENGINE = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(ENGINE))
LIB = f'{R}/library/graphics'; LIB_GRAPHICS = f'{LIB}/library_graphics.json'
OK_STATUS = ('approved', 'approved-delegated')
OFFSET = 0.0015                       # m in front of the screen face
class ScreenRejected(Exception): pass
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def library_graphics(): return json.load(open(LIB_GRAPHICS))
def resolve(scene, env, duration, lib=None):
    """validated screen plan: dict(host, record, show=[dict(graphic, file, sha256, start, end)]). record joins env['props']."""
    L = lib or library_graphics(); sp = scene['screen']; hid = sp.get('host')
    if hid not in L['hosts']: raise ScreenRejected(f'unknown screen host {hid}')
    H = L['hosts'][hid]
    if H['environment'] != scene['environment']: raise ScreenRejected(f'{hid} belongs to {H["environment"]}, scene is {scene["environment"]}')
    if not any(p['id'] == H['host_prop'] for p in env['props']): raise ScreenRejected(f'{hid}: host prop {H["host_prop"]} not in the environment')
    if any(p['id'] == 'screen' for p in env['props']): raise ScreenRejected('a prop named screen already exists')
    show = []; last = -1.0
    for w in sorted(sp.get('show', []), key=lambda w: w['start']):
        g = w.get('graphic')
        if g not in L['graphics']: raise ScreenRejected(f'unknown graphic {g}')
        G = L['graphics'][g]
        if G.get('status') not in OK_STATUS: raise ScreenRejected(f'{g}: status {G.get("status")} is not approved')
        f = f'{LIB}/{G["file"]}'
        if sha(f) != G['sha256']: raise ScreenRejected(f'{g}: file hash does not match the library record')
        a, b = float(w['start']), float(w['end'])
        if not (0.0 <= a < b <= duration + 1e-6): raise ScreenRejected(f'{g}: window {a}..{b} outside the scene (0..{duration})')
        if a < last - 1e-6: raise ScreenRejected(f'{g}: window overlaps the previous graphic')
        show.append(dict(graphic=g, file=f, sha256=G['sha256'], start=a, end=b)); last = b
    if not show: raise ScreenRejected('screen: nothing to show')
    c, n, (w_, h_) = H['center'], H['normal'], H['size']
    yaw = math.degrees(math.atan2(n[0], -n[1])) + 180.0               # front of a library asset faces -Y; rotate to face along the normal
    rx, ry = n[1], -n[0]                                                # in-plane horizontal axis
    fw = [[round(c[0] + s * rx * w_ / 2 + t * n[0] * 0.01, 4), round(c[1] + s * ry * w_ / 2 + t * n[1] * 0.01, 4)] for s, t in ((-1, 0), (1, 0), (1, 1), (-1, 1))]
    rec = dict(id='screen', asset=hid, library=True, type='screen', pos=[c[0], c[1], c[2] - h_ / 2], rot_deg=round(yaw % 360, 3), height=h_,
               mounted='surface', host=H['host_prop'], anchors=dict(look_at=list(c), read_center=list(c)), footprint_world=fw)
    return dict(host=hid, host_record=H, record=rec, show=show)
def add_to_env(env, plan):
    env['props'].append(plan['record']); return env
def frames_of(w, fps):
    return int(round(w['start'] * fps)), int(round(w['end'] * fps)) - 1
def build_in_scene(plan, env_collection, fps, nframes):
    """Blender side (compile_scene): check the host object, add one emissive plane per graphic, visible only in its windows."""
    import bpy
    from mathutils import Vector
    bpy.context.view_layer.update()                                     # appended objects carry a stale matrix_world until the depsgraph runs
    H = plan['host_record']; ob = next((o for o in env_collection.all_objects if o.name == H['object'] or o.name.split('.')[0] == H['object']), None)
    if ob is None: raise RuntimeError(f'screen host object {H["object"]} not found in the environment')
    bb = [ob.matrix_world @ Vector(v) for v in ob.bound_box]
    lo = [min(p[i] for p in bb) for i in range(3)]; hi = [max(p[i] for p in bb) for i in range(3)]
    if any(abs(lo[i] - H['bounds'][0][i]) > 0.01 or abs(hi[i] - H['bounds'][1][i]) > 0.01 for i in range(3)):
        raise RuntimeError(f'screen host {H["object"]} bounds {lo}..{hi} differ from the record {H["bounds"]}')
    c, n, (w, h) = H['center'], H['normal'], H['size']; rx, ry = n[1], -n[0]
    coll = bpy.data.collections.new('C2_screen'); env_collection.children.link(coll); rep = []
    for i, s in enumerate(plan['show']):
        if sha(s['file']) != s['sha256']: raise RuntimeError(f'{s["graphic"]}: graphic changed since SCENE_ASSEMBLY')
        p0 = [c[k] + n[k] * OFFSET for k in range(3)]
        vs = [(p0[0] + a * rx * w / 2, p0[1] + a * ry * w / 2, p0[2] + b * h / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        if n[1] > 0 or n[0] < 0: vs = [vs[1], vs[0], vs[3], vs[2]]          # keep the texture upright and unmirrored seen from the front
        me = bpy.data.meshes.new(f'screen_{s["graphic"]}'); me.from_pydata(vs, [], [(0, 1, 2, 3)]); me.update()
        uv = me.uv_layers.new()
        for li, (u, v) in zip(range(4), ((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[li].uv = (u, v)
        img = bpy.data.images.load(s['file']); img.pack()
        m = bpy.data.materials.new(f'LIB_screen_{s["graphic"]}'); m.use_nodes = True; nt = m.node_tree; bsdf = nt.nodes['Principled BSDF']
        tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img; tx.interpolation = 'Smart'
        nt.links.new(tx.outputs['Color'], bsdf.inputs['Base Color']); nt.links.new(tx.outputs['Color'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = H.get('emission', 1.0); bsdf.inputs['Roughness'].default_value = 0.35
        me.materials.append(m); o = bpy.data.objects.new(f'screen_{s["graphic"]}', me); coll.objects.link(o)
        f0, f1 = frames_of(s, fps)
        for f, vis in ((0, False), (f0, True), (f1 + 1, False)):
            if 0 <= f < nframes or f == 0:
                o.hide_render = not vis; o.hide_viewport = not vis
                o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
        ad = o.animation_data
        for fc in (ad.action.fcurves if ad and ad.action and hasattr(ad.action, 'fcurves') else []):
            for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
        rep.append(dict(graphic=s['graphic'], sha256=s['sha256'], frames=[f0, f1]))
    return rep

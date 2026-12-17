# MC_01 Stage 6 — asset library props placed per scene (C3, capability A of PROP_PLACEMENT_ENGINE_DESIGN.md, library edition).
# library/props/library_props.json lists props built in the approved Warm Studio style (library/props/build_props.py). A prop is usable
# only with status 'approved' or 'approved-delegated' (D-056/D-059) and when its .blend matches the recorded sha256.
# A scene may list   "placed_props": [{"id": "ep_calendar", "wall": "E", "at": 0.7}, {"id": "ep_globe", "on": "desk", "pos": [0.5, 0.72, 0.76]}]
#  - wall props: wall N/E/S/W of the room bounds, 'at' along the wall (x for N/S, y for E/W), height from the library (mount_z) + z_offset;
#  - surface props: 'on' names an env floor prop; pos (x, y) must lie inside that prop's footprint, z is the surface height; rot in degrees.
#  - floor props: pos (x, y) on the room floor, 5 cm clear of the walls, not overlapping any floor-standing prop; rot in degrees.
# No scale field; assets keep their authored size. The locked environment file is never edited: the props are appended into the compiled
# scene copy (compile_scene) and their metadata is added to the scene's env copy (env.json), so inserts, directed shots, the occlusion
# check and the lights (they join the environment collection) all see them. Props may not add lights; their materials use the LIB_ prefix.
import os, json, math, hashlib
W = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LIB = f'{W}/library'; LIB_PROPS = f'{LIB}/props/library_props.json'
OK_STATUS = ('approved', 'approved-delegated')
WALL_ROT = {'N': 0.0, 'S': 180.0, 'E': -90.0, 'W': 90.0}       # asset front faces -Y; rotated to face into the room (Stage 5 convention)
class PlacementRejected(Exception): pass
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def library_props(path=LIB_PROPS):
    if not os.path.exists(path): return {}
    return json.load(open(path)).get('props', {})
def _rot(v, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)
def _inside(pt, poly):
    x, y = pt; n = len(poly); ins = False
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: ins = not ins
    return ins
def resolve(scene, env, lib=None):
    """validated placements: [dict(id, file, sha256, collection, pos=[x,y,z], rot_deg, record)] where record joins env['props']."""
    lib = library_props() if lib is None else lib; out = []; ids = {p['id'] for p in env['props']}
    x0, y0, x1, y1 = env['room']['bounds']
    for sp in scene.get('placed_props', []):
        pid = sp['id']; L = lib.get(pid)
        if not L: raise PlacementRejected(f'{pid}: not in the asset library')
        if L.get('status') not in OK_STATUS: raise PlacementRejected(f'{pid}: status {L.get("status")!r} (candidate assets can\'t be placed)')
        f = f'{LIB}/{L["file"]}'
        if not os.path.exists(f): raise PlacementRejected(f'{pid}: file missing {L["file"]}')
        if sha(f) != L['sha256']: raise PlacementRejected(f'{pid}: sha256 mismatch for {L["file"]}')
        if pid in ids: raise PlacementRejected(f'{pid}: id already used in the scene')
        if 'scale' in sp: raise PlacementRejected(f'{pid}: no scale field (assets keep their authored size)')
        if L['mount'] == 'wall':
            wall = sp.get('wall')
            if wall not in WALL_ROT: raise PlacementRejected(f'{pid}: wall must be N/E/S/W')
            at = float(sp['at']); half = L['dims'][0] / 2; lo, hi = (x0, x1) if wall in 'NS' else (y0, y1)
            if not lo + half <= at <= hi - half: raise PlacementRejected(f'{pid}: at={at} puts it off the {wall} wall ({lo}..{hi})')
            pos = {'N': (at, y1), 'S': (at, y0), 'E': (x1, at), 'W': (x0, at)}[wall] + (float(sp.get('z_offset', 0.0)),); rot = WALL_ROT[wall]
            z_top = L['mount_z'] + pos[2] + L['dims'][2] / 2
            if z_top > env['room']['height']: raise PlacementRejected(f'{pid}: top {z_top:.2f} m above the ceiling')
            for p in env['props']:                                   # no overlap with another wall item on the same wall
                if p.get('mounted') == 'wall' and round(p.get('rot_deg', 0) % 360) == round(rot % 360):
                    fw = p.get('footprint_world') or []
                    if fw:
                        xs = [q[0 if wall in 'NS' else 1] for q in fw]
                        if min(xs) - 0.05 < at + half and at - half < max(xs) + 0.05: raise PlacementRejected(f'{pid}: overlaps {p["id"]} on the {wall} wall')
        elif L['mount'] == 'floor':                                      # standing on the room floor (e.g. a bag beside the desk)
            x, y = (float(v) for v in sp['pos'][:2]); rot = float(sp.get('rot', 0.0)); pos = (x, y, 0.0)
            fp = [(x + q[0], y + q[1]) for q in (_rot(v, rot) for v in L['footprint'])]
            if not all(x0 + 0.05 <= q[0] <= x1 - 0.05 and y0 + 0.05 <= q[1] <= y1 - 0.05 for q in fp):
                raise PlacementRejected(f'{pid}: ({x}, {y}) puts it outside the room or against a wall')
            for p in env['props']:                                       # no overlap with furniture standing on the floor
                fw = p.get('footprint_world') or []
                if fw and p.get('mounted') != 'wall' and (any(_inside(q, fw) for q in fp) or any(_inside(tuple(q), fp) for q in fw)):
                    raise PlacementRejected(f'{pid}: overlaps {p["id"]}')
        else:
            host = next((p for p in env['props'] if p['id'] == sp.get('on')), None)
            if not host: raise PlacementRejected(f'{pid}: surface prop needs on=<env prop id>')
            x, y, z = (float(v) for v in sp['pos']); rot = float(sp.get('rot', 0.0)); fw = host.get('footprint_world')
            if not fw or not _inside((x, y), fw): raise PlacementRejected(f'{pid}: ({x}, {y}) is not on {host["id"]}')
            if not 0.3 <= z <= host.get('height', 2.0): raise PlacementRejected(f'{pid}: surface height {z} implausible for {host["id"]}')
            pos = (x, y, z)
        anchors = {}
        for k, a in L['anchors'].items():
            rx, ry = _rot(a, rot); anchors[k] = [round(pos[0] + rx, 4), round(pos[1] + ry, 4), round((pos[2] if L['mount'] != 'wall' else pos[2]) + a[2], 4)]
        fpw = [[round(pos[0] + q[0], 4), round(pos[1] + q[1], 4)] for q in (_rot(v, rot) for v in L['footprint'])]
        rec = dict(id=pid, asset=pid, library=True, type=L.get('type', 'prop'), pos=list(pos), rot_deg=rot, height=L['dims'][2], mounted=L['mount'] if L['mount'] in ('wall', 'floor') else 'surface', **({'host': sp['on']} if L['mount'] == 'surface' else {}),
                   anchors=anchors, footprint_world=fpw, **({'text': {'lines': L['text']}} if L.get('text') else {}))
        out.append(dict(id=pid, file=f, sha256=L['sha256'], collection=L['collection'], pos=list(pos), rot_deg=rot, record=rec)); ids.add(pid)
    return out
def add_to_env(env, placed):
    for p in placed: env['props'].append(p['record'])
    return env
def _check_in_place(p, c):
    """the placed geometry must contain every anchor the cameras aim at (catches props left at the wrong height or behind a wall)."""
    from mathutils import Vector
    pts = [o.matrix_world @ Vector(v) for o in c.all_objects if o.type == 'MESH' for v in o.bound_box]
    if not pts: raise RuntimeError(f'{p["id"]}: library collection has no mesh')
    lo = [min(q[i] for q in pts) - 0.02 for i in range(3)]; hi = [max(q[i] for q in pts) + 0.02 for i in range(3)]
    for k, a in (p.get('anchors') or p.get('record', {}).get('anchors') or {}).items():
        if not all(lo[i] <= a[i] <= hi[i] for i in range(3)):
            raise RuntimeError(f'{p["id"]}: anchor {k} {a} lies outside the placed geometry {[round(v, 3) for v in lo]}..{[round(v, 3) for v in hi]}')
def append_into_scene(placed, env_collection):
    """Blender side (compile_scene): append each library collection, verify its hash again, move it into place under the environment
    collection (lit by the release lighting like every environment object). Returns a report."""
    import bpy
    from mathutils import Matrix
    rep = []
    for p in placed:
        if sha(p['file']) != p['sha256']: raise RuntimeError(f'{p["id"]}: library file changed since SCENE_ASSEMBLY')
        with bpy.data.libraries.load(p['file'], link=False) as (src, dst): dst.collections = [p['collection']]
        c = dst.collections[0]; env_collection.children.link(c)
        if [o for o in c.all_objects if o.type == 'LIGHT']: raise RuntimeError(f'{p["id"]}: library props may not add lights')
        T = Matrix.Translation(p['pos']) @ Matrix.Rotation(math.radians(p['rot_deg']), 4, 'Z')
        for o in c.all_objects:            # matrix_basis, not matrix_world: a freshly appended object's stored matrix_world can be stale
            if o.parent is None: o.matrix_world = T @ o.matrix_basis   # (identity when the library file was saved without a depsgraph update)
        bpy.context.view_layer.update()
        _check_in_place(p, c)
        mats = sorted({m.name for o in c.all_objects if o.type == 'MESH' for m in o.data.materials if m})
        if any(not m.startswith('LIB_') for m in mats): raise RuntimeError(f'{p["id"]}: non-library materials {mats}')
        rep.append(dict(id=p['id'], sha256=p['sha256'], pos=p['pos'], rot_deg=p['rot_deg'], objects=len(c.all_objects), materials=mats))
    return rep

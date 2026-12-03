# MC_01 Stage 5 — Module E: prop placement & interaction rules (rig-safe, non-contact by design).
# MC_01 has no finger bones: interactions are expressed only with approved presets (looks, double take, open-palm indicate, shrug,
# turning to face / walking to a mark). Anything needing grips, fists, finger pointing, grasping or hand-to-face is mapped to a
# validated non-contact alternative or refused.
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage5_path_generator as G
INTERACTIONS = {        # request -> approved realisation (no contact)
    'look_at': dict(how='Stage 1 LOOK / eyes lead (approved ranges)', contact=False),
    'react_to': dict(how='COMEDY_DOUBLE_TAKE / SURPRISE_SMALL + 3B face', contact=False),
    'face_object': dict(how='stop + approved turn in place toward the anchor (stage5_path_generator face_point)', contact=False),
    'walk_to': dict(how='route to the prop stand mark (stage5_path_generator)', contact=False),
    'indicate': dict(how='TALK_INDICATE_LEFT / _RIGHT (open palm, whole arm)', contact=False),
    'stand_beside': dict(how='stop mark 0.5-0.9 m from the footprint', contact=False)}
REFUSED = {'grip': 'indicate', 'grasp': 'indicate', 'point_finger': 'indicate', 'fist': None, 'touch': 'indicate', 'hand_to_face': None, 'lean_on': 'stand_beside'}
def realise(request, side='left'):
    if request in INTERACTIONS: return dict(request=request, use=request, **INTERACTIONS[request])
    alt = REFUSED.get(request)
    if alt is None: return dict(request=request, use=None, refused=True, reason='not supported by the MC_01 rig and no safe non-contact alternative')
    r = dict(request=request, use=alt, substituted=True, **INTERACTIONS[alt])
    if alt == 'indicate': r['preset'] = 'TALK_INDICATE_LEFT' if side == 'left' else 'TALK_INDICATE_RIGHT'
    return r
def footprint_overlaps(env):
    fl = [p for p in env['props'] if p.get('footprint_world') and p['mounted'] == 'floor']; bad = []
    for i, a in enumerate(fl):
        for b in fl[i + 1:]:
            if any(G.inside_poly(q, b['footprint_world']) for q in a['footprint_world']) or any(G.inside_poly(q, a['footprint_world']) for q in b['footprint_world']):
                bad.append((a['id'], b['id']))
    return bad
def props_inside_room(env):
    x0, y0, x1, y1 = env['room']['bounds']; bad = []
    for p in env['props']:
        fp = p.get('footprint_world') or [p['pos'][:2]]
        if p['mounted'] == 'opening': continue
        if not all(x0 - 0.05 <= q[0] <= x1 + 0.05 and y0 - 0.05 <= q[1] <= y1 + 0.05 for q in fp): bad.append(p['id'])
    return bad
def wall_mounted_on_wall(env):
    x0, y0, x1, y1 = env['room']['bounds']; bad = []
    for p in env['props']:
        if p['mounted'] in ('wall', 'opening'):
            d = min(abs(p['pos'][0] - x0), abs(p['pos'][0] - x1), abs(p['pos'][1] - y0), abs(p['pos'][1] - y1))
            if d > 0.02: bad.append((p['id'], round(d, 3)))
    return bad
def approach(stop, heading_deg, prop, anchor):
    a = prop['anchors'][anchor]; az = G.wrapd(G.heading_to(stop, a[:2]) - heading_deg); d = math.dist(stop, a[:2])
    clear = G.poly_dist(stop, prop['footprint_world']) if prop.get('footprint_world') else d
    return dict(prop=prop['id'], distance_m=round(d, 2), azimuth_deg=round(az, 1), clearance_m=round(clear, 2), look_reachable=abs(az) <= 46, readable_distance=d <= 5.0)
def hand_clearance(states, env, frames=None, pad=0.05):
    """min distance hand -> prop volume (footprint x height) and -> walls; contact (< pad) is reported."""
    worst = (9.0, None, None)
    for f in (frames or range(len(states))):
        for h in states[f].get('hands', []):
            for p in env['props']:
                fp = p.get('footprint_world')
                if not fp or p['mounted'] != 'floor' or h[2] > p['height'] + 0.3: continue
                d = G.poly_dist(h[:2], fp) if h[2] <= p['height'] else math.hypot(G.poly_dist(h[:2], fp), h[2] - p['height'])
                if d < worst[0]: worst = (d, p['id'], f)
            for ob in env['obstacles']:
                if ob['id'].startswith('wall'):
                    d = G.poly_dist(h[:2], ob['poly'])
                    if d < worst[0]: worst = (d, ob['id'], f)
    return dict(min_m=round(worst[0], 3), nearest=worst[1], frame=worst[2], contact=worst[0] < pad)

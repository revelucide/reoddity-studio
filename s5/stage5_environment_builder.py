# MC_01 Stage 5 — Modules B + C: reusable stylized environment builder and asset registry (CANDIDATES; nothing auto-approved).
# Assets are built by deterministic procedural generators from small parameter sets, painted with stage5_painter textures, saved one
# asset per .blend under assets/candidates/, and registered in stage5_asset_registry.json with collision bounds and interaction anchors.
# Lookup order per request: 1 exact approved -> 2 compatible approved -> 3 approved modular component -> 4 procedural generation
# (cached by parameter hash: an identical request reuses the existing candidate, never regenerates) -> 5 quarantined candidate.
# A room layout is pure configuration (stage5_scene_config.json -> environments.<name>), so a new room needs no new code.
# usage (Blender module):  python3 -I stage5_environment_builder.py SCENE_CONFIG.json ENV_NAME OUTDIR
import sys, os, json, math, hashlib
W5 = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W5)
import stage5_painter as PT
ASSET_DIR = f'{W5}/assets/candidates'; TEX_DIR = f'{W5}/assets/textures'; REG = f'{W5}/stage5_asset_registry.json'
BUILDER_VERSION = '5.0.0'
COORD = 'Z-up, metres; origin = centre of footprint on the floor (z=0); asset front faces -Y'
# ------------------------------------------------------------------ registry
def load_reg():
    if os.path.exists(REG): return json.load(open(REG))
    return dict(schema='stage5_asset_registry/1', coordinate_system=COORD, lookup_order=['exact approved', 'compatible approved', 'approved modular component', 'procedural generation (cached)', 'quarantined candidate'], assets={})
def save_reg(R): json.dump(R, open(REG, 'w'), indent=1, sort_keys=True)
def phash(t, p):
    """recipe hash = asset type + parameters + the source of THAT generator + shared geometry/paint helpers (a change elsewhere does not
    invalidate unrelated assets)."""
    import inspect
    src = inspect.getsource(GEN[t]) + HELPER_SRC if t in GEN else ''
    return hashlib.sha256(json.dumps([t, p, BUILDER_VERSION, hashlib.sha256(src.encode()).hexdigest()], sort_keys=True).encode()).hexdigest()[:16]
def lookup(R, asset_id, atype, params, tags=()):
    A = R['assets']; ph = phash(atype, params)
    for e in A.values():                                                   # 1 exact approved
        if e['id'] == asset_id and e['approval_status'] == 'approved' and e['param_hash'] == ph: return e, 'exact approved'
    for e in A.values():                                                   # 2 compatible approved (same type, all requested tags)
        if e['approval_status'] == 'approved' and e['type'] == atype and set(tags) <= set(e.get('tags', [])): return e, 'compatible approved'
    for e in A.values():                                                   # 3 approved modular component of that type
        if e['approval_status'] == 'approved' and e['category'] == 'modular' and e['type'] == atype: return e, 'approved modular component'
    for e in A.values():                                                   # 4 procedural (cached by parameter hash)
        if e['type'] == atype and e['param_hash'] == ph and os.path.exists(e['source_path']): return e, 'procedural (cache hit)'
    return None, 'procedural (generate)'
# ------------------------------------------------------------------ geometry helpers (bpy)
import bpy, bmesh
from mathutils import Vector, Matrix
def reset(): bpy.ops.wm.read_factory_settings(use_empty=True)
MATS = {}
def mat(name, recipe=None, color=None, uv=None):
    key = name
    if key in MATS: return MATS[key]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bsdf = nt.nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = 0.85
    if 'Specular IOR Level' in bsdf.inputs: bsdf.inputs['Specular IOR Level'].default_value = 0.15
    tex = None
    if recipe:
        tex = PT.paint(recipe, TEX_DIR); img = bpy.data.images.load(tex); n = nt.nodes.new('ShaderNodeTexImage'); n.image = img; n.interpolation = 'Linear'
        nt.links.new(n.outputs['Color'], bsdf.inputs['Base Color']); nt.nodes.active = n
        c = PT.hexrgb(recipe.get('color', '#cccccc')); m.diffuse_color = (*[(x / 255) ** 2.2 for x in c], 1)
    elif color:
        c = PT.hexrgb(color); lin = [(x / 255) ** 2.2 for x in c]; bsdf.inputs['Base Color'].default_value = (*lin, 1); m.diffuse_color = (*lin, 1)
    m['stage5_texture'] = os.path.basename(tex) if tex else ''; MATS[key] = m; return m
def link(o, coll): coll.objects.link(o); return o
def box(coll, name, size, loc, m, rot=(0, 0, 0), uv_scale=None):
    bm = bmesh.new(); bm.loops.layers.uv.new(); bmesh.ops.create_cube(bm, size=1.0, calc_uvs=True); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.scale = size; o.location = loc; o.rotation_euler = rot; me.materials.append(m); link(o, coll)
    if uv_scale:
        for l in me.uv_layers.active.data: l.uv = (l.uv[0] * uv_scale[0], l.uv[1] * uv_scale[1])
    return o
def cyl(coll, name, r, h, loc, m, rot=(0, 0, 0), seg=24, r2=None):
    bm = bmesh.new(); bm.loops.layers.uv.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h, calc_uvs=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); o.location = loc; o.rotation_euler = rot; me.materials.append(m); link(o, coll); return o
def sphere(coll, name, r, loc, m, scale=(1, 1, 1)):
    bm = bmesh.new(); bm.loops.layers.uv.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=r, calc_uvs=True); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.location = loc; o.scale = scale; me.materials.append(m); link(o, coll); return o
def plane(coll, name, w, h, loc, m, rot=(0, 0, 0), uv_scale=None):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bm.loops.layers.uv.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5, calc_uvs=True); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.scale = (w, h, 1); o.location = loc; o.rotation_euler = rot; me.materials.append(m); link(o, coll)
    if uv_scale:
        for l in me.uv_layers.active.data: l.uv = (l.uv[0] * uv_scale[0], l.uv[1] * uv_scale[1])
    return o
def wall_plane(coll, name, w, h, loc, m, facing_deg, uv_scale=None):
    """vertical painted panel whose visible face points along facing_deg (0 = -Y)."""
    return plane(coll, name, w, h, loc, m, rot=(math.pi / 2, 0, math.radians(facing_deg)), uv_scale=uv_scale)
P = dict(dark='#2e3440', steel='#9aa5b1', rubber='#23262b')
# ------------------------------------------------------------------ asset generators (front faces -Y, origin at floor centre)
def g_treadmill(c, p):
    acc = p.get('accent', '#ff6b4a')
    box(c, 'deck', (0.82, 1.9, 0.22), (0, 0, 0.11), mat('tm_body', {'kind': 'flat', 'color': p.get('body', '#3b4252')}))
    box(c, 'belt', (0.56, 1.7, 0.02), (0, 0, 0.23), mat('tm_belt', {'kind': 'belt', 'color': '#1d2024'}))
    for s in (-1, 1):
        box(c, f'rail{s}', (0.12, 1.9, 0.06), (s * 0.35, 0, 0.25), mat('tm_rail', {'kind': 'flat', 'color': acc}))
        cyl(c, f'upright{s}', 0.035, 1.1, (s * 0.34, -0.85, 0.75), mat('tm_steel', color=P['steel']), rot=(math.radians(-12), 0, 0))
        box(c, f'handle{s}', (0.05, 0.45, 0.05), (s * 0.34, -0.72, 1.0), mat('tm_steel', color=P['steel']))
    box(c, 'console', (0.78, 0.12, 0.38), (0, -0.98, 1.28), mat('tm_console', {'kind': 'flat', 'color': p.get('body', '#3b4252')}), rot=(math.radians(-25), 0, 0))
    box(c, 'screen', (0.5, 0.02, 0.22), (0, -1.03, 1.30), mat('tm_screen', {'kind': 'flat', 'color': '#7fd1ff', 'edge': 0.3}), rot=(math.radians(-25), 0, 0))
    return dict(dims=[0.82, 2.0, 1.5], footprint=[[-0.42, -1.05], [0.42, -1.05], [0.42, 0.95], [-0.42, 0.95]], anchors={'look_at': [0, -0.9, 1.3], 'stand_on': [0, 0.2, 0.23]})
def g_dumbbell_rack(c, p):
    w = p.get('width', 1.8); fr = mat('rack', {'kind': 'flat', 'color': p.get('frame', '#4c566a')})
    for s in (-1, 1): box(c, f'side{s}', (0.06, 0.5, 0.85), (s * (w / 2 - 0.03), 0, 0.425), fr)
    box(c, 'shelf_lo', (w, 0.5, 0.05), (0, 0, 0.35), fr); box(c, 'shelf_hi', (w, 0.42, 0.05), (0, 0.03, 0.75), fr)
    cols = p.get('colors', ['#ff6b4a', '#ffc845', '#4ad295', '#4aa3ff', '#b17bff', '#ff8fc7'])
    n = int((w - 0.2) / 0.28)
    for row, z in ((0, 0.45), (1, 0.85)):
        for i in range(n):
            x = -w / 2 + 0.2 + i * (w - 0.3) / max(1, n - 1); col = mat(f'db{(i + row) % len(cols)}', {'kind': 'flat', 'color': cols[(i + row) % len(cols)]})
            for e in (-1, 1): cyl(c, f'db{row}_{i}_{e}', 0.055 + 0.01 * (n - i) / n, 0.07, (x + e * 0.0, e * 0.12, z), col, rot=(math.pi / 2, 0, 0), seg=6)
            cyl(c, f'dbh{row}_{i}', 0.018, 0.2, (x, 0, z), mat('tm_steel', color=P['steel']), rot=(math.pi / 2, 0, 0), seg=10)
    return dict(dims=[w, 0.5, 0.95], footprint=[[-w / 2, -0.28], [w / 2, -0.28], [w / 2, 0.28], [-w / 2, 0.28]], anchors={'look_at': [0, -0.1, 0.8], 'stand_front': [0, -0.8, 0]})
def g_weight_bench(c, p):
    pad = mat('bench_pad', {'kind': 'flat', 'color': p.get('pad', '#e0475b')}); fr = mat('bench_frame', color=P['dark'])
    box(c, 'pad', (0.32, 1.2, 0.09), (0, 0, 0.47), pad)
    for y in (-0.45, 0.45): box(c, f'leg{y}', (0.36, 0.06, 0.43), (0, y, 0.215), fr)
    return dict(dims=[0.36, 1.2, 0.52], footprint=[[-0.2, -0.62], [0.2, -0.62], [0.2, 0.62], [-0.2, 0.62]], anchors={'look_at': [0, 0, 0.5], 'stand_side': [0.6, 0, 0]})
def g_plate_tree(c, p):
    fr = mat('plate_frame', color=P['dark']); box(c, 'base', (0.6, 0.6, 0.05), (0, 0, 0.025), fr); cyl(c, 'pole', 0.03, 1.1, (0, 0, 0.6), fr)
    cols = p.get('colors', ['#4aa3ff', '#ffc845', '#4ad295', '#ff6b4a'])
    for i, (z, r) in enumerate(((0.35, 0.22), (0.62, 0.18), (0.86, 0.14))):
        for s in (-1, 1): cyl(c, f'plate{i}{s}', r, 0.04, (s * 0.09, 0, z), mat(f'plate{i}', {'kind': 'flat', 'color': cols[i % len(cols)]}), rot=(0, math.pi / 2, 0))
        cyl(c, f'peg{i}', 0.015, 0.28, (0, 0, z), fr, rot=(0, math.pi / 2, 0))
    return dict(dims=[0.6, 0.6, 1.15], footprint=[[-0.32, -0.32], [0.32, -0.32], [0.32, 0.32], [-0.32, 0.32]], anchors={'look_at': [0, 0, 0.6]})
def g_ball(c, p):
    r = p.get('r', 0.33); sphere(c, 'ball', r, (0, 0, r), mat(f'ball_{p.get("color")}', {'kind': 'flat', 'color': p.get('color', '#4ad295'), 'edge': 0.3}))
    return dict(dims=[2 * r] * 3, footprint=[[-r, -r], [r, -r], [r, r], [-r, r]], anchors={'look_at': [0, 0, r]})
def g_kettlebells(c, p):
    cols = p.get('colors', ['#3b4252', '#ff6b4a', '#4aa3ff'])
    for i, col in enumerate(cols):
        x = -0.3 + 0.3 * i; r = 0.1 + 0.02 * i; m = mat(f'kb{i}', {'kind': 'flat', 'color': col})
        sphere(c, f'kb{i}', r, (x, 0, r), m); cyl(c, f'kbh{i}', 0.02, 0.16, (x, 0, 2 * r + 0.05), m, rot=(0, math.pi / 2, 0), seg=8)
    return dict(dims=[0.9, 0.3, 0.35], footprint=[[-0.45, -0.18], [0.45, -0.18], [0.45, 0.18], [-0.45, 0.18]], anchors={'look_at': [0, 0, 0.15]})
def g_wall_sign(c, p):
    w, h = p.get('width', 1.6), p.get('height', 1.0); rec = {'kind': 'sign', 'color': p.get('board', '#ffd23f'), 'lines': p['lines'], 'sizes': p.get('sizes', [0.36, 0.26]),
                                                           'ink': p.get('ink', ['#d7263d', '#1b1b1e']), 'border': p.get('border', '#1b1b1e'), 'px': [1024, int(1024 * h / w)]}
    wall_plane(c, 'sign_board', w, h, (0, -0.02, p.get('z', 1.75)), mat(f'sign_{phash("sign", p)}', rec), 0)
    box(c, 'sign_back', (w + 0.06, 0.03, h + 0.06), (0, 0.0, p.get('z', 1.75)), mat('sign_backing', color='#1b1b1e'))
    return dict(dims=[w + 0.06, 0.05, h + 0.06], footprint=[[-w / 2, -0.03], [w / 2, -0.03], [w / 2, 0.02], [-w / 2, 0.02]], anchors={'read_center': [0, -0.03, p.get('z', 1.75)], 'look_at': [0, -0.03, p.get('z', 1.75)]},
                text=dict(lines=p['lines'], cap_height_m=h * min(p.get('sizes', [0.36, 0.26])) * 0.72), mounted='wall')
def g_poster(c, p):
    w, h = p.get('width', 0.7), p.get('height', 1.0)
    wall_plane(c, 'poster', w, h, (0, -0.01, p.get('z', 1.6)), mat(f'poster_{phash("poster", p)}', {'kind': 'poster', 'color': p.get('color', '#4aa3ff'), 'shapes': p.get('shapes', ['#ffc845', '#ff6b4a']), 'word': p.get('word', ''), 'px': [512, int(512 * h / w)]}), 0)
    return dict(dims=[w, 0.02, h], footprint=[[-w / 2, -0.02], [w / 2, -0.02], [w / 2, 0.0], [-w / 2, 0.0]], anchors={'look_at': [0, -0.01, p.get('z', 1.6)]}, mounted='wall')
def g_window(c, p):
    w, h, z = p.get('width', 2.0), p.get('height', 1.4), p.get('z', 1.7); fr = mat('win_frame', {'kind': 'flat', 'color': p.get('frame', '#f4f1ea')})
    wall_plane(c, 'view', w, h, (0, -0.008, z), mat(f'view_{p.get("scene","city")}', {'kind': 'sky_city', 'color': '#9fd3ff', 'sky_top': '#7fc4ff', 'sky_bottom': '#ffe3b3',
              'layers': [['#b8c7e0', 0.25, 0.5], ['#8ea3c7', 0.2, 0.42], ['#5c6f94', 0.12, 0.3]], 'size': 1024}), 0)        # painted distant city = simulated depth
    for x in (-w / 2, w / 2): box(c, f'jamb{x}', (0.08, 0.08, h + 0.08), (x, -0.03, z), fr)
    for zz in (z - h / 2, z + h / 2): box(c, f'sill{zz}', (w + 0.08, 0.12 if zz < z else 0.08, 0.08), (0, -0.05 if zz < z else -0.03, zz), fr)
    box(c, 'mullion', (0.05, 0.05, h), (0, -0.03, z), fr)
    return dict(dims=[w + 0.1, 0.16, h + 0.1], footprint=[[-w / 2, -0.09], [w / 2, -0.09], [w / 2, 0.0], [-w / 2, 0.0]], anchors={'look_at': [0, 0, z]}, mounted='wall')
def g_door(c, p):
    w, h = p.get('width', 1.2), p.get('height', 2.3); fr = mat('door_frame', {'kind': 'flat', 'color': p.get('frame', '#2e3440')})
    for x in (-w / 2 - 0.05, w / 2 + 0.05): box(c, f'jamb{x}', (0.1, 0.22, h), (x, 0, h / 2), fr)
    box(c, 'header', (w + 0.2, 0.22, 0.12), (0, 0, h + 0.06), fr)
    leaf = box(c, 'leaf', (w * 0.95, 0.05, h - 0.02), (0, 0, (h - 0.02) / 2), mat('door_leaf', {'kind': 'flat', 'color': p.get('leaf', '#ff6b4a')}))
    ang = math.radians(p.get('open_deg', 100)); hx = -w / 2; leaf.location = (hx + math.cos(ang) * w * 0.475, -math.sin(ang) * w * 0.475 * (1 if p.get('swing', 'in') == 'in' else -1), leaf.location.z); leaf.rotation_euler = (0, 0, -ang if p.get('swing', 'in') == 'in' else ang)
    if p.get('header_sign'):
        wall_plane(c, 'door_sign', 1.1, 0.34, (0, -0.13, h + 0.36), mat(f'doorsign_{p["header_sign"]}', {'kind': 'sign', 'color': p.get('sign_color', '#1b1b1e'), 'lines': [p['header_sign']], 'sizes': [0.62], 'ink': ['#ffd23f'], 'border': '#ffd23f', 'px': [768, 238]}), 0)
    sw = 1 if p.get('swing', 'in') == 'in' else -1; lf = [[hx, 0], [hx + math.cos(ang) * w, -sw * math.sin(ang) * w]]
    return dict(dims=[w + 0.2, 0.22, h + 0.5], footprint=[[-w / 2 - 0.1, -0.11], [-w / 2, -0.11], [-w / 2, 0.11], [-w / 2 - 0.1, 0.11]], extra_obstacles=[dict(id='door_leaf', seg=lf, thick=0.06),
                dict(id='jamb_R', poly=[[w / 2, -0.11], [w / 2 + 0.1, -0.11], [w / 2 + 0.1, 0.11], [w / 2, 0.11]])], anchors={'threshold': [0, 0, 0], 'outside': [0, 1.4, 0], 'inside': [0, -1.4, 0]}, opening=w, mounted='opening')
def g_plant(c, p):
    sc = p.get('scale', 1.0); cyl(c, 'pot', 0.18 * sc, 0.34 * sc, (0, 0, 0.17 * sc), mat('pot', {'kind': 'flat', 'color': p.get('pot', '#e07a5f')}), r2=0.22 * sc)
    g = mat('leaf', {'kind': 'flat', 'color': '#4caf6d', 'edge': 0.35})
    for i, (dx, dy, z, r) in enumerate(((0, 0, 0.62, 0.26), (0.12, 0.05, 0.85, 0.2), (-0.1, -0.05, 0.92, 0.18), (0.02, 0.1, 1.08, 0.14))): sphere(c, f'leaf{i}', r * sc, (dx * sc, dy * sc, z * sc), g, scale=(1, 1, 1.25))
    return dict(dims=[0.6 * sc, 0.6 * sc, 1.25 * sc], footprint=[[-0.25 * sc, -0.25 * sc], [0.25 * sc, -0.25 * sc], [0.25 * sc, 0.25 * sc], [-0.25 * sc, 0.25 * sc]], anchors={'look_at': [0, 0, 0.8 * sc]})
def g_mirror(c, p):
    w, h = p.get('width', 2.4), p.get('height', 1.6)
    wall_plane(c, 'mirror', w, h, (0, -0.012, p.get('z', 1.3)), mat('mirror', {'kind': 'mirror', 'color': '#cfe8f3', 'top': '#e6f4fa', 'bottom': '#a9cbe0'}), 0)
    box(c, 'mirror_frame', (w + 0.06, 0.01, h + 0.06), (0, 0, p.get('z', 1.3)), mat('mframe', color='#d8dee9'))
    return dict(dims=[w + 0.06, 0.02, h + 0.06], footprint=[[-w / 2, -0.02], [w / 2, -0.02], [w / 2, 0.0], [-w / 2, 0.0]], anchors={'look_at': [0, 0, 1.3]}, mounted='wall')
def g_ceiling_light(c, p):
    w = p.get('width', 1.2); box(c, 'panel', (w, 0.3, 0.04), (0, 0, p.get('z', 3.15)), mat('ceil_light', color='#fff8e1'))
    return dict(dims=[w, 0.3, 0.04], footprint=None, anchors={}, mounted='ceiling')
def g_desk(c, p):
    w = p.get('width', 1.4); top = mat('desk_top', {'kind': 'wood', 'color': p.get('wood', '#c8925a')}); fr = mat('desk_leg', color='#3b4252')
    box(c, 'top', (w, 0.7, 0.04), (0, 0, 0.74), top)
    for x in (-w / 2 + 0.05, w / 2 - 0.05):
        for y in (-0.3, 0.3): box(c, f'leg{x}{y}', (0.04, 0.04, 0.72), (x, y, 0.36), fr)
    box(c, 'monitor', (0.55, 0.03, 0.34), (0, 0.15, 1.0), mat('monitor', {'kind': 'flat', 'color': '#22262e'})); box(c, 'mstand', (0.06, 0.06, 0.12), (0, 0.18, 0.82), fr)
    box(c, 'laptop', (0.32, 0.22, 0.02), (-0.35, -0.1, 0.77), mat('laptop', color='#c0c6cf'))
    return dict(dims=[w, 0.7, 1.2], footprint=[[-w / 2, -0.36], [w / 2, -0.36], [w / 2, 0.36], [-w / 2, 0.36]], anchors={'look_at': [0, 0.15, 1.0], 'stand_front': [0, -0.8, 0]})
def g_chair(c, p):
    m = mat('chair', {'kind': 'flat', 'color': p.get('color', '#4aa3ff')}); fr = mat('chair_base', color='#2e3440')
    box(c, 'seat', (0.46, 0.46, 0.08), (0, 0, 0.48), m); box(c, 'back', (0.44, 0.06, 0.5), (0, 0.22, 0.78), m); cyl(c, 'post', 0.025, 0.4, (0, 0, 0.25), fr)
    for a in range(5): ang = a * 2 * math.pi / 5; box(c, f'foot{a}', (0.3, 0.04, 0.03), (math.cos(ang) * 0.14, math.sin(ang) * 0.14, 0.015), fr, rot=(0, 0, ang))   # v2: feet on the floor (v1 floated 2.5 cm)
    return dict(dims=[0.6, 0.6, 1.05], footprint=[[-0.3, -0.3], [0.3, -0.3], [0.3, 0.3], [-0.3, 0.3]], anchors={'look_at': [0, 0, 0.6]})
def g_bookshelf(c, p):
    w = p.get('width', 1.0); fr = mat('shelf', {'kind': 'flat', 'color': p.get('frame', '#f4f1ea')}); cols = ['#ff6b4a', '#4aa3ff', '#ffc845', '#4ad295', '#b17bff']
    for x in (-w / 2, w / 2): box(c, f'side{x}', (0.03, 0.34, 1.8), (x, 0, 0.9), fr)
    for k, z in enumerate((0.02, 0.45, 0.9, 1.35, 1.78)):
        box(c, f'board{k}', (w, 0.34, 0.03), (0, 0, z), fr)
        if k < 4:
            x = -w / 2 + 0.06; i = 0
            while x < w / 2 - 0.1:
                bw = 0.04 + 0.02 * ((i * 7 + k) % 3); bh = 0.24 + 0.05 * ((i * 5 + k) % 3)
                box(c, f'book{k}_{i}', (bw, 0.24, bh), (x + bw / 2, 0, z + 0.015 + bh / 2), mat(f'book{(i + k) % 5}', {'kind': 'flat', 'color': cols[(i + k) % 5]})); x += bw + 0.008; i += 1
    return dict(dims=[w, 0.34, 1.8], footprint=[[-w / 2, -0.18], [w / 2, -0.18], [w / 2, 0.18], [-w / 2, 0.18]], anchors={'look_at': [0, 0, 1.2]})
def g_rug(c, p):
    w, d = p.get('width', 2.2), p.get('depth', 1.5); plane(c, 'rug', w, d, (0, 0, 0.004), mat(f'rug_{p.get("color")}', {'kind': 'flat', 'color': p.get('color', '#5e81ac'), 'edge': 0.35}))
    return dict(dims=[w, d, 0.01], footprint=None, anchors={}, mounted='floor-decal')
GEN = dict(treadmill=g_treadmill, dumbbell_rack=g_dumbbell_rack, weight_bench=g_weight_bench, plate_tree=g_plate_tree, ball=g_ball, kettlebells=g_kettlebells,
           wall_sign=g_wall_sign, poster=g_poster, window=g_window, door=g_door, plant=g_plant, mirror=g_mirror, ceiling_light=g_ceiling_light,
           desk=g_desk, chair=g_chair, bookshelf=g_bookshelf, rug=g_rug)
CATEGORY = dict(treadmill='equipment', dumbbell_rack='equipment', weight_bench='equipment', plate_tree='equipment', ball='equipment', kettlebells='equipment',
                wall_sign='signage', poster='decor', window='architecture', door='architecture', plant='decor', mirror='decor', ceiling_light='lighting-fixture',
                desk='furniture', chair='furniture', bookshelf='furniture', rug='decor')
import inspect as _insp
HELPER_SRC = ''.join(_insp.getsource(f) for f in (mat, box, cyl, sphere, plane, wall_plane)) + open(PT.__file__).read()
# ==== END GENERATORS ====
def content_hash(coll):
    h = hashlib.sha256()
    for o in sorted(coll.all_objects, key=lambda o: o.name):
        h.update(o.name.encode()); h.update(repr([round(x, 6) for r in o.matrix_world for x in r]).encode())
        if o.type == 'MESH':
            for v in o.data.vertices: h.update(repr([round(x, 6) for x in v.co]).encode())
            for m in o.data.materials: h.update((m.name + m.get('stage5_texture', '')).encode())
    return h.hexdigest()
def generate(asset_id, atype, params, version=1):
    """procedural generation into its own candidate .blend (quarantined)."""
    reset(); MATS.clear(); os.makedirs(ASSET_DIR, exist_ok=True); coll = bpy.data.collections.new(asset_id); bpy.context.scene.collection.children.link(coll)
    meta = GEN[atype](coll, params); path = f'{ASSET_DIR}/{asset_id}_v{version}.blend'
    for o in coll.objects: o['stage5_asset'] = asset_id
    bpy.ops.wm.save_as_mainfile(filepath=path)
    texs = sorted({m.get('stage5_texture') for o in coll.objects if o.type == 'MESH' for m in o.data.materials if m.get('stage5_texture')})
    return dict(id=asset_id, version=version, type=atype, category=CATEGORY[atype], params=params, param_hash=phash(atype, params), source_path=path,
                approval_status='quarantined-candidate', generator=f'stage5_environment_builder.{GEN[atype].__name__} ({BUILDER_VERSION})', coordinate_system=COORD,
                dimensions_m=[round(x, 3) for x in meta['dims']], collision=dict(footprint=meta.get('footprint'), height=meta['dims'][2], extra=meta.get('extra_obstacles', []), mounted=meta.get('mounted', 'floor')),
                anchors=meta.get('anchors', {}), text=meta.get('text'), opening=meta.get('opening'),
                materials=sorted({m.name for o in coll.objects if o.type == 'MESH' for m in o.data.materials}),
                dependencies=dict(textures=[dict(file=t, sha256=hashlib.sha256(open(f'{TEX_DIR}/{t}', 'rb').read()).hexdigest()) for t in texs], painter='stage5_painter.py', builder=BUILDER_VERSION),
                content_sha256=content_hash(coll), sha256=hashlib.sha256(open(path, 'rb').read()).hexdigest(), tags=params.get('tags', []))
def ensure(R, asset_id, atype, params, log):
    e, how = lookup(R, asset_id, atype, params, params.get('tags', []))
    if e is None:
        old = R['assets'].get(asset_id); ver = (old['version'] + 1) if old else 1                  # changed recipe/generator -> new version, old file kept
        e = generate(asset_id, atype, params, ver); e['supersedes'] = f"{asset_id}_v{old['version']}" if old else None
        R['assets'][asset_id] = e; how = f'procedural (generated v{ver}, quarantined)'
    log.append(dict(asset=asset_id, resolved=e['id'], via=how)); return e
# ------------------------------------------------------------------ room shell (layout from config only)
def rot2(p, a): c, s = math.cos(a), math.sin(a); return (c * p[0] - s * p[1], s * p[0] + c * p[1])
def build_environment(cfg, env_name, OUT):
    E = cfg['environments'][env_name]; R = load_reg(); log = []
    reqs = {}                                                               # resolve every asset first (generation needs a clean session each)
    for it in E['props'] + E.get('doors', []) + E.get('windows', []):
        reqs[it['asset']] = cfg['asset_requests'][it['asset']]
    for aid in sorted(reqs): ensure(R, aid, reqs[aid]['type'], reqs[aid].get('params', {}), log)
    save_reg(R)
    reset(); MATS.clear(); sc = bpy.context.scene; root = bpy.data.collections.new(f'ENV_{env_name}'); sc.collection.children.link(root)
    st = E['style']; w, d, H = E['room']['width'], E['room']['depth'], E['room'].get('height', 3.2); cx, cy = E['room'].get('center', [0, 0])
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2; T = 0.15
    floor = plane(root, 'floor', w, d, (cx, cy, 0), mat('floor', st['floor']), uv_scale=(w / st.get('floor_tile_m', 2.0), d / st.get('floor_tile_m', 2.0)))
    walls = {'S': ((x0, y0), (x1, y0), 0), 'E': ((x1, y0), (x1, y1), 0), 'N': ((x1, y1), (x0, y1), 0), 'W': ((x0, y1), (x0, y0), 0)}   # CCW: left normal points inward
    def along(k, at):
        a, b, _ = walls[k]; L = math.dist(a, b); ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L; q = (at, a[1]) if k in ('N', 'S') else (a[0], at)
        return (q[0] - a[0]) * ux + (q[1] - a[1]) * uy - L / 2          # 'at' = world x (N/S walls) or world y (E/W walls) -> offset from wall middle
    openings = {k: [] for k in walls}; obstacles = []; anchors = {}; footprints = []; walk_extra = []; ext_regions = []
    for dr in E.get('doors', []):
        off = along(dr['wall'], dr['at']); hw = cfg['asset_requests'][dr['asset']]['params'].get('width', 1.2) / 2 + 0.1; openings[dr['wall']].append((off - hw, off + hw))
    wm = mat(f'wall_{env_name}', st['wall'])
    for k, (a, b, face) in walls.items():                                   # face = direction the wall's inner side faces (deg, 0=-Y... set below)
        L = math.dist(a, b); ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L; nx, ny = -uy, ux   # inward normal (walls run CCW)
        cuts = sorted(openings[k]); segs = []; s0 = 0.0
        for o0, o1 in cuts: segs.append((s0, L / 2 + o0)); s0 = L / 2 + o1
        segs.append((s0, L))
        for i, (sa, sb) in enumerate(segs):
            if sb - sa < 0.01: continue
            m = ((sa + sb) / 2); px, py = a[0] + ux * m, a[1] + uy * m; ang = math.atan2(uy, ux)
            box(root, f'wall_{k}{i}', (sb - sa, T, H), (px - nx * T / 2, py - ny * T / 2, H / 2), mat('wall_core', color=st.get('wall_core', '#e9dcc6')), rot=(0, 0, ang))
            wall_plane(root, f'wallpaint_{k}{i}', sb - sa, H, (px + nx * 0.003, py + ny * 0.003, H / 2), wm, math.degrees(math.atan2(nx, -ny)), uv_scale=((sb - sa) / 4.0, 1))
            box(root, f'base_{k}{i}', (sb - sa, 0.03, 0.12), (px + nx * 0.015, py + ny * 0.015, 0.06), mat('baseboard', color=st.get('baseboard', '#3b4252')), rot=(0, 0, ang))
            p0 = (a[0] + ux * sa, a[1] + uy * sa); p1 = (a[0] + ux * sb, a[1] + uy * sb)
            obstacles.append(dict(id=f'wall_{k}{i}', poly=[[p0[0], p0[1]], [p1[0], p1[1]], [p1[0] - nx * T, p1[1] - ny * T], [p0[0] - nx * T, p0[1] - ny * T]]))
        if cuts and E.get('exterior'):                                       # small exterior zone behind each door (painted backdrop = simulated depth)
            ex = E['exterior']
            for o0, o1 in cuts:
                m = L / 2 + (o0 + o1) / 2; px, py = a[0] + ux * m, a[1] + uy * m; ang = math.atan2(uy, ux); ew, ed = ex.get('width', 4.0), ex.get('depth', 3.0)
                cxe, cye = px - nx * (T + ed / 2), py - ny * (T + ed / 2)
                plane(root, f'ext_floor_{k}', ew, ed, (cxe, cye, 0), mat('ext_floor', ex['floor']), rot=(0, 0, ang), uv_scale=(ew / 2, ed / 2))
                bx, by = px - nx * (T + ed), py - ny * (T + ed)
                wall_plane(root, f'ext_backdrop_{k}', ew, H, (bx, by, H / 2), mat('ext_backdrop', ex['backdrop']), math.degrees(math.atan2(nx, -ny)))
                for sgn in (-1, 1):
                    sx, sy = px + ux * sgn * ew / 2 - nx * (T + ed / 2), py + uy * sgn * ew / 2 - ny * (T + ed / 2)
                    box(root, f'ext_side_{k}{sgn}', (0.1, ed, H), (sx, sy, H / 2), mat('ext_side', ex['backdrop']), rot=(0, 0, ang))
                corners = [rot2((-ew / 2, -ed / 2), ang), rot2((ew / 2, -ed / 2), ang), rot2((ew / 2, ed / 2), ang), rot2((-ew / 2, ed / 2), ang)]
                ext_regions.append([[cxe + q[0], cye + q[1]] for q in corners])
                hw = (o1 - o0) / 2 - 0.1; walk_extra.append([[px + ux * hw + nx * 0.2, py + uy * hw + ny * 0.2], [px - ux * hw + nx * 0.2, py - uy * hw + ny * 0.2], [px - ux * hw - nx * (T + 0.2), py - uy * hw - ny * (T + 0.2)], [px + ux * hw - nx * (T + 0.2), py + uy * hw - ny * (T + 0.2)]])
    # place assets (append the candidate collection, then transform)
    placed = []
    def place(item, wall_mount=False):
        e = R['assets'][item['asset']]
        with bpy.data.libraries.load(e['source_path'], link=False) as (src, dst): dst.collections = [item['asset']]
        col = dst.collections[0]; inst = bpy.data.collections.new(f"{item['id']}"); root.children.link(inst)
        if wall_mount:
            wk = item['wall']; a, b, _ = walls[wk]; L = math.dist(a, b); ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L; nx, ny = -uy, ux
            m = L / 2 + along(wk, item['at']); px, py = a[0] + ux * m, a[1] + uy * m
            pos = (px, py, item.get('z_offset', 0.0)); rz = math.atan2(uy, ux) + math.pi          # asset front (-Y) faces into the room
        else: pos = (item['pos'][0], item['pos'][1], 0.0); rz = math.radians(item.get('rot', 0))
        M = Matrix.Translation(pos) @ Matrix.Rotation(rz, 4, 'Z')
        for o in list(col.objects):
            o.matrix_world = M @ o.matrix_basis; inst.objects.link(o)      # saved candidates have no evaluated world matrix: compose from basis
        bpy.data.collections.remove(col)
        fp = e['collision']['footprint']; wfp = [[pos[0] + q[0], pos[1] + q[1]] for q in (rot2(p, rz) for p in fp)] if fp else None
        rec = dict(id=item['id'], asset=item['asset'], asset_version=e['version'], approval_status=e['approval_status'], pos=[round(pos[0], 4), round(pos[1], 4), round(pos[2], 4)], rot_deg=round(math.degrees(rz), 3),
                   footprint_world=wfp, height=e['collision']['height'], mounted=e['collision']['mounted'],
                   anchors={k: [round(pos[0] + rot2(v[:2], rz)[0], 4), round(pos[1] + rot2(v[:2], rz)[1], 4), round(v[2] + pos[2], 4)] for k, v in e['anchors'].items()}, text=e.get('text'))
        if fp and e['collision']['mounted'] in ('floor',): obstacles.append(dict(id=item['id'], poly=wfp))
        for x in e['collision'].get('extra', []):
            if 'poly' in x: obstacles.append(dict(id=f"{item['id']}.{x['id']}", poly=[[pos[0] + q[0], pos[1] + q[1]] for q in (rot2(p, rz) for p in x['poly'])]))
            else:
                (ax, ay), (bx, by) = [(pos[0] + q[0], pos[1] + q[1]) for q in (rot2(p, rz) for p in x['seg'])]; L2 = math.dist((ax, ay), (bx, by)); tx, ty = (bx - ax) / L2 * x['thick'] / 2, (by - ay) / L2 * x['thick'] / 2
                obstacles.append(dict(id=f"{item['id']}.{x['id']}", poly=[[ax + ty, ay - tx], [bx + ty, by - tx], [bx - ty, by + tx], [ax - ty, ay + tx]]))
        placed.append(rec); return rec
    for dr in E.get('doors', []): place(dict(dr, id=dr.get('id', dr['asset'])), wall_mount=True)
    for wn in E.get('windows', []): place(dict(wn, id=wn.get('id', wn['asset'])), wall_mount=True)
    for it in E['props']: place(it, wall_mount='wall' in it)
    marks = {k: v for k, v in E.get('marks', {}).items()}
    interior = [[x0 + 0.02, y0 + 0.02], [x1 - 0.02, y0 + 0.02], [x1 - 0.02, y1 - 0.02], [x0 + 0.02, y1 - 0.02]]
    envj = dict(name=env_name, builder=BUILDER_VERSION, room=dict(bounds=[x0, y0, x1, y1], height=H), walkable=[interior] + walk_extra + ext_regions, camera_space=[interior] + ext_regions,
                obstacles=obstacles, props=placed, marks=marks, lighting=E['lighting'], asset_resolution=log)
    os.makedirs(OUT, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/ENV_{env_name}.blend'); json.dump(envj, open(f'{OUT}/ENV_{env_name}.json', 'w'), indent=1)
    print('ENV', env_name, len(placed), 'props;', sum(1 for l in log if 'generated' in l['via']), 'generated,', sum(1 for l in log if 'cache' in l['via']), 'reused')
    return envj
if __name__ == '__main__':
    CF, NAME, OUT = sys.argv[-3:]; build_environment(json.load(open(CF)), NAME, OUT)
def apply_lighting(sc, L, res=(540, 960)):
    """reusable Workbench lighting preset (stylized, flat-painterly; character materials untouched)."""
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100; sc.display.render_aa = '8'
    sh = sc.display.shading; sh.light = L['light']; sh.studio_light = L['studio_light']; sh.studiolight_rotate_z = math.radians(L['studiolight_rotate_z_deg'])
    sh.color_type = L['color_type']; sh.show_shadows = L['shadows']; sh.shadow_intensity = L['shadow_intensity']; sh.show_specular_highlight = L['specular']
    sc.display.light_direction = L['light_direction']; sc.display.shadow_focus = L['shadow_focus']
    sh.show_cavity = L['cavity']; sh.cavity_type = 'WORLD'; sh.cavity_ridge_factor = L['cavity_ridge']; sh.cavity_valley_factor = L['cavity_valley']
    sh.background_type = 'VIEWPORT'; sh.background_color = [(x / 255) ** 2.2 for x in PT.hexrgb(L['background'])]

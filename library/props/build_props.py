# Reoddity asset library (D-056): builds the EP001 props as one .blend each (collection named after the prop, textures packed).
# Warm Studio style: flat painted colours from the Stage 5 palette, painted textures via the approved stage5_painter (read only), own
# material prefix LIB_ (never S51_), no lights, no render-setting changes. Asset convention as Stage 5: Z-up metres, front faces -Y;
# wall props: back on the wall plane y=0 at their mounting height; surface props: origin at the bottom centre.
# usage: [PROPS_ONLY=id,id] python3 -I library/props/build_props.py OUTDIR     (bpy 5.3 module; deterministic: same script -> same geometry/textures)
import sys, os, json, math, random, hashlib
OUT = os.path.abspath(sys.argv[-1]); HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, f'{W}/s5'); import stage5_painter as PT                     # approved painter, imported read-only
from PIL import Image, ImageDraw, ImageFont
import bpy, bmesh
from mathutils import Vector
INK, RED, CREAM, BLUE, ORANGE, YELLOW, SLATE, GREEN = '#1b1b1e', '#d7263d', '#f4f1ea', '#4aa3ff', '#ff6b4a', '#ffc845', '#2e3440', '#4caf6d'
def lin(h): return tuple((x / 255) ** 2.2 for x in PT.hexrgb(h))
def material(name, color=None, image=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    b.inputs['Roughness'].default_value = 0.85
    if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = 0.15
    if image:
        img = bpy.data.images.load(image); img.pack(); n = nt.nodes.new('ShaderNodeTexImage'); n.image = img; n.interpolation = 'Linear'
        nt.links.new(n.outputs['Color'], b.inputs['Base Color']); nt.nodes.active = n; m.diffuse_color = (*lin(color or '#cccccc'), 1)
    else: b.inputs['Base Color'].default_value = (*lin(color), 1); m.diffuse_color = (*lin(color), 1)
    return m
def obj(coll, name, bm, m, loc=(0, 0, 0), rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    o = bpy.data.objects.new(name, me); o.location = loc; o.rotation_euler = rot; coll.objects.link(o); return o
def cube(size):
    bm = bmesh.new(); bm.loops.layers.uv.new(); bmesh.ops.create_cube(bm, size=1.0, calc_uvs=True); bmesh.ops.scale(bm, vec=size, verts=bm.verts); return bm
def plane_xz(w, h):
    """a w x h plane facing -Y with 0..1 UVs (texture upright when seen from the front)."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new(); vs = [bm.verts.new(v) for v in ((-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2))]
    f = bm.faces.new(vs); f.normal_update()
    if f.normal.y > 0: f.normal_flip()
    for l in f.loops: l[uv].uv = (l.vert.co.x / w + 0.5, l.vert.co.z / h + 0.5)
    return bm
def cylinder_y(r, d, seg=48, uvdisc=False):
    """cylinder along Y (a disc facing -Y), front cap UV-mapped as a disc."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=d)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=__import__('mathutils').Matrix.Rotation(math.radians(90), 3, 'X'))
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (l.vert.co.x / (2 * r) + 0.5, l.vert.co.z / (2 * r) + 0.5)
    return bm
def font(sz): return ImageFont.truetype(PT.FONT_BLACK, sz)
def font_b(sz): return ImageFont.truetype(PT.FONT_BOLD, sz)
def save(img, d, name): p = f'{d}/{name}.png'; img.convert('RGB').save(p); return p
def painted(img, base, seed):
    rnd = random.Random(seed); img = PT.strokes(img, rnd, PT.hexrgb(base), 120, img.size[0] * 0.3, img.size[1] * 0.05, 0.10); return PT.edge_shade(img, 0.18, 0.04)
# ------------------------------------------------------------------ props
def p_wall_clock(coll, d, spin=None):
    R, Z = 0.17, 2.05; S = 1024; img = Image.new('RGBA', (S, S), PT.hexrgb(CREAM) + (255,)); img = painted(img, CREAM, 'clock'); g = ImageDraw.Draw(img); c = S / 2
    for i in range(60):
        a = math.radians(i * 6); r0 = c * (0.80 if i % 5 else 0.70); r1 = c * 0.88; w = 14 if i % 5 == 0 else 5
        g.line([(c + r0 * math.sin(a), c - r0 * math.cos(a)), (c + r1 * math.sin(a), c - r1 * math.cos(a))], fill=PT.hexrgb(INK) + (255,), width=w)
    f = font(int(S * 0.11))
    for n in (12, 3, 6, 9):
        a = math.radians(n * 30); t = str(n); tw = g.textlength(t, font=f); r = c * 0.55
        g.text((c + r * math.sin(a) - tw / 2, c - r * math.cos(a) - S * 0.07), t, font=f, fill=PT.hexrgb(INK) + (255,))
    face = save(img, d, 'clock_face')
    obj(coll, 'clock_rim', cylinder_y(R + 0.02, 0.05), material('LIB_ep_wall_clock_rim', SLATE), (0, -0.025, Z))
    obj(coll, 'clock_face', cylinder_y(R, 0.002), material('LIB_ep_wall_clock_face', CREAM, face), (0, -0.051, Z))   # a disc, so no square corners
    hm = material('LIB_ep_wall_clock_hands', INK); sm = material('LIB_ep_wall_clock_second', RED)
    for name, L, w, ang, m in (('hand_hour', 0.085, 0.018, -60, hm), ('hand_minute', 0.13, 0.012, 150, hm), ('hand_second', 0.14, 0.005, 95, sm)):   # 10:25 and a bit
        y = -0.056 - 0.003 * ('second' in name)
        if spin is None:
            o = obj(coll, name, cube((w, 0.004, L)), m, (0, -0.056, Z), (0, math.radians(ang), 0))
            o.location = (L / 2 * math.sin(math.radians(ang)), y, Z + L / 2 * math.cos(math.radians(ang)))
        else:                                   # animated: the hand turns about the clock centre (an empty pivot), linear and cyclic
            pv = bpy.data.objects.new(f'{name}_pivot', None); coll.objects.link(pv); pv.location = (0, y, Z); pv.rotation_euler = (0, math.radians(ang), 0)
            o = obj(coll, name, cube((w, 0.004, L)), m, (0, 0, L / 2)); o.parent = pv
            per = spin[name.split('_')[1]]      # seconds per turn (None: still)
            if per:
                pv.keyframe_insert('rotation_euler', index=1, frame=1)
                pv.rotation_euler[1] = math.radians(ang + 360); pv.keyframe_insert('rotation_euler', index=1, frame=1 + per * 30)
                for fc in fcurves(pv):
                    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
                    fc.modifiers.new('CYCLES')
    obj(coll, 'hand_cap', cylinder_y(0.012, 0.01, 24), hm, (0, -0.062, Z))
    rec = dict(mount='wall', mount_z=Z, dims=[2 * R + 0.04, 0.07, 2 * R + 0.04], anchors={'look_at': [0, -0.06, Z]}, footprint=[[-R, -0.07], [R, -0.07], [R, 0], [-R, 0]],
               text=['12', '3', '6', '9'], intent='round wall clock for the body-clock beat (S12)')
    if spin: rec.update(animated={k: v for k, v in spin.items()}, intent="time-lapse wall clock: the second hand races, the minute hand barely moves ('forty eight hours', S02)")
    return rec
def fcurves(ob):
    """F-curves of an object's action (Blender 5 layered actions, or the legacy list)."""
    a = ob.animation_data.action
    if hasattr(a, 'layers') and a.layers:
        return [fc for st in a.layers[0].strips for fc in st.channelbag(ob.animation_data.action_slot).fcurves]
    return list(a.fcurves)
def p_wall_clock_tl(coll, d):
    return p_wall_clock(coll, d, spin={'second': 0.6, 'minute': 120.0, 'hour': None})   # time-lapse that barely moves
def p_poster_wlb(coll, d):
    w, h, Z = 0.78, 1.0, 1.62
    p = PT.paint({'kind': 'sign', 'color': YELLOW, 'lines': ['WORK-LIFE', 'BALANCE', 'initiative'], 'sizes': [0.17, 0.17, 0.09], 'ink': [INK, RED, INK], 'border': INK, 'px': [780, 1000]}, d)
    obj(coll, 'poster', plane_xz(w, h), material('LIB_ep_poster_wlb_print', YELLOW, p), (0, -0.012, Z))
    obj(coll, 'poster_back', cube((w + 0.04, 0.01, h + 0.04)), material('LIB_ep_poster_wlb_frame', INK), (0, -0.005, Z))
    return dict(mount='wall', mount_z=Z, dims=[w + 0.04, 0.02, h + 0.04], anchors={'look_at': [0, -0.015, Z], 'read_center': [0, -0.015, Z]}, footprint=[[-w / 2, -0.02], [w / 2, -0.02], [w / 2, 0], [-w / 2, 0]],
                text=['WORK-LIFE', 'BALANCE', 'initiative'], intent="company 'work-life balance' poster (S38)")
def p_calendar(coll, d):
    w, h, Z = 0.70, 0.92, 1.50; PX, PY = 700, 920; img = Image.new('RGBA', (PX, PY), PT.hexrgb(CREAM) + (255,)); img = painted(img, CREAM, 'cal'); g = ImageDraw.Draw(img)
    g.rectangle([0, 0, PX, 170], fill=PT.hexrgb(RED) + (255,)); f = font(110); tw = g.textlength('MONDAY', font=f); g.text(((PX - tw) / 2, 18), 'MONDAY', font=f, fill=PT.hexrgb(CREAM) + (255,))
    hours = ['8', '9', '10', '11', '12', '1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '11']; top, row = 195, (PY - 215) / len(hours); fb = font_b(30); fm = font(34)
    for i, hr in enumerate(hours):
        y = top + i * row; g.line([(70, y), (PX - 20, y)], fill=PT.hexrgb(SLATE) + (110,), width=2); g.text((18, y + 4), hr, font=fb, fill=PT.hexrgb(SLATE) + (255,))
    blocks = [(0, 2, BLUE), (2, 3, ORANGE), (3, 5, YELLOW), (5, 6, BLUE), (6, 8, ORANGE), (8, 9, GREEN), (9, 11, BLUE), (11, 12, YELLOW), (12, 14, ORANGE), (14, 16, BLUE)]
    for a, b, col in blocks:
        y0, y1 = top + a * row + 4, top + b * row - 4; g.rounded_rectangle([82, y0, PX - 30, y1], radius=10, fill=PT.hexrgb(col) + (255,), outline=PT.hexrgb(INK) + (255,), width=3)
        tw = g.textlength('MEETING', font=fm); g.text(((82 + PX - 30 - tw) / 2, (y0 + y1) / 2 - 20), 'MEETING', font=fm, fill=PT.hexrgb(INK) + (255,))
    page = save(img, d, 'calendar_page')
    obj(coll, 'calendar_page', plane_xz(w, h), material('LIB_ep_calendar_page', CREAM, page), (0, -0.012, Z))
    obj(coll, 'calendar_back', cube((w + 0.03, 0.008, h + 0.03)), material('LIB_ep_calendar_board', SLATE), (0, -0.005, Z))
    rm = material('LIB_ep_calendar_rings', '#c0c6cf')
    for x in (-0.2, 0.0, 0.2): obj(coll, f'ring{x}', cylinder_y(0.012, 0.012, 16), rm, (x, -0.02, Z + h / 2 - 0.02))
    return dict(mount='wall', mount_z=Z, dims=[w + 0.03, 0.03, h + 0.03], anchors={'look_at': [0, -0.015, Z], 'read_center': [0, -0.015, Z + 0.2]}, footprint=[[-w / 2, -0.03], [w / 2, -0.03], [w / 2, 0], [-w / 2, 0]],
                text=['MONDAY', 'MEETING'], intent="wall calendar: 'MONDAY' packed with meeting blocks 8am-11pm (S26/S45/S48)")
def p_globe(coll, d):
    R = 0.11; S = 1024; img = Image.new('RGBA', (S, S // 2), PT.hexrgb(BLUE) + (255,)); img = painted(img, BLUE, 'ocean'); g = ImageDraw.Draw(img); rnd = random.Random('globe-land')
    for k in range(7):                                                        # stylised continents: overlapping rounded blobs
        cx, cy = rnd.uniform(0.05, 0.95) * S, rnd.uniform(0.22, 0.78) * S / 2
        for _ in range(9):
            dx, dy, r = rnd.gauss(0, S * 0.04), rnd.gauss(0, S * 0.03), rnd.uniform(S * 0.02, S * 0.05)
            for off in (0, -S, S): g.ellipse([cx + dx - r + off, cy + dy - r, cx + dx + r + off, cy + dy + r], fill=PT.hexrgb(GREEN) + (255,))
    g.rectangle([0, 0, S, S * 0.04], fill=PT.hexrgb(CREAM) + (255,)); g.rectangle([0, S / 2 * 0.96, S, S / 2], fill=PT.hexrgb(CREAM) + (255,))
    tex = save(img, d, 'globe_map')
    bm = bmesh.new(); uv = bm.loops.layers.uv.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=R, calc_uvs=True)
    tilt = math.radians(23.4); H = 0.07 + R + 0.02
    ob = obj(coll, 'globe_ball', bm, material('LIB_ep_globe_map', BLUE, tex), (0, 0, H), (0, tilt, 0))
    mm = material('LIB_ep_globe_stand', '#c8925a'); am = material('LIB_ep_globe_arm', SLATE)
    bmr = bmesh.new(); bmesh.ops.create_circle(bmr, segments=48, radius=R + 0.015); ring = bmesh.ops.extrude_edge_only(bmr, edges=bmr.edges)
    bmesh.ops.translate(bmr, vec=(0, 0, 0.008), verts=[v for v in ring['geom'] if isinstance(v, bmesh.types.BMVert)])
    obj(coll, 'globe_meridian', bmr, am, (0, 0, H), (math.radians(90), tilt, 0))
    bm2 = bmesh.new(); bmesh.ops.create_cone(bm2, cap_ends=True, segments=40, radius1=0.075, radius2=0.06, depth=0.025); obj(coll, 'globe_base', bm2, mm, (0, 0, 0.0125))
    obj(coll, 'globe_stem', cube((0.016, 0.016, H - 0.025 - R * 0.95)), am, (0, 0, 0.025 + (H - 0.025 - R * 0.95) / 2))
    return dict(mount='surface', dims=[0.26, 0.26, H + R + 0.02], anchors={'look_at': [0, 0, H]}, footprint=[[-0.08, -0.08], [0.08, -0.08], [0.08, 0.08], [-0.08, 0.08]],
                intent='desk globe for the slow-rotation science beat (S07); static (no spin channel)')
def p_briefcase(coll, d):
    """Joe's office briefcase, standing on the floor beside the desk (Joe has no finger bones, so it is never carried: D-item)."""
    W_, D_, H_ = 0.42, 0.11, 0.30; LEATHER, BRASS = '#7a4a2a', '#d9a441'
    S = 512; img = Image.new('RGBA', (S, S), PT.hexrgb(LEATHER) + (255,)); img = painted(img, LEATHER, 'briefcase'); tex = save(img, d, 'briefcase_leather')
    body = cube((W_, D_, H_)); bmesh.ops.bevel(body, geom=list(body.edges), offset=0.018, segments=4, affect='EDGES')
    obj(coll, 'case_body', body, material('LIB_ep_briefcase_leather', LEATHER, tex), (0, 0, H_ / 2))
    seam = cube((W_ + 0.004, D_ + 0.004, 0.008)); bmesh.ops.bevel(seam, geom=list(seam.edges), offset=0.003, segments=2, affect='EDGES')
    dm = material('LIB_ep_briefcase_trim', '#3a2416'); obj(coll, 'case_seam', seam, dm, (0, 0, H_ - 0.07))
    bm_ = material('LIB_ep_briefcase_brass', BRASS)
    for x in (-0.13, 0.13):
        obj(coll, f'latch{x:+.2f}', cube((0.035, 0.010, 0.028)), bm_, (x, -D_ / 2 - 0.004, H_ - 0.07))
        obj(coll, f'handle_mount{x:+.2f}', cube((0.022, 0.026, 0.016)), bm_, (x * 0.62, 0, H_ + 0.006))
    hb = bmesh.new(); prof = [(math.cos(a) * 0.009, math.sin(a) * 0.009) for a in (i * math.pi / 4 for i in range(8))]
    span, rise, n = 0.16, 0.055, 14; rings = []
    for k in range(n + 1):
        t = k / n; x = -span / 2 + span * t; z = H_ + 0.012 + rise * math.sin(math.pi * t) ** 0.6
        rings.append([hb.verts.new((x, py, z + px)) for px, py in prof])
    for a, b in zip(rings, rings[1:]):
        for i in range(8): hb.faces.new((a[i], a[(i + 1) % 8], b[(i + 1) % 8], b[i]))
    ho = obj(coll, 'handle', hb, dm)
    for p_ in ho.data.polygons: p_.use_smooth = True
    return dict(mount='floor', dims=[W_ + 0.01, D_ + 0.02, H_ + 0.075], anchors={'look_at': [0, 0, H_ * 0.6]},
                footprint=[[-W_ / 2, -D_ / 2 - 0.01], [W_ / 2, -D_ / 2 - 0.01], [W_ / 2, D_ / 2], [-W_ / 2, D_ / 2]],
                intent="Joe's briefcase, set down beside the office desk ('Until Monday.')")
PROPS = dict(ep_wall_clock=p_wall_clock, ep_wall_clock_tl=p_wall_clock_tl, ep_poster_wlb=p_poster_wlb, ep_calendar=p_calendar, ep_globe=p_globe, ep_briefcase=p_briefcase)
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); meta = {}
    only = [x for x in os.environ.get('PROPS_ONLY', '').split(',') if x]   # rebuild only these (other props keep their recorded files)
    for pid, fn in PROPS.items():
        if only and pid not in only: continue
        bpy.ops.wm.read_factory_settings(use_empty=True); d = f'{OUT}/{pid}'; os.makedirs(f'{d}/tex', exist_ok=True)
        coll = bpy.data.collections.new(pid); bpy.context.scene.collection.children.link(coll); m = fn(coll, f'{d}/tex')
        bad = [x.name for x in bpy.data.materials if not x.name.startswith('LIB_') and x.users]
        assert not bad, f'{pid}: non-library materials {bad}'
        assert not [o for o in bpy.data.objects if o.type == 'LIGHT'], 'props may not add lights'
        f = f'{d}/{pid}.blend'; bpy.ops.wm.save_as_mainfile(filepath=f, compress=True)
        meta[pid] = dict(m, file=f'props/{pid}/{pid}.blend', collection=pid, material_prefix='LIB_', objects=sorted(o.name for o in coll.objects), sha256=sha(f))
    json.dump(meta, open(f'{OUT}/build_meta.json', 'w'), indent=1, sort_keys=True); print(json.dumps({k: v['sha256'][:12] for k, v in meta.items()}))

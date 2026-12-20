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
def p_game_controller(coll, d):
    """Joe's game controller for the 'his hobbies' shot (owner O13 card: video games on the sofa). Held under both palms: Joe has
    no finger bones, so the pose library places it, never a grip. Local frame: X across (his left = +X), -Y toward the TV, Z up."""
    BODY, ACC = '#2B2D31', '#4a4f57'
    bm_ = cube((0.135, 0.062, 0.032)); bmesh.ops.bevel(bm_, geom=list(bm_.edges), offset=0.012, segments=4, affect='EDGES')
    body = obj(coll, 'pad_body', bm_, material('LIB_ep_controller_body', BODY))
    for sx in (-1, 1):                                                    # the two grips, angled back and down like a real pad
        g = cube((0.050, 0.085, 0.036)); bmesh.ops.bevel(g, geom=list(g.edges), offset=0.016, segments=4, affect='EDGES')
        obj(coll, f'pad_grip{sx:+d}', g, body.data.materials[0], (sx * 0.074, 0.026, -0.008), (math.radians(-12), 0, math.radians(sx * 14)))
    acc = material('LIB_ep_controller_keys', ACC)
    for sx in (-0.030, 0.030):                                            # thumbsticks
        st = cylinder_y(0.012, 0.014, seg=24); bmesh.ops.rotate(st, verts=st.verts, cent=(0, 0, 0), matrix=__import__('mathutils').Matrix.Rotation(math.radians(90), 3, 'X'))
        obj(coll, f'pad_stick{sx:+.3f}', st, acc, (sx, 0.012, 0.020))
    for k, (x, y) in enumerate(((0.050, -0.016), (0.062, -0.004), (0.050, 0.008), (0.038, -0.004))):   # face buttons
        obj(coll, f'pad_btn{k}', cube((0.009, 0.009, 0.007)), acc, (x, y, 0.017))
    obj(coll, 'pad_dpad_h', cube((0.026, 0.008, 0.006)), acc, (-0.050, -0.004, 0.017)); obj(coll, 'pad_dpad_v', cube((0.008, 0.026, 0.006)), acc, (-0.050, -0.004, 0.017))
    for o in coll.objects:
        for p_ in o.data.polygons: p_.use_smooth = True
    return dict(mount='held', dims=[0.21, 0.12, 0.05], anchors={'look_at': [0, 0, 0]}, footprint=[[-0.105, -0.035], [0.105, -0.035], [0.105, 0.085], [-0.105, 0.085]],
                intent="Joe's game controller, held under both palms in the sofa gaming pose (pose library JOE_SIT_SOFA_GAMING)")


def p_duvet_single(coll, d):
    """A duvet for one sleeper lying on his back, from his feet to his chest, over his arms (owner O13: 'make Joe actually use
    the bed'). Built over the pose library's JOE_LIE_BED body: a soft heightfield with leg and feet ridges and a torso dome that
    covers his arms at his sides, edges dropping over the mattress side. Local frame: Y runs foot (-Y) to head (+Y), origin at the foot end on the mattress top, centred on him."""
    COL = '#8fb3c9'
    LEN, WID, NX, NY = 1.32, 0.80, 40, 60
    def h(x, y):
        t = y / LEN; base = 0.035
        legs = sum(0.155 * math.exp(-((x - sx) / 0.095) ** 2) for sx in (-0.11, 0.11)) * (0.75 + 0.25 * t)
        feet = sum(0.19 * math.exp(-((x - sx) / 0.085) ** 2) * math.exp(-((y - 0.11) / 0.09) ** 2) for sx in (-0.12, 0.12))
        hips = 0.23 * math.exp(-(x / 0.21) ** 2) * math.exp(-((y - (LEN - 0.20)) / 0.25) ** 2)
        torso = 0.22 * math.exp(-(x / 0.30) ** 4) / (1 + math.exp(-(y - (LEN - 0.60)) / 0.05))   # over his belly, chest and both arms
        g = base + max(legs, feet, hips, torso) * 1.0 + 0.04 * math.exp(-(x / 0.25) ** 2)
        e = min(1.0, (WID / 2 - abs(x)) / 0.08)                          # soft fall at the sides
        return g * max(0.0, e) ** 0.5
    bm = bmesh.new(); grid = []
    for j in range(NY + 1):
        y = LEN * j / NY; row = []
        for i in range(NX + 1):
            x = -WID / 2 + WID * i / NX; row.append(bm.verts.new((x, y, h(x, y))))
        grid.append(row)
    for j in range(NY):
        for i in range(NX): bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    for row in (grid[0],):                                                # foot-end flap down over the mattress edge
        low = [bm.verts.new((v.co.x, v.co.y - 0.03, -0.10)) for v in row]
        for i in range(NX): bm.faces.new((row[i], low[i], low[i + 1], row[i + 1]))
    for side in (0, NX):                                                  # side flaps
        col = [grid[j][side] for j in range(NY + 1)]; dx = -0.03 if side == 0 else 0.03
        low = [bm.verts.new((v.co.x + dx, v.co.y, -0.10)) for v in col]
        for j in range(NY):
            f = (col[j], col[j + 1], low[j + 1], low[j]) if side == 0 else (col[j], low[j], low[j + 1], col[j + 1]); bm.faces.new(f)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj(coll, 'duvet', bm, material('LIB_ep_duvet', COL))
    sol = o.modifiers.new('Solidify', 'SOLIDIFY'); sol.thickness = 0.012; sol.offset = 1.0
    for p_ in o.data.polygons: p_.use_smooth = True
    return dict(mount='surface', dims=[WID + 0.06, LEN + 0.03, 0.32], anchors={'look_at': [0, LEN * 0.5, 0.12]},
                footprint=[[-WID / 2 - 0.03, -0.03], [WID / 2 + 0.03, -0.03], [WID / 2 + 0.03, LEN], [-WID / 2 - 0.03, LEN]],
                intent="Joe's duvet from his feet to his chest when he lies in bed ('a decent night's sleep'), pose library JOE_LIE_BED")


# ------------------------------------------------------------------ channel watermark (owner decision O10): REODDITY printed in-world
BRAND = 'REODDITY'; BRAND_FONT = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'   # the caption font
def brand_tex(d, name, aspect, px=1024):
    """white REODDITY on a transparent canvas of aspect w:h, text filling 92 % of the width (no outline, shadow or 2nd colour)."""
    W_ = px; H_ = max(8, int(round(px / aspect))); img = Image.new('RGBA', (W_, H_), (255, 255, 255, 0)); g = ImageDraw.Draw(img)
    sz = H_; f = ImageFont.truetype(BRAND_FONT, sz)
    while True:
        l, t, r, b = g.textbbox((0, 0), BRAND, font=f)
        if r - l <= W_ * 0.92 and b - t <= H_ * 0.80: break
        sz = int(sz * 0.96); f = ImageFont.truetype(BRAND_FONT, sz)
    g.text(((W_ - (r - l)) / 2 - l, (H_ - (b - t)) / 2 - t), BRAND, font=f, fill=(255, 255, 255, 255))
    p = f'{d}/{name}.png'; img.save(p); return p
def decal_material(name, image):
    """the printed mark: white ink taking the scene light (same roughness as the props), alpha from the text."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    b.inputs['Roughness'].default_value = 0.85
    if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = 0.15
    img = bpy.data.images.load(image); img.pack(); n = nt.nodes.new('ShaderNodeTexImage'); n.image = img; n.interpolation = 'Linear'
    nt.links.new(n.outputs['Color'], b.inputs['Base Color']); nt.links.new(n.outputs['Alpha'], b.inputs['Alpha']); nt.nodes.active = n
    if hasattr(m, 'surface_render_method'): m.surface_render_method = 'DITHERED'
    m.diffuse_color = (1, 1, 1, 1); return m
def patch(fn, nu, nv):
    """a grid surface P = fn(u, v), u, v in 0..1, with UV = (u, v)."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new(); V = [[bm.verts.new(fn(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            f = bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))
            for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uv].uv = (a / nu, b / nv)
    return bm
def brand_on_plane(coll, d, key, w, h, loc, rot=(0, 0, 0)):
    """a flat printed mark w x h facing -Y at loc (0.6 mm proud of the surface it sits on)."""
    tex = brand_tex(d, f'brand_{key}', w / h); o = obj(coll, f'brand_{key}', plane_xz(w, h), decal_material(f'LIB_brand_{key}', tex), loc, rot)
    o['brand'] = BRAND; return o
def p_briefcase_brand(coll, d):
    """the briefcase (same build as ep_briefcase, which stays as it is) with REODDITY printed on the front below the latches."""
    m = p_briefcase(coll, d); W_, D_ = 0.42, 0.11
    brand_on_plane(coll, d, 'briefcase', 0.20, 0.032, (0, -D_ / 2 - 0.0006, 0.115)); m['intent'] = "Joe's briefcase with the channel mark (O10), beside the office desk"
    m['brand'] = dict(surface='briefcase front', text=BRAND); return m
def p_mug_brand(coll, d):
    """dark desk mug, REODDITY printed round the front."""
    R, H = 0.042, 0.095; MUG = SLATE
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=R, radius2=R, depth=H); bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, H / 2))
    o = obj(coll, 'mug_body', bm, material('LIB_ep_mug_glaze', MUG)); [setattr(p_, 'use_smooth', True) for p_ in o.data.polygons]
    ib = bmesh.new(); bmesh.ops.create_cone(ib, cap_ends=True, segments=48, radius1=R - 0.004, radius2=R - 0.004, depth=0.004)
    obj(coll, 'mug_coffee', ib, material('LIB_ep_mug_coffee', '#3a2416'), (0, 0, H - 0.012))
    hb = bmesh.new(); prof = [(math.cos(a) * 0.006, math.sin(a) * 0.006) for a in (i * math.pi / 4 for i in range(8))]; rings = []
    for k in range(17):
        a = -math.pi / 2 + math.pi * k / 16; x = R + 0.022 * math.cos(a); z = H / 2 + 0.030 * math.sin(a)
        rings.append([hb.verts.new((x + px * math.cos(a), py, z + px * math.sin(a))) for px, py in prof])
    for a_, b_ in zip(rings, rings[1:]):
        for i in range(8): hb.faces.new((a_[i], a_[(i + 1) % 8], b_[(i + 1) % 8], b_[i]))
    ho = obj(coll, 'mug_handle', hb, material('LIB_ep_mug_glaze_h', MUG), (0, 0, 0), (0, 0, 0)); ho.rotation_euler = (0, 0, math.radians(0))
    [setattr(p_, 'use_smooth', True) for p_ in ho.data.polygons]
    span = math.radians(95); rr = R + 0.0006; zc, hh = H * 0.50, 0.016
    def cyl(u, v): a = -math.pi / 2 - span / 2 + span * u; return (rr * math.cos(a), rr * math.sin(a), zc - hh / 2 + hh * v)
    tex = brand_tex(d, 'brand_mug', (span * rr) / hh); o = obj(coll, 'brand_mug', patch(cyl, 24, 1), decal_material('LIB_brand_mug', tex)); o['brand'] = BRAND
    return dict(mount='surface', dims=[2 * R + 0.035, 2 * R, H], anchors={'look_at': [0, 0, H * 0.5]}, footprint=[[-R, -R], [R + 0.03, -R], [R + 0.03, R], [-R, R]],
                intent='dark desk mug with the channel mark (O10); handle points +X', brand=dict(surface='mug front', text=BRAND))
def p_notebook_brand(coll, d):
    """closed red hardcover notebook lying on the desk, REODDITY across the cover."""
    W_, L_, T_ = 0.15, 0.21, 0.018
    cv = cube((W_, L_, T_)); bmesh.ops.bevel(cv, geom=list(cv.edges), offset=0.002, segments=2, affect='EDGES'); obj(coll, 'nb_cover', cv, material('LIB_ep_notebook_cover', RED), (0, 0, T_ / 2))
    obj(coll, 'nb_pages', cube((W_ - 0.008, L_ - 0.006, T_ - 0.004)), material('LIB_ep_notebook_pages', CREAM), (0.004, 0, T_ / 2))
    obj(coll, 'nb_band', cube((0.006, L_ + 0.001, T_ + 0.001)), material('LIB_ep_notebook_band', INK), (W_ / 2 - 0.022, 0, T_ / 2))
    brand_on_plane(coll, d, 'notebook', 0.105, 0.017, (-0.010, 0, T_ + 0.0006), (math.radians(-90), 0, 0))
    return dict(mount='surface', dims=[W_, L_, T_], anchors={'look_at': [0, 0, T_]}, footprint=[[-W_ / 2, -L_ / 2], [W_ / 2, -L_ / 2], [W_ / 2, L_ / 2], [-W_ / 2, L_ / 2]],
                intent='closed red notebook on the desk with the channel mark (O10)', brand=dict(surface='notebook cover', text=BRAND))
def p_kettlebell_brand(coll, d):
    """black gym kettlebell on the floor, REODDITY printed on the front of the bell."""
    R = 0.095; KB = INK
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=R); bmesh.ops.scale(bm, vec=(1, 1, 0.92), verts=bm.verts)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, -R * 0.80), plane_no=(0, 0, -1), clear_outer=True)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, R * 0.80 * 0.92)); o = obj(coll, 'kb_bell', bm, material('LIB_ep_kettlebell_iron', KB)); [setattr(p_, 'use_smooth', True) for p_ in o.data.polygons]
    zc0 = R * 0.80 * 0.92; hb = bmesh.new(); prof = [(math.cos(a) * 0.014, math.sin(a) * 0.014) for a in (i * math.pi / 4 for i in range(8))]; rings = []
    for k in range(21):
        a = math.pi * k / 20; x = 0.070 * math.cos(a); z = zc0 + R * 0.62 + 0.085 * math.sin(a)
        rings.append([hb.verts.new((x + px * math.cos(a), py, z + px * math.sin(a))) for px, py in prof])
    for a_, b_ in zip(rings, rings[1:]):
        for i in range(8): hb.faces.new((a_[i], a_[(i + 1) % 8], b_[(i + 1) % 8], b_[i]))
    ho = obj(coll, 'kb_handle', hb, material('LIB_ep_kettlebell_iron_h', KB)); [setattr(p_, 'use_smooth', True) for p_ in ho.data.polygons]
    span, el = math.radians(70), math.radians(13); rr = R + 0.0008
    def sph(u, v):
        a = -math.pi / 2 - span / 2 + span * u; e = -el / 2 + el * v
        return (rr * math.cos(e) * math.cos(a), rr * math.cos(e) * math.sin(a), zc0 + rr * 0.92 * math.sin(e))
    tex = brand_tex(d, 'brand_kettlebell', (span * rr) / (el * rr * 0.92)); o = obj(coll, 'brand_kettlebell', patch(sph, 24, 4), decal_material('LIB_brand_kettlebell', tex)); o['brand'] = BRAND
    return dict(mount='floor', dims=[2 * R, 2 * R, zc0 + R * 0.62 + 0.1], anchors={'look_at': [0, 0, zc0]}, footprint=[[-R, -R], [R, -R], [R, R], [-R, R]],
                intent='black gym kettlebell with the channel mark (O10)', brand=dict(surface='kettlebell front', text=BRAND))
def p_cushion_brand(coll, d):
    """deep blue cushion (sofa or bed), standing against a back rest, REODDITY across the front."""
    W_, H_, T_ = 0.42, 0.40, 0.13; CU = '#2f4a7a'
    def puff(x, z): return (1 - (2 * x / W_) ** 2) * (1 - (2 * z / H_) ** 2)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new(); n = 16; Vf, Vb = {}, {}
    for i in range(n + 1):
        for j in range(n + 1):
            x = -W_ / 2 + W_ * i / n; z = -H_ / 2 + H_ * j / n; y = T_ / 2 * max(0.15, puff(x, z)) ** 0.5
            Vf[i, j] = bm.verts.new((x, -y, z + H_ / 2)); Vb[i, j] = bm.verts.new((x, y, z + H_ / 2))
    for i in range(n):
        for j in range(n):
            bm.faces.new((Vf[i, j], Vf[i + 1, j], Vf[i + 1, j + 1], Vf[i, j + 1])); bm.faces.new((Vb[i, j], Vb[i, j + 1], Vb[i + 1, j + 1], Vb[i + 1, j]))
    for k in range(n):
        for a_, b_ in (((k, 0), (k + 1, 0)), ((n, k), (n, k + 1)), ((k + 1, n), (k, n)), ((0, k + 1), (0, k))):
            bm.faces.new((Vf[a_], Vb[a_], Vb[b_], Vf[b_]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = obj(coll, 'cushion', bm, material('LIB_ep_cushion_fabric', CU)); [setattr(p_, 'use_smooth', True) for p_ in o.data.polygons]
    tw, th = 0.22, 0.036
    def front(u, v):
        x = -tw / 2 + tw * u; z = -th / 2 + th * v; return (x, -(T_ / 2 * max(0.15, puff(x, z)) ** 0.5) - 0.0008, z + H_ / 2)
    tex = brand_tex(d, 'brand_cushion', tw / th); o = obj(coll, 'brand_cushion', patch(front, 20, 3), decal_material('LIB_brand_cushion', tex)); o['brand'] = BRAND
    return dict(mount='surface', dims=[W_, T_, H_], anchors={'look_at': [0, 0, H_ / 2]}, footprint=[[-W_ / 2, -T_ / 2], [W_ / 2, -T_ / 2], [W_ / 2, T_ / 2], [-W_ / 2, T_ / 2]],
                intent='deep blue cushion for the home sofa or bed with the channel mark (O10)', brand=dict(surface='cushion front', text=BRAND))
PROPS = dict(ep_wall_clock=p_wall_clock, ep_wall_clock_tl=p_wall_clock_tl, ep_poster_wlb=p_poster_wlb, ep_calendar=p_calendar, ep_globe=p_globe, ep_briefcase=p_briefcase,
             ep_briefcase_brand=p_briefcase_brand, ep_mug_brand=p_mug_brand, ep_notebook_brand=p_notebook_brand, ep_kettlebell_brand=p_kettlebell_brand, ep_cushion_brand=p_cushion_brand, ep_game_controller=p_game_controller, ep_duvet_single=p_duvet_single)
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

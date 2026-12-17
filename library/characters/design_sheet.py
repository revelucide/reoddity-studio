"""Design sheet for the boss (CH02) and Joe's office outfit, rendered in the Warm Studio office.

  blender-python: python3 library/characters/design_sheet.py --scene <office scene .blend> --out <dir> [--sw] [--samples N]

--scene  a compiled Stage 6 office scene (Warm Studio office + its lights), e.g. s6/episodes/EP001/scenes/SC7/SC7.blend.
         It is opened read-only; nothing is saved.
--sw     software ray-cast preview (no GPU needed; shape check only)

Rows: front, three-quarter, side of [Joe current | Joe office outfit | Boss], then Boss expressions (neutral, smug grin,
fake-cheerful) and Joe outfit close-up. Output: <out>/design_sheet.png plus every frame as PNG.
"""
import bpy, math, os, sys, argparse
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.environ.get('REO_ROOT') or os.path.dirname(os.path.dirname(HERE))
JOE = f'{ROOT}/s3b/cand/MC01_v3_FACE_CANDIDATE_s3b.blend'
OUTFIT = f'{HERE}/MC01_outfit_office/MC01_outfit_office.blend'
BOSS = f'{HERE}/CH02_boss/CH02_boss.blend'
SLOTS = [('Joe (current)', -1.95), ('Joe, office outfit', -1.05), ('Boss', -0.15)]
FLOOR_Y = 0.05

EXPR = {
    'neutral': {},
    'smug grin': {'SMILE_L': 1.0, 'SMILE_R': 0.35, 'SQUINT_L': 0.85, 'SQUINT_R': 0.7, 'LID_DROOP_L': 0.45, 'LID_DROOP_R': 0.45,
                  'BROW_DOWN_R': 0.8, 'BROW_UP_L': 1.0, 'MOUTH_SHIFT_L': 1.0, 'SNEER_L': 0.5, 'LIP_PRESS': 0.4},
    'fake-cheerful': {'SMILE_L': 1.0, 'SMILE_R': 1.0, 'BROW_UP_L': 1.0, 'BROW_UP_R': 1.0, 'BROW_INNER_UP_L': 0.5, 'BROW_INNER_UP_R': 0.5,
                      'WIDE_L': 0.5, 'WIDE_R': 0.5, 'LIPS_PART': 0.6, 'JAW_OPEN': 0.25},
}


def append(path, names=None, colls=None):
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        if names is not None: dst.objects = [n for n in src.objects if n in names]
        if colls is not None: dst.collections = [n for n in src.collections if n in colls]
    return dst


def link_all(objs, coll):
    for o in objs:
        if o and o.name not in coll.objects: coll.objects.link(o)


def joe_copy(coll):
    d = append(JOE, names=['Joe_Rig', 'Arms', 'Eyes', 'Face', 'Hair', 'Legs', 'Mouth', 'Shoes', 'Shorts', 'TShirt'])
    link_all(d.objects, coll); rig = next(o for o in d.objects if o.type == 'ARMATURE')
    return rig, {o.name.split('.')[0]: o for o in d.objects}


def arm_down_pose(rig):
    """Relaxed standing pose: arms down at the sides with a slight elbow bend (no other bones touched)."""
    rig.data.pose_position = 'POSE'; bpy.context.view_layer.update()
    for s, sx in (('Left', 1), ('Right', -1)):
        for bone, target in ((f'mixamorig:{s}Arm', Vector((0.0, 0.0, -1.0))), (f'mixamorig:{s}ForeArm', Vector((0.0, -0.18, -1.0)))):
            pb = rig.pose.bones[bone]; bpy.context.view_layer.update()
            M = pb.matrix.copy(); head = M.translation; cur = (pb.tail - pb.head).normalized()
            tgt = Vector((target.x + 0.12 * sx * (bone.endswith('Arm') and not bone.endswith('ForeArm')), target.y, target.z)).normalized()
            R = cur.rotation_difference(tgt).to_matrix().to_4x4()
            pb.matrix = Matrix.Translation(head) @ R @ Matrix.Translation(-head) @ M
            bpy.context.view_layer.update()


HEAD = {'smug grin': (7.0, 5.0), 'fake-cheerful': (0.0, -5.0)}       # (pitch: positive = chin up, roll) in degrees


def head_tilt(rig, expr):
    """Small head attitude per expression (Head bone only; within the approved range of head motion)."""
    pb = rig.pose.bones['mixamorig:Head']; pb.rotation_mode = 'XYZ'
    p, r = HEAD.get(expr, (0.0, 0.0)); pb.rotation_euler = (math.radians(p), 0.0, math.radians(r)); bpy.context.view_layer.update()


def place(rig, x, yaw_deg):
    rig.matrix_world = Matrix.Translation((x, FLOOR_Y, 0)) @ Matrix.Rotation(math.radians(yaw_deg), 4, 'Z')


def set_expr(face_objs, name):
    for f in face_objs:
        if not f.data.shape_keys: continue
        for kb in f.data.shape_keys.key_blocks[1:]: kb.value = EXPR[name].get(kb.name, 0.0)
        f.data.update()


def camera(name, loc, look, lens):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.clip_start = 0.05
    c = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(c); c.location = loc
    d = (Vector(look) - Vector(loc)); c.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); return c


def sw_render(path, W, H):
    """Ray-cast shaded preview: material base colour x (0.35 + 0.65 * n.l)."""
    from PIL import Image
    sc = bpy.context.scene; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); cam = sc.camera
    M = cam.matrix_world; o = M.translation; sc.render.resolution_x, sc.render.resolution_y = W, H
    tr, br, bl, tl = [Vector(v) for v in cam.data.view_frame(scene=sc)]; L = Vector((0.4, -0.8, 0.6)).normalized()
    im = Image.new('RGB', (W, H)); cache = {}
    def colr(ob, idx):
        try:
            me = ob.data; mi = me.polygons[idx].material_index if hasattr(me, 'polygons') and idx < len(me.polygons) else 0
            m = ob.material_slots[mi].material if ob.material_slots else None
        except Exception: m = None
        if m is None: return (0.6, 0.6, 0.6)
        if m.name in cache: return cache[m.name]
        c = (0.7, 0.62, 0.55)
        if m.use_nodes:
            b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if b is not None:
                inp = b.inputs['Base Color']
                if not inp.links: c = tuple(inp.default_value[:3])
                elif 'hair' in m.name.lower(): c = (0.12, 0.10, 0.09) if 'CH02' not in m.name else (0.45, 0.44, 0.43)
                elif 'eye' in m.name.lower(): c = (0.9, 0.9, 0.9)
                elif any(k in m.name.lower() for k in ('face', 'hand', 'torso', 'legs', 'feet')): c = (0.62, 0.42, 0.33)
                elif 'shorts' in m.name.lower(): c = (0.45, 0.36, 0.22)
                elif 'shoe' in m.name.lower(): c = (0.5, 0.48, 0.45) if 'CH02' not in m.name and 'LIB' not in m.name else (0.25, 0.2, 0.17)
        else: c = tuple(m.diffuse_color[:3])
        cache[m.name] = c = tuple(min(1, x ** (1 / 2.2)) for x in c); return c
    for j in range(H):
        for i in range(W):
            p = tl + (tr - tl) * ((i + .5) / W) + (bl - tl) * ((j + .5) / H); dd = (M.to_3x3() @ p).normalized()
            ok, loc, nor, idx, ob, mat = sc.ray_cast(dg, o, dd)
            if not ok: continue
            sh = 0.35 + 0.65 * max(0.0, nor.dot(L)); c = colr(ob, idx)
            if os.environ.get('SW_MARK') and any(k in ob.name for k in os.environ['SW_MARK'].split(',')): c = (1.0, 0.1, 0.6)
            im.putpixel((i, j), tuple(int(255 * min(1, x * sh)) for x in c))
    im.save(path)


def main():
    a = argparse.ArgumentParser(); a.add_argument('--scene', required=True); a.add_argument('--out', required=True)
    a.add_argument('--sw', action='store_true'); a.add_argument('--samples', type=int, default=32)
    a.add_argument('--cycles', action='store_true', help='Cycles on the CPU (cloud check; the sheet itself is EEVEE)'); a.add_argument('--pct', type=int, default=100)
    a.add_argument('--only', default=''); args = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
    os.makedirs(args.out, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=args.scene); sc = bpy.context.scene
    kill = [o for o in bpy.data.objects if o.type in ('CAMERA', 'ARMATURE') or (o.parent and o.parent.type == 'ARMATURE')]
    for o in kill: bpy.data.objects.remove(o)                # the scene's own animated Joe and camera go
    coll = bpy.data.collections.new('SHEET'); sc.collection.children.link(coll)
    rig1, j1 = joe_copy(coll)
    rig2, j2 = joe_copy(coll)
    for n in ('TShirt', 'Shorts', 'Shoes'): j2[n].hide_render = j2[n].hide_viewport = True
    d = append(OUTFIT, colls=['OUTFIT_office'])
    for c in d.collections:
        sc.collection.children.link(c)
        for o in c.objects:
            if o.type == 'ARMATURE': continue
            o.parent = rig2; o.matrix_parent_inverse = Matrix()
            for m in o.modifiers:
                if m.type == 'ARMATURE': m.object = rig2
    for o in list(bpy.data.objects):
        if o.type == 'ARMATURE' and o not in (rig1, rig2) and o.name.startswith('Joe_Rig'): bpy.data.objects.remove(o)
    d = append(BOSS, colls=['CH02_boss'])
    for c in d.collections: sc.collection.children.link(c)
    rig3 = bpy.data.objects['Boss_Rig']
    rigs = [rig1, rig2, rig3]; faces = [j1['Face'], j1['Mouth'], j2['Face'], j2['Mouth'], bpy.data.objects['Boss_Face'], bpy.data.objects['Boss_Mouth'], bpy.data.objects['Boss_Mustache']]
    for r in rigs: r.animation_data_clear(); arm_down_pose(r)
    for f in faces:
        if f.data.shape_keys: f.data.shape_keys.animation_data_clear()
    sc.render.engine = 'BLENDER_EEVEE'
    try: sc.eevee.taa_render_samples = args.samples
    except Exception: pass
    if args.cycles:
        sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = args.samples; sc.cycles.use_denoising = False
        sc.render.use_compositing = False; sc.render.use_sequencer = False
    sc.render.film_transparent = False; sc.frame_set(0)
    shots = []
    for view, yaw in (('front', 0), ('three-quarter', 35), ('side', 90)):
        shots.append((view, yaw, camera(f'CAM_{view}', (-1.05, -2.42, 0.95), (-1.05, FLOOR_Y, 0.88), 30), 1500, 1000, 'neutral'))
    hx = SLOTS[2][1]
    for e in EXPR: shots.append((f'boss {e}', 12, camera(f'CAM_b_{e}', (hx - 0.10, FLOOR_Y - 0.78, 1.60), (hx, FLOOR_Y, 1.57), 70), 700, 800, e))
    shots.append(('joe outfit close', 20, camera('CAM_j_close', (SLOTS[1][1] - 0.15, FLOOR_Y - 1.25, 1.35), (SLOTS[1][1], FLOOR_Y, 1.25), 55), 700, 800, 'neutral'))
    files = []
    for name, yaw, cam, W, H, ex in shots:
        if args.only and args.only not in name: continue
        for r, (_, x) in zip(rigs, SLOTS): place(r, x, yaw)
        set_expr(faces[4:] if name.startswith('boss') else faces, ex) if name.startswith('boss') else set_expr(faces, 'neutral')
        if name.startswith('boss'): set_expr(faces[4:], ex)
        head_tilt(rig3, ex if name.startswith('boss') else 'neutral')
        sc.camera = cam; p = os.path.join(args.out, name.replace(' ', '_') + '.png'); files.append((name, p))
        if args.sw: dv = int(os.environ.get('SW_DIV', '5')); sw_render(p, W // dv, H // dv)
        else:
            sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, args.pct
            sc.render.filepath = p; bpy.ops.render.render(write_still=True)
        print('SHOT', name, p, flush=True)
    compose(files, os.path.join(args.out, 'design_sheet.png'))


def compose(files, out):
    from PIL import Image, ImageDraw, ImageFont
    try: f1 = ImageFont.truetype('/usr/share/fonts/truetype/inter/Inter-Bold.ttf', 34); f2 = ImageFont.truetype('/usr/share/fonts/truetype/inter/Inter-Regular.ttf', 24)
    except Exception: f1 = f2 = ImageFont.load_default()
    ims = {n: Image.open(p).convert('RGB') for n, p in files if os.path.exists(p)}
    if not ims: return
    big = [n for n in ims if n in ('front', 'three-quarter', 'side')]; small = [n for n in ims if n not in big]
    W = 1500; sw = W // 4
    rows = []
    for n in big: im = ims[n].resize((W, int(ims[n].height * W / ims[n].width))); rows.append((n, im))
    sm = [ims[n].resize((sw, int(ims[n].height * sw / ims[n].width))) for n in small]
    H = 90 + sum(im.height + 50 for _, im in rows) + (max((i.height for i in sm), default=0) + 60 if sm else 0)
    sheet = Image.new('RGB', (W, H), (242, 236, 226)); d = ImageDraw.Draw(sheet)
    d.text((20, 22), 'EP001 design sheet: the boss (CH02) and Joe\'s office outfit  ·  Warm Studio office light  ·  for owner approval', font=f1, fill=(30, 34, 38))
    y = 90
    for n, im in rows:
        d.text((20, y + 8), f'{n}:  ' + '   |   '.join(s for s, _ in SLOTS), font=f2, fill=(48, 53, 58)); y += 45; sheet.paste(im, (0, y)); y += im.height + 5
    if sm:
        for k, (n, im) in enumerate(zip(small, sm)):
            d.text((k * sw + 10, y + 10), n, font=f2, fill=(48, 53, 58)); sheet.paste(im, (k * sw, y + 45))
    sheet.save(out); print('SHEET', out)


if __name__ == '__main__':
    main()

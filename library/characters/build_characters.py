"""Build the office wardrobe for Joe (polo + trousers + shoes) and the boss character (CH02).

Run:  python3 library/characters/build_characters.py   (bpy 5.3, from the repo root)

Reads Joe's approved face candidate (s3b/cand/MC01_v3_FACE_CANDIDATE_s3b.blend) and never writes to it:
every object below is a copy (new mesh data, new materials, new images), saved into library/characters/.
Joe's own geometry, skeleton, weights, materials and textures are untouched; the outfit is an addition.

Outputs
  library/characters/MC01_outfit_office/MC01_outfit_office.blend   collection OUTFIT_office (OUT_* objects, armature
        modifiers point at Joe_Rig; the engine hides TShirt/Shorts/Shoes and appends this collection)
  library/characters/CH02_boss/CH02_boss.blend                      collection CH02_boss (Boss_Rig, same 22 Mixamo
        bone names as Joe, so every Joe action plays on him)
"""
import bpy, bmesh, math, os, sys, hashlib, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

ROOT = os.environ.get('REO_ROOT') or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = f'{ROOT}/s3b/cand/MC01_v3_FACE_CANDIDATE_s3b.blend'
OUT = os.environ.get('REO_OUT') or os.path.dirname(os.path.abspath(__file__))
NECK_TOP = 1.385          # T-shirt neckline sits below this (rest pose, world z)


# ---------------------------------------------------------------- helpers
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


def dup(o, name, coll):
    n = o.copy(); n.data = o.data.copy(); n.name = n.data.name = name
    coll.objects.link(n); return n


def mat_plain(name, color, rough=0.75, normal_img=None, normal_strength=0.6, bump_scale=0.0, sheen=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = color; b.inputs['Roughness'].default_value = rough
    if 'Sheen Weight' in b.inputs: b.inputs['Sheen Weight'].default_value = sheen
    if normal_img is not None:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = normal_img; t.interpolation = 'Linear'
        try: t.image.colorspace_settings.name = 'Non-Color'
        except Exception: pass
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = normal_strength
        nt.links.new(t.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    elif bump_scale:
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900.0; nz.inputs['Detail'].default_value = 2.0
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump_scale; bp.inputs['Distance'].default_value = 0.0005
        nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def mat_tinted(src, name, img_map, mul=None, hue_sat=None):
    """Copy of a source material with its images swapped for tinted copies (never edits the source images)."""
    m = src.copy(); m.name = name
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image and n.image.name in img_map: n.image = img_map[n.image.name]
    if mul or hue_sat:
        nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        link = b.inputs['Base Color'].links[0] if b.inputs['Base Color'].links else None
        if link:
            out = link.from_socket
            if hue_sat:
                hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Hue'].default_value, hs.inputs['Saturation'].default_value, hs.inputs['Value'].default_value = hue_sat
                nt.links.new(out, hs.inputs['Color']); out = hs.outputs['Color']
            if mul:
                mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
                mx.inputs[7].default_value = mul
                nt.links.new(out, mx.inputs[6]); out = mx.outputs[2]
            nt.links.new(out, b.inputs['Base Color'])
    return m


def image_copy(src, name, fn):
    """New packed image = fn(pixels of src as a float32 numpy array h x w x 4). Never edits src.
    Written to a PNG beside the outputs and loaded back, so the packed data is a real PNG (generated images do not pack)."""
    import numpy as np, tempfile
    w, h = src.size; px = np.empty(w * h * 4, np.float32); src.pixels.foreach_get(px)
    px = np.clip(fn(px.reshape(h, w, 4), w, h), 0, 1).astype(np.float32).ravel()
    tmp = bpy.data.images.new(name + '_tmp', w, h, alpha=True); tmp.pixels.foreach_set(px)
    path = os.path.join(tempfile.mkdtemp(), name + '.png'); tmp.filepath_raw = path; tmp.file_format = 'PNG'; tmp.save()
    bpy.data.images.remove(tmp)
    im = bpy.data.images.load(path); im.name = name; im.colorspace_settings.name = src.colorspace_settings.name
    im.alpha_mode = src.alpha_mode; im.pack(); im.filepath = im.filepath_raw = f'//{name}.png'
    assert im.packed_file is not None, name
    return im


def world_verts(o): M = o.matrix_world; return [M @ v.co for v in o.data.vertices]


def set_world(o, idx_pos):
    Mi = o.matrix_world.inverted()
    for i, p in idx_pos.items(): o.data.vertices[i].co = Mi @ p


def delete_verts(o, pred):
    """Delete vertices whose world position satisfies pred (rest pose)."""
    bm = bmesh.new(); bm.from_mesh(o.data); M = o.matrix_world
    bm.verts.ensure_lookup_table(); kill = [v for v in bm.verts if pred(M @ v.co)]
    bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(o.data); bm.free(); o.data.update()


def bvh_of(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); t = BVHTree.FromBMesh(bm); bm.free(); return t


def copy_weights_nearest(dst, src, idx_list):
    """Give dst vertices (by index) the vertex-group weights of the nearest src vertex (both world space)."""
    from mathutils.kdtree import KDTree
    sw = world_verts(src); kd = KDTree(len(sw))
    for i, p in enumerate(sw): kd.insert(p, i)
    kd.balance()
    names = {g.index: g.name for g in src.vertex_groups}
    for n in names.values():
        if n not in dst.vertex_groups: dst.vertex_groups.new(name=n)
    dw = world_verts(dst)
    for i in idx_list:
        _, j, _ = kd.find(dw[i])
        for g in src.data.vertices[j].groups:
            dst.vertex_groups[names[g.group]].add([i], g.weight, 'REPLACE')


def add_mesh(name, verts, faces, coll, rig, mat):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.parent = rig
    o.matrix_parent_inverse = rig.matrix_world.inverted()
    md = o.modifiers.new('Armature', 'ARMATURE'); md.object = rig
    me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    return o


def boundary_loops(o, zmin):
    """Ordered boundary loops (vertex indices) of o whose mean world z is above zmin."""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); M = o.matrix_world
    bedges = [e for e in bm.edges if e.is_boundary]; adj = {}
    for e in bedges:
        a, b = e.verts[0].index, e.verts[1].index; adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    seen, loops = set(), []
    for s in adj:
        if s in seen: continue
        loop, prev, cur = [s], None, s; seen.add(s)
        while True:
            nxt = [n for n in adj[cur] if n != prev and n not in seen]
            if not nxt: break
            prev, cur = cur, nxt[0]; loop.append(cur); seen.add(cur)
        if sum((M @ bm.verts[i].co).z for i in loop) / len(loop) > zmin: loops.append(loop)
    bm.free(); return loops


# ---------------------------------------------------------------- clothing builders
def build_collar(shirt, coll, rig, mat, skin, stand=0.011, flap=0.040, front_gap=0.012, name='Collar', point=-0.3):
    """Fold-down collar on the shirt neckline: a stand that clears the neck skin, a fold, and a flap lying on the shirt."""
    loop = max(boundary_loops(shirt, NECK_TOP - 0.06), key=lambda l: sum((shirt.matrix_world @ shirt.data.vertices[i].co).z for i in l) / len(l))
    P = [shirt.matrix_world @ shirt.data.vertices[i].co for i in loop]
    c = sum(P, Vector()) / len(P); c.z = 0
    P.sort(key=lambda p: math.atan2(p.y - c.y, p.x - c.x))
    sk = [bvh_of(o) for o in skin]; sb = bvh_of(shirt); up = Vector((0, 0, 1))
    def skin_r(z, o):                                   # radius of the outermost skin surface along direction o
        r = 0.0
        for t in sk:
            h = t.ray_cast(Vector((c.x, c.y, z)) + o * 0.30, -o, 0.30)
            if h[0] is not None: r = max(r, (Vector((h[0].x - c.x, h[0].y - c.y, 0))).length)
        return r
    def on_shirt(x, y, z0):
        h = sb.ray_cast(Vector((x, y, z0 + 0.15)), Vector((0, 0, -1)), 0.4)
        return h[0].z if h[0] is not None else z0
    rings = []
    for p in P:
        o = Vector((p.x - c.x, p.y - c.y, 0)); r0 = o.length; o.normalize()
        front = max(0.0, -o.y) ** 6; gap = front * front_gap
        zt = p.z + stand
        rb = max(r0 + 0.002, skin_r(p.z + 0.004, o) + 0.003); rt = max(rb, skin_r(zt, o) + 0.004)
        rf = rt + flap * (1 + point * front); rm = (rt + rf) / 2
        def at(r, z): return Vector((c.x, c.y, z)) + o * r
        rings.append([at(rb, p.z - 0.003), at(rt, zt), at(rt + 0.006, zt + 0.002),
                      at(rm, on_shirt(*at(rm, 0).xy, p.z) + 0.004 - gap * 0.5),
                      at(rf, on_shirt(*at(rf, 0).xy, p.z) + 0.003 - gap)])
    n, R = len(P), len(rings[0]); verts = [v for r in rings for v in r]; faces = []
    for i in range(n):
        j = (i + 1) % n
        for k in range(R - 1): faces.append((i * R + k, j * R + k, j * R + k + 1, i * R + k + 1))
    col = add_mesh(name, verts, faces, coll, rig, mat)
    sub = col.modifiers.new('Subsurf', 'SUBSURF'); sub.levels = sub.render_levels = 1
    sol = col.modifiers.new('Solidify', 'SOLIDIFY'); sol.thickness = 0.003; sol.offset = 0
    copy_weights_nearest(col, shirt, range(len(verts)))
    return col


def front_strip(shirt, coll, rig, mat, z0, z1, width, name, lift=0.002, buttons=0, button_mat=None, xoff=0.0):
    """Thin strip lying on the shirt front from z1 (top) down to z0 (placket, tie blade)."""
    t = bvh_of(shirt); verts, faces, rows = [], [], 12
    def surf(x, z):
        hit = t.ray_cast(Vector((x, -0.6, z)), Vector((0, 1, 0)))
        return hit[0] + Vector((0, -lift, 0)) if hit[0] else None
    for r in range(rows + 1):
        z = z1 + (z0 - z1) * r / rows; w = width(r / rows) if callable(width) else width
        for x in (xoff - w / 2, xoff + w / 2):
            p = surf(x, z); verts.append(p if p else Vector((x, -0.15, z)))
    for r in range(rows): faces.append((2 * r, 2 * r + 1, 2 * r + 3, 2 * r + 2))
    o = add_mesh(name, verts, faces, coll, rig, mat)
    sol = o.modifiers.new('Solidify', 'SOLIDIFY'); sol.thickness = 0.002; sol.offset = -1
    copy_weights_nearest(o, shirt, range(len(verts)))
    out = [o]
    for b in range(buttons):
        z = z1 - 0.02 - b * (z1 - z0 - 0.03) / max(1, buttons - 1)
        p = surf(xoff, z)
        if not p: continue
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.0045, radius2=0.0045, depth=0.002)
        bmesh.ops.rotate(bm, verts=bm.verts, cent=Vector(), matrix=Matrix.Rotation(math.pi / 2, 3, 'X'))
        bmesh.ops.translate(bm, verts=bm.verts, vec=p + Vector((0, -0.002, 0)))
        me = bpy.data.meshes.new(f'{name}_btn{b}'); bm.to_mesh(me); bm.free()
        bo = bpy.data.objects.new(me.name, me); coll.objects.link(bo); bo.parent = rig; bo.matrix_parent_inverse = rig.matrix_world.inverted()
        me.materials.append(button_mat); md = bo.modifiers.new('Armature', 'ARMATURE'); md.object = rig
        copy_weights_nearest(bo, shirt, range(len(me.vertices))); out.append(bo)
    return out


def leg_centres(pts):
    """Per side (sign of x) and per 1 cm z-bin, the centroid of the given points."""
    C = {}
    for p in pts:
        k = (1 if p.x > 0 else -1, round(p.z, 2)); s = C.setdefault(k, [Vector(), 0]); s[0] += p; s[1] += 1
    raw = {k: v[0] / v[1] for k, v in C.items()}; out = {}
    for (sd, z), c in raw.items():
        nb = [raw[(sd, round(z + dz / 100, 2))] for dz in range(-4, 5) if (sd, round(z + dz / 100, 2)) in raw]
        out[(sd, z)] = sum(nb, Vector()) / len(nb)
    return out


def build_trousers(legs, shorts, coll, rig, mat, name='Trousers', hem_z=0.125, cut_z=0.60, knee_z=0.46, R_knee=0.068, R_hem=0.060):
    """Trousers = shorts copy above the cuff + leg tubes made from the leg skin (same weights) pushed outward.
    Lower leg: straight fall (radius at least R). Top: meets the shorts copy just inside it, so there is no step."""
    hips = dup(shorts, f'{name}_hips', coll); hips.data.materials.clear(); hips.data.materials.append(mat)
    tube = dup(legs, f'{name}_legs', coll); tube.data.materials.clear(); tube.data.materials.append(mat)
    feet_idx = [i for i, m in enumerate(legs.data.materials) if m and 'feet' in m.name.lower()]
    bm = bmesh.new(); bm.from_mesh(tube.data); M = tube.matrix_world
    kill = set(v for v in bm.verts if not (hem_z <= (M @ v.co).z <= 0.675))
    for f in bm.faces:
        if f.material_index in feet_idx: kill.update(f.verts)
    bmesh.ops.delete(bm, geom=list(kill), context='VERTS'); bm.to_mesh(tube.data); bm.free(); tube.data.update()
    for p in tube.data.polygons: p.material_index = 0
    P = world_verts(tube); C = leg_centres(P); hb = bvh_of(hips); new = {}
    def shorts_r(sd, z):                                                # mean shorts radius around the leg at height z
        c = C.get((sd, round(z, 2))) or next(v for kk, v in C.items() if kk[0] == sd); rs = []
        for a in range(16):
            d = Vector((math.cos(a * math.pi / 8), math.sin(a * math.pi / 8), 0)); h = hb.ray_cast(Vector((c.x, c.y, z)) + d * 0.005, d, 0.25)
            if h[0] is not None: rs.append((Vector((h[0].x - c.x, h[0].y - c.y, 0))).length)
        return sum(rs) / len(rs) if rs else R_knee + 0.02
    R_top = {sd: shorts_r(sd, cut_z + 0.01) - 0.004 for sd in (-1, 1)}
    def prof(z, sd):                                                    # target radius: shorts at the top, taper to knee, straight to the hem
        if z >= knee_z: t = smooth(knee_z, cut_z, z); return R_knee + (R_top[sd] - R_knee) * t
        t = (knee_z - z) / (knee_z - hem_z); return R_knee + (R_hem - R_knee) * t
    for i, p in enumerate(P):
        k = (1 if p.x > 0 else -1, round(p.z, 2)); c = C.get(k, p)
        rv = Vector((p.x - c.x, p.y - c.y, 0)); r = rv.length or 1e-6; d = rv / r
        base = max(r + 0.010, prof(p.z, k[0]))                         # loose round trouser leg, no step anywhere
        if p.z > cut_z - 0.06:                                          # blend into the shorts copy
            hit = hb.ray_cast(Vector((c.x, c.y, p.z)) + d * 0.005, d, 0.25)
            if hit[0] is not None:
                rs = (Vector((hit[0].x - c.x, hit[0].y - c.y, 0))).length - 0.003
                w = min(1.0, max(0.0, (p.z - (cut_z - 0.06)) / 0.06)); w = w * w * (3 - 2 * w)
                base = base * (1 - w) + max(rs, r + 0.006) * w
        new[i] = Vector((c.x, c.y, max(p.z, hem_z) if p.z < hem_z + 0.012 else p.z)) + d * base
    set_world(tube, new)
    delete_verts(hips, lambda q: q.z < cut_z)
    for o in (tube, hips):
        sol = o.modifiers.new('Solidify', 'SOLIDIFY'); sol.thickness = 0.003; sol.offset = 1
        for p in o.data.polygons: p.use_smooth = True
    return [hips, tube]


def _chain(rig, side):
    M = rig.matrix_world; B = rig.data.bones
    return [M @ B[f'mixamorig:{side}{n}'].head_local for n in ('Arm', 'ForeArm', 'Hand')]


def _proj(p, ch):
    """Arc-length parameter of p along the bone chain, and the closest axis point."""
    best, acc = None, 0.0
    for a, b in zip(ch, ch[1:]):
        ab = b - a; L = ab.length; t = max(0.0, min(1.0, (p - a).dot(ab) / (L * L))); q = a + ab * t
        d = (p - q).length
        if best is None or d < best[0]: best = (d, acc + t * L, q)
        acc += L
    return best[1], best[2]


def build_long_sleeves(arms, shirt, coll, rig, mat, name='Sleeves', cuff_back=0.015, overlap=0.03, start_at_shoulder=None):
    """Long sleeves from the arm skin (same weights): skin between the short sleeve's end and the wrist, pushed out
    perpendicular to the arm bones."""
    sl = dup(arms, name, coll); sl.data.materials.clear(); sl.data.materials.append(mat)
    rig = arms.modifiers['Armature'].object; ch = {s: _chain(rig, s) for s in ('Left', 'Right')}
    side = lambda p: 'Left' if p.x > 0 else 'Right'
    end = {}; W = world_verts(shirt)
    sleeve_v = {v for p in shirt.data.polygons if p.material_index == 1 for v in p.vertices}   # T-shirt_Sleeves slot
    for i in sleeve_v:
        p = W[i]; t, _ = _proj(p, ch[side(p)]); end[side(p)] = max(end.get(side(p), 0.0), t)
    if start_at_shoulder: end = {s_: start_at_shoulder for s_ in ch}
    wrist = {s: (ch[s][1] - ch[s][0]).length + (ch[s][2] - ch[s][1]).length - cuff_back for s in ch}
    bm = bmesh.new(); bm.from_mesh(sl.data); M = sl.matrix_world; kill = []
    for v in bm.verts:
        p = M @ v.co; s_ = side(p); t, q = _proj(p, ch[s_])
        if not (end.get(s_, 0.1) - overlap <= t <= wrist[s_]) or (p - q).length > 0.09: kill.append(v)
    bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(sl.data); bm.free(); sl.data.update()
    for p in sl.data.polygons: p.material_index = 0
    new = {}
    for i, p in enumerate(world_verts(sl)):
        s_ = side(p); t, q = _proj(p, ch[s_]); rv = p - q; r = rv.length or 1e-6
        loose = 0.006 + 0.004 * max(0.0, min(1.0, (t - end.get(s_, 0.1)) / 0.12))
        new[i] = q + rv / r * (r + loose)
    set_world(sl, new)
    sol = sl.modifiers.new('Solidify', 'SOLIDIFY'); sol.thickness = 0.003; sol.offset = 1
    return sl


def build_tie_knot(shirt, coll, rig, mat, w_top=0.034, w_bot=0.020, h=0.032):
    """Four-in-hand knot: a tapered block at the collar front, its top tucked under the collar."""
    loop = max(boundary_loops(shirt, NECK_TOP - 0.06), key=lambda l: sum((shirt.matrix_world @ shirt.data.vertices[i].co).z for i in l) / len(l))
    P = [shirt.matrix_world @ shirt.data.vertices[i].co for i in loop]; f = min(P, key=lambda q: q.y)
    t = bvh_of(shirt); zt = f.z + 0.006; zb = zt - h
    def surf(x, z):
        hh = t.ray_cast(Vector((x, -0.6, z)), Vector((0, 1, 0))); return hh[0].y if hh[0] else f.y
    vs = []
    for z, w, dep in ((zt, w_top, 0.016), (zb, w_bot, 0.012)):
        y0 = surf(0.0, z) - 0.002
        vs += [Vector((-w / 2, y0, z)), Vector((w / 2, y0, z)), Vector((w / 2 * 0.8, y0 - dep, z)), Vector((-w / 2 * 0.8, y0 - dep, z))]
    faces = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    o = add_mesh('Boss_TieKnot', vs, faces, coll, rig, mat)
    bv = o.modifiers.new('Bevel', 'BEVEL'); bv.width = 0.004; bv.segments = 3
    copy_weights_nearest(o, shirt, range(len(vs))); return o


def build_mustache(face, coll, rig, mat, half_w=0.029, z0=1.522, z1=1.539, off=0.0035):
    """Short grey moustache on the upper lip (stays clear of the mouth corners, so smiles do not pass through it)."""
    t = bvh_of(face); cols, rows = 15, 6; verts = []
    for r in range(rows):
        for c in range(cols):
            x = -half_w + 2 * half_w * c / (cols - 1); a = abs(x) / half_w
            zb = z0 - 0.004 * a * a; ztp = z1 - 0.007 * a * a; z = zb + (ztp - zb) * r / (rows - 1)
            hh = t.ray_cast(Vector((x, -0.6, z)), Vector((0, 1, 0)))
            y = (hh[0].y if hh[0] else -0.14) - off * (1 - 0.5 * a)
            verts.append(Vector((x, y, z)))
    faces = [(r * cols + c, r * cols + c + 1, (r + 1) * cols + c + 1, (r + 1) * cols + c) for r in range(rows - 1) for c in range(cols - 1)]
    o = add_mesh('Boss_Mustache', verts, faces, coll, rig, mat)
    sol = o.modifiers.new('Solidify', 'SOLIDIFY'); sol.thickness = 0.003; sol.offset = 1
    sub = o.modifiers.new('Subsurf', 'SUBSURF'); sub.levels = sub.render_levels = 1
    copy_weights_nearest(o, face, range(len(verts))); return o


# ---------------------------------------------------------------- boss reshaping fields (rest pose, world space)
def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


def boss_field(p):
    """Displacement for the boss: heavier jaw and neck, a belly, slightly wider waist. Same field on every mesh, so
    seams and clothing gaps stay consistent."""
    d = Vector()
    # jaw / jowls: widen the lower face and neck (z 1.36-1.54), strongest at the jaw line
    jw = smooth(1.36, 1.43, p.z) * (1 - smooth(1.50, 1.56, p.z))
    d.x += p.x * 0.10 * jw
    d.y += max(0.0, p.y + 0.02) * 0.06 * jw                     # a little fuller under the jaw at the back
    d.z += -0.004 * jw * smooth(-0.05, -0.12, p.y)              # chin slightly lower
    # a different face on the same topology: bigger nose, fuller cheeks, double chin, heavier brow (eyes untouched)
    nc = Vector((0.0, -0.140, 1.548)); dn = (p - nc).length
    if dn < 0.032 and p.y < -0.118: d += (p - nc) * 0.28 * (1 - smooth(0.012, 0.032, dn))
    ch_w = smooth(1.465, 1.49, p.z) * (1 - smooth(1.545, 1.565, p.z)) * smooth(0.035, 0.06, abs(p.x)) * smooth(-0.04, -0.07, p.y)
    d.x += math.copysign(0.007, p.x) * ch_w; d.y += -0.004 * ch_w
    dc = smooth(1.40, 1.425, p.z) * (1 - smooth(1.455, 1.475, p.z)) * smooth(-0.02, -0.06, p.y) * (1 - smooth(0.03, 0.07, abs(p.x)))
    d.y += -0.011 * dc; d.z += -0.004 * dc
    bw = smooth(1.598, 1.606, p.z) * (1 - smooth(1.625, 1.64, p.z)) * smooth(-0.105, -0.125, p.y)
    d.y += -0.003 * bw; d.z += -0.0015 * bw
    # belly: forward bulge centred at z 1.0, plus some width
    bz = math.exp(-((p.z - 1.0) / 0.13) ** 2)
    bx = math.exp(-(p.x / 0.17) ** 2)
    front = smooth(0.02, -0.08, p.y)
    if abs(p.x) < 0.26 and 0.78 < p.z < 1.28:
        d.y += -0.042 * bz * bx * front
        d.x += p.x * 0.08 * bz
    return d


def apply_field(o, field):
    M, Mi = o.matrix_world, o.matrix_world.inverted(); R = Mi.to_3x3()
    deltas = [R @ field(M @ v.co) for v in o.data.vertices]
    if o.data.shape_keys:
        for kb in o.data.shape_keys.key_blocks:
            for i, dlt in enumerate(deltas): kb.data[i].co += dlt
    for i, dlt in enumerate(deltas): o.data.vertices[i].co += dlt
    o.data.update()


# ---------------------------------------------------------------- glasses
def build_glasses(coll, rig, mat, face):
    """Rectangular frames: two rims, bridge, temples back over the ears. Rigid on the Head bone."""
    fb = bvh_of(face); objs = []
    def tube(points, r, nm, closed=False):
        cu = bpy.data.curves.new(nm, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 2
        sp = cu.splines.new('POLY'); sp.points.add(len(points) - 1)
        for k, q in enumerate(points): sp.points[k].co = (q.x, q.y, q.z, 1)
        sp.use_cyclic_u = closed
        ob = bpy.data.objects.new(nm, cu); coll.objects.link(ob); objs.append(ob); return ob
    cz, cy, w, h = 1.582, -0.139, 0.050, 0.033
    for s in (-1, 1):
        cx = s * 0.034; pts = []
        for k in range(24):
            a = 2 * math.pi * k / 24; x = math.cos(a); z = math.sin(a)
            ex = abs(x) ** 0.55 * (1 if x >= 0 else -1); ez = abs(z) ** 0.7 * (1 if z >= 0 else -1)
            pts.append(Vector((cx + ex * w / 2, cy + 0.004 * (ex * s) ** 2, cz + ez * h / 2 - (0.003 if z < 0 else 0))))
        tube(pts, 0.0018, f'GL_rim{s}', closed=True)
        # temple: from the rim's outer edge back to above the ear, hugging the head just outside the skin
        tp = []
        for k in range(8):
            y = cy + 0.004 + (0.135 * k / 7); x0 = s * (cx * 0 + 0.062)
            hit = fb.ray_cast(Vector((s * 0.25, y, cz + 0.004)), Vector((-s, 0, 0)), 0.3)
            x = (hit[0].x + s * 0.006) if hit[0] is not None else s * 0.075
            tp.append(Vector((x if abs(x) > abs(cx) + w / 2 else s * (abs(cx) + w / 2), y, cz + 0.006 - (0.012 if k == 7 else 0))))
        tube(tp, 0.0016, f'GL_temple{s}')
    tube([Vector((-0.009, cy - 0.002, cz + 0.008)), Vector((0, cy - 0.004, cz + 0.010)), Vector((0.009, cy - 0.002, cz + 0.008))], 0.0016, 'GL_bridge')
    bpy.context.view_layer.update()
    meshes = []
    for ob in objs:
        dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); me.transform(ob.matrix_world)
        meshes.append(me); bpy.data.objects.remove(ob)
    bm = bmesh.new()
    for me in meshes: bm.from_mesh(me)
    me = bpy.data.meshes.new('Boss_Glasses'); bm.to_mesh(me); bm.free()
    g = bpy.data.objects.new('Boss_Glasses', me); coll.objects.link(g); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    g.parent = rig; g.matrix_parent_inverse = rig.matrix_world.inverted()
    vg = g.vertex_groups.new(name='mixamorig:Head'); vg.add(list(range(len(me.vertices))), 1.0, 'REPLACE')
    md = g.modifiers.new('Armature', 'ARMATURE'); md.object = rig
    return g


# ---------------------------------------------------------------- texture edits for the boss
def px_tint(mul):
    def fn(px, w, h):
        px[..., 0] *= mul[0]; px[..., 1] *= mul[1]; px[..., 2] *= mul[2]; return px
    return fn


def _sm(a, b, x):
    import numpy as np
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def face_boss(px, w, h):
    """Face albedo: the painted scalp hair turns salt-and-pepper grey (dark pixels outside the face oval, blended by
    darkness so there is no edge). Blender rows run bottom-up: v = row / h."""
    import numpy as np
    rng = np.random.default_rng(7)
    v = (np.arange(h) / (h - 1))[:, None] * np.ones((1, w)); u = np.ones((h, 1)) * (np.arange(w) / (w - 1))[None, :]
    rgb = px[..., :3]; lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    oval = ((u - 0.5) / 0.25) ** 2 + ((v - 0.47) / 0.34) ** 2                     # face centre (eyes, nostrils, lips stay)
    a = _sm(0.16, 0.06, lum) * _sm(1.0, 1.25, oval)
    n = rng.random((h, w)); gl = (0.16 + 0.30 * n * n + lum * 1.5)
    grey = np.stack([gl * 1.02, gl, gl * 0.97], -1)
    brow = (v > 0.70) & (v < 0.80) & (np.abs(u - 0.5) > 0.03) & (np.abs(u - 0.5) < 0.21) & (lum < 0.22)
    a = np.maximum(a, np.where(brow, 0.75 * _sm(0.22, 0.10, lum), 0))
    px[..., :3] = rgb * (1 - a[..., None]) + grey * a[..., None]; return px


def hair_grey(px, w, h):
    import numpy as np
    rng = np.random.default_rng(3)
    lum = px[..., :3] @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    gl = np.where(rng.random(lum.shape) < 0.65, np.minimum(1.0, lum * 2.6 + 0.08 * rng.random(lum.shape)), lum * 1.4)
    px[..., 0], px[..., 1], px[..., 2] = gl * 1.02, gl, gl * 0.96; return px


def eyes_brown(px, w, h):
    import numpy as np
    r, g, b = px[..., 0], px[..., 1], px[..., 2]; lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    m = (b > r * 1.08) & (b > 0.05)
    px[..., 0] = np.where(m, lum * 1.25, r); px[..., 1] = np.where(m, lum * 0.82, g); px[..., 2] = np.where(m, lum * 0.50, b); return px


# ---------------------------------------------------------------- main
def main():
    bpy.ops.wm.open_mainfile(filepath=SRC)
    src = {o.name: o for o in bpy.data.objects}; rig = src['Joe_Rig']
    for o in src.values():
        if o.type == 'ARMATURE': o.data.pose_position = 'REST'
    bpy.context.view_layer.update()
    for im in bpy.data.images: im.reload()

    # ---------- Joe's office outfit
    oc = bpy.data.collections.new('OUTFIT_office'); bpy.context.scene.collection.children.link(oc)
    navy = mat_plain('LIB_polo_navy', srgb('#2B3A52'), 0.85, bump_scale=0.25, sheen=0.3)
    navy_sl = navy
    grey = mat_plain('LIB_trousers_grey', srgb('#575C64'), 0.78, bump_scale=0.15, sheen=0.2)
    btn = mat_plain('LIB_button', srgb('#E8E2D6'), 0.4)
    polo = dup(src['TShirt'], 'OUT_Polo', oc); polo.data.materials.clear(); polo.data.materials.append(navy); polo.data.materials.append(navy_sl)
    outfit = [polo, build_collar(polo, oc, rig, navy, [src['Face'], src['Arms']], name='OUT_PoloCollar')]
    outfit += front_strip(polo, oc, rig, navy, NECK_TOP - 0.13, NECK_TOP - 0.012, 0.028, 'OUT_PoloPlacket', buttons=2, button_mat=btn)
    outfit += build_trousers(src['Legs'], src['Shorts'], oc, rig, grey, name='OUT_Trousers')
    shoe_img = {'Shoes_BC.png': image_copy(bpy.data.images['Shoes_BC.png'], 'LIB_shoes_brown_BC', px_tint((0.55, 0.36, 0.22)))}
    shoes = dup(src['Shoes'], 'OUT_Shoes', oc); shoes.data.materials[0] = mat_tinted(src['Shoes'].data.materials[0], 'LIB_shoes_brown', shoe_img)
    outfit.append(shoes)

    # ---------- the boss (CH02): full copy of the base body on his own rig
    bc = bpy.data.collections.new('CH02_boss'); bpy.context.scene.collection.children.link(bc)
    brig = rig.copy(); brig.data = rig.data.copy(); brig.name = 'Boss_Rig'; brig.data.name = 'Boss_Rig'; bc.objects.link(brig)
    brig.animation_data_clear()
    skin_mul = (1.06, 0.97, 0.92)
    imgs = {
        'Face Albedo.png': image_copy(bpy.data.images['Face Albedo.png'], 'CH02_face_BC', lambda p, w, h: px_tint(skin_mul)(face_boss(p, w, h), w, h)),
        'Hair Albedo.png': image_copy(bpy.data.images['Hair Albedo.png'], 'CH02_hair_BC', hair_grey),
        'Eyes Albedo.png': image_copy(bpy.data.images['Eyes Albedo.png'], 'CH02_eyes_BC', eyes_brown),
        'Torso_BC.png': image_copy(bpy.data.images['Torso_BC.png'], 'CH02_torso_BC', px_tint(skin_mul)),
        'Hands_BC.png': image_copy(bpy.data.images['Hands_BC.png'], 'CH02_hands_BC', px_tint(skin_mul)),
        'Legs_BC.png': image_copy(bpy.data.images['Legs_BC.png'], 'CH02_legs_BC', px_tint(skin_mul)),
        'Foot_BC.png': image_copy(bpy.data.images['Foot_BC.png'], 'CH02_foot_BC', px_tint(skin_mul)),
        'Shoes_BC.png': image_copy(bpy.data.images['Shoes_BC.png'], 'CH02_shoes_BC', px_tint((0.16, 0.15, 0.15))),
    }
    body = {}
    for n in ('Arms', 'Eyes', 'Face', 'Hair', 'Legs', 'Mouth'):
        o = dup(src[n], f'Boss_{n}', bc); o.parent = brig; o.modifiers['Armature'].object = brig
        for k, m in enumerate(o.data.materials):
            o.data.materials[k] = mat_tinted(m, f'CH02_{m.name}', imgs)
        body[n] = o
    shirt_c = mat_plain('LIB_shirt_blue', srgb('#9DB6D3'), 0.65, bump_scale=0.08)
    shirt_s = shirt_c
    tie = mat_plain('LIB_tie_red', srgb('#9E2A22'), 0.45, sheen=0.2)
    char = mat_plain('LIB_trousers_charcoal', srgb('#33363B'), 0.7, bump_scale=0.12, sheen=0.2)
    gl = mat_plain('LIB_glasses', srgb('#2A1D17'), 0.35)
    belt = mat_plain('LIB_belt', srgb('#1C1A19'), 0.4)
    mous = mat_plain('LIB_mustache_grey', srgb('#8C8883'), 0.9, bump_scale=0.6)
    shirt = dup(src['TShirt'], 'Boss_Shirt', bc); shirt.parent = brig; shirt.modifiers['Armature'].object = brig
    shirt.data.materials.clear(); shirt.data.materials.append(shirt_c); shirt.data.materials.append(shirt_s)
    sleeve_param = None
    shorts = dup(src['Shorts'], 'Boss_tmp_shorts', bc); legs_src = src['Legs']
    shoes_b = dup(src['Shoes'], 'Boss_Shoes', bc); shoes_b.parent = brig; shoes_b.modifiers['Armature'].object = brig
    shoes_b.data.materials[0] = mat_tinted(src['Shoes'].data.materials[0], 'CH02_shoes', imgs)
    # reshape skin + clothes with one field (before building the derived clothing)
    for o in list(body.values()) + [shirt, shorts, shoes_b]: apply_field(o, boss_field)
    bpy.context.view_layer.update()
    parts = [shirt, build_collar(shirt, bc, brig, shirt_c, [body['Face'], body['Arms']], stand=0.017, flap=0.028, front_gap=0.004, name='Boss_Collar', point=0.7)]
    parts += front_strip(shirt, bc, brig, tie, NECK_TOP - 0.40, NECK_TOP - 0.035, lambda t: 0.024 + 0.045 * t ** 1.4 if t > 0.08 else 0.03, 'Boss_Tie', lift=0.004)
    parts.append(build_long_sleeves(body['Arms'], shirt, bc, brig, shirt_s, name='Boss_Sleeves', start_at_shoulder=0.035, overlap=0.0))
    bm = bmesh.new(); bm.from_mesh(shirt.data)                          # dress shirt: the tee's short sleeves go, long sleeves replace them
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == 1], context='FACES'); bm.to_mesh(shirt.data); bm.free()
    parts.append(build_tie_knot(shirt, bc, brig, tie))
    parts.append(build_mustache(body['Face'], bc, brig, mous))
    tr = build_trousers(body['Legs'], shorts, bc, brig, char, name='Boss_Trousers')
    for o in tr: o.parent = brig; o.modifiers['Armature'].object = brig
    bpy.data.objects.remove(shorts)
    parts += tr + [shoes_b, build_glasses(bc, brig, gl, body['Face'])]
    for o in list(body.values()) + parts:
        if o.parent != brig:
            o.parent = brig; o.matrix_parent_inverse = brig.matrix_world.inverted()
        md = o.modifiers.get('Armature')
        if md: md.object = brig

    # ---------- save: outfit file (Joe_Rig + outfit only), boss file (boss only)
    for o in list(bpy.data.objects):
        if o.name in src and o.name != 'Joe_Rig': bpy.data.objects.remove(o)
    rig.data.pose_position = brig.data.pose_position = 'POSE'
    for im in bpy.data.images:
        if not im.packed_file and im.users: im.pack()
    keep_boss = set(o.name for o in bc.objects)
    os.makedirs(f'{OUT}/MC01_outfit_office', exist_ok=True); os.makedirs(f'{OUT}/CH02_boss', exist_ok=True)
    for o in list(bc.objects): bc.objects.unlink(o)
    bpy.data.collections.remove(bc)
    boss_objs = [bpy.data.objects[n] for n in keep_boss]
    bpy.data.orphans_purge(do_recursive=True) if False else None
    outfit_path = f'{OUT}/MC01_outfit_office/MC01_outfit_office.blend'
    bpy.ops.wm.save_as_mainfile(filepath=outfit_path, compress=True, copy=True)
    # boss file: drop Joe_Rig + outfit, link boss objects
    bc = bpy.data.collections.new('CH02_boss'); bpy.context.scene.collection.children.link(bc)
    for o in boss_objs: bc.objects.link(o)
    for o in list(oc.objects): bpy.data.objects.remove(o)
    bpy.data.collections.remove(oc); bpy.data.objects.remove(rig)
    bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/CH02_boss/CH02_boss.blend', compress=True, copy=True)
    print('BUILD OK', outfit_path)


if __name__ == '__main__':
    main()

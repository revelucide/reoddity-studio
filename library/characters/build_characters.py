"""Build the office wardrobe for Joe (white dress shirt + black trousers + belt + shoes) and the boss character (CH02).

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


def mat_plain(name, color, rough=0.75, normal_img=None, normal_strength=0.6, bump_scale=0.0, sheen=0.0, wrinkle=0.0):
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
        if wrinkle:                                                      # O16: soft cloth creases over the weave, in rest-pose object space so they stay on the cloth
            tc = nt.nodes.new('ShaderNodeAttribute'); tc.attribute_type = 'GEOMETRY'; tc.attribute_name = 'rest_position'   # objects need add_rest_position_attribute
            mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 1.0, 3.2)
            wz = nt.nodes.new('ShaderNodeTexNoise'); wz.inputs['Scale'].default_value = 8.0; wz.inputs['Detail'].default_value = 4.0; wz.inputs['Distortion'].default_value = 0.6
            wb = nt.nodes.new('ShaderNodeBump'); wb.inputs['Strength'].default_value = wrinkle; wb.inputs['Distance'].default_value = 0.008
            nt.links.new(tc.outputs['Vector'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], wz.inputs['Vector'])
            nt.links.new(wz.outputs['Fac'], wb.inputs['Height']); nt.links.new(bp.outputs['Normal'], wb.inputs['Normal']); nt.links.new(wb.outputs['Normal'], b.inputs['Normal'])
            cr = nt.nodes.new('ShaderNodeMapRange'); cr.inputs['From Min'].default_value = 0.40; cr.inputs['From Max'].default_value = 0.60
            cr.inputs['To Min'].default_value = 0.74; cr.inputs['To Max'].default_value = 1.0                 # folds read darker in the cloth colour too
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
            mx.inputs['A'].default_value = color; nt.links.new(wz.outputs['Fac'], cr.inputs['Value'])
            nt.links.new(cr.outputs['Result'], mx.inputs['B']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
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


def drop_custom_normals(me):
    """A reshaped copy must not keep the source mesh's custom split normals: they no longer match the surface and render as
    dark bands and tears (trousers at the knee, v4 sheet). Normals then come from the geometry (smooth, sharp edges kept)."""
    if 'custom_normal' in me.attributes: me.attributes.remove(me.attributes['custom_normal'])
    for p in me.polygons: p.use_smooth = True


def set_world(o, idx_pos):
    Mi = o.matrix_world.inverted()
    for i, p in idx_pos.items(): o.data.vertices[i].co = Mi @ p
    if idx_pos: drop_custom_normals(o.data)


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


def interp_weights(src, tree, p):
    """Vertex-group weights of src at world point p: inverse-distance blend over the corners of the nearest face (a
    single nearest vertex snaps neighbouring points to different bones, which tore the belt on a walk, v5 review)."""
    loc, _, fi, _ = tree.find_nearest(p)
    if fi is None: return {}
    poly = src.data.polygons[fi]; M = src.matrix_world; names = {g.index: g.name for g in src.vertex_groups}; acc = {}; tot = 0.0
    for vi in poly.vertices:
        w = 1.0 / ((M @ src.data.vertices[vi].co - loc).length + 1e-4); tot += w
        for g in src.data.vertices[vi].groups: acc[names[g.group]] = acc.get(names[g.group], 0.0) + w * g.weight
    return {k: v / tot for k, v in acc.items()}


def set_weights(o, i, wd):
    for vg in o.vertex_groups: vg.remove([i])
    s = sum(wd.values()) or 1.0
    for n, w in wd.items():
        if w / s < 1e-3: continue
        (o.vertex_groups.get(n) or o.vertex_groups.new(name=n)).add([i], w / s, 'REPLACE')


def ring_smooth(rings, half=4):
    """Circular smoothing of per-angle weight dicts (triangular window), so neighbouring belt segments move together."""
    N = len(rings); out = []
    for k in range(N):
        acc = {}; tot = 0.0
        for d in range(-half, half + 1):
            w = half + 1 - abs(d); tot += w
            for n, v in rings[(k + d) % N].items(): acc[n] = acc.get(n, 0.0) + w * v
        out.append({n: v / tot for n, v in acc.items()})
    return out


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


def front_strip(shirt, coll, rig, mat, z0, z1, width, name, lift=0.002, buttons=0, button_mat=None, xoff=0.0, thick=None):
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
    sol = o.modifiers.new('Solidify', 'SOLIDIFY'); sol.thickness = thick or min(0.002, lift); sol.offset = -1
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


def leg_axis(rig, sd):
    """Rest-pose leg axis (hip -> knee -> ankle) for side sd (+1 = Mixamo Left = +x), as (z, x, y) samples, top down."""
    side = 'Left' if sd > 0 else 'Right'; M = rig.matrix_world; bones = rig.data.bones
    return [M @ bones[f'mixamorig:{side}{b}'].head_local for b in ('UpLeg', 'Leg', 'Foot')]


def axis_at(ax, z):
    """Point on the leg axis polyline at height z (clamped to its ends)."""
    for a, b in zip(ax, ax[1:]):
        if b.z <= z <= a.z:
            t = (a.z - z) / max(1e-6, a.z - b.z); return a.lerp(b, t)
    return ax[0] if z > ax[0].z else ax[-1]


def smax(a, b, k=0.012):
    return (a + b + math.sqrt((a - b) ** 2 + k * k)) / 2


def build_trousers(legs, shorts, coll, rig, mat, torso=None, name='Trousers', hem_z=0.102, knee_z=0.46, top_z=0.75,
                   ease=0.010, taper=0.25):
    """Trousers as one mesh: the shorts copy (seat and waist) with its lower edge extruded down to the hem (weights from
    the leg skin). Everything sits 4 mm outside one drape surface D(side, angle, height): from the shorts' radius at top_z it
    falls, drawing in by at most `taper` per metre and keeping `ease` off the skin; below the knee it hangs plumb from the
    calf around a vertical axis (5 cm/m, 8 mm ease). The leg skin copy only supplies the skin radii and weights."""
    hips = dup(shorts, f'{name}_hips', coll); hips.data.materials.clear(); hips.data.materials.append(mat)
    tube = dup(legs, f'{name}_legs', coll); tube.data.materials.clear(); tube.data.materials.append(mat)
    feet_idx = [i for i, m in enumerate(legs.data.materials) if m and 'feet' in m.name.lower()]
    bm = bmesh.new(); bm.from_mesh(tube.data); M = tube.matrix_world
    kill = set(v for v in bm.verts if not (hem_z + 0.003 <= (M @ v.co).z <= 0.675))
    for f in bm.faces:
        if f.material_index in feet_idx: kill.update(f.verts)
    bmesh.ops.delete(bm, geom=list(kill), context='VERTS'); bm.to_mesh(tube.data); bm.free(); tube.data.update()
    for p in tube.data.polygons: p.material_index = 0
    # drape axis per leg: the thigh bone down to just above the knee, then a vertical line through the lower leg's mean
    # skin centre, so the trouser leg hangs plumb from the calf (following the slanted shin bone made it flare)
    AX = {}
    for sd in (-1, 1):
        hip, knee, _ = leg_axis(rig, sd)
        low = [q for q in world_verts(tube) if (q.x > 0) == (sd > 0) and q.z < knee_z]
        cx = sum(q.x for q in low) / len(low); cy = sum(q.y for q in low) / len(low)
        kt = hip.lerp(knee, (hip.z - (knee_z + 0.08)) / (hip.z - knee.z))
        AX[sd] = [hip, kt, Vector((cx, cy, knee_z - 0.04)), Vector((cx, cy, -1.0))]
    def polar(p):
        sd = 1 if p.x > 0 else -1; c = axis_at(AX[sd], p.z); rv = Vector((p.x - c.x, p.y - c.y, 0)); r = rv.length or 1e-6
        return sd, c, r, rv / r
    # 1) the shorts' hem is a fold of several loose layers: cut the copy above all of it (one clean edge per leg), and drop
    #    any loose piece left entirely below the seat
    bm = bmesh.new(); bm.from_mesh(hips.data); Mh = hips.matrix_world; CUT = 0.67
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if min((Mh @ v.co).z for v in f.verts) < CUT], context='FACES')
    seen = set()
    for f0 in list(bm.faces):
        if f0 in seen: continue
        st = [f0]; isl = []
        while st:
            f = st.pop()
            if f in seen: continue
            seen.add(f); isl.append(f); st += [g for e in f.edges for g in e.link_faces if g not in seen]
        if max((Mh @ v.co).z for f in isl for v in f.verts) < 0.75: bmesh.ops.delete(bm, geom=isl, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    low = [e for e in bm.edges if min((Mh @ v.co).z for v in e.verts) < top_z + 0.05]   # denser below the seat, so its flat
    bmesh.ops.subdivide_edges(bm, edges=low, cuts=2, use_grid_fill=True)                   # faces follow the drape closely
    bm.to_mesh(hips.data); bm.free(); hips.data.update()
    # 2) skin radius grid (side, 1 cm height bin, 10 deg angle bin) from the leg skin; above the skin's top the last row repeats
    NA, z_lo = 36, hem_z; NZ = int(round((top_z - z_lo) / 0.01)) + 1
    zi = lambda z: min(NZ - 1, max(0, int(round((z - z_lo) / 0.01))))
    ai = lambda d: int(((math.atan2(d.y, d.x) + math.pi) / (2 * math.pi)) * NA) % NA
    P = world_verts(tube); skin = {sd: [[0.0] * NA for _ in range(NZ)] for sd in (-1, 1)}
    for p in P:
        sd, c, r, d = polar(p); row = skin[sd][zi(p.z)]; k = ai(d); row[k] = max(row[k], r)
    for sd in skin:
        rows = skin[sd]
        for zk in range(NZ):
            row = rows[zk]
            if not any(row): rows[zk] = list(rows[zk - 1]) if zk else row; continue
            for _ in range(NA):
                if all(row): break
                for k in range(NA):
                    if not row[k]: row[k] = max(row[k - 1], row[(k + 1) % NA])
    # 3) drape from the shorts' radius at top_z downward
    def ray_r(tree, sd, z, k):
        c = axis_at(AX[sd], z); t_ = (k + 0.5) / NA * 2 * math.pi - math.pi; d = Vector((math.cos(t_), math.sin(t_), 0))
        h = tree.ray_cast(Vector((c.x, c.y, z)) + d * 0.005, d, 0.3)
        return (Vector((h[0].x - c.x, h[0].y - c.y, 0))).length if h[0] is not None else None
    hb = bvh_of(hips); D = {sd: [[0.0] * NA for _ in range(NZ)] for sd in (-1, 1)}
    for sd in (-1, 1):                                                  # one falling drape, continuous by construction:
        for zk in range(NZ - 1, -1, -1):                                # above the knee it may draw in by `taper`/m with
            z = z_lo + zk * 0.01; u = smooth(knee_z - 0.03, knee_z + 0.03, z)   # `ease`; below it (vertical axis) it hangs
            tp = 0.05 + (taper - 0.05) * u; ez = 0.008 + (ease - 0.008) * u    # straight down, 5 cm/m, 8 mm off the skin
            for k in range(NA):
                fr_ = max(0.0, -math.sin((k + 0.5) / NA * 2 * math.pi - math.pi))      # 1 at the front of the leg (-y in Joe rest space)
                floor_ = skin[sd][zk][k] + ez + (0.003 + 0.006 * fr_) * math.exp(-((z - knee_z - 0.01) / 0.05) ** 2) + 0.004 * fr_ * smooth(hem_z + 0.05, hem_z, z)   # room for the knee and ankle to flex
                if zk == NZ - 1: D[sd][zk][k] = max((ray_r(hb, sd, z, k) or floor_) - 0.004, floor_)
                else: D[sd][zk][k] = max(D[sd][zk + 1][k] - tp * 0.01, floor_)
        for _ in range(3):                                              # soften: 1-2-1 blur over angle and height
            D[sd] = [[(D[sd][zk][k - 1] + 2 * D[sd][zk][k] + D[sd][zk][(k + 1) % NA]) / 4 for k in range(NA)] for zk in range(NZ)]
            D[sd] = [[(D[sd][max(0, zk - 1)][k] + 2 * D[sd][zk][k] + D[sd][min(NZ - 1, zk + 1)][k]) / 4 for k in range(NA)] for zk in range(NZ)]
    OFF = 0.004                                                         # cloth sits 4 mm outside the drape surface
    def drape(sd, z, d):
        f = (math.atan2(d.y, d.x) + math.pi) / (2 * math.pi) * NA - 0.5; k0 = math.floor(f); fa = f - k0
        g = min(NZ - 1.0, max(0.0, (z - z_lo) / 0.01)); z0 = min(NZ - 2, int(g)); fz = g - z0
        v = lambda zk, k: D[sd][zk][k % NA]
        return (v(z0, k0) * (1 - fa) + v(z0, k0 + 1) * fa) * (1 - fz) + (v(z0 + 1, k0) * (1 - fa) + v(z0 + 1, k0 + 1) * fa) * fz
    # 4) shorts copy: 4 mm outside D below top_z (blending back to its own shape above)
    newh = {}
    for i, p in enumerate(world_verts(hips)):
        if p.z >= top_z + 0.05: continue
        sd, c, r, d = polar(p); w = smooth(top_z + 0.05, top_z, p.z)
        newh[i] = Vector((c.x, c.y, p.z)) + d * (r * (1 - w) + (drape(sd, p.z, d) + OFF) * w)
    set_world(hips, newh)
    # 5) legs: extrude the shorts copy's lower edge down to the hem in rings on D, so seat and legs are one mesh (no seam
    #    line), then a 12 mm turn-up inside the hem. Skin weights for the new rings come from the 3 nearest leg-skin vertices.
    from mathutils.kdtree import KDTree
    kd = KDTree(len(P))
    for i, q in enumerate(P): kd.insert(q, i)
    kd.balance()
    tg = {g.index: g.name for g in tube.vertex_groups}
    for n in tg.values():
        if n not in hips.vertex_groups: hips.vertex_groups.new(name=n)
    hg = {n: hips.vertex_groups[n].index for n in tg.values()}
    bm = bmesh.new(); bm.from_mesh(hips.data); Mh = hips.matrix_world; Mi = Mh.inverted(); dl = bm.verts.layers.deform.verify()
    cur = [e for e in bm.edges if e.is_boundary and all((Mh @ v.co).z < 0.70 for v in e.verts)]
    src_of = {v: v for e in cur for v in e.verts}                       # ring vertex -> its edge vertex on the shorts copy
    base = {v: polar(Mh @ v.co) + ((Mh @ v.co).z,) for v in src_of}    # (sd, centre, r, dir, edge z)
    NR = 30; new_faces = []
    def ring(edges, place):
        res = bmesh.ops.extrude_edge_only(bm, edges=edges); g = res['geom']
        nv = [x for x in g if isinstance(x, bmesh.types.BMVert)]; ns = set(nv)
        for f in g:
            if isinstance(f, bmesh.types.BMFace): new_faces.append(f)
        for v in nv:                                                    # the extruded copy sits on its parent: match by edge
            par = next(o for e in v.link_edges for o in e.verts if o is not v and o not in ns)
            src_of[v] = src_of[par]; place(v, base[src_of[v]])
        return [e for e in g if isinstance(e, bmesh.types.BMEdge) and all(x in ns for x in e.verts)]
    def weigh(v, wp):
        acc = {}
        for q, i, dist in kd.find_n(wp, 3):
            for ge in tube.data.vertices[i].groups: acc[ge.group] = acc.get(ge.group, 0.0) + ge.weight / 3
        v[dl].clear()
        for gi, wv in acc.items(): v[dl][hg[tg[gi]]] = wv
    for j in range(1, NR + 1):
        t = j / NR
        def place(v, b, t=t):
            sd, _, _, d, ez = b; z = ez + (hem_z - ez) * t; c = axis_at(AX[sd], z)
            wp = Vector((c.x, c.y, z)) + d * (drape(sd, z, d) + OFF); v.co = Mi @ wp; weigh(v, wp)
        cur = ring(cur, place)
    def turn_up(v, b):
        sd, _, _, d, ez = b; z = hem_z + 0.012; c = axis_at(AX[sd], z)
        wp = Vector((c.x, c.y, z)) + d * (drape(sd, z, d) + OFF - 0.003); v.co = Mi @ wp; weigh(v, wp)
    ring(cur, turn_up)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(hips.data); bm.free(); hips.data.update(); drop_custom_normals(hips.data)
    bpy.data.objects.remove(tube, do_unlink=True)
    return [hips]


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


def skin_weights(cloth, skin, zmax, mat_key='torso', n=3):
    """Cloth vertices below zmax take the averaged weights of the n nearest skin vertices (of the skin's mat_key material
    faces), replacing their own: a pulled-in garment then moves with the body under it instead of with the looser tee."""
    from mathutils.kdtree import KDTree
    M = skin.matrix_world; mi = [i for i, m in enumerate(skin.data.materials) if m and mat_key in m.name.lower()]
    ids = sorted({v for p in skin.data.polygons if p.material_index in mi for v in p.vertices})
    kd = KDTree(len(ids))
    for j, i in enumerate(ids): kd.insert(M @ skin.data.vertices[i].co, j)
    kd.balance()
    names = {g.index: g.name for g in skin.vertex_groups}
    for nm in names.values():
        if nm not in cloth.vertex_groups: cloth.vertex_groups.new(name=nm)
    for i, p in enumerate(world_verts(cloth)):
        if p.z >= zmax: continue
        acc = {}
        for _, j, _ in kd.find_n(p, n):
            for g in skin.data.vertices[ids[j]].groups: acc[names[g.group]] = acc.get(names[g.group], 0.0) + g.weight / n
        for vg in cloth.vertex_groups: vg.remove([i])
        for nm, w in acc.items(): cloth.vertex_groups[nm].add([i], w, 'REPLACE')


def fit_shirt(shirt, arms, ease_low=0.030, shoulder_ease=None):
    """Dress-shirt fit: pull the tee body in toward the torso skin (Torso material of the Arms mesh only): 7 mm at the
    shoulders and armholes, 10 mm on the upper chest, up to 30 mm lower down. Fades out above z 1.30 so the neckline stays."""
    from mathutils.bvhtree import BVHTree
    M = arms.matrix_world; V = [M @ v.co for v in arms.data.vertices]
    ti = [i for i, m in enumerate(arms.data.materials) if m and 'torso' in m.name.lower()]
    polys = [list(p.vertices) for p in arms.data.polygons if p.material_index in ti]
    t = BVHTree.FromPolygons(V, polys); new = {}
    for i, p in enumerate(world_verts(shirt)):
        q, _, _, d = t.find_nearest(p)
        if q is None or (abs(q.x) > 0.19 and q.z < 1.30) or math.hypot(q.x, q.y) > math.hypot(p.x, p.y): continue   # never onto the arm, never outward
        arm = smooth(0.10, 0.17, abs(p.x)) * smooth(1.15, 1.25, p.z); up = smooth(1.05, 1.25, p.z)
        ease = ease_low + (0.010 - ease_low) * up; ease = ease + (0.007 - ease) * arm
        if d <= ease: continue
        k = smooth(1.36, 1.30, p.z)                                      # 1 below 1.30, 0 at the neckline
        if shoulder_ease is not None and abs(p.x) > 0.10:                # O16: away from the neck the shoulder caps sit on the shoulders too
            k = max(k, smooth(0.10, 0.13, abs(p.x)) * smooth(1.50, 1.42, p.z)); ease = min(ease, shoulder_ease) if p.z > 1.28 else ease
        new[i] = p.lerp(q + (p - q).normalized() * ease, k)
    set_world(shirt, new)


def build_long_sleeves(arms, shirt, coll, rig, mat, name='Sleeves', cuff_back=0.015, overlap=0.03, start_at_shoulder=None, loose=(0.004, 0.007), thick=0.003):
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
        lo = loose[0] + (loose[1] - loose[0]) * max(0.0, min(1.0, (t - end.get(s_, 0.1)) / 0.12))
        new[i] = q + rv / r * (r + lo)
    set_world(sl, new)
    sol = sl.modifiers.new('Solidify', 'SOLIDIFY'); sol.thickness = thick; sol.offset = 1
    return sl


def _periodic(samples):
    """samples [(angle_rad, value)] -> f(angle) by linear interpolation, wrapping at +-pi."""
    S = sorted(samples); A = [a for a, _ in S]; V = [v for _, v in S]
    def f(t):
        t = math.atan2(math.sin(t), math.cos(t))
        for k in range(len(A)):
            a0, a1 = A[k - 1], A[k]; v0, v1 = V[k - 1], V[k]
            if k == 0: a0 -= 2 * math.pi
            if a0 <= t <= a1: return v0 + (v1 - v0) * (t - a0) / max(1e-9, a1 - a0)
        a0, a1 = A[-1], A[0] + 2 * math.pi; return V[-1] + (V[0] - V[-1]) * (t - a0) / max(1e-9, a1 - a0)
    return f


def slim_shoulders(shirt, arms, ease=0.004):
    """O16: the tee's shoulder caps stood off Joe's shoulders and upper arms (padded look). Pull them onto the skin of the
    Arms mesh (any material: the shoulder cap lies over the arm top) plus ease; never outward, never at the neckline."""
    from mathutils.bvhtree import BVHTree
    M = arms.matrix_world; V = [M @ v.co for v in arms.data.vertices]
    t = BVHTree.FromPolygons(V, [list(p.vertices) for p in arms.data.polygons]); new = {}
    for i, p in enumerate(world_verts(shirt)):
        k = smooth(0.11, 0.15, abs(p.x)) * smooth(1.16, 1.22, p.z) * (1 - smooth(1.47, 1.52, p.z))
        if k <= 0: continue
        q, nrm, _, d = t.find_nearest(p)
        if q is None or d <= ease or (p - q).dot(nrm) < 0: continue
        new[i] = p.lerp(q + (p - q).normalized() * ease, k)
    set_world(shirt, new)


def snug_neckline(shirt, skin, ease=0.004, depth=0.06):
    """Closed dress-shirt neck: pull the shirt's top (the tee's crew neckline and the 6 cm below it) in toward the neck skin,
    only inward, fading out with depth, so a collar built on it buttons snugly around the neck."""
    loop = max(boundary_loops(shirt, NECK_TOP - 0.06), key=lambda l: sum((shirt.matrix_world @ shirt.data.vertices[i].co).z for i in l) / len(l))
    P = [shirt.matrix_world @ shirt.data.vertices[i].co for i in loop]
    c = sum(P, Vector()) / len(P); c.z = 0
    zn = _periodic([(math.atan2(p.y - c.y, p.x - c.x), p.z) for p in P]); sk = [bvh_of(o) for o in skin]; new = {}
    for i, p in enumerate(world_verts(shirt)):
        th = math.atan2(p.y - c.y, p.x - c.x); w = smooth(zn(th) - depth, zn(th) - 0.005, p.z)
        if w <= 0: continue
        o = Vector((math.cos(th), math.sin(th), 0)); r = math.hypot(p.x - c.x, p.y - c.y); rs = 0.0
        for t in sk:
            h = t.ray_cast(Vector((c.x, c.y, p.z)) + o * 0.30, -o, 0.30)
            if h[0] is not None: rs = max(rs, math.hypot(h[0].x - c.x, h[0].y - c.y))
        if not rs or rs + ease >= r: continue
        rr = r + (rs + ease - r) * w; new[i] = Vector((c.x, c.y, p.z)) + o * rr
    set_world(shirt, new)


def build_dress_collar(shirt, coll, rig, mat, skin, name='Collar', gap_deg=8.0, stand_back=0.020, stand_front=0.015,
                       flap_drop=0.004, point_len=0.068, point_spread_deg=18.0, cols=44, hug=0.004):
    """Dress-shirt collar on the neckline: a stand hugging the neck (open at the front for the tie knot), a fold, and a flap
    that falls back over the stand and ends in two points on the chest. Returns (object, front) where front gives the
    stand's front-centre (x, y, z_bottom, z_top) for the tie knot."""
    loop = max(boundary_loops(shirt, NECK_TOP - 0.06), key=lambda l: sum((shirt.matrix_world @ shirt.data.vertices[i].co).z for i in l) / len(l))
    P = [shirt.matrix_world @ shirt.data.vertices[i].co for i in loop]
    c = sum(P, Vector()) / len(P); c.z = 0
    ang = lambda p: math.atan2(p.y - c.y, p.x - c.x)
    zn = _periodic([(ang(p), p.z) for p in P]); rn = _periodic([(ang(p), math.hypot(p.x - c.x, p.y - c.y)) for p in P])
    sk = [bvh_of(o) for o in skin]; sb = bvh_of(shirt)
    def ray_r(trees, z, o):
        r = 0.0
        for t in trees:
            h = t.ray_cast(Vector((c.x, c.y, z)) + o * 0.30, -o, 0.30)
            if h[0] is not None: r = max(r, (Vector((h[0].x - c.x, h[0].y - c.y, 0))).length)
        return r
    front = -math.pi / 2; g = math.radians(gap_deg); rows = []
    for k in range(cols + 1):
        th = front + g + (2 * math.pi - 2 * g) * k / cols                       # front-left .. back .. front-right
        phi = abs(math.atan2(math.sin(th - front), math.cos(th - front)))      # 0 at the front, pi at the back
        u = (phi - g) / (math.pi - g); hs = stand_front + (stand_back - stand_front) * u
        w = smooth(g + math.radians(55), g, phi)                               # 1 at the collar points
        o = Vector((math.cos(th), math.sin(th), 0))
        zb = zn(th) - 0.004; zt = zb + hs
        rb = max(ray_r(sk, zb + 0.004, o) + 0.004, rn(th) - 0.003); rt = max(ray_r(sk, zt, o) + 0.005, rb - hug)
        side = 1 if math.sin(th - front) > 0 else -1                           # spread the points outward
        th2 = th + side * math.radians(point_spread_deg) * w; o2 = Vector((math.cos(th2), math.sin(th2), 0))
        zl = (zt - hs - flap_drop) * (1 - w) + (zt - point_len) * w
        rl = max(ray_r([sb], zl, o2) + 0.0025, rb + 0.005)
        zm = (zt + zl) / 2; om = (o + o2).normalized(); rm = max(ray_r([sb], zm, om) + 0.0025, (rt + rl) / 2 + 0.001)
        at = lambda oo, r, z: Vector((c.x, c.y, z)) + oo * r
        rows.append([at(o, rb, zb), at(o, rt, zt), at(o, rt + 0.004, zt + 0.003), at(om, rm, zm), at(o2, rl, zl)])
    R = len(rows[0]); verts = [v for r in rows for v in r]; faces = []
    for i in range(cols):
        for k in range(R - 1): faces.append((i * R + k, (i + 1) * R + k, (i + 1) * R + k + 1, i * R + k + 1))
    col = add_mesh(name, verts, faces, coll, rig, mat)
    sub = col.modifiers.new('Subsurf', 'SUBSURF'); sub.levels = sub.render_levels = 1; sub.boundary_smooth = 'PRESERVE_CORNERS'
    sol = col.modifiers.new('Solidify', 'SOLIDIFY'); sol.thickness = 0.0025; sol.offset = 0
    copy_weights_nearest(col, shirt, range(len(verts)))
    zf = zn(front); rf = max(ray_r(sk, zf + 0.004, Vector((0, -1, 0))) + 0.004, rn(front) - 0.003)
    return col, (c.x, c.y - rf, zf - 0.004, zf - 0.004 + stand_front)


def build_tie_knot(shirt, coll, rig, mat, front, w_top=0.034, w_bot=0.020, h=0.034, depth=0.015):
    """Four-in-hand knot in the collar's front gap: a tapered block whose back sits on the collar stand (top) and the
    shirt (bottom). front = (x, y, z_bottom, z_top) of the stand's front centre, from build_dress_collar."""
    x0, yst, zsb, zst = front; t = bvh_of(shirt); zt = zst; zb = zt - h
    def surf_y(z):
        hh = t.ray_cast(Vector((x0, -0.6, z)), Vector((0, 1, 0))); return hh[0].y if hh[0] else yst
    vs = []
    for z, w, dep, yb in ((zt, w_top, depth, yst - 0.001), (zb, w_bot, depth * 0.75, min(yst, surf_y(zb)) - 0.002)):
        vs += [Vector((x0 - w / 2, yb, z)), Vector((x0 + w / 2, yb, z)), Vector((x0 + w / 2 * 0.8, yb - dep, z)), Vector((x0 - w / 2 * 0.8, yb - dep, z))]
    faces = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    o = add_mesh('Boss_TieKnot', vs, faces, coll, rig, mat)
    bv = o.modifiers.new('Bevel', 'BEVEL'); bv.width = 0.004; bv.segments = 3
    copy_weights_nearest(o, shirt, range(len(vs))); return o, zb


def build_mustache(face, coll, rig, mats, half_w=0.027, z_root=(1.528, 1.541), length=(0.0085, 0.0125), cols=34, rows=5, seed=11, lift=(0.0005, 0.0009, 0.0008), width=(0.0008, 0.0012)):
    """Grey moustache made of ~100 thin tapered hair strands rooted on the upper lip, combed down and out.
    The strands copy the face's shape keys (nearest face vertices), so they ride the lip in smiles and do not let the
    mouth pass through them."""
    import random
    rnd = random.Random(seed); t = bvh_of(face); Mf = face.matrix_world
    def on_face(x, z, lift):
        hh = t.ray_cast(Vector((x, -0.6, z)), Vector((0, 1, 0)))
        return (hh[0] if hh[0] else Vector((x, -0.14, z))) + Vector((0, -lift, 0))
    verts, faces, fmat = [], [], []
    for r in range(rows):
        for c in range(cols):
            x = -half_w + 2 * half_w * (c + rnd.uniform(0.1, 0.9)) / cols; a = abs(x) / half_w
            if a > 0.97: continue
            z0 = z_root[0] + (z_root[1] - z_root[0]) * (r + rnd.uniform(0, 1)) / rows - 0.005 * a * a
            L = rnd.uniform(*length) * (1 - 0.35 * a); out = (0.35 + 0.5 * a) * (1 if x > 0 else -1)
            w0 = rnd.uniform(*width); base = len(verts); segs = 3
            for k in range(segs + 1):
                f = k / segs; zz = z0 - L * f; xx = x + out * L * f * 0.6
                ctr = on_face(xx, zz, lift[0] + lift[1] * r / rows + lift[2] * f)   # O15: rooted in the skin (was 1.2-4 mm off it: looked pasted on)
                hw = w0 * (1 - 0.8 * f) / 2
                verts += [ctr + Vector((-hw, 0, 0)), ctr + Vector((hw, 0, 0))]
            for k in range(segs):
                i = base + 2 * k; faces.append((i, i + 1, i + 3, i + 2)); fmat.append(rnd.random() < 0.35)
    o = add_mesh('Boss_Mustache', verts, faces, coll, rig, mats[0]); o.data.materials.append(mats[1])
    for p, m in zip(o.data.polygons, fmat): p.material_index = int(m); p.use_smooth = True
    copy_weights_nearest(o, face, range(len(verts)))
    if face.data.shape_keys:                                             # shape keys follow the nearest face vertices
        from mathutils import kdtree
        kb0 = face.data.shape_keys.key_blocks[0]; kd = kdtree.KDTree(len(kb0.data))
        for i, d in enumerate(kb0.data): kd.insert(Mf @ d.co, i)
        kd.balance(); Mo = o.matrix_world.inverted().to_3x3(); M3 = Mf.to_3x3()
        near = []
        for v in o.data.vertices:
            nn = kd.find_n(o.matrix_world @ v.co, 3); ws = [1 / max(1e-5, d) for _, _, d in nn]; s_ = sum(ws)
            near.append([(i, w / s_) for (_, i, _), w in zip(nn, ws)])
        o.shape_key_add(name='Basis', from_mix=False)
        for kb in face.data.shape_keys.key_blocks[1:]:
            nk = o.shape_key_add(name=kb.name, from_mix=False)
            for j, v in enumerate(o.data.vertices):
                dlt = sum(((kb.data[i].co - kb0.data[i].co) * w for i, w in near[j]), Vector())
                nk.data[j].co = v.co + Mo @ (M3 @ dlt)
    return o


# ---------------------------------------------------------------- boss reshaping fields (rest pose, world space)
def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


def boss_field(p):
    """Displacement for the boss: heavier jaw and neck, a belly, slightly wider waist. Same field on every mesh, so
    seams and clothing gaps stay consistent."""
    d = Vector()
    # jaw / jowls: widen the lower face and neck (z 1.36-1.54), strongest at the jaw line
    jw = smooth(1.36, 1.43, p.z) * (1 - smooth(1.50, 1.56, p.z))
    # O15 (owner 2026-12-18): a clear jaw line and chin. The jaw widens, the neck below it only a little, so the jaw no
    # longer merges into the neck (was one 15% widening over neck and jaw alike)
    jaw = smooth(1.425, 1.455, p.z) * (1 - smooth(1.50, 1.55, p.z)); neck = smooth(1.30, 1.36, p.z) * (1 - smooth(1.40, 1.43, p.z))
    d.x += p.x * (0.09 * jaw - 0.04 * neck)
    # a broader, older head (owner 2026-12-17: v7 still read as Joe): wider-set eyes and cheekbones, ears larger and
    # standing out, hooded upper lids, a fleshier nose that droops a little
    hw = smooth(1.42, 1.48, p.z) * (1 - smooth(1.64, 1.70, p.z))
    d.x += p.x * 0.07 * hw
    ear = smooth(0.078, 0.088, abs(p.x)) * smooth(1.525, 1.54, p.z) * (1 - smooth(1.615, 1.63, p.z)) * smooth(0.03, 0.0, p.y) * smooth(-0.07, -0.05, p.y)
    d.x += math.copysign(1, p.x) * (abs(p.x) - 0.078) * 0.45 * ear; d.z += (p.z - 1.575) * 0.18 * ear
    hood = smooth(1.594, 1.598, p.z) * (1 - smooth(1.600, 1.608, p.z)) * smooth(0.012, 0.02, abs(p.x)) * (1 - smooth(0.05, 0.06, abs(p.x))) * smooth(-0.10, -0.115, p.y)
    d.z += -0.0022 * hood; d.y += -0.0012 * hood
    d.y += max(0.0, p.y + 0.02) * 0.06 * jaw                    # a little fuller at the back of the jaw (not the neck)
    d.z += -0.004 * jw * smooth(-0.05, -0.12, p.y)              # chin slightly lower
    # a different face on the same topology: bigger nose, fuller cheeks, double chin, heavier brow (eyes untouched)
    nc = Vector((0.0, -0.140, 1.548)); dn = (p - nc).length
    if dn < 0.036 and p.y < -0.118: f_ = 1 - smooth(0.012, 0.036, dn); d += (p - nc) * 0.42 * f_; d.z += -0.003 * f_
    ch_w = smooth(1.465, 1.49, p.z) * (1 - smooth(1.545, 1.565, p.z)) * smooth(0.035, 0.06, abs(p.x)) * smooth(-0.04, -0.07, p.y)
    d.x += math.copysign(0.004, p.x) * ch_w; d.y += -0.003 * ch_w   # O15: cheeks less puffy
    dc = smooth(1.40, 1.425, p.z) * (1 - smooth(1.455, 1.475, p.z)) * smooth(-0.02, -0.06, p.y) * (1 - smooth(0.03, 0.07, abs(p.x)))
    d.y += -0.004 * dc; d.z += -0.002 * dc                     # O15: only a hint of a double chin (it filled the jaw line)
    chin = smooth(1.43, 1.445, p.z) * (1 - smooth(1.465, 1.48, p.z)) * (1 - smooth(0.018, 0.034, abs(p.x))) * smooth(-0.09, -0.115, p.y)
    d.y += -0.004 * chin                                        # O15: a defined chin point
    under = smooth(1.40, 1.415, p.z) * (1 - smooth(1.43, 1.445, p.z)) * smooth(-0.03, -0.07, p.y) * (1 - smooth(0.04, 0.07, abs(p.x)))
    d.y += 0.011 * under; d.z += 0.003 * under                  # O15: under-jaw tucked back and up, so the jaw line casts a shadow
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
    drop_custom_normals(o.data); o.data.update()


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
    cz, cy, w, h = 1.578, -0.139, 0.050, 0.029     # rim top at 1.5925, under the brows
    for s in (-1, 1):
        cx = s * 0.034; pts = []
        for k in range(24):
            a = 2 * math.pi * k / 24; x = math.cos(a); z = math.sin(a)
            ex = abs(x) ** 0.55 * (1 if x >= 0 else -1); ez = abs(z) ** 0.7 * (1 if z >= 0 else -1)
            pts.append(Vector((cx + ex * w / 2, cy + 0.004 * (ex * s) ** 2, cz + ez * h / 2 - (0.003 if z < 0 else 0))))
        tube(pts, 0.0014, f'GL_rim{s}', closed=True)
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
    px[..., :3] = rgb * (1 - a[..., None]) + grey * a[..., None]
    brow = (v > 0.71) & (v < 0.80) & (np.abs(u - 0.5) > 0.03) & (np.abs(u - 0.5) < 0.22)       # brows: light grey
    b = np.where(brow, 0.95 * _sm(0.30, 0.12, lum), 0)
    gb = 0.38 + 0.22 * n; bg = np.stack([gb * 1.02, gb, gb * 0.97], -1)
    px[..., :3] = px[..., :3] * (1 - b[..., None]) + bg * b[..., None]; return px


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


TAIL_M = 0.036           # tucked shirt tail: ends 6 mm under the belt (was 9 cm, which poked out at the hip fold on a stride)
TUCK_IN = 0.008          # the tail sits this far inside the trousers (was 4 mm: it poked out at the hip fold on a stride)
HIPS_SHARE = 0.7         # share of the pelvis bone in the waist field (belt, trousers top, tucked shirt)
WAIST_Z = 0.958           # top of the shorts / trousers waistband (rest pose, world z)


def tuck_and_belt(shirt, trousers, coll, rig, mat, buckle_mat, name, h=0.032, front_parts=()):
    """Tucked-in shirt: the shirt runs on inside the trousers under a belt band (h tall, top at WAIST_Z) that sits 3 mm outside both the
    trousers and the shirt; a flat buckle on the front. Weights from the trousers."""
    z1 = WAIST_Z + 0.002; z0 = z1 - h
    bm = bmesh.new(); bm.from_mesh(shirt.data); M = shirt.matrix_world
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if max((M @ v.co).z for v in f.verts) < WAIST_Z - TAIL_M], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(shirt.data); bm.free(); shirt.data.update()
    # the tail stays tucked TAIL_M into the trousers (TUCK_IN inside them) and moves with them, so a raised arm can't open a gap
    c = Vector((0, 0.01, 0)); tt = bvh_of(trousers); new = {}; low = []
    for i, p in enumerate(world_verts(shirt)):
        if p.z > WAIST_Z + 0.01: continue
        o = Vector((p.x - c.x, p.y - c.y, 0)); r = o.length or 1e-6; o /= r
        hit = tt.ray_cast(Vector((c.x, c.y, p.z)) + o * 0.4, -o, 0.4)
        if hit[0] is None: continue
        rt = math.hypot(hit[0].x - c.x, hit[0].y - c.y) - TUCK_IN; w = smooth(WAIST_Z + 0.01, WAIST_Z - 0.01, p.z)
        new[i] = Vector((c.x, c.y, p.z)) + o * (r + (min(r, rt) - r) * w)
        if p.z < WAIST_Z - 0.01: low.append(i)
    set_world(shirt, new)
    trees = [bvh_of(trousers), bvh_of(shirt)]; N = 72; verts = []
    for z in (z0, z1):
        for k in range(N):
            th = 2 * math.pi * k / N; o = Vector((math.cos(th), math.sin(th), 0)); r = 0.0
            for t in trees:
                hh = t.ray_cast(Vector((c.x, c.y, z)) + o * 0.4, -o, 0.4)
                if hh[0] is not None: r = max(r, (Vector((hh[0].x - c.x, hh[0].y - c.y, 0))).length)
            verts.append(Vector((c.x, c.y, z)) + o * ((r or 0.15) + 0.005))
    faces = [(k, (k + 1) % N, N + (k + 1) % N, N + k) for k in range(N)]
    belt = add_mesh(name, verts, faces, coll, rig, mat)
    sol = belt.modifiers.new('Solidify', 'SOLIDIFY'); sol.thickness = 0.004; sol.offset = 0
    # One smooth waist weight field (v5 review: the belt tore on a walk because each belt vertex copied its single nearest
    # trousers vertex, mostly thigh bones). Per angle round the waist: trousers weights interpolated at the belt edges and
    # smoothed round the ring. The belt takes it outright; the trousers' top and the tucked shirt blend into it, so all three
    # move together at the waist and neither the shirt nor the waistband can show past the belt on a stride.
    ttw = bvh_of(trousers); per = []
    for k in range(N):
        a, b = interp_weights(trousers, ttw, verts[k]), interp_weights(trousers, ttw, verts[N + k])
        per.append({n: (a.get(n, 0.0) + b.get(n, 0.0)) / 2 for n in set(a) | set(b)})
    per = ring_smooth(per)
    # the shorts' waist is ~99% thigh-weighted, so a stride shears the whole waistband; a belt is stiff and rides on the
    # pelvis, so the field is mostly Hips (HIPS_SHARE) with the smoothed trousers weights for the rest
    per = [{n: (1 - HIPS_SHARE) * v for n, v in w.items()} for w in per]
    for w in per: w['mixamorig:Hips'] = w.get('mixamorig:Hips', 0.0) + HIPS_SHARE

    def field(p):
        t = (math.atan2(p.y - c.y, p.x - c.x) / (2 * math.pi)) % 1.0 * N; k0 = int(t) % N; k1 = (k0 + 1) % N; u = t - int(t)
        return {n: (1 - u) * per[k0].get(n, 0.0) + u * per[k1].get(n, 0.0) for n in set(per[k0]) | set(per[k1])}

    a_tr = lambda z: smooth(WAIST_Z - 0.10, WAIST_Z - 0.045, z)                           # trousers: full field from 4.5 cm below the top
    a_sh = lambda z: smooth(WAIST_Z + 0.045, WAIST_Z + 0.005, z)                           # shirt: trousers' binding from the belt top down

    def target(p):                                    # what the trousers will carry at p: their own weights blended into the field
        a = a_tr(p.z); wt = interp_weights(trousers, ttw, p) if a < 1 else {}; wf = field(p)
        return {n: (1 - a) * wt.get(n, 0.0) + a * wf.get(n, 0.0) for n in set(wt) | set(wf)}

    def rebind(o, a_of, tgt):
        names = {g.index: g.name for g in o.vertex_groups}; snap = {}
        for i, p in enumerate(world_verts(o)):
            a = a_of(p.z)
            if a <= 0: continue
            wo = {names[g.group]: g.weight for g in o.data.vertices[i].groups}; wf = tgt(p)
            snap[i] = {n: (1 - a) * wo.get(n, 0.0) + a * wf.get(n, 0.0) for n in set(wo) | set(wf)}
        return snap

    # the tucked shirt and its placket follow exactly what the trousers will do there (computed before the trousers change)
    jobs = [(o, rebind(o, a_sh, target)) for o in (shirt, *front_parts)] + [(trousers, rebind(trousers, a_tr, field))]
    for o, snap in jobs:
        for i, wd in snap.items(): set_weights(o, i, wd)
    for k in range(N): set_weights(belt, k, per[k]); set_weights(belt, N + k, per[k])
    fy = min(v.y for v in verts) - 0.005; zc = (z0 + z1) / 2; bw, bh = 0.022, h + 0.004
    bv = [Vector((x, fy, z)) for z in (zc - bh / 2, zc + bh / 2) for x in (-bw / 2, bw / 2)]
    bo = add_mesh(f'{name}_Buckle', bv, [(0, 1, 3, 2)], coll, rig, buckle_mat)
    s2 = bo.modifiers.new('Solidify', 'SOLIDIFY'); s2.thickness = 0.003; s2.offset = 0
    front = [k for k in range(N) if abs(verts[k].x - c.x) < 0.03 and verts[k].y < c.y]       # the buckle moves rigidly with the belt front
    bw_ = {}
    for k in front:
        for n, v in per[k].items(): bw_[n] = bw_.get(n, 0.0) + v / len(front)
    for i in range(len(bv)): set_weights(bo, i, bw_)
    for o in (belt, bo):
        for p in o.data.polygons: p.use_smooth = True
    return [belt, bo]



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
    # owner reference 2026-12-17: white long-sleeve dress shirt, point collar, open top button, no tie, tucked into black
    # trousers with a black belt
    white = mat_plain('LIB_shirt_white', srgb('#D2D2CE'), 0.74, bump_scale=0.06, sheen=0.04, wrinkle=1.0)   # O16: white brought down so folds and shading read; crease detail
    black = mat_plain('LIB_trousers_black', srgb('#1E1F22'), 0.72, bump_scale=0.12, sheen=0.2)
    btn = mat_plain('LIB_button_white', srgb('#F4F2EC'), 0.35)
    beltm = mat_plain('LIB_belt_black', srgb('#141313'), 0.35)
    buckle = mat_plain('LIB_buckle', srgb('#9A9894'), 0.25)
    shirt_j = dup(src['TShirt'], 'OUT_Shirt', oc); shirt_j.data.materials.clear(); shirt_j.data.materials.append(white); shirt_j.data.materials.append(white)
    fit_shirt(shirt_j, src['Arms'], ease_low=0.012, shoulder_ease=0.005); slim_shoulders(shirt_j, src['Arms']); snug_neckline(shirt_j, [src['Face'], src['Arms']]); bpy.context.view_layer.update()
    col_j, front_j = build_dress_collar(shirt_j, oc, rig, white, [src['Face'], src['Arms']], name='OUT_Collar', gap_deg=2.5, stand_back=0.034, stand_front=0.028, point_len=0.050, point_spread_deg=14.0)
    outfit = [shirt_j, col_j]
    outfit.append(build_long_sleeves(src['Arms'], shirt_j, oc, rig, white, name='OUT_Sleeves', start_at_shoulder=0.035, overlap=0.0, loose=(0.0015, 0.003), thick=0.002))   # O16: slimmer sleeves
    bm = bmesh.new(); bm.from_mesh(shirt_j.data)                        # the tee's short sleeves go, long sleeves replace them
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == 1], context='FACES'); bm.to_mesh(shirt_j.data); bm.free()
    placket = front_strip(shirt_j, oc, rig, white, WAIST_Z - 0.026, front_j[2] - 0.004, 0.024, 'OUT_Placket', lift=0.0009, buttons=5, button_mat=btn)
    outfit += placket
    tr_j = build_trousers(src['Legs'], src['Shorts'], oc, rig, black, torso=src['Arms'], name='OUT_Trousers')
    outfit += tr_j + tuck_and_belt(shirt_j, tr_j[0], oc, rig, beltm, buckle, 'OUT_Belt', front_parts=[o for o in placket if o.type == 'MESH'])
    shoe_img = {'Shoes_BC.png': image_copy(bpy.data.images['Shoes_BC.png'], 'LIB_shoes_black_BC', px_tint((0.20, 0.18, 0.17)))}
    shoes = dup(src['Shoes'], 'OUT_Shoes', oc); shoes.data.materials[0] = mat_tinted(src['Shoes'].data.materials[0], 'LIB_shoes_black', shoe_img)
    outfit.append(shoes)
    for o in bpy.data.objects:                                           # crease noise reads rest_position (stays on the cloth while Joe moves)
        if o.type == 'MESH' and any(mm and mm.node_tree and any(n.type == 'ATTRIBUTE' and n.attribute_name == 'rest_position' for n in mm.node_tree.nodes) for mm in o.data.materials):
            o.add_rest_position_attribute = True

    # ---------- the boss (CH02): full copy of the base body on his own rig
    bc = bpy.data.collections.new('CH02_boss'); bpy.context.scene.collection.children.link(bc)
    brig = rig.copy(); brig.data = rig.data.copy(); brig.name = 'Boss_Rig'; brig.data.name = 'Boss_Rig'; bc.objects.link(brig)
    brig.animation_data_clear()
    skin_mul = (0.965, 0.965, 0.99)                                       # O15: skin in Joe's range under the same light (was 1.06/0.97/0.92: far too orange)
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
    gl = mat_plain('LIB_glasses', srgb('#77726D'), 0.3)   # thin gunmetal frames (a dark rim read as dark brows)
    belt = mat_plain('LIB_belt', srgb('#1C1A19'), 0.4)
    mous = [mat_plain('LIB_mustache_grey', srgb('#625E59'), 0.9), mat_plain('LIB_mustache_light', srgb('#8C8781'), 0.9)]   # O15: darker roots and tips, like his hair in shade
    shirt = dup(src['TShirt'], 'Boss_Shirt', bc); shirt.parent = brig; shirt.modifiers['Armature'].object = brig
    shirt.data.materials.clear(); shirt.data.materials.append(shirt_c); shirt.data.materials.append(shirt_s)
    sleeve_param = None
    shorts = dup(src['Shorts'], 'Boss_tmp_shorts', bc); legs_src = src['Legs']
    shoes_b = dup(src['Shoes'], 'Boss_Shoes', bc); shoes_b.parent = brig; shoes_b.modifiers['Armature'].object = brig
    shoes_b.data.materials[0] = mat_tinted(src['Shoes'].data.materials[0], 'CH02_shoes', imgs)
    # reshape skin + clothes with one field (before building the derived clothing)
    for o in list(body.values()) + [shirt, shorts, shoes_b]: apply_field(o, boss_field)
    bpy.context.view_layer.update()
    fit_shirt(shirt, body['Arms']); bpy.context.view_layer.update()
    collar, cfront = build_dress_collar(shirt, bc, brig, shirt_c, [body['Face'], body['Arms']], name='Boss_Collar')
    knot, knot_zb = build_tie_knot(shirt, bc, brig, tie, cfront)
    parts = [shirt, collar, knot]
    parts += front_strip(shirt, bc, brig, tie, NECK_TOP - 0.40, knot_zb + 0.006, lambda t: 0.022 + 0.047 * t ** 1.4, 'Boss_Tie', lift=0.004)
    parts.append(build_long_sleeves(body['Arms'], shirt, bc, brig, shirt_s, name='Boss_Sleeves', start_at_shoulder=0.035, overlap=0.0))
    bm = bmesh.new(); bm.from_mesh(shirt.data)                          # dress shirt: the tee's short sleeves go, long sleeves replace them
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == 1], context='FACES'); bm.to_mesh(shirt.data); bm.free()
    parts.append(build_mustache(body['Face'], bc, brig, mous))
    tr = build_trousers(body['Legs'], shorts, bc, brig, char, torso=body['Arms'], name='Boss_Trousers')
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
    # each library file holds only its collection and what it depends on (libraries.write), with its images packed
    os.makedirs(f'{OUT}/MC01_outfit_office', exist_ok=True); os.makedirs(f'{OUT}/CH02_boss', exist_ok=True)
    for o in list(oc.objects) + list(bc.objects):
        for slot in getattr(o, 'material_slots', []):
            m = slot.material
            if m and m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.bl_idname == 'ShaderNodeTexImage' and n.image and not n.image.packed_file: n.image.pack()
    outfit_path = f'{OUT}/MC01_outfit_office/MC01_outfit_office.blend'
    bpy.data.libraries.write(outfit_path, {oc}, path_remap='NONE', fake_user=True, compress=True)
    bpy.data.libraries.write(f'{OUT}/CH02_boss/CH02_boss.blend', {bc}, path_remap='NONE', fake_user=True, compress=True)
    print('BUILD OK', outfit_path)


if __name__ == '__main__':
    main()

"""Joe's office outfit v2 (owner, 2026-12-20 23:45 UTC: "lets change joes office outfit entirely, replace it with this, for a much
cleaner look", with a front/side/back reference): a NEW outfit; v1 (MC01_outfit_office) and Joe's base are not touched.

Reference: pale grey-green dress shirt, point collar closed with a slim black tie, sleeves rolled to mid-forearm, tucked into
taupe pleated straight-leg trousers with a pressed crease, dark brown belt with a silver buckle, black shoes.
Cloth detail (weave + soft creases) reads rest-pose coordinates (rest_position attribute), so it stays on the cloth when Joe moves.

  REO_ROOT=<repo> REO_OUT=<dir> python3 library/characters/build_office_v2.py
  -> <OUT>/MC01_outfit_office_v2/MC01_outfit_office_v2.blend, collection OUTFIT_office_v2 (hides TShirt, Shorts, Shoes)"""
import bpy, bmesh, os, sys, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_characters as BC

SHIRT, TIE, TROUSERS, BELT, BUCKLE = '#C8D0CB', '#141416', '#6F6762', '#3B2E27', '#A9A7A2'
ROLL_BACK = 0.085      # sleeves end this far above the wrist (rolled to mid-forearm)
ROLL_LEN, ROLL_OUT = 0.045, 0.005   # rolled cuff band: length along the arm and extra thickness


def cloth(name, color, rough, weave=0.05, crease=0.0, crease_scale=8.0, pleat=False, sheen=0.05):
    """Plain cloth: fine weave bump + optional soft creases (shade + bump) + optional pressed front crease on trousers.
    All noise reads rest_position, so the pattern is fixed to the cloth."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = BC.srgb(color); b.inputs['Roughness'].default_value = rough
    if 'Sheen Weight' in b.inputs: b.inputs['Sheen Weight'].default_value = sheen
    rp = nt.nodes.new('ShaderNodeAttribute'); rp.attribute_type = 'GEOMETRY'; rp.attribute_name = 'rest_position'
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900.0; nz.inputs['Detail'].default_value = 2.0
    nt.links.new(rp.outputs['Vector'], nz.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = weave; bp.inputs['Distance'].default_value = 0.0005
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); last = bp
    col = b.inputs['Base Color']
    if crease:
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 1.0, 3.2); nt.links.new(rp.outputs['Vector'], mp.inputs['Vector'])
        wz = nt.nodes.new('ShaderNodeTexNoise'); wz.inputs['Scale'].default_value = crease_scale; wz.inputs['Detail'].default_value = 3.0; wz.inputs['Distortion'].default_value = 0.5
        nt.links.new(mp.outputs['Vector'], wz.inputs['Vector'])
        wb = nt.nodes.new('ShaderNodeBump'); wb.inputs['Strength'].default_value = crease; wb.inputs['Distance'].default_value = 0.006
        nt.links.new(wz.outputs['Fac'], wb.inputs['Height']); nt.links.new(last.outputs['Normal'], wb.inputs['Normal']); last = wb
        cr = nt.nodes.new('ShaderNodeMapRange'); cr.inputs['From Min'].default_value = 0.40; cr.inputs['From Max'].default_value = 0.60
        cr.inputs['To Min'].default_value = 0.88; cr.inputs['To Max'].default_value = 1.0
        nt.links.new(wz.outputs['Fac'], cr.inputs['Value'])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
        mx.inputs['A'].default_value = BC.srgb(color); nt.links.new(cr.outputs['Result'], mx.inputs['B']); nt.links.new(mx.outputs['Result'], col)
    if pleat:                         # pressed crease down the front and back of each leg: a thin ridge at |x| = leg centre
        sx = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(rp.outputs['Vector'], sx.inputs['Vector'])
        ab = nt.nodes.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; nt.links.new(sx.outputs['X'], ab.inputs[0])
        d = nt.nodes.new('ShaderNodeMath'); d.operation = 'SUBTRACT'; d.inputs[1].default_value = 0.095; nt.links.new(ab.outputs[0], d.inputs[0])
        a2 = nt.nodes.new('ShaderNodeMath'); a2.operation = 'ABSOLUTE'; nt.links.new(d.outputs[0], a2.inputs[0])
        r = nt.nodes.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = 0.0; r.inputs['From Max'].default_value = 0.004
        r.inputs['To Min'].default_value = 1.0; r.inputs['To Max'].default_value = 0.0; nt.links.new(a2.outputs[0], r.inputs['Value'])
        lo = nt.nodes.new('ShaderNodeMapRange'); lo.inputs['From Min'].default_value = 0.12; lo.inputs['From Max'].default_value = 0.20   # fades out at the seat
        lo.inputs['To Min'].default_value = 1.0; lo.inputs['To Max'].default_value = 0.0
        zz = nt.nodes.new('ShaderNodeMath'); zz.operation = 'SUBTRACT'; zz.inputs[0].default_value = 0.80; nt.links.new(sx.outputs['Z'], zz.inputs[1])
        zn = nt.nodes.new('ShaderNodeMath'); zn.operation = 'MULTIPLY'; zn.inputs[1].default_value = -1.0; nt.links.new(zz.outputs[0], zn.inputs[0])
        nt.links.new(zn.outputs[0], lo.inputs['Value'])
        mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; nt.links.new(r.outputs['Result'], mm.inputs[0]); nt.links.new(lo.outputs['Result'], mm.inputs[1])
        pb = nt.nodes.new('ShaderNodeBump'); pb.inputs['Strength'].default_value = 0.35; pb.inputs['Distance'].default_value = 0.002
        nt.links.new(mm.outputs[0], pb.inputs['Height']); nt.links.new(last.outputs['Normal'], pb.inputs['Normal']); last = pb
    nt.links.new(last.outputs['Normal'], b.inputs['Normal'])
    return m


def rolled_sleeves(arms, shirt, coll, rig, mat, name, start_at_shoulder=0.035, loose=(0.002, 0.006), thick=0.002):
    """Sleeves from the arm skin, ending ROLL_BACK above the wrist, with the last ROLL_LEN pushed out ROLL_OUT more (the roll)."""
    sl = BC.build_long_sleeves(arms, shirt, coll, rig, mat, name=name, cuff_back=ROLL_BACK, start_at_shoulder=start_at_shoulder, overlap=0.0, loose=loose, thick=thick)
    ch = {s: BC._chain(rig, s) for s in ('Left', 'Right')}; side = lambda p: 'Left' if p.x > 0 else 'Right'
    wrist = {s: (ch[s][1] - ch[s][0]).length + (ch[s][2] - ch[s][1]).length - ROLL_BACK for s in ch}
    new = {}
    for i, p in enumerate(BC.world_verts(sl)):
        s_ = side(p); t, q = BC._proj(p, ch[s_]); rv = p - q; r = rv.length or 1e-6
        u = (t - (wrist[s_] - ROLL_LEN)) / ROLL_LEN
        if u > 0:
            e = min(1.0, u / 0.25) if u < 0.25 else (1.0 if u < 0.85 else max(0.55, 1.0 - (u - 0.85) * 3))   # rounded band
            new[i] = q + rv / r * (r + ROLL_OUT * e)
    if new: BC.set_world(sl, new)
    return sl


def main():
    bpy.ops.wm.open_mainfile(filepath=BC.SRC)
    src = {o.name: o for o in bpy.data.objects}; rig = src['Joe_Rig']
    for o in src.values():
        if o.type == 'ARMATURE': o.data.pose_position = 'REST'
    bpy.context.view_layer.update()
    for im in bpy.data.images: im.reload()
    oc = bpy.data.collections.new('OUTFIT_office_v2'); bpy.context.scene.collection.children.link(oc)
    shirt_m = cloth('LIB_shirt_greygreen_v2', SHIRT, 0.68, weave=0.05, crease=0.45, sheen=0.04)
    tie_m = cloth('LIB_tie_black_v2', TIE, 0.42, weave=0.02, sheen=0.15)
    tr_m = cloth('LIB_trousers_taupe_v2', TROUSERS, 0.74, weave=0.10, crease=0.25, crease_scale=6.0, pleat=True, sheen=0.12)
    btn = BC.mat_plain('LIB_button_v2', BC.srgb('#E9ECEA'), 0.35)
    belt_m = cloth('LIB_belt_brown_v2', BELT, 0.38, weave=0.02, sheen=0.0)
    buckle = BC.mat_plain('LIB_buckle_v2', BC.srgb(BUCKLE), 0.25)
    shirt = BC.dup(src['TShirt'], 'OUT2_Shirt', oc); shirt.data.materials.clear(); shirt.data.materials.append(shirt_m); shirt.data.materials.append(shirt_m)
    BC.fit_shirt(shirt, src['Arms'], ease_low=0.012, shoulder_ease=0.005); BC.slim_shoulders(shirt, src['Arms']); BC.snug_neckline(shirt, [src['Face'], src['Arms']], ease=0.0015, depth=0.035); bpy.context.view_layer.update()   # owner 2026-12-21: collar much tighter on the neck
    collar, front = BC.build_dress_collar(shirt, oc, rig, shirt_m, [src['Face'], src['Arms']], name='OUT2_Collar', gap_deg=4.0, stand_back=0.048, stand_front=0.040, point_len=0.056, point_spread_deg=12.0, hug=0.012, neck_ease=0.0015)
    knot, knot_zb = BC.build_tie_knot(shirt, oc, rig, tie_m, front, w_top=0.032, w_bot=0.020, h=0.040, depth=0.014); knot.name = 'OUT2_TieKnot'
    outfit = [shirt, collar, knot]
    outfit.append(rolled_sleeves(src['Arms'], shirt, oc, rig, shirt_m, 'OUT2_Sleeves'))
    bm = bmesh.new(); bm.from_mesh(shirt.data)                          # the tee's short sleeves go, rolled sleeves replace them
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == 1], context='FACES'); bm.to_mesh(shirt.data); bm.free()
    placket = BC.front_strip(shirt, oc, rig, shirt_m, BC.WAIST_Z - 0.026, front[2] - 0.004, 0.024, 'OUT2_Placket', lift=0.0009, buttons=0)
    outfit += placket
    # slim tie blade over the placket, from under the knot to just above the belt (lifted clear of the buttons)
    outfit += BC.front_strip(shirt, oc, rig, tie_m, BC.WAIST_Z + 0.012, knot_zb - 0.002, lambda t: 0.020 + 0.030 * t ** 1.3, 'OUT2_Tie', lift=0.0045)
    tr = BC.build_trousers(src['Legs'], src['Shorts'], oc, rig, tr_m, torso=src['Arms'], name='OUT2_Trousers')
    outfit += tr + BC.tuck_and_belt(shirt, tr[0], oc, rig, belt_m, buckle, 'OUT2_Belt', front_parts=[o for o in placket if o.type == 'MESH'])
    shoe_img = {'Shoes_BC.png': BC.image_copy(bpy.data.images['Shoes_BC.png'], 'LIB2_shoes_black_BC', BC.px_tint((0.14, 0.13, 0.13)))}
    shoes = BC.dup(src['Shoes'], 'OUT2_Shoes', oc); shoes.data.materials[0] = BC.mat_tinted(src['Shoes'].data.materials[0], 'LIB_shoes_black_v2', shoe_img)
    for o in oc.objects:
        if o.type == 'MESH': o.add_rest_position_attribute = True
    for o in list(bpy.data.objects):
        if o.name in src and o.name != 'Joe_Rig': bpy.data.objects.remove(o)
    rig.data.pose_position = 'POSE'
    out = f'{BC.OUT}/MC01_outfit_office_v2'; os.makedirs(out, exist_ok=True)
    for o in oc.objects:
        for s in o.material_slots:
            if s.material and s.material.node_tree:
                for n in s.material.node_tree.nodes:
                    if n.bl_idname == 'ShaderNodeTexImage' and n.image and not n.image.packed_file: n.image.pack()
    p = f'{out}/MC01_outfit_office_v2.blend'
    bpy.data.libraries.write(p, {oc}, path_remap='NONE', fake_user=True, compress=True); print('BUILD OK', p)


if __name__ == '__main__':
    main()

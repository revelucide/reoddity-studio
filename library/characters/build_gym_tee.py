"""Joe's branded gym tee (owner decision O10, channel watermark): a NEW outfit variant, Joe's approved tee is not touched.
A copy of Joe's T-shirt mesh in deep charcoal (white text only reads on a dark surface; his own tee is light grey) with
REODDITY printed small on the chest: a decal following the cloth, deformed by Joe_Rig with the tee's weights.
  REO_ROOT=<repo> REO_OUT=<dir> python3 library/characters/build_gym_tee.py
  -> <OUT>/MC01_tee_gym_brand/MC01_tee_gym_brand.blend, collection OUTFIT_gym_brand (the engine hides TShirt)"""
import bpy, bmesh, os, sys
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_characters as BC
from PIL import Image, ImageDraw, ImageFont
BRAND = 'REODDITY'; FONT = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'   # caption font
TEE = '#2B2D31'                    # deep charcoal
CHEST_Z, TEXT_W, TEXT_H = 1.262, 0.120, 0.020   # rest-pose world metres, centred on the chest (Joe faces -Y)


def brand_png(path, aspect, px=1024):
    W_, H_ = px, max(8, int(round(px / aspect))); img = Image.new('RGBA', (W_, H_), (255, 255, 255, 0)); g = ImageDraw.Draw(img)
    sz = H_; f = ImageFont.truetype(FONT, sz)
    while True:
        l, t, r, b = g.textbbox((0, 0), BRAND, font=f)
        if r - l <= W_ * 0.92 and b - t <= H_ * 0.80: break
        sz = int(sz * 0.96); f = ImageFont.truetype(FONT, sz)
    g.text(((W_ - (r - l)) / 2 - l, (H_ - (b - t)) / 2 - t), BRAND, font=f, fill=(255, 255, 255, 255)); img.save(path); return path


def decal_mat(name, png):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.8
    im = bpy.data.images.load(png); im.pack(); t = nt.nodes.new('ShaderNodeTexImage'); t.image = im
    nt.links.new(t.outputs['Color'], b.inputs['Base Color']); nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
    if hasattr(m, 'surface_render_method'): m.surface_render_method = 'DITHERED'
    return m


def chest_decal(tee, coll, rig, mat, nu=24, nv=4, lift=0.0008):
    """grid projected from the front onto the tee (rest pose), lifted along the cloth normal, UV = text."""
    tree = BC.bvh_of(tee); bm = bmesh.new(); uv = bm.loops.layers.uv.new(); V = {}
    for i in range(nu + 1):
        for j in range(nv + 1):
            x = -TEXT_W / 2 + TEXT_W * i / nu; z = CHEST_Z - TEXT_H / 2 + TEXT_H * j / nv
            hit, n, _, _ = tree.ray_cast(Vector((x, -0.6, z)), Vector((0, 1, 0)), 1.0)
            assert hit is not None, f'no tee under the chest decal at {x:.3f}, {z:.3f}'
            if n.y > 0: n = -n
            V[i, j] = bm.verts.new(hit + n * lift)
    for i in range(nu):
        for j in range(nv):
            f = bm.faces.new((V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]))
            for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uv].uv = (a / nu, b / nv)
    me = bpy.data.meshes.new('OUT_Tee_Brand'); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    o = bpy.data.objects.new('OUT_Tee_Brand', me); coll.objects.link(o); o['brand'] = BRAND
    md = o.modifiers.new('Armature', 'ARMATURE'); md.object = rig
    BC.copy_weights_nearest(o, tee, range(len(me.vertices))); return o


def main():
    bpy.ops.wm.open_mainfile(filepath=BC.SRC)
    src = {o.name: o for o in bpy.data.objects}; rig = src['Joe_Rig']; rig.data.pose_position = 'REST'; bpy.context.view_layer.update()
    gc = bpy.data.collections.new('OUTFIT_gym_brand'); bpy.context.scene.collection.children.link(gc)
    tee = BC.dup(src['TShirt'], 'OUT_Tee', gc); tee.parent = None; tee.matrix_world = src['TShirt'].matrix_world.copy()
    nimg = {}
    for m in src['TShirt'].data.materials:
        for n in m.node_tree.nodes:
            if n.bl_idname == 'ShaderNodeTexImage' and n.image: nimg[m.name] = n.image
    for k, m in enumerate(list(tee.data.materials)):
        tee.data.materials[k] = BC.mat_plain(f'LIB_tee_charcoal_{k}', BC.srgb(TEE), 0.8, normal_img=nimg.get(m.name), normal_strength=0.6, sheen=0.15)
    out = f'{BC.OUT}/MC01_tee_gym_brand'; os.makedirs(out, exist_ok=True)
    chest_decal(tee, gc, rig, decal_mat('LIB_brand_tee', brand_png(f'{out}/brand_tee.png', TEXT_W / TEXT_H)))
    for o in list(bpy.data.objects):
        if o.name in src and o.name != 'Joe_Rig': bpy.data.objects.remove(o)
    rig.data.pose_position = 'POSE'
    for o in gc.objects:
        for s in o.material_slots:
            for n in s.material.node_tree.nodes:
                if n.bl_idname == 'ShaderNodeTexImage' and n.image and not n.image.packed_file: n.image.pack()
    p = f'{out}/MC01_tee_gym_brand.blend'
    bpy.data.libraries.write(p, {gc}, path_remap='NONE', fake_user=True, compress=True); os.remove(f'{out}/brand_tee.png'); print('BUILD OK', p)


if __name__ == '__main__':
    main()

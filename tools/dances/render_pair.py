"""Render two characters dancing side by side (dance library proof renders; internal review only).

    python3 -I render_pair.py LEFT.blend LEFT_RIG RIGHT.blend RIGHT_RIG OUT_DIR [--frames 1-158] [--res 1080x960]
        [--gap 0.9] [--samples 16]

Neutral grey studio (same look as the dance QA renders), one static full-body front camera at chest height with
both characters' feet in frame. Each character is appended with its rig and the rig's children and moved
sideways by +-gap/2 through its armature object. Face shape keys are zeroed (neutral face), as in every review
render outside the engine.
"""
import sys, os, math
import bpy
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
LB, LR, RB, RR, OUT = a[:5]
opt = lambda k, d: a[a.index(k) + 1] if k in a else d
f0, f1 = map(int, opt('--frames', '1-158').split('-')); RX, RY = map(int, opt('--res', '1080x960').split('x'))
GAP = float(opt('--gap', '0.9')); SAMPLES = int(opt('--samples', '16'))
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in eng else 'BLENDER_EEVEE_NEXT'; sc.eevee.taa_render_samples = SAMPLES
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.42, 0.40, 0.38, 1)
bpy.ops.mesh.primitive_plane_add(size=14); fl = bpy.context.object
m = bpy.data.materials.new('floor'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (0.62, 0.45, 0.32, 1); fl.data.materials.append(m)
for nm, e, loc in (('key', 700, (-2, -3, 3.5)), ('fill', 300, (3, -2, 2.5)), ('rim', 300, (0, 3, 3))):
    L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, 'AREA')); L.data.energy = e; L.data.size = 2.5; L.location = loc
    L.rotation_euler = (Vector((0, 0, 1)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(L)


def bring(path, rig, dx):
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = [n for n in src.objects]
    objs = [o for o in dst.objects if o]
    R = next(o for o in objs if o.name.startswith(rig))
    keep = [R] + [o for o in objs if o.parent is R]
    for o in keep: sc.collection.objects.link(o)
    R.location.x += dx
    return R


left = bring(LB, LR, -GAP / 2); right = bring(RB, RR, GAP / 2)
for o in bpy.data.objects:
    k = o.data.shape_keys if o.type == 'MESH' else None
    if k:
        if k.animation_data: k.animation_data.action = None
        for kb in k.key_blocks[1:]: kb.value = 0.0
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 50; tgt = Vector((0, 0, 0.88)); cam.location = Vector((0, -3.9, 1.1))
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.resolution_x, sc.render.resolution_y = RX, RY; sc.render.image_settings.file_format = 'PNG'
sc.render.fps = 30
for f in range(f0, f1 + 1):
    p = f'{OUT}/pair_{f:04d}.png'
    if os.path.exists(p) and os.path.getsize(p) > 0: continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
print('RENDERED', f0, f1)

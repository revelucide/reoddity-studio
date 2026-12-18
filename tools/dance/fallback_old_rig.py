"""Fallback check: JOE_DANCE_REF_01 v2 on the OLD rig (MC_01 v3 face candidate, 22 bones, no fingers).
The clip action is linked onto the old rig (finger channels have no bones there and are ignored, so the hands stay
relaxed). Every Joe mesh vertex is compared with the v3.1 render rig on every frame; vertices driven by finger
bones are reported separately. Nothing is saved.

    python3 -I fallback_old_rig.py OLD_RIG.blend CLIP.blend OUT.json
"""
import sys, json
import bpy, numpy as np

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OLD, CLIP, OUT = a[:3]


def verts(path, act_name='JOE_DANCE_REF_01'):
    bpy.ops.wm.open_mainfile(filepath=path)
    arm = bpy.data.objects['Joe_Rig']
    if act_name not in bpy.data.actions:
        with bpy.data.libraries.load(CLIP) as (src, dst): dst.actions = [act_name]
    act = bpy.data.actions[act_name]; ad = arm.animation_data or arm.animation_data_create(); ad.action = act
    if hasattr(ad, 'action_slot') and len(act.slots): ad.action_slot = act.slots[0]
    for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
    meshes = sorted(o.name for o in bpy.data.objects if o.type == 'MESH' and o.find_armature() == arm)
    fing = {}
    for n in meshes:
        o = bpy.data.objects[n]; gi = {g.index for g in o.vertex_groups if g.name[-1].isdigit() and 'Hand' in g.name}
        fing[n] = np.array([any(g.group in gi and g.weight > 0 for g in v.groups) for v in o.data.vertices])
    out = []; dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
    for f in range(1, 159):
        sc.frame_set(f); fr = {}
        for n in meshes:
            e = bpy.data.objects[n].evaluated_get(dg); m = e.to_mesh()
            co = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', co); fr[n] = co.reshape(-1, 3); e.to_mesh_clear()
        out.append(fr)
    return out, fing, sorted(k for k in arm.pose.bones.keys())


new, fing, nb = verts(CLIP)
old, _, ob = verts(OLD)
body, hand = 0.0, 0.0
for fo, fn_ in zip(old, new):
    for n in fo:
        d = np.linalg.norm(fo[n] - fn_[n], axis=1)
        body = max(body, float(d[~fing[n]].max()) if (~fing[n]).any() else 0.0)
        if fing[n].any(): hand = max(hand, float(d[fing[n]].max()))
rep = dict(old_rig=OLD, clip=CLIP, frames=158, old_rig_bones=len(ob), new_rig_bones=len(nb),
           max_vertex_diff_m_not_finger_weighted=round(body, 7), max_vertex_diff_m_finger_weighted=round(hand, 4),
           note='old rig plays the same body motion; hands stay in the relaxed rest pose (finger channels ignored)')
json.dump(rep, open(OUT, 'w'), indent=1); print('FALLBACK', rep)

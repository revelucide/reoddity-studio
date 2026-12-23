"""JOE_IDLE_RELAXED_V2.blend (owner-approved action) -> reoddity_motion/1 JSON for stage6_idle. Reads only.
usage: python3 build_idle_motion.py CLIP.blend RIG_v3_1.blend OUT.json"""
import bpy, sys, json
clip, rig, out = sys.argv[1:4]
bpy.ops.wm.open_mainfile(filepath=rig, use_scripts=False, load_ui=False); sc = bpy.context.scene; arm = bpy.data.objects['Joe_Rig']
with bpy.data.libraries.load(clip) as (a, d): d.actions = ['JOE_IDLE_RELAXED_V2']
act = d.actions[0]; ad = arm.animation_data or arm.animation_data_create()
for t in ad.nla_tracks: t.mute = True
for p in arm.pose.bones: p.rotation_mode = 'QUATERNION'
ad.action = act; ad.action_slot = act.slots[0]; N = int(act.frame_range[1])                # frame N == frame 0 (loop)
B = [b.name for b in sorted(arm.pose.bones, key=lambda b: (len(b.parent_recursive), b.name))]; rot, hips = [], []
for f in range(N):
    sc.frame_set(f); rot.append([[round(x, 6) for x in arm.pose.bones[b].rotation_quaternion] for b in B]); hips.append([round(x, 6) for x in arm.pose.bones['mixamorig:Hips'].location])
json.dump(dict(schema='reoddity_motion/1', id='JOE_IDLE_RELAXED_V2', version='1', fps=30, frames=N, loop=True, skeleton='MC_01 v3.1 (hands): 22 mixamorig body bones + 30 finger bones',
               rotation_mode='QUATERNION (w,x,y,z), pose-bone basis', bones=B, rotation=rot, hips_location=hips), open(out, 'w'), separators=(',', ':')); print('WROTE', N, len(B))

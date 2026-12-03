# Secondary environment test: the office was built from configuration only (same builder, no new code); MC_01 walks a generated,
# collision-checked route through its door to a mark and turns to face the desk. Renders stills with an environment camera.
import bpy, sys, json, math, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import stage5_environment_builder as EB
from mathutils import Vector
TAKE, ENVB, ENVJ, RES, OUT = sys.argv[-5:]
E = json.load(open(ENVJ)); res = json.load(open(RES))
bpy.ops.wm.open_mainfile(filepath=TAKE); sc = bpy.context.scene; arm = bpy.data.objects['Joe_Rig']; arm.animation_data.action = bpy.data.actions['Loco_IK']
with bpy.data.libraries.load(ENVB, link=False) as (src, dst): dst.collections = ['ENV_office']
sc.collection.children.link(dst.collections[0]); EB.apply_lighting(sc, E['lighting'])
cd = bpy.data.cameras.new('c'); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36; co = bpy.data.objects.new('c', cd); sc.collection.objects.link(co); sc.camera = co
VP = (2.3, -2.1, 1.75); shots = []
for t in (0.5, 2.6, 3.6, 4.6, 5.8, 7.4, 9.5):
    f = int(t * 30); sc.frame_set(f); hp = arm.matrix_world @ arm.pose.bones['mixamorig:Hips'].head
    tgt = Vector((hp.x, hp.y, 1.0)); co.location = VP; co.rotation_euler = (tgt - Vector(VP)).to_track_quat('-Z', 'Y').to_euler(); cd.lens = max(16, min(40, 18 * (tgt - Vector(VP)).length / 1.4))
    sc.render.filepath = f'{OUT}/office_f{f:04d}.png'; bpy.ops.render.render(write_still=True); shots.append(dict(t=t, frame=f, hips=[round(hp.x, 3), round(hp.y, 3)]))
json.dump(dict(environment='office (config only)', assets_reused=[a for a in E['asset_resolution'] if 'cache' in a['via']], assets_generated=[a for a in E['asset_resolution'] if 'generated' in a['via']],
               path_status=res['status'], collisions=res['collision_count'], stop_mark_error_m=res['stop_mark_error_m'], final_facing_error_deg=res['final_facing_error_deg'],
               knee_flips=res['checks']['knee_flip_frames'], slip_max_mm=res['checks']['slip_max_mm'], stills=shots), open(f'{OUT}/office_check.json', 'w'), indent=1)
print('OFFICE TEST DONE')

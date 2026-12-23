#!/usr/bin/env python3
"""REO_NPC library characters: files match their recorded sha256, all 20 are rigged and resolve as cast.
With --blender (needs bpy) they are also loaded through stage6_cast.apply_cast.
usage: python3 tests/stage6_cast/test_npc_library.py [--blender]"""
import os, sys, copy, json
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); sys.path.insert(0, os.path.join(R, 's6', 'engine'))
import stage6_cast as C, stage6_scene_assembler as SA
fails = 0
def check(name, ok, info=''):
    global fails; fails += not ok; print(('PASS' if ok else 'FAIL'), name, info)
LIB = C.library(); N = {k: v for k, v in LIB.items() if k.startswith('REO_NPC_')}; ENV = SA.env_json('office')
RIG = [k for k, v in N.items() if v['kind'] == 'character']
check('20 characters in the library', sorted(N) == [f'REO_NPC_{i:02d}' for i in range(1, 21)], len(N))
check('every file matches its sha256', all(os.path.exists(f'{C.LIB}/{v["file"]}') and C.sha(f'{C.LIB}/{v["file"]}') == v['sha256'] for v in N.values()))
check('all 20 are rigged', len(RIG) == 20)
check('all approved by the owner', all(v['status'] == 'approved' and v['approved_by'].startswith('user') for v in N.values()))
plans = {}
for k in N:
    try: plans[k] = C.resolve(dict(cast=[dict(id=k, pos=[2.1, -1.7], heading=-70)]), copy.deepcopy(ENV))['cast'][0]; err = ''
    except C.CastRejected as e: err = str(e)
    check(f'{k} resolves as cast', k in plans, err)
maps = json.load(open(f'{R}/library/motions/dances/library_dances.json'))['bone_maps']
check('bone maps indexed and complete', all(f'bone_maps/{k}.json' in maps and len(json.load(open(f'{R}/library/motions/dances/bone_maps/{k}.json'))['map']) == 52 for k in RIG))
if '--blender' in sys.argv:
    import bpy
    for k in RIG:
        bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
        names, rig, rep = C.apply_cast(plans[k], sc, 120, 30); sc.frame_set(60); bpy.context.view_layer.update()
        ob = bpy.data.objects[k]; e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); z = [(e.matrix_world @ v.co).z for v in e.to_mesh().vertices]
        arm = (rig.pose.bones['mixamorig:LeftForeArm'].tail - rig.pose.bones['mixamorig:LeftArm'].head).normalized()
        check(f'{k} loads, stands on the floor, arms down', len(rig.data.bones) == 52 and abs(min(z)) < 0.012 and abs(max(z) - N[k]['height_m']) < 0.03 and arm.z < -0.8, f'floor {min(z):.4f} top {max(z):.3f} arm.z {arm.z:.2f}')
        hd = rig.pose.bones['mixamorig:Head']; look = (rig.matrix_world @ hd.matrix @ hd.bone.matrix_local.inverted()).to_3x3() @ __import__('mathutils').Vector((0, -1, 0))
        check(f'{k} looks level', abs(look.z) < 0.06, f'{look.z:.3f}')
        mats = {m.name for o in sc.objects if o.type == 'MESH' for m in o.data.materials}
        check(f'{k} materials LIB_, textures packed, no lights', all(m.startswith('LIB_') for m in mats) and all(i.packed_file for i in bpy.data.images if i.source == 'FILE') and not any(o.type == 'LIGHT' for o in sc.objects))
print('ALL PASS' if not fails else f'{fails} FAILED'); sys.exit(1 if fails else 0)

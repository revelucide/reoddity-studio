import bpy, sys, numpy as np
sys.path.insert(0, '/home/claude/work/s2'); sys.path.insert(0, '/home/claude/work/stage1_approved')
import s2_rig
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath='/home/claude/work/MC01_v3/MC01_v3_Joe_rigged.glb')
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
o = [m for m in bpy.data.objects if m.type == 'MESH' and 'mixamorig:RightHand' in m.vertex_groups][0]; print('hand mesh', o.name)
gi = o.vertex_groups['mixamorig:RightHand'].index
ids = [v.index for v in o.data.vertices if any(g.group == gi and g.weight > 0.9 for g in v.groups)]
def W():
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); c = np.array([e.matrix_world @ e.data.vertices[i].co for i in ids]); return c
def palm():
    c = W(); c0 = c - c.mean(0); u, s, vt = np.linalg.svd(c0, full_matrices=False); return vt[2], vt[0]
for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
bpy.context.view_layer.update(); n0, d0 = palm(); print('rest normal', n0.round(2), 'long', d0.round(2))
# choose palm sign: at rest palms face down (-Z)
sgn = -1 if n0[2] > 0 else 1
hb = arm.pose.bones['mixamorig:RightHand']
def palm_dir():
    # rotate the rest normal (signed down) by the hand's world rotation delta
    R = (arm.matrix_world.to_3x3() @ hb.matrix.to_3x3() @ arm.data.bones[hb.name].matrix_local.to_3x3().inverted())
    import mathutils; return np.array(R @ mathutils.Vector(n0 * sgn))
R = s2_rig.Rig(arm)
for name, d in [('sup+45', {('RightForeArm', 'sup'): 45}), ('sup+60', {('RightForeArm', 'sup'): 60}), ('sup60+ext-15', {('RightForeArm', 'sup'): 60, ('RightHand','ext'):-15}),('sup60+ext+15', {('RightForeArm', 'sup'): 60, ('RightHand','ext'):15}),('sup60+dev20', {('RightForeArm', 'sup'): 60, ('RightHand','dev'):20}),('sup60+side30', {('RightForeArm', 'sup'): 60, ('RightArm','side'):30}),('carry', {}), ('bend80', {}), ('sup+30', {('RightForeArm', 'sup'): 30}), ('sup-30', {('RightForeArm', 'sup'): -30}),
                ('ext+15', {('RightHand', 'ext'): 15}), ('dev+20', {('RightHand', 'dev'): 20}), ('side25+sup30', {('RightArm', 'side'): 25, ('RightForeArm', 'sup'): 30})]:
    a = {} if name == 'carry' else {('RightForeArm', 'bend'): 80, ('RightArm', 'side'): 15, **d}
    R.pose_upper(dict(arms=a, rot={})); bpy.context.view_layer.update()
    p = palm_dir(); print(f'{name:14} palm faces (x=char L, y=back, z=up) {p.round(2)}')

# arm-skin strain vs BIND pose (true undeformed mesh) for twist values
A=bpy.data.objects['Arms']; e=np.array([v for ed in A.data.edges for v in ed.vertices]).reshape(-1,2)
def wc():
    dg=bpy.context.evaluated_depsgraph_get(); ev=A.evaluated_get(dg); c=np.empty(len(ev.data.vertices)*3); ev.data.vertices.foreach_get('co',c); return c.reshape(-1,3)
for pb in arm.pose.bones: pb.rotation_quaternion=(1,0,0,0)
bpy.context.view_layer.update(); c0=wc(); L0=np.linalg.norm(c0[e[:,0]]-c0[e[:,1]],axis=1); k=L0>5e-4
for sv in (-30,0,30,45,60,75):
    R.pose_upper(dict(arms={('RightForeArm','bend'):80,('RightForeArm','sup'):sv,('LeftForeArm','bend'):80,('LeftForeArm','sup'):sv},rot={})); bpy.context.view_layer.update()
    c=wc(); L=np.linalg.norm(c[e[:,0]]-c[e[:,1]],axis=1)[k]/L0[k]; print('sup',sv,'strained>30% vs bind:',int((abs(L-1)>0.3).sum()),' stretched>30%:',int((L>1.3).sum()))

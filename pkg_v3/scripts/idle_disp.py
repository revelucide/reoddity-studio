import bpy, sys, numpy as np
A, B = sys.argv[-2:]
def get(fn, frames):
    bpy.ops.wm.open_mainfile(filepath=fn); a=bpy.data.objects['Joe_Rig']; a.animation_data.action=bpy.data.actions['Loco_IK']; sc=bpy.context.scene; S=bpy.data.objects['TShirt']; out={}
    for f in frames:
        sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); ev=S.evaluated_get(dg); c=np.empty(len(ev.data.vertices)*3); ev.data.vertices.foreach_get('co',c); M=np.array(ev.matrix_world); out[f]=c.reshape(-1,3)@M[:3,:3].T+M[:3,3]
    a.data.pose_position='REST'; bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); ev=S.evaluated_get(dg); c=np.empty(len(ev.data.vertices)*3); ev.data.vertices.foreach_get('co',c); M=np.array(ev.matrix_world); out['rest']=c.reshape(-1,3)@M[:3,:3].T+M[:3,3]
    return out
fr=[15,430,520,104,162,298]
X=get(A,fr); Y=get(B,fr)
for f in ['rest']+fr:
    d=np.linalg.norm(X[f]-Y[f],axis=1)*1000
    print(f'frame {f}: shirt vertex shift v3 vs v2  max {d.max():5.1f} mm  p99 {np.percentile(d,99):5.1f} mm  verts >3mm: {(d>3).sum()}')

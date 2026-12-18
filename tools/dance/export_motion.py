"""Write the library motion file (plain JSON, deterministic) from the retarget output.
usage: python export_motion.py RETARGET.npz OUT.json CLIP_ID"""
import sys, json, numpy as np
d = np.load(sys.argv[1]); cid = sys.argv[3]
Q = np.round(d['quat'], 6); L = np.round(d['hips_loc'], 6); order = ['mixamorig:' + b for b in d['order']]
m = dict(schema='reoddity_motion/1', id=cid, fps=30, frames=int(Q.shape[0]), skeleton='MC_01 v3 (22 mixamorig bones, unchanged)',
         rotation_mode='QUATERNION (w,x,y,z), pose-bone basis', bones=order,
         rotation=[[list(map(float, q)) for q in f] for f in Q], hips_location=[list(map(float, l)) for l in L],
         contacts=dict(left_planted=[bool(x) for x in d['plantL']], right_planted=[bool(x) for x in d['plantR']]))
json.dump(m, open(sys.argv[2], 'w'), separators=(',', ':'))
print('wrote', sys.argv[2])

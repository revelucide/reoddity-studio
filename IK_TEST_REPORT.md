# Joe - foot-lock IK test (walk frames 270-389)

Asset untouched: mesh, weights, materials byte-identical to approved Joe_rigged.glb (v2): True
glTF validator: 0 errors (warnings = tangents generated at runtime, same as approved GLB)

| Metric | FK walk | IK foot-lock |
|---|---|---|
| Planted-foot slip, mean mm/frame | 1.31 | 0.26 |
| Planted-foot slip, p95 mm/frame | 1.65 | 0.6 |
| Planted-foot slip, worst mm/frame | 63.32 | 1.09 |
| Total stance drift L / R mm | 31.0 / 119.8 | 14.1 / 15.3 |
| Ground penetration mm | -0.0 | -0.06 |
| Knee angle range deg | [115.9, 170.7] | [115.9, 170.7] |
| Fastest knee change deg/frame | 9.85 | 13.48 (frame 277, walk start only; steady cycles 9.41 = FK) |
| Knee flips | 0 | 0 |

IK setup: Blender IK constraint, chain 2 (UpLeg+Leg), no stretch, per-frame pole target 0.6 m in front of knee,
pole angle auto-solved L -90.5 / R -88.5 deg, max reach error 0.0 mm.
Contact: shoe verts under 4 mm; each touching vertex pinned where it lands (keeps heel-to-toe roll); stance 66/120 frames per foot.
Foot keeps its FK world rotation. Correction eased out over 4 frames after lift-off. Baked to plain keys (glTF has no IK).
Max correction applied: L 11.9 mm, R 100.9 mm (R peak is the stand-to-walk transition).

Corrected v1 rig-test numbers (scale leak in the v1 test script fixed): see rig_report.json

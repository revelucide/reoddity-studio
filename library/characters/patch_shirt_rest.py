"""Office shirt crease fix (owner, 2026-12-20 23:26 UTC: shirt "looks like its waving" when Joe walks).
The O16 crease noise read TexCoord Object, which on an armature-deformed mesh follows the deformed position, so the pattern
slid through the cloth. This reads the same coordinates at rest pose instead (rest_position attribute, stored before the
Armature modifier), so creases stay on the fabric. Same scale, distortion, bump strength and colour darkening.
Only LIB_shirt_white and the objects that use it change. Usage:
  python3 -I library/characters/patch_shirt_rest.py IN.blend OUT.blend"""
import sys, bpy
src, out = sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=src)
m = bpy.data.materials['LIB_shirt_white']; nt = m.node_tree
tc = [n for n in nt.nodes if n.type == 'TEX_COORD']; assert len(tc) == 1, tc
links = [l for l in nt.links if l.from_node == tc[0] and l.from_socket.name == 'Object']; assert len(links) == 1
dst = links[0].to_socket
at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'GEOMETRY'; at.attribute_name = 'rest_position'; at.location = tc[0].location
nt.links.remove(links[0]); nt.links.new(at.outputs['Vector'], dst); nt.nodes.remove(tc[0])
objs = [o for o in bpy.data.objects if o.type == 'MESH' and any(s and s.name == 'LIB_shirt_white' for s in o.data.materials)]
for o in objs: o.add_rest_position_attribute = True
print('patched', [o.name for o in objs])
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)

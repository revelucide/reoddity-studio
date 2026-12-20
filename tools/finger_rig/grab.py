"""Finger contact solver for MC_01 v3.1 (hands): close each finger on a prop until it touches, without passing through.

For each finger, joint by joint (proximal -> distal), the flexion is raised from the start pose towards the pose's maximum
while every skin vertex that follows that joint stays at least MARGIN outside the prop (signed distance from a BVH of the
prop's evaluated meshes). The result is a dict {bone: quaternion}. Used by the grip tests; runs inside Blender (bpy).
"""
import math
import bpy, numpy as np
from mathutils import Quaternion, Euler, Vector
from mathutils.bvhtree import BVHTree

MARGIN = 0.0015


def prop_bvh(objs):
    dg = bpy.context.evaluated_depsgraph_get(); V, F = [], []
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh(); off = len(V)
        V += [tuple(o.matrix_world @ v.co) for v in me.vertices]; F += [tuple(off + i for i in p.vertices) for p in me.polygons]
        e.to_mesh_clear()
    bvh = BVHTree.FromPolygons(V, F)
    far = Vector(np.array(V).max(0)) + Vector((1.0, 1.0, 1.0))          # a point surely outside: normals must face it
    loc, nrm, _, _ = bvh.find_nearest(far)
    if (far - loc).dot(nrm) < 0: bvh = BVHTree.FromPolygons(V, [tuple(reversed(f)) for f in F])   # props built with inward normals
    return bvh


def inside(bvh, p):
    """ray parity: odd number of surface crossings along a fixed ray = inside a closed mesh."""
    n, o, d = 0, Vector(p), Vector((0.0123, 0.0071, 1.0)).normalized()
    for _ in range(30):
        loc, _, _, _ = bvh.ray_cast(o, d)
        if loc is None: break
        n += 1; o = loc + d * 1e-5
    return n % 2 == 1


def sdist(bvh, w):
    """signed distance (m) to the prop surface: negative only when the normal side and the ray parity both say inside."""
    loc, nrm, _, d = bvh.find_nearest(w)
    if loc is None: return 1e9
    if (w - loc).dot(nrm) < 0 and inside(bvh, w): return -d
    return d


def follower_verts(arms, bones):
    """Arms vertices whose summed weight on the listed bones is > 0.5."""
    gi = {g.index: g.name for g in arms.vertex_groups}; out = []
    for v in arms.data.vertices:
        if sum(g.weight for g in v.groups if gi[g.group] in bones) > 0.5: out.append(v.index)
    return np.array(out)


def signed_min(arms, idx, bvh):
    dg = bpy.context.evaluated_depsgraph_get(); e = arms.evaluated_get(dg); me = e.to_mesh()
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); e.to_mesh_clear()
    co = co.reshape(-1, 3)[idx]; M = arms.matrix_world; best = 1e9
    for p in co: best = min(best, sdist(bvh, M @ Vector(p)))
    return best


def close_on(arm, arms, side, bvh, start, maximum, fingers=('Thumb', 'Index', 'Middle', 'Ring', 'Pinky'), margin=MARGIN, iters=9):
    """start/maximum: {finger: [(x,y,z) deg x3]} bone-local euler XZY (left-hand convention already resolved for this side).
    Joint j is opened to its start angle, then the largest flexion in [start, max] with clearance >= margin is kept."""
    out, report = {}, {}
    for f in fingers:
        names = [f'mixamorig:{side}Hand{f}{i}' for i in (1, 2, 3)]
        for i, n in enumerate(names):
            arm.pose.bones[n].rotation_quaternion = Euler([math.radians(a) for a in start[f][i]], 'XZY').to_quaternion()
        for j, n in enumerate(names):
            idx = follower_verts(arms, set(names[j:]))
            s = list(start[f][j]); m = list(maximum[f][j]); pb = arm.pose.bones[n]
            def setx(t):
                e = [s[k] + (m[k] - s[k]) * t for k in range(3)]
                pb.rotation_quaternion = Euler([math.radians(a) for a in e], 'XZY').to_quaternion(); bpy.context.view_layer.update()
            setx(0.0)
            if signed_min(arms, idx, bvh) < margin:      # already touching at the start angle: keep it
                report[n] = (0.0, None); continue
            lo, hi = 0.0, 1.0; setx(1.0)
            if signed_min(arms, idx, bvh) >= margin: lo = 1.0
            else:
                for _ in range(iters):
                    mid = (lo + hi) / 2; setx(mid)
                    if signed_min(arms, idx, bvh) >= margin: lo = mid
                    else: hi = mid
            setx(lo); report[n] = (round(lo, 3), round(signed_min(arms, idx, bvh) * 1000, 2))
            out[n] = list(pb.rotation_quaternion)
    return out, report


def contact_report(arms, bvh, side):
    """min signed distance (mm) of each finger's skin to the prop, and how many of its vertices touch (<= 3 mm)."""
    rep = {}
    for f in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky'):
        idx = follower_verts(arms, {f'mixamorig:{side}Hand{f}{i}' for i in (1, 2, 3)})
        dg = bpy.context.evaluated_depsgraph_get(); e = arms.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); e.to_mesh_clear()
        co = co.reshape(-1, 3)[idx]; M = arms.matrix_world; ds = []
        for p in co: ds.append(sdist(bvh, M @ Vector(p)))
        ds = np.array(ds); rep[f] = dict(min_mm=round(float(ds.min()) * 1000, 2), touching=int((ds < 0.003).sum()))
    return rep

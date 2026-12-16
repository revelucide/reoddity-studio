# MC_01 Stage 6: foreground occlusion check. A ray grid from the scene camera finds any object (other than Joe) closer than NEAR_M that
# covers more than MAX_FRAC of the frame. Measured in Blender at compile time (compile_scene), judged in scene QC (stage6_qc.qc_scene).
# Added 2026-12-16 after EP001's establishing cameras sat 0.4 m behind the office bookshelf (~23 % of the frame).
NEAR_M = 1.0          # an object nearer than this to the lens is a foreground blocker
MAX_FRAC = 0.05       # more than this share of the frame covered by one blocker fails
GRID = (27, 48)       # rays across x, y (9:16)
import re
STRUCTURE = re.compile(r'(^|_)(wall|wallpaint|floor|ceiling|baseboard|skirting)', re.I)   # the room shell (Warm Studio: wallpaint_S0,
                      # S51_ceiling, ...) is the set's edge, not a foreground blocker: a corner camera legitimately sees a wall close by
def is_structure(name): return bool(STRUCTURE.search(name))
def sample_frames(shots, fps, nframes):
    """first, middle and last frame of every shot (moves like establishing pans change the view inside a shot)."""
    out = {}
    for s in shots:
        a = int(round(s['start'] * fps)); b = min(nframes - 1, max(a, int(round(s['end'] * fps)) - 1))
        for f in sorted({a, (a + b) // 2, b}): out.setdefault(f, s['id'])
    return out
def measure(sc, cam_obj, frames, exclude, near=NEAR_M, grid=GRID):
    """Blender side. frames: {frame: shot_id}. exclude: object names to ignore (Joe). Returns per sampled frame the share of rays
    that hit each object within `near` metres."""
    import bpy
    from mathutils import Vector
    nx, ny = grid; res = []
    for f, shot in sorted(frames.items()):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); M = cam_obj.matrix_world
        fr = [Vector(v) for v in cam_obj.data.view_frame(scene=sc)]            # camera-space frame corners: TR, BR, BL, TL
        tr, br, bl, tl = fr; o = M.translation; hits = {}
        for j in range(ny):
            v = (j + 0.5) / ny
            for i in range(nx):
                u = (i + 0.5) / nx
                p = tl + (tr - tl) * u + (bl - tl) * v                         # point on the frame plane (camera space)
                d = (M.to_3x3() @ p).normalized()
                ok, loc, nor, idx, ob, mat = sc.ray_cast(dg, o, d, distance=near)
                if ok and ob is not None and ob.name not in exclude and not (ob.parent and ob.parent.name in exclude) and not is_structure(ob.name):
                    hits[ob.name] = hits.get(ob.name, 0) + 1
        res.append(dict(frame=f, shot=shot, near_m=near, blockers={k: round(n / (nx * ny), 4) for k, n in sorted(hits.items())}))
    return res
def verdict(samples, max_frac=MAX_FRAC):
    bad = [dict(frame=s['frame'], shot=s['shot'], object=k, frac=v) for s in samples for k, v in s['blockers'].items() if v > max_frac]
    return dict(near_m=NEAR_M, max_frac=max_frac, sampled_frames=len(samples), blocked=bad, PASS=not bad)

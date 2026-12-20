# MC_01 Stage 6: wide-lens and foreground-structure gate (owner QC decision O4, 2026-12-17, after EP001 preview v4).
# Preview v4's three establishing wides came out at 2.4-3.3 mm: the frozen Stage 5 set fit dollies a camera that would sit outside
# the room in towards the subject and scales the focal length by the same factor, so the framing is kept but the perspective
# turns fisheye, walls and door frames fill the foreground and Joe becomes a speck.
# Two checks per sampled frame of every shot, measured in Blender at compile time, judged in scene QC:
#   1. lens floor: 35 mm-equivalent focal length >= LENS_FLOOR_MM (the widest owner-accepted wide, EP001 84.0 s, is 12 mm)
#   2. foreground structure: share of the frame whose first hit is set geometry (walls, door frames, ceiling, props; not the floor,
#      not the characters) nearer than FG_REL x the distance to the subject must stay <= FG_MAX_FRAC.
LENS_FLOOR_MM = 12.0
FG_REL = 0.5          # "foreground" = closer than half the camera-to-subject distance
FG_MAX_FRAC = 0.35    # more than this share of the frame filled by foreground set geometry fails (owner-accepted EP001 84.0 s wide: 0.29)
FLOOR_NZ = 0.7        # hits on surfaces facing up this much are floor, not a blocker
GRID = (27, 48)


def lens_equiv(cam_data):
    return cam_data.lens * 36.0 / (cam_data.sensor_width or 36.0)


def sample_frames(shots, fps, nframes, inserts=()):
    """first, middle and last frame of every character shot; frames inside a kept prop insert are left out (an insert is
    about the prop, and the occlusion gate already judges it)."""
    import stage6_occlusion as OCC
    ins = [(i['frames'][0], i['frames'][1]) for i in inserts if i.get('kept') and i.get('frames')]
    return {f: s for f, s in OCC.sample_frames(shots, fps, nframes).items() if not any(a <= f <= b for a, b in ins)}


def measure(sc, cam_obj, frames, chars, subject_fn, grid=GRID):
    """Blender side. frames: {frame: shot_id}; chars: names of character objects (rigs and meshes) to ignore;
    subject_fn(frame) -> world point the shot is about (Joe's hips for character shots, the anchor for inserts)."""
    import bpy
    from mathutils import Vector
    nx, ny = grid; out = []
    for f, shot in sorted(frames.items()):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); M = cam_obj.matrix_world; o = M.translation
        subj = subject_fn(f); dist = (subj - o).length if subj is not None else None
        near = FG_REL * dist if dist else 0.0
        tr, br, bl, tl = [Vector(v) for v in cam_obj.data.view_frame(scene=sc)]; fg = 0; who = {}
        for j in range(ny):
            for i in range(nx):
                p = tl + (tr - tl) * ((i + 0.5) / nx) + (bl - tl) * ((j + 0.5) / ny); d = (M.to_3x3() @ p).normalized()
                ok, loc, nor, idx, ob, mat = sc.ray_cast(dg, o, d, distance=near) if near > 0 else (False,) * 6
                if not ok or ob is None: continue
                if ob.name in chars or (ob.parent and ob.parent.name in chars): continue
                if nor.z > FLOOR_NZ: continue
                fg += 1; who[ob.name] = who.get(ob.name, 0) + 1
        out.append(dict(frame=f, shot=shot, lens_mm=round(lens_equiv(cam_obj.data), 2), subject_dist_m=round(dist, 3) if dist else None,
                        fg_frac=round(fg / (nx * ny), 4), fg_top={k: round(v / (nx * ny), 4) for k, v in sorted(who.items(), key=lambda kv: -kv[1])[:3]}))
    return out


def verdict(samples, floor=LENS_FLOOR_MM, max_frac=FG_MAX_FRAC):
    wide = [dict(frame=s['frame'], shot=s['shot'], lens_mm=s['lens_mm']) for s in samples if s['lens_mm'] < floor - 1e-6]
    fg = [dict(frame=s['frame'], shot=s['shot'], fg_frac=s['fg_frac'], top=s['fg_top']) for s in samples if s['fg_frac'] > max_frac]
    return dict(lens_floor_mm=floor, fg_rel=FG_REL, fg_max_frac=max_frac, sampled_frames=len(samples), too_wide=wide, foreground=fg,
                PASS=not wide and not fg)

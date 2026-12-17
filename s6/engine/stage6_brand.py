"""Stage 6 brand visibility (owner decision O10, 2026-12-17): REPORT ONLY, never fails a scene or a preview.
The channel mark REODDITY is printed in-world on library assets; every printed mark is an object carrying the custom
property 'brand' (built by library/props/build_props.py and library/characters/build_gym_tee.py). For one frame per shot
(its middle) this reports which marks show and on what, and whether any shown mark sits under the caption box or over
Joe's face band (the rule says never). A mark shows when its centre is in frame, its printed side faces the camera and the
first surface on the line from the camera to it is the mark itself."""
import math
import stage6_framing as FRAME
import stage6_caption_safe as CSAFE

FACE_HALF_W = 0.10      # m either side of the head point: Joe's face band width for the on-face check


def _marks(bpy):
    return [o for o in bpy.data.objects if o.type == 'MESH' and o.get('brand') and not o.hide_render]


def measure(sc, cams, states, shots, fps, NF, box):
    import bpy
    from mathutils import Vector
    dg = bpy.context.evaluated_depsgraph_get(); out = []; marks = _marks(bpy)
    if not marks: return dict(marks=0, shots=[], shots_with_mark=0, under_caption=[], on_face=[], note='no printed mark in this scene')
    for s in shots:
        f = min(NF - 1, max(0, int(round((s['start'] + s['end']) / 2 * fps)))); sc.frame_set(f); dg.update(); c = cams[f]; seen = []
        for o in marks:
            e = o.evaluated_get(dg); me = e.to_mesh(); M = e.matrix_world
            P = [M @ v.co for v in me.vertices]; ctr = sum(P, Vector()) / len(P)
            nrm = sum(((M.to_3x3() @ p.normal) for p in me.polygons), Vector()).normalized(); e.to_mesh_clear()
            q = FRAME._proj(c, ctr)
            if not q or not FRAME._inside(q): continue
            cam = Vector(c['loc']); to_cam = (cam - ctr).normalized()
            if nrm.dot(to_cam) < 0.15: continue
            d = (ctr - cam).length; hit, loc, _, _, ob, _ = sc.ray_cast(dg, cam, (ctr - cam).normalized(), distance=d + 0.01)
            if hit and ob is not None and ob.name != o.name and (loc - cam).length < d - 0.01: continue
            Q = [FRAME._proj(c, p) for p in P]; Q = [x for x in Q if x]
            ys = [x[1] for x in Q]; xs = [x[0] for x in Q]
            under = bool(box) and min(ys) < box['top'] and max(ys) > box['bottom']
            b = CSAFE.band(c, states[f]); h = FRAME._proj(c, states[f]['head'])
            face = False
            if b and h:
                hw = FACE_HALF_W * (c['lens'] / (FRAME.SENSOR_H / 2)) / h[2]
                face = min(ys) < b[1] and max(ys) > b[0] and min(xs) < h[0] + hw and max(xs) > h[0] - hw and d > h[2] - 0.05
            seen.append(dict(object=o.name, frame_h=round(max(ys) - min(ys), 4), under_caption=under, on_face=face))
        out.append(dict(shot=s.get('_directed_id', s.get('id')), frame=f, marks=seen))
    return dict(marks=len(marks), shots=out, shots_with_mark=sum(1 for x in out if x['marks']),
                under_caption=[(x['shot'], m['object']) for x in out for m in x['marks'] if m['under_caption']],
                on_face=[(x['shot'], m['object']) for x in out for m in x['marks'] if m['on_face']],
                caption_box='measured' if box else 'not set (captions.safe_tilt off): under-caption not checked')


def line(rep):
    """one QC line: report only."""
    if not rep or not rep.get('marks'): return 'brand: no printed mark in this scene'
    on = sorted({m['object'] for s in rep['shots'] for m in s['marks']})
    return (f"brand: mark visible in {rep['shots_with_mark']}/{len(rep['shots'])} shots on {on or 'nothing'}; "
            f"under captions {rep['under_caption'] or 'never'}; on a face {rep['on_face'] or 'never'}")

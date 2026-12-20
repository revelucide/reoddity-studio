"""Shared helpers for the studio dance library (library/motions/dances/, format reoddity_dance/1).

Canonical frame: metres, Z up, the character faces -Y, its left is +X. Rotations are world-space deltas from the
rest pose, D = R_pose_world @ R_rest_world^-1, per canonical bone (see STUDIO/DOCUMENTATION/DANCE_LIBRARY.md).
"""
import json, math
from mathutils import Matrix, Quaternion, Vector

CANONICAL = (['hips', 'spine', 'chest', 'upper_chest', 'neck', 'head']
             + [f'{s}_{b}' for s in ('left', 'right') for b in
                ['shoulder', 'upper_arm', 'lower_arm', 'hand']
                + [f'{f}_{i}' for f in ('thumb', 'index', 'middle', 'ring', 'little') for i in (1, 2, 3)]
                + ['upper_leg', 'lower_leg', 'foot', 'toes']])
FINGERS = [c for c in CANONICAL if any(f in c for f in ('thumb', 'index', 'middle', 'ring', 'little'))]


def load(p): return json.load(open(p))


def facing_matrix(facing):
    """Rotation from the rig's own frame into the canonical frame (canonical faces -Y)."""
    return {'-Y': Matrix.Identity(3), '+Y': Matrix.Rotation(math.pi, 3, 'Z'),
            '+X': Matrix.Rotation(-math.pi / 2, 3, 'Z'), '-X': Matrix.Rotation(math.pi / 2, 3, 'Z')}[facing]


def ordered_bones(arm):
    """Pose bones parents-first."""
    depth = lambda b: 0 if b.parent is None else 1 + depth(b.parent)
    return sorted(arm.pose.bones, key=lambda pb: depth(pb.bone))


def swing(a, b):
    """Shortest rotation taking unit vector a onto unit vector b (3x3)."""
    a, b = Vector(a).normalized(), Vector(b).normalized()
    return a.rotation_difference(b).to_matrix()

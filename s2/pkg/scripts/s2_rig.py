# Blender-side helpers for Stage 2. reset()/arm_carry() reproduce the approved ub_build.py carry pose exactly (same steps, same values).
import bpy, math
from mathutils import Matrix, Vector
import s2_lib as S
from ub_lib import P, ARM_DOWN, apply_rotations

class Rig:
    def __init__(self, arm):
        self.arm = arm; self.PB = arm.pose.bones; self.MW = arm.matrix_world
        for pb in self.PB: pb.rotation_mode = 'QUATERNION'
        self.reset(); self.arm_carry(); bpy.context.view_layer.update()
        self.carry_q = {s + b: self.PB[P + s + b].rotation_quaternion.copy() for s in ('Left', 'Right') for b in ('Arm', 'ForeArm', 'Hand')}
        self.axes = S.arm_frames(arm, self.carry_q)
    def reset(self):
        for pb in self.PB: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
    def arm_carry(self):
        PB, MW = self.PB, self.MW
        for b, ax, d in (('LeftForeArm', 'TWIST', 60), ('RightForeArm', 'TWIST', -60), ('LeftArm', 'Y', ARM_DOWN), ('RightArm', 'Y', -ARM_DOWN),
                         ('LeftForeArm', 'X', -12), ('RightForeArm', 'X', -12)):
            bpy.context.view_layer.update(); pb = PB[P + b]; h = MW @ pb.head
            axis = (MW.to_3x3() @ (pb.tail - pb.head)).normalized() if ax == 'TWIST' else ax
            R = Matrix.Translation(h) @ Matrix.Rotation(math.radians(d), 4, axis) @ Matrix.Translation(-h)
            m = MW.inverted() @ R @ MW @ pb.matrix; pb.matrix = Matrix.LocRotScale(m.translation, m.to_quaternion(), (1, 1, 1))
    def pose_upper(self, fr, heading=0.0):
        """stance: full reset from the reference state every frame (no accumulation)."""
        self.reset(); S.apply_arms(self.arm, self.carry_q, self.axes, fr['arms']); bpy.context.view_layer.update()
        apply_rotations(self.arm, fr['rot'], heading)

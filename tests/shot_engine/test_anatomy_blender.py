"""Shot engine anatomy checks on the approved Joe rig: a healthy pose passes, each planted fault is found, and snug() closes a hand on a phone."""
import math, os, sys
R = os.path.abspath(f'{os.path.dirname(__file__)}/../..'); sys.path.insert(0, f'{R}/s6/shot_engine')
import kit; from kit import *; import anatomy as AN; from snug import snug
bad = []
def check(n, ok, x=''): print('PASS' if ok else 'FAIL', n, '' if ok else x); ok or bad.append(n)
kit.start(); area('key', (-1, -2, 2.5), (0, 0, 1.2), 60, 1); fl = box('floorslab', (4, 4, .05), mat('fl', '#cccccc'), (0, 0, -.025)); J = joe('casual'); PH = box('phone', (.075, .009, .155), mat('ph', '#222222'), (0, 0, 0), .003); kit.setup(270, 1); S = bpy.context.scene
def look(fn, frames=(0,), cam_=((0, -2.6, 1.1), (0, 0, .92), 85), caps=None):
    A = AN.Inspector(S, [AN.Body('Joe', J.rig, J.meshes)], captions=caps); A.begin()
    for f in frames: J.reset(); J.place(0, 0); PH.location = (1.5, 1.5, .5); fn(f); J.apply(); cam(*cam_); bpy.context.view_layer.update(); A.pose_frame(f); A.look_frame(f)
    return A.report()
kinds = lambda r, l='FAIL': {x['kind'] for x in r if x['level'] == l}
def idle(f): J.plant()
near = ((-.1, -1.3, 1.25), (-.2, 0, 1.2), 50)
r = look(idle); check('relaxed Joe has no FAIL', not kinds(r), r); check('and stands on the floor', 'both feet off the ground' not in kinds(r, 'LOOK'), r)
def wrist(f): J.plant(); J.arm('R', (-.25, -.35, 1.2), fwd=(.2, 1, .1), palm=(0, 0, -1))
kit.FIT = 0; r = look(wrist, cam_=near); check('a wrist folded back is found', 'wrist bent too far' in kinds(r), r)
def finger(f): J.plant(); J.arm('R', (-.25, -.35, 1.2), fwd=(0, -.4, 1), palm=(0, -1, 0)); J.fingers('R', -1.1)
check('fingers bent backwards are found', any(k.startswith('finger bends') for k in kinds(look(finger, cam_=near))))
def knee(f): J.plant(); J.turn('Lshin', pitch=-45)
check('a knee bent the wrong way is found', 'knee bends backwards' in kinds(look(knee)), look(knee))
def up(f): J.plant(); J.loc.z = .25
check('floating feet are found', 'both feet off the ground' in kinds(look(up), 'LOOK'), look(up))
def jump(f): J.plant(); J.arm('R', (-.35, -.3, 1.1 if f < 5 else 1.55), fwd=(0, -1, .2), palm=(0, 0, -1))
check('a one-frame jump is found', 'body part jumps in one frame' in kinds(look(jump, range(10)), 'LOOK'))
HP = Vector((-.16, -.36, 1.20)); FW, PM = Vector((.45, .1, 1)).normalized(), Vector((.05, -1, .1)).normalized(); hold_cam = ((-.1, -1.1, 1.25), (-.12, 0, 1.22), 50)
def held(gap, close):
    def fn(f):
        J.plant(); d = Vector((.02 * f, 0, 0)); J.arm('R', HP + d, elbow=(.7, .2, -1), fwd=FW, palm=PM); q = J.palm_point('R', .085, .0) + PM * gap; z = (FW - PM * FW.dot(PM)).normalized(); x = z.cross(-PM).normalized() * -1; PH.rotation_mode = 'QUATERNION'; PH.rotation_quaternion = Matrix((PM.cross(z), PM, z)).transposed().to_quaternion(); PH.location = q; J.fingers('R', .15)
        if close: held.gaps = snug(J, 'R', [PH], palm=.016)
    return fn
kit.FIT = 60; r = look(held(.03, True), (0, 1, 2), hold_cam); check('snug: at least four fingers reach the phone', sum(abs(g) < .004 for g in held.gaps.values()) >= 4, held.gaps); check('a phone held by snug passes', 'hand does not hold what it carries' not in kinds(r) | kinds(r, 'LOOK'), r)
r = look(held(.065, False), (0, 1, 2), hold_cam); check('a phone hanging in front of the hand is found', 'hand does not hold what it carries' in kinds(r), r)
r = look(held(.0, False), (0, 1, 2), hold_cam); check('a phone through the hand is found', kinds(r) & {'finger or arm bone passes through an object', 'hand goes through an object'}, r)
import holds
def one_hand(f):
    J.plant(); n = Vector((0, .55, .7)).normalized(); y = -n; z = Vector((0, 0, 1)); z = (z - y * z.dot(y)).normalized(); m = Matrix((y.cross(z), y, z)).transposed().to_4x4(); m.translation = Vector((-.06, -.36 - .005 * f, 1.25)); holds.phone(J, 'R', PH, m)
r = look(one_hand, (0, 1, 2), hold_cam); check('the ready-made phone hold passes', not kinds(r), r)
face = J.eye(); r = look(idle, caps=[(0, 9, [0, 0, 1, .5])]); check('a caption over the face is found', 'caption over a face' in kinds(r), r)
J.reset(); J.place(0, 0); J.arm('L', (.25, -.35, 1.1), fwd=(0, -1, 0), palm=(1, 0, 0)); H = J.mw('Lhand').copy(); t0 = abs(J.wrist('L')[1]); J.share_twist('L'); d = max(abs(a) for row in (J.mw('Lhand') - H) for a in row); check('sharing the twist never moves the hand', d < 1e-3 and abs(J.wrist('L')[1]) <= t0 + 1e-3, (d, t0, J.wrist('L')))
print('FAILED' if bad else 'ALL PASS', bad); sys.exit(bool(bad))

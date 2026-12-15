"""V3 model-space motion. +X forward, Z up. One sample per frame."""
from math import acos, atan2, cos, degrees, hypot, pi, sin
from mathutils import Quaternion, Vector
from .phase6 import rot

MOVES = ("curl", "hammer", "kickback", "front_raise", "floor_press", "rdl",
         "reverse_lunge", "calf_raise", "bird_dog", "march")
ALTERNATE = ("reverse_lunge", "bird_dog", "march")


def pitch(a):
    return rot("Y", a)


def legs(a, b):
    return pitch(a) @ Vector((.067, 0, -.4)) + pitch(b) @ Vector((-.037, 0, -.4))


def solve(x, z):
    # Sagittal two-link IK, knee forward.
    a, b = hypot(.067, .4), hypot(.037, .4)
    d = hypot(x, z)
    if d > a+b+.0001:
        raise ValueError(f"Unreachable ankle {x} {z}")
    angle = atan2(x, -z)
    def inner(l, r):
        return acos(min(1, (d*d + l*l - r*r)/(2*d*l)))
    return (degrees(atan2(.067, .4)-angle-inner(a,b)),
            degrees(atan2(-.037, .4)-angle+inner(b,a)))


def pose(rig, move, frame, t, lead):
    absolute = {"root": Quaternion()}

    def joint(name, q):
        bone = rig.pose.bones[name]
        ref = bone.bone.matrix_local.to_quaternion()
        local = ref.inverted() @ absolute[bone.parent.name].inverted() @ q @ ref
        if bone.rotation_quaternion.dot(local) < 0:
            local.negate()
        bone.rotation_quaternion = local
        bone.keyframe_insert("rotation_quaternion", frame=frame, group=name)
        absolute[name] = q

    a = b = foot = trunk = head = 0
    ankle = Vector((0, 0, .11))
    if move == "kickback":
        a, b, trunk, head = -24, 9, 52, 42
    elif move == "rdl":
        a, b, trunk, head = -36*t, 5*t, 63*t, 58*t
    elif move == "reverse_lunge":
        a, b, trunk, head = -56*t, 22*t, 12*t, 5*t
    elif move == "calf_raise":
        foot = 30*t
        # Roll the elliptical shoe sole on a level surface.
        angle = pi*foot/180
        ankle.z = .074*cos(angle) + .044*sin(angle) + hypot(.147*sin(angle), .045*cos(angle)) - .009
        ankle.x = .044*(1-cos(angle))+.074*sin(angle)
    elif move == "floor_press":
        trunk = head = -90
        a, b = -41, 118
    elif move == "bird_dog":
        trunk, head = 63, 71
        a, b, foot = 9, 100, 86
    hip = ankle - legs(a, b)
    if move == "floor_press":
        hip = Vector((0, 0, .205))
        a, b = solve(.59, -.07)
    if move == "bird_dog":
        hip = Vector((0, 0, .465))
    root = rig.pose.bones["root"]
    root.location = root.bone.matrix_local.to_quaternion().inverted() @ (
        hip - Vector((0, 0, .91)) - pitch(trunk) @ Vector((-.03, 0, 0)))
    root.keyframe_insert("location", frame=frame, group="root")
    for name in ("pelvis", "spine", "neck", "head"):
        joint(name, pitch(trunk if name in ("pelvis", "spine") else head))

    for s, side in ((-1, ".R"), (1, ".L")):
        thigh, shin, shoe = a, b, foot
        upper, fore, twist = 0, -10, 0
        target = None
        if move in ("curl", "hammer"):
            upper, fore = -4*t, -12-120*t
            twist = 90*s if move == "hammer" else 0
        elif move == "kickback":
            upper, fore, twist = 57, -30+84*t, 90*s
        elif move == "front_raise":
            upper, fore = -80*t, -13-80*t
            twist = 90*s
        elif move == "floor_press":
            target = Vector((.7*(1-t), s*(.68-.71*t), -.2+1.18*t))
            fore, twist = -179, 50*s
        elif move == "rdl":
            upper, fore, twist = 1+16*t, -6+14*t, 90*s
        elif move == "reverse_lunge":
            if s == lead:
                u = min(1, t/.68)
                reach = .69*u*u*(3-2*u)
                shoe = 53*u
                angle = pi*shoe/180
                height = .074*cos(angle)+.044*sin(angle)+hypot(.147*sin(angle),.045*cos(angle))-.009
                thigh, shin = solve(-reach-hip.x, height+.095*sin(pi*u)-hip.z)
            upper, fore = -20, -96
        elif move == "march":
            if s == lead:
                thigh, shin, shoe = -54*t, 11*t, 6*t
            upper, fore = 29*t*s*lead, -53+31*t*s*lead
        elif move == "bird_dog":
            if s == lead:
                thigh, shin, shoe = a+71*t, b-5*t, 86-60*t
            if s != lead:
                upper, fore = -3-103*t, -3-103*t
            else:
                upper, fore = -3, -3
        joint("thigh"+side, pitch(thigh))
        joint("shin"+side, pitch(shin))
        joint("foot"+side, pitch(shoe))
        joint("clavicle"+side, pitch(trunk))
        arm = pitch(upper)
        if target is not None:
            arm = Vector((.044, .073*s, -.332)).rotation_difference(target)
        joint("upper_arm"+side, arm)
        joint("forearm"+side, pitch(fore) @ rot("Z", twist))
        if move == "bird_dog":
            joint("hand"+side, pitch(-88 if s == lead else -88-18*t))


def animate(scene, rig, move, half):
    scene.frame_start, scene.render.fps = 0, 24
    scene.frame_end = half * (4 if move in ALTERNATE else 2)
    for i in range(scene.frame_end+1):
        pose(rig, move, i, (1-cos(pi*i/half))/2, -1 if i < 2*half else 1)
    rig.animation_data.action.name = "V3 " + move
    scene.frame_set(0)

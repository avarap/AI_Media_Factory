"""Bilateral V3 actions. +X forward, +Z up. Angles in degrees."""

from math import cos, pi, radians, sin

from mathutils import Quaternion, Vector

MOVES = ("squat", "lateral", "press")
HALF = 36


def rot(axis, angle):
    return Quaternion({"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1)}[axis], radians(angle))


def pose(rig, move, frame, t):
    # Convert desired rotations in model space to each joint's local frame.
    rotations = {}

    def set_joint(name, q):
        b = rig.pose.bones[name]
        ref = b.bone.matrix_local.to_quaternion()
        parent = rotations.get(b.parent.name, Quaternion())
        local = ref.inverted() @ parent.inverted() @ q @ ref
        if frame and b.rotation_quaternion.dot(local) < 0:
            local.negate()
        b.rotation_quaternion = local
        b.keyframe_insert("rotation_quaternion", frame=frame, group=name)
        rotations[name] = q

    if move == "squat":
        # Solve the hip translation from the fixed ankle and the two rotated links.
        thigh, shin = rot("Y", -64 * t), rot("Y", 34 * t)
        bones = rig.data.bones
        a, b = [bones[n].tail_local - bones[n].head_local for n in ("thigh.R", "shin.R")]
        pelvis = rot("Y", 23 * t)
        offset = bones["thigh.R"].head_local - bones["pelvis"].head_local
        root = rig.pose.bones["root"]
        root.location = root.bone.matrix_local.to_quaternion().inverted() @ (
            a + b - thigh @ a - shin @ b + offset - pelvis @ offset
        )
        root.keyframe_insert("location", frame=frame, group="root")
        set_joint("pelvis", rot("Y", 23 * t))
        set_joint("spine", rot("Y", 32 * t))
        set_joint("neck", rot("Y", 21 * t))
        set_joint("head", rot("Y", 13 * t))
    for s, side in [(-1, ".R"), (1, ".L")]:
        if move == "squat":
            # Undo pelvic pitch on both thigh links, preserve the shoe orientation.
            set_joint("thigh" + side, thigh)
            set_joint("shin" + side, shin)
            set_joint("foot" + side, Quaternion())
            set_joint("clavicle" + side, rot("Y", 32 * t))
            upper = rot("Y", -10 - 66 * t)
            fore = rot("Y", -24 - 68 * t)
        else:
            press = move == "press"
            set_joint("clavicle" + side, rot("X", s * (4 + 10 * t if press else 6 * t)))
            angle = radians(64 + 102 * t if press else 11 + 76 * t)
            yaw = radians(17 if press else 18)
            target = Vector((sin(yaw) * sin(angle), s * cos(yaw) * sin(angle), -cos(angle)))
            bone = rig.data.bones["upper_arm" + side]
            rest = bone.tail_local - bone.head_local
            upper = rest.rotation_difference(target)
            if press:
                # A nearly vertical forearm, then converge gently above the shoulder.
                fore = rot("X", s * 10 * t) @ rot("Y", -177)
            else:
                fore = (
                    rot("Z", -s * 18)
                    @ rot("X", s * (11 + 73 * t))
                    @ rot("Y", -26)
                    @ rot("Z", s * 90)
                )
        set_joint("upper_arm" + side, upper)
        set_joint("forearm" + side, fore)


def animate(scene, rig, move):
    scene.frame_start, scene.frame_end, scene.render.fps = 0, 2 * HALF, 24
    for i in range(2 * HALF + 1):
        pose(rig, move, i, (1 - cos(pi * i / HALF)) / 2)
    rig.animation_data.action.name = "V3 " + move
    for i in range(2 * HALF + 1):
        scene.frame_set(i)
        for side in [".L", ".R"]:
            foot = rig.pose.bones["foot" + side]
            if (foot.head - foot.bone.head_local).length > 0.0001:
                raise RuntimeError(
                    f"Foot drift {move} {side} {i} {foot.head - foot.bone.head_local}"
                )
        left, right = [rig.pose.bones["grip" + s].head.copy() for s in [".L", ".R"]]
        left.y *= -1
        if (left - right).length > 0.0001:
            raise RuntimeError(f"Hand asymmetry {move} {i}")
    scene.frame_set(0)

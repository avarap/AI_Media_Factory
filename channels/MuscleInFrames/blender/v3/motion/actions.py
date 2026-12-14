"""Reusable FK poses. Joint angles are relative to the parent in rest-space."""

from math import cos, pi, radians

from mathutils import Quaternion


def key(rig, name, degrees, frame, axis=(0, 1, 0)):
    bone = rig.pose.bones[name]
    q = bone.bone.matrix_local.to_quaternion()
    bone.rotation_quaternion = q.inverted() @ Quaternion(axis, radians(degrees)) @ q
    bone.keyframe_insert("rotation_quaternion", frame=frame, group=name)


def actions(rig):
    for frame, weight in [(0, 0), (24, 1), (48, 0)]:
        for side in [".L", ".R"]:
            key(rig, "upper_arm" + side, -55 * weight, frame)
            key(rig, "forearm" + side, -22 * weight, frame)
            key(rig, "thigh" + side, -20 * weight, frame)
            key(rig, "shin" + side, 40 * weight, frame)
            key(rig, "foot" + side, -20 * weight, frame)
        key(rig, "spine", 9 * weight, frame)
        key(rig, "head", -9 * weight, frame)
        base = rig.pose.bones["root"]
        base.location.y = -0.073 * weight
        base.keyframe_insert("location", frame=frame)
    data = rig.animation_data
    probe = data.action
    probe.name = "V3 mobility check"
    probe.use_fake_user = True
    data.action = None
    for b in rig.pose.bones:
        b.matrix_basis.identity()
        b.location = (0, 0, 0)
        b.rotation_quaternion = (1, 0, 0, 0)
    for k in range(49):
        f = (1 - cos(pi * k / 48)) / 2
        key(rig, "forearm.R", -17 - 117 * f, k)
        rig["flex"] = f
        rig.keyframe_insert(data_path='["flex"]', frame=k)
    data.action.name = "V3 curl"
    data.action.use_fake_user = True
    return probe, data.action

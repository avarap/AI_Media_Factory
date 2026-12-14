"""Common V3 hierarchy, in metres. Forward +X, up +Z."""

import bpy
from mathutils import Matrix


def skeleton(symmetric=False):
    bpy.ops.object.armature_add(enter_editmode=True)
    obj = bpy.context.object
    obj.name = "V3"
    obj.show_in_front = True
    bones = obj.data.edit_bones
    bones.remove(bones[0])

    def add(name, head, tail, parent=None):
        bone = bones.new(name)
        bone.head, bone.tail = head, tail
        if parent:
            bone.parent = bones[parent]

    add("root", (0, 0, 0), (0, 0, 0.2))
    add("pelvis", (0, 0, 0.91), (0, 0, 1.055), "root")
    add("spine", (0, 0, 1.055), (0, 0, 1.52), "pelvis")
    add("neck", (0, 0, 1.52), (0.015, 0, 1.64), "spine")
    add("head", (0.015, 0, 1.64), (0.015, 0, 1.90), "neck")
    for s, suffix in [(-1, ".R"), (1, ".L")]:
        shoulder = (0, s * 0.207, 1.46)
        elbow = (0.044, s * 0.28, 1.128)
        wrist = (0.044, -0.28, 0.807) if s < 0 else (0.09, 0.276, 0.835)
        grip = (0.044, -0.28, 0.748) if s < 0 else (0.096, 0.274, 0.772)
        if symmetric:
            wrist, grip = (0.044, s * 0.28, 0.807), (0.044, s * 0.28, 0.748)
        add("clavicle" + suffix, (0, 0, 1.48), shoulder, "spine")
        add("upper_arm" + suffix, shoulder, elbow, "clavicle" + suffix)
        add("forearm" + suffix, elbow, wrist, "upper_arm" + suffix)
        add("hand" + suffix, wrist, grip, "forearm" + suffix)
        add("grip" + suffix, grip, (grip[0] + 0.05, *grip[1:]), "hand" + suffix)
        hip, knee, ankle = (-0.03, s * 0.105, 0.91), (0.037, s * 0.137, 0.51), (0, s * 0.154, 0.11)
        add("thigh" + suffix, hip, knee, "pelvis")
        add("shin" + suffix, knee, ankle, "thigh" + suffix)
        add("foot" + suffix, ankle, (0.15, s * 0.154, 0.065), "shin" + suffix)
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.data.display_type = "STICK"
    return obj


def bind(scene, pivot, symmetric=False):
    bpy.context.view_layer.update()
    parts = [(o, o.matrix_world.copy()) for o in scene.objects if "segment" in o]
    rig = skeleton(symmetric)
    for obj, bind_world in parts:
        name = obj["segment"]
        if name.startswith("thigh"):
            # Dual quaternion blend across knee. The remaining V3 parts are rigid.
            thigh = obj.vertex_groups.new(name=name)
            shin = obj.vertex_groups.new(name="shin" + name[-2:])
            for v in obj.data.vertices:
                w = min(1, max(0, (v.co.z - 0.445) / 0.13))
                thigh.add([v.index], w, "REPLACE")
                shin.add([v.index], 1 - w, "REPLACE")
            mod = obj.modifiers.new("Knee", "ARMATURE")
            mod.object = rig
            mod.use_deform_preserve_volume = True
            obj.modifiers.move(len(obj.modifiers) - 1, 0)
            obj.parent = rig
        else:
            bone = rig.data.bones[name]
            obj.parent = rig
            obj.parent_type = "BONE"
            obj.parent_bone = name
            obj.matrix_parent_inverse = (
                bone.matrix_local @ Matrix.Translation((0, bone.length, 0))
            ).inverted()
        obj.matrix_basis = bind_world
    bpy.data.objects.remove(pivot, do_unlink=True)
    bpy.context.view_layer.update()
    for obj, original in parts:
        if (obj.matrix_world.translation - original.translation).length > 0.0001:
            raise RuntimeError("Bind pose shifted: " + obj.name)
    return rig

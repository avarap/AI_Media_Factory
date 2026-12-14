"""Render transparent camera plates for local composition."""

import os
from math import cos, pi, radians, sin
from pathlib import Path

import bpy
from mathutils import Vector

from v3.characters.skeleton import bind
from v3.motion.actions import actions


def drive(owner, prop, idx, rig, expression):
    driver = owner.driver_add(prop, idx).driver
    var = driver.variables.new()
    var.name = "f"
    var.targets[0].id = rig
    var.targets[0].data_path = '["flex"]'
    driver.expression = expression


def build(sc, male, pivot, floor, cam, detail, bulge, muscle):
    out = Path("/out")
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = "RGBA"
    floor.hide_render = True
    floor.hide_viewport = True
    rig = bind(sc, pivot)
    probe, curl = actions(rig)
    for i, expr in enumerate([".045+.014*f", ".054+.008*f", ".12-.022*f"]):
        drive(bulge, "scale", i, rig, expr)
    bs = muscle.node_tree.nodes["Principled BSDF"]
    for i, expr in enumerate([".78+.22*f", ".101-.073*f", ".028-.023*f"]):
        drive(bs.inputs["Base Color"], "default_value", i, rig, expr)
    bs.inputs["Emission Color"].default_value = (1, 0.038, 0.003, 1)
    drive(bs.inputs["Emission Strength"], "default_value", -1, rig, ".05+.38*f")
    cam.name, detail.name = "Body", "Grip"
    detail.location = (5, -0.4, 1.06)
    detail.rotation_euler = (-detail.location).to_track_quat("-Z", "Y").to_euler()
    follow = detail.constraints.new("COPY_LOCATION")
    follow.target, follow.subtarget, follow.use_offset = rig, "grip.R", True
    plates = [o for o in sc.objects if o.get("segment") == "grip.R"]
    sc.frame_start, sc.frame_end, sc.render.fps = 0, 48, 24
    rig.animation_data.action = probe
    rig["flex"] = 0.0
    sc.frame_set(24)
    if rig.pose.bones["shin.L"].rotation_quaternion.angle < 0.5:
        raise RuntimeError("Knee control did not animate")
    for o in plates:
        o.hide_render = True
    sc.render.filepath = str(out / "mobility.png")
    bpy.ops.render.render(write_still=True)
    for o in plates:
        o.hide_render = False
    rig.animation_data.action = curl
    for b in rig.pose.bones:
        b.location = (0, 0, 0)
        b.rotation_quaternion = (1, 0, 0, 0)
    for k in range(49):
        sc.frame_set(k)
        a = radians(17 + 117 * (1 - cos(k * pi / 48)) / 2)
        grip = Vector((0.044 + 0.38 * sin(a), -0.28, 1.128 - 0.38 * cos(a)))
        assert (rig.pose.bones["grip.R"].head - grip).length < 0.0001
        assert (detail.matrix_world.translation - grip - Vector((5, -0.4, 1.06))).length < 0.0001
        local = detail.matrix_world.inverted() @ grip
        assert local.z < 0 and local.xy.length < 0.0001
    print("V3 verified", len(rig.data.bones), "bones, 49 poses, both actions", flush=True)
    sc.frame_set(0)
    sc.camera = cam
    sc.render.filepath = "//preview.png"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(
        filepath=str(out / ("V3-male.blend" if male else "V3-female.blend"))
    )
    for k in [0, 24, 48] if os.getenv("PREVIEW") else range(49):
        sc.frame_set(k)
        for name, camera, res in [("body", cam, 1080), ("hand", detail, 384)]:
            if os.getenv("PLATE", "both") not in ("both", name):
                continue
            sc.camera = camera
            sc.render.resolution_x = sc.render.resolution_y = res
            sc.render.filepath = str(out / f"{name}{k:02}.png")
            bpy.ops.render.render(write_still=True)

import os
from math import cos, pi, radians, sin

import bpy
from mathutils import Vector

from v3.scene.studio import aim


def build(sc, male, pivot, floor, cam, detail, bulge, muscle):
    bs = muscle.node_tree.nodes["Principled BSDF"]
    for k in range(49):
        f = (1 - cos(pi * k / 48)) / 2
        a = radians(17 + 117 * f)
        pivot.rotation_euler.y = -a
        pivot.keyframe_insert("rotation_euler", frame=k)
        bulge.scale = (0.045 + 0.014 * f, 0.054 + 0.008 * f, 0.12 - 0.022 * f)
        bulge.keyframe_insert("scale", frame=k)
        bs.inputs["Base Color"].default_value = (
            0.78 + 0.22 * f,
            0.101 - 0.073 * f,
            0.028 - 0.023 * f,
            1,
        )
        bs.inputs["Base Color"].keyframe_insert("default_value", frame=k)
        bs.inputs["Emission Color"].default_value = (1, 0.038, 0.003, 1)
        bs.inputs["Emission Strength"].default_value = 0.05 + 0.38 * f
        bs.inputs["Emission Strength"].keyframe_insert("default_value", frame=k)
        point = pivot.location + Vector((0.38 * sin(a), 0, -0.38 * cos(a)))
        detail.location = point + Vector((5, -0.54, 1.06))
        aim(detail, point)
        detail.keyframe_insert("location", frame=k)
    sc.render.film_transparent = False
    sc.frame_start, sc.frame_end, sc.render.fps = 0, 48, 24
    sc.frame_set(0)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath="/out/curl.blend")
    for k in [0, 24, 48] if os.getenv("PREVIEW") else range(49):
        sc.frame_set(k)
        for name, camera, res in [("body", cam, 1080), ("hand", detail, 384)]:
            sc.camera = camera
            sc.render.resolution_x = sc.render.resolution_y = res
            sc.render.filepath = f"/out/{name}{k:02}.png"
            bpy.ops.render.render(write_still=True)

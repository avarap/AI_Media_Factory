import bpy
from mathutils import Vector


def aim(o, target):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()


def studio():
    bpy.ops.object.camera_add(location=(2.51, -5.45, 1.68))
    cam = bpy.context.scene.camera = bpy.context.object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.37
    aim(cam, (0.05, 0, 1.03))
    bpy.ops.object.camera_add(location=(5, -0.4, 1.7))
    detail = bpy.context.object
    detail.data.type = "ORTHO"
    detail.data.ortho_scale = 0.416
    bpy.ops.mesh.primitive_plane_add(size=200)
    sand = bpy.data.materials.new("Sand")
    sand.use_nodes = True
    sand.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (
        0.83,
        0.56,
        0.31,
        1,
    )
    sand.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.48
    bpy.context.object.data.materials.append(sand)
    floor = bpy.context.object
    for pos, energy, size, color in [
        ((2, -3, 4), 227, 3, (1, 0.83, 0.68)),
        ((-2, 1.6, 3), 275, 2, (1, 0.68, 0.39)),
        ((1, 2, 2), 94, 2, (0.6, 0.88, 1)),
    ]:
        bpy.ops.object.light_add(type="AREA", location=pos)
        lamp = bpy.context.object
        lamp.data.energy, lamp.data.size, lamp.data.color = energy, size, color
        aim(lamp, (0, 0, 1))

    return floor, cam, detail

"""Adapt V3's curl-specific arm and accessory meshes before binding."""

import bpy
from mathutils import Matrix, Vector

from .model import character
from .skeleton import bind


def bilateral(scene, male, weighted):
    pivot, bulge, _ = character(male)
    bulge.data.materials[0] = bpy.data.materials["Bronze"]
    bpy.context.view_layer.update()
    mirror = Matrix.Diagonal((1, -1, 1, 1))
    for obj in list(scene.objects):
        part = obj.get("segment", "")
        if not part.startswith(("forearm.", "hand.", "grip.")):
            continue
        if (
            part == "forearm.L"
            or (weighted and part == "hand.L")
            or (not weighted and part in ("hand.R", "grip.R"))
        ):
            bpy.data.objects.remove(obj, do_unlink=True)
            continue
        if part == "hand.L":
            obj.location += Vector((-0.046, 0.004, -0.028))
        bpy.context.view_layer.update()
        copy = obj.copy()
        copy.data = obj.data.copy()
        scene.collection.objects.link(copy)
        copy["segment"] = part[:-1] + ("R" if part.endswith("L") else "L")
        copy.parent = None
        copy.matrix_world = mirror @ obj.matrix_world
    return bind(scene, pivot, symmetric=True)

"""Original stylized training figure, in metres. Blender 4.5 / Cycles."""

import os
import sys

import bpy

sys.path.insert(0, "/src")
from cycles_config import configure

sc = configure()
male = os.getenv("CHARACTER") == "male"
modular = os.getenv("MODULAR") == "1"
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
sc.render.resolution_x = sc.render.resolution_y = 1080
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
sc.render.use_persistent_data = True
sc.cycles.samples = 24
sc.cycles.max_bounces = 4
sc.cycles.use_denoising = True
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.world.color = (0.28, 0.32, 0.4)
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.38, 0.34, 0.29, 1)


from v3.characters.model import character
from v3.scene.studio import studio

if modular:
    from v3.render.layers import build
else:
    from v3.render.legacy import build

pivot, bulge, muscle = character(male)
floor, cam, detail = studio()
build(sc, male, pivot, floor, cam, detail, bulge, muscle)

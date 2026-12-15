"""Local Cycles review plates for the first three bilateral exercises."""

import os
import sys
from pathlib import Path

import bpy

sys.path.insert(0, "/src")
from cycles_config import configure
from v3.characters.bilateral import bilateral
from v3.characters.highlights import apply_regions
from v3.motion.phase6 import HALF, MOVES, animate
from v3.scene.studio import aim, studio


def make(sex, move):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = configure()
    rig = bilateral(scene, sex == "male", move != "squat")
    floor, cam, detail = studio()
    floor.hide_render = True
    floor.hide_viewport = True
    bpy.data.objects.remove(detail, do_unlink=True)
    cam.location = (2.65, -5.7, 1.63) if move == "squat" else (6, -1.2, 1.52)
    cam.data.ortho_scale = 2.56 if move == "press" else 2.36
    aim(cam, (0.05, 0, 1.16 if move == "press" else 1.02))
    scene.world = bpy.data.worlds.new("Studio fill")
    scene.world.color = (0.38, 0.34, 0.29)
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = 768
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.use_persistent_data = True
    scene.cycles.samples = 24
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = False
    animate(scene, rig, move)
    if not os.getenv("CLEAN_PLATES"):
        apply_regions(scene, move, HALF)
        scene.frame_set(0)
    out = Path("/out") / move / sex
    out.mkdir(exist_ok=True, parents=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene.render.filepath = "//motion/"
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "motion.blend"))
    print("POSE OK", move, sex, flush=True)
    for k in [0, HALF // 2, HALF] if os.getenv("PREVIEW") else range(HALF + 1):
        scene.frame_set(k)
        scene.render.filepath = str(out / f"{k:02}.png")
        bpy.ops.render.render(write_still=True)


selected = os.getenv("MOVE")
if selected and selected not in MOVES:
    raise ValueError(f"Unknown move: {selected}")
for move in (selected,) if selected else MOVES:
    for sex in ["female", "male"]:
        make(sex, move)

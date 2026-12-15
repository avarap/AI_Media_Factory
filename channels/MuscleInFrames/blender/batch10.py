"""Local Cycles review plates for the ten review movements."""

import os
import sys
from pathlib import Path

import bpy

sys.path.insert(0, "/src")
from cycles_config import configure
from v3.characters.bilateral import bilateral
from v3.characters.highlights import apply_regions
from v3.motion.batch10 import MOVES, ALTERNATE, animate
from v3.scene.studio import aim, studio


def make(sex, move):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = configure()
    rig = bilateral(scene, sex == "male", move in MOVES[:6])
    if move in ("curl", "hammer"):
        for obj in scene.objects:
            if obj.get("segment", "").startswith("upper_arm") and not obj.data.name.startswith("Upper arm"):
                obj.data.materials[0] = bpy.data.materials["Flex"]
    floor, cam, detail = studio()
    floor.hide_render = True
    floor.hide_viewport = True
    bpy.data.objects.remove(detail, do_unlink=True)
    if move in ("floor_press", "bird_dog"):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(-.1, 0, .015))
        mat_obj = bpy.context.object
        mat_obj.dimensions = (1.85, .78, .03)
        mat_obj.data.materials.append(bpy.data.materials["Jade"])
        mod = mat_obj.modifiers.new("Edge", "BEVEL")
        mod.width = .012
        mod.segments = 2
    cam.location = {
        "kickback": (-2, -6, 2), "rdl": (-1.9, -6, 1.8),
        "calf_raise": (-3, -5, .92), "floor_press": (2.1, -5, 5.2),
        "bird_dog": (1.3, -6, 2.0), "reverse_lunge": (2.2,-6,1.6),
        "hammer": (4, -4, 1.7), "curl": (4.8, -3, 1.68),
    }.get(move, (2.8, -5.8, 1.72))
    cam.data.ortho_scale = 2.46 if move in ("bird_dog", "calf_raise") else 2.34
    aim(cam, {"floor_press": (-.15,0,.4), "bird_dog": (.18,0,.5),
              "reverse_lunge": (-.16,0,.995)}.get(move, (.04,0,1.025)))
    scene.world = bpy.data.worlds.new("Studio fill")
    scene.world.color = (0.38, 0.34, 0.29)
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = 384 if preview else 768
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.use_persistent_data = True
    scene.cycles.samples = 5 if preview else 18
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = False
    half = 13 if move == 'march' else 36
    animate(scene, rig, move, half)
    if not os.getenv("CLEAN_PLATES"):
        apply_regions(scene, move, half)
        if move in ALTERNATE:
            for mat in bpy.data.materials:
                if mat.name.startswith("Focus "):
                    for node in mat.node_tree.nodes:
                        if node.type == "BSDF_PRINCIPLED" and node.inputs["Emission Strength"].is_linked is False:
                            glow = node.inputs["Emission Strength"]
                            if glow.default_value > 0 and node.name != "Principled BSDF":
                                for k, value in [(3*half, .54), (4*half, .05)]:
                                    glow.default_value = value
                                    glow.keyframe_insert("default_value", frame=k)
        scene.frame_set(0)
    out = Path("/out") / move / sex
    out.mkdir(exist_ok=True, parents=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene.render.filepath = "//motion/"
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "motion.blend"))
    print("POSE OK", move, sex, flush=True)
    for k in ([0, half//2, half] if preview else range(half+1)):
        render_frame(scene, out, k)
    if move in ALTERNATE:
        for k in ([3*half] if preview else range(2*half+1, 3*half+1)):
            render_frame(scene, out, k)


def render_frame(scene, out, k):
        scene.frame_set(k)
        scene.render.filepath = str(out / f"{k:02}.png")
        bpy.ops.render.render(write_still=True)


preview = bool(os.getenv("PREVIEW"))
selected = os.getenv("MOVE")
if selected and selected not in MOVES:
    raise ValueError(f"Unknown move: {selected}")
for move in (selected,) if selected else MOVES:
    for sex in ["female", "male"]:
        make(sex, move)

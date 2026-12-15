"""Local Cycles review plates for the ten review movements."""

import os
import sys
from pathlib import Path

import bpy

sys.path.insert(0, "/src")
from cycles_config import configure
from v3.characters.bilateral import bilateral
from v3.characters.highlights import apply_regions
from v3.motion.library import GROUP, WEIGHTS, SINGLE, SIDE, SUPINE, KNEEL, SEAT, PRONE, CIRCLES, ALTERNATE_LIB, SPLIT_SIDES, animate
from v3.scene.studio import aim, studio


def block(pos, size, mat_name="Midnight", bevel=.045):
    bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
    obj=bpy.context.object
    obj.dimensions=size
    obj.data.materials.append(bpy.data.materials[mat_name])
    mod=obj.modifiers.new("Edge","BEVEL")
    mod.width=bevel
    mod.segments=3


def make(sex, move, side):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=configure()
    rig=bilateral(scene,sex=="male",move in WEIGHTS)
    for o in list(scene.objects):
        left_load = move=="external_rotation" or (move=="suitcase_march" and side=="L")
        if move in SINGLE and o.get("segment")==("grip.R" if left_load else "grip.L"):
            bpy.data.objects.remove(o,do_unlink=True)
        elif GROUP[move]=="biceps" and o.get("segment","").startswith("upper_arm") and not o.data.name.startswith("Upper arm"):
            o.data.materials[0]=bpy.data.materials["Flex"]
    floor,cam,detail=studio()
    floor.hide_render=True
    bpy.data.objects.remove(detail,do_unlink=True)
    if move=="knee_plank":
        block((.43,0,.015),(2.14,.83,.03),"Jade",.012)
    elif move in {"hip_abduction","external_rotation"}:
        block((.08,0,.018),(1.08,2.78,.036),"Jade",.012)
        for y in (-1.30,1.30):
            block((.08,y,.037),(1.02,.022,.002),"Midnight",.001)
    elif move=="side_plank":
        block((.04,0,.015),(1.38,2.32,.03),"Jade",.012)
    elif move in {"heel_touch","floor_crunch","bridge_march"}:
        block((-.16,0,.015),(2.08,1.04,.03),"Jade",.012)
    elif move in SUPINE | PRONE | KNEEL:
        block((-.05, 0, .015), (1.85, .78, .03), "Jade", .012)
    elif move == "knee_pushup":
        block((.15, 0, .015), (1.95, .78, .03), "Jade", .012)
    elif move in SIDE or move == "side_plank":
        block((0, -.35, .015), (.78, 1.85, .03), "Jade", .012)
    if move == "hip_circles":
        bpy.ops.mesh.primitive_torus_add(major_radius=.34, minor_radius=.012, location=(0, 0, .96))
        ring = bpy.context.object
        ring.scale = (.9, 1.15, 1)
        ring.data.materials.append(bpy.data.materials["Tangerine"])
        for x, y, rot_z in ((.30, 0, 1.5708), (-.30, 0, -1.5708)):
            bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=.032, depth=.08, location=(x, y, .96), rotation=(1.5708, 0, rot_z))
            bpy.context.object.data.materials.append(bpy.data.materials["Tangerine"])
    pos,focus,scale=(3,-6,1.8),(0,0,1.02),2.4
    if move in SEAT:
        block((-.5,0,.435),(.48,.52,.06))
        for x in (-.68,-.32):
            for y in (-.20,.20):
                block((x,y,.20),(.05,.05,.41))
        focus=(-.16,0,.93 if move=="sit_stand" else .85)
        if move!="sit_stand":
            scale=2.06
    if move in SUPINE:
        pos,focus=(2.1,-5,4.6),(-.14,0,.4)
    if move in KNEEL:
        pos,focus=(1.8,-6,2.4),(.05,0,.52)
    if move=="fire_hydrant":
        pos=(-5.8,-1.2,3.8)
    if move=="shoulder_tap":
        pos=(5,-3,1.4)
    if move=="dead_bug":
        pos,focus,scale=(1.6,-6,2.1),(-.32,0,.48),2.85
    if move=="suitcase_march":
        pos=(5,-3,1.62)
    if move in PRONE:
        pos,focus=(-1.5,-4,6),(.27,0,.3)
        scale=2.69
    if move in SIDE or move=="side_plank":
        pos,focus,scale=(6,-1.3,2.7),(0,-.12,.35),2.36
    if move in ("knee_pushup","knee_plank"):
        focus=(.34,0,.44)
        scale=2.14
    if move=="knee_plank":
        focus=(.51,0,.4)
        scale=2.48
    if move in ("hip_abduction","clamshell"):
        pos=(-5.8,-1.7,3.8)
        scale=2.52
    if move=="heel_slide":
        focus=(-.12,0,.38)
        scale=2.64
    if move=="incline_pushup":
        block((1.24,0,.84),(.36,.86,.06))
        for y in (-.35,.35):
            block((1.24,y,.4),(.1,.085,.82))
        pos,focus=(1.65,-6,2),(.62,0,.71)
    if move=="wall_extension":
        block((.921,0,1.12),(.04,.69,2.24))
        pos,focus=(-1.5,-6,1.7),(.32,0,1.08)
        scale=2.52
    if move=="wall_slide":
        block((-.15,0,1.12),(.045,1.24,2.24))
        pos,scale,focus=(6,-2,1.8),2.55,(0,0,1.11)
    if move=="wall_sit":
        block((-.55,0,1.02),(.06,.68,2.04))
        focus=(-.16,0,1.01)
    if move in ("leg_curl","standing_extension","single_calf","ankle_rocks","supported_row"):
        x,z=(.47,.61) if move=="supported_row" else (.51 if move=="single_calf" else .63,1.13)
        block((x,0,z),(.16,.88,.05))
        for y in (-.38,.38):
            block((x,y,z/2),(.05,.05,z))
        pos=(-2.1,-6,1.7)
    if move in ("breathing","overhead_extension"):
        scale,focus=2.58,(0,0,1.12)
    if move in ("reverse_fly","supported_row"):
        pos=(-3.6,-5,3.8)
    if move in ("scaption","step_touch","lateral_lunge","standing_cross","hip_circles","palm_press","self_curl"):
        pos=(6,-1.8,1.73)
    if move=="step_touch":
        pos=(-6,-1.8,1.73)
    if move=="supported_row":
        pos,focus,scale=(1.1,-6,2.0),(.07,0,.79),1.96
    if move=="single_calf":
        pos,focus,scale=(-4.8,-3.6 if side=="R" else 3.6,1.95),(.16,0,1.01),2.3
    if move=="iso_curl":
        pos,focus,scale=(4.8,-4.6,1.7),(.1,0,1.04),2.38
    if move in {"hip_abduction","external_rotation"}:
        pos,focus,scale=(5.6,0,2.65),(.08,0,.37),3.04
    if move=="external_rotation":
        pos,focus,scale=(5.4,-1.55,4.7),(.08,0,.30),3.22
    if move=="side_plank":
        pos,focus,scale=(4.8,-2.35 if side=="R" else 2.35,3.35),(.04,0,.42),2.94
    if move=="knee_plank":
        pos,focus,scale=(.75,-6,1.8),(.43,0,.42),2.64
    if move=="pelvic_tilt":
        pos,focus,scale=(0,-6,1.25),(-.12,0,.32),2.34
    if move=="self_curl":
        pos,focus,scale=(5.5,-3.6,2.25),(.1,0,1.0),2.26
    if move=="close_press":
        pos,focus,scale=(3.8,-4.1,5.6),(-.05,0,.4),2.5
    if move=="concentration":
        pos,focus,scale=(5.7,-2.5,2.1),(-.24,0,.79),2.03
    if move=="forward_step":
        pos,focus=(2.7,-6,2.6),(.14,0,.99)
    if move=="chest_open":
        pos,scale=(5.8,-1.7,3.8),2.34
    if move=="heel_touch":
        pos,focus,scale=(-.14,-1.8,7),(-.16,0,.29),2.43
    if move in ("floor_crunch","bridge_march"):
        pos,focus,scale=(1.7,-6,2.7),(-.16,0,.43),2.55
    if move=="bridge_march":
        pos=(-1.5,-6,1.5)
    if move=="goblet_squat":
        pos,focus=(4.3,-5,2.3),(-.06,0,1.0)
    if move=="shrug":
        pos=(-6,-2.6,2.26)
    if move=="cross_hammer":
        pos=(6,-1.8,1.85)
    if move in ("lateral_front","seated_lateral"):
        pos,scale=(5.8,-2.9,3.1),2.42
    cam.location=pos
    cam.data.ortho_scale=scale
    aim(cam,focus)
    scene.world = bpy.data.worlds.new("Studio fill")
    scene.world.color = (0.38, 0.34, 0.29)
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = 320 if preview else 576
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.use_persistent_data = True
    scene.cycles.samples = 4 if preview else 12
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = False
    half=24
    scene["take_side"]=side
    animate(scene,rig,move,half,side)
    zone = {"leg_curl":"hamstring","step_touch":"glute_zone","hip_circles":"core_zone",
            "ankle_rocks":"calf_zone","thoracic_turn":"core_zone","breathing":"chest_zone",
            "wall_slide":"shoulder_zone","close_press":"triceps_zone",
            "clamshell":"hip_side","hip_abduction":"hip_side","shrug":"traps"}
    apply_regions(scene,zone.get(move,GROUP[move]+"_zone"),half)
    scene.frame_set(0)
    out=Path("/out")/move/("left" if side=="L" else "")/sex
    out.mkdir(exist_ok=True,parents=True)
    bpy.context.preferences.filepaths.save_version=0
    scene.render.filepath="//"
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"motion.blend"))
    if preview:
        frames = [0, 12, 24] + ([72] if move in ALTERNATE_LIB else [])
    elif move in CIRCLES:
        frames = range(48)
    elif move in ALTERNATE_LIB:
        frames = list(range(half + 1)) + list(range(2 * half, 3 * half + 1))
    else:
        frames = range(half + 1)
    for i in frames:
        scene.frame_set(i)
        scene.render.filepath=str(out/f"{i:02}.png")
        bpy.ops.render.render(write_still=True)
    print("DONE",move,sex,flush=True)


preview=bool(os.getenv("PREVIEW"))
for move in os.getenv("ONLY","").split() or GROUP:
    for side in (("R","L") if move in SPLIT_SIDES else ("R",)):
        for sex in (["female"] if preview else ["female","male"]):
            make(sex,move,side)

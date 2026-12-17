"""Choreographed 20-second 9:16 dumbbell bicep curl Short animation synced to speech cues.

Reads choreography parameters from an external JSON recipe (e.g. curl_v5_control.json):
- 0.0 - 6.8 s (ERROR): Fast momentum cheat curls with flared/forward-swinging elbow,
  torso swing, abrupt drops with bottom recoil, and low bicep activation.
- 6.8 - 10.8 s (CORRECTION): Explicit live elbow tuck inward against the ribcage
  (closing the torso-elbow gap right on screen) followed by a crisp controlled curl UP
  with unmistakable neutral -> palm-up wrist supination.
- 10.8 - 20.0 s (GOOD FORM): Isometric peak squeeze with bright anatomical bicep glow,
  textbook 2.2 s controlled eccentric lowering, and a final clean rep.

Supports:
  --mode preview : renders 6 key diagnostic stills + fast 540x960 @ 12fps preview MP4 (~1-2 min GPU)
  --mode final   : renders full 1080x1920 @ 24fps (480 frames, 32 samples + OIDN)
"""
import argparse
import json
from math import cos, pi, radians
from pathlib import Path
import subprocess
import sys

import bpy
from mathutils import Euler, Quaternion, Vector


def clamp01(t: float) -> float:
    return max(0.0, min(1.0, t))


def smoothstep(t: float) -> float:
    t = clamp01(t)
    return t * t * (3.0 - 2.0 * t)


def ease_in_quad(t: float) -> float:
    t = clamp01(t)
    return t * t


def ease_out_quad(t: float) -> float:
    t = clamp01(t)
    return 1.0 - (1.0 - t) * (1.0 - t)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def enable_cuda(sc):
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "CUDA"
        prefs.get_devices()
        cuda_devs = [d for d in prefs.devices if d.type == "CUDA"]
        if cuda_devs:
            for d in prefs.devices:
                d.use = (d.type == "CUDA")
            sc.cycles.device = "GPU"
            print("Using Cycles CUDA GPU:", [d.name for d in cuda_devs], flush=True)
            return
    except Exception as exc:
        print("CUDA unavailable, falling back to CPU:", exc, flush=True)
    sc.cycles.device = "CPU"


def bad_rep_eval(u: float) -> tuple[float, float, float, float]:
    """Evaluate a single sloppy/momentum rep over u in [0, 1] (~2.1 s).

    Returns:
      elbow_deg   : elbow flexion angle
      swing_alpha : [-1..+1] (-1 = back/prep lean forward, +1 = swing jerk up & elbow forward)
      sup_alpha   : [0..1] minimal sloppy supination
      drop_bounce : extra recoil at bottom
    """
    if u < 0.16:
        # Quick prep dip leaning slightly forward, arm pulled back
        k = smoothstep(u / 0.16)
        return lerp(12.0, 8.0, k), lerp(0.0, -0.75, k), 0.10, 0.0
    if u < 0.44:
        # Fast momentum jerk UP (~0.55 s) — elbow swings forward, torso leans back!
        k = ease_out_quad((u - 0.16) / 0.28)
        return lerp(8.0, 114.0, k), lerp(-0.75, 1.0, k), lerp(0.10, 0.35, k), 0.0
    if u < 0.52:
        # Brief sloppy peak bounce (no real hold)
        return 114.0, 1.0, 0.35, 0.0
    if u < 0.74:
        # Fast gravity DROP (~0.45 s) — loses control!
        k = ease_in_quad((u - 0.52) / 0.22)
        return lerp(114.0, 8.0, k), lerp(1.0, -0.65, k), lerp(0.35, 0.08, k), 0.0
    if u < 0.88:
        # Bottom momentum recoil bounce
        k = smoothstep((u - 0.74) / 0.14)
        bounce = 14.0 * (0.5 - 0.5 * cos(2.0 * pi * k))
        return 8.0 + bounce, lerp(-0.65, -0.15, k), 0.10, bounce / 14.0
    k = smoothstep((u - 0.88) / 0.12)
    return lerp(8.0, 12.0, k), lerp(-0.15, 0.0, k), 0.10, 0.0


def eval_choreography(t: float, cfg: dict) -> dict:
    """Return full anatomical pose + bicep glow + camera framing at time t in [0, 20] s."""
    ch = cfg["choreography"]
    bad = ch["bad_pose"]
    good = ch["good_pose"]

    # Defaults (good upright stance)
    arm_rx = good["arm_tuck_deg"]
    arm_ry = good["arm_rot_y_bot_deg"]
    arm_rz = good["arm_swing_z_deg"]
    elbow_deg = 15.0
    fore_sup = good["fore_sup_bot_deg"]
    tw_sup = good["tw_sup_bot_deg"]
    hand_sup = good["hand_sup_bot_deg"]
    spine1_x = 0.0
    spine2_x = 0.0
    spine2_y = 0.0
    head_x = 0.0
    head_y = 0.0
    glow = good["bicep_glow_rest"]

    breath = 0.5 - 0.5 * cos(2.0 * pi * t / 3.4)

    # ------------------------------------------------------------------
    # ACT 1 (0.00 - 6.80 s): ERROR — sloppy fast swings, flared elbow, fast drops
    # ------------------------------------------------------------------
    if t < 6.80:
        if t < 2.20:
            elb, sw, sup_a, _ = bad_rep_eval(t / 2.20)
        elif t < 4.30:
            elb, sw, sup_a, _ = bad_rep_eval((t - 2.20) / 2.10)
        elif t < 6.00:
            elb, sw, sup_a, _ = bad_rep_eval((t - 4.30) / 1.70)
        else:
            # 6.00 - 6.80 s: settles upright at bottom, elbow STILL visibly flared out (ready for tuck!)
            k = smoothstep((t - 6.00) / 0.80)
            elb = lerp(12.0, 15.0, k)
            sw = 0.0
            sup_a = lerp(0.10, 0.0, k)

        elbow_deg = elb
        # Elbow stays visibly flared AWAY from ribs during all error frames
        arm_rx = bad["arm_tuck_deg"] - 2.0 * max(0.0, sw)
        arm_ry = bad["arm_rot_y_deg"]
        if sw >= 0.0:
            arm_rz = lerp(-4.0, bad["arm_swing_fwd_deg"], sw)
            spine1_x = lerp(0.0, bad["spine1_back_deg"], sw)
            spine2_x = lerp(0.0, bad["spine2_back_deg"], sw)
        else:
            arm_rz = lerp(-4.0, bad["arm_swing_back_deg"], -sw)
            spine1_x = lerp(0.0, bad["spine1_fwd_deg"], -sw)
            spine2_x = lerp(0.0, 2.5, -sw)

        # Sloppy grip stays mostly neutral (doesn't supinate properly)
        fore_sup = lerp(-2.0, 6.0, sup_a)
        tw_sup = lerp(-6.0, 14.0, sup_a)
        hand_sup = lerp(-2.0, 6.0, sup_a)

        # Low bicep glow (momentum steals stimulus)
        c_bad = clamp01((elbow_deg - 12.0) / 102.0)
        glow = lerp(0.12, bad["bicep_glow_max"], c_bad)
        head_x = 1.5 * max(0.0, sw)
        head_y = -2.0 * max(0.0, sw)

    # ------------------------------------------------------------------
    # ACT 2 (6.80 - 10.80 s): LIVE CORRECTION — visibly tuck elbow to ribs, then curl + supinate
    #   6.80 - 7.95 s: "Pega el codo al costado..." -> elbow pulls INWARD onto ribs!
    #   7.95 - 10.20 s: "...y gira la muñeca al subir." -> controlled curl UP + full wrist rotation!
    #   10.20 - 10.80 s: reaches & locks into peak contraction
    # ------------------------------------------------------------------
    elif t < 10.80:
        if t < 7.95:
            # Explicit visible elbow tuck inward from flared (-12 deg) -> glued to ribs (+10.5 deg)
            k = smoothstep((t - 6.80) / 1.15)
            arm_rx = lerp(bad["arm_tuck_deg"], good["arm_tuck_deg"], k)
            arm_ry = lerp(bad["arm_rot_y_deg"], good["arm_rot_y_bot_deg"], k)
            arm_rz = lerp(-4.0, good["arm_swing_z_deg"], k)
            elbow_deg = 15.0
            fore_sup = lerp(-2.0, good["fore_sup_bot_deg"], k)
            tw_sup = lerp(-6.0, good["tw_sup_bot_deg"], k)
            hand_sup = lerp(-2.0, good["hand_sup_bot_deg"], k)
            # Subtle proud chest brace as he sets his form
            spine1_x = lerp(0.0, -1.0, k)
            spine2_x = lerp(0.0, 0.8, k)
            glow = good["bicep_glow_rest"]
        elif t < 10.20:
            # Smooth controlled curl UP + dramatic neutral -> palm-up supination!
            c = smoothstep((t - 7.95) / 2.25)
            arm_rx = good["arm_tuck_deg"]
            arm_ry = lerp(good["arm_rot_y_bot_deg"], good["arm_rot_y_top_deg"], c)
            arm_rz = lerp(good["arm_swing_z_deg"], 1.5, c)
            elbow_deg = lerp(15.0, 94.0, c)
            # Clear visible wrist rotation right through the ascent
            sup = smoothstep((c - 0.08) / 0.84)
            fore_sup = lerp(good["fore_sup_bot_deg"], good["fore_sup_top_deg"], sup)
            tw_sup = lerp(good["tw_sup_bot_deg"], good["tw_sup_top_deg"], sup)
            hand_sup = lerp(good["hand_sup_bot_deg"], good["hand_sup_top_deg"], sup)
            spine1_x = -1.0 + 0.6 * breath
            spine2_x = 0.8 * breath
            spine2_y = -1.0 * c
            head_x = 2.0 * c
            head_y = 2.5 * c
            glow = lerp(good["bicep_glow_rest"], good["bicep_glow_max"], c ** 0.82)
        else:
            # Peak contraction locked
            arm_rx = good["arm_tuck_deg"]
            arm_ry = good["arm_rot_y_top_deg"]
            arm_rz = 1.5
            elbow_deg = 94.0
            fore_sup = good["fore_sup_top_deg"]
            tw_sup = good["tw_sup_top_deg"]
            hand_sup = good["hand_sup_top_deg"]
            spine1_x = -1.0 + 0.6 * breath
            spine2_x = 0.8 * breath
            spine2_y = -1.0
            head_x = 2.0
            head_y = 2.5
            glow = good["bicep_glow_max"]

    # ------------------------------------------------------------------
    # ACT 3 (10.80 - 15.20 s): PEAK SQUEEZE + TEXTBOOK 2.2s SLOW ECCENTRIC
    #   10.80 - 12.15 s: "Aguanta un instante arriba..." (isometric hold at peak!)
    #   12.15 - 14.45 s: "...y baja despacio en dos segundos." (2.3s controlled eccentric!)
    #   14.45 - 15.20 s: clean bottom reset (elbow still pinned to ribs)
    # ------------------------------------------------------------------
    elif t < 15.20:
        if t < 12.15:
            c = 1.0
            ecc_bonus = 0.0
        elif t < 14.45:
            c = 1.0 - smoothstep((t - 12.15) / 2.30)
            # Keep warm tension glow visible throughout eccentric lowering
            ecc_bonus = 0.35 * c
        else:
            c = 0.0
            ecc_bonus = 0.0

        arm_rx = good["arm_tuck_deg"]
        arm_ry = lerp(good["arm_rot_y_bot_deg"], good["arm_rot_y_top_deg"], c)
        arm_rz = lerp(good["arm_swing_z_deg"], 1.5, c)
        elbow_deg = lerp(15.0, 102.0, c)
        sup = smoothstep((c - 0.08) / 0.84)
        fore_sup = lerp(good["fore_sup_bot_deg"], good["fore_sup_top_deg"], sup)
        tw_sup = lerp(good["tw_sup_bot_deg"], good["tw_sup_top_deg"], sup)
        hand_sup = lerp(good["hand_sup_bot_deg"], good["hand_sup_top_deg"], sup)
        spine1_x = -0.8 + 0.8 * breath
        spine2_x = 0.8 * breath
        spine2_y = -1.0 * c
        head_x = 2.0 * c
        head_y = 2.5 * c
        glow = min(good["bicep_glow_max"], lerp(good["bicep_glow_rest"], good["bicep_glow_max"], c ** 0.85) + ecc_bonus)

    # ------------------------------------------------------------------
    # ACT 4 (15.20 - 20.00 s): FINAL TEXTBOOK REP & POISED FINISH
    #   15.20 - 16.55 s: controlled curl UP + supination
    #   16.55 - 17.25 s: crisp isometric peak ("Así trabaja de verdad tu bíceps.")
    #   17.25 - 19.45 s: textbook 2.2s slow eccentric down
    #   19.45 - 20.00 s: controlled finish
    # ------------------------------------------------------------------
    else:
        if t < 16.55:
            c = smoothstep((t - 15.20) / 1.35)
            ecc_bonus = 0.0
        elif t < 17.25:
            c = 1.0
            ecc_bonus = 0.0
        elif t < 19.45:
            c = 1.0 - smoothstep((t - 17.25) / 2.20)
            ecc_bonus = 0.30 * c
        else:
            c = 0.0
            ecc_bonus = 0.0

        arm_rx = good["arm_tuck_deg"]
        arm_ry = lerp(good["arm_rot_y_bot_deg"], good["arm_rot_y_top_deg"], c)
        arm_rz = lerp(good["arm_swing_z_deg"], 1.5, c)
        elbow_deg = lerp(15.0, 102.0, c)
        sup = smoothstep((c - 0.08) / 0.84)
        fore_sup = lerp(good["fore_sup_bot_deg"], good["fore_sup_top_deg"], sup)
        tw_sup = lerp(good["tw_sup_bot_deg"], good["tw_sup_top_deg"], sup)
        hand_sup = lerp(good["hand_sup_bot_deg"], good["hand_sup_top_deg"], sup)
        spine1_x = -0.8 + 0.8 * breath
        spine2_x = 0.8 * breath
        spine2_y = -1.0 * c
        head_x = 2.0 * c
        head_y = 2.5 * c
        glow = min(good["bicep_glow_max"], lerp(good["bicep_glow_rest"], good["bicep_glow_max"], c ** 0.85) + ecc_bonus)

    # ------------------------------------------------------------------
    # CAMERA CHOREOGRAPHY (native top headroom for Short headline pills — zero overlap!)
    #   0.0 - 2.6 s: close-medium hook shot on torso/bicep/elbow swing (zoom=0.72)
    #   2.6 - 6.4 s: slight pull-out to show full-body momentum swing vs ribs (zoom=0.20)
    #   6.4 - 11.2 s: clean front-3/4 medium-close right on ribs/elbow-tuck & wrist supination! (zoom=0.78)
    #   11.2 - 15.2 s: close on active bicep glow & 2s eccentric control (zoom=0.92)
    #   15.2 - 20.0 s: poised medium-close -> smooth pull-out on final finish (zoom=0.80 -> 0.35)
    # ------------------------------------------------------------------
    if t < 2.2:
        zoom = 0.72
        front_bias = 0.35
    elif t < 3.2:
        k = smoothstep((t - 2.2) / 1.0)
        zoom = lerp(0.72, 0.22, k)
        front_bias = lerp(0.35, 0.20, k)
    elif t < 6.0:
        zoom = 0.22
        front_bias = 0.20
    elif t < 6.9:
        # Smooth push-in & slightly more frontal angle right before "Pega el codo al costado"!
        k = smoothstep((t - 6.0) / 0.9)
        zoom = lerp(0.22, 0.78, k)
        front_bias = lerp(0.20, 0.75, k)
    elif t < 10.8:
        zoom = 0.78
        front_bias = 0.75
    elif t < 11.8:
        k = smoothstep((t - 10.8) / 1.0)
        zoom = lerp(0.78, 0.90, k)
        front_bias = lerp(0.75, 0.12, k)
    elif t < 17.5:
        zoom = 0.90
        front_bias = 0.12
    else:
        k = smoothstep((t - 17.5) / 2.5)
        zoom = lerp(0.90, 0.30, k)
        front_bias = lerp(0.12, 0.30, k)

    # Frontal-3/4 angle: front_bias=1.0 -> ~16 deg off front (elbow-rib gap super visible!),
    # front_bias=0.0 -> ~36 deg 3/4 view (forward elbow swing & torso lean super visible!)
    cam_x = lerp(-2.75, -1.25, front_bias)
    cam_y = lerp(-3.75, -4.35, front_bias)
    # Native top headroom: full-body center z=1.05 (head ~315px from top, shoes ~1840px),
    # zoomed center z=1.30 (head ~330px from top, waist/elbow/bicep dead center!)
    cam_z = lerp(1.05, 1.30, zoom)
    target_x = lerp(-0.04, -0.13, zoom)
    target_z = lerp(1.03, 1.28, zoom)
    ortho_scale = lerp(2.24, 1.56, zoom)

    return {
        "arm_rx": arm_rx,
        "arm_ry": arm_ry,
        "arm_rz": arm_rz,
        "elbow_deg": elbow_deg,
        "fore_sup": fore_sup,
        "tw_sup": tw_sup,
        "hand_sup": hand_sup,
        "spine1_x": spine1_x,
        "spine2_x": spine2_x,
        "spine2_y": spine2_y,
        "head_x": head_x,
        "head_y": head_y,
        "glow": glow,
        "breath": breath,
        "cam_loc": Vector((cam_x, cam_y, cam_z)),
        "cam_target": Vector((target_x, 0.0, target_z)),
        "ortho_scale": ortho_scale,
    }


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blend", type=Path, required=True)
    parser.add_argument("--recipe", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--mode", choices=["preview", "final"], default="preview")
    args = parser.parse_args(argv)

    cfg = json.loads(args.recipe.read_text(encoding="utf-8"))
    duration = int(cfg.get("duration", 20))
    out_dir = args.output_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()), use_scripts=False)
    sc = bpy.context.scene
    arm = next(o for o in sc.objects if o.type == "ARMATURE")
    athlete = next(o for o in sc.objects if o.type == "MESH" and o.name == "MIF_Athlete")
    cam = sc.camera

    enable_cuda(sc)
    sc.cycles.use_denoising = True
    sc.render.image_settings.file_format = "PNG"

    # Subtle matching studio floor
    if "StudioFloor" not in sc.objects:
        bpy.ops.mesh.primitive_plane_add(size=12.0, location=(0.0, 0.0, 0.0))
        floor = bpy.context.object
        floor.name = "StudioFloor"
        fmat = bpy.data.materials.new("StudioFloorMat")
        fmat.use_nodes = True
        fbsdf = fmat.node_tree.nodes["Principled BSDF"]
        fbsdf.inputs["Base Color"].default_value = (0.91, 0.87, 0.85, 1.0)
        fbsdf.inputs["Roughness"].default_value = 0.95
        fbsdf.inputs["Emission Color"].default_value = (0.93, 0.89, 0.87, 1.0)
        fbsdf.inputs["Emission Strength"].default_value = 0.42
        floor.data.materials.append(fmat)

    # Locate animated Biceps.R intensity node
    nt = athlete.data.materials[0].node_tree
    bicep_r_mix = nt.nodes["Biceps.R"]
    bicep_r_mix.mute = False
    factor_skin = bicep_r_mix.inputs[0].links[0].from_node
    factor_mul = factor_skin.inputs[0].links[0].from_node

    pb_arm = arm.pose.bones["mixamorig:RightArm"]
    pb_fore = arm.pose.bones["mixamorig:RightForeArm"]
    pb_tw = arm.pose.bones["mixamorig:RightForeArmTwist"]
    pb_hand = arm.pose.bones["mixamorig:RightHand"]
    pb_spine1 = arm.pose.bones["mixamorig:Spine1"]
    pb_spine2 = arm.pose.bones["mixamorig:Spine2"]
    pb_head = arm.pose.bones["mixamorig:Head"]
    pb_larm = arm.pose.bones["mixamorig:LeftArm"]
    pb_lfore = arm.pose.bones["mixamorig:LeftForeArm"]

    m_fore = (arm.matrix_world @ pb_fore.bone.matrix_local).to_3x3()
    m_fore_q = m_fore.to_quaternion()
    m_fore_inv_q = m_fore.inverted().to_quaternion()

    m_lfore = (arm.matrix_world @ pb_lfore.bone.matrix_local).to_3x3()
    m_lfore_q = m_lfore.to_quaternion()
    m_lfore_inv_q = m_lfore.inverted().to_quaternion()

    pb_fore.rotation_mode = "QUATERNION"
    pb_lfore.rotation_mode = "QUATERNION"
    for pb in (pb_arm, pb_tw, pb_hand, pb_spine1, pb_spine2, pb_head, pb_larm):
        pb.rotation_mode = "XYZ"

    def apply_pose(t: float, frame: int | None = None):
        p = eval_choreography(t, cfg)
        pb_arm.rotation_euler = Euler((radians(p["arm_rx"]), radians(p["arm_ry"]), radians(p["arm_rz"])), "XYZ")
        world_flex = Quaternion((1, 0, 0), -radians(p["elbow_deg"]))
        local_flex = m_fore_inv_q @ world_flex @ m_fore_q
        local_sup = Quaternion((0, 1, 0), radians(p["fore_sup"]))
        pb_fore.rotation_quaternion = local_flex @ local_sup
        pb_tw.rotation_euler = Euler((0.0, radians(p["tw_sup"]), 0.0), "XYZ")
        pb_hand.rotation_euler = Euler((radians(2.0), radians(p["hand_sup"]), 0.0), "XYZ")

        pb_spine1.rotation_euler = Euler((radians(p["spine1_x"]), 0.0, 0.0), "XYZ")
        pb_spine2.rotation_euler = Euler((radians(p["spine2_x"]), radians(p["spine2_y"]), 0.0), "XYZ")
        pb_head.rotation_euler = Euler((radians(p["head_x"]), radians(p["head_y"]), 0.0), "XYZ")

        # Natural relaxed left arm neatly tucked along left side (+X adducts LeftArm)
        pb_larm.rotation_euler = Euler((radians(10.5), 0.0, radians(-3.0)), "XYZ")
        w_lflex = Quaternion((1, 0, 0), -radians(12.0 + 2.0 * p["breath"]))
        pb_lfore.rotation_quaternion = m_lfore_inv_q @ w_lflex @ m_lfore_q

        factor_mul.inputs[1].default_value = p["glow"]
        cam.location = p["cam_loc"]
        cam.rotation_euler = (p["cam_target"] - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.ortho_scale = p["ortho_scale"]

        if frame is not None:
            pb_arm.keyframe_insert("rotation_euler", frame=frame)
            pb_fore.keyframe_insert("rotation_quaternion", frame=frame)
            pb_tw.keyframe_insert("rotation_euler", frame=frame)
            pb_hand.keyframe_insert("rotation_euler", frame=frame)
            pb_spine1.keyframe_insert("rotation_euler", frame=frame)
            pb_spine2.keyframe_insert("rotation_euler", frame=frame)
            pb_head.keyframe_insert("rotation_euler", frame=frame)
            pb_larm.keyframe_insert("rotation_euler", frame=frame)
            pb_lfore.keyframe_insert("rotation_quaternion", frame=frame)
            factor_mul.inputs[1].keyframe_insert("default_value", frame=frame)
            cam.keyframe_insert("location", frame=frame)
            cam.keyframe_insert("rotation_euler", frame=frame)
            cam.data.keyframe_insert("ortho_scale", frame=frame)

    if args.mode == "preview":
        # 1) Render 6 key diagnostic stills at 540x960 (16 samples) to inspect elbow tuck, swing & supination
        stills_dir = out_dir / "stills"
        stills_dir.mkdir(parents=True, exist_ok=True)
        sc.cycles.samples = 16
        sc.render.resolution_x = 540
        sc.render.resolution_y = 960
        key_moments = [
            ("01_bad_swing_peak.png", 1.05),
            ("02_bad_flared_wait.png", 6.65),
            ("03_tuck_glued_bottom.png", 7.95),
            ("04_mid_curl_supinate.png", 9.05),
            ("05_good_peak_glow.png", 11.40),
            ("06_eccentric_2s.png", 13.40),
        ]
        for fname, t_sec in key_moments:
            apply_pose(t_sec, frame=None)
            bpy.context.view_layer.update()
            sc.render.filepath = str(stills_dir / fname)
            bpy.ops.render.render(write_still=True)
            print(f"STILL OK: {fname} @ t={t_sec:.2f}s", flush=True)

        # 2) Fast 540x960 @ 12 fps (240 frames, 8 samples) draft video so user can verify full motion!
        fps = 12
        total_frames = duration * fps
        frames_dir = out_dir / "_preview_frames"
        frames_dir.mkdir(parents=True, exist_ok=True)
        sc.cycles.samples = 8
        sc.render.fps = fps
        sc.frame_start = 1
        sc.frame_end = total_frames
        for frame in range(1, total_frames + 1):
            apply_pose((frame - 1) / fps, frame=frame)
        sc.render.filepath = str(frames_dir / "frame_")
        bpy.ops.render.render(animation=True)
        out_mp4 = out_dir / "Male-V5-Curl-Short20s-Preview.mp4"
    else:
        fps = int(cfg.get("fps", 24))
        total_frames = duration * fps
        frames_dir = out_dir / "curl_frames_20s"
        frames_dir.mkdir(parents=True, exist_ok=True)
        sc.cycles.samples = 32
        sc.render.resolution_x = int(cfg["resolution"][0])
        sc.render.resolution_y = int(cfg["resolution"][1])
        sc.render.fps = fps
        sc.frame_start = 1
        sc.frame_end = total_frames
        for frame in range(1, total_frames + 1):
            apply_pose((frame - 1) / fps, frame=frame)
        sc.render.filepath = str(frames_dir / "frame_")
        bpy.ops.render.render(animation=True)
        out_mp4 = out_dir / "Male-V5-Curl-Short20s.mp4"

    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-framerate", str(fps),
            "-i", str(frames_dir / "frame_%04d.png"),
            "-c:v", "libx264", "-preset", "medium", "-crf", "17",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(out_mp4),
        ],
        check=True,
    )
    subprocess.run(
        ["ffmpeg", "-v", "error", "-xerror", "-i", str(out_mp4), "-f", "null", "-"],
        check=True,
    )
    info = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(out_mp4)]
        )
    )
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    print(
        f"RENDER OK ({args.mode}): {out_mp4} | {v['width']}x{v['height']} | "
        f"{v['nb_frames']} frames | {v['duration']} s",
        flush=True,
    )


if __name__ == "__main__":
    main()

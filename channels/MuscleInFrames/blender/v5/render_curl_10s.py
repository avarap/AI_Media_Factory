"""Animate and render a 10-second 9:16 (1080x1920 @ 24fps) dumbbell bicep curl clip.

Uses MIF-Male-V5.blend (54-bone rig with verified circular "O" grip and
Laplacian-smoothed anatomical bicep fibers), animates 3 controlled reps with
dynamic supination, synced bicep contraction glow, subtle breathing, shadow
catcher floor, and smooth camera push-in, then encodes an H.264 MP4.
"""
from math import cos, pi, radians
from pathlib import Path
import json
import subprocess
import sys

import bpy
from mathutils import Euler, Quaternion, Vector


def smoothstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def rep_phase(frame: int, frames_per_rep: int = 80) -> float:
    """Return curl contraction [0..1] for realistic gym tempo (1.15s up, 0.35s hold, 1.5s down, 0.33s pause)."""
    u = ((frame - 1) % frames_per_rep) / frames_per_rep
    if u < 0.35:
        return smoothstep(u / 0.35)
    if u < 0.46:
        return 1.0
    if u < 0.90:
        return 1.0 - smoothstep((u - 0.46) / 0.44)
    return 0.0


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


def main():
    blend_in = Path(sys.argv[-2]).resolve()
    out_mp4 = Path(sys.argv[-1]).resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    frames_dir = out_mp4.parent / "curl_frames_10s"
    frames_dir.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.open_mainfile(filepath=str(blend_in), use_scripts=False)
    sc = bpy.context.scene
    arm = next(o for o in sc.objects if o.type == "ARMATURE")
    athlete = next(o for o in sc.objects if o.type == "MESH" and o.name == "MIF_Athlete")
    cam = sc.camera

    enable_cuda(sc)
    sc.cycles.use_denoising = True
    sc.cycles.samples = 32
    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.resolution_percentage = 100
    sc.render.fps = 24
    sc.frame_start = 1
    sc.frame_end = 240
    sc.render.image_settings.file_format = "PNG"

    # Subtle contact shadow floor (matches warm studio background cleanly)
    bpy.ops.mesh.primitive_plane_add(size=12.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.object
    floor.name = "StudioFloor"
    floor.is_shadow_catcher = False
    fmat = bpy.data.materials.new("StudioFloorMat")
    fmat.use_nodes = True
    fbsdf = fmat.node_tree.nodes["Principled BSDF"]
    fbsdf.inputs["Base Color"].default_value = (0.91, 0.87, 0.85, 1.0)
    fbsdf.inputs["Roughness"].default_value = 0.95
    fbsdf.inputs["Emission Color"].default_value = (0.93, 0.89, 0.87, 1.0)
    fbsdf.inputs["Emission Strength"].default_value = 0.42
    floor.data.materials.append(fmat)

    # Find Biceps.R intensity multiplier node to animate contraction glow dynamically
    nt = athlete.data.materials[0].node_tree
    bicep_r_mix = nt.nodes["Biceps.R"]
    bicep_r_mix.mute = False
    # Trace back: Biceps.R.inputs[0] <- factor_skin <- factor_mul (inputs[1] is glow strength)
    factor_skin = bicep_r_mix.inputs[0].links[0].from_node
    factor_mul = factor_skin.inputs[0].links[0].from_node

    # Precompute ForeArm rest basis for clean world-space hinge flexion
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

    # Keyframe all 240 frames cleanly (no unexpected Bézier overshoot)
    for frame in range(1, 241):
        c = rep_phase(frame, frames_per_rep=80)  # 0.0 (extended) -> 1.0 (peak squeeze)
        t_sec = (frame - 1) / 24.0
        breath = 0.5 - 0.5 * cos(2.0 * pi * t_sec / 3.333)

        # Elbow flexion: 12 deg (controlled extension) -> 104 deg (peak bicep contraction)
        elbow_deg = 12.0 + 92.0 * c
        # Progressive supination as dumbbell rises (natural neutral->supinated curl)
        fore_sup = 6.0 + 18.0 * c
        tw_sup = 14.0 + 38.0 * c
        hand_sup = 6.0 + 14.0 * c

        # Slight shoulder stability tuck (elbow stays pinned by ribs, tiny natural anterior shift at peak)
        pb_arm.rotation_euler = Euler((radians(-3.0 - 3.5 * c), radians(8.0 + 7.0 * c), radians(-6.5)), "XYZ")
        pb_arm.keyframe_insert("rotation_euler", frame=frame)

        world_flex = Quaternion((1, 0, 0), -radians(elbow_deg))
        local_flex = m_fore_inv_q @ world_flex @ m_fore_q
        local_sup = Quaternion((0, 1, 0), radians(fore_sup))
        pb_fore.rotation_quaternion = local_flex @ local_sup
        pb_fore.keyframe_insert("rotation_quaternion", frame=frame)

        pb_tw.rotation_euler = Euler((0.0, radians(tw_sup), 0.0), "XYZ")
        pb_tw.keyframe_insert("rotation_euler", frame=frame)

        pb_hand.rotation_euler = Euler((radians(2.0), radians(hand_sup), radians(0.0)), "XYZ")
        pb_hand.keyframe_insert("rotation_euler", frame=frame)

        # Subtle natural torso breathing + focus gaze
        pb_spine1.rotation_euler = Euler((radians(-0.8 + 1.0 * breath), 0.0, radians(-0.6 * c)), "XYZ")
        pb_spine1.keyframe_insert("rotation_euler", frame=frame)
        pb_spine2.rotation_euler = Euler((radians(0.8 * breath), radians(-1.2 * c), 0.0), "XYZ")
        pb_spine2.keyframe_insert("rotation_euler", frame=frame)
        pb_head.rotation_euler = Euler((radians(2.0 * c), radians(2.5 * c), 0.0), "XYZ")
        pb_head.keyframe_insert("rotation_euler", frame=frame)

        # Relaxed left arm subtle balance
        pb_larm.rotation_euler = Euler((radians(3.0 + 1.5 * c), 0.0, radians(-9.0)), "XYZ")
        pb_larm.keyframe_insert("rotation_euler", frame=frame)
        w_lflex = Quaternion((1, 0, 0), -radians(12.0 + 3.0 * c))
        pb_lfore.rotation_quaternion = m_lfore_inv_q @ w_lflex @ m_lfore_q
        pb_lfore.keyframe_insert("rotation_quaternion", frame=frame)

        # Dynamic bicep activation glow synced to contraction (0.18 resting -> 1.45 peak!)
        factor_mul.inputs[1].default_value = 0.18 + 1.27 * (c ** 0.85)
        factor_mul.inputs[1].keyframe_insert("default_value", frame=frame)

        # Smooth subtle camera push-in on Rep 2 (frames 70..175) to highlight bicep & grip
        if frame < 65:
            zoom = 0.0
        elif frame < 105:
            zoom = smoothstep((frame - 65) / 40.0)
        elif frame < 165:
            zoom = 1.0
        elif frame < 205:
            zoom = 1.0 - smoothstep((frame - 165) / 40.0)
        else:
            zoom = 0.0

        # Subtle slow orbital parallax across the 10 seconds
        orbit = (frame - 1) / 239.0
        cam_x = -2.9 - 0.55 * zoom - 0.25 * (0.5 - 0.5 * cos(2.0 * pi * orbit))
        cam_y = -3.6 + 0.35 * zoom
        cam_z = 0.94 + 0.30 * zoom
        target = Vector((-0.14 * zoom, 0.0, 0.92 + 0.30 * zoom))
        cam.location = Vector((cam_x, cam_y, cam_z))
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.ortho_scale = 2.02 - 0.62 * zoom
        cam.keyframe_insert("location", frame=frame)
        cam.keyframe_insert("rotation_euler", frame=frame)
        cam.data.keyframe_insert("ortho_scale", frame=frame)

    # Render PNG sequence
    sc.render.filepath = str(frames_dir / "frame_")
    bpy.ops.render.render(animation=True)

    # Encode to crisp H.264 MP4 1080x1920 @ 24fps
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-framerate", "24",
            "-i", str(frames_dir / "frame_%04d.png"),
            "-c:v", "libx264", "-preset", "medium", "-crf", "17",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(out_mp4),
        ],
        check=True,
    )
    # Decode-verify the encoded MP4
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
        f"ENCODED OK: {out_mp4} | {v['width']}x{v['height']} | {v['codec_name']} | "
        f"{v['nb_frames']} frames | {v['duration']} s",
        flush=True,
    )


if __name__ == "__main__":
    main()

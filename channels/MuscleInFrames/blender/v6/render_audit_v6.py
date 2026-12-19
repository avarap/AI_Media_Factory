"""Multi-pose biomechanical stress-test and visual audit renderer for V6 MPFB2 rigs.

Poses the 163-bone MakeHuman default rig using world-space anatomical direction
aiming + 2:1 scapulohumeral elevation + real 5-finger circular dumbbell grip,
and renders 4 stress-test diagnostics on Cycles CUDA GPU:
  1. press90        : 90-degree overhead press with dumbbells & delt glow
  2. overhead180    : full 180-degree overhead reach (extreme armpit check)
  3. deep_squat     : deep athletic squat (inner thighs, knees, hip crease, feet)
  4. curl_grip_glow : tucked bicep curl + 5-finger circular grip + striated orange glow
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys
import traceback

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector


def enable_cuda(sc: bpy.types.Scene) -> None:
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "CUDA"
        prefs.get_devices()
        cuda_devs = [d for d in prefs.devices if d.type == "CUDA"]
        if cuda_devs:
            for d in prefs.devices:
                d.use = d.type == "CUDA"
            sc.cycles.device = "GPU"
            return
    except Exception:
        pass
    sc.cycles.device = "CPU"


def find_rig_and_body() -> tuple[bpy.types.Object, bpy.types.Object]:
    arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    if arm is None:
        raise RuntimeError("No Armature object found in .blend")
    body = next((o for o in bpy.data.objects if o.type == "MESH" and ".body" in o.name.lower()), None)
    if body is None:
        body = max((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
    return arm, body


def reset_pose(arm: bpy.types.Object) -> None:
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        pb.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()


def set_glows(body: bpy.types.Object, glow_map: dict[str, float]) -> None:
    mat = body.active_material
    if not mat or not mat.use_nodes:
        return
    for n in mat.node_tree.nodes:
        if n.type == "VALUE" and n.name.startswith("MIF_Glow_"):
            mname = n.name[len("MIF_Glow_") :]
            n.outputs[0].default_value = float(glow_map.get(mname, 0.0))


def aim_bone_world(arm: bpy.types.Object, bone_name: str, target_dir_world: Vector, roll_deg: float = 0.0) -> None:
    """Rotate pose bone cleanly so its +Y axis points along target_dir_world (+ optional axial roll)."""
    pb = arm.pose.bones.get(bone_name)
    if pb is None:
        return
    bpy.context.view_layer.update()
    mw = arm.matrix_world
    cur_mat_world = mw @ pb.matrix
    cur_y = (cur_mat_world.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized()
    tgt = target_dir_world.normalized()
    delta_q_world = cur_y.rotation_difference(tgt)

    # Convert world delta into bone-local space (applied on top of existing rotation_quaternion)
    rot_world_3 = cur_mat_world.to_3x3().normalized()
    delta_local_mat = rot_world_3.inverted() @ delta_q_world.to_matrix() @ rot_world_3
    delta_local_q = delta_local_mat.to_quaternion()
    roll_q = Quaternion((0.0, 1.0, 0.0), math.radians(roll_deg))
    pb.rotation_quaternion = (pb.rotation_quaternion @ delta_local_q @ roll_q).normalized()
    bpy.context.view_layer.update()


def rotate_bone_world_axis(arm: bpy.types.Object, bone_name: str, axis_world: Vector, angle_deg: float) -> None:
    """Rotate pose bone around an arbitrary world-space axis by angle_deg."""
    pb = arm.pose.bones.get(bone_name)
    if pb is None or abs(angle_deg) < 1e-4:
        return
    bpy.context.view_layer.update()
    mw = arm.matrix_world
    rot_world_3 = (mw @ pb.matrix).to_3x3().normalized()
    q_world = Quaternion(axis_world.normalized(), math.radians(angle_deg))
    q_local = (rot_world_3.inverted() @ q_world.to_matrix() @ rot_world_3).to_quaternion()
    pb.rotation_quaternion = (pb.rotation_quaternion @ q_local).normalized()
    bpy.context.view_layer.update()


def curl_hand_grip(arm: bpy.types.Object, side: str, tightness: float = 1.0) -> None:
    """Natural 5-finger circular dumbbell grip (thumb wraps opposite index/middle, zero penetration!)."""
    # In MPFB default rig, fingers curl inward around their local X axis (positive X curls toward palm!)
    # Let's check curl direction dynamically using palm normal from wrist -> finger3-1 and index->pinky!
    bpy.context.view_layer.update()
    mw = arm.matrix_world
    pb_idx = arm.pose.bones.get(f"finger2-1.{side}")
    pb_pnk = arm.pose.bones.get(f"finger5-1.{side}")
    pb_wr = arm.pose.bones.get(f"wrist.{side}")
    if not (pb_idx and pb_pnk and pb_wr):
        return
    p_wr = mw @ pb_wr.head
    p_idx = mw @ pb_idx.head
    p_pnk = mw @ pb_pnk.head
    fwd = (p_idx - p_wr).normalized()
    across = (p_pnk - p_idx).normalized()
    # Palm normal: for R (-X side), across points +Y or -Y; check cross product toward body center (-X for L, +X for R)
    palm_n = fwd.cross(across).normalized()
    if side == "R" and palm_n.x < 0:
        palm_n = -palm_n
    if side == "L" and palm_n.x > 0:
        palm_n = -palm_n

    # Curl axis for fingers 2..5: perpendicular to finger direction and palm normal
    for f_idx, (a1, a2, a3) in [(2, (64, 72, 46)), (3, (68, 76, 48)), (4, (70, 78, 50)), (5, (68, 74, 48))]:
        for seg, deg in [(1, a1), (2, a2), (3, a3)]:
            bn = f"finger{f_idx}-{seg}.{side}"
            pb = arm.pose.bones.get(bn)
            if pb is None:
                continue
            bpy.context.view_layer.update()
            b_dir = ((mw @ pb.matrix).to_3x3() @ Vector((0, 1, 0))).normalized()
            bend_axis = b_dir.cross(palm_n)
            if bend_axis.length > 1e-4:
                rotate_bone_world_axis(arm, bn, bend_axis, deg * tightness)

    # Thumb (finger1-1/2/3): oppose across front of handle forming a clean O-ring with index (NO pointing down!)
    t1 = arm.pose.bones.get(f"finger1-1.{side}")
    if t1 is not None:
        bpy.context.view_layer.update()
        # Aim thumb diagonally across palm toward index/middle tips (clean circular grip!)
        target_t1 = (fwd * 0.62 + palm_n * 0.58 + across * 0.52).normalized()
        aim_bone_world(arm, f"finger1-1.{side}", target_t1, roll_deg=0.0)
        for seg, deg in [(2, 42.0), (3, 52.0)]:
            bn = f"finger1-{seg}.{side}"
            pb = arm.pose.bones.get(bn)
            if pb is None:
                continue
            bpy.context.view_layer.update()
            b_dir = ((mw @ pb.matrix).to_3x3() @ Vector((0, 1, 0))).normalized()
            bend_axis = b_dir.cross((palm_n * 0.7 + across * 0.7).normalized())
            if bend_axis.length > 1e-4:
                rotate_bone_world_axis(arm, bn, bend_axis, deg * tightness)


def create_studio_dumbbell(name: str, studio_cfg: dict) -> bpy.types.Object:
    """Create a sleek studio dumbbell with matte iron plates, orange accent rings, and chrome knurled grip."""
    pal = studio_cfg["palette"]

    def simple_mat(mname: str, rgb: list[float], metallic: float, rough: float) -> bpy.types.Material:
        m = bpy.data.materials.new(mname)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*rgb, 1.0)
        b.inputs["Metallic"].default_value = metallic
        b.inputs["Roughness"].default_value = rough
        return m

    mat_iron = simple_mat(f"{name}_Iron", pal["dumbbell_iron"], 0.15, 0.42)
    mat_orange = simple_mat(f"{name}_Accent", pal["dumbbell_accent"], 0.05, 0.35)
    mat_chrome = simple_mat(f"{name}_Chrome", pal["dumbbell_chrome"], 0.92, 0.24)

    parts = []
    # Handle along local Z axis (length 0.145 m, radius 0.0155 m)
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.0155, depth=0.145, location=(0, 0, 0))
    h = bpy.context.active_object
    h.data.materials.append(mat_chrome)
    parts.append(h)

    # Plates + orange accent rings on both ends
    for sgn in (-1.0, 1.0):
        bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.068, depth=0.036, location=(0, 0, sgn * 0.090))
        pl = bpy.context.active_object
        pl.data.materials.append(mat_iron)
        parts.append(pl)

        bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.060, depth=0.004, location=(0, 0, sgn * 0.109))
        ring = bpy.context.active_object
        ring.data.materials.append(mat_orange)
        parts.append(ring)

        bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.048, depth=0.006, location=(0, 0, sgn * 0.111))
        cap = bpy.context.active_object
        cap.data.materials.append(mat_iron)
        parts.append(cap)

    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    db = bpy.context.active_object
    db.name = name
    for poly in db.data.polygons:
        poly.use_smooth = True
    return db


def attach_dumbbell_to_hand(db: bpy.types.Object, arm: bpy.types.Object, side: str) -> None:
    """Position dumbbell handle cleanly inside the cupped palm along the index-to-pinky axis."""
    bpy.context.view_layer.update()
    mw = arm.matrix_world
    p_wr = mw @ arm.pose.bones[f"wrist.{side}"].head
    p_idx = mw @ arm.pose.bones[f"finger2-1.{side}"].head
    p_mid = mw @ arm.pose.bones[f"finger3-1.{side}"].head
    p_pnk = mw @ arm.pose.bones[f"finger5-1.{side}"].head
    p_mid2 = mw @ arm.pose.bones[f"finger3-2.{side}"].head

    # Handle axis runs from index knuckle to pinky knuckle
    handle_axis = (p_pnk - p_idx).normalized()
    # Palm center sits right between base knuckles and middle phalanx
    palm_center = p_mid * 0.50 + p_mid2 * 0.35 + p_wr * 0.15
    # Nudge slightly into the palm pocket toward curled fingers
    fwd = (p_mid - p_wr).normalized()
    palm_n = fwd.cross(handle_axis).normalized()
    # Make sure palm_n points toward p_mid2 curl direction
    if (p_mid2 - p_mid).dot(palm_n) < 0:
        palm_n = -palm_n
    handle_pos = palm_center + palm_n * 0.015

    # Align dumbbell local Z to handle_axis
    rot_q = Vector((0.0, 0.0, 1.0)).rotation_difference(handle_axis)
    db.location = handle_pos
    db.rotation_mode = "QUATERNION"
    db.rotation_quaternion = rot_q
    bpy.context.view_layer.update()


def ground_character_feet(arm: bpy.types.Object) -> None:
    """Shift root Z so the lowest point of the shoes/feet rests cleanly on z = 0."""
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    min_z = 999.0
    for obj in bpy.data.objects:
        if obj.type != "MESH" or obj.name == "MIF_Studio_Floor":
            continue
        if "shoe" in obj.name.lower() or ".body" in obj.name.lower():
            eo = obj.evaluated_get(deps)
            m = eo.to_mesh()
            mw = eo.matrix_world
            zs = [(mw @ v.co).z for v in m.vertices]
            if zs:
                min_z = min(min_z, min(zs))
            eo.to_mesh_clear()
    if min_z < 900.0:
        pb_root = arm.pose.bones.get("root")
        if pb_root is not None:
            # Move root along world Z
            rot3 = (arm.matrix_world @ pb_root.matrix).to_3x3().normalized()
            pb_root.location += rot3.inverted() @ Vector((0.0, 0.0, -min_z))
            bpy.context.view_layer.update()


def apply_pose(arm: bpy.types.Object, pose_id: str) -> None:
    reset_pose(arm)

    if pose_id == "press90":
        # Natural 90-degree dumbbell shoulder press (2:1 scapulohumeral rhythm!)
        for suf, sgn in [("R", -1.0), ("L", 1.0)]:
            # Elevate clavicle ~16 deg so trapezius & armpit stay anatomically smooth!
            aim_bone_world(arm, f"clavicle.{suf}", Vector((sgn * 0.94, -0.08, 0.30)))
            aim_bone_world(arm, f"shoulder01.{suf}", Vector((sgn * 0.96, -0.10, 0.22)))
            # Upper arm horizontal out in scapular plane (~15 deg forward, slight upward tilt)
            aim_bone_world(arm, f"upperarm01.{suf}", Vector((sgn * 0.96, -0.22, 0.14)), roll_deg=sgn * -18.0)
            # Share axial external rotation onto upperarm02 so bicep/deltoid never pinch!
            rotate_bone_world_axis(arm, f"upperarm02.{suf}", Vector((sgn * 0.96, -0.22, 0.14)), sgn * -24.0)
            # Forearm vertical upward, palms forward!
            aim_bone_world(arm, f"lowerarm01.{suf}", Vector((sgn * 0.05, -0.06, 0.995)), roll_deg=sgn * -15.0)
            aim_bone_world(arm, f"wrist.{suf}", Vector((sgn * 0.04, -0.06, 0.996)))
            curl_hand_grip(arm, suf, tightness=0.95)

    elif pose_id == "overhead180":
        # Full 180-degree overhead reach with proper 30-deg clavicle elevation + external rotation (no bicep twist bulge!)
        for suf, sgn in [("R", -1.0), ("L", 1.0)]:
            aim_bone_world(arm, f"clavicle.{suf}", Vector((sgn * 0.86, -0.05, 0.50)))
            aim_bone_world(arm, f"shoulder01.{suf}", Vector((sgn * 0.82, -0.06, 0.56)))
            aim_bone_world(arm, f"upperarm01.{suf}", Vector((sgn * 0.14, -0.06, 0.988)), roll_deg=sgn * 25.0)
            rotate_bone_world_axis(arm, f"upperarm02.{suf}", Vector((sgn * 0.14, -0.06, 0.988)), sgn * 32.0)
            aim_bone_world(arm, f"lowerarm01.{suf}", Vector((sgn * 0.08, -0.04, 0.996)), roll_deg=sgn * 12.0)
            aim_bone_world(arm, f"wrist.{suf}", Vector((sgn * 0.06, -0.03, 0.998)))

    elif pose_id == "deep_squat":
        # Deep athletic squat: knees tracking slightly outward over toes, braced spine, arms forward!
        # Slight upright athletic torso lean (~28 deg forward around world +X -> Wait: -Y is front, so +X tilts head toward -Y!)
        # Wait: right-hand rule around +X: +Z rotates toward -Y! Let's verify: (0,0,1) rotated +30 deg around (1,0,0) -> (0, -sin30, cos30) = FRONT!
        rotate_bone_world_axis(arm, "root", Vector((1, 0, 0)), 22.0)
        for sp, ang in [("spine05", 3.0), ("spine04", 3.0), ("spine03", 2.0), ("spine02", -2.0), ("spine01", -3.0)]:
            rotate_bone_world_axis(arm, sp, Vector((1, 0, 0)), ang)
        rotate_bone_world_axis(arm, "neck01", Vector((1, 0, 0)), -12.0)
        rotate_bone_world_axis(arm, "head", Vector((1, 0, 0)), -10.0)

        for suf, sgn in [("R", -1.0), ("L", 1.0)]:
            # Thighs angled forward (-Y), slightly below parallel (-Z 0.08), knees tracking 20 deg outward (sgn * 0.34)
            aim_bone_world(arm, f"upperleg01.{suf}", Vector((sgn * 0.34, -0.935, -0.07)))
            # Shins angled slightly forward (-Y) and down (-Z) to grounded feet
            aim_bone_world(arm, f"lowerleg01.{suf}", Vector((sgn * 0.10, -0.34, -0.935)))
            # Feet flat on floor pointing forward & slightly turned out (~16 deg)
            aim_bone_world(arm, f"foot.{suf}", Vector((sgn * 0.27, -0.96, 0.02)))
            # Arms reached forward for counterbalance
            aim_bone_world(arm, f"clavicle.{suf}", Vector((sgn * 0.92, -0.35, 0.15)))
            aim_bone_world(arm, f"upperarm01.{suf}", Vector((sgn * 0.06, -0.97, -0.22)))
            aim_bone_world(arm, f"lowerarm01.{suf}", Vector((sgn * -0.02, -0.99, -0.10)))

        ground_character_feet(arm)

    elif pose_id == "curl_grip_glow":
        # Textbook right-arm dumbbell bicep curl: elbow tucked snugly at ribs, forearm curled ~104 deg, PALM UP!
        aim_bone_world(arm, "clavicle.R", Vector((-0.98, -0.06, 0.12)))
        aim_bone_world(arm, "upperarm01.R", Vector((-0.07, -0.14, -0.988)))
        aim_bone_world(arm, "lowerarm01.R", Vector((-0.05, -0.93, 0.36)))
        # Dynamically rotate lowerarm02.R + wrist.R so the palm normal genuinely points UP (+Z)!
        bpy.context.view_layer.update()
        mw = arm.matrix_world
        fore_dir = ((mw @ arm.pose.bones["lowerarm01.R"].matrix).to_3x3() @ Vector((0, 1, 0))).normalized()
        p_wr = mw @ arm.pose.bones["wrist.R"].head
        p_idx = mw @ arm.pose.bones["finger2-1.R"].head
        p_pnk = mw @ arm.pose.bones["finger5-1.R"].head
        # Current palm normal: check signed angle needed around fore_dir to aim palm upward (+Z)
        fwd = (p_idx - p_wr).normalized()
        across = (p_pnk - p_idx).normalized()
        palm_cur = fwd.cross(across).normalized()
        # Verify palm_cur is inward/palm side (for right hand, pinky->index cross fwd = palm)
        if palm_cur.dot(Vector((1, 0, 0))) < 0:
            palm_cur = -palm_cur
        # Project palm_cur and desired up (+Z slightly backward toward shoulder) onto plane perpendicular to fore_dir
        up_des = Vector((0.0, 0.25, 0.96)).normalized()
        a_proj = (palm_cur - fore_dir * palm_cur.dot(fore_dir)).normalized()
        b_proj = (up_des - fore_dir * up_des.dot(fore_dir)).normalized()
        cos_a = max(-1.0, min(1.0, a_proj.dot(b_proj)))
        sin_a = fore_dir.dot(a_proj.cross(b_proj))
        sup_deg = math.degrees(math.atan2(sin_a, cos_a))
        rotate_bone_world_axis(arm, "lowerarm02.R", fore_dir, sup_deg * 0.72)
        rotate_bone_world_axis(arm, "wrist.R", fore_dir, sup_deg * 0.28)
        curl_hand_grip(arm, "R", tightness=1.0)

        # Left arm relaxed by hip
        aim_bone_world(arm, "upperarm01.L", Vector((0.20, -0.05, -0.978)))
        aim_bone_world(arm, "lowerarm01.L", Vector((0.14, -0.18, -0.974)))
        curl_hand_grip(arm, "L", tightness=0.35)


def run_audit(blend_path: Path, poses_path: Path, studio_path: Path, out_dir: Path, prefix: str) -> None:
    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    sc = bpy.context.scene
    enable_cuda(sc)

    poses_cfg = json.loads(poses_path.read_text(encoding="utf-8"))
    studio_cfg = json.loads(studio_path.read_text(encoding="utf-8"))
    arm, body = find_rig_and_body()

    sc.cycles.samples = int(poses_cfg.get("samples", 32))
    sc.cycles.use_denoising = True
    res_x, res_y = poses_cfg.get("resolution", [720, 1280])
    sc.render.resolution_x = int(res_x)
    sc.render.resolution_y = int(res_y)
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"

    # Dedicated audit camera
    cdata = bpy.data.cameras.new("Cam_Audit")
    cam = bpy.data.objects.new("Cam_Audit", cdata)
    sc.collection.objects.link(cam)
    sc.camera = cam

    # Create two reusable studio dumbbells (hidden when unused)
    db_r = create_studio_dumbbell("MIF_Dumbbell_R", studio_cfg)
    db_l = create_studio_dumbbell("MIF_Dumbbell_L", studio_cfg)

    out_dir.mkdir(parents=True, exist_ok=True)
    for pcfg in poses_cfg["poses"]:
        pid = pcfg["id"]
        print(f"Rendering stress-test pose '{pid}' for {prefix}...", flush=True)
        apply_pose(arm, pid)
        set_glows(body, pcfg.get("glow", {}))

        dbs = set(pcfg.get("dumbbells", []))
        db_r.hide_render = "R" not in dbs
        db_r.hide_viewport = "R" not in dbs
        db_l.hide_render = "L" not in dbs
        db_l.hide_viewport = "L" not in dbs
        if "R" in dbs:
            attach_dumbbell_to_hand(db_r, arm, "R")
        if "L" in dbs:
            attach_dumbbell_to_hand(db_l, arm, "L")

        # Dynamic height offset so both 1.68 m female and 1.84 m male frame cleanly head-to-toe!
        sh_z_cur = (arm.matrix_world @ arm.pose.bones["upperarm01.R"].head).z
        z_shift = max(0.0, sh_z_cur - 1.38) if pid != "deep_squat" else 0.0
        loc = Vector(pcfg["camera_location"])
        tgt = Vector(pcfg["camera_target"])
        loc.z += z_shift
        tgt.z += z_shift
        cam.location = loc
        direction = tgt - cam.location
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = float(pcfg.get("lens", 70.0))

        sc.render.filepath = str(out_dir / f"{prefix}_{pid}.png")
        bpy.ops.render.render(write_still=True)
        print(f"Saved {sc.render.filepath}", flush=True)


def main(argv: list[str]) -> int:
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    parser = argparse.ArgumentParser(description="Render V6 multi-pose stress-test audit")
    parser.add_argument("--blend", required=True, type=Path)
    parser.add_argument("--poses", required=True, type=Path)
    parser.add_argument("--studio", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--prefix", required=True, type=str)
    args = parser.parse_args(argv)
    run_audit(args.blend.resolve(), args.poses.resolve(), args.studio.resolve(), args.out_dir.resolve(), args.prefix)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv))
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)

"""Build a reusable 84-bone biomechanical V5 rig from a static or rigged Meshy GLB.

Key features:
- Watertight glTF UV-seam welding (preserves loop UVs & textures 100%).
- 84 anatomical bones with `mixamorig:`-compatible core names plus biomechanical
  upgrades:
    * Core (10): Root, Hips, Spine, Spine1, Spine2, Spine3, Neck, NeckUpper, Head, HeadTop
    * Torso/Shoulder helpers (6): Left/Right Scapula, Shoulder (clavicle), Pec
    * Arms & Twist (10): Left/Right Arm, ArmTwist, ForeArm, ForeArmTwist, Hand
    * Full 5-finger + Metacarpal hands (40): Thumb/Index/Middle/Ring/Pinky (Meta + 1/2/3) x 2
    * Legs, Glutes, Twist & Articulated Feet (18): Left/Right Glute, UpLeg, UpLegTwist,
      Leg, LegTwist, Foot, Heel, ToeBase, ToeTip
- Two-stage pro skinning:
    1) Clean 28-bone core heat weighting (`ARMATURE_AUTO`) so Blender's heat solver
       never glitches on helper/twist/finger bones.
    2) Strict bilateral leg isolation below the crotch (zero inner-thigh bridging even
       when legs are close in rest pose!) + smooth analytical weight redistribution to
       all twist bones, scapula/pec/glute volume carriers, heel/toe pads, metacarpals,
       and individual 5-finger chains.
- `Preserve Volume` + `CorrectiveSmooth` (length-weighted, 6 iterations).
- Multi-muscle anatomical highlight shaders (`Biceps.R/L`, `Delts.R/L`, `Quads.R/L`,
  `Glutes.R/L`) with longitudinal `FlexUV` fibers and skin-gated SSS.
- Optional 4-pose stress-test renders (open athletic stance, deep squat, overhead press,
  and dumbbell bicep curl with circular "O" grip).
"""
import argparse
from math import radians
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector


def clamp01(x: np.ndarray | float):
    return np.clip(x, 0.0, 1.0)


def smooth(x: np.ndarray | float):
    t = clamp01(x)
    return t * t * (3.0 - 2.0 * t)


def world_verts(obj) -> np.ndarray:
    mesh = obj.data
    n = len(mesh.vertices)
    co = np.empty(n * 3, dtype=np.float64)
    mesh.vertices.foreach_get("co", co)
    co = co.reshape(n, 3)
    mw = np.array(obj.matrix_world, dtype=np.float64)
    return co @ mw[:3, :3].T + mw[:3, 3]


def mesh_adjacency(mesh):
    n = len(mesh.vertices)
    edges = np.empty(len(mesh.edges) * 2, dtype=np.int32)
    mesh.edges.foreach_get("vertices", edges)
    edges = edges.reshape(-1, 2)
    adj = [[] for _ in range(n)]
    for a, b in edges:
        adj[a].append(b)
        adj[b].append(a)
    return adj, edges


def weld_uv_seams(obj) -> int:
    """Weld glTF UV-split coincident vertices while preserving loop UVs & textures."""
    before = len(obj.data.vertices)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=1e-4)
    bpy.ops.object.mode_set(mode="OBJECT")
    after = len(obj.data.vertices)
    print(f"Welded glTF UV seams: {before} -> {after} watertight vertices", flush=True)
    return after


def separate_fused_inner_thighs(obj) -> bool:
    """Surgically separate a Meshy fused inner-thigh bridge below the true anatomical crotch.

    Uses Blender's EXACT Boolean Difference with a smooth arch-topped cutter whose UVs
    are mapped to a clean charcoal leggings texel, followed by localized Taubin smoothing
    so the newly separated inner thighs are watertight, rounded, and texture-matched.
    """
    mesh = obj.data
    verts = world_verts(obj)
    z_min, z_max = float(verts[:, 2].min()), float(verts[:, 2].max())
    h = z_max - z_min

    edges = np.empty(len(mesh.edges) * 2, dtype=np.int32)
    mesh.edges.foreach_get("vertices", edges)
    edges = edges.reshape(-1, 2)
    xa, xb = verts[edges[:, 0], 0], verts[edges[:, 1], 0]
    cross_mask = ((xa < 0.0) & (xb > 0.0)) | ((xa > 0.0) & (xb < 0.0))
    c_edges = edges[cross_mask]
    c_mid = 0.5 * (verts[c_edges[:, 0]] + verts[c_edges[:, 1]])

    z_bridge_bot = None
    z_true_crotch = None
    for zt in np.linspace(z_min + 0.38 * h, z_min + 0.52 * h, 57):
        band = c_mid[np.abs(c_mid[:, 2] - zt) < 0.008]
        if len(band) >= 4:
            if z_bridge_bot is None:
                z_bridge_bot = float(zt)
            y_span = float(band[:, 1].max() - band[:, 1].min())
            if y_span > 0.115:
                z_true_crotch = float(zt)
                break

    if z_bridge_bot is None or z_true_crotch is None or (z_true_crotch - z_bridge_bot) < 0.025:
        print("Inner thighs already cleanly separated (no fused bridge detected)", flush=True)
        return False

    print(
        f"Detected fused inner-thigh bridge: z=[{z_bridge_bot:.3f} .. {z_true_crotch:.3f}] m "
        f"({(z_true_crotch - z_bridge_bot) * 100:.1f} cm tall) -> separating cleanly",
        flush=True,
    )

    # Sample a clean leggings UV coordinate right below the bridge on the right inner thigh
    u_leg, v_leg = 0.5, 0.5
    if mesh.uv_layers.active:
        cand = np.where(
            (verts[:, 2] > z_bridge_bot - 0.045)
            & (verts[:, 2] < z_bridge_bot - 0.010)
            & (verts[:, 0] < -0.025)
            & (verts[:, 0] > -0.070)
            & (verts[:, 1] < -0.01)
        )[0]
        if len(cand):
            target_vi = int(cand[0])
            uv_data = mesh.uv_layers.active.data
            for loop in mesh.loops:
                if loop.vertex_index == target_vi:
                    u_leg, v_leg = float(uv_data[loop.index].uv[0]), float(uv_data[loop.index].uv[1])
                    break

    # Build a smooth arch-topped vertical capsule cutter at x=0 spanning the fused bridge
    # Arch radius = half_w so the top of the cut forms a smooth rounded crotch arch!
    half_w = 0.0095  # ~1.9 cm total opening, rounds smoothly to a natural ~1.4 cm gap after smoothing
    z_arch_top = z_true_crotch - 0.002
    z_cut_bot = z_bridge_bot - 0.050
    y_front = -0.145
    y_back = 0.095

    import bmesh
    bm = bmesh.new()
    # Create smooth cross-section profile in (X, Z) extruded along Y: rounded semicircular arch on top!
    n_arch = 16
    prof_pts = []
    for k in range(n_arch + 1):
        ang = np.pi * k / n_arch  # 0 (+X) -> pi (-X)
        px = half_w * float(np.cos(ang))
        pz = (z_arch_top - half_w) + half_w * float(np.sin(ang))
        prof_pts.append((px, pz))
    # Taper slightly wider at the bottom exit so no sharp lip hangs down
    prof_pts.append((-half_w * 1.15, z_cut_bot))
    prof_pts.append((half_w * 1.15, z_cut_bot))

    # Build Y slices for clean triangulation along the inner-thigh walls
    n_y = 14
    ys = np.linspace(y_front, y_back, n_y)
    rings = []
    for yv in ys:
        ring = [bm.verts.new((px, float(yv), pz)) for (px, pz) in prof_pts]
        rings.append(ring)
    m_pts = len(prof_pts)
    for j in range(n_y - 1):
        r0, r1 = rings[j], rings[j + 1]
        for k in range(m_pts):
            kn = (k + 1) % m_pts
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
    # Cap front & back faces of the closed manifold cutter
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    c_mesh = bpy.data.meshes.new("ThighGapCutterMesh")
    bm.to_mesh(c_mesh)
    bm.free()
    cutter = bpy.data.objects.new("ThighGapCutter", c_mesh)
    bpy.context.scene.collection.objects.link(cutter)

    # Match athlete material & charcoal-leggings UV on the cutter so Boolean cap faces inherit exact color!
    if obj.data.materials:
        c_mesh.materials.append(obj.data.materials[0])
    uv_layer = c_mesh.uv_layers.new(name=mesh.uv_layers.active.name if mesh.uv_layers.active else "UVMap")
    for loop in c_mesh.loops:
        uv_layer.data[loop.index].uv = (u_leg, v_leg)

    # Apply EXACT Boolean Difference
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bmod = obj.modifiers.new("SeparateThighs", "BOOLEAN")
    bmod.operation = "DIFFERENCE"
    bmod.solver = "EXACT"
    bmod.object = cutter
    bpy.ops.object.modifier_apply(modifier=bmod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)
    bpy.data.meshes.remove(c_mesh)

    # Clean up tiny degenerate slivers and apply localized Taubin smoothing around the cut
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=5e-4)
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Smooth ONLY vertices near the cut so inner-thigh edges round softly into natural cylindrical thighs
    mesh = obj.data
    verts = world_verts(obj)
    _, edges_new = mesh_adjacency(mesh)
    a_idx, b_idx = edges_new[:, 0], edges_new[:, 1]
    deg = np.bincount(a_idx, minlength=len(verts)) + np.bincount(b_idx, minlength=len(verts))
    deg = np.maximum(deg, 1)[:, None]

    # Soft region mask around the cut (|x| < 3.4 cm, z in [z_bridge_bot - 3cm, z_arch_top + 2cm])
    mask = (
        smooth((0.034 - np.abs(verts[:, 0])) / 0.016)
        * smooth((verts[:, 2] - (z_bridge_bot - 0.032)) / 0.022)
        * smooth(((z_arch_top + 0.022) - verts[:, 2]) / 0.018)
        * smooth((0.11 - verts[:, 1]) / 0.03)
    )
    mw_inv = np.array(obj.matrix_world.inverted(), dtype=np.float64)
    pos = verts.copy()
    # Taubin smoothing (shrink + inflate) rounds sharp boolean edges without collapsing volume!
    for _ in range(10):
        for lam in (0.45, -0.42):
            acc = np.zeros_like(pos)
            np.add.at(acc, a_idx, pos[b_idx])
            np.add.at(acc, b_idx, pos[a_idx])
            avg = acc / deg
            pos = pos + (lam * mask[:, None]) * (avg - pos)

    local_pos = pos @ mw_inv[:3, :3].T + mw_inv[:3, 3]
    mesh.vertices.foreach_set("co", local_pos.ravel())
    mesh.update()
    bpy.ops.object.shade_smooth()
    print(f"Separated inner thighs cleanly -> {len(mesh.vertices)} watertight vertices", flush=True)
    return True


def detect_landmarks(verts: np.ndarray, adj: list[list[int]]) -> dict:
    """Measure exact anatomical joint landmarks directly from the normalized watertight mesh."""
    z_min, z_max = float(verts[:, 2].min()), float(verts[:, 2].max())
    h = z_max - z_min

    # Detect exact anatomical crotch height: lowest Z where edges cross x=0 doesn't need edges here;
    # use inner-thigh gap falling below 1.2 cm in the [0.35..0.52] height band
    z_crotch = z_min + 0.425 * h
    for frac in np.linspace(0.35, 0.50, 61):
        zt = z_min + frac * h
        band = verts[np.abs(verts[:, 2] - zt) < 0.008]
        left = band[band[:, 0] > 0.002]
        right = band[band[:, 0] < -0.002]
        if len(left) and len(right):
            gap = float(left[:, 0].min()) - float(right[:, 0].max())
            if gap < 0.008:
                z_crotch = float(zt)
                break

    def slice_center(x_lo, x_hi, z_target, dz=0.016, fallback=(0.0, 0.0, 0.0)):
        b = verts[(verts[:, 0] >= x_lo) & (verts[:, 0] <= x_hi) & (np.abs(verts[:, 2] - z_target) < dz)]
        if not len(b):
            return np.array(fallback, dtype=np.float64)
        return np.array([float(b[:, 0].mean()), float(b[:, 1].mean()), z_target], dtype=np.float64)

    # Torso centerline from hips (just above crotch) up to crown + hair top
    z_hips = z_crotch + 0.055 * h
    z_neck_base = z_min + 0.752 * h
    z_head_base = z_min + 0.812 * h
    # Head crown (front face/skull excluding high bun behind y > +0.06)
    head_front = verts[(verts[:, 2] > z_head_base) & (verts[:, 1] < 0.04) & (np.abs(verts[:, 0]) < 0.12)]
    z_crown = float(np.percentile(head_front[:, 2], 98)) if len(head_front) else z_min + 0.90 * h
    bun_top = verts[verts[:, 2] > z_max - 0.04]
    p_head_top = np.array([0.0, float(bun_top[:, 1].mean()) if len(bun_top) else 0.02, z_max - 0.015])

    spine_zs = np.linspace(z_hips + 0.025 * h, z_neck_base, 5)
    hips_c = slice_center(-0.15, 0.15, z_hips, fallback=(0.0, -0.01, z_hips))
    hips_c[0] = 0.0
    sp_pts = []
    for zt in spine_zs:
        c = slice_center(-0.13, 0.13, float(zt), fallback=(0.0, -0.04, float(zt)))
        c[0] = 0.0
        sp_pts.append(c)

    neck_mid = slice_center(-0.08, 0.08, 0.5 * (z_neck_base + z_head_base), fallback=(0.0, -0.035, 0.5 * (z_neck_base + z_head_base)))
    neck_mid[0] = 0.0
    head_base = slice_center(-0.09, 0.09, z_head_base, fallback=(0.0, -0.038, z_head_base))
    head_base[0] = 0.0
    head_crown = np.array([0.0, head_base[1] + 0.008, z_crown])

    # Bilateral arms, hands (all 5 fingers!), legs & feet
    sides = {}
    for side, sgn in (("Right", -1.0), ("Left", 1.0)):
        # Leg centers: ankle, knee, hip
        z_ankle = z_min + 0.070 * h
        z_knee = z_min + 0.272 * h
        z_hip_j = z_crotch + 0.040 * h

        if sgn < 0:
            x_leg_lo, x_leg_hi = -0.26, -0.01
        else:
            x_leg_lo, x_leg_hi = 0.01, 0.26

        ankle = slice_center(x_leg_lo, x_leg_hi, z_ankle, fallback=(sgn * 0.15, 0.02, z_ankle))
        knee = slice_center(x_leg_lo, x_leg_hi, z_knee, fallback=(sgn * 0.12, 0.04, z_knee))
        # Hip joint sits slightly medial & centered inside upper thigh/pelvis
        hip_slice = slice_center(x_leg_lo, x_leg_hi, z_hip_j, fallback=(sgn * 0.10, -0.005, z_hip_j))
        hip = np.array([sgn * max(0.082, min(0.115, abs(hip_slice[0]) * 0.90)), hip_slice[1], z_hip_j])

        # Foot landmarks (heel, ball, toe tip)
        foot_v = verts[(verts[:, 0] >= x_leg_lo) & (verts[:, 0] <= x_leg_hi) & (verts[:, 2] < z_min + 0.055 * h)]
        y_toe = float(np.percentile(foot_v[:, 1], 2)) if len(foot_v) else -0.15
        y_heel = float(np.percentile(foot_v[:, 1], 97)) if len(foot_v) else 0.11
        foot_x = float(ankle[0])
        ball = np.array([foot_x, y_toe * 0.52, z_min + 0.018 * h])
        toe_tip = np.array([foot_x, y_toe * 0.95, z_min + 0.014 * h])
        heel = np.array([foot_x, y_heel * 0.85, z_min + 0.018 * h])

        # Glute center (posterior upper hip)
        glute_v = verts[(verts[:, 0] >= x_leg_lo) & (verts[:, 0] <= x_leg_hi) & (verts[:, 2] > z_crotch) & (verts[:, 2] < z_hips + 0.04 * h) & (verts[:, 1] > 0.02)]
        glute_tail = np.array([
            sgn * 0.095,
            float(np.percentile(glute_v[:, 1], 75)) if len(glute_v) else 0.095,
            z_crotch + 0.045 * h,
        ])
        glute_head = np.array([sgn * 0.060, 0.015, z_hips])

        # Arm profile from torso edge to fingertips
        arm_x_max = float(verts[:, 0].max()) if sgn > 0 else float(verts[:, 0].min())
        x_ext = abs(arm_x_max)
        # Shoulder sits near ~48% of half-span, elbow ~71%, wrist ~90%
        x_sh = sgn * (0.485 * x_ext)
        x_el = sgn * (0.715 * x_ext)
        x_wr = sgn * (0.905 * x_ext)

        def arm_pt(x_target, z_lo, z_hi, fallback):
            b = verts[(np.abs(verts[:, 0] - x_target) < 0.014) & (verts[:, 2] > z_lo) & (verts[:, 2] < z_hi)]
            if not len(b):
                return np.array(fallback, dtype=np.float64)
            return np.array([x_target, float(b[:, 1].mean()), float(b[:, 2].mean())], dtype=np.float64)

        elbow = arm_pt(x_el, z_min + 0.50 * h, z_min + 0.68 * h, (x_el, -0.005, z_min + 0.60 * h))
        mid_arm = arm_pt(0.5 * (x_sh + x_el), z_min + 0.56 * h, z_min + 0.76 * h, (0.5 * (x_sh + x_el), -0.010, z_min + 0.66 * h))
        # Extrapolate straight along humerus centerline into glenoid shoulder socket
        hum_dir = (mid_arm - elbow)
        t_sh = (x_sh - elbow[0]) / hum_dir[0] if abs(hum_dir[0]) > 1e-4 else 2.0
        shoulder = elbow + hum_dir * t_sh
        shoulder[2] = min(shoulder[2], z_neck_base - 0.025 * h)

        wrist = arm_pt(x_wr, z_min + 0.45 * h, z_min + 0.56 * h, (x_wr, -0.020, z_min + 0.50 * h))
        clavicle_head = np.array([sgn * 0.032, shoulder[1] - 0.008, shoulder[2] + 0.022 * h])

        # Scapula (posterior shoulder blade) and Pec (anterior upper chest)
        scap_head = np.array([sgn * 0.035, 0.025, shoulder[2] - 0.015 * h])
        scap_tail = np.array([sgn * 0.115, 0.055, shoulder[2] - 0.020 * h])
        pec_head = np.array([sgn * 0.030, -0.045, shoulder[2] - 0.035 * h])
        pec_tail = np.array([sgn * 0.115, -0.110, shoulder[2] - 0.045 * h])

        # Hand & 5 individual fingers (measured directly from the hand vertex cloud!)
        if sgn < 0:
            hand_mask = (verts[:, 0] < x_wr + 0.042) & (verts[:, 2] < wrist[2] + 0.01) & (verts[:, 2] > z_min + 0.38 * h)
        else:
            hand_mask = (verts[:, 0] > x_wr - 0.042) & (verts[:, 2] < wrist[2] + 0.01) & (verts[:, 2] > z_min + 0.38 * h)
        h_indices = np.where(hand_mask)[0]
        hverts = verts[h_indices]
        z_tip_min = float(hverts[:, 2].min()) if len(hverts) else wrist[2] - 0.17
        hand_len = wrist[2] - z_tip_min
        z_knuckle = wrist[2] - 0.45 * hand_len

        # Find exact separated Thumb component via BFS on the lower hand (z < wrist - 0.52*hand_len)
        z_th_cut = wrist[2] - 0.52 * hand_len
        sub_h = set(int(idx) for idx in h_indices if verts[idx, 2] < z_th_cut)
        seen_h = set()
        h_comps = []
        for vi in sub_h:
            if vi in seen_h:
                continue
            q = [vi]; seen_h.add(vi); comp = []
            while q:
                u = q.pop(); comp.append(u)
                for nb in adj[u]:
                    if nb in sub_h and nb not in seen_h:
                        seen_h.add(nb); q.append(nb)
            if len(comp) >= 15:
                h_comps.append(comp)
        # Most anterior (-Y mean) component is the exact Thumb; others are the 4 fingers!
        h_comps.sort(key=lambda c: float(verts[c, 1].mean()))
        thumb_comp = set(h_comps[0]) if len(h_comps) >= 2 else set()

        y_hand_min = float(np.percentile(hverts[:, 1], 1))
        y_hand_max = float(np.percentile(hverts[:, 1], 99))

        if thumb_comp:
            tv = verts[list(thumb_comp)]
            th_tip = np.array([float(tv[:, 0].mean()), float(np.percentile(tv[:, 1], 15)), float(tv[:, 2].min()) + 0.004])
            th_base = np.array([float(tv[:, 0].mean()) + sgn * 0.008, float(np.percentile(tv[:, 1], 88)), float(tv[:, 2].max()) + 0.025])
        else:
            th_tip = np.array([wrist[0] - sgn * 0.025, y_hand_min + 0.008, wrist[2] - 0.62 * hand_len])
            th_base = np.array([wrist[0] - sgn * 0.006, wrist[1] - 0.018, wrist[2] - 0.16 * hand_len])

        th_meta = np.array([0.65 * wrist[0] + 0.35 * th_base[0], 0.45 * wrist[1] + 0.55 * th_base[1], wrist[2] - 0.16 * hand_len])
        th_cmc = th_meta + 0.42 * (th_tip - th_meta)
        th_mcp = th_meta + 0.68 * (th_tip - th_meta)
        th_ip = th_meta + 0.85 * (th_tip - th_meta)

        # 4 fingers strictly excluding Thumb component vertices
        four_idx = [int(idx) for idx in h_indices if verts[idx, 2] < z_knuckle - 0.012 and int(idx) not in thumb_comp]
        four_v = verts[four_idx] if four_idx else hverts[hverts[:, 2] < z_knuckle - 0.012]
        y_f_lo = float(np.percentile(four_v[:, 1], 4)) if len(four_v) else y_hand_min + 0.24 * (y_hand_max - y_hand_min)
        y_f_hi = float(np.percentile(four_v[:, 1], 96)) if len(four_v) else y_hand_max - 0.004
        y_4 = np.linspace(y_f_lo + 0.006, y_f_hi - 0.005, 4)

        fingers = {"Thumb": [th_meta, th_cmc, th_mcp, th_ip, th_tip]}
        for fname, y_c in zip(("Index", "Middle", "Ring", "Pinky"), y_4):
            fv = four_v[np.abs(four_v[:, 1] - y_c) < 0.010]
            fx = float(fv[:, 0].mean()) if len(fv) else float(wrist[0] + sgn * 0.006)
            fz_tip = float(fv[:, 2].min()) + 0.003 if len(fv) else z_tip_min + 0.01
            p_meta = np.array([0.65 * wrist[0] + 0.35 * fx, 0.55 * wrist[1] + 0.45 * y_c, wrist[2] - 0.12 * hand_len])
            p_kn = np.array([fx, y_c, z_knuckle])
            f_len = p_kn[2] - fz_tip
            p_p2 = np.array([fx, y_c, p_kn[2] - 0.44 * f_len])
            p_p3 = np.array([fx, y_c, p_kn[2] - 0.74 * f_len])
            p_tip = np.array([fx, y_c, fz_tip])
            fingers[fname] = [p_meta, p_kn, p_p2, p_p3, p_tip]

        # Armpit crease X boundary (measured below shoulder where torso & arm separate)
        z_armpit = shoulder[2] - 0.075 * h
        armpit_band = verts[(np.abs(verts[:, 2] - (z_armpit - 0.025)) < 0.012) & (verts[:, 0] * sgn > 0.05)]
        if len(armpit_band):
            xs_sorted = np.sort(armpit_band[:, 0] * sgn)
            diffs = np.diff(xs_sorted)
            if len(diffs) and diffs.max() > 0.012:
                idx_g = int(np.argmax(diffs))
                x_torso_edge = float(0.5 * (xs_sorted[idx_g] + xs_sorted[idx_g + 1]))
            else:
                x_torso_edge = abs(float(shoulder[0])) * 0.80
        else:
            x_torso_edge = abs(float(shoulder[0])) * 0.80

        sides[side] = {
            "sgn": sgn,
            "clavicle_head": clavicle_head,
            "shoulder": shoulder,
            "elbow": elbow,
            "wrist": wrist,
            "hand_tail": np.array([wrist[0] + sgn * 0.005, float(y_4[1]), z_knuckle]),
            "scap_head": scap_head,
            "scap_tail": scap_tail,
            "pec_head": pec_head,
            "pec_tail": pec_tail,
            "glute_head": glute_head,
            "glute_tail": glute_tail,
            "hip": hip,
            "knee": knee,
            "ankle": ankle,
            "ball": ball,
            "toe_tip": toe_tip,
            "heel": heel,
            "fingers": fingers,
            "y_4": y_4,
            "z_knuckle": z_knuckle,
            "z_tip_min": z_tip_min,
            "hand_len": hand_len,
            "thumb_comp": thumb_comp,
            "x_torso_edge": x_torso_edge,
            "z_armpit": z_armpit,
        }

    return {
        "z_min": z_min,
        "z_max": z_max,
        "height": h,
        "z_crotch": z_crotch,
        "hips": hips_c,
        "spine_pts": sp_pts,
        "neck_mid": neck_mid,
        "head_base": head_base,
        "head_crown": head_crown,
        "head_top": p_head_top,
        "sides": sides,
    }


def create_84_bone_armature(lm: dict) -> tuple[bpy.types.Object, set[str]]:
    """Build the 84-bone biomechanical armature and return (arm_obj, core_deform_bone_names)."""
    arm_data = bpy.data.armatures.new("MIF_V5_Rig84")
    arm = bpy.data.objects.new("MIF_V5_Armature", arm_data)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones

    def add_bone(name: str, head, tail, parent: str | None = None, roll_axis=(0, -1, 0), connect: bool = False):
        b = eb.new(name)
        b.head = Vector(head)
        t = Vector(tail)
        if (t - b.head).length < 0.004:
            t = b.head + Vector((0, 0, 0.015))
        b.tail = t
        if parent is not None:
            b.parent = eb[parent]
            b.use_connect = connect
        b.align_roll(Vector(roll_axis))
        return b

    # 1. Core Spine & Head (10 bones)
    add_bone("mixamorig:Root", (0, 0, 0), (0, -0.18, 0), None, (0, 0, 1))
    sp = lm["spine_pts"]
    add_bone("mixamorig:Hips", lm["hips"], sp[0], "mixamorig:Root")
    add_bone("mixamorig:Spine", sp[0], sp[1], "mixamorig:Hips", connect=True)
    add_bone("mixamorig:Spine1", sp[1], sp[2], "mixamorig:Spine", connect=True)
    add_bone("mixamorig:Spine2", sp[2], sp[3], "mixamorig:Spine1", connect=True)
    add_bone("mixamorig:Spine3", sp[3], sp[4], "mixamorig:Spine2", connect=True)
    add_bone("mixamorig:Neck", sp[4], lm["neck_mid"], "mixamorig:Spine3", connect=True)
    add_bone("mixamorig:NeckUpper", lm["neck_mid"], lm["head_base"], "mixamorig:Neck", connect=True)
    add_bone("mixamorig:Head", lm["head_base"], lm["head_crown"], "mixamorig:NeckUpper", connect=True)
    add_bone("mixamorig:HeadTop", lm["head_crown"], lm["head_top"], "mixamorig:Head", connect=True)

    core_deform = {
        "mixamorig:Hips", "mixamorig:Spine", "mixamorig:Spine1",
        "mixamorig:Spine2", "mixamorig:Spine3", "mixamorig:Neck",
        "mixamorig:NeckUpper", "mixamorig:Head", "mixamorig:HeadTop",
    }

    # 2. Bilateral Shoulders, Arms, 5-Finger Hands + Metacarpals, Legs & Feet (74 bones)
    for side in ("Right", "Left"):
        s = lm["sides"][side]
        p = f"mixamorig:{side}"

        # Torso shoulder/chest helpers (3/side)
        add_bone(f"{p}Scapula", s["scap_head"], s["scap_tail"], "mixamorig:Spine3")
        add_bone(f"{p}Pec", s["pec_head"], s["pec_tail"], "mixamorig:Spine3")
        add_bone(f"{p}Shoulder", s["clavicle_head"], s["shoulder"], "mixamorig:Spine3")

        # Arm + UpperArmTwist + ForeArm + ForeArmTwist + Hand (5/side)
        arm_mid = 0.5 * (s["shoulder"] + s["elbow"])
        fore_mid = 0.5 * (s["elbow"] + s["wrist"])
        add_bone(f"{p}Arm", s["shoulder"], arm_mid, f"{p}Shoulder", connect=True)
        add_bone(f"{p}ArmTwist", arm_mid, s["elbow"], f"{p}Arm", connect=True)
        add_bone(f"{p}ForeArm", s["elbow"], fore_mid, f"{p}ArmTwist", connect=True)
        add_bone(f"{p}ForeArmTwist", fore_mid, s["wrist"], f"{p}ForeArm", connect=True)
        add_bone(f"{p}Hand", s["wrist"], s["hand_tail"], f"{p}ForeArmTwist", connect=True)

        # 5 fingers x (Meta + 1 + 2 + 3) = 20/side
        for fname in ("Thumb", "Index", "Middle", "Ring", "Pinky"):
            pts = s["fingers"][fname]
            roll = (s["sgn"], 0, 0) if fname != "Thumb" else (0, -1, 0)
            add_bone(f"{p}Hand{fname}Meta", pts[0], pts[1], f"{p}Hand", roll_axis=roll)
            add_bone(f"{p}Hand{fname}1", pts[1], pts[2], f"{p}Hand{fname}Meta", roll_axis=roll, connect=True)
            add_bone(f"{p}Hand{fname}2", pts[2], pts[3], f"{p}Hand{fname}1", roll_axis=roll, connect=True)
            add_bone(f"{p}Hand{fname}3", pts[3], pts[4], f"{p}Hand{fname}2", roll_axis=roll, connect=True)

        # Glute + UpLeg + UpLegTwist + Leg + LegTwist + Foot + Heel + ToeBase + ToeTip (9/side)
        thigh_mid = 0.5 * (s["hip"] + s["knee"])
        shin_mid = 0.5 * (s["knee"] + s["ankle"])
        add_bone(f"{p}Glute", s["glute_head"], s["glute_tail"], "mixamorig:Hips")
        add_bone(f"{p}UpLeg", s["hip"], thigh_mid, "mixamorig:Hips")
        add_bone(f"{p}UpLegTwist", thigh_mid, s["knee"], f"{p}UpLeg", connect=True)
        add_bone(f"{p}Leg", s["knee"], shin_mid, f"{p}UpLegTwist", connect=True)
        add_bone(f"{p}LegTwist", shin_mid, s["ankle"], f"{p}Leg", connect=True)
        add_bone(f"{p}Foot", s["ankle"], s["ball"], f"{p}LegTwist", roll_axis=(0, 0, 1), connect=True)
        add_bone(f"{p}Heel", s["ankle"], s["heel"], f"{p}Foot", roll_axis=(0, 0, 1))
        add_bone(f"{p}ToeBase", s["ball"], s["toe_tip"], f"{p}Foot", roll_axis=(0, 0, 1), connect=True)
        toe_ext = s["toe_tip"] + np.array([0.0, -0.025, 0.0])
        add_bone(f"{p}ToeTip", s["toe_tip"], toe_ext, f"{p}ToeBase", roll_axis=(0, 0, 1), connect=True)

        # Core bones enabled during Stage 1 heat skinning (using full-length proxy geometry!)
        core_deform.update({
            f"{p}Shoulder", f"{p}Arm", f"{p}ArmTwist",
            f"{p}ForeArm", f"{p}ForeArmTwist", f"{p}Hand",
            f"{p}UpLeg", f"{p}UpLegTwist", f"{p}Leg", f"{p}LegTwist",
            f"{p}Foot", f"{p}ToeBase",
        })

    # Disable deform on non-core helpers for clean Stage 1 heat weighting
    for b in eb:
        b.use_deform = b.name in core_deform

    total = len(eb)
    bpy.ops.object.mode_set(mode="OBJECT")
    print(f"Created biomechanical armature with {total} bones", flush=True)
    return arm, core_deform


def skin_and_refine_weights(obj, arm, lm: dict):
    """Two-stage skinning: bone heat core + strict bilateral leg split + twist/helper/5-finger weights."""
    # Stage 1: Automatic Bone Heat Weighting on the clean core chain
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")

    # Re-enable deform on all biomechanical bones except Root
    bpy.ops.object.mode_set(mode="EDIT")
    for b in arm.data.edit_bones:
        b.use_deform = (b.name != "mixamorig:Root")
    bpy.ops.object.mode_set(mode="OBJECT")

    # Ensure vertex groups exist for every deform bone
    for b in arm.data.bones:
        if b.use_deform and b.name not in obj.vertex_groups:
            obj.vertex_groups.new(name=b.name)

    mesh = obj.data
    verts = world_verts(obj)
    n_verts = len(verts)

    # Read all weights into a clean mutable dictionary per vertex for fast exact math
    vgs = obj.vertex_groups
    vg_names = [vg.name for vg in vgs]
    weights = [{} for _ in range(n_verts)]
    for v in mesh.vertices:
        d = {}
        for g in v.groups:
            if g.weight > 1e-4:
                d[vg_names[g.group]] = float(g.weight)
        weights[v.index] = d

    # ------------------------------------------------------------------
    # 1. STRICT BILATERAL LEG ISOLATION below crotch (fixes close thighs!)
    #    Zero Right-leg weight ever leaks onto Left leg (x > 0) and vice versa.
    # ------------------------------------------------------------------
    z_crotch = lm["z_crotch"]
    right_leg_bones = {"mixamorig:RightUpLeg", "mixamorig:RightUpLegTwist", "mixamorig:RightLeg", "mixamorig:RightLegTwist", "mixamorig:RightFoot", "mixamorig:RightToeBase"}
    left_leg_bones = {"mixamorig:LeftUpLeg", "mixamorig:LeftUpLegTwist", "mixamorig:LeftLeg", "mixamorig:LeftLegTwist", "mixamorig:LeftFoot", "mixamorig:LeftToeBase"}
    mirror_map = {
        "mixamorig:RightUpLeg": "mixamorig:LeftUpLeg",
        "mixamorig:RightUpLegTwist": "mixamorig:LeftUpLegTwist",
        "mixamorig:RightLeg": "mixamorig:LeftLeg",
        "mixamorig:RightLegTwist": "mixamorig:LeftLegTwist",
        "mixamorig:RightFoot": "mixamorig:LeftFoot",
        "mixamorig:RightToeBase": "mixamorig:LeftToeBase",
    }
    inv_mirror = {v: k for k, v in mirror_map.items()}

    transferred_leg_verts = 0
    for i in range(n_verts):
        if verts[i, 2] < z_crotch + 0.015:
            d = weights[i]
            if verts[i, 0] > 0.001:  # Strictly LEFT leg
                for rb in list(d.keys()):
                    if rb in right_leg_bones:
                        val = d.pop(rb)
                        lb = mirror_map[rb]
                        d[lb] = d.get(lb, 0.0) + val
                        transferred_leg_verts += 1
            elif verts[i, 0] < -0.001:  # Strictly RIGHT leg
                for lb in list(d.keys()):
                    if lb in left_leg_bones:
                        val = d.pop(lb)
                        rb = inv_mirror[lb]
                        d[rb] = d.get(rb, 0.0) + val
                        transferred_leg_verts += 1
    print(f"Strict bilateral leg isolation transferred {transferred_leg_verts} cross-thigh weights", flush=True)

    # ------------------------------------------------------------------
    # 1B. STRICT TORSO-VS-ARM ARMPIT ISOLATION (eliminates overhead bat-wings!)
    #     Samples the Base Color texture at vertex UVs to identify teal tank-top
    #     fabric + geometric armpit plane, keeping ribcage/tank-top cleanly on torso.
    # ------------------------------------------------------------------
    tank_top_verts = np.zeros(n_verts, dtype=bool)
    try:
        mat = obj.data.materials[0]
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        img_node = bsdf.inputs["Base Color"].links[0].from_node
        if img_node.type == "TEX_IMAGE" and img_node.image and mesh.uv_layers.active:
            img = img_node.image
            w_im, h_im = img.size[0], img.size[1]
            pix = np.empty(w_im * h_im * 4, dtype=np.float32)
            img.pixels.foreach_get(pix)
            pix = pix.reshape(h_im, w_im, 4)
            uv_data = mesh.uv_layers.active.data
            v_uv = np.zeros((n_verts, 2), dtype=np.float64)
            v_cnt = np.zeros(n_verts, dtype=np.int32)
            for loop in mesh.loops:
                vi = loop.vertex_index
                u_l, v_l = uv_data[loop.index].uv
                v_uv[vi, 0] += u_l
                v_uv[vi, 1] += v_l
                v_cnt[vi] += 1
            valid = v_cnt > 0
            v_uv[valid] /= v_cnt[valid, None]
            px = np.clip((v_uv[:, 0] % 1.0) * (w_im - 1), 0, w_im - 1).astype(np.int32)
            py = np.clip((v_uv[:, 1] % 1.0) * (h_im - 1), 0, h_im - 1).astype(np.int32)
            rgb = pix[py, px, :3]
            # Teal tank top strictly inside torso wall (NEVER reaches into upper arms -> zero hanging arm spikes!)
            max_torso_x = max(lm["sides"]["Right"]["x_torso_edge"], lm["sides"]["Left"]["x_torso_edge"]) + 0.008
            in_torso_box = (np.abs(verts[:, 0]) < max_torso_x) & (verts[:, 2] > lm["hips"][2] - 0.02) & (verts[:, 2] < lm["head_base"][2])
            tank_top_verts = in_torso_box & (rgb[:, 1] > rgb[:, 0] + 0.035) & (rgb[:, 2] > rgb[:, 0] + 0.035)
    except Exception as exc:
        print("Texture tank-top sampling skipped:", exc, flush=True)

    # Smooth raw heat weights across the shoulder/armpit transition FIRST
    adj_w, _ = mesh_adjacency(mesh)
    sh_zone = [
        i for i in range(n_verts)
        if (lm["sides"]["Right"]["z_armpit"] - 0.08 < verts[i, 2] < lm["sides"]["Right"]["shoulder"][2] + 0.09)
        and (0.09 < abs(verts[i, 0]) < 0.24)
    ]
    for _ in range(4):
        updates = {}
        for i in sh_zone:
            nbs = adj_w[i]
            if not nbs:
                continue
            acc = {k: val * 0.50 for k, val in weights[i].items()}
            w_nb = 0.50 / len(nbs)
            for nb in nbs:
                for k, val in weights[nb].items():
                    acc[k] = acc.get(k, 0.0) + val * w_nb
            updates[i] = acc
        for i, acc in updates.items():
            weights[i] = acc

    stripped_armpit = 0
    for side in ("Right", "Left"):
        s = lm["sides"][side]
        p = f"mixamorig:{side}"
        sgn = s["sgn"]
        x_sh = abs(float(s["shoulder"][0]))
        z_sh = float(s["shoulder"][2])
        x_edge = s["x_torso_edge"]
        z_pit = s["z_armpit"]
        arm_bones = (f"{p}Arm", f"{p}ArmTwist", f"{p}ForeArm", f"{p}ForeArmTwist", f"{p}Hand")
        for i in range(n_verts):
            v = verts[i]
            x_lat = v[0] * sgn
            if x_lat < 0.01:
                continue
            # Strictly interior ribcage ONLY (never reaches into inner upper-arm skin!)
            f_geo = float(smooth((x_edge - 0.002 - x_lat) / 0.016) * smooth((z_pit + 0.010 - v[2]) / 0.035))
            # Tank-top fabric stays 100% anchored to torso/clavicle -> ZERO teal wing under armpit!
            f_tex = 1.0 if (tank_top_verts[i] and v[2] < z_sh + 0.05) else 0.0
            f_torso = max(f_geo, f_tex)
            if f_torso > 0.02:
                d = weights[i]
                moved = 0.0
                for ab in arm_bones:
                    if ab in d:
                        take = d[ab] * f_torso
                        d[ab] -= take
                        moved += take
                if moved > 1e-4:
                    sh_frac = 0.22 * float(smooth((v[2] - (z_pit + 0.01)) / 0.09))
                    sp_rem = moved * (1.0 - sh_frac)
                    sp_frac = float(smooth((v[2] - (z_pit - 0.10)) / 0.14))
                    if sh_frac > 0.01:
                        d[f"{p}Shoulder"] = d.get(f"{p}Shoulder", 0.0) + moved * sh_frac
                    d["mixamorig:Spine2"] = d.get("mixamorig:Spine2", 0.0) + sp_rem * (1.0 - sp_frac)
                    d["mixamorig:Spine3"] = d.get("mixamorig:Spine3", 0.0) + sp_rem * sp_frac
                    stripped_armpit += 1

    # Gentle weight blend ONLY on non-tank-top skin near shoulder cap (never bleed back into teal!)
    skin_seam = [
        i for i in sh_zone
        if (not tank_top_verts[i]) and (abs(verts[i, 0]) > lm["sides"]["Right"]["x_torso_edge"] + 0.004)
    ]
    for _ in range(3):
        updates = {}
        for i in skin_seam:
            nbs = [nb for nb in adj_w[i] if not tank_top_verts[nb]]
            if not nbs:
                continue
            acc = {k: val * 0.60 for k, val in weights[i].items()}
            w_nb = 0.40 / len(nbs)
            for nb in nbs:
                for k, val in weights[nb].items():
                    acc[k] = acc.get(k, 0.0) + val * w_nb
            updates[i] = acc
        for i, acc in updates.items():
            weights[i] = acc
    print(f"Strict armpit/tank-top isolation cleaned {stripped_armpit} vertices (tank_top_verts={int(tank_top_verts.sum())})", flush=True)

    # ------------------------------------------------------------------
    # 2. SMOOTH TWIST RAMPS for Arm/ArmTwist, ForeArm/ForeArmTwist, UpLeg/UpLegTwist, Leg/LegTwist
    # ------------------------------------------------------------------
    for side in ("Right", "Left"):
        s = lm["sides"][side]
        p = f"mixamorig:{side}"
        pairs = [
            (f"{p}Arm", f"{p}ArmTwist", s["shoulder"], s["elbow"], 0.30, 0.82),
            (f"{p}ForeArm", f"{p}ForeArmTwist", s["elbow"], s["wrist"], 0.28, 0.84),
            (f"{p}UpLeg", f"{p}UpLegTwist", s["hip"], s["knee"], 0.32, 0.82),
            (f"{p}Leg", f"{p}LegTwist", s["knee"], s["ankle"], 0.32, 0.82),
        ]
        for b_prox, b_dist, p0, p1, t_lo, t_hi in pairs:
            axis = p1 - p0
            L2 = float(axis @ axis)
            for i in range(n_verts):
                d = weights[i]
                w_tot = d.get(b_prox, 0.0) + d.get(b_dist, 0.0)
                if w_tot < 1e-4:
                    continue
                t = float((verts[i] - p0) @ axis) / L2
                f_dist = float(smooth((t - t_lo) / (t_hi - t_lo)))
                d[b_prox] = w_tot * (1.0 - f_dist)
                d[b_dist] = w_tot * f_dist

        # ------------------------------------------------------------------
        # 3. LOCALIZED VOLUME HELPERS: Glute, Pec, Scapula, Heel, ToeTip
        # ------------------------------------------------------------------
        sgn = s["sgn"]
        for i in range(n_verts):
            d = weights[i]
            v = verts[i]
            # Glute helper (posterior pelvis/upper-hip region on matching side)
            if v[0] * sgn > 0.015 and v[1] > 0.025 and (z_crotch - 0.02 < v[2] < lm["hips"][2] + 0.08):
                w_src = d.get("mixamorig:Hips", 0.0) + d.get(f"{p}UpLeg", 0.0)
                if w_src > 0.25:
                    dist_g = np.linalg.norm(v - s["glute_tail"])
                    gf = float(smooth(1.0 - dist_g / 0.13)) * 0.42
                    if gf > 0.02:
                        scale_back = 1.0 - gf
                        if "mixamorig:Hips" in d:
                            d["mixamorig:Hips"] *= scale_back
                        if f"{p}UpLeg" in d:
                            d[f"{p}UpLeg"] *= scale_back
                        d[f"{p}Glute"] = w_src * gf

            # Pec helper (anterior upper chest)
            if v[0] * sgn > 0.015 and v[1] < -0.055 and (s["pec_tail"][2] - 0.09 < v[2] < s["shoulder"][2] + 0.02):
                w_src = d.get("mixamorig:Spine2", 0.0) + d.get("mixamorig:Spine3", 0.0)
                if w_src > 0.30:
                    dist_p = np.linalg.norm(v - s["pec_tail"])
                    pf = float(smooth(1.0 - dist_p / 0.12)) * 0.35
                    if pf > 0.02:
                        if "mixamorig:Spine2" in d:
                            d["mixamorig:Spine2"] *= (1.0 - pf)
                        if "mixamorig:Spine3" in d:
                            d["mixamorig:Spine3"] *= (1.0 - pf)
                        d[f"{p}Pec"] = w_src * pf

            # Scapula helper (posterior upper back)
            if v[0] * sgn > 0.015 and v[1] > 0.020 and (s["scap_tail"][2] - 0.09 < v[2] < s["shoulder"][2] + 0.03):
                w_src = d.get("mixamorig:Spine2", 0.0) + d.get("mixamorig:Spine3", 0.0)
                if w_src > 0.30:
                    dist_s = np.linalg.norm(v - s["scap_tail"])
                    sf = float(smooth(1.0 - dist_s / 0.11)) * 0.35
                    if sf > 0.02:
                        if "mixamorig:Spine2" in d:
                            d["mixamorig:Spine2"] *= (1.0 - sf)
                        if "mixamorig:Spine3" in d:
                            d["mixamorig:Spine3"] *= (1.0 - sf)
                        d[f"{p}Scapula"] = w_src * sf

            # Heel & ToeTip split from Foot / ToeBase
            if v[2] < s["ankle"][2] and v[0] * sgn > 0.02:
                w_f = d.get(f"{p}Foot", 0.0) + d.get(f"{p}ToeBase", 0.0)
                if w_f > 0.20:
                    if v[1] > 0.035:
                        hf = float(smooth((v[1] - 0.035) / 0.065)) * 0.65
                        d[f"{p}Heel"] = w_f * hf
                        if f"{p}Foot" in d:
                            d[f"{p}Foot"] *= (1.0 - hf)
                        if f"{p}ToeBase" in d:
                            d[f"{p}ToeBase"] *= (1.0 - hf)
                    elif v[1] < s["toe_tip"][1] + 0.045:
                        tf = float(smooth((s["toe_tip"][1] + 0.045 - v[1]) / 0.040)) * 0.70
                        d[f"{p}ToeTip"] = d.get(f"{p}ToeBase", 0.0) * tf
                        if f"{p}ToeBase" in d:
                            d[f"{p}ToeBase"] *= (1.0 - tf)

        # ------------------------------------------------------------------
        # 4. FULL 5-FINGER + METACARPAL WEIGHTING ON BOTH HANDS
        #    Uses exact BFS Thumb component + smooth web transition (zero crease/spike!)
        # ------------------------------------------------------------------
        wrist = s["wrist"]
        z_kn = s["z_knuckle"]
        y_4 = s["y_4"]
        th_pts = s["fingers"]["Thumb"]
        th_dir = th_pts[4] - th_pts[0]
        th_L2 = float(th_dir @ th_dir)
        thumb_comp = s["thumb_comp"]
        # Smooth distance from thumb axis vs Index axis for the palm web transition
        idx_pts = s["fingers"]["Index"]
        y_thumb_sep = 0.5 * (th_pts[2][1] + y_4[0])

        for i in range(n_verts):
            d = weights[i]
            w_hand = d.get(f"{p}Hand", 0.0)
            if w_hand < 0.05:
                continue
            v = verts[i]
            if v[2] > wrist[2] - 0.005:
                continue  # stay on Hand/ForeArmTwist at wrist crease

            # Smooth thumb ownership alpha: 1.0 inside isolated thumb tube, soft blend across palm web, 0.0 on fingers
            if i in thumb_comp:
                th_alpha = 1.0
            elif v[2] < z_kn - 0.012:
                th_alpha = 0.0
            else:
                # Upper palm web region: smooth transition from thumb side (-Y) to index side (+Y)
                th_alpha = float(smooth((y_thumb_sep + 0.012 - v[1]) / 0.024))

            d[f"{p}Hand"] = 0.0

            # Thumb contribution
            if th_alpha > 0.01:
                w_t = w_hand * th_alpha
                t_th = float((v - th_pts[0]) @ th_dir) / max(th_L2, 1e-6)
                if t_th < 0.28:
                    f_w = float(smooth((t_th - 0.02) / 0.26))
                    d[f"{p}Hand"] = d.get(f"{p}Hand", 0.0) + w_t * (1.0 - f_w)
                    d[f"{p}HandThumbMeta"] = d.get(f"{p}HandThumbMeta", 0.0) + w_t * f_w
                elif t_th < 0.54:
                    f_w = float(smooth((t_th - 0.28) / 0.26))
                    d[f"{p}HandThumbMeta"] = d.get(f"{p}HandThumbMeta", 0.0) + w_t * (1.0 - f_w)
                    d[f"{p}HandThumb1"] = d.get(f"{p}HandThumb1", 0.0) + w_t * f_w
                elif t_th < 0.78:
                    f_w = float(smooth((t_th - 0.54) / 0.24))
                    d[f"{p}HandThumb1"] = d.get(f"{p}HandThumb1", 0.0) + w_t * (1.0 - f_w)
                    d[f"{p}HandThumb2"] = d.get(f"{p}HandThumb2", 0.0) + w_t * f_w
                else:
                    f_w = float(smooth((t_th - 0.78) / 0.18))
                    d[f"{p}HandThumb2"] = d.get(f"{p}HandThumb2", 0.0) + w_t * (1.0 - f_w)
                    d[f"{p}HandThumb3"] = d.get(f"{p}HandThumb3", 0.0) + w_t * f_w

            # 4-finger + Metacarpal contribution
            f_rem = 1.0 - th_alpha
            if f_rem > 0.01:
                w_4 = w_hand * f_rem
                sigma = 0.0085 if v[2] < z_kn else 0.014
                d2 = (y_4 - v[1]) ** 2
                logits = -d2 / (2.0 * sigma * sigma)
                logits -= logits.max()
                ex = np.exp(logits)
                fy = ex / ex.sum()

                for k, fname in enumerate(("Index", "Middle", "Ring", "Pinky")):
                    fk = float(fy[k])
                    if fk < 0.01:
                        continue
                    pts = s["fingers"][fname]
                    z_meta = pts[0][2]
                    z_k = pts[1][2]
                    z_tip = pts[4][2]

                    if v[2] > z_k:
                        tm = float(smooth((z_meta - v[2]) / max(z_meta - z_k, 0.01)))
                        d[f"{p}Hand"] = d.get(f"{p}Hand", 0.0) + w_4 * fk * (1.0 - tm)
                        d[f"{p}Hand{fname}Meta"] = d.get(f"{p}Hand{fname}Meta", 0.0) + w_4 * fk * tm
                    else:
                        t_f = (z_k - v[2]) / max(z_k - z_tip, 0.01)
                        if t_f < 0.42:
                            tk = float(smooth(t_f / 0.14))
                            d[f"{p}Hand{fname}Meta"] = d.get(f"{p}Hand{fname}Meta", 0.0) + w_4 * fk * (1.0 - tk)
                            d[f"{p}Hand{fname}1"] = d.get(f"{p}Hand{fname}1", 0.0) + w_4 * fk * tk
                        elif t_f < 0.72:
                            t2 = float(smooth((t_f - 0.38) / 0.16))
                            d[f"{p}Hand{fname}1"] = d.get(f"{p}Hand{fname}1", 0.0) + w_4 * fk * (1.0 - t2)
                            d[f"{p}Hand{fname}2"] = d.get(f"{p}Hand{fname}2", 0.0) + w_4 * fk * t2
                        else:
                            t3 = float(smooth((t_f - 0.68) / 0.16))
                            d[f"{p}Hand{fname}2"] = d.get(f"{p}Hand{fname}2", 0.0) + w_4 * fk * (1.0 - t3)
                            d[f"{p}Hand{fname}3"] = d.get(f"{p}Hand{fname}3", 0.0) + w_4 * fk * t3

    # Write normalized weights cleanly back to Blender vertex groups
    for vg in vgs:
        vg.remove(range(n_verts))
    vg_by_name = {vg.name: vg for vg in vgs}
    for i, d in enumerate(weights):
        total_w = sum(val for val in d.values() if val > 1e-4)
        if total_w <= 1e-6:
            continue
        inv_t = 1.0 / total_w
        for bname, val in d.items():
            nv = val * inv_t
            if nv > 0.002 and bname in vg_by_name:
                vg_by_name[bname].add([i], nv, "REPLACE")

    # Enable Preserve Volume + Corrective Smooth for AAA joint deformation
    for mod in obj.modifiers:
        if mod.type == "ARMATURE":
            mod.use_deform_preserve_volume = True
    cs = obj.modifiers.new("CorrectiveSmooth", "CORRECTIVE_SMOOTH")
    cs.factor = 0.60
    cs.iterations = 10
    cs.smooth_type = "LENGTH_WEIGHTED"
    cs.use_only_smooth = False
    print("Finished 84-bone skinning + Preserve Volume + CorrectiveSmooth", flush=True)


def add_multi_muscle_masks_and_sss(obj, arm, lm: dict):
    """Add Laplacian-smoothed anatomical muscle masks (Biceps, Delts, Quads, Glutes) + SSS."""
    mesh = obj.data
    verts = world_verts(obj)
    _, edges = mesh_adjacency(mesh)
    mat = obj.data.materials[0]
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    base_tex_socket = bsdf.inputs["Base Color"].links[0].from_socket
    previous = base_tex_socket

    # Skin-gated SSS (warm peach skin H < 0.16, V > 0.30, S > 0.14)
    sep_hsv = nodes.new("ShaderNodeSeparateColor")
    sep_hsv.mode = "HSV"
    sep_hsv.location = (-560, 420)
    links.new(base_tex_socket, sep_hsv.inputs["Color"])

    hue_ok = nodes.new("ShaderNodeMath"); hue_ok.operation = "LESS_THAN"; hue_ok.inputs[1].default_value = 0.16
    val_ok = nodes.new("ShaderNodeMath"); val_ok.operation = "GREATER_THAN"; val_ok.inputs[1].default_value = 0.30
    sat_ok = nodes.new("ShaderNodeMath"); sat_ok.operation = "GREATER_THAN"; sat_ok.inputs[1].default_value = 0.14
    links.new(sep_hsv.outputs["Red"], hue_ok.inputs[0])
    links.new(sep_hsv.outputs["Blue"], val_ok.inputs[0])
    links.new(sep_hsv.outputs["Green"], sat_ok.inputs[0])

    s1 = nodes.new("ShaderNodeMath"); s1.operation = "MULTIPLY"
    skin_mask = nodes.new("ShaderNodeMath"); skin_mask.operation = "MULTIPLY"
    links.new(hue_ok.outputs[0], s1.inputs[0]); links.new(val_ok.outputs[0], s1.inputs[1])
    links.new(s1.outputs[0], skin_mask.inputs[0]); links.new(sat_ok.outputs[0], skin_mask.inputs[1])

    sss_w = nodes.new("ShaderNodeMath"); sss_w.operation = "MULTIPLY"; sss_w.inputs[1].default_value = 0.18
    links.new(skin_mask.outputs[0], sss_w.inputs[0])
    if "Subsurface Weight" in bsdf.inputs:
        links.new(sss_w.outputs[0], bsdf.inputs["Subsurface Weight"])
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.008
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.30

    # Compute vertex weights helper
    vgs = obj.vertex_groups
    def group_weights(names: list[str]) -> np.ndarray:
        w = np.zeros(len(verts), dtype=np.float64)
        idxs = {vgs[n].index for n in names if n in vgs}
        for v in mesh.vertices:
            for g in v.groups:
                if g.group in idxs:
                    w[v.index] += g.weight
        return w

    def laplacian_smooth(arr: np.ndarray, iters: int = 10) -> np.ndarray:
        m = arr.copy()
        a_idx, b_idx = edges[:, 0], edges[:, 1]
        deg = np.bincount(a_idx, minlength=len(m)) + np.bincount(b_idx, minlength=len(m))
        deg = np.maximum(deg, 1)
        for _ in range(iters):
            acc = np.zeros_like(m)
            np.add.at(acc, a_idx, m[b_idx])
            np.add.at(acc, b_idx, m[a_idx])
            m = 0.45 * m + 0.55 * (acc / deg)
        return m

    flex_uv = mesh.uv_layers.get("FlexUV") or mesh.uv_layers.new(name="FlexUV")
    uv_u = np.zeros(len(verts), dtype=np.float64)
    uv_v = np.zeros(len(verts), dtype=np.float64)

    muscle_specs = []
    for side, sfx in (("Right", "R"), ("Left", "L")):
        s = lm["sides"][side]
        p = f"mixamorig:{side}"
        sgn = s["sgn"]

        # 1. Biceps (anterior upper arm, skin-gated)
        w_arm = group_weights([f"{p}Arm", f"{p}ArmTwist"])
        p0, p1 = s["shoulder"], s["elbow"]
        ax = p1 - p0; L = np.linalg.norm(ax); ax_u = ax / L
        t = (verts - p0) @ ax_u / L
        radial = verts - (p0 + np.outer((verts - p0) @ ax_u, ax_u))
        r_len = np.maximum(np.linalg.norm(radial, axis=1), 1e-6)
        r_dir = radial / r_len[:, None]
        front = np.array([0.0, -1.0, 0.0]); front = front - front.dot(ax_u) * ax_u; front /= np.linalg.norm(front)
        lat = np.cross(ax_u, front)
        if lat[0] * sgn < 0:
            lat = -lat
        ang = np.arctan2(r_dir @ lat, r_dir @ front)
        m_bicep = smooth((t - 0.24) / 0.16) * smooth((0.86 - t) / 0.18) * smooth((np.cos(ang - 0.12) - 0.25) / 0.55) * (w_arm > 0.55)
        m_bicep = laplacian_smooth(m_bicep, 10)
        sel_b = m_bicep > 0.02
        uv_u[sel_b] = np.clip(t[sel_b], 0.0, 1.0)
        uv_v[sel_b] = (ang[sel_b] + np.pi) / (2.0 * np.pi)
        muscle_specs.append((f"Biceps.{sfx}", m_bicep, True, 0.65))

        # 2. Delts (lateral/anterior shoulder cap, skin-gated)
        m_delt = smooth((t + 0.15) / 0.18) * smooth((0.36 - t) / 0.16) * smooth((r_dir @ lat + 0.25) / 0.70) * (w_arm > 0.35)
        m_delt = laplacian_smooth(m_delt, 10)
        sel_d = (m_delt > 0.02) & (~sel_b)
        uv_u[sel_d] = np.clip(t[sel_d] + 0.2, 0.0, 1.0)
        uv_v[sel_d] = (ang[sel_d] + np.pi) / (2.0 * np.pi)
        muscle_specs.append((f"Delts.{sfx}", m_delt, True, 0.65))

        # 3. Quads (anterior thigh, works on leggings!)
        w_leg = group_weights([f"{p}UpLeg", f"{p}UpLegTwist"])
        q0, q1 = s["hip"], s["knee"]
        qax = q1 - q0; qL = np.linalg.norm(qax); qax_u = qax / qL
        qt = (verts - q0) @ qax_u / qL
        qrad = verts - (q0 + np.outer((verts - q0) @ qax_u, qax_u))
        qr_dir = qrad / np.maximum(np.linalg.norm(qrad, axis=1), 1e-6)[:, None]
        qfront = np.array([0.0, -1.0, 0.0]); qfront -= qfront.dot(qax_u) * qax_u; qfront /= np.linalg.norm(qfront)
        qlat = np.cross(qax_u, qfront)
        qang = np.arctan2(qr_dir @ qlat, qr_dir @ qfront)
        m_quad = smooth((qt - 0.16) / 0.16) * smooth((0.88 - qt) / 0.16) * smooth((qr_dir @ qfront - 0.18) / 0.55) * (w_leg > 0.55)
        m_quad = laplacian_smooth(m_quad, 10)
        sel_q = m_quad > 0.02
        uv_u[sel_q] = np.clip(qt[sel_q], 0.0, 1.0)
        uv_v[sel_q] = (qang[sel_q] + np.pi) / (2.0 * np.pi)
        muscle_specs.append((f"Quads.{sfx}", m_quad, False, 0.72))

        # 4. Glutes (posterior hip/glute, works on leggings!)
        w_gl = group_weights([f"{p}Glute", "mixamorig:Hips", f"{p}UpLeg"])
        dist_g = np.linalg.norm(verts - s["glute_tail"], axis=1)
        m_glute = smooth(1.0 - dist_g / 0.135) * (verts[:, 1] > 0.03) * (verts[:, 0] * sgn > 0.015) * (w_gl > 0.45)
        m_glute = laplacian_smooth(m_glute, 10)
        muscle_specs.append((f"Glutes.{sfx}", m_glute, False, 0.72))

    # Populate FlexUV layer
    for loop in mesh.loops:
        vi = loop.vertex_index
        flex_uv.data[loop.index].uv = (float(uv_u[vi]), float(uv_v[vi]))

    uv_node = nodes.new("ShaderNodeUVMap"); uv_node.uv_map = "FlexUV"
    wave = nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"; wave.bands_direction = "Y"; wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = 22.0
    wave.inputs["Distortion"].default_value = 1.4
    wave.inputs["Detail"].default_value = 1.2
    links.new(uv_node.outputs["UV"], wave.inputs["Vector"])

    fiber_col = nodes.new("ShaderNodeMix"); fiber_col.data_type = "RGBA"
    fiber_col.inputs[6].default_value = (0.98, 0.24, 0.04, 1.0)
    fiber_col.inputs[7].default_value = (1.00, 0.46, 0.12, 1.0)
    links.new(wave.outputs["Fac"], fiber_col.inputs[0])

    for idx_m, (mname, marr, is_skin_gated, strength) in enumerate(muscle_specs):
        ca = mesh.color_attributes.new(mname, "FLOAT_COLOR", "POINT")
        cols = np.empty((len(verts), 4), dtype=np.float32)
        cols[:, :3] = marr[:, None]
        cols[:, 3] = 1.0
        ca.data.foreach_set("color", cols.ravel())

        attr = nodes.new("ShaderNodeAttribute"); attr.attribute_name = mname
        fmul = nodes.new("ShaderNodeMath"); fmul.operation = "MULTIPLY"; fmul.use_clamp = True
        fmul.inputs[1].default_value = strength
        links.new(attr.outputs["Fac"], fmul.inputs[0])

        fac_out = fmul.outputs[0]
        if is_skin_gated:
            fskin = nodes.new("ShaderNodeMath"); fskin.operation = "MULTIPLY"
            links.new(fac_out, fskin.inputs[0])
            links.new(skin_mask.outputs[0], fskin.inputs[1])
            fac_out = fskin.outputs[0]

        mix = nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
        mix.name = mname; mix.label = mname
        mix.mute = True  # Muted by default until an exercise activates this muscle
        links.new(fac_out, mix.inputs[0])
        links.new(previous, mix.inputs[6])
        links.new(fiber_col.outputs[2], mix.inputs[7])
        previous = mix.outputs[2]

    links.new(previous, bsdf.inputs["Base Color"])
    print("Added 8 anatomical muscle masks (Biceps/Delts/Quads/Glutes L/R) + FlexUV + SSS", flush=True)


def build_dumbbell() -> bpy.types.Object:
    """Create sleek dark-metallic dumbbell with signature orange accent rings (scaled for female grip)."""
    parts = []
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.0138, depth=0.145)
    h = bpy.context.object; parts.append(h)
    for sz in (-0.088, 0.088):
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.056, depth=0.044, location=(0, 0, sz))
        p = bpy.context.object; parts.append(p)
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    db = bpy.context.object
    db.name = "Dumbbell_R"
    bpy.ops.object.shade_smooth()

    mat = bpy.data.materials.new("MIF_DumbbellMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.09, 0.10, 0.12, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.25
    bsdf.inputs["Roughness"].default_value = 0.36
    db.data.materials.append(mat)

    rmat = bpy.data.materials.new("MIF_DumbbellOrange")
    rmat.use_nodes = True
    rbsdf = rmat.node_tree.nodes["Principled BSDF"]
    rbsdf.inputs["Base Color"].default_value = (1.0, 0.42, 0.14, 1.0)
    rbsdf.inputs["Roughness"].default_value = 0.30
    db.data.materials.append(rmat)

    for sz in (-0.111, 0.111):
        bpy.ops.mesh.primitive_torus_add(major_segments=32, minor_segments=12, major_radius=0.045, minor_radius=0.004, location=(0, 0, sz))
        t = bpy.context.object
        t.data.materials.append(rmat)
        bpy.ops.object.select_all(action="DESELECT")
        t.select_set(True); db.select_set(True)
        bpy.context.view_layer.objects.active = db
        bpy.ops.object.join()
    return db


def setup_studio(sc):
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "CUDA"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = (d.type == "CUDA")
        sc.cycles.device = "GPU"
    except Exception:
        sc.cycles.device = "CPU"
    sc.cycles.use_denoising = True
    sc.cycles.samples = 24
    sc.render.resolution_x = 720
    sc.render.resolution_y = 1280
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"

    sc.world = bpy.data.worlds.new("StudioWorld")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.93, 0.89, 0.87, 1.0)
    bg.inputs[1].default_value = 0.72

    for name, loc, rot, energy, size in [
        ("Key", (-2.2, -3.0, 2.5), (radians(55), 0, radians(-35)), 180, 2.2),
        ("Fill", (2.6, -2.2, 1.8), (radians(65), 0, radians(45)), 85, 2.8),
        ("Rim", (0.5, 2.8, 2.4), (radians(-55), 0, radians(170)), 110, 2.0),
    ]:
        ld = bpy.data.lights.new(name, type="AREA"); ld.energy = energy; ld.size = size
        lo = bpy.data.objects.new(name, ld); sc.collection.objects.link(lo)
        lo.location = loc; lo.rotation_euler = rot

    cd = bpy.data.cameras.new("Camera"); cd.type = "ORTHO"; cd.ortho_scale = 2.05
    cam = bpy.data.objects.new("Camera", cd); sc.collection.objects.link(cam); sc.camera = cam

    bpy.ops.mesh.primitive_plane_add(size=12.0, location=(0.0, 0.0, 0.0))
    fl = bpy.context.object; fl.name = "StudioFloor"
    fm = bpy.data.materials.new("StudioFloorMat"); fm.use_nodes = True
    fb = fm.node_tree.nodes["Principled BSDF"]
    fb.inputs["Base Color"].default_value = (0.82, 0.78, 0.76, 1.0)
    fb.inputs["Roughness"].default_value = 0.96
    fb.inputs["Emission Color"].default_value = (0.85, 0.81, 0.79, 1.0)
    fb.inputs["Emission Strength"].default_value = 0.06
    fl.data.materials.append(fm)
    return cam


def reset_pose(arm):
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = Quaternion((1, 0, 0, 0))
        pb.location = Vector((0, 0, 0))


def world_rot_bone(arm, bname: str, axis_world: tuple, deg: float, post_local_y_deg: float = 0.0):
    pb = arm.pose.bones[bname]
    pb.rotation_mode = "QUATERNION"
    m = (arm.matrix_world @ pb.bone.matrix_local).to_3x3()
    q_w = Quaternion(Vector(axis_world).normalized(), radians(deg))
    q_loc = m.inverted().to_quaternion() @ q_w @ m.to_quaternion()
    if abs(post_local_y_deg) > 1e-4:
        q_loc = q_loc @ Quaternion((0, 1, 0), radians(post_local_y_deg))
    pb.rotation_quaternion = q_loc


def set_muscles(obj, active: list[str], strength: float = 1.15):
    nt = obj.data.materials[0].node_tree
    for name in ("Biceps.R", "Biceps.L", "Delts.R", "Delts.L", "Quads.R", "Quads.L", "Glutes.R", "Glutes.L"):
        node = nt.nodes.get(name)
        if not node:
            continue
        node.mute = name not in active
        if name in active:
            # Find multiplier node upstream
            src = node.inputs[0].links[0].from_node
            if src.type == "MATH" and src.inputs[1].is_linked:
                src = src.inputs[0].links[0].from_node
            if src.type == "MATH":
                src.inputs[1].default_value = strength


def render_stress_tests(sc, arm, obj, cam, db, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    db.hide_render = True

    # 1. Athletic open stance (proves legs open cleanly with zero thigh web!)
    reset_pose(arm)
    set_muscles(obj, [])
    world_rot_bone(arm, "mixamorig:RightUpLeg", (0, -1, 0), -5.0, post_local_y_deg=-4.0)
    world_rot_bone(arm, "mixamorig:LeftUpLeg", (0, -1, 0), +5.0, post_local_y_deg=+4.0)
    world_rot_bone(arm, "mixamorig:RightFoot", (0, -1, 0), +5.0)
    world_rot_bone(arm, "mixamorig:LeftFoot", (0, -1, 0), -5.0)
    world_rot_bone(arm, "mixamorig:RightArm", (0, -1, 0), +9.0)
    world_rot_bone(arm, "mixamorig:LeftArm", (0, -1, 0), -9.0)
    world_rot_bone(arm, "mixamorig:RightForeArm", (1, 0, 0), -10.0)
    world_rot_bone(arm, "mixamorig:LeftForeArm", (1, 0, 0), -10.0)
    bpy.context.view_layer.update()
    cam.location = Vector((-0.6, -3.8, 0.92))
    cam.rotation_euler = (Vector((0.0, 0.0, 0.90)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = 2.02
    sc.render.filepath = str(out_dir / "01_stance_open.png")
    bpy.ops.render.render(write_still=True)

    # 2. Deep athletic squat (tests Hips, Spine1-3, Glutes, UpLeg/Leg/Foot/Heel + Quads/Glutes masks!)
    reset_pose(arm)
    set_muscles(obj, ["Quads.R", "Quads.L", "Glutes.R", "Glutes.L"], strength=1.10)
    # Lower hips and tilt torso forward naturally while keeping feet planted!
    arm.pose.bones["mixamorig:Hips"].location = Vector((0.0, -0.34, 0.16))
    world_rot_bone(arm, "mixamorig:Spine", (1, 0, 0), +10.0)
    world_rot_bone(arm, "mixamorig:Spine1", (1, 0, 0), +9.0)
    world_rot_bone(arm, "mixamorig:Spine2", (1, 0, 0), +6.0)
    world_rot_bone(arm, "mixamorig:Neck", (1, 0, 0), -14.0)
    world_rot_bone(arm, "mixamorig:Head", (1, 0, 0), -8.0)
    # Wide hip abduction + flexion + knee bend + ankle dorsiflexion
    for side, sgn in (("Right", -1.0), ("Left", 1.0)):
        p = f"mixamorig:{side}"
        pb_u = arm.pose.bones[f"{p}UpLeg"]
        m_u = (arm.matrix_world @ pb_u.bone.matrix_local).to_3x3()
        q_w = Quaternion(Vector((0, -1, 0)), radians(sgn * 14.0)) @ Quaternion(Vector((1, 0, 0)), radians(-82.0))
        pb_u.rotation_quaternion = m_u.inverted().to_quaternion() @ q_w @ m_u.to_quaternion()
        world_rot_bone(arm, f"{p}UpLegTwist", (0, 0, 1), sgn * 8.0)
        world_rot_bone(arm, f"{p}Leg", (1, 0, 0), +98.0)
        world_rot_bone(arm, f"{p}Foot", (1, 0, 0), -18.0)
        # Arms extended forward for athletic bodyweight squat balance
        pb_a = arm.pose.bones[f"{p}Arm"]
        m_a = (arm.matrix_world @ pb_a.bone.matrix_local).to_3x3()
        qa = Quaternion(Vector((1, 0, 0)), radians(-72.0)) @ Quaternion(Vector((0, -1, 0)), radians(-sgn * 16.0))
        pb_a.rotation_quaternion = m_a.inverted().to_quaternion() @ qa @ m_a.to_quaternion()
        world_rot_bone(arm, f"{p}ForeArm", (1, 0, 0), -16.0)
    bpy.context.view_layer.update()
    # Ground lowest foot vertex cleanly onto z=0
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg); em = ev.to_mesh()
    min_z = min((obj.matrix_world @ v.co).z for v in em.vertices)
    ev.to_mesh_clear()
    arm.pose.bones["mixamorig:Hips"].location.y -= min_z
    bpy.context.view_layer.update()

    cam.location = Vector((-2.6, -2.9, 0.78))
    cam.rotation_euler = (Vector((0.0, 0.0, 0.72)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = 1.75
    sc.render.filepath = str(out_dir / "02_squat_quads_glutes.png")
    bpy.ops.render.render(write_still=True)

    # 3. Overhead reach (true 2:1 scapulohumeral rhythm: clavicle 24 deg + humerus 92 deg + 1-DOF elbow hinge!)
    reset_pose(arm)
    set_muscles(obj, ["Delts.R", "Delts.L"], strength=0.85)
    world_rot_bone(arm, "mixamorig:RightUpLeg", (0, -1, 0), -4.5)
    world_rot_bone(arm, "mixamorig:LeftUpLeg", (0, -1, 0), +4.5)
    world_rot_bone(arm, "mixamorig:RightFoot", (0, -1, 0), +4.5)
    world_rot_bone(arm, "mixamorig:LeftFoot", (0, -1, 0), -4.5)
    for side, sgn in (("Right", -1.0), ("Left", 1.0)):
        p = f"mixamorig:{side}"
        # Scapulohumeral rhythm: elevate clavicle + scapula naturally with arm abduction!
        world_rot_bone(arm, f"{p}Shoulder", (0, -1, 0), sgn * 24.0)
        world_rot_bone(arm, f"{p}Scapula", (0, -1, 0), sgn * 16.0)
        # Clean glenohumeral elevation + gentle external rotation (distributed across Arm + ArmTwist)
        world_rot_bone(arm, f"{p}Arm", (0, -1, 0), sgn * 92.0, post_local_y_deg=-sgn * 14.0)
        world_rot_bone(arm, f"{p}ArmTwist", (0, 0, 1), 0.0, post_local_y_deg=-sgn * 14.0)
        # Anatomical 1-DOF elbow hinge flexion ONLY (never sideways valgus!)
        pb_f = arm.pose.bones[f"{p}ForeArm"]
        pb_f.rotation_mode = "XYZ"
        pb_f.rotation_euler = Euler((radians(10.0), 0.0, 0.0), "XYZ")
    bpy.context.view_layer.update()
    cam.location = Vector((-1.1, -3.8, 1.12))
    cam.rotation_euler = (Vector((0.0, 0.0, 1.08)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = 2.18
    sc.render.filepath = str(out_dir / "03_press_overhead.png")
    bpy.ops.render.render(write_still=True)

    # 3b. Classic 90-deg shoulder press start (tests deltoid/armpit + anatomical elbow bend at shoulder height!)
    reset_pose(arm)
    set_muscles(obj, ["Delts.R", "Delts.L"], strength=0.88)
    world_rot_bone(arm, "mixamorig:RightUpLeg", (0, -1, 0), -4.5)
    world_rot_bone(arm, "mixamorig:LeftUpLeg", (0, -1, 0), +4.5)
    world_rot_bone(arm, "mixamorig:RightFoot", (0, -1, 0), +4.5)
    world_rot_bone(arm, "mixamorig:LeftFoot", (0, -1, 0), -4.5)
    for side, sgn in (("Right", -1.0), ("Left", 1.0)):
        p = f"mixamorig:{side}"
        world_rot_bone(arm, f"{p}Shoulder", (0, -1, 0), sgn * 12.0)
        world_rot_bone(arm, f"{p}Scapula", (0, -1, 0), sgn * 8.0)
        # Abduct arm to horizontal (68 deg from A-pose) + external rotation so forearms point UP!
        pb_a = arm.pose.bones[f"{p}Arm"]
        m_a = (arm.matrix_world @ pb_a.bone.matrix_local).to_3x3()
        qa_w = Quaternion(Vector((0, -1, 0)), radians(sgn * 66.0))
        pb_a.rotation_quaternion = (m_a.inverted().to_quaternion() @ qa_w @ m_a.to_quaternion()) @ Quaternion((0, 1, 0), radians(-sgn * 38.0))
        world_rot_bone(arm, f"{p}ArmTwist", (0, 0, 1), 0.0, post_local_y_deg=-sgn * 34.0)
        # Pure 1-DOF anatomical elbow flexion (84 deg) -> forearms point cleanly skyward!
        pb_f = arm.pose.bones[f"{p}ForeArm"]
        pb_f.rotation_mode = "XYZ"
        pb_f.rotation_euler = Euler((radians(84.0), 0.0, 0.0), "XYZ")
    bpy.context.view_layer.update()
    cam.location = Vector((-1.1, -3.6, 1.15))
    cam.rotation_euler = (Vector((0.0, 0.0, 1.12)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = 1.65
    sc.render.filepath = str(out_dir / "03b_shoulder_press_90.png")
    bpy.ops.render.render(write_still=True)

    # 4. Bicep curl with circular 5-finger + metacarpal dumbbell grip & centered Biceps.R glow!
    reset_pose(arm)
    set_muscles(obj, ["Biceps.R"], strength=0.82)
    world_rot_bone(arm, "mixamorig:RightUpLeg", (0, -1, 0), -4.5)
    world_rot_bone(arm, "mixamorig:LeftUpLeg", (0, -1, 0), +4.5)
    world_rot_bone(arm, "mixamorig:RightFoot", (0, -1, 0), +4.5)
    world_rot_bone(arm, "mixamorig:LeftFoot", (0, -1, 0), -4.5)
    # Tuck right elbow cleanly against ribs + flex 86 deg + progressive ForeArmTwist supination
    world_rot_bone(arm, "mixamorig:RightArm", (0, -1, 0), +12.0, post_local_y_deg=+8.0)
    world_rot_bone(arm, "mixamorig:RightArmTwist", (0, 0, 1), 0.0, post_local_y_deg=+6.0)
    world_rot_bone(arm, "mixamorig:RightForeArm", (1, 0, 0), -86.0, post_local_y_deg=+18.0)
    world_rot_bone(arm, "mixamorig:RightForeArmTwist", (0, 0, 1), 0.0, post_local_y_deg=+46.0)
    world_rot_bone(arm, "mixamorig:RightHand", (0, 0, 1), 0.0, post_local_y_deg=+14.0)
    world_rot_bone(arm, "mixamorig:LeftArm", (0, -1, 0), -10.0)
    world_rot_bone(arm, "mixamorig:LeftForeArm", (1, 0, 0), -12.0)

    # Curl metacarpals + 4 fingers around the handle into a clean circular cradle!
    for fname, (m_deg, d1, d2, d3) in (
        ("Index", (6, 54, 64, 42)),
        ("Middle", (8, 56, 66, 44)),
        ("Ring", (10, 58, 68, 44)),
        ("Pinky", (12, 60, 70, 44)),
    ):
        for seg, ang in (("Meta", m_deg), ("1", d1), ("2", d2), ("3", d3)):
            pb = arm.pose.bones[f"mixamorig:RightHand{fname}{seg}"]
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = Euler((radians(ang), 0.0, 0.0), "XYZ")
    # Thumb wraps forward & inward onto the palm side (+X arches forward, -Z curls inward onto Index!)
    for seg, rot in (
        ("Meta", (+16, +12, -22)),
        ("1", (+12, +14, -34)),
        ("2", (-18, 0, -34)),
        ("3", (-16, 0, -24)),
    ):
        pb = arm.pose.bones[f"mixamorig:RightHandThumb{seg}"]
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = Euler(tuple(radians(a) for a in rot), "XYZ")
    bpy.context.view_layer.update()

    # Fit dumbbell handle right inside the curled 4-finger C-arch (nudged slightly into palm cradle)
    pb_i1 = arm.pose.bones["mixamorig:RightHandIndex1"]
    pb_i2 = arm.pose.bones["mixamorig:RightHandIndex2"]
    pb_i3 = arm.pose.bones["mixamorig:RightHandIndex3"]
    pb_p1 = arm.pose.bones["mixamorig:RightHandPinky1"]
    p_i1 = arm.matrix_world @ pb_i1.head
    p_i2 = arm.matrix_world @ pb_i2.head
    p_i3 = arm.matrix_world @ pb_i3.head
    p_it = arm.matrix_world @ pb_i3.tail
    p_p1 = arm.matrix_world @ pb_p1.head
    bar_axis = (p_p1 - p_i1).normalized()
    u = Vector((0, -1, 0)) - Vector((0, -1, 0)).dot(bar_axis) * bar_axis
    u.normalize()
    v = bar_axis.cross(u).normalized()
    pts2 = np.array([[pt.dot(u), pt.dot(v)] for pt in (p_i1, p_i2, p_i3, p_it)])
    A = np.column_stack([2.0 * pts2[:, 0], 2.0 * pts2[:, 1], np.ones(4)])
    sol, _, _, _ = np.linalg.lstsq(A, pts2[:, 0] ** 2 + pts2[:, 1] ** 2, rcond=None)
    c_idx = u * float(sol[0]) + v * float(sol[1]) + bar_axis * p_i1.dot(bar_axis)
    # Center along hand width + nudge 7mm into palm cradle so handle sits cleanly inside all 4 fingers
    palm_in = ((arm.matrix_world @ arm.pose.bones["mixamorig:RightHand"].head) - p_i2).normalized()
    fist_center = c_idx + bar_axis * (0.48 * (p_p1 - p_i1).length) + palm_in * 0.0075

    db.hide_render = False
    rot_q = Vector((0, 0, 1)).rotation_difference(bar_axis)
    db.parent = arm
    db.parent_type = "BONE"
    db.parent_bone = "mixamorig:RightHand"
    pb_hand = arm.pose.bones["mixamorig:RightHand"]
    bt = arm.matrix_world @ pb_hand.matrix @ Matrix.Translation((0, pb_hand.bone.length, 0))
    db.matrix_parent_inverse = bt.inverted()
    db.matrix_world = Matrix.Translation(fist_center) @ rot_q.to_matrix().to_4x4()
    bpy.context.view_layer.update()

    cam.location = Vector((-1.9, -2.7, 1.18))
    cam.rotation_euler = (Vector((-0.14, 0.0, 1.15)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = 1.25
    sc.render.filepath = str(out_dir / "04_curl_bicep.png")
    bpy.ops.render.render(write_still=True)

    # Close-up of the circular hand grip!
    sc.render.resolution_x = 720; sc.render.resolution_y = 720
    cam.location = fist_center + Vector((-0.65, -0.55, 0.12))
    cam.rotation_euler = (fist_center - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = 0.28
    sc.render.filepath = str(out_dir / "05_grip_close.png")
    bpy.ops.render.render(write_still=True)

    # Close-up front & back verification of separated inner thighs in clean open stance!
    reset_pose(arm)
    set_muscles(obj, [])
    world_rot_bone(arm, "mixamorig:RightUpLeg", (0, -1, 0), -4.5, post_local_y_deg=-3.5)
    world_rot_bone(arm, "mixamorig:LeftUpLeg", (0, -1, 0), +4.5, post_local_y_deg=+3.5)
    world_rot_bone(arm, "mixamorig:RightFoot", (0, -1, 0), +4.5)
    world_rot_bone(arm, "mixamorig:LeftFoot", (0, -1, 0), -4.5)
    world_rot_bone(arm, "mixamorig:RightArm", (0, -1, 0), +8.0)
    world_rot_bone(arm, "mixamorig:LeftArm", (0, -1, 0), -8.0)
    db.hide_render = True
    bpy.context.view_layer.update()

    sc.render.resolution_x = 720; sc.render.resolution_y = 540
    cam.location = Vector((0.0, -2.4, 0.78))
    cam.rotation_euler = (Vector((0.0, 0.0, 0.78)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = 0.68
    sc.render.filepath = str(out_dir / "06_thigh_gap_front.png")
    bpy.ops.render.render(write_still=True)

    cam.location = Vector((0.45, +2.4, 0.78))
    cam.rotation_euler = (Vector((0.0, 0.0, 0.78)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = 0.68
    sc.render.filepath = str(out_dir / "07_thigh_gap_back.png")
    bpy.ops.render.render(write_still=True)

    # Leave saved .blend in clean open athletic stance (muscles muted, ready for animation)
    reset_pose(arm)
    set_muscles(obj, [])
    world_rot_bone(arm, "mixamorig:RightUpLeg", (0, -1, 0), -4.5, post_local_y_deg=-3.5)
    world_rot_bone(arm, "mixamorig:LeftUpLeg", (0, -1, 0), +4.5, post_local_y_deg=+3.5)
    world_rot_bone(arm, "mixamorig:RightFoot", (0, -1, 0), +4.5)
    world_rot_bone(arm, "mixamorig:LeftFoot", (0, -1, 0), -4.5)
    db.hide_render = True
    bpy.context.view_layer.update()


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="Input Meshy GLB path")
    parser.add_argument("--output", type=Path, required=True, help="Output .blend path")
    parser.add_argument("--target-height", type=float, default=1.78, help="Target normalized total height in meters (including hair)")
    parser.add_argument("--renders-dir", type=Path, default=None, help="Optional directory for 5 stress-test renders")
    args = parser.parse_args(argv)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(args.input.resolve()))
    sc = bpy.context.scene

    # Keep main mesh, remove any imported lights/cameras/armless empties
    meshes = [o for o in sc.objects if o.type == "MESH"]
    if not meshes:
        raise RuntimeError("No mesh found in input GLB")
    obj = max(meshes, key=lambda o: len(o.data.vertices))
    obj.name = "MIF_Athlete"
    for o in list(sc.objects):
        if o is not obj:
            bpy.data.objects.remove(o, do_unlink=True)

    # Clear any old transform & normalize scale so feet sit cleanly on z=0
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    v0 = world_verts(obj)
    h_raw = float(v0[:, 2].max() - v0[:, 2].min())
    scale_f = args.target_height / h_raw
    cx = 0.5 * float(v0[:, 0].min() + v0[:, 0].max())
    z_min = float(v0[:, 2].min())
    obj.location = Vector((-cx * scale_f, 0.0, -z_min * scale_f))
    obj.scale = Vector((scale_f, scale_f, scale_f))
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    weld_uv_seams(obj)
    separate_fused_inner_thighs(obj)
    verts = world_verts(obj)
    adj, _ = mesh_adjacency(obj.data)
    lm = detect_landmarks(verts, adj)
    print(f"Normalized height={lm['height']:.3f} m, crotch_z={lm['z_crotch']:.3f} m", flush=True)

    arm, _ = create_84_bone_armature(lm)
    skin_and_refine_weights(obj, arm, lm)
    add_multi_muscle_masks_and_sss(obj, arm, lm)
    db = build_dumbbell()
    cam = setup_studio(sc)

    if args.renders_dir is not None:
        render_stress_tests(sc, arm, obj, cam, db, args.renders_dir.resolve())

    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    print(f"SAVED OK: {args.output} ({len(arm.data.bones)} bones, {len(obj.data.vertices)} verts)", flush=True)


if __name__ == "__main__":
    main()

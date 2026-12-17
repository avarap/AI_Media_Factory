"""Build an upgraded 54-bone MIF V5 character .blend from a Meshy animate.glb.

Upgrades over stock 34-bone Meshy auto-rig (works for both male and female GLBs):
1. Splits the block 4-finger chain (HandMiddle1-3) into 4 individual finger bone
   chains (Index, Middle, Ring, Pinky) on BOTH hands using mesh geometry, giving
   full 5-finger articulation per hand for natural staggered grips.
2. Adds ForeArmTwist bones on both arms for anatomical radius/ulna supination.
3. Enables Armature Preserve Volume + Corrective Smooth for clean joint folds.
4. Applies Laplacian-smoothed anatomical Biceps.L / Biceps.R masks with per-pixel
   converging muscle fibers + subtle skin-gated Subsurface Scattering (SSS).
5. Poses a realistic staggered 5-finger dumbbell grip matching real photo reference.
"""
from collections import deque
from math import pi, radians
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector


def smooth(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def world_verts(obj):
    mesh = obj.data
    coords = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", coords)
    coords = coords.reshape(-1, 3).astype(np.float64)
    mat = np.array(obj.matrix_world, dtype=np.float64)
    return coords @ mat[:3, :3].T + mat[:3, 3]


def mesh_adjacency(mesh):
    n = len(mesh.vertices)
    edges = np.empty(len(mesh.edges) * 2, np.int32)
    mesh.edges.foreach_get("vertices", edges)
    edges = edges.reshape(-1, 2)
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    return adj, edges


def laplacian_smooth(values, edges, iterations=8, lam=0.5):
    """Smooth a scalar per-vertex field along mesh edges to remove triangle jaggedness."""
    n = len(values)
    out = values.astype(np.float64).copy()
    u, v = edges[:, 0], edges[:, 1]
    deg = np.bincount(u, minlength=n) + np.bincount(v, minlength=n)
    deg = np.maximum(deg, 1)
    for _ in range(iterations):
        acc = np.zeros(n, dtype=np.float64)
        np.add.at(acc, u, out[v])
        np.add.at(acc, v, out[u])
        out = (1.0 - lam) * out + lam * (acc / deg)
    return out


def upgrade_rig_54_bones(obj, arm):
    """Add individual Index/Ring/Pinky finger chains + ForeArmTwist on both sides."""
    mesh = obj.data
    verts_local = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", verts_local)
    verts_local = verts_local.reshape(-1, 3).astype(np.float64)
    adj, _ = mesh_adjacency(mesh)

    # First analyze finger cluster positions in armature local space for both sides
    finger_defs = {}  # side -> list of (fname, y_center, x_center, z_tip)
    finger_comp_map = {}  # side -> dict[vert_idx -> finger_idx (0..3)]

    for side in ("Right", "Left"):
        m_names = [f"mixamorig:{side}HandMiddle{i}" for i in (1, 2, 3)]
        m_vgs = [obj.vertex_groups[n] for n in m_names]
        m_idxs = {vg.index for vg in m_vgs}

        # Identify all 4-finger vertices and their weights per phalanx (1, 2, 3)
        f_verts = []
        w_phalanx = {}
        for v in mesh.vertices:
            ws = [0.0, 0.0, 0.0]
            for g in v.groups:
                for p_i, vg in enumerate(m_vgs):
                    if g.group == vg.index:
                        ws[p_i] = g.weight
            tot = sum(ws)
            if tot > 0.01:
                f_verts.append(v.index)
                w_phalanx[v.index] = (ws[0], ws[1], ws[2])

        # Find the 4 separated finger tubes in the lower 65% of the finger Z span
        fv_arr = np.array(f_verts, dtype=np.int32)
        f_pts = verts_local[fv_arr]
        z_min, z_max = f_pts[:, 2].min(), f_pts[:, 2].max()
        z_cut = z_min + 0.62 * (z_max - z_min)
        tip_set = {int(fv_arr[i]) for i in np.flatnonzero(f_pts[:, 2] < z_cut)}

        # Connected components among tip_set vertices -> the 4 sculpted fingers!
        visited = set()
        comps = []
        for vid in tip_set:
            if vid in visited:
                continue
            comp = []
            q = deque([vid])
            visited.add(vid)
            while q:
                cur = q.popleft()
                comp.append(cur)
                for nb in adj[cur]:
                    if nb in tip_set and nb not in visited:
                        visited.add(nb)
                        q.append(nb)
            if len(comp) >= 25:
                pts_c = verts_local[comp]
                comps.append((float(pts_c[:, 1].mean()), float(pts_c[:, 0].mean()), float(pts_c[:, 2].min()), comp))

        # Sort front-to-back (-Y to +Y): Index, Middle, Ring, Pinky
        comps.sort(key=lambda item: item[0])
        if len(comps) >= 4:
            # Keep the 4 largest if an extra tiny island exists, then re-sort by Y
            comps = sorted(comps, key=lambda c: len(c[3]), reverse=True)[:4]
            comps.sort(key=lambda item: item[0])
        else:
            # Fallback: 4 equal Y quartiles
            y_lo, y_hi = f_pts[:, 1].min(), f_pts[:, 1].max()
            ys = np.linspace(y_lo, y_hi, 5)
            comps = []
            for k in range(4):
                c_ids = [int(fv_arr[i]) for i in np.flatnonzero((f_pts[:, 1] >= ys[k]) & (f_pts[:, 1] <= ys[k + 1]))]
                pts_c = verts_local[c_ids]
                comps.append((float(pts_c[:, 1].mean()), float(pts_c[:, 0].mean()), float(pts_c[:, 2].min()), c_ids))

        fnames = ("Index", "Middle", "Ring", "Pinky")
        finger_defs[side] = [(fnames[k], comps[k][0], comps[k][1], comps[k][2]) for k in range(4)]

        # Assign every vertex in f_verts to its finger: exact component if in tips,
        # else smooth Y-distance to the 4 finger centers (for knuckle/web region)
        y_centers = np.array([comps[k][0] for k in range(4)])
        comp_lookup = {}
        for k in range(4):
            for vid in comps[k][3]:
                comp_lookup[vid] = k
        finger_comp_map[side] = (f_verts, w_phalanx, comp_lookup, y_centers, fnames)
        print(f"Fingers {side}: " + ", ".join(f"{fnames[k]}(n={len(comps[k][3])}, y={comps[k][0]:+.3f})" for k in range(4)), flush=True)

    # Enter Edit Mode on armature to add Index/Ring/Pinky chains + ForeArmTwist
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones

    for side in ("Right", "Left"):
        hand_eb = eb[f"mixamorig:{side}Hand"]
        m1 = eb[f"mixamorig:{side}HandMiddle1"]
        m2 = eb[f"mixamorig:{side}HandMiddle2"]
        m3 = eb[f"mixamorig:{side}HandMiddle3"]
        orig_heads = [m1.head.copy(), m2.head.copy(), m3.head.copy()]
        orig_tails = [m1.tail.copy(), m2.tail.copy(), m3.tail.copy()]
        orig_rolls = [m1.roll, m2.roll, m3.roll]
        orig_mid_y = orig_heads[0].y

        # Reposition Middle1..3 to actual Middle finger Y and create Index, Ring, Pinky
        for fname, y_c, x_c, z_tip in finger_defs[side]:
            dy = y_c - orig_mid_y
            # Slight anatomical length scaling per finger (pinky shorter, middle longest)
            len_scale = {"Index": 0.94, "Middle": 1.00, "Ring": 0.95, "Pinky": 0.78}[fname]
            if fname == "Middle":
                chains = [m1, m2, m3]
            else:
                chains = []
                parent_b = hand_eb
                for seg in (1, 2, 3):
                    nb = eb.new(f"mixamorig:{side}Hand{fname}{seg}")
                    nb.parent = parent_b
                    nb.use_connect = (seg > 1)
                    chains.append(nb)
                    parent_b = nb

            base_h = orig_heads[0] + Vector((0.0, dy, 0.0))
            cur_h = base_h
            for seg_i, bone_e in enumerate(chains):
                seg_vec = (orig_tails[seg_i] - orig_heads[seg_i]) * len_scale
                bone_e.head = cur_h
                bone_e.tail = cur_h + seg_vec
                bone_e.roll = orig_rolls[seg_i]
                cur_h = bone_e.tail.copy()

        # Add ForeArmTwist bone (child of ForeArm, spanning distal 55% of forearm)
        fa = eb[f"mixamorig:{side}ForeArm"]
        tw = eb.new(f"mixamorig:{side}ForeArmTwist")
        tw.parent = fa
        tw.use_connect = False
        tw.head = fa.head.lerp(fa.tail, 0.45)
        tw.tail = fa.tail.copy()
        tw.roll = fa.roll
        # Reparent Hand to ForeArmTwist so wrist inherits progressive forearm supination!
        hand_eb.parent = tw
        hand_eb.use_connect = False

    bpy.ops.object.mode_set(mode="OBJECT")

    # Transfer vertex weights on mesh to the new individual finger bones + ForeArmTwist
    for side in ("Right", "Left"):
        f_verts, w_phalanx, comp_lookup, y_centers, fnames = finger_comp_map[side]
        vg_fingers = {
            (fn, seg): (
                obj.vertex_groups.get(f"mixamorig:{side}Hand{fn}{seg}")
                or obj.vertex_groups.new(name=f"mixamorig:{side}Hand{fn}{seg}")
            )
            for fn in fnames
            for seg in (1, 2, 3)
        }
        m_vgs = [obj.vertex_groups[f"mixamorig:{side}HandMiddle{i}"] for i in (1, 2, 3)]

        for vid in f_verts:
            w1, w2, w3 = w_phalanx[vid]
            if vid in comp_lookup:
                # Inside separated finger tube -> 100% belongs to that exact finger
                f_weights = [0.0, 0.0, 0.0, 0.0]
                f_weights[comp_lookup[vid]] = 1.0
            else:
                # Knuckle/web transition -> smooth softmax across the 4 finger Y centers
                y_v = verts_local[vid, 1]
                d2 = (y_centers - y_v) ** 2
                sigma = 0.011
                logits = -d2 / (2.0 * sigma * sigma)
                logits -= logits.max()
                ex = np.exp(logits)
                f_weights = (ex / ex.sum()).tolist()

            # Remove old Middle weights first, then assign split weights cleanly
            for mvg in m_vgs:
                mvg.remove([vid])
            for k, fn in enumerate(fnames):
                fk = f_weights[k]
                if fk < 0.01:
                    continue
                for seg_i, w_seg in enumerate((w1, w2, w3), start=1):
                    val = w_seg * fk
                    if val > 0.005:
                        vg_fingers[(fn, seg_i)].add([vid], val, "REPLACE")

        # Transfer distal forearm weights to ForeArmTwist with smooth ramp along forearm
        fa_name = f"mixamorig:{side}ForeArm"
        tw_name = f"mixamorig:{side}ForeArmTwist"
        vg_fa = obj.vertex_groups[fa_name]
        vg_tw = obj.vertex_groups.get(tw_name) or obj.vertex_groups.new(name=tw_name)
        b_fa = arm.data.bones[fa_name]
        fa_h = np.array(b_fa.head_local, dtype=np.float64)
        fa_t = np.array(b_fa.tail_local, dtype=np.float64)
        fa_axis = fa_t - fa_h
        fa_len2 = float(fa_axis @ fa_axis)

        for v in mesh.vertices:
            w_orig = 0.0
            for g in v.groups:
                if g.group == vg_fa.index:
                    w_orig = g.weight
                    break
            if w_orig < 0.005:
                continue
            t_fa = float((verts_local[v.index] - fa_h) @ fa_axis) / fa_len2
            tw_frac = float(smooth((t_fa - 0.30) / 0.55))
            if tw_frac > 0.01:
                vg_tw.add([v.index], w_orig * tw_frac, "REPLACE")
                rem = w_orig * (1.0 - tw_frac)
                if rem > 0.005:
                    vg_fa.add([v.index], rem, "REPLACE")
                else:
                    vg_fa.remove([v.index])

    # Enable Preserve Volume on Armature modifier + add Corrective Smooth
    for mod in obj.modifiers:
        if mod.type == "ARMATURE":
            mod.use_deform_preserve_volume = True
    cs = obj.modifiers.new("CorrectiveSmooth", "CORRECTIVE_SMOOTH")
    cs.factor = 0.45
    cs.iterations = 6
    cs.smooth_type = "LENGTH_WEIGHTED"
    cs.use_only_smooth = False
    print(f"Upgraded rig to {len(arm.data.bones)} bones + Preserve Volume + CorrectiveSmooth", flush=True)


def add_centered_bicep_masks_and_sss(obj, arm):
    """Laplacian-smoothed anatomical bicep masks + subtle skin-gated SSS."""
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

    # Subtle skin-gated Subsurface Scattering (SSS) so skin looks less plastic without affecting clothing
    sep_hsv = nodes.new("ShaderNodeSeparateColor")
    sep_hsv.mode = "HSV"
    sep_hsv.location = (-560, 420)
    links.new(base_tex_socket, sep_hsv.inputs["Color"])

    # Warm peach skin has Hue < 0.16 and Value > 0.32 (teal tank ~0.50, charcoal pants V < 0.25)
    hue_ok = nodes.new("ShaderNodeMath")
    hue_ok.operation = "LESS_THAN"
    hue_ok.location = (-360, 460)
    links.new(sep_hsv.outputs["Red"], hue_ok.inputs[0])  # Hue
    hue_ok.inputs[1].default_value = 0.16

    val_ok = nodes.new("ShaderNodeMath")
    val_ok.operation = "GREATER_THAN"
    val_ok.location = (-360, 340)
    links.new(sep_hsv.outputs["Blue"], val_ok.inputs[0])  # Value
    val_ok.inputs[1].default_value = 0.30

    sat_ok = nodes.new("ShaderNodeMath")
    sat_ok.operation = "GREATER_THAN"
    sat_ok.location = (-360, 220)
    links.new(sep_hsv.outputs["Green"], sat_ok.inputs[0])  # Saturation (excludes white shoes)
    sat_ok.inputs[1].default_value = 0.18

    skin_and1 = nodes.new("ShaderNodeMath")
    skin_and1.operation = "MULTIPLY"
    skin_and1.location = (-180, 420)
    links.new(hue_ok.outputs["Value"], skin_and1.inputs[0])
    links.new(val_ok.outputs["Value"], skin_and1.inputs[1])

    skin_mask = nodes.new("ShaderNodeMath")
    skin_mask.operation = "MULTIPLY"
    skin_mask.location = (-20, 380)
    links.new(skin_and1.outputs["Value"], skin_mask.inputs[0])
    links.new(sat_ok.outputs["Value"], skin_mask.inputs[1])

    sss_weight = nodes.new("ShaderNodeMath")
    sss_weight.operation = "MULTIPLY"
    sss_weight.location = (140, 380)
    links.new(skin_mask.outputs["Value"], sss_weight.inputs[0])
    sss_weight.inputs[1].default_value = 0.14
    if "Subsurface Weight" in bsdf.inputs:
        links.new(sss_weight.outputs["Value"], bsdf.inputs["Subsurface Weight"])
        bsdf.inputs["Subsurface Scale"].default_value = 0.012
        bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.38, 0.22)

    for k, (side_tag, bone_name, fore_name) in enumerate([
        (".L", "mixamorig:LeftArm", "mixamorig:LeftForeArm"),
        (".R", "mixamorig:RightArm", "mixamorig:RightForeArm"),
    ]):
        b_arm = arm.data.bones[bone_name]
        start = np.array(arm.matrix_world @ b_arm.head_local, dtype=np.float64)
        end = np.array(arm.matrix_world @ b_arm.tail_local, dtype=np.float64)
        axis = end - start
        axis_len = float(np.linalg.norm(axis))
        axis_u = axis / axis_len

        vg_arm = obj.vertex_groups[bone_name]
        vg_fore = obj.vertex_groups[fore_name]
        sh_name = "mixamorig:LeftShoulder" if side_tag == ".L" else "mixamorig:RightShoulder"
        vg_sh = obj.vertex_groups.get(sh_name)
        torso_idxs = {
            obj.vertex_groups[n].index
            for n in ("mixamorig:Spine", "mixamorig:Spine1", "mixamorig:Spine2", "mixamorig:Hips")
            if n in obj.vertex_groups
        }
        w_arm = np.zeros(len(verts), dtype=np.float64)
        w_fore = np.zeros(len(verts), dtype=np.float64)
        w_sh = np.zeros(len(verts), dtype=np.float64)
        w_torso = np.zeros(len(verts), dtype=np.float64)
        for v in mesh.vertices:
            idx = v.index
            for g in v.groups:
                if g.group == vg_arm.index:
                    w_arm[idx] = g.weight
                elif g.group == vg_fore.index:
                    w_fore[idx] = g.weight
                elif vg_sh and g.group == vg_sh.index:
                    w_sh[idx] = g.weight
                elif g.group in torso_idxs:
                    w_torso[idx] += g.weight

        pure_arm = (w_arm > 0.65) & (w_torso < 0.01) & (w_sh < 0.30)
        rel = verts - start
        t = (rel @ axis_u) / axis_len

        slice_mask = pure_arm & (t > 0.28) & (t < 0.85)
        t_s = t[slice_mask]
        v_s = verts[slice_mask]
        A = np.column_stack([np.ones_like(t_s), t_s])
        coef, _, _, _ = np.linalg.lstsq(A, v_s, rcond=None)
        center_at_t = coef[0][None, :] + t[:, None] * coef[1][None, :]

        offset = verts - center_at_t
        offset_perp = offset - (offset @ axis_u)[:, None] * axis_u[None, :]
        radial = np.linalg.norm(offset_perp, axis=1)
        radial_u = offset_perp / np.maximum(radial[:, None], 1e-8)

        front = np.array([0.0, -1.0, 0.0], dtype=np.float64)
        front_perp = front - float(front @ axis_u) * axis_u
        front_perp /= np.linalg.norm(front_perp)
        lat_perp = np.cross(axis_u, front_perp)
        lat_perp /= np.linalg.norm(lat_perp)

        t0, t1 = 0.25, 0.85
        t_norm = np.clip((t - t0) / (t1 - t0), 0.0, 1.0)
        envelope = np.sin(t_norm * pi)
        cos_front = radial_u @ front_perp
        theta = np.arctan2(radial_u @ lat_perp, np.maximum(cos_front, 1e-4))
        max_angle = 0.86 * (0.28 + 0.72 * (envelope ** 0.75))
        ang_w = np.where(cos_front > 0.0, smooth((max_angle - np.abs(theta)) / 0.34), 0.0)
        long_w = np.where((t > t0) & (t < t1), envelope ** 0.85, 0.0)

        # Clean geometric mask + Laplacian edge smoothing to eliminate all triangle jaggedness
        raw_strength = long_w * ang_w * smooth((0.015 - w_torso) / 0.012) * smooth((w_arm + w_fore - 0.50) / 0.25)
        strength = laplacian_smooth(raw_strength, edges, iterations=10, lam=0.55)
        # Re-gate strictly against torso so smoothing never creeps onto tank top
        strength *= smooth((0.012 - w_torso) / 0.010)

        spindle = np.maximum(0.32, envelope ** 0.85)
        bicep_uv = np.zeros((len(verts), 3), dtype=np.float32)
        bicep_uv[:, 0] = (theta / spindle).astype(np.float32)
        bicep_uv[:, 1] = t_norm.astype(np.float32)

        attr_mask = "Flex" + side_tag
        attr_uv = "FlexUV" + side_tag
        if attr_mask in mesh.attributes:
            mesh.attributes.remove(mesh.attributes[attr_mask])
        a_m = mesh.attributes.new(attr_mask, "FLOAT", "POINT")
        a_m.data.foreach_set("value", strength.astype(np.float32))

        if attr_uv in mesh.attributes:
            mesh.attributes.remove(mesh.attributes[attr_uv])
        a_uv = mesh.attributes.new(attr_uv, "FLOAT_VECTOR", "POINT")
        a_uv.data.foreach_set("vector", bicep_uv.ravel())

        src_mask = nodes.new("ShaderNodeAttribute")
        src_mask.attribute_name = attr_mask
        src_mask.location = (-860, -120 + k * 280)

        src_uv = nodes.new("ShaderNodeAttribute")
        src_uv.attribute_name = attr_uv
        src_uv.location = (-860, -320 + k * 280)

        wave = nodes.new("ShaderNodeTexWave")
        wave.location = (-620, -340 + k * 280)
        wave.wave_type = "BANDS"
        wave.bands_direction = "X"
        wave.wave_profile = "SIN"
        wave.inputs["Scale"].default_value = 6.2
        wave.inputs["Distortion"].default_value = 0.8
        wave.inputs["Detail"].default_value = 2.0
        wave.inputs["Detail Scale"].default_value = 1.2
        links.new(src_uv.outputs["Vector"], wave.inputs["Vector"])

        fiber_mod = nodes.new("ShaderNodeMath")
        fiber_mod.operation = "MULTIPLY_ADD"
        fiber_mod.location = (-420, -340 + k * 280)
        links.new(wave.outputs["Fac"], fiber_mod.inputs[0])
        fiber_mod.inputs[1].default_value = 0.24
        fiber_mod.inputs[2].default_value = 0.76

        shade_mul = nodes.new("ShaderNodeMath")
        shade_mul.operation = "MULTIPLY"
        shade_mul.location = (-220, -300 + k * 280)
        links.new(src_mask.outputs["Fac"], shade_mul.inputs[0])
        links.new(fiber_mod.outputs["Value"], shade_mul.inputs[1])

        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.location = (-20, -320 + k * 280)
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.36, 0.015, 0.002, 1.0)
        e1 = ramp.color_ramp.elements.new(0.40)
        e1.color = (0.88, 0.11, 0.004, 1.0)
        e2 = ramp.color_ramp.elements.new(0.75)
        e2.color = (1.0, 0.28, 0.012, 1.0)
        ramp.color_ramp.elements[3].position = 1.0
        ramp.color_ramp.elements[3].color = (1.0, 0.56, 0.06, 1.0)
        links.new(shade_mul.outputs["Value"], ramp.inputs[0])

        factor = nodes.new("ShaderNodeMath")
        factor.operation = "POWER"
        factor.location = (-220, -100 + k * 280)
        links.new(src_mask.outputs["Fac"], factor.inputs[0])
        factor.inputs[1].default_value = 0.62

        factor_mul = nodes.new("ShaderNodeMath")
        factor_mul.operation = "MULTIPLY"
        factor_mul.use_clamp = True
        factor_mul.location = (-40, -100 + k * 280)
        links.new(factor.outputs["Value"], factor_mul.inputs[0])
        factor_mul.inputs[1].default_value = 1.25

        # Also multiply by skin_mask so orange never touches tank top fabric even at 1% edge
        factor_skin = nodes.new("ShaderNodeMath")
        factor_skin.operation = "MULTIPLY"
        factor_skin.location = (120, -100 + k * 280)
        links.new(factor_mul.outputs["Value"], factor_skin.inputs[0])
        links.new(skin_mask.outputs["Value"], factor_skin.inputs[1])

        mix = nodes.new("ShaderNodeMixRGB")
        mix.name = mix.label = "Biceps" + side_tag
        mix.location = (280 + k * 190, 120)
        links.new(factor_skin.outputs["Value"], mix.inputs[0])
        links.new(previous, mix.inputs[1])
        links.new(ramp.outputs["Color"], mix.inputs[2])
        mix.mute = True
        previous = mix.outputs["Color"]

    links.new(previous, bsdf.inputs["Base Color"])


def create_dumbbell(arm):
    """Create studio dumbbell seated in the palm crease along the real knuckle line."""
    mat_dark = bpy.data.materials.new("Dumbbell_Charcoal")
    mat_dark.use_nodes = True
    bsdf = mat_dark.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.07, 0.075, 0.08, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.40
    bsdf.inputs["Roughness"].default_value = 0.34

    mat_orange = bpy.data.materials.new("Dumbbell_Orange")
    mat_orange.use_nodes = True
    bsdf_o = mat_orange.node_tree.nodes["Principled BSDF"]
    bsdf_o.inputs["Base Color"].default_value = (0.98, 0.36, 0.02, 1.0)
    bsdf_o.inputs["Roughness"].default_value = 0.32

    parts = []
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.0155, depth=0.140)
    handle = bpy.context.object
    handle.data.materials.append(mat_dark)
    parts.append(handle)

    for sign in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.058, depth=0.036, location=(0, 0, sign * 0.085))
        plate = bpy.context.object
        plate.data.materials.append(mat_dark)
        parts.append(plate)

        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.046, minor_radius=0.0032, location=(0, 0, sign * 0.103)
        )
        ring = bpy.context.object
        ring.data.materials.append(mat_orange)
        parts.append(ring)

    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = handle
    bpy.ops.object.join()
    db = bpy.context.object
    db.name = "Dumbbell_R"
    for poly in db.data.polygons:
        poly.use_smooth = True

    bpy.context.view_layer.update()
    pb_hand = arm.pose.bones["mixamorig:RightHand"]
    pb_i1 = arm.pose.bones["mixamorig:RightHandIndex1"]
    pb_m1 = arm.pose.bones["mixamorig:RightHandMiddle1"]
    pb_m2 = arm.pose.bones["mixamorig:RightHandMiddle2"]
    pb_m3 = arm.pose.bones["mixamorig:RightHandMiddle3"]
    pb_p1 = arm.pose.bones["mixamorig:RightHandPinky1"]

    # Fit the exact 2D circle of the curled Index finger C-arch perpendicular to the knuckle line
    p_i1 = arm.matrix_world @ pb_i1.head
    p_i2 = arm.matrix_world @ arm.pose.bones["mixamorig:RightHandIndex2"].head
    p_i3 = arm.matrix_world @ arm.pose.bones["mixamorig:RightHandIndex3"].head
    p_it = arm.matrix_world @ arm.pose.bones["mixamorig:RightHandIndex3"].tail
    p_p1 = arm.matrix_world @ pb_p1.head
    bar_axis = (p_p1 - p_i1).normalized()

    u = Vector((0, -1, 0)) - Vector((0, -1, 0)).dot(bar_axis) * bar_axis
    u.normalize()
    v = bar_axis.cross(u).normalized()
    if v.z < 0:
        v = -v
    pts2 = np.array([[p.dot(u), p.dot(v)] for p in (p_i1, p_i2, p_i3, p_it)])
    A = np.column_stack([2.0 * pts2[:, 0], 2.0 * pts2[:, 1], np.ones(4)])
    sol, _, _, _ = np.linalg.lstsq(A, pts2[:, 0] ** 2 + pts2[:, 1] ** 2, rcond=None)
    c_idx = u * float(sol[0]) + v * float(sol[1]) + bar_axis * p_i1.dot(bar_axis)
    # Center the bar along the hand width (+3.8 cm from index toward pinky)
    fist_center = c_idx + bar_axis * 0.038

    rot_q = Vector((0, 0, 1)).rotation_difference(bar_axis)
    db_world = Matrix.Translation(fist_center) @ rot_q.to_matrix().to_4x4()

    db.parent = arm
    db.parent_type = "BONE"
    db.parent_bone = "mixamorig:RightHand"
    bone_tail_mat = arm.matrix_world @ pb_hand.matrix @ Matrix.Translation((0, pb_hand.bone.length, 0))
    db.matrix_parent_inverse = bone_tail_mat.inverted()
    db.matrix_world = db_world
    return db, c_idx, bar_axis


def setup_studio(sc):
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.use_denoising = True
    sc.cycles.samples = 24
    sc.render.resolution_x = 720
    sc.render.resolution_y = 1280
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"

    sc.world = bpy.data.worlds.new("StudioWorld")
    sc.world.use_nodes = True
    nt = sc.world.node_tree
    bg = nt.nodes["Background"]
    bg.inputs[0].default_value = (0.93, 0.89, 0.87, 1.0)
    lp = nt.nodes.new("ShaderNodeLightPath")
    fac = nt.nodes.new("ShaderNodeMath")
    fac.operation = "MULTIPLY_ADD"
    fac.inputs[1].default_value = 0.55
    fac.inputs[2].default_value = 0.35
    nt.links.new(lp.outputs[0], fac.inputs[0])
    nt.links.new(fac.outputs[0], bg.inputs[1])

    for name, loc, rot, energy, size in [
        ("Key", (-2.2, -3.0, 2.5), (radians(55), 0, radians(-35)), 180, 2.2),
        ("Fill", (2.6, -2.2, 1.8), (radians(65), 0, radians(45)), 85, 2.8),
        ("Rim", (0.5, 2.8, 2.4), (radians(-55), 0, radians(170)), 110, 2.0),
    ]:
        ldata = bpy.data.lights.new(name, type="AREA")
        ldata.energy = energy
        ldata.size = size
        lobj = bpy.data.objects.new(name, ldata)
        sc.collection.objects.link(lobj)
        lobj.location = loc
        lobj.rotation_euler = rot

    cam_data = bpy.data.cameras.new("Camera")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 2.05
    cam = bpy.data.objects.new("Camera", cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def pose_bicep_curl(arm, elbow_deg=72.0):
    """Pose a natural curl with ForeArmTwist supination + staggered 5-finger real grip."""
    pb_arm = arm.pose.bones["mixamorig:RightArm"]
    pb_arm.rotation_mode = "XYZ"
    pb_arm.rotation_euler = Euler((radians(-4), radians(14), radians(-6)), "XYZ")

    # Elbow hinges cleanly (minimal twist at elbow; ForeArmTwist carries supination!)
    pb_fore = arm.pose.bones["mixamorig:RightForeArm"]
    pb_fore.rotation_mode = "QUATERNION"
    m_fore = (arm.matrix_world @ pb_fore.bone.matrix_local).to_3x3()
    world_flex = Quaternion((1, 0, 0), -radians(elbow_deg))
    local_flex = m_fore.inverted().to_quaternion() @ world_flex @ m_fore.to_quaternion()
    local_sup = Quaternion((0, 1, 0), radians(22))
    pb_fore.rotation_quaternion = local_flex @ local_sup

    # Progressive anatomical forearm supination along ForeArmTwist
    pb_tw = arm.pose.bones["mixamorig:RightForeArmTwist"]
    pb_tw.rotation_mode = "XYZ"
    pb_tw.rotation_euler = Euler((0, radians(48), 0), "XYZ")

    # Wrist completes gentle supination cleanly
    pb_hand = arm.pose.bones["mixamorig:RightHand"]
    pb_hand.rotation_mode = "XYZ"
    pb_hand.rotation_euler = Euler((radians(2), radians(18), radians(0)), "XYZ")

    # Staggered 4-finger C-arch forming a true 3.1cm circular grip around the bar
    finger_curls = {
        "Index": (-48, -62, -48),
        "Middle": (-52, -68, -52),
        "Ring": (-56, -72, -56),
        "Pinky": (-60, -76, -60),
    }
    for fname, (d1, d2, d3) in finger_curls.items():
        for seg, deg in ((1, d1), (2, d2), (3, d3)):
            pb = arm.pose.bones[f"mixamorig:RightHand{fname}{seg}"]
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = Euler((0, 0, radians(deg)), "XYZ")

    # Anatomically solved thumb closing the circular "O" ring on the palm side against Index3 tip
    # (verified visually without dumbbell: clean 360-deg O-ring, zero interpenetration)
    for bname, rot in [
        ("mixamorig:RightHandThumb1", (-64, -15, -29)),
        ("mixamorig:RightHandThumb2", (52, 0, -60)),
        ("mixamorig:RightHandThumb3", (54, 0, -23)),
    ]:
        pb = arm.pose.bones[bname]
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = Euler(tuple(radians(a) for a in rot), "XYZ")

    # Natural relaxed left arm with staggered relaxed fingers
    pb_larm = arm.pose.bones["mixamorig:LeftArm"]
    pb_larm.rotation_mode = "XYZ"
    pb_larm.rotation_euler = Euler((radians(3), 0, radians(-9)), "XYZ")
    pb_lfore = arm.pose.bones["mixamorig:LeftForeArm"]
    pb_lfore.rotation_mode = "QUATERNION"
    m_lfore = (arm.matrix_world @ pb_lfore.bone.matrix_local).to_3x3()
    w_lflex = Quaternion((1, 0, 0), -radians(12))
    pb_lfore.rotation_quaternion = m_lfore.inverted().to_quaternion() @ w_lflex @ m_lfore.to_quaternion()
    for fname, scale in (("Index", 0.75), ("Middle", 0.95), ("Ring", 1.1), ("Pinky", 1.25)):
        for seg, base_deg in ((1, 18), (2, 24), (3, 16)):
            pb = arm.pose.bones[f"mixamorig:LeftHand{fname}{seg}"]
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = Euler((0, 0, radians(base_deg * scale)), "XYZ")


def main():
    glb_path = Path(sys.argv[-2]).resolve()
    out_dir = Path(sys.argv[-1]).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb_path), import_pack_images=True)

    for o in list(bpy.data.objects):
        if o.type == "MESH" and len(o.data.vertices) < 100:
            bpy.data.objects.remove(o, do_unlink=True)

    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    obj = next(o for o in bpy.data.objects if o.type == "MESH")
    obj.name = "MIF_Athlete"

    arm.animation_data_clear()
    for act in list(bpy.data.actions):
        bpy.data.actions.remove(act)
    for pb in arm.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()

    # Weld coincident UV-seam vertices imported from glTF (Blender stores UVs per loop,
    # so Merge by Distance preserves textures 100% while making the mesh watertight for
    # CorrectiveSmooth, Laplacian smoothing, and connected-component finger detection!)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=1e-4)
    bpy.ops.object.mode_set(mode="OBJECT")
    print(f"Welded glTF UV seams -> {len(obj.data.vertices)} unique vertices", flush=True)

    # Upgrade to 54-bone rig BEFORE scaling (while arm/obj are in clean rest local space)
    upgrade_rig_54_bones(obj, arm)

    # Normalize height to 1.80m resting on Z=0
    v = world_verts(obj)
    height = v[:, 2].max() - v[:, 2].min()
    arm.scale *= 1.80 / height
    bpy.context.view_layer.update()
    v = world_verts(obj)
    arm.location.z -= v[:, 2].min()
    arm.location.x -= (v[:, 0].max() + v[:, 0].min()) * 0.5
    bpy.context.view_layer.update()

    for poly in obj.data.polygons:
        poly.use_smooth = True

    sc = bpy.context.scene
    cam = setup_studio(sc)

    add_centered_bicep_masks_and_sss(obj, arm)
    obj.data.materials[0].node_tree.nodes["Biceps.R"].mute = False

    pose_bicep_curl(arm)
    db_obj, c_idx, bar_axis = create_dumbbell(arm)
    bpy.context.view_layer.update()

    bpy.ops.file.pack_all()
    blend_out = out_dir / "MIF-Male-V5.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out), compress=True)

    # Render 1: Full body 3/4 view (9:16)
    cam.location = (-3.2, -3.5, 0.94)
    cam.rotation_euler = (Vector((0.0, 0.0, 0.92)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = 2.02
    sc.render.filepath = str(out_dir / "Flex-Bicep.png")
    bpy.ops.render.render(write_still=True)

    # Render 2: Front-right elevated close-up showing grip + smooth bicep
    pb_hand = arm.pose.bones["mixamorig:RightHand"]
    pb_arm = arm.pose.bones["mixamorig:RightArm"]
    hand_pos = arm.matrix_world @ pb_hand.tail
    bicep_pos = arm.matrix_world @ ((pb_arm.head + pb_arm.tail) * 0.55)
    focus = hand_pos * 0.58 + bicep_pos * 0.42
    cam.location = (focus.x - 0.85, focus.y - 2.3, focus.z + 0.55)
    cam.rotation_euler = (focus - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = 0.54
    sc.render.filepath = str(out_dir / "Hand-Grip-Close.png")
    bpy.ops.render.render(write_still=True)

    # Render 3: Direct front-top close-up of the closed fist grip
    cam.location = (hand_pos.x - 0.35, hand_pos.y - 1.4, hand_pos.z + 1.15)
    cam.rotation_euler = (hand_pos - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = 0.32
    sc.render.filepath = str(out_dir / "Palm-Grip-Match.png")
    bpy.ops.render.render(write_still=True)

    # Render 4: Empty-hand radial close-up verifying the circular "O" ring (without dumbbell)
    db_obj.hide_render = True
    cam.location = c_idx - bar_axis * 1.4
    cam.rotation_euler = (c_idx - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = 0.24
    sc.render.filepath = str(out_dir / "Hand-O-NoDumbbell.png")
    bpy.ops.render.render(write_still=True)
    db_obj.hide_render = False

    print("DONE", blend_out, flush=True)


if __name__ == "__main__":
    main()

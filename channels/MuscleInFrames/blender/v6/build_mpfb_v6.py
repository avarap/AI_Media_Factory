"""Config-driven MPFB2 V6 athletic character builder (100% CC0).

Builds clean, commercially safe, 163-bone quad-topology athletic characters
directly in Blender 4.5 LTS using the official MPFB2 extension and CC0 asset
packs, paired with tailored separate 3D quad athletic garments (racerback/male
tank top + leggings/cuffed joggers), crisp low-cut trainers, realistic studio
lighting, and a striated anatomical orange muscle-highlight shader system.

All character proportions, assets, materials, lights, and camera setups are
externalized in JSON profiles under `channels/MuscleInFrames/blender/v6/profiles/`.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys
import traceback

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import numpy as np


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
            print("Cycles CUDA GPU enabled:", [d.name for d in cuda_devs], flush=True)
            return
    except Exception as exc:
        print("CUDA unavailable, falling back to CPU:", exc, flush=True)
    sc.cycles.device = "CPU"


def enable_mpfb2():
    bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
    from bl_ext.user_default.mpfb.services.assetservice import AssetService
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    from bl_ext.user_default.mpfb.services.locationservice import LocationService
    from bl_ext.user_default.mpfb.services.objectservice import ObjectService
    return AssetService, HumanService, LocationService, ObjectService


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def configure_smooth_skinning(arm: bpy.types.Object, basemesh: bpy.types.Object) -> None:
    """Use Linear Blend Skinning + bound LENGTH_WEIGHTED CorrectiveSmooth (zero 180-deg arm bulge!)."""
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        for mod in obj.modifiers:
            if mod.type == "ARMATURE" and mod.object == arm:
                mod.use_deform_preserve_volume = False

    arm_idx = next((i for i, m in enumerate(basemesh.modifiers) if m.type == "ARMATURE"), None)
    if arm_idx is not None:
        cs = basemesh.modifiers.new("MIF_CorrectiveSmooth", "CORRECTIVE_SMOOTH")
        cs.factor = 0.72
        cs.iterations = 10
        cs.smooth_type = "LENGTH_WEIGHTED"
        cs.use_only_smooth = True
        cs.rest_source = "BIND"
        bpy.ops.object.select_all(action="DESELECT")
        basemesh.select_set(True)
        bpy.context.view_layer.objects.active = basemesh
        try:
            bpy.ops.object.modifier_move_to_index(modifier=cs.name, index=arm_idx + 1)
            bpy.ops.object.correctivesmooth_bind(modifier=cs.name)
            print("Bound LENGTH_WEIGHTED CorrectiveSmooth on basemesh!", flush=True)
        except Exception as exc:
            print("CorrectiveSmooth bind warning:", exc, flush=True)


def get_bone_head_world(arm: bpy.types.Object, bone_name: str) -> Vector:
    b = arm.data.bones.get(bone_name)
    if b is None:
        raise KeyError(f"Bone not found in armature '{arm.name}': {bone_name}")
    return arm.matrix_world @ b.head_local


def get_bone_tail_world(arm: bpy.types.Object, bone_name: str) -> Vector:
    b = arm.data.bones.get(bone_name)
    if b is None:
        raise KeyError(f"Bone not found in armature '{arm.name}': {bone_name}")
    return arm.matrix_world @ b.tail_local


def get_morphed_world_verts(obj: bpy.types.Object) -> np.ndarray:
    """Return exact shape-key-evaluated rest-pose world coordinates for every vertex index of obj."""
    mesh = obj.data
    n = len(mesh.vertices)
    if mesh.shape_keys and len(mesh.shape_keys.key_blocks) > 0:
        basis = mesh.shape_keys.key_blocks[0]
        pts = np.empty(n * 3, dtype=np.float64)
        basis.data.foreach_get("co", pts)
        pts = pts.reshape((n, 3))
        base_copy = pts.copy()
        buf = np.empty(n * 3, dtype=np.float64)
        for kb in mesh.shape_keys.key_blocks[1:]:
            if kb.mute or abs(kb.value) < 1e-6:
                continue
            kb.data.foreach_get("co", buf)
            pts += (buf.reshape((n, 3)) - base_copy) * float(kb.value)
    else:
        pts = np.empty(n * 3, dtype=np.float64)
        mesh.vertices.foreach_get("co", pts)
        pts = pts.reshape((n, 3))

    mw = np.array(obj.matrix_world, dtype=np.float64)
    pts_h = np.concatenate([pts, np.ones((n, 1), dtype=np.float64)], axis=1)
    return (pts_h @ mw.T)[:, :3]


def ensure_evaluated_body_mesh(basemesh: bpy.types.Object, subdiv_level: int = 1) -> tuple[bpy.types.Mesh, BVHTree]:
    """Build a temporary clean body-only quad mesh (helpers removed) for garment extraction."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    # Temporarily disable Subsurf and Armature so we work in clean rest pose with Mask helpers applied
    orig_states = []
    for m in basemesh.modifiers:
        orig_states.append((m, m.show_viewport))
        if m.type in ("SUBSURF", "ARMATURE"):
            m.show_viewport = False
        elif m.type == "MASK":
            m.show_viewport = True
    bpy.context.view_layer.update()

    eval_obj = basemesh.evaluated_get(depsgraph)
    raw_mesh = bpy.data.meshes.new_from_object(eval_obj)

    for m, st in orig_states:
        m.show_viewport = st
    bpy.context.view_layer.update()

    # Subdivide 1 level with Catmull-Clark for silky-smooth garment contours
    tmp_obj = bpy.data.objects.new("_tmp_body_eval", raw_mesh)
    bpy.context.scene.collection.objects.link(tmp_obj)
    tmp_obj.matrix_world = basemesh.matrix_world.copy()
    if subdiv_level > 0:
        ss = tmp_obj.modifiers.new("Sub", "SUBSURF")
        ss.levels = subdiv_level
        ss.render_levels = subdiv_level
        bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        sub_mesh = bpy.data.meshes.new_from_object(tmp_obj.evaluated_get(depsgraph))
        bpy.data.objects.remove(tmp_obj, do_unlink=True)
        bpy.data.meshes.remove(raw_mesh)
        mesh_out = sub_mesh
    else:
        bpy.data.objects.remove(tmp_obj, do_unlink=True)
        mesh_out = raw_mesh

    # Transform vertices into world space
    mw = basemesh.matrix_world
    for v in mesh_out.vertices:
        v.co = mw @ v.co
    mesh_out.update()

    bm = bmesh.new()
    bm.from_mesh(mesh_out)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    return mesh_out, bvh


def make_athletic_fabric_material(
    name: str,
    color_rgb: list[float],
    roughness: float = 0.62,
    sheen: float = 0.35,
    bump_strength: float = 0.035,
    weave_scale: float = 280.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (250, 0)
    bsdf.inputs["Roughness"].default_value = roughness
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = sheen * 0.45
    if "Sheen Tint" in bsdf.inputs:
        # Match fabric color so Sheen never washes dark garments to pale grey!
        st = bsdf.inputs["Sheen Tint"]
        if st.type == "RGBA":
            st.default_value = (min(1.0, color_rgb[0] * 1.4), min(1.0, color_rgb[1] * 1.4), min(1.0, color_rgb[2] * 1.4), 1.0)
        else:
            st.default_value = 0.85
    if "Sheen Roughness" in bsdf.inputs:
        bsdf.inputs["Sheen Roughness"].default_value = 0.65
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22

    # Ambient occlusion crevice shading for crisp fabric folds
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-320, 180)
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.08
    ao.inputs["Color"].default_value = (*color_rgb, 1.0)

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.location = (-40, 160)
    mix_ao.inputs["Factor"].default_value = 0.30
    mix_ao.inputs["A"].default_value = (*color_rgb, 1.0)

    # Fine athletic knit micro-weave bump
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-780, -200)

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-520, -140)
    wave.wave_type = "BANDS"
    wave.bands_direction = "Y"
    wave.inputs["Scale"].default_value = weave_scale
    wave.inputs["Distortion"].default_value = 0.6
    wave.inputs["Detail"].default_value = 2.0

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-520, -360)
    noise.inputs["Scale"].default_value = weave_scale * 1.4
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.65

    mix_tex = nt.nodes.new("ShaderNodeMix")
    mix_tex.data_type = "FLOAT"
    mix_tex.location = (-260, -220)
    mix_tex.inputs["Factor"].default_value = 0.45

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-20, -220)
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.0015

    nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], mix_tex.inputs["A"])
    nt.links.new(noise.outputs["Fac"], mix_tex.inputs["B"])
    nt.links.new(mix_tex.outputs["Result"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_smooth_chest_bvh(src_mesh: bpy.types.Mesh, arm: bpy.types.Object, is_female: bool) -> BVHTree:
    """Build a BVH for tank clearance leveling ONLY the small anterior bust apexes (keeps outer chest exact!)."""
    bm = bmesh.new()
    bm.from_mesh(src_mesh)
    bm.verts.ensure_lookup_table()
    if is_female:
        sh_l = get_bone_head_world(arm, "upperarm01.L")
        sh_z = sh_l.z
        # Keep smoothing strictly inside the central bust (abs(x) < 0.115), NEVER pulling outer armpit inward!
        chest_v = [
            v for v in bm.verts
            if v.co.y < -0.09 and abs(v.co.x) < 0.115 and (sh_z - 0.25) < v.co.z < (sh_z - 0.11)
        ]
        for _ in range(45):
            np_map = {}
            for v in chest_v:
                nbs = [e.other_vert(v).co for e in v.link_edges]
                if nbs:
                    np_map[v] = v.co.lerp(sum(nbs, Vector()) / len(nbs), 0.55)
            for v, p in np_map.items():
                v.co = p
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    return bvh


def extract_smooth_garment(
    name: str,
    src_mesh: bpy.types.Mesh,
    body_bvh: BVHTree,
    sdf_fn,
    offset_normal: float,
    post_deform_fn=None,
    boundary_relax_iters: int = 6,
    add_trim_zone: bool = False,
) -> bpy.types.Object:
    """Extract a tailor-cut 3D quad garment shell using exact analytical SDF zero-crossing bisection!"""
    bm = bmesh.new()
    bm.from_mesh(src_mesh)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # 1) Store exact analytical SDF & original-vert flag in native BMesh custom data layers
    # (survives bmesh.ops.subdivide_edges cleanly in Blender 4.5!)
    sdf_lay = bm.verts.layers.float.new("mif_sdf")
    orig_lay = bm.verts.layers.int.new("mif_orig")
    for v in bm.verts:
        v[sdf_lay] = float(sdf_fn(v.co.x, v.co.y, v.co.z))
        v[orig_lay] = 1

    cross_edges = [
        e for e in bm.edges if (e.verts[0][sdf_lay] <= 0.0) != (e.verts[1][sdf_lay] <= 0.0)
    ]

    # 2) Subdivide crossing edges so every quad gets an exact smooth interior cut edge along sdf == 0!
    if cross_edges:
        res = bmesh.ops.subdivide_edges(bm, edges=cross_edges, cuts=1, use_grid_fill=False)
        bm.verts.ensure_lookup_table()
        # Mark newly created split vertices explicitly as orig_lay = 0 (since BMesh interpolates 1 onto them!)
        new_verts = [g for g in res.get("geom_inner", []) if isinstance(g, bmesh.types.BMVert)]
        for nv in new_verts:
            nv[orig_lay] = 0
        snap_targets = {}
        for nv in new_verts:
            orig_nbs = [e.other_vert(nv) for e in nv.link_edges if e.other_vert(nv)[orig_lay] == 1]
            placed = False
            for i in range(len(orig_nbs)):
                for j in range(i + 1, len(orig_nbs)):
                    v0, v1 = orig_nbs[i], orig_nbs[j]
                    s0, s1 = v0[sdf_lay], v1[sdf_lay]
                    if (s0 <= 0.0) != (s1 <= 0.0):
                        t = max(0.08, min(0.92, abs(s0) / (abs(s0) + abs(s1) + 1e-12)))
                        p = v0.co.lerp(v1.co, t)
                        hit, _, _, _ = body_bvh.find_nearest(p)
                        snap_targets[nv] = hit if hit is not None else p
                        nv[sdf_lay] = 0.0
                        placed = True
                        break
                if placed:
                    break
            if not placed:
                nv[sdf_lay] = float(sdf_fn(nv.co.x, nv.co.y, nv.co.z))
        for nv, p in snap_targets.items():
            nv.co = p

    # 3) Delete exterior vertices cleanly using live bm.verts!
    del_verts = [v for v in bm.verts if v[sdf_lay] > 1e-5]
    if del_verts:
        bmesh.ops.delete(bm, geom=del_verts, context="VERTS")
    print(f"Extracted exact-SDF garment '{name}': {len(bm.verts)} verts, {len(bm.faces)} faces", flush=True)

    loose_v = [v for v in bm.verts if not v.link_faces]
    if loose_v:
        bmesh.ops.delete(bm, geom=loose_v, context="VERTS")

    # 4) Gentle tangential smoothing along the already exact boundary loops for razor-silky curves!
    for _ in range(max(4, boundary_relax_iters)):
        bverts = [v for v in bm.verts if v.is_boundary]
        new_b = {}
        for v in bverts:
            bn = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
            if len(bn) == 2:
                p = v.co.lerp((bn[0].co + bn[1].co) * 0.5, 0.50)
                hit, _, _, _ = body_bvh.find_nearest(p)
                new_b[v] = hit if hit is not None else p
        for v, p in new_b.items():
            v.co = p

    bm.normal_update()

    # 5) Optional custom athletic garment shaping (chest compression bridge, jogger ease, cuffs)
    if post_deform_fn is not None:
        post_deform_fn(bm)
        bm.normal_update()

    # 6) Offset cleanly outward along normals
    if offset_normal > 0.0:
        for v in bm.verts:
            v.co += v.normal * offset_normal

    # 7) Optional stitched collar/armhole/hem trim band (material_index = 1 + subtle +0.8mm rib lift)
    if add_trim_zone:
        bverts_set = {v for v in bm.verts if v.is_boundary}
        for f in bm.faces:
            if any(v in bverts_set for v in f.verts):
                f.material_index = 1
        for v in bverts_set:
            v.co += v.normal * 0.0007

    # 8) Strict BVH minimum-clearance enforcement so smoothed garment NEVER dips behind skin!
    min_clear = max(0.0018, offset_normal * 0.82)
    for v in bm.verts:
        hit, hit_n, _, _ = body_bvh.find_nearest(v.co)
        if hit is not None and hit_n is not None and hit_n.length > 1e-6:
            signed_d = (v.co - hit).dot(hit_n.normalized())
            if signed_d < min_clear:
                v.co = hit + hit_n.normalized() * min_clear

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    for poly in mesh.polygons:
        poly.use_smooth = True
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def bind_garment_to_rig(
    garment: bpy.types.Object,
    basemesh: bpy.types.Object,
    arm: bpy.types.Object,
    solidify_thickness: float,
    subsurf_levels: int = 1,
    corrective_iters: int = 5,
    allowed_bone_prefixes: tuple[str, ...] | None = None,
) -> None:
    """Transfer 163-bone vertex weights from basemesh with strict anatomical bone whitelist."""
    garment.parent = arm

    bone_names = {b.name for b in arm.data.bones}
    if allowed_bone_prefixes is not None:
        allowed_bones = {
            bn for bn in bone_names if any(bn.startswith(pref) for pref in allowed_bone_prefixes)
        }
    else:
        allowed_bones = bone_names

    for vg in basemesh.vertex_groups:
        if vg.name in allowed_bones and vg.name not in garment.vertex_groups:
            garment.vertex_groups.new(name=vg.name)

    dt = garment.modifiers.new("TransferWeights", "DATA_TRANSFER")
    dt.object = basemesh
    dt.use_vert_data = True
    dt.data_types_verts = {"VGROUP_WEIGHTS"}
    dt.vert_mapping = "POLYINTERP_NEAREST"
    dt.layers_vgroup_select_src = "ALL"
    dt.layers_vgroup_select_dst = "NAME"

    bpy.ops.object.select_all(action="DESELECT")
    garment.select_set(True)
    bpy.context.view_layer.objects.active = garment
    bpy.ops.object.modifier_apply(modifier=dt.name)

    # Strictly strip any non-whitelisted groups (prevents hand/finger weights ever leaking onto pants/torso!)
    for vg in list(garment.vertex_groups):
        if vg.name not in allowed_bones:
            garment.vertex_groups.remove(vg)

    # Safety: ensure ZERO unweighted vertices exist after stripping disallowed bone groups!
    fallback_vg = garment.vertex_groups.get("spine05") or garment.vertex_groups.get("root") or (garment.vertex_groups[0] if garment.vertex_groups else None)
    if fallback_vg is not None:
        unweighted = [v.index for v in garment.data.vertices if sum(g.weight for g in v.groups) < 1e-4]
        if unweighted:
            fallback_vg.add(unweighted, 1.0, "REPLACE")
            print(f"Repaired {len(unweighted)} zero-weight verts on {garment.name} -> {fallback_vg.name}", flush=True)

    # Normalize remaining weights cleanly
    try:
        bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
    except Exception:
        pass

    # Deformation stack: ARMATURE (Linear Blend matching body!) -> CORRECTIVE_SMOOTH -> SOLIDIFY -> SUBSURF
    arm_mod = garment.modifiers.new("Armature", "ARMATURE")
    arm_mod.object = arm
    arm_mod.use_deform_preserve_volume = False

    if corrective_iters > 0:
        cs = garment.modifiers.new("CorrectiveSmooth", "CORRECTIVE_SMOOTH")
        cs.factor = 0.65
        cs.iterations = max(6, corrective_iters)
        cs.smooth_type = "LENGTH_WEIGHTED"
        cs.use_only_smooth = True
        cs.rest_source = "BIND"
        try:
            bpy.ops.object.correctivesmooth_bind(modifier=cs.name)
        except Exception:
            pass

    if solidify_thickness > 0.0:
        sol = garment.modifiers.new("Solidify", "SOLIDIFY")
        sol.thickness = solidify_thickness
        sol.offset = 1.0
        sol.use_rim = True
        sol.use_even_offset = True
        if len(garment.data.materials) > 1:
            sol.material_offset_rim = 1

    if subsurf_levels > 0:
        ss = garment.modifiers.new("Subdivision", "SUBSURF")
        ss.levels = 1
        ss.render_levels = subsurf_levels


def build_tank_top(
    basemesh: bpy.types.Object,
    arm: bpy.types.Object,
    sub_body_mesh: bpy.types.Mesh,
    body_bvh: BVHTree,
    cfg: dict,
    studio_cfg: dict,
    is_female: bool,
) -> tuple[bpy.types.Object, callable]:
    """Create a tailored separate 3D athletic tank top (racerback female / classic athletic male)."""
    sh_l = get_bone_head_world(arm, "upperarm01.L")
    clav_l = get_bone_head_world(arm, "clavicle.L")
    spine2 = get_bone_head_world(arm, "spine02")
    spine3 = get_bone_head_world(arm, "spine03")
    neck = get_bone_head_world(arm, "neck01")
    hip_l = get_bone_head_world(arm, "upperleg01.L")

    sh_x = abs(sh_l.x)
    sh_z = sh_l.z
    clav_z = clav_l.z
    waist_z = hip_l.z + (0.125 if is_female else 0.130)
    hem_z = waist_z - float(cfg.get("waist_drop_below_navel", 0.075)) + 0.015
    style = cfg.get("style", "racerback" if is_female else "athletic_male")

    def tank_sdf(x: float, y: float, z: float) -> float:
        ax = abs(x)
        # Keep strictly on torso, never bleeding onto head
        if z > neck.z + 0.035:
            return 1.0
        # Bottom hem slightly curved down in front/back
        hem_curve = hem_z - 0.010 * math.cos(min(1.0, ax / 0.16) * math.pi * 0.5)
        d_bot = hem_curve - z

        # Smooth athletic U-scoop neckline (y < 0 is FRONT in MPFB/MakeHuman world space!)
        if y < 0.0:
            scoop_depth = 0.088 if is_female else 0.076
            neck_w = 0.068 if is_female else 0.076
            t_n = min(1.0, ax / neck_w)
            # Round U-shape (cubic-quartic curve stays flat at center, rises steeply into straps!)
            neck_z = (clav_z - scoop_depth) + (scoop_depth + 0.055) * (t_n ** 3.0)
            d_neck = z - min(neck.z + 0.012, neck_z)
        else:
            back_scoop = 0.042 if is_female else 0.032
            neck_w = 0.066 if is_female else 0.076
            t_n = min(1.0, ax / neck_w)
            neck_z = (clav_z - back_scoop) + (back_scoop + 0.050) * (t_n ** 2.6)
            d_neck = z - min(neck.z + 0.012, neck_z)

        # Wide athletic shoulder straps (3.8-4.5 cm wide over shoulder!) & clean armhole arcs
        h_below_sh = max(0.0, (sh_z + 0.055) - z)
        if style == "racerback" and y > 0.025:
            # Athletic racerback: wide over shoulders, curves smoothly inward between scapulae (min half-width ~5.8 cm)
            u = min(1.0, max(0.0, (h_below_sh - 0.020) / 0.21))
            pinch = math.sin(math.pi * min(1.0, u / 0.78)) ** 1.3
            racer_w = (sh_x * 0.72) * (1.0 - 0.44 * pinch)
            arm_cut_x = racer_w + (sh_x * 0.52) * (u ** 2.4)
        else:
            # Front or classic male athletic tank: generous athletic strap width -> clean curved armhole!
            u = min(1.0, max(0.0, (h_below_sh - 0.025) / (0.185 if is_female else 0.205)))
            strap_outer = sh_x * (0.74 if is_female else 0.78)
            arm_cut_x = strap_outer + (sh_x * 0.44) * (u ** 2.0)

        # Below armpit, exclude upper arms strictly!
        if z > sh_z - 0.19:
            max_x = min(arm_cut_x, sh_x + 0.012)
        else:
            max_x = min(sh_x + 0.04, 0.25)
        d_arm = ax - max_x

        return max(d_bot, d_neck, d_arm)

    bust_smooth = float(cfg.get("bust_smooth_strength", 1.0))

    def shape_tank(bm: bmesh.types.BMesh) -> None:
        """Smooth athletic sports-compression contour across bust/chest (ZERO nipple bump!) + crisp hem."""
        # 1) Broad athletic chest smoothing + sternum bridging so bust reads as supportive sports fabric
        chest_verts = [
            v for v in bm.verts
            if not v.is_boundary
            and v.co.y < -0.02
            and abs(v.co.x) < sh_x * 0.92
            and (sh_z - 0.30) < v.co.z < (sh_z - 0.02)
        ]
        # Flatten localized small nipple tips smoothly toward neighborhood plane first (female)
        if is_female and chest_verts:
            for _ in range(75):
                new_p = {}
                for v in chest_verts:
                    nbs = [e.other_vert(v).co for e in v.link_edges]
                    if not nbs:
                        continue
                    avg = sum(nbs, Vector()) / len(nbs)
                    p = v.co.lerp(avg, 0.68 * bust_smooth)
                    if abs(v.co.x) < 0.085 and (sh_z - 0.23) < v.co.z < (sh_z - 0.08):
                        p.y = min(p.y, v.co.y - 0.0005)
                    new_p[v] = p
                for v, p in new_p.items():
                    v.co = p
            bm.normal_update()
            for v in chest_verts:
                if abs(v.co.x) < 0.140 and (sh_z - 0.26) < v.co.z < (sh_z - 0.06):
                    w_z = math.sin(math.pi * max(0.0, min(1.0, (v.co.z - (sh_z - 0.26)) / 0.20)))
                    v.co.y -= 0.0065 * w_z
        else:
            for _ in range(10):
                new_p = {}
                for v in chest_verts:
                    nbs = [e.other_vert(v).co for e in v.link_edges]
                    if nbs:
                        avg = sum(nbs, Vector()) / len(nbs)
                        new_p[v] = v.co.lerp(avg, 0.45 * bust_smooth)
                for v, p in new_p.items():
                    v.co = p

        # Extra +2.2 mm strap clearance over collarbone/shoulder so forward-arm poses NEVER clip straps!
        bm.normal_update()
        for v in bm.verts:
            if v.co.z > sh_z - 0.04:
                t_s = max(0.0, min(1.0, (v.co.z - (sh_z - 0.04)) / 0.08))
                v.co += v.normal * (0.0024 * t_s)

        # 2) Subtle realistic hem ease around lower abdomen/hips so tank sits cleanly OVER leggings/joggers
        for v in bm.verts:
            if v.co.z < waist_z + 0.05:
                t = max(0.0, min(1.0, ((waist_z + 0.05) - v.co.z) / 0.14))
                ease = (0.0055 if is_female else 0.0145) * (t * t)
                v.co.x += (1.0 if v.co.x >= 0 else -1.0) * ease * 0.55
                v.co.y += (-1.0 if v.co.y < 0 else 1.0) * ease * 0.85

    tank_bvh = build_smooth_chest_bvh(sub_body_mesh, arm, is_female)
    tank_obj = extract_smooth_garment(
        name="MIF_TankTop",
        src_mesh=sub_body_mesh,
        body_bvh=tank_bvh,
        sdf_fn=tank_sdf,
        offset_normal=float(cfg.get("offset_normal", 0.0028)),
        post_deform_fn=shape_tank,
        boundary_relax_iters=6,
        add_trim_zone=True,
    )

    pal = studio_cfg["palette"]
    tank_mat = make_athletic_fabric_material(
        "MIF_PetrolTank_Mat",
        pal[cfg.get("color_key", "petrol_teal")],
        roughness=float(cfg.get("roughness", 0.62)),
        sheen=0.32,
        bump_strength=0.032,
        weave_scale=300.0,
    )
    trim_mat = make_athletic_fabric_material(
        "MIF_PetrolTank_Trim_Mat",
        pal[cfg.get("trim_color_key", "petrol_teal_trim")],
        roughness=float(cfg.get("roughness", 0.62)) + 0.06,
        sheen=0.22,
        bump_strength=0.055,
        weave_scale=440.0,
    )
    tank_obj.data.materials.append(tank_mat)
    tank_obj.data.materials.append(trim_mat)
    bind_garment_to_rig(
        tank_obj,
        basemesh,
        arm,
        solidify_thickness=float(cfg.get("solidify_thickness", 0.0030)),
        subsurf_levels=1,
        corrective_iters=8,
        allowed_bone_prefixes=("root", "spine", "pelvis", "breast", "clavicle", "shoulder01", "upperarm01", "neck01"),
    )
    return tank_obj, tank_sdf


def build_bottoms(
    basemesh: bpy.types.Object,
    arm: bpy.types.Object,
    sub_body_mesh: bpy.types.Mesh,
    body_bvh: BVHTree,
    cfg: dict,
    studio_cfg: dict,
    is_female: bool,
) -> tuple[bpy.types.Object, callable]:
    """Create separate 3D high-waisted leggings (female) or tapered cuffed joggers (male)."""
    hip_l = get_bone_head_world(arm, "upperleg01.L")
    knee_l = get_bone_head_world(arm, "lowerleg01.L")
    ankle_l = get_bone_head_world(arm, "foot.L")

    waist_z = hip_l.z + float(cfg.get("waist_above_hips", 0.132))
    ankle_cut_z = max(ankle_l.z + 0.032, float(cfg.get("ankle_cut_z", 0.118)))
    style = cfg.get("style", "leggings" if is_female else "joggers")

    def bottoms_sdf(x: float, y: float, z: float) -> float:
        # Exclude hands/arms hanging next to hips!
        ax = abs(x)
        if z > hip_l.z - 0.30 and ax > 0.255:
            return 1.0
        d_top = z - waist_z
        d_bot = ankle_cut_z - z
        return max(d_top, d_bot)

    cuff_h = float(cfg.get("cuff_height", 0.055))

    def shape_bottoms(bm: bmesh.types.BMesh) -> None:
        if style == "joggers":
            # True tapered athletic joggers: relaxed thighs/hips + billow over distinct ribbed ankle cuff!
            pelvis_verts = [v for v in bm.verts if v.co.z > knee_l.z + 0.02]
            for _ in range(18):
                new_p = {}
                for v in pelvis_verts:
                    if v.is_boundary:
                        continue
                    nbs = [e.other_vert(v).co for e in v.link_edges]
                    if not nbs:
                        continue
                    avg = sum(nbs, Vector()) / len(nbs)
                    w = 0.52 if v.co.z > hip_l.z - 0.24 else 0.26
                    new_p[v] = v.co.lerp(avg, w)
                for v, p in new_p.items():
                    v.co = p
            bm.normal_update()
            for v in bm.verts:
                if v.co.z > waist_z - 0.055:
                    wt = max(0.0, min(1.0, (v.co.z - (waist_z - 0.055)) / 0.055))
                    v.co -= v.normal * (0.0052 * wt)
                elif v.co.z < ankle_cut_z + cuff_h:
                    v.co -= v.normal * 0.0048
                elif v.co.z < ankle_cut_z + cuff_h + 0.085:
                    bt = (v.co.z - (ankle_cut_z + cuff_h)) / 0.085
                    v.co += v.normal * (0.0085 * math.sin(math.pi * bt) + 0.0035 * bt)
                elif v.co.z < knee_l.z:
                    t = (v.co.z - (ankle_cut_z + cuff_h + 0.085)) / max(0.01, (knee_l.z - (ankle_cut_z + cuff_h + 0.085)))
                    v.co += v.normal * (0.0035 + 0.0075 * t)
                else:
                    t = min(1.0, (v.co.z - knee_l.z) / max(0.01, ((waist_z - 0.055) - knee_l.z)))
                    ease = 0.0145 * math.sin(math.pi * min(1.0, t * 0.92)) + 0.0035
                    v.co += v.normal * ease
            for f in bm.faces:
                if f.calc_center_median().z < ankle_cut_z + cuff_h:
                    f.material_index = 1
        else:
            rise_verts = [
                v for v in bm.verts
                if not v.is_boundary
                and abs(v.co.x) < 0.065
                and v.co.y < 0.0
                and (hip_l.z - 0.12) < v.co.z < (hip_l.z + 0.04)
            ]
            for _ in range(6):
                new_p = {}
                for v in rise_verts:
                    nbs = [e.other_vert(v).co for e in v.link_edges]
                    if nbs:
                        avg = sum(nbs, Vector()) / len(nbs)
                        new_p[v] = v.co.lerp(avg, 0.35)
                for v, p in new_p.items():
                    v.co = p
            for v in bm.verts:
                if v.co.z > waist_z - 0.045:
                    v.co += v.normal * 0.0012

    bottoms_obj = extract_smooth_garment(
        name="MIF_Bottoms",
        src_mesh=sub_body_mesh,
        body_bvh=body_bvh,
        sdf_fn=bottoms_sdf,
        offset_normal=float(cfg.get("offset_normal", 0.0018)),
        post_deform_fn=shape_bottoms,
        boundary_relax_iters=5,
        add_trim_zone=False,
    )

    pal = studio_cfg["palette"]
    bot_mat = make_athletic_fabric_material(
        "MIF_Bottoms_Mat",
        pal[cfg.get("color_key", "charcoal_leggings" if is_female else "charcoal_joggers")],
        roughness=float(cfg.get("roughness", 0.56 if is_female else 0.78)),
        sheen=0.26 if is_female else 0.30,
        bump_strength=0.024 if is_female else 0.048,
        weave_scale=340.0 if is_female else 220.0,
    )
    bottoms_obj.data.materials.append(bot_mat)
    if style == "joggers":
        cuff_mat = make_athletic_fabric_material(
            "MIF_Bottoms_Cuff_Mat",
            pal[cfg.get("cuff_color_key", "charcoal_cuff")],
            roughness=0.84,
            sheen=0.20,
            bump_strength=0.075,
            weave_scale=420.0,
        )
        bottoms_obj.data.materials.append(cuff_mat)
    bind_garment_to_rig(
        bottoms_obj,
        basemesh,
        arm,
        solidify_thickness=float(cfg.get("solidify_thickness", 0.0020 if is_female else 0.0034)),
        subsurf_levels=1,
        corrective_iters=8,
        allowed_bone_prefixes=("root", "spine05", "spine04", "pelvis", "upperleg", "lowerleg", "foot"),
    )
    return bottoms_obj, bottoms_sdf


def add_body_clothing_mask(basemesh: bpy.types.Object, arm: bpy.types.Object, tank_sdf, bottoms_sdf) -> None:
    """Hide deeply covered interior torso/leg skin using exact morphed world coords (never near edges!)."""
    vg = basemesh.vertex_groups.get("MIF_CoveredSkin")
    if vg is None:
        vg = basemesh.vertex_groups.new(name="MIF_CoveredSkin")

    sh_l = get_bone_head_world(arm, "upperarm01.L")
    knee_l = get_bone_head_world(arm, "lowerleg01.L")
    sh_z = sh_l.z
    sh_x = abs(sh_l.x)
    pts = get_morphed_world_verts(basemesh)
    covered = []
    for idx in range(len(pts)):
        px, py, pz = float(pts[idx, 0]), float(pts[idx, 1]), float(pts[idx, 2])
        # Tank interior: strictly deep chest/mid-torso below armpit (never straps/neck/shoulders!)
        in_tank = tank_sdf(px, py, pz) < -0.055 and pz < (sh_z - 0.14) and abs(px) < (sh_x * 0.78)
        # Bottoms interior: strictly thighs/pelvis above knees so calves & ankles are 100% solid!
        in_bot = bottoms_sdf(px, py, pz) < -0.055 and pz > (knee_l.z + 0.04)
        if in_tank or in_bot:
            covered.append(idx)

    if covered:
        vg.add(covered, 1.0, "REPLACE")
        mask_mod = basemesh.modifiers.new("MIF_HideCoveredSkin", "MASK")
        mask_mod.vertex_group = vg.name
        mask_mod.invert_vertex_group = True
        bpy.ops.object.select_all(action="DESELECT")
        basemesh.select_set(True)
        bpy.context.view_layer.objects.active = basemesh
        try:
            bpy.ops.object.modifier_move_to_index(modifier=mask_mod.name, index=1)
        except Exception:
            pass
        print(f"Masked {len(covered)} deeply covered interior skin verts under garments", flush=True)


def fix_shoes_ankle_delete_mask(basemesh: bpy.types.Object, trim_z: float) -> None:
    """Un-mask lower shin & ankle vertices using exact morphed world coords so bare ankles show cleanly!"""
    pts = get_morphed_world_verts(basemesh)
    safe_foot_z = trim_z - 0.025
    for mod in basemesh.modifiers:
        if mod.type != "MASK" or not mod.vertex_group:
            continue
        vg_name = mod.vertex_group
        if "shoe" in vg_name.lower() or vg_name.lower().startswith("delete."):
            vg = basemesh.vertex_groups.get(vg_name)
            if vg is None:
                continue
            unmasked = [i for i in range(len(pts)) if float(pts[i, 2]) > safe_foot_z]
            if unmasked:
                vg.remove(unmasked)
                print(f"Un-masked {len(unmasked)} morphed shin/ankle verts from '{vg_name}' above z={safe_foot_z:.3f}m", flush=True)


def upgrade_shoes_lowcut_ivory(
    shoes_obj: bpy.types.Object,
    trim_z: float,
    ivory_rgb: list[float],
    sole_rgb: list[float],
) -> None:
    """Trim tall tube-sock off shoes05 above collar Z and recolor to crisp athletic white/ivory."""
    if shoes_obj is None:
        return
    mw = shoes_obj.matrix_world
    bm = bmesh.new()
    bm.from_mesh(shoes_obj.data)
    bm.verts.ensure_lookup_table()
    # Delete tall sock geometry cleanly above sneaker collar
    del_verts = [v for v in bm.verts if (mw @ v.co).z > trim_z]
    if del_verts:
        bmesh.ops.delete(bm, geom=del_verts, context="VERTS")
        print(f"Trimmed {len(del_verts)} tall-sock verts from {shoes_obj.name} (z > {trim_z:.3f}m)", flush=True)
    bm.to_mesh(shoes_obj.data)
    bm.free()
    shoes_obj.data.update()

    # Recolor sneaker material cleanly while keeping baked lace/seam shading detail!
    for slot in shoes_obj.material_slots:
        mat = slot.material
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        tex = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
        if bsdf is None:
            continue
        bsdf.inputs["Roughness"].default_value = 0.52
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.35
        if tex is not None:
            # Desaturate + brighten original sneaker detail map and tint clean warm ivory
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.inputs["Saturation"].default_value = 0.05
            hsv.inputs["Value"].default_value = 1.25
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].position = 0.12
            ramp.color_ramp.elements[0].color = (ivory_rgb[0] * 0.55, ivory_rgb[1] * 0.54, ivory_rgb[2] * 0.53, 1.0)
            ramp.color_ramp.elements[1].position = 0.82
            ramp.color_ramp.elements[1].color = (*ivory_rgb, 1.0)
            nt.links.new(tex.outputs["Color"], hsv.inputs["Color"])
            nt.links.new(hsv.outputs["Color"], ramp.inputs["Fac"])
            nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        else:
            bsdf.inputs["Base Color"].default_value = (*ivory_rgb, 1.0)


def upgrade_hair_and_brows_materials(arm: bpy.types.Object, styling: dict) -> None:
    """Refine hair and eyebrow shaders for crisp dark studio espresso finish."""
    hair_rgb = styling.get("hair_tint", [0.030, 0.015, 0.009])
    hair_rough = float(styling.get("hair_roughness", 0.36))
    brow_rgb = styling.get("eyebrow_tint", [0.022, 0.011, 0.007])

    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        lname = obj.name.lower()
        is_hair = "hair" in lname or "bun" in lname or "short" in lname or "ponytail" in lname
        is_brow = "eyebrow" in lname or "brow" in lname
        is_lash = "eyelash" in lname or "lash" in lname
        if not (is_hair or is_brow or is_lash):
            continue
        for slot in obj.material_slots:
            mat = slot.material
            if not mat or not mat.use_nodes:
                continue
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None:
                continue
            # Find any texture feeding Base Color so we preserve strand variation while tinting!
            bc_input = bsdf.inputs["Base Color"]
            tint = brow_rgb if (is_brow or is_lash) else hair_rgb
            if is_hair:
                bsdf.inputs["Roughness"].default_value = max(0.58, hair_rough)
                if "Coat Weight" in bsdf.inputs:
                    bsdf.inputs["Coat Weight"].default_value = 0.0
                if "Specular IOR Level" in bsdf.inputs:
                    bsdf.inputs["Specular IOR Level"].default_value = 0.08
                if "Sheen Weight" in bsdf.inputs:
                    bsdf.inputs["Sheen Weight"].default_value = 0.0
            if bc_input.is_linked:
                src_socket = bc_input.links[0].from_socket
                nt.links.remove(bc_input.links[0])
                bw = nt.nodes.new("ShaderNodeRGBToBW")
                ramp = nt.nodes.new("ShaderNodeValToRGB")
                ramp.color_ramp.elements[0].position = 0.05
                ramp.color_ramp.elements[0].color = (tint[0] * 0.25, tint[1] * 0.25, tint[2] * 0.25, 1.0)
                hi_mult = 1.25 if (is_brow or is_lash) else 1.85
                ramp.color_ramp.elements[1].position = 0.85
                ramp.color_ramp.elements[1].color = (
                    min(1.0, tint[0] * hi_mult),
                    min(1.0, tint[1] * hi_mult),
                    min(1.0, tint[2] * hi_mult),
                    1.0,
                )
                nt.links.new(src_socket, bw.inputs["Color"])
                nt.links.new(bw.outputs["Val"], ramp.inputs["Fac"])
                nt.links.new(ramp.outputs["Color"], bc_input)
            else:
                bc_input.default_value = (*tint, 1.0)


def compute_muscle_and_beard_attributes(
    basemesh: bpy.types.Object,
    arm: bpy.types.Object,
    beard_enabled: bool,
) -> list[str]:
    """Compute smooth anatomical muscle highlight vertex attributes + optional male stubble mask."""
    mesh = basemesh.data
    pts = get_morphed_world_verts(basemesh)

    def b_head(name: str) -> np.ndarray:
        return np.array(tuple(get_bone_head_world(arm, name)), dtype=np.float64)

    def b_tail(name: str) -> np.ndarray:
        return np.array(tuple(get_bone_tail_world(arm, name)), dtype=np.float64)

    def capsule_mask(
        a: np.ndarray,
        b: np.ndarray,
        t_min: float,
        t_max: float,
        max_r: float,
        dir_vec: np.ndarray | None = None,
        dir_min: float = -1.0,
        side_sign: int = 0,
    ) -> np.ndarray:
        ab = b - a
        ab_len2 = float(np.dot(ab, ab)) + 1e-12
        rel = pts - a
        t = (rel @ ab) / ab_len2
        proj = a + np.outer(np.clip(t, 0.0, 1.0), ab)
        rad_v = pts - proj
        r = np.linalg.norm(rad_v, axis=1)

        # Smooth longitudinal bell between t_min and t_max
        t_mid = 0.5 * (t_min + t_max)
        t_half = max(1e-4, 0.5 * (t_max - t_min))
        u = np.clip(1.0 - np.abs(t - t_mid) / t_half, 0.0, 1.0)
        long_w = u * u * (3.0 - 2.0 * u)

        # Radial falloff
        rad_w = np.clip((max_r - r) / (max_r * 0.45), 0.0, 1.0)
        rad_w = rad_w * rad_w * (3.0 - 2.0 * rad_w)
        w = long_w * rad_w

        if dir_vec is not None:
            dv = dir_vec / (np.linalg.norm(dir_vec) + 1e-12)
            rn = rad_v / (r[:, None] + 1e-9)
            dot = rn @ dv
            dw = np.clip((dot - dir_min) / max(0.15, (1.0 - dir_min) * 0.65), 0.0, 1.0)
            dw = dw * dw * (3.0 - 2.0 * dw)
            w *= dw

        if side_sign < 0:
            w *= (pts[:, 0] < 0.0).astype(np.float64)
        elif side_sign > 0:
            w *= (pts[:, 0] > 0.0).astype(np.float64)
        return np.clip(w, 0.0, 1.0).astype(np.float32)

    masks: dict[str, np.ndarray] = {}
    # NOTE: In MPFB/MakeHuman, -X is anatomical RIGHT (.R), +X is anatomical LEFT (.L), -Y is FRONT!
    for suf, side_sign in [("R", -1), ("L", 1)]:
        sh = b_head(f"upperarm01.{suf}")
        elb = b_head(f"lowerarm01.{suf}")
        wr = b_head(f"wrist.{suf}")
        hip = b_head(f"upperleg01.{suf}")
        kn = b_head(f"lowerleg01.{suf}")
        ank = b_head(f"foot.{suf}")

        # Biceps: bold anterior-lateral belly of upper arm so striated orange pops clearly on BOTH female & male curls!
        masks[f"Biceps_{suf}"] = capsule_mask(sh, elb, 0.14, 0.88, 0.110, np.array([side_sign * 0.35, -1.0, 0.05]), -0.20, side_sign)
        # Triceps: posterior face of upper arm (+Y)
        masks[f"Triceps_{suf}"] = capsule_mask(sh, elb, 0.15, 0.85, 0.095, np.array([0.0, 1.0, 0.0]), 0.10, side_sign)
        # Delts: shoulder cap around upperarm01 head
        masks[f"Delts_{suf}"] = capsule_mask(sh + np.array([0, 0, 0.04]), elb, -0.05, 0.36, 0.115, np.array([side_sign * 0.8, -0.1, 0.4]), -0.15, side_sign)
        # Forearms
        masks[f"Forearms_{suf}"] = capsule_mask(elb, wr, 0.08, 0.72, 0.075, None, -1.0, side_sign)
        # Quads: anterior thigh
        masks[f"Quads_{suf}"] = capsule_mask(hip, kn, 0.12, 0.88, 0.145, np.array([0.0, -1.0, 0.0]), 0.10, side_sign)
        # Glutes: posterior hip/pelvis
        masks[f"Glutes_{suf}"] = capsule_mask(hip + np.array([0, 0, 0.08]), hip - np.array([0, 0, 0.10]), 0.0, 1.0, 0.16, np.array([0.0, 1.0, 0.0]), 0.25, side_sign)
        # Calves: posterior lower leg
        masks[f"Calves_{suf}"] = capsule_mask(kn, ank, 0.10, 0.72, 0.095, np.array([0.0, 1.0, 0.0]), 0.15, side_sign)

    for attr_name, vals in masks.items():
        if attr_name in mesh.attributes:
            mesh.attributes.remove(mesh.attributes[attr_name])
        attr = mesh.attributes.new(name=attr_name, type="FLOAT", domain="POINT")
        attr.data.foreach_set("value", vals)

    # Optional groomed male beard / stubble mask
    if beard_enabled:
        head_base = b_head("head")
        jaw_tip = b_tail("jaw") if "jaw" in arm.data.bones else head_base + np.array([0.0, -0.095, -0.045])
        # Use exact lip bone height if present (oris02 / oris06), fallback to jaw_tip + 0.054!
        if "oris02" in arm.data.bones and "oris06" in arm.data.bones:
            mouth_z = 0.5 * (b_head("oris02")[2] + b_head("oris06")[2])
        else:
            mouth_z = jaw_tip[2] + 0.054
        chin_z = jaw_tip[2] - 0.012
        jaw_y = jaw_tip[1]

        bx = np.abs(pts[:, 0])
        by = pts[:, 1]
        bz = pts[:, 2]

        # Crisp groomed athletic beard contour: jawline + full chin + cheeks + sideburns + upper-lip moustache!
        cheek_top_z = (mouth_z + 0.005) + np.clip((bx - 0.028) / 0.048, 0.0, 1.0) * 0.044
        moustache = (
            np.clip((0.038 - bx) / 0.009, 0.0, 1.0)
            * np.clip((bz - (mouth_z + 0.004)) / 0.003, 0.0, 1.0)
            * np.clip(((mouth_z + 0.019) - bz) / 0.004, 0.0, 1.0)
            * (by < -0.055).astype(np.float64)
        )
        # Exclude ONLY the actual pink lips (shifted cleanly onto lips so chin beard connects right below lower lip!)
        lip_cut = (
            np.clip((0.028 - bx) / 0.005, 0.0, 1.0)
            * np.clip((bz - (mouth_z - 0.004)) / 0.003, 0.0, 1.0)
            * np.clip(((mouth_z + 0.011) - bz) / 0.003, 0.0, 1.0)
        )
        jaw_zone = (
            np.clip((cheek_top_z - bz) / 0.009, 0.0, 1.0)
            * np.clip((bz - (chin_z - 0.016)) / 0.012, 0.0, 1.0)
            * np.clip((0.084 - bx) / 0.009, 0.0, 1.0)
            * np.clip((-0.004 - by) / 0.014, 0.0, 1.0)
        )
        neck_cut = np.clip((bz - (chin_z - 0.005 + 0.24 * np.maximum(0.0, by - jaw_y))) / 0.009, 0.0, 1.0)
        beard = np.clip(np.maximum(jaw_zone * neck_cut, moustache) * (1.0 - 0.98 * lip_cut), 0.0, 1.0).astype(np.float32)

        if "MIF_BeardMask" in mesh.attributes:
            mesh.attributes.remove(mesh.attributes["MIF_BeardMask"])
        b_attr = mesh.attributes.new(name="MIF_BeardMask", type="FLOAT", domain="POINT")
        b_attr.data.foreach_set("value", beard)

    return list(masks.keys())


def wire_skin_muscle_glow_and_stubble(
    basemesh: bpy.types.Object,
    muscle_names: list[str],
    styling: dict,
    studio_cfg: dict,
) -> None:
    """Inject striated anatomical orange muscle glow + optional groomed beard stubble into skin shader."""
    mat = basemesh.active_material
    if mat is None or not mat.use_nodes:
        return
    nt = mat.node_tree
    out_node = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out_node is None or not out_node.inputs["Surface"].is_linked:
        return

    orig_surf_sock = out_node.inputs["Surface"].links[0].from_socket
    nt.links.remove(out_node.inputs["Surface"].links[0])
    cur_surf_sock = orig_surf_sock

    # 1) Optional groomed male beard stubble via crisp matte stubble BSDF mixed cleanly over skin!
    beard_cfg = styling.get("beard_stubble", {})
    if beard_cfg.get("enabled", False):
        bcol = beard_cfg.get("color", [0.020, 0.010, 0.006])
        b_attr = nt.nodes.new("ShaderNodeAttribute")
        b_attr.attribute_name = "MIF_BeardMask"
        b_attr.location = (-860, 420)

        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.location = (-1080, 240)
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.location = (-860, 240)
        noise.inputs["Scale"].default_value = 460.0
        noise.inputs["Detail"].default_value = 8.0
        noise.inputs["Roughness"].default_value = 0.80
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

        ramp = nt.nodes.new("ShaderNodeMapRange")
        ramp.location = (-640, 240)
        ramp.inputs["From Min"].default_value = 0.20
        ramp.inputs["From Max"].default_value = 0.72
        ramp.inputs["To Min"].default_value = 0.74
        ramp.inputs["To Max"].default_value = 1.0
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Value"])

        mul1 = nt.nodes.new("ShaderNodeMath")
        mul1.operation = "MULTIPLY"
        mul1.location = (-440, 360)
        nt.links.new(b_attr.outputs["Fac"], mul1.inputs[0])
        nt.links.new(ramp.outputs["Result"], mul1.inputs[1])

        mul2 = nt.nodes.new("ShaderNodeMath")
        mul2.operation = "MULTIPLY"
        mul2.location = (-240, 360)
        mul2.inputs[1].default_value = float(beard_cfg.get("strength", 0.65))
        nt.links.new(mul1.outputs["Value"], mul2.inputs[0])

        beard_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        beard_bsdf.location = (-20, 420)
        beard_bsdf.inputs["Base Color"].default_value = (*bcol, 1.0)
        beard_bsdf.inputs["Roughness"].default_value = 0.82
        if "Specular IOR Level" in beard_bsdf.inputs:
            beard_bsdf.inputs["Specular IOR Level"].default_value = 0.12
        bump_b = nt.nodes.new("ShaderNodeBump")
        bump_b.location = (-240, 180)
        bump_b.inputs["Strength"].default_value = 0.22
        bump_b.inputs["Distance"].default_value = 0.0012
        nt.links.new(noise.outputs["Fac"], bump_b.inputs["Height"])
        nt.links.new(bump_b.outputs["Normal"], beard_bsdf.inputs["Normal"])

        mix_beard = nt.nodes.new("ShaderNodeMixShader")
        mix_beard.location = (180, 180)
        nt.links.new(mul2.outputs["Value"], mix_beard.inputs["Fac"])
        nt.links.new(cur_surf_sock, mix_beard.inputs[1])
        nt.links.new(beard_bsdf.outputs["BSDF"], mix_beard.inputs[2])
        cur_surf_sock = mix_beard.outputs["Shader"]
        print("Wired groomed male beard stubble shader!", flush=True)

    # Tune athletic skin roughness slightly so delts/biceps/quads catch crisp studio light!
    skin_group = next((n for n in nt.nodes if n.type == "GROUP"), None)
    if skin_group is not None and "Roughness" in skin_group.inputs and "skin_roughness" in styling:
        skin_group.inputs["Roughness"].default_value = float(styling["skin_roughness"])

    # 2) Vivid fiery striated orange anatomical muscle glow overlay (curl.png quality!)
    pal = studio_cfg["palette"]
    c_rim = pal.get("muscle_orange_rim", [0.58, 0.045, 0.002])
    c_core = pal.get("muscle_orange_core", [1.0, 0.14, 0.004])
    c_fiber = pal.get("muscle_orange_fiber", [1.0, 0.48, 0.02])

    # Procedural fine longitudinal anatomical muscle fibers!
    tc_m = nt.nodes.new("ShaderNodeTexCoord")
    tc_m.location = (-900, -520)
    wave_m = nt.nodes.new("ShaderNodeTexWave")
    wave_m.location = (-660, -520)
    wave_m.wave_type = "BANDS"
    wave_m.bands_direction = "X"
    wave_m.inputs["Scale"].default_value = 52.0
    wave_m.inputs["Distortion"].default_value = 4.2
    wave_m.inputs["Detail"].default_value = 5.0
    nt.links.new(tc_m.outputs["Object"], wave_m.inputs["Vector"])

    fiber_mix = nt.nodes.new("ShaderNodeMix")
    fiber_mix.data_type = "RGBA"
    fiber_mix.location = (-400, -520)
    fiber_mix.inputs["A"].default_value = (*c_core, 1.0)
    fiber_mix.inputs["B"].default_value = (*c_fiber, 1.0)
    nt.links.new(wave_m.outputs["Fac"], fiber_mix.inputs["Factor"])

    # Combine active muscle masks * their individual MIF_Glow_<Muscle> value nodes
    accum_sock = None
    for idx, mname in enumerate(muscle_names):
        y_loc = -760 - idx * 95
        attr = nt.nodes.new("ShaderNodeAttribute")
        attr.attribute_name = mname
        attr.location = (-900, y_loc)

        val = nt.nodes.new("ShaderNodeValue")
        val.name = f"MIF_Glow_{mname}"
        val.label = f"MIF_Glow_{mname}"
        val.outputs[0].default_value = 0.0
        val.location = (-900, y_loc - 45)

        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.location = (-660, y_loc)
        nt.links.new(attr.outputs["Fac"], mul.inputs[0])
        nt.links.new(val.outputs[0], mul.inputs[1])

        if accum_sock is None:
            accum_sock = mul.outputs["Value"]
        else:
            mx = nt.nodes.new("ShaderNodeMath")
            mx.operation = "MAXIMUM"
            mx.location = (-420, y_loc)
            nt.links.new(accum_sock, mx.inputs[0])
            nt.links.new(mul.outputs["Value"], mx.inputs[1])
            accum_sock = mx.outputs["Value"]

    clamp_g = nt.nodes.new("ShaderNodeClamp")
    clamp_g.location = (-160, -680)
    nt.links.new(accum_sock, clamp_g.inputs["Value"])

    # Rich anatomical rim-to-core color gradient (deep crimson rim -> fiery striated orange belly!)
    rim_mix = nt.nodes.new("ShaderNodeMix")
    rim_mix.data_type = "RGBA"
    rim_mix.location = (-160, -500)
    rim_mix.inputs["A"].default_value = (*c_rim, 1.0)
    nt.links.new(clamp_g.outputs["Result"], rim_mix.inputs["Factor"])
    nt.links.new(fiber_mix.outputs["Result"], rim_mix.inputs["B"])

    pow_g = nt.nodes.new("ShaderNodeMath")
    pow_g.operation = "POWER"
    pow_g.location = (60, -680)
    pow_g.inputs[1].default_value = 0.48
    nt.links.new(clamp_g.outputs["Result"], pow_g.inputs[0])

    glow_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    glow_bsdf.location = (60, -450)
    glow_bsdf.inputs["Roughness"].default_value = 0.30
    nt.links.new(rim_mix.outputs["Result"], glow_bsdf.inputs["Base Color"])
    if "Emission Color" in glow_bsdf.inputs:
        nt.links.new(rim_mix.outputs["Result"], glow_bsdf.inputs["Emission Color"])
        glow_bsdf.inputs["Emission Strength"].default_value = 2.85

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (360, -180)
    nt.links.new(pow_g.outputs["Value"], mix_sh.inputs["Fac"])
    nt.links.new(cur_surf_sock, mix_sh.inputs[1])
    nt.links.new(glow_bsdf.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out_node.inputs["Surface"])


def setup_studio(sc: bpy.types.Scene, studio_cfg: dict) -> None:
    rc = studio_cfg["render"]
    enable_cuda(sc)
    sc.cycles.samples = int(rc.get("samples_preview", 32))
    sc.cycles.use_denoising = bool(rc.get("use_denoising", True))
    sc.cycles.max_bounces = int(rc.get("max_bounces", 6))
    sc.cycles.diffuse_bounces = int(rc.get("diffuse_bounces", 3))
    sc.cycles.glossy_bounces = int(rc.get("glossy_bounces", 3))
    sc.cycles.transmission_bounces = int(rc.get("transmission_bounces", 4))
    sc.cycles.transparent_max_bounces = int(rc.get("transparent_max_bounces", 8))

    sc.view_settings.view_transform = rc.get("view_transform", "AgX")
    try:
        sc.view_settings.look = rc.get("look", "AgX - Punchy")
    except Exception:
        pass
    sc.view_settings.exposure = float(rc.get("exposure", 0.15))
    sc.view_settings.gamma = float(rc.get("gamma", 1.0))

    # Seamless bright warm-pearl studio world (separate Camera Ray brightness from Lighting ambient!)
    bc = studio_cfg["backdrop"]
    world = bpy.data.worlds.new("MIF_Studio_World")
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wout.location = (450, 0)
    lp = wnt.nodes.new("ShaderNodeLightPath")
    lp.location = (-200, 220)
    bg_lit = wnt.nodes.new("ShaderNodeBackground")
    bg_lit.location = (-200, 20)
    bg_lit.inputs["Color"].default_value = (*bc["world_color"], 1.0)
    bg_lit.inputs["Strength"].default_value = float(bc.get("world_strength", 0.42))
    bg_cam = wnt.nodes.new("ShaderNodeBackground")
    bg_cam.location = (-200, -140)
    cam_col = bc.get("camera_color", bc["world_color"])
    bg_cam.inputs["Color"].default_value = (*cam_col, 1.0)
    bg_cam.inputs["Strength"].default_value = float(bc.get("camera_strength", 1.0))
    wmix = wnt.nodes.new("ShaderNodeMixShader")
    wmix.location = (180, 20)
    wnt.links.new(lp.outputs["Is Camera Ray"], wmix.inputs["Fac"])
    wnt.links.new(bg_lit.outputs["Background"], wmix.inputs[1])
    wnt.links.new(bg_cam.outputs["Background"], wmix.inputs[2])
    wnt.links.new(wmix.outputs["Shader"], wout.inputs["Surface"])
    sc.world = world

    # Seamless 360-degree studio shadow-catcher floor (zero horizon line from ANY camera angle!)
    bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "MIF_Studio_Floor"
    floor.is_shadow_catcher = True
    fmat = bpy.data.materials.new("MIF_Studio_Floor_Mat")
    fmat.use_nodes = True
    fbsdf = fmat.node_tree.nodes["Principled BSDF"]
    fbsdf.inputs["Base Color"].default_value = (*bc["floor_color"], 1.0)
    fbsdf.inputs["Roughness"].default_value = float(bc.get("floor_roughness", 0.92))
    if "Specular IOR Level" in fbsdf.inputs:
        fbsdf.inputs["Specular IOR Level"].default_value = 0.04
    floor.data.materials.append(fmat)

    # Studio softbox lighting
    for lcfg in studio_cfg["lights"]:
        ldata = bpy.data.lights.new(lcfg["name"], type=lcfg.get("type", "AREA"))
        ldata.energy = float(lcfg["energy"])
        ldata.color = tuple(lcfg["color"])
        if ldata.type == "AREA":
            ldata.shape = lcfg.get("shape", "RECTANGLE")
            ldata.size = float(lcfg.get("size", 1.8))
            ldata.size_y = float(lcfg.get("size_y", 2.0))
        lobj = bpy.data.objects.new(lcfg["name"], ldata)
        sc.collection.objects.link(lobj)
        lobj.location = Vector(lcfg["location"])
        direction = Vector(lcfg["target"]) - lobj.location
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    # Cameras
    for cname, ccfg in studio_cfg["cameras"].items():
        cdata = bpy.data.cameras.new(f"Cam_{cname}")
        cdata.lens = float(ccfg["lens"])
        cobj = bpy.data.objects.new(f"Cam_{cname}", cdata)
        sc.collection.objects.link(cobj)
        cobj.location = Vector(ccfg["location"])
        direction = Vector(ccfg["target"]) - cobj.location
        cobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        if cname == "front":
            sc.camera = cobj


def build_character(profile_path: Path, studio_path: Path, out_blend: Path, render_dir: Path | None) -> None:
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    studio = json.loads(studio_path.read_text(encoding="utf-8"))
    is_female = profile["sex"] == "female"

    clear_scene()
    sc = bpy.context.scene
    sc.name = profile["display_name"]
    setup_studio(sc, studio)

    AssetService, HumanService, LocationService, ObjectService = enable_mpfb2()
    print("MPFB user_data:", LocationService.get_user_data(), flush=True)

    mp = profile["mpfb"]
    human_info = HumanService._create_default_human_info_dict()
    human_info["name"] = profile["display_name"]
    human_info["phenotype"] = mp["phenotype"]
    human_info["targets"] = mp.get("targets", [])
    human_info["rig"] = mp.get("rig", "default")
    human_info["skin_mhmat"] = mp["skin_mhmat"]
    human_info["skin_material_type"] = mp.get("skin_material_type", "ENHANCED_SSS")
    human_info["eyes"] = mp["eyes"]
    human_info["eyes_material_type"] = mp.get("eyes_material_type", "PROCEDURAL_EYES")
    human_info["eyes_material_settings"] = mp.get("eyes_material_settings", {})
    human_info["eyebrows"] = mp["eyebrows"]
    human_info["eyelashes"] = mp["eyelashes"]
    human_info["hair"] = mp["hair"]
    human_info["clothes"] = [mp["shoes"]] if mp.get("shoes") else []

    dset = HumanService.get_default_deserialization_settings()
    dset["subdiv_levels"] = int(mp.get("subdiv_levels", 2))
    dset["override_eyes_model"] = "PROCEDURAL_EYES"
    dset["feet_on_ground"] = True
    dset["load_clothes"] = True

    print(f"Building MPFB2 character '{profile['display_name']}'...", flush=True)
    basemesh = HumanService.deserialize_from_dict(human_info, dset)
    arm = ObjectService.find_object_of_type_amongst_nearest_relatives(basemesh, "Skeleton")
    if arm is None:
        raise RuntimeError("MPFB2 did not create a Skeleton armature")
    arm.name = f"{profile['display_name']}_Rig"
    print(f"Rig created: {arm.name} ({len(arm.data.bones)} bones)", flush=True)

    # Ensure shoes/body/accessories sit cleanly on z=0
    shoes_obj = None
    for obj in bpy.data.objects:
        if obj.type == "MESH" and "shoe" in obj.name.lower():
            shoes_obj = obj
            break

    # Upgrade shoes & restore lower-calf/ankle body verts BEFORE extracting garments so leggings/joggers hit exact ankle Z!
    styling = profile["styling"]
    pal = studio["palette"]
    trim_z = float(styling.get("shoes_trim_sock_z", 0.105))
    upgrade_shoes_lowcut_ivory(
        shoes_obj,
        trim_z=trim_z,
        ivory_rgb=pal[styling.get("shoes_color_key", "sneaker_ivory")],
        sole_rgb=pal[styling.get("shoes_sole_key", "sneaker_sole")],
    )
    fix_shoes_ankle_delete_mask(basemesh, trim_z=trim_z)

    # Extract subdivided rest-pose body mesh for clean separate 3D garment creation
    sub_body_mesh, body_bvh = ensure_evaluated_body_mesh(basemesh, subdiv_level=1)

    tank_obj, tank_sdf = build_tank_top(basemesh, arm, sub_body_mesh, body_bvh, styling["tank_top"], studio, is_female)
    bottoms_obj, bottoms_sdf = build_bottoms(basemesh, arm, sub_body_mesh, body_bvh, styling["bottoms"], studio, is_female)
    bpy.data.meshes.remove(sub_body_mesh)

    # Mask deeply covered body skin under clothes so zero poke-through can happen
    add_body_clothing_mask(basemesh, arm, tank_sdf, bottoms_sdf)

    # Upgrade hair, eyebrows & eyelashes materials (pure clean CC0 MakeHuman hair!)
    upgrade_hair_and_brows_materials(arm, styling)

    # Compute anatomical muscle highlight masks + optional male beard stubble mask
    beard_en = bool(styling.get("beard_stubble", {}).get("enabled", False))
    muscle_names = compute_muscle_and_beard_attributes(basemesh, arm, beard_enabled=beard_en)
    wire_skin_muscle_glow_and_stubble(basemesh, muscle_names, styling, studio)

    # Configure smooth LBS + bound CorrectiveSmooth skinning (zero 180-deg overhead arm bulge!)
    configure_smooth_skinning(arm, basemesh)

    # Adjust Face camera Z dynamically to match this character's exact head height!
    head_z = get_bone_head_world(arm, "head").z + 0.055
    face_cam = bpy.data.objects.get("Cam_face")
    if face_cam is not None:
        face_cam.location = Vector((0.06, -1.02, head_z + 0.02))
        d = Vector((0.0, -0.02, head_z)) - face_cam.location
        face_cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

    # Keep rig hidden from render cleanly, tidy viewport
    arm.hide_viewport = False
    arm.data.display_type = "STICK"

    # Pack ALL textures into .blend so the file opens self-contained on user's desktop Blender!
    out_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    print(f"Saved self-contained character blend: {out_blend}", flush=True)

    # Optional neutral studio turnaround renders
    if render_dir is not None:
        render_dir.mkdir(parents=True, exist_ok=True)
        sc.render.image_settings.file_format = "PNG"
        sc.render.image_settings.color_mode = "RGB"
        for cname in ("front", "threequarter", "back", "face"):
            cobj = bpy.data.objects.get(f"Cam_{cname}")
            ccfg = studio["cameras"].get(cname)
            if cobj is None or ccfg is None:
                continue
            sc.camera = cobj
            sc.render.resolution_x = int(ccfg["res_x"])
            sc.render.resolution_y = int(ccfg["res_y"])
            sc.render.filepath = str(render_dir / f"{profile['id']}_{cname}.png")
            bpy.ops.render.render(write_still=True)
            print(f"Rendered {sc.render.filepath}", flush=True)


def main(argv: list[str]) -> int:
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    parser = argparse.ArgumentParser(description="Build MPFB2 V6 character .blend from JSON profile")
    parser.add_argument("--profile", required=True, type=Path)
    parser.add_argument("--studio", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--render-dir", type=Path, default=None)
    args = parser.parse_args(argv)
    build_character(args.profile.resolve(), args.studio.resolve(), args.out.resolve(), args.render_dir.resolve() if args.render_dir else None)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv))
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)

"""Check both saved Blender files, including cross-character action reuse."""

from pathlib import Path

import bpy

root = Path("/out")
reference = None
for sex in ["female", "male"]:
    path = root / sex / f"V3-{sex}.blend"
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    sc = bpy.context.scene
    rig = bpy.data.objects["V3"]
    assert rig.type == "ARMATURE" and len(rig.data.bones) == 21
    hierarchy = {b.name: b.parent.name if b.parent else None for b in rig.data.bones}
    if reference:
        assert reference == hierarchy
    reference = hierarchy
    assert sc.render.film_transparent
    assert rig.animation_data.action.name == "V3 curl"
    assert all(o.parent == rig for o in sc.objects if "segment" in o)
    for k in (0, 24, 48):
        sc.frame_set(k)
        assert abs(rig["flex"] - k / 48) < 0.001
        assert (
            abs(
                rig.pose.bones["forearm.R"].rotation_quaternion.angle
                - (17 + 117 * k / 48) * 0.017453293
            )
            < 0.001
        )
    other = "male" if sex == "female" else "female"
    with bpy.data.libraries.load(str(root / other / f"V3-{other}.blend")) as (src, dst):
        assert "V3 mobility check" in src.actions
        dst.actions = ["V3 mobility check"]
    rig.animation_data.action = dst.actions[0]
    sc.frame_set(24)
    assert rig.pose.bones["thigh.R"].rotation_quaternion.angle > 0.3
    assert rig.pose.bones["upper_arm.L"].rotation_quaternion.angle > 0.9
    print("TRANSFER OK", other, "to", sex, flush=True)

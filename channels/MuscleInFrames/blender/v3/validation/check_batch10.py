"""Reopen the final V3 scenes in Blender, without executing embedded scripts."""
from pathlib import Path
import bpy

ROOT = Path("/full")
MOVES = sorted(ROOT.glob("*/*/motion.blend"))
if len(MOVES) != 20:
    raise RuntimeError(f"Expected 20 scenes, found {len(MOVES)}")
tracks = {}
for path in MOVES:
    move = path.parent.parent.name
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    rig, = [o for o in scene.objects if o.type == "ARMATURE"]
    assert len(rig.pose.bones) == 21
    assert scene.render.fps == 24 and scene.render.film_transparent
    assert scene.cycles.device == "CPU"
    masks = [m for m in bpy.data.materials if m.name.startswith("Focus ")]
    assert masks and all(m.node_tree.animation_data for m in masks)
    keys = ("foot.R", "foot.L", "grip.R", "grip.L", "head", "shin.R", "shin.L")
    trace = []
    for frame in range(scene.frame_end + 1):
        scene.frame_set(frame)
        points = {k: rig.pose.bones[k].head.copy() for k in keys}
        if trace:
            delta = max((points[k]-trace[-1][k]).length for k in keys)
            assert delta < .18, (path, frame, delta)
            if move in ("reverse_lunge", "march", "bird_dog"):
                side = ".L" if frame <= scene.frame_end//2 else ".R"
                joint = ("shin" if move == "bird_dog" else "foot") + side
                assert (points[joint]-trace[0][joint]).length < .0001, (path, frame, joint)
            elif move not in ("calf_raise",):
                for foot in ("foot.L", "foot.R"):
                    assert (points[foot]-trace[0][foot]).length < .0001
        trace.append(points)
    assert max((trace[0][k]-trace[-1][k]).length for k in keys) < .0001
    if move in tracks:
        assert len(tracks[move]) == len(trace)
        assert max((a[k]-b[k]).length for a,b in zip(trace, tracks[move]) for k in keys) < .0001
    else:
        tracks[move] = trace
    print("CYCLE OK", move, path.parent.name, len(trace), len(masks), flush=True)
assert len(tracks) == 10

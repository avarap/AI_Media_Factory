"""Audit both V3 rigs per action from saved .blend files in a read-only mount."""
import bpy
import sys
import time
from pathlib import Path

sys.path.insert(0,"/src")
from v3.motion.library import GROUP, WEIGHTS, SINGLE

assert len(GROUP) == 44
for move in GROUP:
    traces = []
    for sex in ("female", "male"):
        folder = Path("/full", move, sex)
        deadline = time.monotonic() + 1200
        while not (folder / "24.png").exists():
            if time.monotonic() > deadline:
                raise TimeoutError(move)
            time.sleep(4)
        bpy.ops.wm.open_mainfile(filepath=str(folder / "motion.blend"),load_ui=False,use_scripts=False)
        scene = bpy.context.scene
        rig, = [o for o in scene.objects if o.type == "ARMATURE"]
        assert len(rig.pose.bones) == 21
        assert scene.frame_end == 48 and scene.frame_start == 0
        assert scene.render.fps == 24 and scene.render.film_transparent
        assert scene.cycles.device == "CPU"
        masks = [m for m in bpy.data.materials if m.name.startswith("Focus ")]
        assert masks and all(m.node_tree.animation_data for m in masks)
        grips = {o.get("segment") for o in scene.objects if o.get("segment","").startswith("grip.")}
        assert len(grips) == (1 if move in SINGLE else 2 if move in WEIGHTS else 0)
        trace = []
        for i in range(49):
            scene.frame_set(i)
            trace.append([rig.pose.bones[k].head.copy() for k in (
                "foot.L","foot.R","grip.R","grip.L","head","shin.R","shin.L","spine")])
        def gap(a,b):
            return max((x-y).length for x,y in zip(a,b))
        assert gap(trace[0],trace[-1]) < .0001, (move,sex,"loop")
        peak = max(gap(a,b) for a,b in zip(trace,trace[1:]))
        assert .0001 < peak < .23, (move,sex,peak)
        traces.append(trace)
    assert max(gap(a,b) for a,b in zip(*traces)) < .0001
    print("PAIR OK",move,round(peak,4),flush=True)

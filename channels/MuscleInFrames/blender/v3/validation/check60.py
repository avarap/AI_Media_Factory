"""Audit both V3 rigs per action from saved .blend files in a read-only mount."""
import bpy
import os
import sys
import time
from pathlib import Path

sys.path.insert(0,"/src")
from v3.motion.library import ALTERNATE_LIB, GROUP, WEIGHTS, SINGLE

assert len(GROUP) == 44
for move in os.getenv("ONLY", "").split() or GROUP:
    assert move in GROUP
    end = 96 if move in ALTERNATE_LIB else 48
    traces = []
    for sex in ("female", "male"):
        folder = Path("/full", move, sex)
        deadline = time.monotonic() + 1200
        while not (folder / ("72.png" if end == 96 else "24.png")).exists():
            if time.monotonic() > deadline:
                raise TimeoutError(move)
            time.sleep(4)
        bpy.ops.wm.open_mainfile(filepath=str(folder / "motion.blend"),load_ui=False,use_scripts=False)
        scene = bpy.context.scene
        rig, = [o for o in scene.objects if o.type == "ARMATURE"]
        assert len(rig.pose.bones) == 21
        assert scene.frame_end == end and scene.frame_start == 0
        assert scene.render.fps == 24 and scene.render.film_transparent
        assert scene.cycles.device == "CPU"
        masks = [m for m in bpy.data.materials if m.name.startswith("Focus ")]
        assert masks and all(m.node_tree.animation_data for m in masks)
        grips = [o for o in scene.objects if o.get("segment","").startswith("grip.")]
        trace = []
        for i in range(end + 1):
            scene.frame_set(i)
            visible = {o["segment"] for o in grips if not o.hide_render}
            assert len(visible) == (1 if move in SINGLE else 2 if move in WEIGHTS else 0)
            if move == "suitcase_march":
                assert visible == ({"grip.L"} if 48 <= i < 96 else {"grip.R"})
            trace.append([rig.pose.bones[k].head.copy() for k in (
                "foot.L","foot.R","grip.R","grip.L","head","shin.R","shin.L","spine")])
        def gap(a,b):
            return max((x-y).length for x,y in zip(a,b))
        assert gap(trace[0],trace[-1]) < .0001, (move,sex,"loop")
        # Side-lying actions cut to the other side between repetitions.
        cuts = {48, 96} if move in {"hip_abduction", "side_plank"} else set()
        peak = max(gap(trace[i-1],trace[i]) for i in range(1,end+1) if i not in cuts)
        if move == "side_plank":
            assert peak < .0001 and gap(trace[0],trace[48]) > .3
        else:
            assert peak < .23 and (peak > .0001 or move in {"knee_plank", "wall_sit"}), (move,sex,peak)
        traces.append(trace)
    assert max(gap(a,b) for a,b in zip(*traces)) < .0001
    print("PAIR OK",move,round(peak,4),flush=True)

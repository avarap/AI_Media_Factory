"""Audit both V3 rigs per action from saved .blend files in a read-only mount."""
import bpy
from math import degrees
import os
import sys
import time
from pathlib import Path

sys.path.insert(0,"/src")
from v3.motion.library import ALTERNATE_LIB, GROUP, WEIGHTS, SINGLE, SPLIT_SIDES

assert len(GROUP) == 54


def check_take(move, side):
    assert move in GROUP
    end = 96 if move in ALTERNATE_LIB or move == "iso_curl" else 48
    traces = []
    for sex in ("female", "male"):
        folder = Path("/full", move, "left" if side=="L" else "", sex)
        deadline = time.monotonic() + 1200
        while not (folder / ("72.png" if move in ALTERNATE_LIB else "24.png")).exists():
            if time.monotonic() > deadline:
                raise TimeoutError(move)
            time.sleep(4)
        bpy.ops.wm.open_mainfile(filepath=str(folder / "motion.blend"),load_ui=False,use_scripts=False)
        scene = bpy.context.scene
        if move in SPLIT_SIDES:
            assert scene["take_side"] == side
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
                assert visible == {"grip."+side}
            if move == "external_rotation":
                bones = rig.pose.bones
                bend = degrees(bones["thigh.R"].vector.angle(bones["shin.R"].vector))
                assert 65 < bend < 105, (move, sex, i, bend)
                assert bones["shin.R"].head.z < bones["shin.L"].head.z
                assert degrees(bones["thigh.L"].vector.angle(bones["shin.L"].vector)) < 20
            trace.append([rig.pose.bones[k].head.copy() for k in (
                "foot.L","foot.R","grip.R","grip.L","head","shin.R","shin.L","spine")])
        def gap(a,b):
            return max((x-y).length for x,y in zip(a,b))
        assert gap(trace[0],trace[-1]) < .0001, (move,sex,"loop")
        peak = max(gap(trace[i-1],trace[i]) for i in range(1,end+1))
        if move in {"wall_sit", "knee_plank"}:
            assert max(gap(trace[0],f) for f in trace) < .0001, (move,sex,peak)
        else:
            assert .0001 < peak < .23, (move,sex,peak)
        if move == "external_rotation":
            assert max((f[k]-trace[0][k]).length for f in trace for k in (0, 1, 5, 6)) < .002
        if move == "iso_curl":
            assert scene["isometric_hold"]
            assert max(gap(trace[24], f) for f in trace[24:73]) < .0001
            assert all(trace[24][k].z - trace[0][k].z > .25 for k in (2, 3))
        if move == "supported_row":
            assert trace[24][2].z - trace[0][2].z > .25
            assert max((f[3]-trace[0][3]).length for f in trace) < .002
        if move == "pelvic_tilt":
            assert .035 < trace[24][7].z - trace[0][7].z < .10
            assert max((f[0]-trace[0][0]).length for f in trace) < .002
        ankle = 0 if side == "L" else 1
        if move == "side_plank":
            assert .05 < trace[0][7].z - trace[24][7].z < .16
            assert max((f[ankle]-trace[0][ankle]).length for f in trace) < .002
        if move == "hip_abduction":
            assert trace[24][ankle].z - trace[0][ankle].z > .3
        if move == "single_calf":
            assert max((f[k]-trace[0][k]).length for f in trace for k in (2,3)) < .002
        if move in {"forward_step","bridge_march","cross_hammer","heel_touch"}:
            assert gap(trace[0],trace[48]) < .0001
            assert gap(trace[24],trace[72]) > .12
        if move in {"forward_step","bridge_march"}:
            for start, fixed in ((0,0),(48,1)):
                assert max((f[fixed]-trace[0][fixed]).length for f in trace[start:start+49]) < .002
        if move == "goblet_squat":
            assert trace[0][7].z - trace[24][7].z > .15
            assert max(abs((f[2]-f[3]).length - .136) for f in trace) < .003
        if move in {"goblet_squat","shrug","floor_crunch","seated_lateral","lateral_front","heel_touch"}:
            assert max((f[k]-trace[0][k]).length for f in trace for k in (0,1)) < .002
        traces.append(trace)
    assert max(gap(a,b) for a,b in zip(*traces)) < .0001
    print("PAIR OK",move,side,round(peak,4),flush=True)


for move in os.getenv("ONLY", "").split() or GROUP:
    check_take(move,"R")
    if move in SPLIT_SIDES:
        check_take(move,"L")

import bpy
from pathlib import Path
from math import radians
from mathutils import Vector

# Orthographic camera B, using the exact keyframes of camera A.
views = [
    ("catalog/full", "sit_stand", 12, 1.15),
    ("catalog/full", "incline_pushup", 154, 1.18),
    ("fixes/full", "standing_cross", -72, 1.16),
    ("batch10/full", "calf_raise", -82, 1.16),
    ("catalog/fix2/full", "step_touch", 21, 1.15),
    ("catalog/full", "breathing", 5, 1.16),
]
for sub, move, az, scale in views:
    for sex in ("female","male"):
        root=Path("/motion",sub,move,sex)
        out=Path("/work/b",move,sex)
        out.mkdir(exist_ok=True,parents=True)
        bpy.ops.wm.open_mainfile(filepath=str(root/"motion.blend"),load_ui=False,use_scripts=False)
        scene=bpy.context.scene
        camera=scene.camera
        assert camera.data.type=='ORTHO'
        from math import cos,sin
        direction=Vector((cos(radians(az)),sin(radians(az)),.19))
        focus=Vector((.58,0,.76)) if move=="incline_pushup" else Vector((-.20,0,.85)) if move=="sit_stand" else Vector((0,0,1.04))
        camera.location=focus+direction*6
        camera.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
        camera.data.ortho_scale*=scale
        scene.render.resolution_x=scene.render.resolution_y=576
        scene.render.resolution_percentage=100
        scene.render.film_transparent=True
        scene.render.image_settings.file_format='PNG'
        scene.render.image_settings.color_mode='RGBA'
        scene.cycles.device='CPU'
        scene.cycles.samples=10
        scene.render.use_persistent_data=True
        for f in sorted(root.glob("*.png")):
            if (out/f.name).exists():continue
            scene.frame_set(int(f.stem))
            scene.render.filepath=str(out/f.name)
            bpy.ops.render.render(write_still=True)
        print("DONE",move,sex,flush=True)

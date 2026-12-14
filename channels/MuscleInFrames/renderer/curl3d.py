"""Compatibility entry point for the V2 OpenGL experiment."""
from pathlib import Path
import runpy

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).parents[1] / "blender/experiments/v2/curl3d.py"), run_name="__main__")

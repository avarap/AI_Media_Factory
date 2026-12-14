"""Compatibility entry point for the pre-layered V3 workflow."""
import runpy
from pathlib import Path

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).parent / "legacy" / Path(__file__).name), run_name="__main__")

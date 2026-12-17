"""Validate and encode the two contiguous camera takes locally."""
import json
from pathlib import Path
import subprocess
import imageio_ffmpeg

root = Path("out/curl-meshy02")
pose = json.loads(Path(__file__).with_name("pose.json").read_text())
count = 2 * pose["cycle"]
frames = root / "frames"
checks = json.loads((root / "checks.json").read_text())
if [m["frame"] for m in checks] != list(range(1, count+1)):
    raise ValueError("Incomplete pose report")
for m in checks:
    if m["intersections"] or m["radius"] < 15.5 or m["space"] <= 0:
        raise ValueError(m)
    file = frames / f"curl-{m['frame']:04d}.png"
    if not file.is_file():
        raise FileNotFoundError(file)
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
output = root / "Curl-Meshy-V5-02.mp4"
subprocess.run([
    ffmpeg, "-v", "error", "-n", "-framerate", str(pose["fps"]),
    "-start_number", "1", "-i", str(frames / "curl-%04d.png"),
    "-frames:v", str(count), "-an", "-c:v", "libx264", "-crf", "16",
    "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)
], check=True)
reader = imageio_ffmpeg.read_frames(str(output))
metadata = next(reader)
assert metadata["size"] == (1080, 1920) and metadata["fps"] == pose["fps"]
assert sum(1 for frame in reader) == count
print(output, count, metadata["duration"])

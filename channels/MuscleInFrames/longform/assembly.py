import subprocess as sp
import textwrap
from pathlib import Path

from .visual import spec

names = {
    "squat": "Sentadilla",
    "row": "Remo",
    "wall": "Flexión de pared",
    "press": "Press · peso opcional",
    "bridge": "Puente de glúteos",
    "freepress": "Press sin peso",
    "freelateral": "Elevación sin peso",
    "lateral": "Elevación · peso opcional",
    "cool": "Vuelta a la calma",
}


def run(*args):
    sp.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", *args], check=True
    )


def assemble(plan, captions):
    total = sum(b["seconds"] for b in plan)
    ass = r"""[Script Info]
 ScriptType: v4.00+
 PlayResX: 1280
 PlayResY: 720
 WrapStyle: 2
 [V4+ Styles]
 Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
 Style: A,Liberation Sans,30,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
 [Events]
 Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
 """

    ass = "\n".join(line.strip() for line in ass.splitlines()) + "\n"

    def tm(t):
        m, s = divmod(round(100 * t), 6000)
        return f"0:{m:02}:{s // 100:02}.{s % 100:02}"

    def mm(t):
        return f"{t // 60:02}:{t % 60:02}"

    def line(a, b, x, y, s, size=30, c="FFFFFF"):
        nonlocal ass
        ass += f"Dialogue: 0,{tm(a)},{tm(b)},A,,0,0,0,,{{\\pos({x},{y})\\fs{size}\\c&H{c}&}}{s}\n"

    t = 0
    files = ""
    for i, block in enumerate(plan):
        m, secs, title = block["scene"], block["seconds"], block["title"]
        n = 4 if m in spec else 2
        files += f"file '{m}.mp4'\n" * (secs // n)
        if secs % n:
            files += f"file '{m}.mp4'\noutpoint 2\n"
        line(t, t + secs, 600, 44, title, 28)
        if m in ("rest", "ready"):
            nxt = plan[i + 1]["scene"]
            msg = names[nxt]
            line(t, t + secs, 353, 495, "Después   /   " + msg, 32, "5D6609")
        for s in range(t, t + secs):
            line(
                s,
                s + 1,
                993,
                43,
                mm(30 - s if t < 30 else t + secs - s),
                54,
                "79FAC8" if (30 - s if t < 30 else t + secs - s) > 3 else "88B2FF",
            )
            line(s, s + 1, 1175, 44, mm(total - s) + " total", 23)
            ass += f"Dialogue: 0,{tm(s)},{tm(s + 1)},A,,0,0,0,,{{\\an7\\pos(0,83)\\p1\\c&H79FAC8&}}m 0 0 l {int((s + 1) * 1280 / total)} 0 {int((s + 1) * 1280 / total)} 5 0 5\n"
        t += secs

    for a, b, caption in captions:
        line(a, b, 640, 666, r"\N".join(textwrap.wrap(caption, 64)), 32)
    Path("titles.ass").write_text(ass, encoding="utf8")
    Path("clips.txt").write_text(files)

    run(
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        "clips.txt",
        "-vf",
        "ass=titles.ass",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-an",
        "master.mp4",
    )


def mix(library, duration=900, music=True):
    level = 0.26 if music else 0
    run(
        "-i",
        "master.mp4",
        "-i",
        "voice.wav",
        "-stream_loop",
        "-1",
        "-i",
        str(library / "Cipher.mp3"),
        "-i",
        "chimes.wav",
        "-filter_complex",
        "[1:a]acompressor=threshold=0.1:ratio=3:attack=6:release=100:makeup=3.0,aresample=48000[v];"
        f"[2:a]aresample=48000,volume={level},afade=in:d=2,afade=out:st={duration - 7}:d=7[m];"
        "[v][m][3:a]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.75:latency=1:level=0[a]",
        "-map",
        "0:v",
        "-map",
        "[a]",
        "-ac",
        "2",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-movflags",
        "+faststart",
        "workout.mp4",
    )

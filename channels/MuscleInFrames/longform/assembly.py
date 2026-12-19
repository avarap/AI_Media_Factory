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


def assemble(plan, captions, hud="classic"):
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
        n = 4 if m in spec or "•" in title else 2
        files += f"file '{m}.mp4'\n" * (secs // n)
        if secs % n:
            files += f"file '{m}.mp4'\noutpoint 2\n"
        if hud == "classic":
            line(t, t + secs, 600, 44, title, 28)
        if hud == "classic" and m in ("rest", "ready"):
            nxt = plan[i + 1]["scene"]
            msg = names.get(nxt, plan[i+1]["title"].split("•")[-1].strip())
            line(t, t + secs, 353, 495, "Después   /   " + msg, 32, "5D6609")
        for s in range(t, t + secs):
            line(
                s,
                s + 1,
                993,
                43,
                mm(t + secs - s),
                54,
                "79FAC8" if (t + secs - s) > 3 else "88B2FF",
            )
            line(s, s + 1, 1175, 44, mm(total - s) + (" total" if hud == "classic" else ""), 23)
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


def build_hybrid_audio_filter(
    cues: list[dict],
    cue_input_start: int,
    music_input_idx: int,
    chimes_input_idx: int | None = None,
    duration: float = 901.0,
    music_level: float = 0.26,
) -> str:
    """Build FFmpeg filter_complex for normalized hybrid voice clips, adelay, amix, and ducking."""
    if not cues:
        raise ValueError("Cannot build hybrid audio filter without cues")

    parts: list[str] = []
    voice_labels: list[str] = []
    for offset, cue in enumerate(cues):
        inp = cue_input_start + offset
        delay_ms = max(0, round(float(cue["start_sec"]) * 1000))
        label = f"[vc{offset}]"
        parts.append(
            f"[{inp}:a]aresample=48000,aformat=channel_layouts=stereo,"
            f"loudnorm=I=-16:TP=-1.5:LRA=11,adelay={delay_ms}|{delay_ms}{label}"
        )
        voice_labels.append(label)

    parts.append(
        f"{''.join(voice_labels)}amix=inputs={len(cues)}:duration=longest:normalize=0,"
        f"apad=whole_dur={duration:.3f}[voice]"
    )
    parts.append("[voice]asplit=2[v_out][v_sc]")

    fade_out_st = max(0.0, float(duration) - 7.0)
    parts.append(
        f"[{music_input_idx}:a]aresample=48000,aformat=channel_layouts=stereo,"
        f"volume={music_level},afade=in:d=2,afade=out:st={fade_out_st:.3f}:d=7[music_base]"
    )
    parts.append(
        "[music_base][v_sc]sidechaincompress=threshold=0.02:ratio=3:attack=20:release=350[music_ducked]"
    )

    mix_inputs = "[v_out][music_ducked]"
    mix_count = 2
    if chimes_input_idx is not None:
        parts.append(f"[{chimes_input_idx}:a]aresample=48000,aformat=channel_layouts=stereo[chimes]")
        mix_inputs += "[chimes]"
        mix_count = 3

    parts.append(
        f"{mix_inputs}amix=inputs={mix_count}:duration=first:normalize=0,"
        "alimiter=limit=0.85:latency=1:level=0[a]"
    )
    return ";".join(parts)


def mix_hybrid(
    voice_cues,
    music_path: Path,
    output_path: Path,
    master_video: Path | None = None,
    chimes_path: Path | None = None,
    duration: float = 901.0,
    music: bool = True,
):
    """Mix resolved VoiceStudio/TTS WAV cues with background music (and optional video/chimes)."""
    import json

    payload = (
        json.loads(Path(voice_cues).read_text(encoding="utf8"))
        if isinstance(voice_cues, (str, Path))
        else voice_cues
    )
    cues = payload["cues"] if "cues" in payload else payload
    args: list[str] = []
    if master_video is not None:
        args.extend(["-i", str(master_video)])
    cue_input_start = 1 if master_video is not None else 0

    for cue in cues:
        clip_path = Path(cue["resolved_audio_path"])
        if not clip_path.is_file():
            raise FileNotFoundError(f"Missing resolved audio clip: {clip_path}")
        args.extend(["-i", str(clip_path)])

    music_input_idx = cue_input_start + len(cues)
    args.extend(["-stream_loop", "-1", "-i", str(music_path)])

    chimes_input_idx = None
    if chimes_path is not None:
        chimes_input_idx = music_input_idx + 1
        args.extend(["-i", str(chimes_path)])

    filter_complex = build_hybrid_audio_filter(
        cues=cues,
        cue_input_start=cue_input_start,
        music_input_idx=music_input_idx,
        chimes_input_idx=chimes_input_idx,
        duration=float(payload.get("duration_sec", duration) if isinstance(payload, dict) else duration),
        music_level=0.26 if music else 0.0,
    )
    args.extend(["-filter_complex", filter_complex])
    if master_video is not None:
        args.extend(["-map", "0:v", "-map", "[a]", "-c:v", "copy"])
    else:
        args.extend(["-map", "[a]"])
    args.extend(
        ["-ac", "2", "-ar", "48000", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(output_path)]
    )
    run(*args)

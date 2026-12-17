"""Config-driven 9:16 Short composer (1080x1920 @ 24fps) with Kokoro TTS, captions, music, and QA manifest.

Reads all editorial copy, timings, palette, and audio settings from an external JSON recipe.
Always outputs DRAFT state (publishable=False) with full SHA-256 provenance and QA blockers.
"""
import argparse
import hashlib
import json
import shutil
import subprocess as sp
import textwrap
import time
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def srt_stamp(seconds: float) -> str:
    ms_total = max(0, round(seconds * 1000))
    mins, rem = divmod(ms_total, 60000)
    secs, ms = divmod(rem, 1000)
    return f"00:{mins:02d}:{secs:02d},{ms:03d}"


def smoothstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def load_font(size: int) -> ImageFont.FreeTypeFont:
    candidates = [
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for path in candidates:
        if Path(path).is_file():
            return ImageFont.truetype(path, size)
    raise FileNotFoundError("No bold TrueType font found")


def hex_rgba(hex_color: str, alpha: int = 255) -> tuple[int, int, int, int]:
    s = hex_color.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), alpha)


def synth_narration(cfg: dict, library_dir: Path, out_dir: Path) -> tuple[list[tuple[float, float, str]], str]:
    """Synthesize Spanish narration offline with Kokoro ONNX and write narration.wav + captions.es.srt."""
    import onnxruntime as ort
    from kokoro_onnx import Kokoro

    vcfg = cfg["voice"]
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 4
    session = ort.InferenceSession(
        str(library_dir / vcfg["model_file"]),
        sess_options=opts,
        providers=["CPUExecutionProvider"],
    )
    engine = Kokoro.from_session(session, str(library_dir / vcfg["voices_file"]))

    voice_name = vcfg["voice"]
    available = set(engine.get_voices()) if hasattr(engine, "get_voices") else set()
    if available and voice_name not in available:
        voice_name = vcfg.get("fallback_voice", "ef_dora")

    rate = 24000
    duration = int(cfg["duration"])
    track = np.zeros(duration * rate, dtype=np.float32)
    captions: list[tuple[float, float, str]] = []
    srt_lines: list[str] = []

    cues = cfg["speech"]
    for i, cue in enumerate(cues):
        start = float(cue["start"])
        text = cue["text"].strip()
        if not text:
            raise ValueError(f"Empty speech cue at index {i}")
        next_start = float(cues[i + 1]["start"]) if i + 1 < len(cues) else float(duration) - 0.15
        speed = float(vcfg.get("speed", 1.04))
        samples, sr = engine.create(text, voice=voice_name, lang=vcfg.get("lang", "es"), speed=speed)
        if sr != rate or not np.isfinite(samples).all() or float(np.max(np.abs(samples))) < 0.005:
            raise ValueError(f"Invalid TTS output for cue {i}")

        # Trim trailing silence cleanly so rapid cues fit comfortably
        nz = np.flatnonzero(np.abs(samples) > 0.008)
        if len(nz):
            samples = samples[max(0, nz[0] - 400) : min(len(samples), nz[-1] + 1200)]

        # If a cue slightly exceeds the gap to the next cue, re-synthesize slightly faster
        max_len = max(0.2, next_start - start - 0.08)
        if len(samples) / rate > max_len:
            ratio = (len(samples) / rate) / max_len
            boosted = min(1.30, speed * ratio * 1.03)
            samples, sr = engine.create(text, voice=voice_name, lang=vcfg.get("lang", "es"), speed=boosted)
            nz = np.flatnonzero(np.abs(samples) > 0.008)
            if len(nz):
                samples = samples[max(0, nz[0] - 400) : min(len(samples), nz[-1] + 900)]

        end = start + len(samples) / rate
        if end > next_start + 0.02 or end > duration:
            raise ValueError(f"Cue {i} overflows window: end={end:.2f}s > limit={next_start:.2f}s")

        offset = round(start * rate)
        end_idx = min(len(track), offset + len(samples))
        track[offset:end_idx] = samples[: end_idx - offset]
        captions.append((start, end, text))
        srt_lines.append(f"{i + 1}\n{srt_stamp(start)} --> {srt_stamp(end)}\n{text}\n\n")

    wav_path = out_dir / "narration.wav"
    with wave.open(str(wav_path), "wb") as wf:
        wf.setparams((1, 2, rate, 0, "NONE", ""))
        wf.writeframes((np.clip(track, -1.0, 1.0) * 31500).astype("<i2").tobytes())

    srt_path = out_dir / "captions.es.srt"
    srt_path.write_text("".join(srt_lines), encoding="utf-8")
    return captions, voice_name


def extract_source_frames(video_path: Path, frames_dir: Path, width: int, height: int, fps: int) -> list[Path]:
    """Decode base Blender video into PNG frames for crisp overlay compositing."""
    frames_dir.mkdir(parents=True, exist_ok=True)
    for old in frames_dir.glob("src_*.png"):
        old.unlink()
    sp.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-i", str(video_path),
            "-vf", f"fps={fps},scale={width}:{height}:flags=lanczos",
            str(frames_dir / "src_%04d.png"),
        ],
        check=True,
    )
    frames = sorted(frames_dir.glob("src_*.png"))
    if not frames:
        raise RuntimeError(f"No frames extracted from {video_path}")
    return frames


def draw_centered_pill_text(
    overlay: Image.Image,
    center_x: int,
    center_y: int,
    lines: list[str],
    font: ImageFont.FreeTypeFont,
    text_color: tuple[int, int, int, int],
    bg_color: tuple[int, int, int, int],
    pad_x: int = 34,
    pad_y: int = 18,
    radius: int = 24,
    line_gap: int = 10,
    border_color: tuple[int, int, int, int] | None = None,
) -> None:
    draw = ImageDraw.Draw(overlay)
    boxes = [draw.textbbox((0, 0), ln, font=font) for ln in lines]
    widths = [b[2] - b[0] for b in boxes]
    heights = [b[3] - b[1] for b in boxes]
    total_w = max(widths)
    total_h = sum(heights) + line_gap * (len(lines) - 1)
    x0 = center_x - total_w // 2 - pad_x
    y0 = center_y - total_h // 2 - pad_y
    x1 = center_x + total_w // 2 + pad_x
    y1 = center_y + total_h // 2 + pad_y
    draw.rounded_rectangle((x0, y0, x1, y1), radius=radius, fill=bg_color, outline=border_color, width=3 if border_color else 0)
    cur_y = center_y - total_h // 2
    for ln, h, b in zip(lines, heights, boxes):
        w = b[2] - b[0]
        draw.text((center_x - w // 2 - b[0], cur_y - b[1]), ln, font=font, fill=text_color)
        cur_y += h + line_gap


def reframe_on_studio_canvas(im: Image.Image, width: int, height: int, scale: float, y_offset: int) -> Image.Image:
    """Scale source frame slightly and place downward on a seamless edge-extended studio canvas."""
    if abs(scale - 1.0) < 1e-4 and y_offset == 0:
        return im
    new_w = round(width * scale)
    new_h = round(height * scale)
    resized = im.resize((new_w, new_h), Image.Resampling.LANCZOS)
    x_off = (width - new_w) // 2

    # Trim 4px border from Lanczos/H.264 edge ringing before sampling studio wall colors
    arr = np.asarray(resized)
    canvas = np.empty((height, width, 3), dtype=np.uint8)

    y_dst0 = max(0, y_offset)
    y_dst1 = min(height, y_offset + new_h)
    y_src0 = max(0, -y_offset)
    y_src1 = y_src0 + (y_dst1 - y_dst0)

    x_dst0 = max(0, x_off)
    x_dst1 = min(width, x_off + new_w)
    x_src0 = max(0, -x_off)
    x_src1 = x_src0 + (x_dst1 - x_dst0)

    canvas[y_dst0:y_dst1, x_dst0:x_dst1] = arr[y_src0:y_src1, x_src0:x_src1]
    if x_dst0 > 0:
        left_col = np.median(arr[y_src0:y_src1, x_src0 + 4 : x_src0 + 12], axis=1, keepdims=True).astype(np.uint8)
        canvas[y_dst0:y_dst1, : x_dst0 + 4] = left_col
    if x_dst1 < width:
        right_col = np.median(arr[y_src0:y_src1, x_src1 - 12 : x_src1 - 4], axis=1, keepdims=True).astype(np.uint8)
        canvas[y_dst0:y_dst1, x_dst1 - 4 :] = right_col
    if y_dst0 > 0:
        # Uniform median of the clean upper studio backdrop band (avoids vertical corner bands)
        top_band = canvas[y_dst0 + 6 : y_dst0 + 20, x_dst0 + 20 : x_dst1 - 20]
        top_color = np.median(top_band.reshape(-1, 3), axis=0).astype(np.float32)
        canvas[:y_dst0, :] = top_color.astype(np.uint8)
        # Smooth 16px vertical feather at the top boundary so the studio wall transition is invisible
        blend_h = min(16, y_dst1 - y_dst0)
        if blend_h > 0:
            w = np.linspace(0.0, 1.0, blend_h, dtype=np.float32)[:, None, None]
            orig = canvas[y_dst0 : y_dst0 + blend_h, :].astype(np.float32)
            canvas[y_dst0 : y_dst0 + blend_h, :] = np.clip((1.0 - w) * top_color + w * orig, 0, 255).astype(np.uint8)
    if y_dst1 < height:
        canvas[y_dst1:, :] = canvas[y_dst1 - 1 : y_dst1, :]
    return Image.fromarray(canvas)


def compose_video(
    cfg: dict,
    src_frames: list[Path],
    captions: list[tuple[float, float, str]],
    out_dir: Path,
) -> Path:
    """Compose 1080x1920 @ 24fps Short with hook zoom, mobile-safe headlines, captions, and phase HUD."""
    width, height = int(cfg["resolution"][0]), int(cfg["resolution"][1])
    fps = int(cfg["fps"])
    duration = int(cfg["duration"])
    total_frames = fps * duration
    pal = cfg["palette"]

    c_ink = hex_rgba(pal["ink"], 232)
    c_panel = hex_rgba(pal["panel"], 224)
    c_ivory = hex_rgba(pal["ivory"], 255)
    c_orange = hex_rgba(pal["orange"], 255)
    c_mint = hex_rgba(pal["mint"], 255)
    c_muted = hex_rgba(pal["muted"], 180)
    accent_map = {"orange": c_orange, "mint": c_mint}

    f_tag = load_font(26)
    f_head = load_font(56)
    f_cap = load_font(44)
    f_phase = load_font(30)

    # Reframing keeps clean headroom above the athlete's head for top headlines without clipping shoes
    frame_cfg = cfg.get("framing", {})
    frame_scale = float(frame_cfg.get("scale", 0.90))
    frame_y_offset = int(frame_cfg.get("y_offset", 192))

    # Preload unique source frames into memory (240 frames @ 1080x1920 RGB ~ 1.4 GB -> load on demand cleanly)
    hook_cfg = cfg["hook"]
    hook_end = float(hook_cfg["end"])
    hook_zoom = float(hook_cfg.get("zoom", 1.18))
    focus_y = float(hook_cfg.get("focus_y", 0.42))
    sections = cfg["sections"]

    picture_mp4 = out_dir / "picture.mp4"
    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{width}x{height}", "-r", str(fps),
        "-i", "-",
        "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
        "-pix_fmt", "yuv420p", str(picture_mp4),
    ]

    with sp.Popen(cmd, stdin=sp.PIPE) as proc:
        assert proc.stdin is not None
        for idx in range(total_frames):
            t = idx / fps
            src_idx = idx % len(src_frames)
            im = Image.open(src_frames[src_idx]).convert("RGB")

            # Smooth attention-grabbing hook zoom during 0..hook_end (eases out cleanly to 1.0)
            if t < hook_end + 0.5:
                if t < hook_end - 0.3:
                    z_factor = hook_zoom
                else:
                    u = smoothstep((t - (hook_end - 0.3)) / 0.8)
                    z_factor = hook_zoom + (1.0 - hook_zoom) * u
                if z_factor > 1.002:
                    cw = round(width / z_factor)
                    ch = round(height / z_factor)
                    cx = width // 2
                    cy = round(height * focus_y)
                    x0 = max(0, min(width - cw, cx - cw // 2))
                    y0 = max(0, min(height - ch, cy - ch // 2))
                    im = im.crop((x0, y0, x0 + cw, y0 + ch)).resize((width, height), Image.Resampling.LANCZOS)

            im = reframe_on_studio_canvas(im, width, height, frame_scale, frame_y_offset)

            overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            draw = ImageDraw.Draw(overlay)

            # Subtle top & bottom gradient scrims for guaranteed mobile legibility
            for dy in range(0, 290, 4):
                alpha = int(70 * (1.0 - dy / 290.0) ** 1.6)
                draw.rectangle((0, dy, width, dy + 4), fill=(15, 35, 43, alpha))
            for dy in range(0, 460, 4):
                alpha = int(115 * (dy / 460.0) ** 1.5)
                y = height - 460 + dy
                draw.rectangle((0, y, width, y + 4), fill=(15, 35, 43, alpha))

            # Active section (headline + tag + phase indicator)
            sec = next((s for s in sections if s["start"] <= t < s["end"]), sections[-1])
            accent = accent_map.get(sec.get("accent", "orange"), c_orange)

            # Top safe zone (no intro logo; centered x=540, y=116..266, well above athlete hair at y~330+)
            draw_centered_pill_text(
                overlay, 540, 138, [sec["tag"]], f_tag,
                text_color=hex_rgba(pal["ink"], 255), bg_color=accent,
                pad_x=24, pad_y=9, radius=18,
            )
            head_lines = textwrap.wrap(sec["headline"], width=26)
            draw_centered_pill_text(
                overlay, 540, 226 if len(head_lines) == 1 else 248, head_lines, f_head,
                text_color=c_ivory, bg_color=c_ink,
                pad_x=34, pad_y=16, radius=22, border_color=accent,
            )

            # Bottom mobile-safe caption zone (centered slightly left x=485 to stay clear of YouTube right buttons,
            # y=1450 cleanly above YouTube Shorts bottom title/description overlay!)
            active_cap = next((txt for a, b, txt in captions if a <= t < b), None)
            if active_cap:
                cap_lines = textwrap.wrap(active_cap, width=28)
                draw_centered_pill_text(
                    overlay, 485, 1455, cap_lines, f_cap,
                    text_color=c_ivory, bg_color=c_panel,
                    pad_x=32, pad_y=18, radius=22,
                )

            # Live phase indicator pill + progress bar at y=1585..1645 (above YouTube UI chrome)
            draw_centered_pill_text(
                overlay, 485, 1590, [sec["phase"]], f_phase,
                text_color=accent, bg_color=c_ink,
                pad_x=24, pad_y=10, radius=18, border_color=accent,
            )
            bar_x0, bar_x1, bar_y = 78, 892, 1648
            draw.rounded_rectangle((bar_x0, bar_y, bar_x1, bar_y + 10), radius=5, fill=c_muted)
            fill_x = bar_x0 + round((bar_x1 - bar_x0) * (t / duration))
            if fill_x > bar_x0 + 4:
                draw.rounded_rectangle((bar_x0, bar_y, fill_x, bar_y + 10), radius=5, fill=accent)

            composed = Image.alpha_composite(im.convert("RGBA"), overlay).convert("RGB")
            proc.stdin.write(composed.tobytes())

        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("FFmpeg picture encode failed")
    return picture_mp4


def mix_and_verify(cfg: dict, picture_mp4: Path, library_dir: Path, out_dir: Path) -> tuple[Path, dict]:
    """Mix narration + optional CC BY background music, normalize loudness, and verify streams."""
    duration = int(cfg["duration"])
    fps = int(cfg["fps"])
    width, height = int(cfg["resolution"][0]), int(cfg["resolution"][1])
    narration_wav = out_dir / "narration.wav"
    short_mp4 = out_dir / "short.mp4"

    mcfg = cfg.get("music", {})
    if mcfg.get("enabled") and (library_dir / mcfg["file"]).is_file():
        music_path = library_dir / mcfg["file"]
        vol = float(mcfg.get("volume", 0.085))
        filter_complex = (
            f"[1:a]aresample=48000,apad=whole_dur={duration}[v];"
            f"[2:a]aresample=48000,atrim=0:{duration},afade=t=in:st=0:d=0.6,"
            f"afade=t=out:st={duration - 1.2}:d=1.2,volume={vol}[m];"
            f"[v][m]amix=inputs=2:duration=first:normalize=0,"
            f"loudnorm=I=-16:TP=-2:LRA=7,atrim=0:{duration}[aout]"
        )
        cmd = [
            "ffmpeg", "-v", "error", "-y",
            "-i", str(picture_mp4),
            "-i", str(narration_wav),
            "-stream_loop", "-1", "-i", str(music_path),
            "-filter_complex", filter_complex,
            "-map", "0:v:0", "-map", "[aout]",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
            "-t", str(duration), "-movflags", "+faststart",
            str(short_mp4),
        ]
    else:
        cmd = [
            "ffmpeg", "-v", "error", "-y",
            "-i", str(picture_mp4),
            "-i", str(narration_wav),
            "-af", f"loudnorm=I=-16:TP=-2:LRA=7,apad=whole_dur={duration},atrim=0:{duration}",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
            "-t", str(duration), "-movflags", "+faststart",
            str(short_mp4),
        ]
    sp.run(cmd, check=True)

    # Full decode integrity check
    sp.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(short_mp4), "-f", "null", "-"], check=True)

    # Filter streams explicitly by codec_type (never assume stream index order)
    info = json.loads(sp.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(short_mp4)]))
    v_stream = next((s for s in info["streams"] if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in info["streams"] if s.get("codec_type") == "audio"), None)
    if not v_stream or not a_stream:
        raise ValueError("Missing video or audio stream in final Short")
    if (
        (v_stream["width"], v_stream["height"], v_stream["codec_name"], v_stream["pix_fmt"], a_stream["codec_name"])
        != (width, height, "h264", "yuv420p", "aac")
        or int(v_stream["nb_frames"]) != fps * duration
        or any(abs(float(s["duration"]) - duration) > 0.08 for s in (v_stream, a_stream))
    ):
        raise ValueError(f"Technical QA failed: video={v_stream} audio={a_stream}")

    return short_mp4, {
        "width": int(v_stream["width"]),
        "height": int(v_stream["height"]),
        "fps": fps,
        "frames": int(v_stream["nb_frames"]),
        "duration": round(float(v_stream["duration"]), 3),
        "audio_codec": a_stream["codec_name"],
        "audio_sample_rate": int(a_stream["sample_rate"]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recipe", type=Path, required=True)
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--library", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--keep-temp", action="store_true")
    args = parser.parse_args()

    started = time.monotonic()
    cfg = json.loads(args.recipe.read_text(encoding="utf-8"))
    out_dir = args.output.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    print("1/4 Synthesizing Spanish narration (Kokoro ONNX)...", flush=True)
    captions, used_voice = synth_narration(cfg, args.library.resolve(), out_dir)

    print("2/4 Extracting base Blender frames...", flush=True)
    src_frames = extract_source_frames(
        args.video.resolve(),
        out_dir / "_src_frames",
        int(cfg["resolution"][0]),
        int(cfg["resolution"][1]),
        int(cfg["fps"]),
    )

    print("3/4 Compositing 1080x1920 Short with hook & mobile-safe captions...", flush=True)
    picture_mp4 = compose_video(cfg, src_frames, captions, out_dir)

    print("4/4 Mixing audio & running technical QA...", flush=True)
    short_mp4, tech = mix_and_verify(cfg, picture_mp4, args.library.resolve(), out_dir)

    if not args.keep_temp:
        shutil.rmtree(out_dir / "_src_frames", ignore_errors=True)
        if picture_mp4.exists():
            picture_mp4.unlink()

    # Write credits & SEO draft files
    mcfg = cfg.get("music", {})
    seo = cfg.get("seo", {})
    credits_txt = (
        f"MuscleInFrames · {cfg['id']} · DRAFT\n"
        f"Voz sintética local Kokoro-82M · {used_voice} · {cfg['voice'].get('lang', 'es')}\n"
        f"Música: {mcfg.get('title', 'Sin música')}\n"
        f"{mcfg.get('url', '')}\n"
        f"{mcfg.get('license', '')}\n"
        f"Base 3D: {cfg['character']} (pendiente verificación comercial de licencia Meshy y revisión técnica).\n"
        f"{seo.get('safety_note', '')}\n"
    )
    (out_dir / "credits.txt").write_text(credits_txt, encoding="utf-8")

    seo_md = (
        f"# {seo.get('title', cfg['id'])}\n\n"
        f"**Estado:** DRAFT (no publicar sin aprobación humana ni verificación de licencia Meshy)\n\n"
        f"## Descripción sugerida\n"
        f"{seo.get('description', cfg['hypothesis'])}\n\n"
        f"{seo.get('safety_note', '')}\n\n"
        f"Música: {mcfg.get('title', '')} ({mcfg.get('license', '')})\n\n"
        f"{' '.join(seo.get('hashtags', []))}\n"
    )
    (out_dir / "seo_short.md").write_text(seo_md, encoding="utf-8")

    # Compute provenance hashes and evaluate QA gate (remains DRAFT until human & license review)
    short_sha = sha256_file(short_mp4)
    srt_sha = sha256_file(out_dir / "captions.es.srt")
    qa_blockers = [
        "technique_review_hash_mismatch",
        "human_approval_hash_mismatch",
        "audio_license_not_verified",
    ]
    try:
        from factory.qa import evaluate_ready_gate
        decision = evaluate_ready_gate({
            "sha256": short_sha,
            "subtitles_present": True,
            "provenance_manifest_present": True,
        })
        qa_blockers = list(decision.blockers)
    except ImportError:
        pass

    manifest = {
        "id": cfg["id"],
        "editorial_state": "DRAFT",
        "publishable": False,
        "style": cfg["style"],
        "format": cfg["format"],
        "exercise": cfg["exercise"],
        "character": cfg["character"],
        "hypothesis": cfg["hypothesis"],
        "sha256": short_sha,
        "captions_sha256": srt_sha,
        "recipe_sha256": sha256_file(args.recipe.resolve()),
        "source_video_sha256": sha256_file(args.video.resolve()),
        "bytes": short_mp4.stat().st_size,
        "voice": {"provider": cfg["voice"]["provider"], "voice": used_voice, "lang": cfg["voice"].get("lang", "es")},
        "music": mcfg,
        "technical": tech,
        "qa_blockers": qa_blockers,
        "elapsed_seconds": round(time.monotonic() - started, 2),
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"SHORT READY (DRAFT): {short_mp4} | {short_mp4.stat().st_size / 1e6:.2f} MB | sha256={short_sha}", flush=True)


if __name__ == "__main__":
    main()

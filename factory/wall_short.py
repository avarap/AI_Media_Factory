"""Render one approved V3 plate sequence inside the offline longform image."""
import hashlib
import json
import math
import subprocess as sp
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from longform.audio import stamp


def read(name):
    return json.loads(Path(name).read_text(encoding="utf8"))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


CLIPS = Path(__file__).resolve().parents[1] / "channels/MuscleInFrames/brand/audio_clips"


def coach_track(profile, rate):
    path = CLIPS / "coach-wall-3-es.wav"
    if path.is_symlink() or not path.is_file() or digest(path) != profile["sha256"]:
        raise ValueError("Install verified coach-wall-3-es.wav in brand/audio_clips")
    with wave.open(str(path), "rb") as w:
        if w.getparams()[:4] != (1, 2, rate, rate * profile["duration"]):
            raise ValueError("Invalid coach recording")
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype("float32") / 32768


def subtitle_file(cfg):
    return "captions.en.srt" if cfg.get("lang") == "en" else "captions.es.srt"


def voices(cfg, draft):
    if cfg["speech"]:
        import onnxruntime as ort
        from kokoro_onnx import Kokoro
        options = ort.SessionOptions()
        options.intra_op_num_threads = 4
        session = ort.InferenceSession("/library/kokoro-v1.0.onnx", sess_options=options,
                                   providers=["CPUExecutionProvider"])
        engine = Kokoro.from_session(session, "/library/voices-v1.0.bin")
    rate = 48000 if cfg.get("vox") else 24000
    track = np.zeros(cfg["duration"] * rate, dtype="float32")
    captions = []
    srt = []
    if cfg.get("coach") or cfg.get("vox"):
        if cfg.get("vox"):
            from factory.vox import synth
            track, captions = synth(cfg)
        else:
            track = coach_track(cfg["coach"], rate)
            captions = cfg["coach"]["captions"]
        for i, (a, b, line) in enumerate(captions, 1):
            srt.append(f"{i}\n{stamp(a)} --> {stamp(b)}\n{line}\n\n")
    for i, (start, line) in enumerate(cfg["speech"]):
        if line == "$hook":
            line = draft["hook"]
        if line in cfg["beats"]:
            sr = rate
            t = np.arange(int(rate * .7)) / rate
            samples = .13 * np.sin(2*np.pi*cfg["beats"][line]*t) * np.exp(-9*t) * np.minimum(1, t*120)
        else:
            samples, sr = engine.create(line, voice=cfg["voice"], lang=cfg["lang"], speed=cfg["speed"])
        end = start + len(samples) / rate
        limit = (cfg["speech"] + [[cfg["duration"]]])[i+1][0]
        if sr != rate or end > limit or not np.isfinite(samples).all() or max(abs(samples)) < .01:
            raise ValueError((i, end, limit))
        offset = round(start * rate)
        track[offset:offset+len(samples)] = samples
        captions.append((start, end, line))
        srt.append(f"{i+1}\n{stamp(start)} --> {stamp(end)}\n{line}\n\n")
    if cfg["source"] == "challenge-v3":
        from factory.challenge import beat
        step = cfg.get("step_frames", 96)
        ends = range(step, cfg["reps"]*step+1, step)
        gain = .24 if captions else 1
        if cfg.get("coach") or cfg.get("vox"):
            # Smooth transitions around the spoken lines, full beat between cues.
            t = np.arange(len(track)) / rate
            gain = np.ones_like(t)
            for a, b, _ in captions:
                distance = np.maximum(a-t, t-b)
                gain = np.minimum(gain, .58 + .42*np.clip(distance/.12, 0, 1))
        track += beat(rate, ends, cfg["duration"]) * gain
        track /= max(1.0, float(np.max(np.abs(track))))
        if not captions:
            srt.append(f"1\n{stamp(0)} --> {stamp(cfg['duration'])}\n{cfg['cues'][0]}\n")
    with wave.open("narration.wav", "wb") as w:
        w.setparams((1, 2, rate, 0, "NONE", ""))
        w.writeframes((np.clip(track, -1, 1) * 31500).astype("<i2").tobytes())
    Path(subtitle_file(cfg)).write_text("".join(srt), encoding="utf8")
    return captions


def compose(cfg, draft, captions):
    fps = cfg["fps"]
    folder = Path("/library/plates") / cfg["exercise"] / "female"
    custom = cfg["source"] == "challenge-v3"
    if custom:
        plates = []
        for k in range(37):
            with Image.open(folder / f"{k:02}.png") as src:
                plates.append(src.convert("RGBA").resize((998,998), Image.Resampling.LANCZOS))
    else:
        plates = [Image.open(p).convert("RGBA").crop((120, 0, 700, 768)).resize((754, 998),
              Image.Resampling.LANCZOS) for p in sorted(folder.glob("*.png"))]
    if len(plates) != 37:
        raise ValueError("Unexpected cycle")
    ink, ivory, mint, coral = "#112c35", "#f7f5eb", "#78ebc0", "#ffae85"
    fonts = {n: ImageFont.truetype("/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf", n)
             for n in (28, 32, 38, 42, 48, 54, 60, 74) if not custom and cfg.get("hud") != "universal"}
    universal = custom or cfg.get("hud") == "universal"
    if universal:
        from factory.challenge import decorate, phase
        large = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 154)
    minimal = universal or cfg.get("hud") == "minimal"
    base = Image.new("RGB", (1080, 1920), ivory if minimal else ink)
    d = ImageDraw.Draw(base)
    if not minimal:
        d.rounded_rectangle((56, 326, 969, 1400), radius=60, fill=ivory)
    if not minimal:
        for x in range(110, 933, 52):
            for y in range(378, 1370, 52):
                d.ellipse((x,y,x+3,y+3), fill="#d2dfd8")
    d.ellipse((270, 1274, 717, 1330), fill="#d8e3db")
    if not universal:
        d.text((83, 91), cfg["brand"], fill=ink if minimal else mint, font=fonts[32])
    if not minimal:
        d.text((942, 91), draft["timeline"]["title"].upper(), fill=ivory, font=fonts[32], anchor="ra")
    args = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", "1080x1920", "-r", str(fps), "-i", "-", "-an", "-c:v", "libx264",
            "-threads", "4", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "picture.mp4"]
    with sp.Popen(args, stdin=sp.PIPE) as proc:
        for i in range(fps * cfg["duration"]):
            t = i / fps
            if custom:
                step = cfg.get("step_frames", 96)
                ends = range(step, cfg["reps"]*step+1, step)
                pos = min(i, ends[-1]) % step / step
                idx = round(18 * (1-math.cos(2*math.pi*pos)))
                im = base.copy()
                im.paste(plates[idx], (0 if cfg.get("step_frames") else 41,365), plates[idx])
                decorate(im, i, large, ends, cfg["hud"] == "counter")
                proc.stdin.write(im.tobytes())
                continue
            if universal:
                idx = round(18 * (1-math.cos(2*math.pi*phase(i))))
                im = base.copy()
                im.paste(plates[idx], (107, 365), plates[idx])
                decorate(im, i, large)
                proc.stdin.write(im.tobytes())
                continue
            start, stop, number, title, down = next(s for s in cfg["scenes"] if s[0] <= t < s[1])
            local = (t-start) % 4
            returning = local >= down
            pos = (4-local)/(4-down) if returning else local/down
            idx = round(18 * (1-math.cos(pos*math.pi)))
            im = base.copy()
            im.paste(plates[idx], (107, 365), plates[idx])
            draw = ImageDraw.Draw(im)
            def label(x, y, line, size, color):
                draw.text((x, y), line, font=fonts[size], fill=color, anchor="mm")
            if minimal:
                label(540, 230, draft["hook"] if t < 2 else title, 74, ink)
                label(540, 1490, f"{int(number)} / {len(cfg['scenes'])}", 74, ink)
                for a,b,line in captions:
                    if 2 <= t and a <= t < b:
                        label(540, 1594, line, 48, ink)
                draw.rectangle((83, 1690, 83+840*t/cfg["duration"], 1701), fill="#008e91")
                proc.stdin.write(im.tobytes())
                continue
            label(510, 225, draft["hook"] if t < 2 else title, 74, ivory)
            draw.rounded_rectangle((91, 372, 213, 444), radius=34, fill=ink)
            label(152, 407, number, 38, mint)
            accent = coral if returning else mint
            label(260, 1480, cfg["phases"][int(returning)], 42, accent)
            for beat in range(4):
                x = 482 + beat * 111
                draw.rounded_rectangle((x, 1465, x+96, 1491), radius=12,
                                       fill=(mint if beat < down else coral) if beat <= local else "#35535a")
            for a,b,line in captions:
                if 2 <= t and a <= t < b:
                    label(510, 1594, line, 48, ivory)
            draw.rectangle((83, 1690, 83+840*t/cfg["duration"], 1695), fill=mint)
            proc.stdin.write(im.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Encoder failed")


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Render a private wall Short")
    parser.add_argument("--final-only", action="store_true",
                        help="Use only Kokoro narration; skip VoiceStudio diagnostic")
    args = parser.parse_args()
    cfg, draft = read("recipe.json"), read("draft.json")
    if (draft["id"] != cfg["source"] or draft["status"] != "DRAFT"
            or cfg["exercise"] != draft["exercise"] or cfg["exercise"] not in (("wall","squat") if cfg["source"]=="challenge-v3" else ("wall",))):
        raise ValueError("Unreviewed source")
    import time
    import os
    if args.final_only and os.getenv("WAIT_FOR_N8N") == "1":
        raise ValueError("Final-only mode cannot wait for diagnostic audio")
    if os.getenv("WAIT_FOR_N8N") == "1":
        started = time.time()
        while not Path("test.wav").exists() or Path("test.wav").stat().st_mtime < started:
            if time.time() - started > 300:
                raise TimeoutError("Missing new n8n WAV")
            time.sleep(1)
        time.sleep(1)
    if not args.final_only:
        with wave.open("test.wav", "rb") as wav:
            if wav.getnframes() < wav.getframerate():
                raise ValueError("Invalid VoiceStudio response")
    if cfg.get("hud") == "universal":
        from factory.challenge import soundtrack
        captions = soundtrack(cfg)
    else:
        captions = voices(cfg, draft)
    compose(cfg, draft, captions)
    outputs = [("narration.wav", "short.mp4")]
    if not args.final_only:
        outputs.insert(0, ("test.wav", "local-test.mp4"))
    filters = "loudnorm=I=-16:TP=-2:LRA=7,apad"
    if cfg.get("hud") == "universal" or (cfg["source"] == "challenge-v3" and not cfg["voice"]):
        filters = ("volume=9,asoftclip=type=tanh,loudnorm=I=-16:TP=-4:LRA=7,"
                   "aresample=48000,alimiter=limit=0.56:level=0:latency=1,apad")
    language = "eng" if cfg.get("lang") == "en" else "spa"
    for audio, output in outputs:
        subs = (["-i", subtitle_file(cfg), "-map", "0:v", "-map", "1:a", "-map", "2:s",
                 "-c:s", "mov_text", "-metadata:s:s:0", f"language={language}", "-metadata:s:a:0", f"language={language}", "-disposition:s:0", "default"]
                if (cfg.get("coach") or cfg.get("vox")) and output == "short.mp4" else [])
        sp.run(["ffmpeg","-v","error","-y","-i","picture.mp4","-i",audio,*subs,
                "-af",filters,"-t",str(cfg["duration"]),
                "-c:v","copy","-ar","48000","-c:a","aac","-b:a","160k","-movflags","+faststart",output],check=True)
        sp.run(["ffmpeg","-v","error","-xerror","-i",output,"-f","null","-"],check=True)
        info = json.loads(sp.check_output(["ffprobe","-v","error","-show_streams","-of","json",output]))
        if subs and [s["codec_name"] for s in info["streams"]] != ["h264", "aac", "mov_text"]:
            raise ValueError("Missing captions")
        v,a = info["streams"][:2]
        if ((v["width"],v["height"],v["codec_name"],v["pix_fmt"],a["codec_name"]) !=
                (1080,1920,"h264","yuv420p","aac") or int(v["nb_frames"]) != cfg["fps"]*cfg["duration"]
                or any(abs(float(s["duration"])-cfg["duration"]) > .05 for s in (v,a))):
            raise ValueError("QA failed")
    report = dict(generated=int(time.time()*1000), source=draft["id"], status="DRAFT", frames=int(v["nb_frames"]),
                  duration=cfg["duration"], sha256=digest("short.mp4"),
                  voice=cfg["voice"], captions=digest(subtitle_file(cfg)), recipe=digest("recipe.json"))
    Path("qa.tmp").write_text(json.dumps(report))
    Path("qa.tmp").replace("qa.json")


if __name__ == "__main__":
    main()

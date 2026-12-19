"""Private VoiceStudio 0.5.7 client for reviewed Short scripts."""
import http.client
import io
import json
from pathlib import Path
from urllib.parse import urlencode
import wave

import numpy as np

TOKEN = Path("/run/amf-voice/token")


def request(path, fields=None):
    key = TOKEN.read_text().strip()
    if not key or any(c.isspace() for c in key):
        raise ValueError("Invalid VoiceStudio credential")
    conn = http.client.HTTPConnection("geekom-voicestudio", 3900, timeout=180)
    try:
        headers = {"Authorization": "Bearer " + key}
        if fields:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        conn.request("POST" if fields else "GET", path,
                     urlencode(fields) if fields else None, headers)
        res = conn.getresponse()
        if res.status != 200 or res.getheader("X-OmniVoice-Dropped-Chunks", "0") != "0":
            raise ValueError(f"VoiceStudio {path} HTTP {res.status} or incomplete speech")
        body = res.read(2097153)
        if len(body) > 2097152:
            raise ValueError("Oversized VoiceStudio response")
        return body
    finally:
        conn.close()


def profile_id(name):
    rows = json.loads(request("/profiles"))
    matches = [p for p in rows if p.get("name") == name]
    if len(matches) != 1 or matches[0].get("kind") != "design" or not matches[0].get("id"):
        raise ValueError("Expected one saved VoiceStudio design profile: " + name)
    return matches[0]["id"]


def take(data):
    with wave.open(io.BytesIO(data)) as wav:
        if wav.getparams()[:3] != (1, 2, 48000):
            raise ValueError("Expected 48 kHz mono PCM16")
        frames = wav.getnframes()
        samples = np.frombuffer(wav.readframes(frames), "<i2").astype("float32") / 32768
    if len(samples) != frames:
        raise ValueError("Truncated WAV")
    active = np.flatnonzero(np.abs(samples) > .005)
    if len(active) < 1200 or active[-1]-active[0] < 12000:
        raise ValueError("Missing or short speech")
    clip = samples[max(0, active[0]-1920):active[-1]+3841]
    speech = clip[np.abs(clip) > .005]
    rms = float(np.sqrt(np.mean(speech * speech)))
    if rms > 0:
        gain = min(0.12 / rms, 0.95 / max(float(np.max(np.abs(clip))), 1e-6))
        clip = clip * gain
    return clip


def synth(cfg):
    profile = profile_id(cfg["voice"])
    track = np.zeros(cfg["duration"]*48000, dtype="float32")
    captions = []
    starts = cfg["vox"]["starts"]
    for start, limit, text in zip(starts, starts[1:]+[cfg["duration"]], cfg["vox"]["lines"], strict=True):
        data = request("/generate", dict(engine="voxcpm2", profile_id=profile,
                       language={"es": "Spanish", "en": "English"}[cfg["lang"]],
                       text=text, wav_bits="16", stream="false"))
        samples = take(data)
        offset = round(start*48000)
        end = offset + len(samples)
        if end > round(limit*48000):
            raise ValueError(f"VoiceStudio phrase {len(captions)+1} exceeds slot")
        track[offset:end] = samples
        captions.append((start, end/48000, text))
    return track, captions


if __name__ == "__main__":
    config = Path(__file__).resolve().parents[1] / "config/shorts/wall-vox-v1.json"
    name = json.loads(config.read_text())["profile"]
    profile_id(name)
    print("VoiceStudio OK", name)

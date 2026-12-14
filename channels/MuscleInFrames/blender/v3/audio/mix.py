"""Mix from clean stems, never from a previous mixed soundtrack."""

import wave

from ..validation.media import ff, manifest, video_hash

CIPHER = "Cipher — Kevin MacLeod (incompetech.com) https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1100844 CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ — excerpt, fades and mix"


def mix(voice, target, music=None, offset=0):
    with wave.open(str(voice), "rb") as src:
        if src.getnchannels() != 1 or src.getnframes() != 30 * src.getframerate():
            raise ValueError("Expected 30 s mono voice stem")
    filters = (
        "[0:a]aresample=48000,pan=stereo|c0=c0|c1=c0,highpass=f=75,"
        "acompressor=threshold=0.16:ratio=2:attack=10:release=100:makeup=1.6,"
    )
    args = ["-i", voice]
    if music:
        args += ["-ss", offset, "-t", 30, "-i", music]
        filters = filters[:-1] + (
            "[v];[1:a]aresample=48000,volume=-13dB,"
            "afade=t=in:d=0.35,afade=t=out:st=28.6:d=1.4[m];"
            "[v][m]amix=inputs=2:duration=first:normalize=0,"
        )
    filters += "loudnorm=I=-16:TP=-2:LRA=8,aresample=48000[a]"
    ff("-y", *args, "-filter_complex", filters, "-map", "[a]", target)


def export(master, voice, target, language, music=None, credit="", offset=0):
    if music and not credit.strip():
        raise ValueError("Missing music attribution and licence")
    if not music and (credit or offset):
        raise ValueError("Credit and offset require a track")
    inputs = {"voice": voice, "picture": master}
    if music:
        inputs["music"] = music
    mixed = target.with_suffix(".mix.wav")
    outputs = [target, mixed, target.with_suffix(".json")]
    if any(p.exists() for p in outputs):
        raise FileExistsError("Choose a new export name")
    mix(voice, mixed, music, offset)
    ff(
        "-n",
        "-i",
        master,
        "-i",
        mixed,
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-map_metadata",
        "-1",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        "-metadata",
        "comment=" + credit,
        "-metadata:s:a:0",
        "language=" + language,
        target,
    )
    fingerprint = video_hash(master)
    if video_hash(target) != fingerprint:
        raise RuntimeError("Unexpected video change")
    ff("-xerror", "-i", target, "-f", "null", "-")
    manifest(target, inputs, language=language, credit=credit, offset=offset, video=fingerprint)

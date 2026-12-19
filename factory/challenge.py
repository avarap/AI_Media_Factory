"""Language-neutral three-rep overlay and synthesized cues at 24 fps."""
import math
import numpy as np
from PIL import ImageDraw

ENDS = (84, 168, 252)


def phase(frame):
    return min(frame, ENDS[-1]) % 84 / 84


def decorate(image, frame, font, ends=ENDS, counter=False):
    d = ImageDraw.Draw(image)
    ink, green = "#073d49", "#00884e"
    d.rounded_rectangle((353, 137, 727, 334), 98, fill=ink)
    count = sum(frame >= end for end in ends)
    label = f"{count}/{len(ends)}" if counter else f"{len(ends)}×"
    d.text((540, 226), label, font=font, anchor="mm", fill="#e1ff68")
    previous = 0
    for j, end in enumerate(() if counter else ends):
        x, y = round(540 + (j-(len(ends)-1)/2)*187), 1498
        age = frame - end
        r = 62 + int(10 * math.sin(math.pi * age / 9)) if 0 <= age < 9 else 62
        d.ellipse((x-r, y-r, x+r, y+r), outline=green if age >= 0 else "#93aaa7",
                  width=7, fill=green if age >= 0 else None)
        if age >= 0:
            d.line([(x-30, y), (x-9, y+21), (x+32, y-24)], fill="white", width=14, joint="curve")
        elif frame >= previous:
            d.arc((x-r, y-r, x+r, y+r), -90, 270+age*360/(end-previous), fill=ink, width=9)
        previous = end
    if frame >= ends[-1]:
        r = min(94, (frame-ends[-1]+1)*12)
        d.rounded_rectangle((353, 137, 727, 334), 98, fill=ink)
        d.ellipse((540-r, 235-r, 540+r, 235+r), fill="#49ee93")
        d.line([(540-r*.54, 235), (540-r*.16, 235+r*.35),
                (540+r*.55, 235-r*.42)], fill=ink, width=max(2, r//4), joint="curve")


def beat(rate, ends=ENDS, duration=12):
    track = np.zeros(duration*rate)
    rng = np.random.default_rng(42)
    for i in range(duration*2):
        t = np.arange(rate//2)/rate
        hit = .15*np.sin(2*np.pi*(56*t-1.6*np.exp(-56*t)))*np.exp(-13*t)
        hit += .027*rng.normal(size=len(t))*np.exp(-45*t)*(1+i%2)
        hit += .045*np.sin(2*np.pi*[220,330,440,294][i%4]*t)*np.exp(-10*t)
        k = i*len(t)
        track[k:k+len(t)] += hit*np.minimum(1,t*400)
    for frame, freq in zip(ends, (660, 880, 1100, 1320)):
        k = frame*rate//24
        t = np.arange(rate)/rate
        track[k:k+rate] += .16*np.sin(2*np.pi*freq*t)*np.exp(-6*t)*np.minimum(1,t*200)
    return track


def soundtrack(cfg):
    import wave
    from pathlib import Path
    rate = 24000
    with wave.open("narration.wav", "wb") as w:
        w.setparams((1, 2, rate, 0, "NONE", ""))
        w.writeframes((beat(rate)*32000).astype("<i2").tobytes())
    times = ("00:00:00,000", "00:00:03,500", "00:00:07,000", "00:00:10,500", "00:00:12,000")
    Path("captions.es.srt").write_text("".join(
        f"{i+1}\n{times[i]} --> {times[i+1]}\n{cue}\n\n"
        for i, cue in enumerate(cfg["cues"])), encoding="utf8")
    return []

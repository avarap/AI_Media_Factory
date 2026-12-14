"""Reuse the preceding clip's timing and titles for a synchronized A/B comparison."""
from pathlib import Path
import subprocess
import sys

import imageio_ffmpeg as ff
from PIL import Image, ImageDraw, ImageFont


root = Path(sys.argv[1])
current = 4 if '--v4' in sys.argv else 3
folder = root / f'v{current}'
original = root / 'v3/curl-3d-v3.mp4' if current == 4 else root / 'curl-3d-v2.mp4'
output = folder / f'curl-3d-v{current}.mp4'
pair = folder / f'comparativa-v{current-1}-v{current}.mp4'
version = ImageFont.truetype('arialbd.ttf', 32)
ink = '#142838'
resize = Image.Resampling.LANCZOS


def panel(k):
    body = Image.open(folder/f'body{k:02}.png').convert('RGB')
    d = ImageDraw.Draw(body)
    small = ImageFont.truetype('arialbd.ttf', 29)
    d.text((98,204),'BÍCEPS',font=small,fill='white')
    y = 377 if current == 4 else 418
    d.line([(98,244),(221,244),(349,y),(485,y)],fill='white',width=4)
    d.ellipse((477,y-8,493,y+8),fill='white',outline='#c04323',width=3)
    hand = Image.open(folder/f'hand{k:02}.png').convert('RGB').resize((252,252),resize)
    mask = Image.new('L',hand.size)
    ImageDraw.Draw(mask).ellipse((0,0,251,251),255)
    d.ellipse((735,38,1001,304),fill=ink)
    body.paste(hand,(742,45),mask)
    d.text((868,325),'AGARRE',font=small,fill='white',anchor='mt')
    return body.resize((720,720),resize)


def encode():
    cmd = [ff.get_ffmpeg_exe(),'-v','error','-y']
    opts = ['-an','-c:v','libx264','-preset','fast','-crf','16',
            '-pix_fmt','yuv420p','-movflags','+faststart']
    frames = ff.read_frames(str(original))
    meta = next(frames)
    if meta['size'] != (720,1280) or meta['fps'] != 24:
        raise ValueError('Expected 720x1280 reference at 24 fps')
    poses = [panel(k) for k in range(49)]
    with subprocess.Popen(cmd+['-f','rawvideo','-pix_fmt','rgb24','-s','720x1280',
                               '-r','24','-i','-',*opts,str(output)],stdin=subprocess.PIPE) as proc:
        for i,raw in enumerate(frames):
            step = min(576,max(0,i-72)) % 96
            frame = Image.frombytes('RGB',meta['size'],raw)
            frame.paste(poses[min(step,96-step)],(0,185))
            proc.stdin.write(frame.tobytes())
    if proc.returncode or i != 719:
        raise RuntimeError('Incomplete output')
    labels = Image.new('RGBA',(1440,1280))
    d = ImageDraw.Draw(labels)
    for offset,label in [(0,f'V{current-1}'),(720,f'V{current}')]:
        d.rounded_rectangle((offset+524,55,offset+625,112),10,fill=ink)
        d.text((offset+574,84),label,font=version,fill='white',anchor='mm')
    labels.save(folder/'labels.png')
    subprocess.run(cmd+['-i',str(original),'-i',str(output),'-i',str(folder/'labels.png'),
                        '-filter_complex','[0:v][1:v]hstack[p];[p][2:v]overlay',
                        *opts,str(pair)],check=True)
    for movie in [output,pair]:
        stream = ff.read_frames(str(movie))
        print(next(stream))
        for i,data in enumerate(stream):
            if i == 110 and movie == pair:
                Image.frombytes('RGB',(1440,1280),data).resize((864,768),resize).save(folder/'comparison.png')
        if i != 719:
            raise RuntimeError('Unexpected frame count')
        print(movie.name, i+1)


if __name__ == '__main__':
    encode()

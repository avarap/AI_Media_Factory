import argparse
import json
import math
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, DURATION = 720, 1280, 24, 30
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def phase(t):
    if t < 3:
        return 'PREPARACION', 0, 0.0
    if t >= 27:
        return 'FIN', 6, 0.0
    elapsed = t - 3
    return 'CURL DE BICEPS', int(elapsed // 4) + 1, (1 - math.cos(2 * math.pi * elapsed / 4)) / 2


def frame(t, fonts):
    label, rep, lift = phase(t)
    im = Image.new('RGB', (W, H), '#111d30')
    d = ImageDraw.Draw(im)
    def center(y, text, size, color='#f3f6fa'):
        d.text((W/2, y), text, font=fonts[size], fill=color, anchor='mt')
    def limb(a, b, color, width):
        d.line((a, b), fill=color, width=width)
        r = width/2
        for x, y in (a, b):
            d.ellipse((x-r, y-r, x+r, y+r), fill=color)
    d.rounded_rectangle((24, 24, 696, 123), radius=25, fill='#20334b')
    center(43, 'MOTION LAB  /  FUERZA', 26, '#67e8c4')
    center(150, label, 46)
    center(218, '6 repeticiones  ·  4 s por repeticion', 26, '#b4c5d8')
    d.rounded_rectangle((36, 290, 684, 925), radius=40, fill='#182942')
    d.ellipse((180, 846, 540, 889), fill='#101b2c')
    skin, shirt, pants = '#d9a57f', '#20b69a', '#456589'
    for side in (-1, 1):
        hip = (360 + side*40, 650)
        knee = (360 + side*65, 755)
        ankle = (360 + side*75, 845)
        limb(hip, knee, pants, 54)
        limb(knee, ankle, pants, 44)
        limb(ankle, (ankle[0]+side*24, 855), '#ecf1f7', 32)
    d.rounded_rectangle((285, 468, 435, 674), radius=48, fill=shirt)
    limb((360, 454), (360, 485), skin, 35)
    d.ellipse((307, 352, 413, 465), fill=skin)
    d.pieslice((302, 342, 418, 440), 180, 360, fill='#253247')
    for x in (342, 378):
        d.ellipse((x-3, 410, x+3, 416), fill='#273247')
    d.arc((344, 420, 376, 444), 15, 165, fill='#744d40', width=3)
    for side in (-1, 1):
        shoulder = (360 + side*88, 499)
        elbow = (360 + side*100, 613)
        angle = math.radians(12 + 148*lift)
        wrist = (elbow[0] + side*math.sin(angle)*92, elbow[1] + math.cos(angle)*92)
        limb(shoulder, elbow, skin, 39)
        limb(elbow, wrist, skin, 33)
        x, y = wrist
        d.rounded_rectangle((x-39, y-11, x+39, y+11), radius=6, fill='#9db0c7')
        for dx in (-35, 35):
            d.rounded_rectangle((x+dx-12,y-27,x+dx+12,y+27), radius=6, fill='#3c536c', outline='#7691ae', width=2)
        d.ellipse((x-13,y-13,x+13,y+13), fill=skin)
    center(954, 'REPETICION %d / 6' % rep if 3 <= t < 27 else ('LISTO' if t < 3 else 'BUEN TRABAJO'), 36, '#67e8c4')
    cue = 'Codos quietos, sin balancear el tronco' if 3 <= t < 27 else ('Peso ligero y postura estable' if t < 3 else 'Descansa antes de otra serie')
    center(1018, cue, 24)
    d.rounded_rectangle((40, 1100, 680, 1120), radius=10, fill='#34465c')
    end = 40 + 640*min(1, max(0,t/DURATION))
    if end > 40:
        d.rounded_rectangle((40, 1100, end, 1120), radius=10, fill='#67e8c4')
    center(1150, '%02d s restantes' % math.ceil(DURATION-t), 32)
    center(1210, 'DEMO TECNICA  /  NO PUBLICAR SIN REVISION', 19, '#b4c5d8')
    return im


def render(output):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fonts = {s: ImageFont.truetype(FONT, s) for s in (19,24,26,32,36,46)}
    cmd = ['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str(output)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as p:
        try:
            for i in range(DURATION*FPS):
                p.stdin.write(frame(i/FPS, fonts).tobytes())
        finally:
            p.stdin.close()
        if p.wait() != 0:
            raise RuntimeError('FFmpeg render failed')
    info = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(output)]))
    video = next(s for s in info['streams'] if s['codec_type']=='video')
    assert (video['width'],video['height'],video['codec_name']) == (W,H,'h264')
    assert abs(float(info['format']['duration'])-DURATION) < 0.1
    return info


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', default='out/curl-demo.mp4')
    args = parser.parse_args()
    render(args.output)
    print('Render verified:', args.output)

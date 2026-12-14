import argparse
import json
import math
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, DURATION = 720, 1280, 24, 30
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


if not Path(FONT).exists() and Path('C:/Windows/Fonts/arialbd.ttf').exists():
    FONT = 'C:/Windows/Fonts/arialbd.ttf'


def phase(t):
    if t < 3:
        return 'PREPARACION', 0, 0.0
    if t >= 27:
        return 'FIN', 6, 0.0
    elapsed = t - 3
    return 'CURL DE BICEPS', int(elapsed // 4) + 1, (1 - math.cos(2 * math.pi * elapsed / 4)) / 2



ELBOW = (326, 545)


def grip(lift):
    angle = math.radians(9 + 128 * lift)
    return (ELBOW[0] + 147 * math.sin(angle),
            ELBOW[1] + 147 * math.cos(angle))


def frame(t, fonts):
    _, rep, lift = phase(t)
    ink, ivory, orange = '#142838', '#fff6e3', '#ff693e'
    skin, shadow, teal = '#bd6343', '#8d4035', '#007d79'
    im = Image.new('RGB', (W, H), ivory)
    d = ImageDraw.Draw(im)

    def title(x, y, text, size, color=ink, anchor='lt'):
        d.text((x, y), text, font=fonts[size], fill=color, anchor=anchor)

    def disc(x, y, r, color):
        d.ellipse((x-r, y-r, x+r, y+r), color)

    def poly(color, *points):
        d.polygon(points, color)

    def taper(a, b, r, s, color):
        angle = math.atan2(b[1]-a[1], b[0]-a[0])
        u, v = -math.sin(angle), math.cos(angle)
        x, y = a
        z, w = b
        poly(color, (x+r*u,y+r*v), (z+s*u,w+s*v),
             (z-s*u,w-s*v), (x-r*u,y-r*v))
        disc(x, y, r, color)
        disc(z, w, s, color)

    title(60, 75, 'MOTION LAB    /    FUERZA', 19, teal)
    title(60, 122, 'Curl de bíceps', 46)
    title(625, 132, f'{math.ceil(DURATION-t):02d} s', 26, ink, 'rt')
    disc(353, 555, 281, '#ffdc9c')
    d.rectangle((0, 875, W, H), ink)
    d.ellipse((145, 881, 531, 913), '#0a1c2a')

    # Rear leg and near leg, with separate shoes and cuffs.
    for offset, cloth, shoe in [(44, '#334758', '#b94c36'), (0, ink, orange)]:
        x = 278 + offset
        taper((x+14,614), (x+32,743), 47, 28, cloth)
        taper((x+32,743), (x,857), 27, 16, cloth)
        taper((x+25,779), (x+5,829), 29, 17, cloth)
        poly(shoe, (x-17,849), (x+14,850), (x+35,867),
             (x+74,877), (x+77,891), (x-23,891))
        d.line((x-21,891,x+76,891), ivory, 6)
        d.line((x+7,871,x+31,864), ivory, 5)
    disc(291, 612, 57, ink)
    poly(ink, (250,550), (351,550), (345,621), (239,620))
    poly(teal, (245,603), (275,594), (307,716), (253,659))
    poly(skin, (266,478), (354,472), (344,523), (351,554), (250,554))
    poly(shadow, (266,478), (354,472), (280,523), (250,554))
    taper((310,333), (301,386), 24, 29, shadow)
    poly(teal, (257,379), (303,360), (332,374), (382,443),
         (356,495), (258,495), (244,433))
    disc(346,445,36,teal)
    d.rectangle((256,480,358,496), ink)
    poly('#10b8a3', (257,379), (302,361), (279,475), (247,438))

    # Profile, hair and ear.
    disc(306,295,60,ink)
    disc(250,258,37,ink)
    d.arc((232,234,300,306), 91,179,orange,7)
    poly(skin, (288,304), (334,257), (358,278), (359,300),
         (373,318), (361,321), (355,349), (338,355), (302,339))
    disc(300,314,13,skin)
    disc(299,324,5,ivory)
    d.line((337,292,351,291), ink, 4)
    disc(347,301,3,ink)
    d.line((348,333,358,332),shadow,3)

    # Fixed shoulder and elbow. The weight is seen along its axle.
    d.arc((179,398,473,692), -47,81, ivory, 5)
    for step in (0, .5, 1):
        disc(*grip(step), 7, orange)
    taper((304,400), ELBOW, 32, 21, shadow)
    taper((309,397), (323,485), 29, 25, skin)
    x, y = grip(lift)
    def along(f):
        return tuple(a + (b-a)*f for a,b in zip(ELBOW,(x,y)))
    taper(ELBOW, along(.34), 21, 23, skin)
    taper(along(.34), (x,y), 23, 12, skin)
    taper(along(.64), along(.71), 18, 17, teal)
    disc(x,y,24,shadow)
    for r, color in [(40,ink), (33,'#425469'), (27,ink), (12,orange), (5,ivory)]:
        disc(x,y,r,color)

    active = 3 <= t < 27
    action = 'Sube' if (t-3) % 4 < 2 else 'Baja'
    title(60, 952, action if active else ('Prepárate' if t < 3 else 'Fin de serie'), 36, ivory)
    title(625, 956, f'{rep:02d} / 06', 32, '#55e6c6', 'rt')
    for i in range(6):
        start = 60 + i*96
        d.rectangle((start,1019,start+84,1027), '#415363')
        length = int(84*max(0,min(1,(t-3)/4-i)))
        if length:
            d.rectangle((start,1019,start+length,1027), '#55e6c6')
    title(60,1063,'2 s de subida   ·   2 s de bajada',24,ivory)
    title(60,1130,'PROTOTIPO   /   NO PUBLICAR',19,'#afbec9')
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

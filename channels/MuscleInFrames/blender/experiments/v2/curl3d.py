"""Local GPU preview. Requires moderngl, Pillow and imageio-ffmpeg."""
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import moderngl
from PIL import Image, ImageFont, ImageDraw
from render import FONT, FPS, W, H, DURATION, phase, frame


def main(folder, preview):
    ctx = moderngl.create_standalone_context()
    print(ctx.info['GL_RENDERER'], flush=True)
    prog = ctx.program(vertex_shader="""#version 330
        void main(){
            gl_Position=vec4(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.,0,1);
        }""", fragment_shader=Path(__file__).with_suffix('.frag').read_text())
    mesh = ctx.vertex_array(prog, [])
    scale = 2
    height = 720
    buf = ctx.simple_framebuffer((W*scale, height*scale))
    buf.use()
    prog['size'] = buf.size
    fonts = {s: ImageFont.truetype(FONT, s) for s in (19,24,26,32,36,46)}
    cache = {}
    hands = {}
    close = ctx.simple_framebuffer((720,720))

    def draw_view(buffer, detail, width):
        buffer.use()
        prog['size'] = buffer.size
        prog['detail'] = detail
        mesh.render(vertices=3)
        raw = Image.frombytes('RGB', buffer.size, buffer.read(components=3))
        return raw.transpose(Image.Transpose.FLIP_TOP_BOTTOM).resize(
            (width,width), Image.Resampling.LANCZOS)

    def pose(i):
        # Six identical cycles. Only the on-screen labels change.
        index = min(max(i - 3*FPS, 0), 24*FPS) % (4*FPS)
        key = min(index, 4*FPS-index)
        if key not in cache:
            prog['lift'] = phase(3 + key/FPS)[2]
            cache[key] = draw_view(buf, False, W)
            hands[key] = draw_view(close, True, 360)
        result = frame(i/FPS, fonts)
        result.paste(cache[key], (0,185))
        d = ImageDraw.Draw(result)
        d.text((70,320),'BÍCEPS',font=fonts[19],fill='#a33020')
        d.line([(70,350),(158,350),(238,460),(321,460)],fill='#ba4829',width=3)
        d.ellipse((316,455,326,465),fill='#fff6e3',outline='#ba4829',width=2)
        d.ellipse((493,205,667,379),fill='#142838')
        mask = Image.new('L',(166,166))
        ImageDraw.Draw(mask).ellipse((0,0,165,165),255)
        result.paste(hands[key].resize(mask.size), (497,209),mask)
        d.text((580,389),'AGARRE',font=fonts[19],fill='#142838',anchor='mt')
        return result

    sheet = Image.new('RGB',(1080,640))
    for j in range(3):
        sheet.paste(pose((3+j)*FPS).resize((360,640)), (360*j,0))
    sheet.save(folder/'poses-v2.png')
    strip = Image.new('RGB',(1080,360))
    for j in range(3):
        strip.paste(hands[j*FPS],(360*j,0))
    strip.save(folder/'agarre.png')
    if preview:
        return
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    movie = folder/'curl-3d-v2.mp4'
    opts = ['-an','-c:v','libx264','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart']
    with subprocess.Popen([ff,'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24',
                           '-s',f'{W}x{H}','-r',str(FPS),'-i','-',*opts,str(movie)],
                          stdin=subprocess.PIPE) as proc:
        for i in range(DURATION*FPS):
            proc.stdin.write(pose(i).tobytes())
    if proc.returncode:
        raise RuntimeError('Encoding failed')
    labels = Image.new('RGBA',(2*W,H))
    draw = ImageDraw.Draw(labels)
    for offset, label in [(0,'V1'),(W,'V2')]:
        draw.rounded_rectangle((offset+524,55,offset+625,112),10,fill='#142838')
        draw.text((offset+574,84),label,font=fonts[32],fill='white',anchor='mm')
    labels.save(folder/'versions.png')
    subprocess.run([ff,'-v','error','-y','-i',str(folder/'curl-3d.mp4'),
                    '-i',str(movie),'-i',str(folder/'versions.png'),
                    '-filter_complex','[0:v][1:v]hstack=inputs=2[pair];[pair][2:v]overlay',*opts,
                    str(folder/'comparativa-3d.mp4')],check=True)


if __name__ == '__main__':
    main(Path(sys.argv[1]), '--preview' in sys.argv)

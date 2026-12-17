"""Encode local curl and synchronized grip comparison."""
from pathlib import Path
import subprocess
import imageio_ffmpeg as ff

folder=Path('out/curl-meshy03')
inputs=[]
for name in ['curl-meshy02','curl-meshy03']:
    path=folder.parent/name/'frames'
    assert all((path/f'curl-{n:04d}.png').is_file() for n in range(1,169))
    inputs.append(['-framerate','24','-start_number','1','-i',str(path/'curl-%04d.png')])

def encode(name,args,count,size):
    dst=folder/name
    subprocess.run([ff.get_ffmpeg_exe(),'-v','error','-n',*args,'-frames:v',str(count),
                    '-r','24','-fps_mode','cfr','-an','-c:v','libx264','-crf','15','-pix_fmt','yuv420p',
                    '-movflags','+faststart',str(dst)],check=True)
    stream=ff.read_frames(str(dst))
    info=next(stream)
    assert info['size']==size and info['fps']==24
    assert sum(1 for _ in stream)==count
    print(dst,info['size'],info['duration'])

if not (folder/'Curl-Meshy-V5-03.mp4').exists():
    encode('Curl-Meshy-V5-03.mp4',inputs[1],168,(1080,1920))
graph=('[0:v]trim=start_frame=84,settb=1/24,setpts=N,crop=960:1000:60:480[a];'
       '[1:v]trim=start_frame=84,settb=1/24,setpts=N,crop=960:1000:60:480[b];'
       '[a][b]hstack,pad=1920:1080:0:80:color=0x103538,'
       "drawtext=fontfile='C\\:/Windows/Fonts/arialbd.ttf':text='ANTES   /   02':fontsize=32:fontcolor=white:x=480-tw/2:y=22,"
       "drawtext=fontfile='C\\:/Windows/Fonts/arialbd.ttf':text='AHORA   /   03':fontsize=32:fontcolor=white:x=1440-tw/2:y=22")
encode('Comparativa-02-03.mp4',inputs[0]+inputs[1]+['-filter_complex',graph],84,(1920,1080))

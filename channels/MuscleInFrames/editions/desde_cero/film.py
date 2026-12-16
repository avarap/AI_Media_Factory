"""Camera cuts use a shared clock, including left and right steps."""
from picture import label, font, ink, white, lime, orange, teal, mm, timecode
from program import moves, names, shorts, titles
from factory.catalog import find_plate_dir, approved_moves
from pathlib import Path
from PIL import Image,ImageDraw
from functools import lru_cache
import os,json,textwrap,subprocess as sp,sys

@lru_cache(None)
def source(m,sex,cam):
    assert m in approved_moves()
    a=find_plate_dir(m)/sex
    b=Path("/work/b")/m/sex
    assert {f.name for f in a.glob('*.png')}=={f.name for f in b.glob('*.png')}
    root=a if cam=="A" else b
    boxes=[]
    for f in root.glob('*.png'):
        with Image.open(f) as im:
            box=im.getchannel("A").getbbox()
            assert box and min(box[:2])>0 and max(box[2:])<im.width,(f,box)
            boxes.append(box)
    return root,tuple(fn(b[i] for b in boxes) for i,fn in enumerate((min,min,max,max)))

def show(im,m,sex,cam,i,x,y,w,h):
    root,box=source(m,sex,cam)
    if m=="standing_cross":
        tick=i%48
        n=48*(i//48)+min(tick,48-tick)
    else:
        n=round(min(i,96-i)*(36 if m=="calf_raise" else 24)/48)
    with Image.open(root/f"{n:02}.png") as raw:
        person=raw.convert("RGBA").crop(box)
    scale=min(w/person.width,h/person.height)
    person=person.resize((round(person.width*scale),round(person.height*scale)),Image.Resampling.LANCZOS)
    im.paste(person,(x-person.width//2,y-person.height),person)

def cover(key):
    im=Image.new("RGB",(1280,720),ink)
    d=ImageDraw.Draw(im)
    d.polygon([(776,0),(1280,0),(1280,720),(585,720)],fill=lime)
    d.rounded_rectangle((54,63,492,131),32,fill=orange)
    label(d,(273,96),"CUERPO COMPLETO" if key=="full" else "CLAVE DE TÉCNICA",35,ink,404,"mm")
    label(d,(45,262),"15 MIN" if key=="full" else "EN CASA",155,white,650)
    label(d,(45,427),"DESDE CERO",105,lime,610)
    label(d,(53,563),"SIN SALTOS   /   SIN ESTERILLA",33,white,535)
    label(d,(53,650),"MUSCLE IN FRAMES",24,orange,420)
    show(im,shorts[key][0] if key in shorts else "standing_cross","female","A",24,963,661,535,610)
    im.save("cover.jpg",quality=95)

def backdrop(key,m,sub,cam):
    if key in shorts:
        im=Image.new("RGB",(1080,1920),ink)
        d=ImageDraw.Draw(im)
        label(d,(66,177),"DESDE CERO    /    "+names[m][0].upper(),40,lime,846)
        label(d,(65,298),sub,91,white,855)
        d.rounded_rectangle((36,403,1044,1245),55,white)
        d.rounded_rectangle((68,1280,895,1360),38,lime)
        label(d,(481,1320),names[m][1],43,ink,780,"mm")
        label(d,(68,1680),"MUSCLE IN FRAMES",30,lime,720)
    else:
        im=Image.new("RGB",(1280,720),white if m else "#d2ece3")
        d=ImageDraw.Draw(im)
        d.rectangle((0,0,1279,102),ink)
        d.rectangle((0,594,1279,719),ink)
        d.rounded_rectangle((26,23,208,74),23,orange if not m else lime)
        label(d,(117,49),"PAUSA" if not m else "DESDE CERO",21,ink,166,"mm")
        label(d,(1124,26),"RESTANTE",14,lime,125)
        label(d,(960,26),"BLOQUE",14,lime,99)
        if m:
            d.rounded_rectangle((26,137,402,555),32,fill="#e1ede5")
            label(d,(50,190),"MUSCLE IN FRAMES",19,teal,320)
            label(d,(50,286),sub,39,ink,328)
            label(d,(50,350),names[m][1],26,teal,324)
            d.line((50,425,377,425),fill="#aacac1",width=2)
            label(d,(50,490),"CÁMARA  "+cam,23,ink,320)
        else:
            for x in (597,654):d.rounded_rectangle((x,160,x+31,251),9,ink)
            label(d,(640,346),"Recupera el aliento",66,ink,1000,"mm")
            label(d,(640,456),"Verás el próximo movimiento cuando queden 8 segundos",31,teal,1110,"mm")
    return im

def loop(key,m,sub,cam,sex,dest):
    vertical=key in shorts
    bg=backdrop(key,m,sub,cam)
    cmd=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','%dx%d'%bg.size,'-r','24','-i','-','-an','-c:v','libx264','-preset','veryfast','-threads','5','-bf','0','-crf','15','-pix_fmt','yuv420p',dest]
    with sp.Popen(cmd,stdin=sp.PIPE) as enc:
        for i in range(96):
            im=bg.copy()
            if vertical:
                show(im,m,sex,cam,i,488,1208,796,760)
            elif m:
                for s,cx in [('female',628),('male',1053)]:
                    show(im,m,s,cam,i,cx,563,398,420)
            enc.stdin.write(im.tobytes())
    assert enc.returncode==0

def compose(key):
    os.chdir(Path('/work')/key)
    cover(key)
    vertical=key in shorts
    blocks,words=json.loads(Path("timing.json").read_text())
    width,height=(1080,1920) if vertical else (1280,720)
    total=sum(b[1] for b in blocks)
    ass=[f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: A,DejaVu Sans,30,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"""]
    def line(t,end,x,y,msg,size,extra=""):
        ass.append(f"Dialogue: 0,{timecode(t)},{timecode(end)},A,,0,0,0,,{{\\pos({x},{y})\\fs{size}{extra}}}{msg}")
    files=[]
    for i,(t,dur,m,phase,sub) in enumerate(blocks):
        assert dur%4==0
        for offset in range(0,dur,4):
            cam=("B" if i in (1,3) else "A") if vertical else ("B" if (phase=="CALENTAMIENTO" and m=="step_touch") or (phase.startswith("VUELTA ") and (offset//12)%2 and t<840) else "A")
            if not vertical and m=="sit_stand":
                # The cue at +14 s explains hip travel from the side.
                cam="A" if cam=="B" else "B"
            sex="female" if i<2 else "male"
            filename=f"{key}_{i}_{cam}.mp4" if vertical else f"{m}_{cam}.mp4"
            if not Path(filename).exists():
                loop(key,m,sub,cam,sex,filename)
            files.append(f"file '{filename}'")
        if not vertical:
            line(t,t+dur,548,50,"DESCANSO   /   A CONTINUACIÓN" if phase=="A CONTINUACIÓN" else phase,33)
        end=t+dur+(8 if phase=="DESCANSO" else 0)
        for sec in range(t,t+dur):
            if not vertical:
                line(sec,sec+1,1000,63,mm(end-sec),49,"\\c&H72F8D0&" if end-sec>3 else "\\c&H5685FF&")
                line(sec,sec+1,1168,63,mm(total-sec),38)
            length=max(2,int(width*(sec+1)/total))
            line(sec,sec+1,0,389 if vertical else 96,f"m 0 0 l {length} 0 {length} 7 0 7",10,"\\an7\\p1\\c&H62FBD1&")
    for start,end,phrase in words:
        lines=textwrap.wrap(phrase,28 if vertical else 62)
        line(start,end,488 if vertical else 640,1497 if vertical else 656,r"\N".join(lines),47 if vertical else 32)
    Path('playlist.txt').write_text('\n'.join(files)+'\n')
    Path('layout.ass').write_text('\n'.join(ass)+'\n')
    sp.run(['ffmpeg','-nostdin','-v','error','-y','-f','concat','-safe','0','-i','playlist.txt','-vf','ass=layout.ass','-c:v','libx264','-preset','veryfast','-crf','17','-threads','7','-pix_fmt','yuv420p','-an','master.mp4'],check=True)
    print("Master",key,flush=True)

if __name__=="__main__":
    for key in sys.argv[1:]: compose(key)

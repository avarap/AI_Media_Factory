"""Compose the New Year series from original approved RGBA sequences."""
import json, subprocess as sp, textwrap, os, sys
from pathlib import Path
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont
from series import titles,groups,moves,shorts,plan
from longform.visual import _resolve_plate_dir
from factory.catalog import approved_moves

ink="#092930"
white="#fcfaf2"
lime="#d1fb62"
orange="#ff8556"
teal="#006f68"
palette={"piernas":lime,"brazos":orange}
def family(key):
    return "piernas" if key in ("piernas","silla","talones") else "brazos"

@lru_cache(None)
def font(size):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",size)

def label(d,xy,msg,size,fill,maxw,anchor="lm"):
    while font(size).getlength(msg)>maxw:
        size-=1
    d.text(xy,msg,font=font(size),anchor=anchor,fill=fill)

@lru_cache(None)
def plates(move,sex):
    assert move in approved_moves()
    p=_resolve_plate_dir(Path('/library'),move)/sex
    files=sorted(p.glob("*.png"))
    assert [int(f.stem) for f in files]==list(range(len(files)))
    assert len(files) in (25,37,48)
    boxes=[]
    for f in files:
        with Image.open(f) as im: boxes.append(im.getchannel("A").getbbox())
    return files, (min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes))

def pose(im,m,sex,k,x,base,w,h):
    files,box=plates(m,sex)
    n=round(k*(len(files)-1))
    with Image.open(files[n]) as raw:
        person=raw.convert("RGBA").crop(box)
    scale=min(w/person.width,h/person.height)
    person=person.resize((round(person.width*scale),round(person.height*scale)),Image.Resampling.LANCZOS)
    im.paste(person,(x-person.width//2,base-person.height),person)

def cover(key):
    group=family(key)
    accent=palette[group]
    im=Image.new("RGB",(1280,720),ink)
    d=ImageDraw.Draw(im)
    d.polygon([(776,0),(1280,0),(1280,720),(585,720)],fill=accent)
    d.rounded_rectangle((56,60,493,126),30,fill=accent)
    label(d,(274,92),"ENERO  /  01" if group=="piernas" else "ENERO  /  02",35,ink,404,"mm")
    top,bottom,m={
       "piernas":("PIERNAS","CON SILLA","sit_stand"),"brazos":("BRAZOS","EN CASA","hammer"),
       "silla":("EMPIEZA","CON SILLA","sit_stand"),"talones":("ACTIVA","GEMELOS","calf_raise"),
       "agarre":("CAMBIA","EL AGARRE","hammer"),"pared":("TRÍCEPS","EN PARED","wall_extension")
    }[key]
    label(d,(50,243),top,134,white,627)
    label(d,(50,386),bottom,108,accent,593)
    label(d,(59,526),"PRINCIPIANTES" if key in shorts else "15 MIN   •   NIVEL INICIAL",42,white,525)
    label(d,(61,650),"MUSCLE IN FRAMES",28,accent,480)
    d.ellipse((773,630,1200,679),fill="#156254" if group=="piernas" else "#ae4a30")
    pose(im,m,"female" if group=="piernas" else "male",.28 if m=="sit_stand" else .85,970,655,527,607)
    im.save("cover.jpg",quality=94)

def backdrop(key,m,sub,vertical):
    accent=palette[family(key)]
    if vertical:
        im=Image.new("RGB",(1080,1920),ink)
        d=ImageDraw.Draw(im)
        label(d,(76,176),"EMPIEZA EN ENERO    /    "+("01" if family(key)=="piernas" else "02"),37,accent,825)
        label(d,(73,294),shorts[key][0],94,white,861)
        d.rounded_rectangle((36,410,1044,1280),56,white)
        d.ellipse((312,1195,720,1243),fill="#dce3db")
        d.rounded_rectangle((70,1316,905,1396),38,accent)
        label(d,(487,1354),sub,45,ink,780,"mm")
        label(d,(72,1700),"MUSCLE IN FRAMES",30,accent,720)
    else:
        im=Image.new("RGB",(1280,720),white)
        d=ImageDraw.Draw(im)
        d.rectangle((0,0,1279,102),ink)
        d.rectangle((0,605,1279,719),ink)
        d.rounded_rectangle((26,23,208,74),23,accent)
        label(d,(117,49),"ENERO  /  01" if key=="piernas" else "ENERO  /  02",21,ink,164,"mm")
        label(d,(1124,26),"RESTANTE",14,accent,125)
        label(d,(960,26),"BLOQUE",14,accent,99)
        d.rounded_rectangle((29,144,416,560),32,fill="#e1ede5" if key=="piernas" else "#f5e7db")
        label(d,(53,186),"MUSCLE IN FRAMES",19,teal,330)
        label(d,(53,294),sub,38,ink,346)
        w=moves[m][1] if m in moves else "A tu ritmo"
        label(d,(54,363),w,25,teal,330)
        d.line((54,430,385,430),fill="#b5c5b9",width=2)
        label(d,(53,485),"SIN SALTOS" if key=="piernas" else "FUERZA EN CASA",23,ink,338)
        for cx in [652,1058]:
            d.ellipse((cx-102,552,cx+102,577),fill="#dce3db")
    return im

def loop(key,m,sub,sex,dest):
    vertical=key in shorts
    bg=backdrop(key,m,sub,vertical)
    cmd=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','%dx%d'%bg.size,'-r','24','-i','-','-an','-c:v','libx264','-preset','veryfast','-threads','5','-bf','0','-crf','15','-pix_fmt','yuv420p',dest]
    with sp.Popen(cmd,stdin=sp.PIPE) as enc:
        for i in range(96):
            k=i/96 if m=='shoulder_circles' else min(i,96-i)/48
            im=bg.copy()
            if vertical:
                pose(im,m,sex,k,514,1216,806,770)
            else:
                for s,cx in [('female',652),('male',1058)]:
                    pose(im,m,s,k,cx,563,388,422)
            enc.stdin.write(im.tobytes())
    assert enc.returncode==0

def timecode(t):
    m,s=divmod(round(100*t),6000)
    return f"0:{m:02}:{s//100:02}.{s%100:02}"

def mm(t):return f"{t//60:02}:{t%60:02}"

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
        sex='female' if (i<2)==(family(key)=='piernas') else 'male'
        filename=f"shot{i}.mp4" if vertical else m+".mp4"
        if not Path(filename).exists():
            loop(key,m,sub,sex,filename)
        assert not dur%4
        files.extend([f"file '{filename}'"]*(dur//4))
        if not vertical:
            labeltext=phase if phase!="DESCANSO" else "DESCANSO    /    A CONTINUACIÓN"
            line(t,t+dur,548,50,labeltext,35)
        for sec in range(t,t+dur):
            if not vertical:
                line(sec,sec+1,1000,63,mm(t+dur-sec),49,"\\c&H72F8D0&" if t+dur-sec>3 else "\\c&H5685FF&")
                line(sec,sec+1,1168,63,mm(total-sec),38)
            length=max(2,int(width*(sec+1)/total))
            line(sec,sec+1,0,389 if vertical else 96,f"m 0 0 l {length} 0 {length} 7 0 7",10,"\\an7\\p1\\c&H62FBD1&")
    for start,end,phrase in words:
        lines=textwrap.wrap(phrase,29 if vertical else 64)
        line(start,end,488 if vertical else 640,1531 if vertical else 660,r"\N".join(lines),49 if vertical else 33)
    Path('playlist.txt').write_text('\n'.join(files)+'\n')
    Path('layout.ass').write_text('\n'.join(ass)+'\n')
    sp.run(['ffmpeg','-nostdin','-v','error','-y','-f','concat','-safe','0','-i','playlist.txt','-vf','ass=layout.ass','-c:v','libx264','-preset','veryfast','-crf','17','-threads','7','-pix_fmt','yuv420p','-an','master.mp4'],check=True)
    print("Master",key,flush=True)

if __name__=="__main__":
    for key in sys.argv[1:]: compose(key)

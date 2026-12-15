"""Private V3 review masters. Run in an isolated GEEKOM container."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess as sp
import time
from PIL import Image, ImageDraw, ImageFont

from review10 import MOVES, verify
from compare_v3 import cycle

OUT = Path("screening")
SEXES = ("female", "male")
GREEN = "#112f34"
LIME = "#c8f287"
BG = "#faf9f2"
GROUPS = {
    "pecho":"Pecho", "espalda":"Espalda", "hombros":"Hombros", "biceps":"Bíceps",
    "triceps":"Tríceps", "piernas":"Piernas", "gluteos":"Glúteos", "core":"Core",
    "gemelos":"Gemelos", "movilidad":"Movilidad"
}
SPECIAL = {"leg_curl":"Isquiotibiales","ankle_rocks":"Gemelos","step_touch":"Glúteos",
           "hip_circles":"Core","thoracic_turn":"Core","breathing":"Pecho",
           "shoulder_circles":"Hombros","wall_slide":"Hombros","shoulder_tap":"Hombros"}
TEN = {m: (i, title) for i,(m,title,_) in enumerate(MOVES,1)}


def font(n):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", n)


def input_path(move):
    if move in ("squat","lateral","press"):
        return Path("/pilot",move), 36
    if move in ("wall","bridge","row"):
        return Path("/plates","rowfree" if move=="row" else move), 36
    for folder in sorted(Path(".").glob("fix*/full"), reverse=True):
        if (folder / move).is_dir():
            return folder / move, 24
    return Path("full",move), 24


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def encode(row, number, path):
    move = row["id"]
    root,half = input_path(move)
    circle = move in ("hip_circles","shoulder_circles")
    n = 48 if circle else half+1
    deadline=time.monotonic()+1200
    if half==24:
        while not all((root/s/f"{n-1:02}.png").exists() for s in SEXES):
            if time.monotonic()>deadline:
                raise TimeoutError(move)
            time.sleep(3)
    for sex in SEXES:
        folder=root/sex
        assert {p.stem for p in folder.glob("*.png")}=={f"{i:02}" for i in range(n)}, folder
        if half==24:
            assert (folder/"motion.blend").stat().st_size>0
    surface=Image.new("RGB",(1280,720),BG)
    pen=ImageDraw.Draw(surface)
    pen.rectangle((0,0,1280,83),fill=GREEN)
    pen.text((30,41),f"{number:02} / 60",font=font(22),fill=LIME,anchor="lm")
    size=32
    while font(size).getlength(row["es"])>823:
        size-=1
    pen.text((152,41),row["es"],font=font(size),fill="white",anchor="lm")
    focus=SPECIAL.get(move,GROUPS[row["grupo"]])
    pen.text((1245,41),focus,font=font(23),fill=LIME,anchor="rm")
    pen.line((640,110,640,650),fill="#d1d9cf",width=2)
    pen.text((32,690),"MUSCLE IN FRAMES",font=font(16),fill=GREEN,anchor="lm")
    pen.text((1248,690),"V3    /    REVISIÓN",font=font(16),fill=GREEN,anchor="rm")
    frames=[]
    fingerprints=[set(),set()]
    for i in range(n):
        page=surface.copy()
        for k,sex in enumerate(SEXES):
            source=root/sex/f"{i:02}.png"
            image=Image.open(source)
            assert image.mode=="RGBA"
            assert image.size==((576,576) if half==24 else (768,768))
            box=image.getchannel("A").getbbox()
            assert box and min(box[:2])>0 and max(box[2:])<image.width,(source,box)
            fingerprints[k].add(fingerprint(source))
            plate=image.resize((580,580),Image.Resampling.LANCZOS)
            page.paste(plate,(30+k*640,88),plate)
        frames.append(page)
    assert all(len(group)>5 for group in fingerprints)
    if move == "iso_curl":
        indices = cycle(False, isometric=True)
    else:
        indices=list(range(n)) if circle else list(range(half+1))+list(range(half-1,0,-1))
        indices*=2
    process=sp.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720",
                      "-r","24","-i","-","-c:v","libx264","-threads","3","-pix_fmt","yuv420p",
                      "-crf","17","-movflags","+faststart",str(path)],stdin=sp.PIPE)
    for idx,i in enumerate(indices):
        page=frames[i].copy()
        pen=ImageDraw.Draw(page)
        pen.rounded_rectangle((310,687,970,694),radius=3,fill="#dbe0d9")
        pen.rounded_rectangle((310,687,310+660*(idx+1)/len(indices),694),radius=3,fill="#178a79")
        process.stdin.write(page.tobytes())
    process.stdin.close()
    assert process.wait()==0
    return len(indices)


def combine(name, clips):
    listing=OUT/(name+".txt")
    listing.write_text("".join(f"file '{p.name}'\n" for p,_ in clips))
    target=OUT/(name+".mp4")
    sp.run(["ffmpeg","-v","error","-y","-f","concat","-i",str(listing),"-c","copy",
            "-movflags","+faststart",str(target)],check=True)
    verify(target,sum(count for _,count in clips))


def main():
    OUT.mkdir(exist_ok=True)
    with open("motion_catalog.csv", encoding="utf-8-sig") as file:
        # This historical montage covers only the original sixty movements.
        rows=list(csv.DictReader(file))[:60]
    assert len(rows)==len({r["id"] for r in rows})==60
    clips=[]
    overview=Image.new("RGB",(1600,12*188),BG)
    for index,row in enumerate(rows,1):
        m=row["id"]
        target=OUT/f"{index:02}-{m}.mp4"
        count=156 if m=="march" else 144 if m in TEN or row["placas_activas"] else 96
        if not target.exists() or input_path(m)[0].parts[0].startswith("fix"):
            if m in TEN:
                src=Path("/ten/review")/f"{TEN[m][0]:02}-{m}.mp4"
                # Replace only the original batch number in the header.
                sp.run(["ffmpeg","-v","error","-y","-i",str(src),"-vf",
                        "drawbox=x=0:y=0:w=150:h=82:color=0x102f33:t=fill,"
                        "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
                        f"text='{index:02} / 60':fontsize=22:fontcolor=0xc8f287:x=30:y=31",
                        "-threads","3","-crf","16","-pix_fmt","yuv420p","-movflags","+faststart",str(target)],check=True)
            else:
                assert encode(row,index,target)==count
        verify(target,count)
        clips.append((target,count))
        print(index,m,count,flush=True)
        frame=13 if m=="march" else 36 if count==144 else 24
        rgb=sp.check_output(["ffmpeg","-v","error","-ss",str(frame/24),"-i",str(target),
             "-frames:v","1","-vf","crop=1280:576:0:88,scale=320:144","-pix_fmt","rgb24","-f","rawvideo","-"])
        x=(index-1)%5*320
        y=(index-1)//5*188
        overview.paste(Image.frombytes("RGB",(320,144),rgb),(x,y+34))
        d=ImageDraw.Draw(overview)
        d.rectangle((x,y,x+319,y+33),fill=GREEN)
        label=f"{index:02}  "+row["es"]
        size=15
        while font(size).getlength(label)>303:
            size-=1
        d.text((x+10,y+16),label,font=font(size),fill="white",anchor="lm")
    overview.save(OUT/"poses.jpg",quality=95)
    for i,g in enumerate(GROUPS,1):
        combine(f"grupo-{i:02}-{g}",[c for c,row in zip(clips,rows) if row["grupo"]==g])
    combine("V3-60",clips)
    print("verified",len(clips),sum(n for _,n in clips),flush=True)


if __name__=="__main__":
    main()

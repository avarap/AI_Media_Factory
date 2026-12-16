"""Mux, decode and fingerprint each private review package."""
import os, json, shutil, subprocess as sp, hashlib, sys
import numpy as np
from pathlib import Path
from series import titles,shorts,groups,moves
from picture import family
from longform import library

def run(*a):
    return sp.check_output(list(a),text=True)
def stream_hash(f):
    return run('ffmpeg','-nostdin','-v','error','-i',f,'-map','0:v','-c','copy','-f','hash','-hash','sha256','-').strip()

def check_voice(file, cues):
    """Detect missing or shifted narration in the final mix, not intelligibility."""
    def mono(path):
        data = sp.check_output(['ffmpeg','-nostdin','-v','error','-i',str(path),
                                '-vn','-ar','12000','-ac','1','-f','f32le','-'])
        return np.frombuffer(data,dtype='<f4')
    mix, voice = mono(file), mono('voice.wav')
    scores = []
    for start, end, _ in cues:
        window = slice(int(start*12000),int(end*12000))
        value = float(np.corrcoef(mix[window],voice[window])[0,1])
        if not np.isfinite(value) or value < .45:
            raise ValueError(f"Review voice at {start}s in {file}")
        scores.append(value)
    return min(scores)

def package(key):
    os.chdir(Path('/work')/key)
    vertical=key in shorts
    length=32 if vertical else 900
    folder=Path("package")
    folder.mkdir(exist_ok=True)
    file=folder/(key+'.mp4')
    levels=json.loads(Path('levels.json').read_text())
    run('ffmpeg','-nostdin','-y','-v','error','-i','master.mp4','-i','mix.m4a','-map','0:v','-map','1:a','-c','copy','-movflags','+faststart',file)
    info=json.loads(run('ffprobe','-v','error','-show_streams','-of','json',file))
    v,a=info['streams']
    assert [v['width'],v['height']]==([1080,1920] if vertical else [1280,720])
    assert v['codec_name']=='h264' and a['codec_name']=='aac' and v['pix_fmt']=='yuv420p'
    assert int(v['nb_frames'])==24*length and all(abs(float(s['duration'])-length)<.06 for s in [v,a])
    assert stream_hash('master.mp4')==stream_hash(file)
    run('ffmpeg','-nostdin','-v','error','-xerror','-i',file,'-f','null','-')
    blocks,cues=json.loads(Path('timing.json').read_text())
    assert all(t<e<=(cues[i+1][0] if i+1<len(cues) else length) for i,(t,e,w) in enumerate(cues))
    for src,dst in [('voice.srt',key+'.es.srt'),('cover.jpg',key+'.jpg')]:
        shutil.copy2(src,folder/dst)
    if vertical:
        desc=shorts[key][3][0]+'\n\nEn la serie Empieza en enero encontrarás la rutina de '+family(key)+' de 15 minutos. Sigue tu ritmo y detente si sientes dolor o mareo.\n\n#Shorts #EntrenamientoEnCasa'
    else:
        intro="Una silla firme sin ruedas y espacio para moverte. Practicamos sentarnos y levantarnos, talones de pie, sentadilla y talones en silla." if key=='piernas' else "Prepara una pared y dos mancuernas ligeras. Hacemos curl martillo, tríceps en la pared, curl de bíceps y extensión posterior. Puedes ensayar sin peso."
        desc=("¿Tu propósito de Año Nuevo es ponerte en forma? Empieza con una vuelta de cuatro minutos y decide si quieres seguir.\n\n"+intro+
              "\n\nTres vueltas de cuatro ejercicios con 36 segundos de trabajo y 24 de descanso. Amplía el calentamiento o las pausas si lo necesitas. Detente si notas dolor o mareo.\n\n00:00 Los cuatro ejercicios\n00:32 Calentamiento\n02:00 Primera vuelta\n06:00 Segunda vuelta\n10:00 Tercera vuelta\n14:00 Vuelta a la calma\n\n#EntrenamientoEnCasa #Principiantes #AñoNuevo")
    desc+="\n\nMuscle In Frames · Animación 3D original V3. El resaltado muscular es ilustrativo.\nVoz sintética en español con Kokoro. Música original de Muscle In Frames · Enero "+str(levels['bpm'])+"."
    (folder/'description.txt').write_text(titles[key]+'\n\n'+desc)
    info=dict(state='DRAFT',privacy='private',title=titles[key],description=desc,language='es',duration=length,caption_count=len(cues),levels=levels,
              voice="Kokoro-82M ef_dora",audio_inputs={k:h for k,h in library.FILES.items() if not k.endswith("mp3")},
              music_sha256=library.digest(Path("beat.wav")),composition="sound.py",moves=sorted({b[2] for b in blocks}),
              checksums={p.name:library.digest(p) for p in folder.iterdir() if p.name!='manifest.json'})
    info['minimum_voice_correlation'] = check_voice(file,cues)
    (folder/'manifest.json').write_text(json.dumps(info,ensure_ascii=False,indent=2))
    print(key,length,levels,file.stat().st_size,flush=True)

if __name__=="__main__":
    for key in sys.argv[1:]:package(key)

"""Mux, decode and fingerprint each private review package."""
import os, json, shutil, subprocess as sp, hashlib, sys
import numpy as np
from pathlib import Path
from program import titles,shorts,moves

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
    length=28 if vertical else 900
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
        desc=shorts[key][2][0]+" "+shorts[key][2][1]+"\n\nPrueba este movimiento a tu ritmo. Si aparece dolor o mareo, detente. Serie Desde cero · Muscle In Frames.\n\n#Shorts #EntrenamientoEnCasa"
    else:
        desc=("Entrena todo el cuerpo en casa sin saltos, sin mancuernas y sin bajar al suelo. Prepara una silla estable sin ruedas contra la pared, una encimera fija y espacio para dar pasos a ambos lados.\n\n"
              "Tres vueltas con cuatro ejercicios. Practica 36 segundos, descansa 24 y observa la siguiente demostración en los últimos 8 segundos. Haz solo la primera vuelta si lo prefieres y pasa al minuto 14. Amplía el calentamiento o los descansos si lo necesitas. Para ante dolor o mareo.\n\n"
              "00:00 Los cuatro movimientos\n00:32 Calentamiento\n02:00 Primera vuelta\n06:00 Segunda vuelta\n10:00 Tercera vuelta\n14:00 Vuelta a la calma\n\n#FullBody #Principiantes #EnCasa")
    desc+="\n\nAnimación 3D original V3 · Dos cámaras. Resaltado muscular ilustrativo. Voz sintética en español con Kokoro. Música original de Muscle In Frames · Desde cero "+str(levels["bpm"])+" BPM."
    (folder/'description.txt').write_text(titles[key]+'\n\n'+desc)
    info=dict(state='DRAFT',privacy='private',title=titles[key],description=desc,language='es',duration=length,caption_count=len(cues),levels=levels,
              voice="Kokoro-82M ef_dora",audio_inputs={k:h for k,h in library.FILES.items() if not k.endswith("mp3")},
              music_sha256=library.digest(Path("beat.wav")),composition="mix.py",moves=sorted({b[2] for b in blocks if b[2]}),
              checksums={p.name:library.digest(p) for p in folder.iterdir() if p.name!='manifest.json'})
    info['minimum_voice_correlation'] = check_voice(file,cues)
    (folder/'manifest.json').write_text(json.dumps(info,ensure_ascii=False,indent=2))
    print(key,length,levels,file.stat().st_size,flush=True)

if __name__=="__main__":
    for key in sys.argv[1:]:package(key)

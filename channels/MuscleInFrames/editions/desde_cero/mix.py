"""Instrumental original, señales de tiempo y mezcla de las sesiones de enero."""
from pathlib import Path
import json, os, sys, subprocess as sp, wave
import numpy as np
from program import shorts

R=24000
tau=2*np.pi
def write(name,a):
    with wave.open(name+'.wav','wb') as w:
        w.setparams((1,2,R,0,'NONE',''))
        w.writeframes((np.clip(a,-1,1)*31900).astype('<i2').tobytes())

def score(key):
    blocks,words=json.loads(Path("timing.json").read_text())
    dur=sum(b[1] for b in blocks)
    lower=key in ('bajada','pausa')
    tempo=128 if lower else 132
    beat=60/tempo
    rng=np.random.default_rng(128 if lower else 132)
    song=np.zeros(dur*R,dtype='float32')
    timer=np.zeros_like(song)
    def hit(t,d,fn,out=song):
        start=round(t*R)
        end=min(len(out),start+round(d*R))
        if end<=start:return
        x=np.arange(end-start)/R
        out[start:end]+=fn(x)*np.minimum(1,(end-start-np.arange(len(x)))/140)
    def perc(t,level):
        hit(t,.41,lambda x:level*np.tanh(1.48*np.sin(tau*(51*x+3.45*(1-np.exp(-53*x))))*np.exp(-8.8*x)))
        hit(t,.025,lambda x:level*.18*rng.normal(size=len(x))*np.exp(-200*x))
    def hat(t,d,level):
        hit(t,d,lambda x:level*np.diff(rng.normal(size=len(x)+1))*np.exp(-4.6*x/d))
    def pluck(t,note,lvl):
        f=440*2**((note-69)/12)
        hit(t,.36,lambda x:lvl*(np.sin(tau*f*x)+.35*np.sin(tau*f*2.005*x)+.15*np.sin(tau*f*3*x))*np.minimum(1,270*x)*np.exp(-10*x))
    shift={'bajada':0,'pausa':8,'cruce':16,'apoyo':24}.get(key,0)
    roots=[33,29,36,31] if lower else [32,28,35,30]
    for i in range(int(dur/beat)+1):
        t=i*beat
        part=next((b[3] for b in blocks if b[0]<=t<b[0]+b[1]),'')
        work=key in shorts or part.startswith('VUELTA ')
        cool=t>=840
        bar=(i+shift)//4
        root=roots[bar%4]
        f=440*2**((root-69)/12)
        if i%4==0:
            minor=(bar%4 in ([0] if lower else [0,3]))
            chord=[f*4,f*4*2**((3 if minor else 4)/12),f*6,f*8]
            hit(t,beat*4,lambda x:.052*sum(np.sin(tau*v*x)+.45*np.sin(tau*v*1.003*x) for v in chord)*np.sin(np.pi*x/(4*beat))**.45*(.24+.76*np.minimum(1,(x%beat)*5)))
        if cool:
            if i%2==0:pluck(t,root+24+(7 if i%4 else 0),.18)
            continue
        if work or i%2==0:perc(t,.83 if work else .57)
        if i%2==1:
            for j in (0,.011,.022):
                hit(t+j,.15,lambda x:.127*rng.normal(size=len(x))*np.exp(-23*x))
            hit(t,.18,lambda x:.17*np.sin(tau*184*x)*np.exp(-24*x))
        hat(t+beat/2,.132,.102 if work else .07)
        if work:
            for v in (.25,.75):hat(t+v*beat,.05,.039)
        hit(t+beat*.38,beat*.61,lambda x:(.42 if work else .29)*np.tanh(1.9*np.sin(tau*f*x)+.47*np.sin(tau*2*f*x)+.23*np.sin(tau*3*f*x))*np.minimum(1,x*130)*np.exp(-3.9*x))
        if i%4 in (0,2) or (work and i%4==3):
            motif=[0,7,12,7,3,7,12,14] if lower else [7,12,7,3,0,7,10,7]
            pluck(t+beat*(.75 if i%4==3 else .5),roots[0]+24+motif[((i+shift)//2+bar//4)%8],.20 if work else .11)
        if i%32==31 and work:
            for j in range(3):hat(t+beat*(.625+j*.125),.042,.095)
    if key not in shorts:
        for t,_,_,_,_ in blocks:
            if 120<=t<=840 and (t-120)%60 in (0,36):
                for j in (3,2,1,0):
                    hit(t-j,.17,lambda x:.17*np.sin(tau*(720 if j else 1040)*x)*np.sin(np.pi*x/.17)**2,timer)
    song=np.tanh(song*1.28)
    song[-R*2:]*=np.linspace(1,0,R*2)
    write('beat',song)
    write('timer',timer)
    duck=np.ones_like(song)
    for t,end,_ in words:
        lo,hi=int(t*R),int(end*R)
        a,b=max(0,lo-R//5),min(len(song),hi+R//2)
        duck[a:lo]=np.minimum(duck[a:lo],np.linspace(1,.48,lo-a))
        duck[lo:hi]=.48
        duck[hi:b]=np.minimum(duck[hi:b],np.linspace(.48,1,b-hi))
    write('music',song*duck)
    return tempo

def measure(filename):
    r=sp.run(['ffmpeg','-nostdin','-hide_banner','-nostats','-i',filename,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True,check=True)
    s=r.stderr.split('Summary:')[-1]
    return float(s.split('I:')[1].split()[0]),float(s.split('Peak:')[1].split()[0])

def mix(key):
    os.chdir(Path('/work')/key)
    tempo=score(key)
    run=lambda *a:sp.run(['ffmpeg','-hide_banner','-nostdin','-loglevel','error','-y',*a],check=True)
    run('-i','voice.wav','-i','music.wav','-i','timer.wav','-filter_complex',
        '[0:a]highpass=f=85,acompressor=threshold=0.075:ratio=3:attack=6:release=100:makeup=2.8[v];[1:a]volume=0.36[m];[v][m][2:a]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.83:latency=1:level=0[a]',
        '-map','[a]','-ac','2','-ar','48000','-c:a','pcm_s16le','premix.wav')
    loud,peak=measure('premix.wav')
    gain=-15.7-loud
    run('-i','premix.wav','-af',f'volume={gain}dB,alimiter=limit=0.78:attack=5:release=100:latency=1:level=0','-c:a','aac','-b:a','192k','mix.m4a')
    loud,peak=measure('mix.m4a')
    print(key,tempo,loud,peak,flush=True)
    assert -18<loud<-13 and peak<=-1
    Path("levels.json").write_text(json.dumps(dict(bpm=tempo,lufs=loud,true_peak=peak)))
if __name__=="__main__":
    for key in sys.argv[1:]:mix(key)

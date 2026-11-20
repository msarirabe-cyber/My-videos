"""synthesised sound effects + music-box bed, mixed under the voice -> work/audio/mix.wav"""
import numpy as np, json, os, subprocess
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
SR=48000; DUR=50.1
ROOT='/home/user/My-videos/hijack_work'; os.makedirs(ROOT+'/work/audio',exist_ok=True)
rng=np.random.default_rng(3)
N=int(DUR*SR); sfx=np.zeros(N); mus=np.zeros(N)
T=lambda t:int(t*SR)
def bp(x,lo,hi,o=4): return sosfilt(butter(o,[lo,hi],btype='band',fs=SR,output='sos'),x)
def lp(x,f,o=4): return sosfilt(butter(o,f,btype='low',fs=SR,output='sos'),x)
def hp(x,f,o=4): return sosfilt(butter(o,f,btype='high',fs=SR,output='sos'),x)
def env(n,a=0.01,r=0.05):
    e=np.ones(n); na=max(1,int(a*SR)); nr=max(1,int(r*SR))
    e[:na]=np.linspace(0,1,na); e[-nr:]*=np.linspace(1,0,nr); return e
def put(buf,t,x,g):
    i=T(t); x=x[:max(0,len(buf)-i)]; buf[i:i+len(x)]+=x*g
def db(d): return 10**(d/20)
# whoosh (opening dive)
n=T(1.7); w=rng.standard_normal(n); out=np.zeros(n)
for k in range(0,n,2400):
    f=300+2200*np.sin(np.pi*k/n)**2; seg=bp(w[k:k+2400+4000],f*0.6,f*1.4,2)[:2400]; out[k:k+len(seg)]=seg
put(sfx,0.0,out*np.sin(np.pi*np.linspace(0,1,n))**1.5,db(-14))
# TV sports crowd (band-limited like a TV speaker)
def crowd(d):
    n=T(d); x=bp(rng.standard_normal(n),350,3200)
    mod=1+0.35*np.sin(2*np.pi*0.7*np.arange(n)/SR)+0.2*lp(rng.standard_normal(n),3)*20
    return x*mod*env(n,0.05,0.05)
put(sfx,0.0,crowd(3.32),db(-24)); put(sfx,14.2,crowd(0.9),db(-24))
# static cut-outs
def static(d): n=T(d); return hp(rng.standard_normal(n),900)*env(n,0.002,0.02)
for t,d in ((3.30,0.17),(5.20,0.08),(5.38,0.06),(14.08,0.12),(17.85,0.15),(29.80,0.14),(45.55,0.10),(46.55,0.12)):
    put(sfx,t,static(d),db(-12))
# low eerie buzzing hum while he is on screen
def hum(d):
    n=T(d); tt=np.arange(n)/SR
    x=sum(np.sin(2*np.pi*f*tt+np.sin(2*np.pi*0.3*tt)*k)/(i+1) for i,(f,k) in enumerate(((58,0.3),(117,0.6),(176,0.9),(233,1.2))))
    x=x*(0.75+0.25*np.sin(2*np.pi*5.5*tt))+0.08*bp(rng.standard_normal(n),2000,6000)
    return np.tanh(x*1.5)*env(n,0.3,0.3)
put(sfx,5.24,hum(8.84),db(-25)); put(sfx,18.0,hum(11.8),db(-25)); put(sfx,45.6,hum(1.0),db(-25))
# ticking clock: normal then fast
def tick(): n=T(0.025); return bp(rng.standard_normal(n),2500,7000)*np.exp(-np.arange(n)/SR*250)
for t in np.arange(11.0,12.26,1.0): put(sfx,t,tick(),db(-14))
for t in np.arange(12.26,14.45,1/12): put(sfx,t,tick(),db(-14))
# crickets
def crickets(d):
    n=T(d); tt=np.arange(n)/SR
    ch=np.sin(2*np.pi*4300*tt)*(np.sin(2*np.pi*28*tt)>0.2)*(np.sin(2*np.pi*1.6*tt)>0)
    ch2=np.sin(2*np.pi*4700*tt)*(np.sin(2*np.pi*31*tt+1)>0.2)*(np.sin(2*np.pi*1.3*tt+2)>0)
    return (ch+ch2*0.7)*env(n,0.4,0.4)
put(sfx,15.0,crickets(3.1),db(-30)); put(sfx,38.5,crickets(3.3),db(-30))
# distorted laughter and humming under the voice (F), low
def laugh(d):
    n=T(d); tt=np.arange(n)/SR; f0=170+30*np.sin(2*np.pi*0.8*tt)
    ph=2*np.cumsum(np.pi*f0/SR); src=np.sign(np.sin(ph))
    gate=(np.sin(2*np.pi*4.5*tt)>0).astype(float); gate=lp(gate,30)
    return np.tanh(bp(src,300,2500)*gate*3)*env(n,0.05,0.2)
put(sfx,21.95,laugh(0.9),db(-26))
def humming(d,notes):
    n=T(d); tt=np.arange(n)/SR; seg=n//len(notes); f=np.repeat(notes,seg); f=np.pad(f,(0,n-len(f)),'edge')
    f=f*(1+0.01*np.sin(2*np.pi*6*tt)); ph=2*np.pi*np.cumsum(f)/SR
    x=np.sin(ph)+0.5*np.sin(2*ph)+0.3*np.sin(3*ph)
    return np.tanh(bp(x,150,2000)*2.5)*(0.8+0.2*np.sin(2*np.pi*7*tt))*env(n,0.1,0.2)
put(sfx,23.8,humming(2.0,[392,440,392,330,392,523,494,392]),db(-27))
put(sfx,22.7,humming(0.9,[220,233,208,220]),db(-30))
# three cartoon thwacks
def thwack():
    n=T(0.18); tt=np.arange(n)/SR
    return (bp(rng.standard_normal(n),800,5000)*np.exp(-tt*45)+np.sin(2*np.pi*(260-500*tt)*tt)*np.exp(-tt*30))
for t in (27.78,28.06,28.36): put(sfx,t,thwack(),db(-9))
# CRT power-off "pwoo"
n=T(0.6); tt=np.arange(n)/SR; put(sfx,29.84,np.sin(2*np.pi*(900*np.exp(-tt*6))*tt)*np.exp(-tt*4),db(-16))
# VCR clunk
n=T(0.25); tt=np.arange(n)/SR; put(sfx,32.05,(lp(rng.standard_normal(n),600)*np.exp(-tt*25)*3+np.sin(2*np.pi*90*tt)*np.exp(-tt*20)),db(-12))
# phone keyboard taps
for t in np.arange(43.8,45.2,0.13)+rng.uniform(0,0.05,11): 
    m=T(0.012); put(sfx,t,bp(rng.standard_normal(m),3000,9000)*np.exp(-np.arange(m)/SR*400),db(-20))
# music box bed: playful-creepy minor melody, bell partials
mel=[69,72,76,75,72,69,68,71, 69,72,76,79,77,76,75,72]
beat=0.42; t=0.25
def bell(f,d=1.4):
    n=T(d); tt=np.arange(n)/SR
    return sum(a*np.sin(2*np.pi*f*m*tt)*np.exp(-tt*k) for a,m,k in ((1,1,3),(0.4,2.76,6),(0.2,5.4,10)))
while t<DUR-1.2:
    for k,m in enumerate(mel):
        if t>DUR-1.2: break
        f=440*2**((m-69)/12)*(1+0.003*np.sin(t)); put(mus,t,bell(f),0.18)
        if k%4==0: put(mus,t,bell(f/2,2.0),0.10)
        t+=beat
mus*=np.clip(np.linspace(0,1,N)*8,0,1)
# write stems
for name,buf in (('sfx',sfx),('music',mus)):
    wavfile.write(f'{ROOT}/work/audio/{name}.wav',SR,(np.clip(buf,-1,1)*32767*0.9).astype(np.int16))

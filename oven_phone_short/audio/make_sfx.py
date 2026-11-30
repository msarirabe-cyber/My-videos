"""Synthesize all SFX for oven_phone_short (numpy only) and mix with the voice. Run from repo root."""
import numpy as np, subprocess, wave, os
SR=48000; DUR=17.20; N=int(SR*DUR)
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
rng=np.random.default_rng(7)

def write(p,x):
    x=np.clip(x,-1,1); w=wave.open(p,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((x*32767).astype('<i2').tobytes()); w.close()
def read(p):
    w=wave.open(p); d=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float)/32768; return d
def noise(n): return rng.standard_normal(n)
def filt(x,lo=None,hi=None):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/SR); m=np.ones_like(f)
    if lo: m*=1/(1+(lo/np.maximum(f,1))**4)
    if hi: m*=1/(1+(f/hi)**4)
    return np.fft.irfft(X*m,len(x))
def t_(d): return np.arange(int(SR*d))/SR
def env(d,a=0.005,tau=0.1):
    t=t_(d); return np.minimum(t/a,1)*np.exp(-t/tau)
def adsr(d,a,r):
    t=t_(d); return np.minimum(t/a,1)*np.minimum((d-t)/r,1)
def interp_env(d,pts):
    t=t_(d); return np.interp(t,[p[0] for p in pts],[p[1] for p in pts])
out=np.zeros(N); exb=np.zeros(N)
events=[]
def put(t,x,g=1.0,name=None):
    i=int(t*SR); x=x*g; e=min(N,i+len(x))
    if e>i: out[i:e]+=x[:e-i]
    if name: events.append((t,name))
def S(*a):
    n=max(len(x) for x in a); y=np.zeros(n)
    for x in a: y[:len(x)]+=x
    return y
def peak(x): return x/np.max(np.abs(x))

def click(f=2500,d=0.02,tau=0.004):
    return filt(noise(int(SR*d)),lo=f*0.5,hi=f*2)*env(d,0.0005,tau)*3
def thud(f=80,d=0.3,tau=0.07):
    t=t_(d); return np.sin(2*np.pi*(f+f*1.5*np.exp(-t/0.02))*t)*env(d,0.001,tau)
def reverb(x,rt=0.35,mix=0.25):
    n=int(SR*rt); ir=noise(n)*np.exp(-np.arange(n)/(n/5)); ir=filt(ir,hi=4000)
    ir[0]=0; y=np.fft.irfft(np.fft.rfft(x,len(x)+n)*np.fft.rfft(ir,len(x)+n),len(x)+n)[:len(x)]
    return x+mix*y*np.max(np.abs(x))/(np.max(np.abs(y))+1e-9)

# ---- bathroom (0-3.05) built in its own buffer for reverb
bath=np.zeros(N)
def bput(t,x,g=1.0,name=None):
    global out
    tmp=out; out=bath; put(t,x,g); out=tmp
    if name: events.append((t,name))
d=0.5; ph=filt(noise(int(SR*d)),lo=500,hi=3000)*interp_env(d,[(0,0),(0.12,1),(0.5,0)])
t=t_(d); ph=ph*0.6+0.4*np.sin(2*np.pi*np.cumsum(900-600*t/d)/SR)*interp_env(d,[(0,0),(0.1,.6),(0.5,0)])
bput(0.73,ph,0.5,"phone release whoosh 0.73")
d=1.0; sp=filt(noise(int(SR*d)),lo=200,hi=6000)*env(d,0.004,0.12)*1.0+thud(110,d,0.08)*0.8
bput(1.13,sp,0.9,"toilet SPLASH 1.13")
d=0.5; sp2=filt(noise(int(SR*d)),lo=300,hi=3000)*env(d,0.02,0.15)
bput(1.0+0.0,np.zeros(1),0)  # no-op
bput(1.3,sp2*0,0)
# slosh 1.3-1.8: amplitude-modulated low noise
d=0.5; t=t_(d); sl=filt(noise(int(SR*d)),lo=150,hi=1200)*(0.5+0.5*np.sin(2*np.pi*5*t))*adsr(d,0.05,0.2)
bput(1.2,sl,0.45,"water slosh 1.2-1.7")
# drips / trickle 2.2-3.0
d=0.8; t=t_(d); tr=filt(noise(int(SR*d)),lo=1500,hi=7000)*(0.4+0.6*(rng.random(int(SR*d)//400+2).repeat(400)[:len(t)]))*adsr(d,0.1,0.3)
bput(2.2,tr,0.12,"water trickle 2.2-3.0")
for tt,f in [(2.35,1800),(2.62,2300),(2.9,1600)]:
    dd=0.12; t=t_(dd); bput(tt,np.sin(2*np.pi*(f+f*3*t)*t)*env(dd,0.001,0.03),0.18,"drip %.2f"%tt)
bath=reverb(bath,0.5,0.35)
bath*=np.interp(np.arange(N)/SR,[0,3.0,3.3,17.2],[1,1,0,0])
out+=bath

# ---- laptop typing 3.2-5.0
tt=3.2
while tt<5.0:
    f=rng.uniform(1800,3200); put(tt,click(f,0.025,0.006)*rng.uniform(0.5,1),0.3); put(tt,thud(rng.uniform(180,260),0.04,0.01),0.09); tt+=rng.uniform(0.07,0.18) if rng.random()>0.12 else rng.uniform(0.25,0.4)
events.append((3.2,"laptop typing 3.2-5.0 (~8/s)"))
# UI pop 5.40, click 5.95
dd=0.15; t=t_(dd); put(5.40,np.sin(2*np.pi*(500+700*np.exp(-t/0.03))*t)*env(dd,0.002,0.04),0.5,"UI pop 5.40")
put(5.95,click(3500,0.03,0.005),0.6,"subscribe click 5.95")
put(5.95,thud(300,0.05,0.01),0.2)

# ---- kitchen hum bed 6.47-17.2
d=17.2-6.47; t=t_(d); hum=(np.sin(2*np.pi*50*t)+0.5*np.sin(2*np.pi*100*t)+0.2*np.sin(2*np.pi*150*t))*0.5+filt(noise(len(t)),lo=40,hi=200)*0.6
put(6.47,hum*adsr(d,0.5,0.01),0.05,"fridge hum bed 6.47-17.2")
# rice bag rustle 6.5-6.8, pour 6.7-7.6
d=0.3; r=filt(noise(int(SR*d)),lo=2000,hi=9000)*(rng.random(int(SR*d)//300+2).repeat(300)[:int(SR*d)])*adsr(d,0.03,0.1)
put(6.5,r,0.35,"rice bag rustle 6.5-6.8")
d=0.9; n=int(SR*d); p=filt(noise(n),lo=3000,hi=10000)*adsr(d,0.08,0.25)
rat=np.zeros(n)
for _ in range(220):
    i=rng.integers(0,n-300); rat[i:i+250]+=filt(noise(250),lo=1500,hi=6000)*np.exp(-np.arange(250)/40)*rng.uniform(.3,1)
put(6.7,p*0.35+rat*0.5*adsr(d,0.1,0.25),0.4,"rice pour 6.7-7.6")
put(7.8,filt(noise(int(SR*0.18)),lo=300,hi=3000)*env(0.18,0.005,0.05),0.5,"phone into rice crunch 7.8")
put(7.8,thud(90,0.15,0.04),0.3)
# finger taps
for tt in [8.6,8.85,9.1,9.35,9.6]:
    put(tt,S(thud(180,0.08,0.015)*0.8,click(1500,0.02,0.004)*0.3),0.55,"finger tap %.2f"%tt)
# footsteps 10.0-10.5
for tt in [10.0,10.22,10.45]:
    put(tt,S(thud(70,0.15,0.04)*0.8,filt(noise(int(SR*0.06)),hi=1500)*env(0.06,0.002,0.02)),0.5,"footstep %.2f"%tt)
# oven door open creak + clunk 10.8
d=0.7; t=t_(d); fr=300+250*np.sin(2*np.pi*3*t)+200*t/d
cr=(np.sign(np.sin(2*np.pi*np.cumsum(fr)/SR))*0.3)*(0.6+0.4*np.sin(2*np.pi*23*t))
cr=filt(cr+filt(noise(len(t)),lo=800,hi=3000)*0.3,lo=200,hi=2500)*adsr(d,0.05,0.2)
put(11.23,cr,0.35,"oven door open creak+clunk 11.23")
put(11.5-0.0-0.0,np.zeros(1))
put(11.23+0.65,S(thud(120,0.2,0.05)*0.7,click(900,0.04,0.01)),0.7)
def metal_tick(f=3200):
    d=0.35; t=t_(d); return (np.sin(2*np.pi*f*t)+0.6*np.sin(2*np.pi*f*2.76*t)+0.4*np.sin(2*np.pi*f*5.4*t))*env(d,0.0005,0.06)*0.5
put(11.87,metal_tick(),0.45,"phone on metal rack clink 11.87")
put(12.53,S(thud(100,0.25,0.06)*0.8,click(800,0.05,0.012),metal_tick(1500)*0.2),0.8,"oven door close clunk 12.53")
put(12.55,click(1200,0.03,0.008),0.6,"oven knob click 12.55")
for tt in [12.60,12.74]:
    dd=0.1; t=t_(dd); put(tt,np.sin(2*np.pi*2400*t)*adsr(dd,0.005,0.01),0.35,"oven beep %.2f"%tt)
# oven fan/heat hum 12.3-13.9 rising
d=1.3; t=t_(d); f0=90+90*(t/d)**1.5
fan=np.sin(2*np.pi*np.cumsum(f0)/SR)*0.5+filt(noise(len(t)),lo=100,hi=1200)*0.5*(0.5+t/d)
put(12.60,fan*interp_env(d,[(0,0),(0.3,0.3),(d,1)]),0.2,"oven on beep + element hum 12.60-13.9 rising")
d=0.6; n=int(SR*d); sz=filt(noise(n),lo=3000,hi=12000)*interp_env(d,[(0,0),(d,1)])
cr=np.zeros(n)
for _ in range(160):
    i=int(rng.random()**0.5*(n-200)); cr[i:i+120]+=rng.uniform(.3,1)*np.exp(-np.arange(120)/20)*rng.choice([-1,1])
put(13.3,sz*0.35+filt(cr,lo=1500)*0.8,0.4,"sizzle/crackle build 13.3-13.9")
# EXPLOSION 13.95
d=1.2; t=t_(d); bn=filt(noise(len(t)),lo=60,hi=8000)*env(d,0.001,0.09)
boom=np.sin(2*np.pi*(45+90*np.exp(-t/0.08))*t)*env(d,0.002,0.3)
pop=filt(noise(int(SR*0.05)),lo=1500)*env(0.05,0.0003,0.012); pp=np.zeros(len(t)); pp[:len(pop)]=pop
ex=bn*0.6+boom*1.2+pp*1.5; ex=np.tanh(ex*1.3); ex=peak(ex)*10**(-1/20)
out_,out=out,exb; put(13.90,ex,1.0,"EXPLOSION boom 13.90"); out=out_
d=0.6; fw=filt(noise(int(SR*d)),lo=100,hi=3500)*interp_env(d,[(0,0),(0.25,1),(d,0.3)])
put(14.10,fw,0.5)
d=0.35; gs=filt(noise(int(SR*d)),lo=500,hi=3500)*interp_env(d,[(0,0),(0.08,1),(d,0)])
put(13.97,gs,0.12,"gasp/jump back 13.97 (quiet)")
# clatter 14.1-14.5
for tt in np.sort(rng.uniform(14.1,14.5,9)):
    put(tt,S(metal_tick(rng.uniform(1200,5000))*rng.uniform(.3,1),click(2000,0.02,0.005)*0.3),0.45)
events.append((14.1,"glass/metal clatter 14.1-14.5"))
put(14.37,S(thud(75,0.3,0.07)*0.9,filt(noise(int(SR*0.08)),hi=2500)*env(0.08,0.001,0.02)*0.6,metal_tick(1800)*0.2),0.8,"scorched phone hits floor 14.37")
# fire crackle+roar 14.2-17.2
d=3.1; n=int(SR*d); t=t_(d)
roar=filt(noise(n),lo=80,hi=900)*interp_env(d,[(0,0),(1.5,0.7),(d,0.8)])*(1+0.3*np.sin(2*np.pi*3.1*t)*np.sin(2*np.pi*1.3*t))
cr=np.zeros(n)
for _ in range(int(d*45)):
    i=int(rng.random()*(n-300)); a=rng.uniform(.2,1)*min(1,i/n*3+.2); cr[i:i+200]+=a*np.exp(-np.arange(200)/rng.uniform(15,50))*rng.choice([-1,1])
put(14.10,roar*0.9+filt(cr,lo=1200,hi=9000)*1.2,0.5,"fire whoosh 14.10 then crackle+roar to 17.2")
d=2.7; sm=filt(noise(int(SR*d)),lo=4000,hi=11000)*interp_env(d,[(0,0),(0.8,1),(d,0.8)])
put(14.5,sm,0.12,"smoke hiss 14.5-17.2")

events.sort()
k0=0.89/np.max(np.abs(out+exb)); sfx=(out*1.585+exb)*k0
sfx=0.89*np.tanh(sfx/0.89)  # soft limit (+4 dB on non-explosion layers)
write(os.path.join(HERE,"sfx_only.wav"),sfx)

# ---- voice
vsrc=os.path.join(ROOT,"microwave_script_voice_1.2x_slow_subscribe.mp3"); tmp=os.path.join(HERE,"_v.wav")
subprocess.run(["ffmpeg","-y","-v","error","-i",vsrc,"-ac","1","-ar",str(SR),"-af","loudnorm=I=-14:TP=-1.5:LRA=7",tmp],check=True)
v=read(tmp); os.remove(tmp)
vo=np.zeros(N); vo[:min(N,len(v))]=v[:N]
write(os.path.join(HERE,"voice_only.wav"),vo)

# ---- mix: duck SFX 6 dB while voice active
w=int(0.02*SR); e=np.convolve(np.abs(vo),np.ones(w)/w,'same')
act=(e>0.01).astype(float)
k=int(0.15*SR); act=np.convolve(act,np.ones(k)/k,'same'); act=np.clip(act*1.5,0,1)
gain=1-act*(1-10**(-6/20))
mix=vo+sfx*gain*0.9
pk=np.max(np.abs(mix))
if pk>10**(-1/20): mix*=10**(-1.1/20)/pk
write(os.path.join(HERE,"mix.wav"),mix)
with open(os.path.join(HERE,"events.txt"),"w") as f:
    for t,nm in events: f.write("%.2f\t%s\n"%(t,nm))
print("voice dur",len(v)/SR,"mix peak dBFS",20*np.log10(np.max(np.abs(mix))),"sfx rms",np.sqrt(np.mean(sfx**2)),"voice rms",np.sqrt(np.mean(vo**2)))

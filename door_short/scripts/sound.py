import numpy as np, wave
sr=44100; T=145/30+0.2; n=int(sr*T); out=np.zeros(n)
rng=np.random.default_rng(1)
def at(t): return int(t*sr)
t=dict(l.split() for l in open('/home/user/My-videos/door_short/timing.txt'))
contact=int(t['contact'])/30; release=int(t['release'])/30; hit=int(t['hit'])/30
def add(sig,t0,g=1.0):
    i=at(t0); j=min(n,i+len(sig)); out[i:j]+=g*sig[:j-i]
def env(L,a,d): x=np.arange(L)/sr; return np.minimum(1,x/a)*np.exp(-x/d)
# palm on bar: soft thud + metal tick
L=int(0.25*sr); x=np.arange(L)/sr
add((rng.standard_normal(L)*env(L,0.002,0.03)*0.3+np.sin(2*np.pi*2100*x)*env(L,0.001,0.04)*0.15),contact)
# door swing whoosh + hinge
L=int((hit-contact)*sr); nz=rng.standard_normal(L); nz=np.convolve(nz,np.ones(60)/60,'same')
add(nz*np.sin(np.linspace(0,np.pi,L))**2*0.25,contact)
# impact: metal clank
L=int(1.2*sr); x=np.arange(L)/sr
clank=sum(np.sin(2*np.pi*f*x)*np.exp(-x/dd) for f,dd in [(640,0.25),(1480,0.15),(2930,0.1),(4100,0.06)])*0.25
add(clank+rng.standard_normal(L)*env(L,0.001,0.02)*0.8,hit)
# shatter: bright noise burst
L=int(1.5*sr); x=np.arange(L)/sr; b=rng.standard_normal(L); b=b-np.convolve(b,np.ones(8)/8,'same')
add(b*env(L,0.001,0.25)*0.9,hit+0.01)
# tinkles: many short high sines over 1.5 s, more at landing
for k in range(160):
    t0=hit+rng.uniform(0,0.12)+abs(rng.normal(0,0.45)); f=rng.uniform(3000,9000); L=int(0.08*sr); x=np.arange(L)/sr
    add(np.sin(2*np.pi*f*x)*np.exp(-x/rng.uniform(0.01,0.04))*rng.uniform(0.05,0.18),t0)
# gasp (breathy noise) at reaction
L=int(0.35*sr); g=rng.standard_normal(L); g=np.convolve(g,np.ones(20)/20,'same')
add(g*np.sin(np.linspace(0,np.pi,L))*0.5,hit+0.22)
# quiet music bed: soft pad
x=np.arange(n)/sr
pad=sum(np.sin(2*np.pi*f*x) for f in (110,138.6,164.8))*0.03*np.minimum(1,x/0.5)*np.minimum(1,(T-x)/0.5)
out+=pad
out/=max(1e-9,np.abs(out).max())/0.9
w=wave.open('/home/user/My-videos/door_short/door_sfx.wav','w'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
w.writeframes((out*32767).astype(np.int16).tobytes()); w.close(); print('ok')

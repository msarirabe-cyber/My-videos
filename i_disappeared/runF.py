import sys, time, os
t0 = time.time()
sys.argv = ['x']
import vf
done = 0
for i in range(vf.N):
    fn = f"framesI/{i:04d}.jpg"
    if os.path.exists(fn): continue
    if time.time() - t0 > 225: break
    t = i / vf.FPS
    vf.frame(t).save(fn + ".tmp.jpg", quality=92); os.rename(fn + ".tmp.jpg", fn); done += 1
print("rendered", done, "total", len([f for f in os.listdir("framesI") if f.endswith(".jpg") and "tmp" not in f]), "of", vf.N)

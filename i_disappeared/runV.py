import sys, time, os
t0 = time.time(); args = sys.argv[1:]; sys.argv = ['x']
import vshort as v
os.makedirs("framesV", exist_ok=True)
N = int(v.SDUR * 30); done = 0
if args and args[0] == "check":
    ts = [float(a) for a in args[1:]]; ims = [v.vframe(s).resize((240, 427)) for s in ts]
    sh = v.Image.new("RGB", (240 * len(ims), 427))
    for i, im in enumerate(ims): sh.paste(im, (240 * i, 0))
    sh.save("vchk.png"); sys.exit()
for i in range(N):
    fn = f"framesV/{i:04d}.jpg"
    if os.path.exists(fn): continue
    if time.time() - t0 > 235: break
    v.vframe(i / 30).save(fn + ".tmp.jpg", quality=92); os.rename(fn + ".tmp.jpg", fn); done += 1
print("rendered", done, "total", len([f for f in os.listdir("framesV") if f.endswith(".jpg") and "tmp" not in f]), "of", N)

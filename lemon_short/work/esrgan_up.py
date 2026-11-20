"""Real-ESRGAN upscale of rendered frames to 1080x1920.
usage: python3 esrgan_up.py <in_dir> <out_dir> <model> [first-last] [denoise 0..1 for general-x4v3]
model: x4v3 | x2plus"""
import sys, os, time, glob, torch, numpy as np
from PIL import Image
from spandrel import ModelLoader
torch.set_num_threads(os.cpu_count())
src, dst, model = sys.argv[1], sys.argv[2], sys.argv[3]
rng = sys.argv[4] if len(sys.argv) > 4 else None; dn = float(sys.argv[5]) if len(sys.argv) > 5 else 0.5
W = "/home/user/My-videos/lemon_short/assets/esrgan/"
if model == "x4v3":
    a = torch.load(W + "realesr-general-x4v3.pth", map_location="cpu"); b = torch.load(W + "realesr-general-wdn-x4v3.pth", map_location="cpu")
    ka = "params" if "params" in a else list(a)[0]
    sd = {k: dn * b[ka][k] + (1 - dn) * a[ka][k] for k in a[ka]}      # same blend as Real-ESRGAN's -dn option
    net = ModelLoader().load_from_state_dict(sd)
else:
    net = ModelLoader().load_from_file(W + "RealESRGAN_x2plus.pth")
net = net.model.eval()
os.makedirs(dst, exist_ok=True)
files = sorted(glob.glob(os.path.join(src, "*.png")))
if rng: a_, b_ = map(int, rng.split("-")); files = [f for f in files if a_ <= int(os.path.basename(f)[:4]) <= b_]
t0 = time.time()
for f in files:
    o = os.path.join(dst, os.path.basename(f))
    if os.path.exists(o): continue
    t = time.time(); im = np.asarray(Image.open(f).convert("RGB"), dtype=np.float32) / 255
    x = torch.from_numpy(im).permute(2, 0, 1)[None]
    with torch.inference_mode(): y = net(x)
    y = (y[0].clamp(0, 1).permute(1, 2, 0).numpy() * 255 + 0.5).astype(np.uint8)
    Image.fromarray(y).resize((1080, 1920), Image.LANCZOS).save(o)
    print("UP", os.path.basename(f), round(time.time() - t, 1), flush=True)
print("TOTAL", round(time.time() - t0, 1))

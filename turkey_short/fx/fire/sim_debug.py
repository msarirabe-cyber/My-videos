"""Fast behaviour check of a sim without rendering: low-res bake, then writes
side (YZ) and front (XZ) projections of smoke density (grey) + flame (orange).
    ~/bpyenv/bin/python sim_debug.py garage 64 30,60,90"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
import fx_fire
eff, res, frames = sys.argv[1], int(sys.argv[2]), [int(x) for x in sys.argv[3].split(",")]
extra = dict(a.split("=") for a in sys.argv[4:])
out = f"/tmp/simdbg_{eff}"
os.makedirs(out, exist_ok=True)
cache = f"/tmp/simdbg_cache_{eff}"
if eff == "garage":
    fx = fx_fire.garage_fire((0, 0, 0), 2.6, 2.2, 6.0, start_frame=1, end_frame=max(frames), preroll=0,
                             wall_height=2.95, res=res, noise=0, cache_dir=cache, lights=False)
elif eff == "fireball":
    fx = fx_fire.fireball((0, 0, 0.35), start_frame=5, duration=max(frames) - 5, res=res, noise=0, cache_dir=cache, light=False)
elif eff == "plume":
    fx = fx_fire.smoke_plume((0, 0, 0), start_frame=1, end_frame=max(frames), preroll=0, width=2.6, res=res,
                             noise=0, cache_dir=cache, glow=False)
dom = fx["domain"]
s = dom.modifiers["Fluid"].domain_settings
for k, v in extra.items():
    setattr(s, k, float(v))
fx_fire.bake(fx, force=True, keep_manta=True)
md = dom.modifiers["Fluid"]; md.show_viewport = md.show_render = True
imgs = []
for f in frames:
    bpy.context.scene.frame_set(f + dom["fx_shift"])
    dg = bpy.context.evaluated_depsgraph_get()
    se = dom.evaluated_get(dg).modifiers["Fluid"].domain_settings
    r = tuple(se.domain_resolution)
    d = np.array(se.density_grid[:]).reshape(r[2], r[1], r[0])
    fl = np.array(se.flame_grid[:]).reshape(r[2], r[1], r[0])
    tiles = []
    for ax in (2, 1):  # side view (sum over x), front view (sum over y)
        dd = 1 - np.exp(-d.sum(axis=ax) * 0.25)
        ff = np.clip(fl.max(axis=ax), 0, 1)
        rgb = np.stack([dd * 0.5 + ff, dd * 0.5 + ff * 0.45, dd * 0.5 + ff * 0.1], -1)
        rgb = np.clip(rgb[::-1], 0, 1)
        tiles.append(rgb)
    h = max(t.shape[0] for t in tiles)
    tiles = [np.pad(t, ((0, h - t.shape[0]), (0, 2), (0, 0)), constant_values=1) for t in tiles]
    imgs.append(np.concatenate(tiles, 1))
    print(f, "density max", d.max(), "flame max", fl.max(), "res", r)
img = np.concatenate([np.pad(i, ((0, 0), (0, 4), (0, 0)), constant_values=1) for i in imgs], 1)
img = np.kron(img, np.ones((3, 3, 1)))
H, W, _ = img.shape
with open(f"{out}/sim.ppm", "wb") as fh:
    fh.write(f"P6 {W} {H} 255\n".encode()); fh.write((img * 255).astype(np.uint8).tobytes())
os.system(f"ffmpeg -loglevel error -y -i {out}/sim.ppm {out}/sim.png")
print("wrote", f"{out}/sim.png")
os._exit(0)

"""Microwave Phone v2 (microwave_voice_v2.mp3, render 0-13.65 s = frames 1-410).
Shots 1,2,4,5,6,7 re-use the v1 shots, re-timed: each v2 frame is mapped onto the v1 scene
timeline (piecewise linear, anchored on the beats: press on "press", BOOM on "boom").
Shots 3 and 8 are new (groups E and F in shots.py).

  MW_V2=1 python shots_v2.py -- <first_v2_frame> <last_v2_frame> <width> <samples> <outdir>
renders every v2 frame in the range, building each group's scene once, saved as <outdir>/<v2 frame>.png"""
import os, sys, time
os.environ['MW_V2'] = '1'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# v2 shot table: (shot, v2 first, v2 last, group, anchors [(v2 frame, scene frame), ...])
V2 = [
    (1, 1, 62, 'A', [(1, 1), (62, 61)]),
    (2, 63, 131, 'A', [(63, 62), (131, 125)]),
    (3, 132, 173, 'E', [(132, 132), (173, 173)]),
    (4, 174, 233, 'B', [(174, 126), (233, 187)]),
    (5, 234, 278, 'B', [(234, 188), (278, 226)]),
    (6, 279, 317, 'C', [(279, 227), (299, 240), (317, 265)]),   # BOOM on "boom" (9.92 s = v2 299)
    (7, 318, 374, 'D', [(318, 266), (374, 322)]),
    (8, 375, 410, 'F', [(375, 323), (410, 358)]),
]
BOOM_V2 = 299
LAST = 410            # 13.65 s


def scene_frame(f):
    for shot, a, b, g, anc in V2:
        if a <= f <= b:
            for (x0, y0), (x1, y1) in zip(anc, anc[1:]):
                if x0 <= f <= x1:
                    return shot, g, y0 + (y1 - y0) * (f - x0) / max(1, x1 - x0)
    raise ValueError(f)


if __name__ == '__main__' and '--' in sys.argv:
    import bpy
    import shots
    args = sys.argv[sys.argv.index('--') + 1:]
    f0, f1, wid, spp, outdir = int(args[0]), int(args[1]), int(args[2]), int(args[3]), args[4]
    os.makedirs(outdir, exist_ok=True)
    todo = {}
    for f in range(f0, f1 + 1):
        shot, g, s = scene_frame(f)
        todo.setdefault(g, []).append((f, s))
    for g in 'AEBCDF':
        if g not in todo:
            continue
        shots.build(g, (wid, wid * 16 // 9), spp)
        sc = bpy.context.scene
        for f, s in todo[g]:
            if g == 'C':
                s = float(round(s))     # whole frames: sparks/boom light are keyed per frame (no early glow)
            t0 = time.time()
            sc.frame_set(int(s), subframe=s - int(s))
            sc.render.filepath = f'{outdir}/{f:04d}.png'
            bpy.ops.render.render(write_still=True)
            print(f'FRAME {f} (scene {s:.2f}, {g}) {time.time() - t0:.1f}s', flush=True)

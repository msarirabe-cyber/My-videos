"""render chosen frames of one group (quick look): python keyframes.py -- G width spp f1,f2,..."""
import sys; sys.path.insert(0, '/home/user/My-videos/microwave_short/scripts')
from shots import *
args = sys.argv[sys.argv.index('--') + 1:]
g, wid, spp, frames = args[0], int(args[1]), int(args[2]), [int(x) for x in args[3].split(',')]
out = args[4] if len(args) > 4 else '/tmp/claude-0/-home-user-My-videos/c8f6f6f4-3865-5e0f-930e-f3e0db220708/scratchpad/kf'
os.makedirs(out, exist_ok=True)
W, cam, o = build(g, (wid, wid * 16 // 9), spp)
import check_overlap
sc = bpy.context.scene
for f in frames:
    sc.frame_set(f); sc.render.filepath = f'{out}/{g}_{f:04d}.png'; bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=out + f'/{g}.blend')

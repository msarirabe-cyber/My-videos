"""rare_traits_long - cast turnaround stills: every role standing in the sunny town square (idle mocap), seen from the
front, the side and the back.   blender: python rt_lineup.py -- <out_dir> <group A|B> <heading 0|90|180> [W H SAMP]"""
import bpy, sys, os, math, time
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'rare_traits_long/scripts', REPO + 'blue_eyes_short/scripts', REPO + 'one_in_a_million_short/scripts',
                REPO + 'walmart_short/scripts', REPO + 'mocap']
import om_common as C, be_set, mocap, rt_cast

a = sys.argv[sys.argv.index('--') + 1:]
OUT, GRP, HEAD = a[0], a[1], float(a[2])
W, H, SAMP = (int(a[3]), int(a[4]), int(a[5])) if len(a) > 5 else (1920, 1080, 24)
FR = 40                                   # pose frame
Y0 = 12.0                                # a sunlit row at the north side of the square

GROUPS = {
    # name, loader, clip, clip offset (s)
    'A': [('Jake', lambda: rt_cast.jake('Jake'), 'idle_still', 1.0),
          ('tall man', lambda: rt_cast.teen('tall'), 'idle_standing', 0.5),
          ('red-haired man', lambda: rt_cast.teen('redhair'), 'idle_standing', 1.0),
          ('donor', lambda: rt_cast.teen('donor'), 'idle_standing', 2.0),
          ('both-hands writer', lambda: rt_cast.teen('both'), 'idle_standing', 0.5),
          ('nurse', lambda: rt_cast.teen('nurse'), 'idle_standing', 1.8)],
    'B': [('twin 1', lambda: rt_cast.teen('twin', 'Twin1'), 'idle_standing', 0.5),
          ('twin 2', lambda: rt_cast.teen('twin', 'Twin2'), 'idle_standing', 0.5),
          ('colours girl', lambda: rt_cast.woman('f12', 'Colours'), 'idle_standing', 1.0),
          ('left-handed woman', lambda: rt_cast.woman('f07', 'Lefty'), 'idle_standing', 0.6),
          ('AB patient', lambda: rt_cast.woman('f03', 'Patient'), 'idle_standing', 1.4),
          ('perfect-pitch woman', lambda: rt_cast.woman('f11', 'Pitch'), 'idle_standing', 0.8)],
}

t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
cam = C.render_setup(W, H, SAMP); sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, FR + 2
be_set.build((0, Y0))
print('SET', round(time.time() - t0, 1), flush=True)
import be_scene
roles = GROUPS[GRP]; n = len(roles); sp = 1.15
for i, (label, load, clip, off) in enumerate(roles):
    x = (i - (n - 1) / 2) * sp
    root, arm, ms = load()
    seq = mocap.Sequence(fps=24); seq.add(clip, start=off, end=off + 3.0, blend=0.0)
    if 'CC_Base_Hip' in arm.pose.bones: res = rt_cast.apply_cc(arm, seq, (x, Y0), HEAD)
    else: res = mocap.apply(arm, seq, start_frame=1, at=(x, Y0), heading=HEAD)
    try: be_scene.fix_knees(res)
    except Exception as e: print('knees skip', label, e)
    print('CAST', label, round(time.time() - t0, 1), flush=True)
sc.frame_set(FR)
C.aim(cam, (0, Y0 - 8.6, 1.15), (0, Y0, 0.98), 45)
sc.render.filepath = os.path.join(OUT, f'cast_{GRP}_{int(HEAD)}.png')
bpy.ops.render.render(write_still=True)
print('RENDER', round(time.time() - t0, 1), sc.render.filepath, flush=True)
os._exit(0)

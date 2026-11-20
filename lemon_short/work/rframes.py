import bpy, sys, os, time
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
blend, frames, out, div, samples = argv[0], argv[1], argv[2], int(argv[3]), int(argv[4])
bpy.ops.wm.open_mainfile(filepath=blend)
sys.path.insert(0, "/home/user/My-videos/lemon_short/work")
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 4
sc.render.resolution_x, sc.render.resolution_y = 1080 // div, 1920 // div
if os.environ.get("RES"): sc.render.resolution_x, sc.render.resolution_y = map(int, os.environ["RES"].split("x"))
sc.cycles.adaptive_threshold = float(os.environ.get("ADAPT", "0.05"))
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = -0.3
sc.render.use_motion_blur = os.environ.get("NOBLUR") != "1"; sc.render.motion_blur_shutter = 0.5; sc.render.use_persistent_data = True
os.makedirs(out, exist_ok=True)
if "-" in frames and "," not in frames: a, b = map(int, frames.split("-")); fl = list(range(a, b + 1))
else: fl = [int(x) for x in frames.split(",")]
if os.environ.get("CAMERA"): sc.camera = bpy.data.objects[os.environ["CAMERA"]]
SEL = os.environ.get("SELECTIVE_BLUR") == "1"
def cam_speed(f):
    sc.frame_set(f); m0 = sc.camera.matrix_world.copy(); sc.frame_set(f + 1); m1 = sc.camera.matrix_world.copy()
    d = (m1.translation - m0.translation).length
    a = m0.to_quaternion().rotation_difference(m1.to_quaternion()).angle
    return d, a
t0 = time.time()
for f in fl:
    if SEL:
        d, a = cam_speed(f); sc.render.use_motion_blur = d > 0.12 or a > 0.035
        sc.frame_set(f)
    p = os.path.join(out, f"{f:04d}.png")
    if os.path.exists(p) and len(argv) > 5 and argv[5] == "skip": continue
    sc.frame_set(f); sc.render.filepath = p; t = time.time(); bpy.ops.render.render(write_still=True)
    print("FRAME", f, round(time.time() - t, 1), "blur" if sc.render.use_motion_blur else "", flush=True)
print("TOTAL", round(time.time() - t0, 1))

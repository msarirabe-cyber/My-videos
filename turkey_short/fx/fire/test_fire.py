"""Stand-alone test renders for fx_fire.py.

    ~/bpyenv/bin/python test_fire.py <effect> [--bake-only] [--stills a,b,c] [--anim] [--res 144]

effect: garage | fireball | burner | plume
Writes stills (720x1280) + an mp4 (360x640) into tests/<effect>/.
Only stand-in geometry (a simple wall with a doorway, a pot) is built here.
"""
import argparse, math, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector

ap = argparse.ArgumentParser()
ap.add_argument("effect")
ap.add_argument("--bake-only", action="store_true")
ap.add_argument("--no-bake", action="store_true")
ap.add_argument("--stills", default="")
ap.add_argument("--anim", action="store_true")
ap.add_argument("--res", type=int, default=0)
ap.add_argument("--samples", type=int, default=48)
ap.add_argument("--force", action="store_true")
ap.add_argument("--tag", default="")
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

bpy.ops.wm.read_factory_settings(use_empty=True)
import fx_fire  # noqa: E402  (after factory reset; patches Mantaflow)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "tests", args.effect + args.tag)
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
sc.render.fps = 30


def mat(name, color, rough=0.8, bump=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    if bump:
        nt = m.node_tree
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = bump
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.15
        nt.links.new(n.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.85
        nt.links.new(n.outputs["Fac"], mr.inputs["Value"])
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        mix.inputs[6].default_value = (*color, 1); nt.links.new(mr.outputs[0], mix.inputs[7])
        nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    return m


def box(name, c, s, m):
    bpy.ops.mesh.primitive_cube_add(location=c)
    o = bpy.context.object
    o.name = name
    o.scale = (s[0] / 2, s[1] / 2, s[2] / 2)
    bpy.ops.object.transform_apply(scale=True)
    bev = o.modifiers.new("bev", "BEVEL"); bev.width = 0.01; bev.segments = 2
    o.data.materials.append(m)
    return o


def world():
    w = bpy.data.worlds.new("sky"); sc.world = w; w.use_nodes = True
    nt = w.node_tree
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(os.path.join(HERE, "hdri", "sky_1k.hdr"))
    nt.links.new(env.outputs[0], nt.nodes["Background"].inputs[0])
    nt.nodes["Background"].inputs[1].default_value = 0.9
    sd = bpy.data.lights.new("sun", "SUN"); sd.energy = 3.2; sd.angle = math.radians(1.0)
    sd.color = (1.0, 0.95, 0.88)
    so = bpy.data.objects.new("sun", sd); sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(50), 0, math.radians(35))
    ground = box("ground", (0, -6, -0.05), (40, 30, 0.1), mat("concrete", (0.42, 0.41, 0.39), 0.9, 40))
    lawn = box("lawn", (-12, -10, -0.04), (12, 20, 0.1), mat("grass", (0.09, 0.2, 0.04), 0.95, 60))


def garage_standin(door_w=2.6, door_h=2.2, wh=2.95):
    siding = mat("siding", (0.78, 0.76, 0.7), 0.7, 8)
    trim = mat("trim", (0.92, 0.92, 0.9), 0.5)
    dark = mat("interior", (0.12, 0.11, 0.1), 0.9, 10)
    t = 0.2
    box("wall_L", (-(door_w / 2 + 1.75), t / 2, wh / 2), (3.5, t, wh), siding)
    box("wall_R", ((door_w / 2 + 1.75), t / 2, wh / 2), (3.5, t, wh), siding)
    box("lintel", (0, t / 2, (door_h + wh) / 2), (door_w, t, wh - door_h), siding)
    box("trim_top", (0, -0.02, door_h + 0.06), (door_w + 0.24, 0.06, 0.12), trim)
    box("roof", (0, 3.0, wh + 0.12), (9.0, 6.6, 0.24), mat("roof", (0.18, 0.17, 0.16), 0.85, 20))
    box("fascia", (0, -0.33, wh + 0.05), (9.0, 0.06, 0.3), trim)
    box("back", (0, 6.0, wh / 2), (door_w + 1, 0.2, wh), dark)
    box("side_in_L", (-(door_w / 2 + 0.35), 3.15, wh / 2), (0.2, 5.9, wh), dark)
    box("side_in_R", ((door_w / 2 + 0.35), 3.15, wh / 2), (0.2, 5.9, wh), dark)
    box("shelf", (door_w / 2 - 0.2, 2.5, 0.9), (0.4, 1.6, 1.8), mat("shelf", (0.3, 0.25, 0.18), 0.8, 30))


def camera(loc, target, lens=30):
    cd = bpy.data.cameras.new("cam"); cd.lens = lens; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24
    co = bpy.data.objects.new("cam", cd); sc.collection.objects.link(co); sc.camera = co
    co.location = loc
    d = Vector(target) - Vector(loc)
    co.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return co


def pot_standin(P):
    steel = bpy.data.materials.new("steel"); steel.use_nodes = True
    b = steel.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.75, 0.75, 0.76, 1); b.inputs["Metallic"].default_value = 1
    b.inputs["Roughness"].default_value = 0.28
    blk = mat("burner", (0.03, 0.03, 0.03), 0.6)
    # burner stand (3 legs + ring) and pot (30 L ~ 34 cm dia, 34 cm tall)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.17, depth=0.34, location=P + Vector((0, 0, 0.22)), vertices=48)
    pot = bpy.context.object; pot.data.materials.append(steel)
    bev = pot.modifiers.new("b", "BEVEL"); bev.width = 0.01; bev.segments = 3
    bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_torus_add(major_radius=0.2, minor_radius=0.015, location=P + Vector((0, 0, 0.045)))
    bpy.context.object.data.materials.append(blk)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.095, depth=0.03, location=P + Vector((0, 0, -0.016)), vertices=40)
    bpy.context.object.data.materials.append(blk)
    for i in range(3):
        a = i * 2 * math.pi / 3 + math.pi / 3
        box(f"leg{i}", P + Vector((math.cos(a) * 0.2, math.sin(a) * 0.2, -0.17)), (0.03, 0.03, 0.42), blk)
    return pot


fx_fire.volume_render_settings(sc, samples=args.samples)
try:
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
except Exception as e:
    print("look:", e)
sc.render.resolution_x, sc.render.resolution_y = 720, 1280
world()

E = args.effect
if E == "garage":
    garage_standin()
    res = args.res or 144
    fx = fx_fire.garage_fire((0, 0, 0), 2.6, 2.2, 6.0, start_frame=50, end_frame=110,
                             outward=(0, -1, 0), wall_height=2.95, res=res)
    camera((2.2, -9.5, 1.5), (0, 0, 2.6), lens=24)
    frames = (50, 110)
elif E == "fireball":
    P = Vector((0, -3.0, 0.3))
    garage_standin()
    pot_standin(P)
    res = args.res or 128
    fx = fx_fire.fireball(P + Vector((0, 0, 0.05)), start_frame=20, duration=45, res=res)
    fx_fire.burner_flame(P + Vector((0, 0, 0.0)), start_frame=1, end_frame=70)
    camera((1.0, -6.6, 1.0), (0, -3.0, 0.95), lens=26)
    frames = (14, 65)
elif E == "burner":
    P = Vector((0, -3.0, 0.3))
    garage_standin()
    pot_standin(P)
    fx = fx_fire.burner_flame(P, start_frame=1, end_frame=60)
    camera((0.3, -3.75, 0.40), (0, -3.0, 0.33), lens=45)
    frames = (1, 60)
elif E == "plume":
    garage_standin()
    res = args.res or 128
    fx = fx_fire.smoke_plume((0, 0, 0), start_frame=80, end_frame=140, width=2.6, res=res)
    camera((-5.0, -14.0, 1.6), (0, 0, 3.6), lens=28)
    frames = (80, 140)
else:
    raise SystemExit("unknown effect")

sc.frame_start, sc.frame_end = frames
t0 = time.time()
if fx.get("domain") and not args.no_bake:
    dt = fx_fire.bake(fx, force=args.force)
    open(os.path.join(OUT, "bake_time.txt"), "w").write(f"{dt:.0f}s res={fx['domain'].modifiers['Fluid'].domain_settings.resolution_max}\n")
if args.bake_only:
    os._exit(0)

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "test_scene.blend"))
for f in [int(x) for x in args.stills.split(",") if x]:
    sc.frame_set(f)
    sc.render.resolution_percentage = 100
    sc.render.filepath = os.path.join(OUT, f"still_{f:04d}.png")
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"still {f} {time.time()-t:.0f}s", flush=True)
if args.anim:
    sc.render.resolution_percentage = 50
    sc.cycles.samples = max(16, args.samples // 2)
    fdir = os.path.join(OUT, "frames")
    os.makedirs(fdir, exist_ok=True)
    t = time.time()
    for f in range(frames[0], frames[1] + 1):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(fdir, f"{f:04d}.png")
        bpy.ops.render.render(write_still=True)
    print(f"anim {time.time()-t:.0f}s", flush=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-start_number", str(frames[0]),
                    "-i", os.path.join(fdir, "%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
                    os.path.join(OUT, f"{args.effect}_test_360x640.mp4")], check=True)
os._exit(0)

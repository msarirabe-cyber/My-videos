import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
bpy.ops.wm.open_mainfile(filepath=args[0]); outd = args[1]; spp = int(args[2]) if len(args) > 2 else 16
import lead, pose_util, look_common
os.makedirs(outd, exist_ok=True)
R = lead.rig()
pose_util.idle_pose(R)
sc = bpy.context.scene
look_common.studio(sc, spp, 540, 960)
C = look_common.cams(1.75)
for of in ("hoodie", "jacket", "tee"):
    lead.set_outfit(R, of)
    for yaw in (0, 180):
        R.rotation_euler.z = math.radians(yaw); bpy.context.view_layer.update()
        look_common.cam(sc, *C["full"]); sc.render.filepath = f"{outd}/full_{of}_{yaw}.png"; bpy.ops.render.render(write_still=True)
R.rotation_euler.z = 0; lead.set_outfit(R, "hoodie")
for ex in args[3].split(",") if len(args) > 3 else ("neutral", "smile", "shock", "blink"):
    lead.set_expression(R, ex); bpy.context.view_layer.update()
    look_common.cam(sc, *look_common.head_cam(R)); sc.render.filepath = f"{outd}/head_{ex}.png"; bpy.ops.render.render(write_still=True)

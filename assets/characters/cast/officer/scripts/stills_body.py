"""turnaround.png (front / 3-4 / side / back, police, calm idle pose) + outfit_<name>.png (front + back) for every outfit
~/bpyenv/bin/python stills_body.py <outdir> [spp] [what=turn,outfits]"""
import sys, os, math, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common, outfit, pose_util, facectl
from PIL import Image
outd = sys.argv[1]; spp = int(sys.argv[2]) if len(sys.argv) > 2 else 48
what = sys.argv[3].split(",") if len(sys.argv) > 3 else ["turn", "outfits"]
os.makedirs(outd, exist_ok=True)
rig = common.open_officer()
pose_util.use_action(rig, "idle_stand")
sc = bpy.context.scene
F = 40
common.stage(); common.render_settings(540, 960, spp)
sc.frame_set(F)
hips = rig.matrix_world @ rig.pose.bones["Hips"].head
# keep the character standing at the origin (the idle drifts a few cm)
rig.location.x -= hips.x; rig.location.y -= hips.y
sc.frame_set(F)


def shot(view_deg, path, lens=40, dist=4.6):
    """turn the CHARACTER (owner rule: never the camera) about the vertical through the hips"""
    rig.rotation_euler = (0, 0, math.radians(view_deg))
    sc.frame_set(F)
    common.camera((0, -dist, 1.0), (0, 0, 0.92), lens)
    common.render(path)


def strip_imgs(paths, out):
    ims = [Image.open(p).convert("RGB") for p in paths]
    W = Image.new("RGB", (sum(i.width for i in ims), ims[0].height))
    x = 0
    for i in ims:
        W.paste(i, (x, 0)); x += i.width
    W.save(out)


if "turn" in what:
    outfit.set_outfit(rig, "police")
    ps = []
    for nm, deg in (("front", 0), ("34", -35), ("side", -90), ("back", 180)):
        p = f"/tmp/claude-0/turn_{nm}.png"; shot(deg, p); ps.append(p)
    strip_imgs(ps, os.path.join(outd, "turnaround.png"))
if "outfits" in what:
    for o in ("police", "fire", "casual"):
        outfit.set_outfit(rig, o)
        ps = []
        for nm, deg in (("front", 0), ("side", -90), ("back", 180)):
            p = f"/tmp/claude-0/out_{o}_{nm}.png"; shot(deg, p); ps.append(p)
        strip_imgs(ps, os.path.join(outd, f"outfit_{o}.png"))
print("DONE stills_body")

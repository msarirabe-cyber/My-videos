"""hands.png for cast/woman: relaxed hand, fist, pointing, gripping a cup, gripping a handle, handshake with a
second (re-clothed) copy. Body poses come from CMU clips (library actions); fingers from the auto-grip (grip.py:
each joint curls toward the palm and stops when its phalanx touches the object, <= 2.5 mm).
~/bpyenv/bin/python hands_still.py -- <woman.blend> <library.blend> <outdir> <spp>"""
import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from mathutils import Vector, Matrix, Quaternion
import common, mhlook, grip, pose_cast, expressions, outfits, props

a = sys.argv[sys.argv.index("--") + 1:]
src, lib, outd, spp = a[0], a[1], a[2], int(a[3])
os.makedirs(outd, exist_ok=True)


def load():
    bpy.ops.wm.open_mainfile(filepath=src)
    with bpy.data.libraries.load(lib) as (s, d):
        d.actions = [n for n in s.actions if n.startswith("woman__")]
    rig = common.rig()
    mhlook.stage(); mhlook.render_settings(720, 720, spp)
    return rig


def pose(rig, clip, frame):
    rig.animation_data_create()
    rig.animation_data.action = bpy.data.actions["woman__" + clip]
    bpy.context.scene.frame_set(frame)
    # freeze this frame as a static pose (fingers are then posed by hand-pose code)
    vals = {pb.name: (pb.rotation_quaternion.copy(), pb.location.copy()) for pb in rig.pose.bones}
    rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.rotation_quaternion, pb.location = vals[pb.name]
    bpy.context.view_layer.update()


def palm(rig, side):
    """palm centre, finger direction, palm normal (out of the palm), knuckle axis (index -> pinky), world"""
    mw = rig.matrix_world
    P = lambda b: mw @ rig.pose.bones[b].head
    h, i1, p1, m1 = P(side + "Hand"), P(side + "HandIndex1"), P(side + "HandPinky1"), P(side + "HandMiddle1")
    d = (m1 - h).normalized()
    sgn = 1 if side == "Left" else -1
    n = -sgn * (i1 - h).cross(p1 - h)
    n = (n - d * n.dot(d)).normalized()
    k = (p1 - i1).normalized()
    c = h + (m1 - h) * 0.75
    return c, d, n, k


def fingers(rig, side, angs, thumb):
    for F, (a1, a2, a3) in angs.items():
        for k, ang in zip((1, 2, 3), (a1, a2, a3)):
            pb = rig.pose.bones[f"{side}Hand{F}{k}"]
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(ang))
    for k, ang in zip((1, 2, 3), thumb):
        pb = rig.pose.bones[f"{side}HandThumb{k}"]
        pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(ang))
    bpy.context.view_layer.update()


def shot(name, target, view_dir, dist=0.42, lens=50):
    cam = Vector(target) + Vector(view_dir).normalized() * dist
    mhlook.camera(tuple(cam), tuple(target), lens)
    bpy.context.scene.render.filepath = os.path.join(outd, f"hand_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("DONE", name, flush=True)


def front_of(rig, c, n, k, side_w=0.5, up=0.25):
    fwd = Vector((0, -1, 0))
    return (fwd + Vector((0, 0, up)) + k * side_w).normalized()


RELAX = {"Index": (8, 14, 10), "Middle": (11, 17, 12), "Ring": (14, 20, 14), "Pinky": (18, 24, 16)}

# 1 relaxed + 2 fist (standing idle)
rig = load()
pose(rig, "idle_still", 40)
fingers(rig, "Right", RELAX, (0, 8, 10))
c, d, n, k = palm(rig, "Right")
shot("1_relaxed", c, Vector((-0.6, -1, 0.15)), 0.38)
fingers(rig, "Right", {"Index": (85, 100, 60), "Middle": (88, 100, 60), "Ring": (88, 100, 60), "Pinky": (88, 100, 60)},
        (25, 35, 30))
shot("2_fist", c, Vector((-0.6, -1, 0.15)), 0.38)

# 3 pointing (CMU 'point' clip, arm extended)
rig = load()
pose(rig, "point", int(sys.argv[-5]) if False else 60)
fingers(rig, "Right", {"Index": (2, 3, 2), "Middle": (85, 100, 60), "Ring": (88, 100, 60), "Pinky": (88, 100, 60)},
        (20, 30, 25))
fingers(rig, "Left", RELAX, (0, 8, 10))
c, d, n, k = palm(rig, "Right")
shot("3_point", c + d * 0.04, Vector((-0.8, -0.8, 0.3)), 0.45)

# 4 cup (CMU 'drink_coffee': cup held in front of the chest)
rig = load()
pose(rig, "drink_coffee", 75)
c, d, n, k = palm(rig, "Right")
cup = props.cup(c + n * (0.04 + 0.014), k)
res = grip.autogrip(rig, "Right", [cup])
print("CUP", grip.contact_report(rig, "Right", [cup]))
shot("4_cup", c, front_of(rig, c, n, k), 0.42)

# 5 handle (bar handle of a bag / cart, CMU 'drag_heavy' pulling pose)
rig = load()
pose(rig, "pick_up_box", 30)
c, d, n, k = palm(rig, "Right")
bar = props.handle(c + n * (0.015 + 0.014), k)
grip.autogrip(rig, "Right", [bar])
print("BAR", grip.contact_report(rig, "Right", [bar]))
shot("5_handle", c, front_of(rig, c, n, k), 0.42)

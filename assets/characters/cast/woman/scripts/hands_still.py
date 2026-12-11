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
    w = bpy.context.scene.world        # brighter studio fill so no dark void shows behind the close-ups
    for n in w.node_tree.nodes:
        if n.bl_idname == 'ShaderNodeBackground':
            n.inputs[1].default_value = 0.9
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


def best_frame(rig, clip, score):
    """the frame of a clip where score(c, d, n, k, hips) is highest (right hand)"""
    rig.animation_data_create()
    rig.animation_data.action = bpy.data.actions["woman__" + clip]
    a = rig.animation_data.action
    best = (-1e9, 1)
    for f in range(int(a.frame_range[0]), int(a.frame_range[1]) + 1, 2):
        bpy.context.scene.frame_set(f)
        hips = rig.matrix_world @ rig.pose.bones["Hips"].head
        sc_ = score(*palm(rig, "Right"), hips)
        if sc_ > best[0]:
            best = (sc_, f)
    rig.animation_data.action = None
    print("BEST", clip, best, flush=True)
    return best[1]


def reach(c, d, n, k, hips):
    v = c - hips; v.z = 0
    return v.length + 0.3 * min(c.z, 1.2)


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


RELAX = {"Index": (16, 26, 16), "Middle": (20, 28, 18), "Ring": (24, 30, 18), "Pinky": (28, 32, 18)}
RTHUMB = (8, 14, 12)

# 1 relaxed + 2 fist (walking, the arm swinging free beside the hip)
rig = load()
pose(rig, "point", best_frame(rig, "point", reach))
# relaxed: gentle curl, pinky most, thumb resting beside the index (CLAUDE 10.8)
fingers(rig, "Right", {"Index": (6, 10, 6), "Middle": (9, 12, 8), "Ring": (12, 15, 10), "Pinky": (15, 18, 12)}, (4, 8, 6))
c, d, n, k = palm(rig, "Right")
view = (n.cross(d)).normalized() * 0.6 + Vector((0, 0, 0.05)) + (-n) * 0.5
view = Vector((view.x, view.y, view.z))
shot("1_relaxed", c, view, 0.36)
core = props.handle(c + n * (0.012 + 0.012), k)          # 1.5 cm core in the palm -> a natural closed fist
core.scale = (0.75, 0.75, 0.55)
bpy.context.view_layer.update()
grip.autogrip(rig, "Right", [core])
core.hide_render = True
shot("2_fist", c, view, 0.36)

# 3 pointing (CMU 'point' clip, arm extended)
rig = load()
pose(rig, "point", best_frame(rig, "point", reach))
fingers(rig, "Right", {"Index": (2, 3, 2), "Middle": (85, 100, 65), "Ring": (92, 100, 70), "Pinky": (95, 100, 70)},
        (35, 40, 30))
fingers(rig, "Left", RELAX, RTHUMB)
c, d, n, k = palm(rig, "Right")
shot("3_point", c + d * 0.04, Vector((-0.8, -0.8, 0.3)), 0.45)

# 4 cup (CMU 'drink_coffee': cup held in front of the chest)
rig = load()
pose(rig, "drink_coffee", best_frame(rig, "drink_coffee",
                                     lambda c, d, n, k, h: abs(k.z) * 2 - abs(c.z - 1.15) - abs(d.z)))
c, d, n, k = palm(rig, "Right")
cup = props.cup(c + n * (0.04 + 0.014), k, axis=k)
print("CUP_AXIS_Z", round(abs(k.z), 2))
res = grip.autogrip(rig, "Right", [cup])
print("CUP", grip.contact_report(rig, "Right", [cup]))
shot("4_cup", c, front_of(rig, c, n, k), 0.42)

# 5 handle: a vertical bar handle (door pull / pole) in the same CMU 'drink_coffee' hand pose as the cup
rig = load()
pose(rig, "drink_coffee", best_frame(rig, "drink_coffee",
                                     lambda c, d, n, k, h: abs(k.z) * 2 - abs(c.z - 1.15) - abs(d.z)))
c, d, n, k = palm(rig, "Right")
bar = props.handle(c + n * (0.015 + 0.014), k)
grip.autogrip(rig, "Right", [bar])
print("BAR", grip.contact_report(rig, "Right", [bar]))
shot("5_handle", c, front_of(rig, c, n, k), 0.36)

# 6 handshake with a second, re-clothed copy (work outfit) - CMU 'handshake' clip on both, right hands palm to palm
rig = load()
rig2 = rig.copy(); rig2.data = rig.data.copy(); rig2.name = "Woman2.rig"
bpy.context.scene.collection.objects.link(rig2)
copies = {}
for o in [o for o in bpy.data.objects if o.parent == rig]:
    c_ = o.copy(); bpy.context.scene.collection.objects.link(c_)
    c_.parent = rig2
    for m in c_.modifiers:
        if m.type == 'ARMATURE':
            m.object = rig2
    copies[o.name] = c_
body2 = copies["Woman"]
info = outfits.info(rig)
for k_, objs in info["objects"].items():
    for n_ in objs:
        o = copies.get(n_)
        if o:
            vis = (k_ == "work")
            o.hide_render = o.hide_viewport = not vis
for m in body2.modifiers:
    if m.type == 'MASK' and m.name != "Hide helpers":
        m.show_viewport = m.show_render = m.name in info["masks"]["work"]
F = best_frame(rig, "handshake", reach)
pose(rig, "handshake", F)
pose(rig2, "handshake", F)
for r_ in (rig, rig2):
    fingers(r_, "Right", RELAX, RTHUMB); fingers(r_, "Left", RELAX, RTHUMB)
rig2.rotation_euler.z = math.pi
bpy.context.view_layer.update()
c1, d1, n1, k1 = palm(rig, "Right")
c2, d2, n2, k2 = palm(rig2, "Right")
rig2.location += (c1 + n1 * 0.028) - c2
bpy.context.view_layer.update()
grip.autogrip(rig, "Right", [body2])
grip.autogrip(rig2, "Right", [bpy.data.objects["Woman"]])
print("SHAKE1", grip.contact_report(rig, "Right", [body2]))
c1, d1, n1, k1 = palm(rig, "Right")
side_ = Vector((1, 0, 0)) if (c1 - (rig.matrix_world @ rig.pose.bones["Hips"].head)).x < 0 else Vector((-1, 0, 0))
shot("6_handshake", c1, side_ * -1 + Vector((0, -0.35, 0.3)), 0.42, 45)

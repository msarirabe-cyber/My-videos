"""Checkpoint 1 stills for skyscraper_short.
run: ~/bpyenv/bin/python skyscraper_short/scripts/stills.py [names...]
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from mathutils import Vector, Matrix
import sets, props, cast, mocap, fixes, grip

OUT = os.path.join(sets.REPO, 'skyscraper_short', 'stills')
os.makedirs(OUT, exist_ok=True)
want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
want = [w for w in want if not w.endswith('.py')]

sets.reset(); sets.world(); sets.skyscraper(); sets.city(); sets.site_patch()
L = sets.LEDGE
BUTTON_AT = Vector((L.x, -22.80, 0.0))    # back of the upright button, 15 cm in front of the tower wall, under his hang spot
btn, cap = props.button(BUTTON_AT)
BACKDROP_AT = Vector((5000.0, 0.0, 0.0))
props.backdrop(BACKDROP_AT)
# flash/key light for the event set
kl = bpy.data.lights.new('EventKey', 'AREA'); kl.energy = 350; kl.size = 2.0
ko = bpy.data.objects.new('EventKey', kl); bpy.context.scene.collection.objects.link(ko)
ko.location = BACKDROP_AT + Vector((1.5, -4.5, 2.8)); sets.look_at(ko, BACKDROP_AT + Vector((0, -0.6, 1.2)))
fl = bpy.data.lights.new('EventFill', 'AREA'); fl.energy = 120; fl.size = 3.0
fo = bpy.data.objects.new('EventFill', fl); bpy.context.scene.collection.objects.link(fo)
fo.location = BACKDROP_AT + Vector((-2.5, -4.0, 2.0)); sets.look_at(fo, BACKDROP_AT + Vector((0, -0.6, 1.2)))
PHONE_AT = L + Vector((0.85, 0.24, 0.0))    # on the parapet top (45 cm deep) beside his left hand, all three feet on the stone
props.phone_tripod(PHONE_AT, rot_z=math.radians(180 + 20))

root, arm, meshes = cast.make_man()
cam = sets.camera(lens=50)
sc = bpy.context.scene


def bone_world(name, frame):
    sc.frame_set(frame)
    T = mocap.Target(arm)
    pb = arm.pose.bones[T.bnames[T.j(name)]]
    return arm.matrix_world @ pb.head


def pose(clip, t, at, heading, hold=0.6):
    seq = mocap.Sequence(); seq.add(clip, start=t, end=t + 0.2, hold=hold)
    root.location = (at[0], at[1], at[2])          # rig must stand at `at` before apply (heading bug)
    bpy.context.view_layer.update()
    res = mocap.apply(arm, seq, start_frame=1, at=(at[0], at[1]), heading=heading,
                      floor_z=at[2], plant_feet=(clip != 'hang_pullup'))
    fixes.upright(arm, [3])
    sc.frame_set(3)
    return res


def shot(name, cam_loc, target, lens, roll=0.0):
    if want and name not in want:
        return
    cam.location = cam_loc; sets.look_at(cam, target, roll); cam.data.lens = lens
    sets.render(os.path.join(OUT, name + '.png'), 540, 960, 24)


def turn_root(deg, about):
    piv = Matrix.Translation(Vector(about))
    root.matrix_world = piv @ Matrix.Rotation(math.radians(deg), 4, 'Z') @ piv.inverted() @ root.matrix_world
    bpy.context.view_layer.update()


# ---- 1. character turnaround on the sidewalk (idle pose), turn the character, not the camera
STAND = Vector((-21.5, -27.5, 0.0))
if not want or any(w.startswith('man_') for w in want):
    for i, (nm, deg) in enumerate((('man_front', 0), ('man_side', 90), ('man_back', 180))):
        pose('idle_still', 1.0, STAND, deg)
        shot(nm, STAND + Vector((0, -4.2, 1.05)), STAND + Vector((0, 0, 0.95)), 50)

# ---- 2. hanging from the roof ledge, facing the wall (+Y)
if not want or any(w.startswith('hang') for w in want):
    grip.hang(arm, meshes, L, t_clip=3.1, hold=0.6)
    sc.frame_set(3)
    cast.face(meshes, cast.FACES['terror_strain'])
    shot('hang_ledge', L + Vector((-1.6, -2.6, 0.2)), L + Vector((0, -0.2, -0.85)), 26)
    shot('hang_side', L + Vector((-3.2, -0.9, -0.6)), L + Vector((0, -0.15, -0.8)), 35)
    shot('hang_grip_a', L + Vector((-0.45, -0.55, 0.25)), L + Vector((-0.1, 0.0, 0.0)), 40)
    shot('hang_grip_b', L + Vector((-0.75, -0.15, 0.08)), L + Vector((-0.2, 0.0, 0.0)), 40)
    shot('hang_grip_c', L + Vector((0.1, -0.45, 0.6)), L + Vector((0.0, 0.0, 0.0)), 40)
    shot('hang_drop', L + Vector((0.5, -1.0, 0.9)), L + Vector((0.0, -45, -300)), 18)

# ---- 3. tower + street
shot('tower_wide', Vector((-160, -620, 260)), Vector((0, 0, 200)), 30)
shot('top_down', L + Vector((-3, -4, 1.2)), Vector((L.x, -60, 0)), 18)
shot('roof_top', L + Vector((-5, -7, 1.0)), L + Vector((1, 2, -0.5)), 24)
shot('street', Vector((L.x + 4, -29.5, 1.6)), Vector((L.x - 40, -40, 12)), 22)
shot('street_up', Vector((L.x - 3, -30, 1.4)), Vector((L.x + 1, -22, 60)), 18)

# ---- 4. the button (man stands beside it for scale)
if not want or any(w.startswith('button') for w in want):
    props.press(cap, 200, 4)
    sc.frame_set(3)
    hide = lambda v: [setattr(o, 'hide_render', v) for o in meshes]
    hide(True)
    shot('button', BUTTON_AT + Vector((0.4, -6.2, 1.3)), BUTTON_AT + Vector((0, 0, 0.85)), 35)
    hide(False)
    # shot 2 gag framing: he stands in front of the button facing it (heading 180 = facing +Y)
    pose('idle_still', 1.0, BUTTON_AT + Vector((0.0, -0.62, 0)), 180)
    cast.face(meshes, cast.FACES['bliss'])
    mid = BUTTON_AT + Vector((0.0, -0.45, 1.05))
    # (a) close side view, head to knees: camera 45 deg off his profile toward the button's face
    shot('button_gag_close', mid + Vector((1.516, -0.875, 0.05)), mid + Vector((0.0, -0.1, -0.05)), 30)
    # (b) a bit wider 3/4, head to feet, the whole word readable
    shot('button_gag_wide', mid + Vector((1.7, -2.9, 0.0)), mid + Vector((-0.2, 0.0, -0.15)), 35)
    hide(True)
    sc.frame_set(210)
    shot('button_pressed', BUTTON_AT + Vector((0.4, -6.2, 1.3)), BUTTON_AT + Vector((0, 0, 0.85)), 35)
    hide(False)
    sc.frame_set(3)
    cast.face(meshes, cast.FACES['neutral'])

# ---- 5. premiere backdrop with the man flexing
if not want or 'backdrop' in want:
    pose('cheer', 3.95, BACKDROP_AT + Vector((0, -0.9, 0)), 0)
    cast.face(meshes, cast.FACES['proud'])
    shot('backdrop', BACKDROP_AT + Vector((0.0, -6.0, 1.3)), BACKDROP_AT + Vector((0, -0.6, 1.15)), 32)

# ---- 6. phone on the tripod on the ledge
shot('phone_tripod', PHONE_AT + Vector((0.25, -0.55, 0.35)), PHONE_AT + Vector((0, 0, 0.17)), 45)
shot('phone_tripod_back', PHONE_AT + Vector((-0.2, 0.55, 0.3)), PHONE_AT + Vector((0, 0, 0.17)), 45)

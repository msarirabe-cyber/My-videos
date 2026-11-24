"""Checkpoint 1 stills: python stills.py <which> <outdir>
which: cast | room | asleep | stairs | street"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
from mathutils import Vector, Matrix
import shotlib as L
from shotlib import chars, mocap, S, P

which, out = sys.argv[-2], sys.argv[-1]
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scn, cam = L.scene(samples=48)


def render(name):
    scn.render.filepath = os.path.join(out, name + '.png')
    bpy.ops.render.render(write_still=True)


def build_house(night=True):
    R = S.build_room(); S.build_walls(); S.build_window(); S.build_stairs(); S.build_outside()
    car = S.place_police_car()
    Lt = S.lights_night(scn) if night else S.lights_day(scn)
    # warm glow in the lamp shade
    if night:
        for k in ('Object_8',):
            for m in R[k].data.materials:
                b = m.node_tree.nodes.get('Principled BSDF')
                if b:
                    b.inputs['Emission Color'].default_value = (1.0, 0.65, 0.35, 1); b.inputs['Emission Strength'].default_value = 1.5
    tv = P.make_tv(); tv.location = (1.98, -4.62, 0.77)
    return R, Lt, tv


def stand(c, at, heading, clip='idle_still', t0=0.5, t1=2.5, floor_z=0.0, frame=30):
    seq = mocap.Sequence(); seq.add(clip, start=t0, end=t1)
    res = L.apply(c, seq, at=at, heading=heading, floor_z=floor_z)
    return res


def lie_on_couch(c, center=(1.95, -0.80), seat=0.635, head_dir=+1):
    """lay_down mocap (sitting -> lying) with the floor at the couch seat height, turned so the body lies
    along the couch (head toward +x) and centred on the seat"""
    seq = mocap.Sequence(); seq.add('lay_down', start=5.0, end=12.6)
    res = L.apply(c, seq, at=(0, 0), heading=0, floor_z=0)
    mocap.fix_floor(c.arm, res)
    f = len(res.M) - 1
    head = L.joint(res, 'Head', f); feet = (L.joint(res, 'LeftFoot', f) + L.joint(res, 'RightFoot', f)) / 2
    d = head - feet
    ang = math.degrees(math.atan2(d[1], d[0]))
    want = 0 if head_dir > 0 else 180
    res.holder.matrix_world = Matrix.Rotation(math.radians(want - ang), 4, 'Z') @ res.holder.matrix_world
    bpy.context.view_layer.update()
    head = L.joint(res, 'Head', f); feet = (L.joint(res, 'LeftFoot', f) + L.joint(res, 'RightFoot', f)) / 2
    mid = (head + feet) / 2
    res.holder.matrix_world = Matrix.Translation((center[0] - mid[0], center[1] - mid[1], seat)) @ res.holder.matrix_world
    bpy.context.view_layer.update()
    return res


if which == 'cast':
    w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.02, 0.025, 0.04, 1)
    S.block('floor', (-6, -6, -0.02), (6, 6, 0), S.noisy(S.mat('fl', (0.25, 0.24, 0.23), 0.7)), 0)
    L.rim((2.5, -4, 3.5), (0, 0, 1), 900, (1.0, 0.92, 0.85), 3, 'key')
    L.rim((-3, 3, 3), (0, 0, 1.2), 700, (0.6, 0.7, 1.0), 2, 'rimL')
    L.rim((3, 3, 3), (0, 0, 1.2), 500, (0.6, 0.7, 1.0), 2, 'rimR')
    people = [('burglar', -1.6), ('dad', -0.8), ('mom', 0.0), ('kid', 0.8), ('cop', 1.6)]
    cs = {}
    for name, x in people:
        c = getattr(chars, 'make_' + name)()
        stand(c, (x, 0), 0)
        cs[name] = c
    scn.frame_set(40)
    L.aim(cam, (0, -6.2, 1.1), (0, 0, 0.92), 40)
    scn.render.resolution_x, scn.render.resolution_y = 1080, 960
    render('01_cast_lineup')
    # burglar faces: sneaky / dreamy / asleep
    scn.render.resolution_x, scn.render.resolution_y = 540, 540
    b = cs['burglar']
    for nm, face in (('02_burglar_face_sneaky', dict(eyesHalf=0.45, smile=0.5)),
                     ('03_burglar_face_dreamy', dict(eyesHalf=0.7, smile=1.0)),
                     ('04_burglar_face_asleep', dict(eyesClosed=1.0, mouthOpen=1.0))):
        chars.set_face(b, eyesClosed=0, eyesHalf=0, mouthOpen=0, smile=0)
        chars.set_face(b, **face)
        hb = b.arm.matrix_world @ b.arm.pose.bones[chars.find_bone(b.arm, 'Head')].head
        L.aim(cam, (hb.x + 0.12, hb.y - 0.7, hb.z + 0.08), (hb.x, hb.y, hb.z + 0.06), 85)
        render(nm)
    for name in ('dad', 'mom', 'kid', 'cop'):
        c = cs[name]
        hb = c.arm.matrix_world @ c.arm.pose.bones[chars.find_bone(c.arm, 'Head')].head
        L.aim(cam, (hb.x + 0.1, hb.y - 0.75, hb.z + 0.05), (hb.x, hb.y, hb.z + 0.05), 70)
        render('05_face_' + name)

elif which == 'room':
    R, Lt, tv = build_house(night=True)
    b = chars.make_burglar()
    res = stand(b, (3.7, -2.45), 90 + 35)           # just inside the window, looking at the TV
    bag = P.make_duffel(); bag.location = (3.35, -2.95, 0.02); bag.rotation_euler = (0, 0, 0.4)
    scn.frame_set(40); chars.set_face(b, eyesHalf=0.4, smile=0.4)
    L.rim((4.3, -1.6, 1.9), (3.7, -2.45, 1.3), 25, (0.55, 0.68, 1.0), 0.4)
    scn.view_settings.exposure = -0.6
    L.aim(cam, (0.2, -0.9, 1.65), (3.0, -3.0, 1.05), 20)
    render('06_room_night_wide')
    L.aim(cam, (2.0, -2.0, 1.4), (1.98, -4.62, 1.0), 24)
    render('07_room_night_tv')

elif which == 'asleep':
    R, Lt, tv = build_house(night=False)
    b = chars.make_burglar()
    res = lie_on_couch(b)
    pil = P.pillow_from_room(R, near=(0.0, -2.35))       # the armchair pillow becomes his "girlfriend"
    f = res.frames[1]
    scn.frame_set(f)
    chest = (L.joint(res, 'Spine1', f - res.frames[0]) + L.joint(res, 'Spine2', f - res.frames[0])) / 2
    mw0 = pil.matrix_world.copy(); pil.parent = None
    _, rq, sc = mw0.decompose()
    pil.matrix_world = Matrix.Translation(Vector(chest) + Vector((0.0, -0.03, 0.13))) @ Matrix.Rotation(math.radians(65), 4, 'X') @ rq.to_matrix().to_4x4() @ Matrix.Diagonal((*sc, 1))
    L.hands_to(res, 0, len(res.M) - 1, {'Left': chest + np.array([0.02, -0.19, 0.16]), 'Right': chest + np.array([0.02, 0.13, 0.2])}, ease=0)
    scn.frame_set(f)
    chars.set_face(b, eyesClosed=1.0, mouthOpen=1.0)
    bag = P.make_duffel(); bag.location = (2.4, -1.75, 0.02); bag.rotation_euler = (0, 0, 0.2)
    tv.location = (0.6, -1.65, 0.02); tv.rotation_euler = (0, 0, math.radians(-20))
    lap = P.make_laptop(); lap.location = (1.55, -2.25, S.surface_z(1.55, -2.25)); lap.rotation_euler = (0, 0, 0.3)
    jb = P.make_jewelry_box(); jb.location = (2.2, -2.05, S.surface_z(2.2, -2.05))
    L.rim((3.6, 0.0, 2.0), (2.2, -0.8, 0.9), 120, (1.0, 0.9, 0.8), 1.0)
    L.aim(cam, (2.0, -3.3, 1.9), (2.0, -0.85, 0.75), 30)
    render('08_asleep_on_couch_morning')
    L.aim(cam, (3.3, -1.5, 1.25), (2.55, -0.8, 0.85), 50)
    render('09_asleep_closeup')

elif which == 'stairs':
    R, Lt, tv = build_house(night=False)
    fam = [('dad', -1.75), ('mom', -2.45), ('kid', -3.15)]
    for name, y in fam:
        c = getattr(chars, 'make_' + name)()
        z = S.stair_height(y)
        stand(c, ((S.STAIR_X[0] + S.STAIR_X[1]) / 2, y), 180, floor_z=z)
    scn.frame_set(40)
    L.rim((-1.0, 0.5, 2.0), (-1.65, -3.0, 1.5), 150, (1.0, 0.95, 0.85), 1.0)
    L.aim(cam, (-0.2, 0.05, 1.3), (-1.65, -2.6, 1.3), 22)
    render('10_family_on_stairs_morning')

elif which == 'street':
    S.build_outside()
    car, parts = S.place_police_car()
    S.lights_day(scn, inside=False)
    cop = chars.make_cop()
    seq = mocap.Sequence(); seq.add('walk', start=0.5, end=3.0)
    res = L.apply(cop, seq, at=(15.0, -4.5), heading=-90)   # walking toward the house (-x)
    scn.frame_set(30)
    L.aim(cam, (6.0, -1.0, 1.6), (17.0, -4.0, 1.0), 26)
    render('11_street_police_car')
    L.aim(cam, (12.0, -10.0, 2.2), (17.5, -3.0, 0.8), 30)
    render('12_police_car_side')

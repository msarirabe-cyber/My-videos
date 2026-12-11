"""Scene 1 (0.0-4.0 s, 120 frames): the open manhole. Camera low behind the hero walking along a bakery
sidewalk; his umbrella tips the standing manhole cover shut; the woman on her phone steps on it without noticing.
FOCUS: the open manhole and the woman's foot."""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import bpy
import kx
import numpy as np
from kx import Seg, Vector, Matrix

N = 120
MH = Vector((0.62, 2.45, 0.0))        # manhole centre


def build(sc):
    kx.sky(1.1, hdri=os.path.join(kx.PH, "hdri/german_town_street.hdr"), rot=200)
    # ---- ground: sidewalk, curb, street
    walk = kx.pbr("sidewalk", "concrete_pavement", scale=0.5, tint_rgb=(0.95, 0.93, 0.9))
    sw = kx.box_uv("Sidewalk", (5.4, 50, 0.16), loc=(-0.1, 10, -0.08), material=walk)
    # the hole: cut with a cylinder
    cut = kx.lathe("hole_cut", [(0.0, -0.6), (0.34, -0.6), (0.34, 0.2), (0.0, 0.2)], segs=48)
    cut.location = MH
    bo = sw.modifiers.new("hole", 'BOOLEAN'); bo.object = cut; bo.operation = 'DIFFERENCE'
    kx.hide(cut)
    shaft = kx.lathe("hole_shaft", [(0.335, -0.02), (0.335, -2.5), (0.0, -2.5)], segs=48,
                     material=kx.mat("shaft", (0.004, 0.0035, 0.003), rough=1.0, spec=0.0), cap=False)
    for z in np.arange(-0.25, -2.4, -0.3):     # ladder rungs inside the shaft
        kx.tube("rung", [MH + Vector((0.25, -0.12, z)), MH + Vector((0.28, 0.0, z)), MH + Vector((0.25, 0.12, z))],
                0.012, segs=8, material=kx.mat("rungm", (0.12, 0.1, 0.08), rough=0.6, metal=0.7))
    shaft.location = MH
    rim = kx.lathe("hole_rim", [(0.335, -0.03), (0.37, -0.03), (0.37, 0.002), (0.345, 0.004), (0.335, 0.0)],
                   segs=48, material=kx.mat("rim", (0.08, 0.075, 0.07), rough=0.5, metal=0.5), cap=False)
    rim.location = MH
    curb = kx.box_uv("Curb", (0.3, 50, 0.18), loc=(-2.95, 10, -0.06), material=kx.pbr("curb", "granite_tile", 1.0))
    st = kx.plane("Street", (14, 60), loc=(-10.1, 10, -0.15), material=kx.pbr("asphalt", "asphalt_02", 0.25),
                  uv_scale=1.0)
    # ---- bakery building on the right, a second one beyond it
    kx.storefront("Bakery", loc=(2.6, 8.0, 0), rot_z=-90)
    kx.storefront("Bakery2", loc=(2.6, 27.0, 0), rot_z=-90)
    for y in (2.0, 21.0, 40.0):
        kx.storefront(f"Across{y}", loc=(-13.0, y, 0), rot_z=90)
    for x in (-8.0, 11.0):
        kx.storefront(f"End{x}", loc=(x, 52.0, 0), rot_z=180)
    # warm light inside the shop windows
    for y in (2.0, 6.0, 10.0):
        kx.light('AREA', f"shop{y}", (3.6, y, 2.6), energy=550, color=(1.0, 0.72, 0.42), size=2.5, target=(2.5, y, 1.0))
    kx.light('SUN', 'sun', (0, 0, 20), rot=(40, 0, 140), energy=2.2, color=(1.0, 0.92, 0.82), size=3)
    # pastries on a display shelf behind the first window (Poly Haven croissants / cakes)
    shelf_m = kx.mat("shelf", (0.35, 0.22, 0.12), rough=0.5)
    for y0 in (0.6, 4.3):
        kx.box_uv("shelf", (0.45, 2.6, 0.04), loc=(3.25, y0 + 1.3, 0.95), material=shelf_m)
        kx.box_uv("shelf2", (0.45, 2.6, 0.04), loc=(3.25, y0 + 1.3, 1.35), material=shelf_m)
        for i in range(6):
            for z in (0.97, 1.37):
                kx.ph_model("croissant", loc=(3.2 + 0.08 * (i % 2), y0 + 0.25 + i * 0.42, z), rot_z=30 * i, scale=1.0)
        kx.ph_model("strawberry_chocolate_cake", loc=(3.25, y0 + 1.3, 1.37), scale=1.0)
    # street lamp at the curb
    kx.ph_model("street_lamp_01", loc=(-2.55, 7.5, 0), rot_z=90)
    kx.ph_model("fire_hydrant", loc=(-2.4, 15.0, 0), rot_z=0)

    # ---- the manhole cover: stands up at the near rim, leaning back; tipped shut at f 40-52
    cover = kx.manhole_cover("Cover")
    hinge = bpy.data.objects.new("CoverHinge", None); sc.collection.objects.link(hinge)
    hinge.location = MH + Vector((0.335, 0, 0.0))
    cover.parent = hinge
    cover.location = (-0.335, 0, 0)
    # open: rotated about X so the cover stands on its near edge, leaning back toward the camera (100 deg)
    kx.keyframe_obj(hinge, 1, rot=(0, 100, 0))
    kx.keyframe_obj(hinge, 36, rot=(0, 100, 0))
    kx.keyframe_obj(hinge, 40, rot=(0, 84, 0))
    kx.keyframe_obj(hinge, 48, rot=(0, 0, 0))
    kx.keyframe_obj(hinge, 54, rot=(0, 3, 0))
    kx.keyframe_obj(hinge, 57, rot=(0, 0, 0))
    kx.keyframe_obj(hinge, 59, rot=(0, 1, 0))
    kx.keyframe_obj(hinge, 61, rot=(0, 0, 0))
    for fc in hinge.animation_data.action.fcurves:
        kps = fc.keyframe_points
        for kp in kps:
            if kp.co.x == 40:
                kp.interpolation = 'QUAD'; kp.easing = 'EASE_IN'
    # the cover's base sits on the hinge line: shift so it rests on the rim (the rim top is at +0.004)
    hinge.location.z = 0.004

    # ---- hero
    hero = kx.spawn("lead", "jacket", "Hero", loc=(0.0, 0.0, 0), heading=180)
    kx.hide(kx.part(hero, "glasses")); kx.hero_look(hero); kx.make_tie(hero)
    U = kx.umbrella(); C = kx.coffee_cup()
    sp = 0.66
    base = [Seg("walk", src=1, at=1, length=90, speed=sp), Seg("walk", src=1 + 89 * sp - 32, at=90, length=31, speed=sp, fade=8)]
    ov = [Seg("drink_coffee", src=60, at=1, length=N, bones=kx.ARM_L, fade=0, hold=True, mirror=True),
          Seg("point", src=318, at=24, length=30, bones=kx.ARM_R, fade=12, fade_out=14, hold=True)]
    out = kx.compose(hero, base, ov, frames=(1, N))
    fr = kx.hold(hero, "R", U, 10); fc_ = kx.hold(hero, "L", C, 10)
    kx.add_hand_pose(out, "R", lambda f: fr); kx.add_hand_pose(out, "L", lambda f: fc_)
    kx.write_pose_action(hero, out, "Hero_act")

    # ---- woman with beige coat, red scarf, phone
    wom = kx.spawn("woman", "jacket", "Woman", loc=(0.62, 5.6, 0), heading=0)
    kx.suit05(kx.part(wom, "casualsuit05"), jacket=(0.80, 0.68, 0.50), trousers=(0.05, 0.05, 0.06), name="wom_suit")
    kx.scarf(wom)
    ph = kx.phone()
    head = ["Neck", "neck02", "neck03", "Head"]
    out = kx.compose(wom, [Seg("walk", src=1, at=1, length=N, speed=0.85)],
                     [Seg("look_at_device", src=150, at=1, length=N, bones=kx.ARM_R + kx.ARM_L + head, fade=0, hold=True)],
                     frames=(1, N))
    fp = kx.hold(wom, "R", ph, 10, thumb_max=30)
    kx.add_hand_pose(out, "R", lambda f: fp)
    kx.add_hand_pose(out, "L", lambda f: kx.hand_pose(kx.RELAXED, "L"))
    kx.write_pose_action(wom, out, "Woman_act")

    # ---- camera: low behind the hero, following him with a slow push
    cam = kx.camera(lens=30)
    kx.cam_path(cam, [(1, (0.55, -2.6, 1.1), (0.45, 4.0, 0.8), 30, 0),
                      (60, (0.35, -1.2, 1.08), (0.5, 5.0, 0.8), 30, 0),
                      (N, (0.05, 0.1, 1.05), (0.4, 6.5, 0.8), 29, 0)])


if __name__ == "__main__":
    kx.main(build, N, "s01")

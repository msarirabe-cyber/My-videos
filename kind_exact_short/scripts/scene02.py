"""Scene 2 (4.0-8.0 s, 120 frames): the toy in the fountain. Eye level across a park fountain, the stone rim
in the foreground; a little girl with pigtails behind the far rim; her rubber duck is drifting out of reach on
the near side. The hero walks past close to camera, reaches over with his umbrella and pushes the duck across the
water to her (small splash). She throws her arms up. FOCUS: the duck, then the girl."""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import bpy
import numpy as np
import kx
from kx import Seg, Vector, Matrix

N = 120
R = 2.2           # basin inner radius
RIM_H = 0.48
WATER_Z = 0.36
DUCK0 = Vector((1.25, -1.15, WATER_Z))
DUCK1 = Vector((-0.05, 1.85, WATER_Z))


def fountain(sc):
    stone = kx.pbr("fstone", "white_sandstone_blocks_02", scale=0.8, tint_rgb=(0.95, 0.9, 0.84))
    # rim: a rounded stone ring (profile revolved), with metre-ish UVs from the lathe (generated)
    prof = [(R, 0.0), (R, RIM_H - 0.06), (R + 0.03, RIM_H - 0.01), (R + 0.12, RIM_H), (R + 0.30, RIM_H),
            (R + 0.39, RIM_H - 0.01), (R + 0.42, RIM_H - 0.06), (R + 0.42, 0.0)]
    rim = kx.lathe("FountainRim", prof, segs=160, material=stone, cap=False)
    uv = rim.data.uv_layers.new()
    for i, l in enumerate(rim.data.loops):
        v = rim.data.vertices[l.vertex_index].co
        a = math.atan2(v.y, v.x)
        uv.data[i].uv = (a * (R + 0.2), v.z + (Vector((v.x, v.y)).length - R))
    floor = kx.lathe("FountainFloor", [(0.0, 0.05), (R + 0.01, 0.05)], segs=96,
                     material=kx.pbr("ftile", "granite_tile", scale=1.5, tint_rgb=(0.55, 0.7, 0.7)), cap=False)
    fuv = floor.data.uv_layers.new()
    for i, l in enumerate(floor.data.loops):
        v = floor.data.vertices[l.vertex_index].co
        fuv.data[i].uv = (v.x, v.y)
    # water surface
    wm = bpy.data.materials.new("water"); wm.use_nodes = True
    nt = wm.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.55, 0.75, 0.75, 1)
    b.inputs['Roughness'].default_value = 0.03
    b.inputs['IOR'].default_value = 1.33
    b.inputs['Transmission Weight'].default_value = 1.0
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 4
    bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.08
    nt.links.new(nz.outputs['Fac'], bm.inputs['Height']); nt.links.new(bm.outputs['Normal'], b.inputs['Normal'])
    # animate the ripple field slowly
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    mp.inputs['Location'].default_value = (0, 0, 0); mp.inputs['Location'].keyframe_insert("default_value", frame=1)
    mp.inputs['Location'].default_value = (0.25, 0.4, 0.3); mp.inputs['Location'].keyframe_insert("default_value", frame=N)
    water = kx.lathe("Water", [(0.0, WATER_Z), (R + 0.005, WATER_Z)], segs=96, material=wm, cap=False)
    # basin tint below the water so it reads teal
    # centre column + jet at the left of frame
    col = kx.lathe("Column", [(0.0, 0.0), (0.35, 0.0), (0.33, 0.25), (0.2, 0.35), (0.16, 1.0), (0.4, 1.12),
                              (0.42, 1.2), (0.0, 1.22)], segs=48, material=stone)
    col.location = (-1.25, 0.6, 0)
    jm = bpy.data.materials.new("jet"); jm.use_nodes = True
    jb = jm.node_tree.nodes['Principled BSDF']
    jb.inputs['Base Color'].default_value = (0.9, 0.95, 1.0, 1); jb.inputs['Transmission Weight'].default_value = 0.85
    jb.inputs['Roughness'].default_value = 0.25; jb.inputs['IOR'].default_value = 1.33
    jet = kx.lathe("Jet", [(0.0, 1.2), (0.09, 1.2), (0.07, 2.4), (0.05, 3.2), (0.0, 3.3)], segs=24, material=jm)
    jet.location = (-1.25, 0.6, 0)
    fall = kx.lathe("JetFall", [(0.0, 1.2), (0.42, 1.22), (0.75, 0.9), (0.95, 0.4), (0.97, 0.36)], segs=48,
                    material=jm, cap=False)
    fall.location = (-1.25, 0.6, 0)
    return rim


def duck():
    """rubber duck: Poly Haven rubber_duck_toy (CC0) if present, else a built one"""
    try:
        root, new = kx.ph_model("rubber_duck_toy", scale=1.0)
        mn, mx = kx.bbox(new)
        s = 0.10 / max(mx.z - mn.z, 1e-3)
        root.scale = (s, s, s)
        return root
    except Exception:
        y = kx.mat("duckm", (0.95, 0.75, 0.05), rough=0.3)
        b = kx.lathe("DuckBody", [(0.0, 0.0), (0.04, 0.005), (0.05, 0.025), (0.04, 0.05), (0.0, 0.055)], 32, y)
        b.scale = (1.3, 1.0, 1.0)
        h = kx.lathe("DuckHead", [(0.0, 0.0), (0.025, 0.01), (0.026, 0.03), (0.0, 0.05)], 24, y)
        h.location = (0.035, 0, 0.04)
        o = kx.mat("beak", (0.95, 0.35, 0.02), rough=0.3)
        bk = kx.lathe("Beak", [(0.0, 0.0), (0.01, 0.0), (0.0, 0.025)], 12, o)
        bk.location = (0.058, 0, 0.065); bk.rotation_euler = (0, math.radians(90), 0)
        root = bpy.data.objects.new("Duck", None); bpy.context.scene.collection.objects.link(root)
        for p in (b, h, bk):
            p.parent = root
        return root


def splash(sc, at, f0):
    """small splash: a few droplets thrown up + 2 expanding ripple rings"""
    wm = bpy.data.materials["jet"]
    rng = np.random.default_rng(3)
    for i in range(14):
        d = kx.lathe(f"drop{i}", [(0.0, -0.008), (0.007, 0.0), (0.0, 0.009)], 10, wm)
        a = rng.uniform(0, 2 * math.pi); sp = rng.uniform(0.4, 1.0); up = rng.uniform(1.2, 2.2)
        for k in range(0, 18):
            t = k / 30.0
            p = at + Vector((math.cos(a) * sp * t, math.sin(a) * sp * t, up * t - 4.9 * t * t))
            if p.z < WATER_Z - 0.01:
                d.scale = (0.001,) * 3
            else:
                d.scale = (1, 1, 1)
            d.location = p
            d.keyframe_insert("location", frame=f0 + k); d.keyframe_insert("scale", frame=f0 + k)
        d.scale = (0.001,) * 3; d.keyframe_insert("scale", frame=f0 - 1); d.keyframe_insert("scale", frame=f0 + 19)
        d.location = at
    for j, (delay, rmax) in enumerate(((0, 0.6), (6, 0.45))):
        ring = kx.tube(f"ripple{j}", [Vector((math.cos(a), math.sin(a), 0)) for a in np.linspace(0, 2 * math.pi, 49)],
                       0.04, segs=6, material=wm, cap=False)
        ring.location = at + Vector((0, 0, -0.03))
        ring.scale = (0.01, 0.01, 0.2); ring.keyframe_insert("scale", frame=f0 + delay)
        ring.scale = (rmax, rmax, 0.05); ring.keyframe_insert("scale", frame=f0 + delay + 30)
        ring.scale = (0.001, 0.001, 0.001); ring.keyframe_insert("scale", frame=f0 + delay - 1)
        ring.keyframe_insert("scale", frame=f0 + delay + 31)


def pigtails(rig, rgb=(0.05, 0.03, 0.02)):
    """two short pigtails with blue hair ties, parented to the head (rest-pose fit)"""
    P = rig.pose.bones; W = rig.matrix_world
    rig.data.pose_position = 'REST'; bpy.context.view_layer.update()
    hd = W @ P["Head"].head; ht = W @ P["Head"].tail
    up = (ht - hd).normalized()
    side = (W.to_3x3() @ Vector((1, 0, 0))).normalized()
    back = (W.to_3x3() @ Vector((0, 1, 0))).normalized()
    hm = kx.mat("pigtail", rgb, rough=0.6, spec=0.3)
    tie = kx.mat("tie", (0.1, 0.3, 0.8), rough=0.4)
    objs = []
    top = hd + up * 0.10
    for s in (-1, 1):
        root = top + side * s * 0.075 + back * 0.01
        pts = [root + side * s * 0.02 * k + up * (0.012 * k - 0.02 * k * k) for k in range(0, 7)]
        pts = [root + side * s * (0.035 * t) - up * (0.09 * t * t) + back * 0.01 * t for t in np.linspace(0, 1.2, 9)]
        objs.append(kx.tube("pigtail", pts, lambda t: 0.022 * (1 - 0.55 * t) + 0.004, segs=12, material=hm))
        r = kx.tube("hairtie", [pts[0] + side * s * 0.008 + (side * s).cross(up) * 0.018 * math.cos(a) + up * 0.018 * math.sin(a)
                                for a in np.linspace(0, 2 * math.pi, 17)], 0.006, segs=6, material=tie, cap=False)
        objs.append(r)
    for ob in objs:
        mw = ob.matrix_world.copy()
        ob.parent = rig; ob.parent_type = 'BONE'; ob.parent_bone = "Head"
        bpy.context.view_layer.update(); ob.matrix_world = mw
    rig.data.pose_position = 'POSE'
    return objs


def build(sc):
    kx.sky(1.1, hdri=os.path.join(kx.PH, "hdri/hansaplatz.hdr"), rot=40)
    kx.light('SUN', 'sun', (0, 0, 20), rot=(48, 0, -35), energy=2.4, color=(1.0, 0.93, 0.84), size=3)
    # plaza paving
    pav = kx.pbr("plaza", "pavement_03", scale=0.5, tint_rgb=(0.92, 0.9, 0.88))
    kx.plane("Plaza", (60, 60), loc=(0, 0, 0), material=pav)
    fountain(sc)
    # park trees and buildings behind
    for x, y, s in ((-7, 9, 1.0), (-2.5, 12, 1.1), (4, 10, 0.9), (9, 13, 1.0), (-11, 14, 1.0), (14, 8, 1.0)):
        kx.ph_model("jacaranda_tree", loc=(x, y, 0), rot_z=37 * x, scale=s)
    for x in (-18, 1, 20):
        kx.storefront(f"Park{x}", loc=(x, 30, 0), rot_z=180)
    for y in (8.0, 20.0):
        kx.ph_model("street_lamp_02", loc=(-5.5 + y * 0.2, y * 0.4 + 3, 0))
    kx.ph_model("modular_street_seating", loc=(6.5, 4.5, 0), rot_z=200)

    # ---- duck: drifting near the hero's side, pushed across f62-100
    dk = duck()
    dk.location = DUCK0 + Vector((0.03, -0.02, 0)); dk.rotation_euler = (0, 0, math.radians(200))
    kx.keyframe_obj(dk, 1, loc=dk.location.copy(), rot=(0, 0, 200))
    kx.keyframe_obj(dk, 60, loc=DUCK0, rot=(0, 0, 205))
    kx.keyframe_obj(dk, 63, loc=DUCK0 + (DUCK1 - DUCK0) * 0.06 + Vector((0, 0, 0.02)), rot=(8, 0, 215))
    kx.keyframe_obj(dk, 100, loc=DUCK1, rot=(0, 0, 300))
    kx.keyframe_obj(dk, N, loc=DUCK1 + Vector((0.02, 0.03, 0)), rot=(0, 0, 305))
    # bob
    dk.animation_data.action.fcurves.find("location", index=2).modifiers.new('NOISE').strength = 0.006
    splash(sc, DUCK0 + Vector((0.12, -0.12, 0.0)), 61)

    # ---- girl behind the far rim
    girl = kx.spawn("kid", "default", "Girl", loc=(0.0, R + 0.62, 0), heading=0)
    pigtails(girl)
    for o in kx.meshes(girl):
        if "suit" in o.name.lower():
            kx.recolor(o, (0.22, 0.42, 0.75))
    kx.compose(girl, [Seg("idle", src=30, at=1, length=88, speed=0.8),
                      Seg("cheer", src=100, at=88, length=33, speed=0.9, fade=10)], frames=(1, N))

    # ---- hero walks past in the right foreground, umbrella reaches the duck at f48-80
    h = -7.0
    hero = kx.spawn("lead", "jacket", "Hero", loc=(3.25, 3.3, 0), heading=h)
    kx.hide(kx.part(hero, "glasses")); kx.hero_look(hero); kx.make_tie(hero)
    U = kx.umbrella(); C = kx.coffee_cup()
    sp = 0.7
    ov = [Seg("drink_coffee", src=60, at=1, length=N, bones=kx.ARM_L, fade=0, hold=True, mirror=True),
          Seg("point", src=318, at=46, length=36, bones=kx.ARM_R, fade=12, fade_out=14, hold=True)]
    out = kx.compose(hero, [Seg("walk", src=1, at=1, length=N, speed=sp)], ov, frames=(1, N))
    fr = kx.hold(hero, "R", U, 10); fc_ = kx.hold(hero, "L", C, 10)
    kx.add_hand_pose(out, "R", lambda f: fr); kx.add_hand_pose(out, "L", lambda f: fc_)
    kx.write_pose_action(hero, out, "Hero_act")

    # ---- camera: eye level across the rim, slow slide right-to-left following the duck
    cam = kx.camera(lens=32)
    kx.cam_path(cam, [(1, (1.9, -4.35, 0.95), (0.4, 1.6, 0.75), 32, 0),
                      (60, (1.75, -4.4, 0.93), (0.5, 1.2, 0.72), 32, 0),
                      (N, (1.45, -4.45, 0.92), (0.1, 1.8, 0.75), 33, 0)])


if __name__ == "__main__":
    kx.main(build, N, "s02")

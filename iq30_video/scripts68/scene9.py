"""SCENE 9 "the subscribe line" (9.3 s, 279 frames, 30 fps). Street lined with buildings; "You" (psx_walk_cycle_man)
on the road, a plain red push-button on a pedestal in front of him.
SH1 f1-42     0.00-1.40 "You" looks into the lens, slow push-in; cone-hat man strolls past behind. FOCUS You
SH2 f43-132   1.40-4.40 taps his temple, then points at the lens (~3.6); lateral slide. FOCUS his challenge
SH3 f133-171  4.40-5.70 crane down from his hand to the big red button. FOCUS the button
SH4 f172-279  5.70-9.30 wide: 30 IQ people miss the button; You shrugs; slow pull-back. FOCUS people missing it"""
import sys, os, math, random
sys.path.insert(0, '/home/user/My-videos/iq30_video/scripts68')
sys.path.insert(0, '/home/user/My-videos/mocap')
import bpy, numpy as np
from mathutils import Vector
from common import *
import mocap, sets as S, props68 as P, cast as C
import scene6 as S6, scene6b as B
from scene6 import sec, FPS, cam_path
from scene8 import key_hidden, children_all, marker, run, steady_head

SH = [(1, 42), (43, 132), (133, 171), (172, 279)]
END = 279
BX, BY = 0.85, -1.55      # button


def button(loc):
    """Plain big red push-button on a short pedestal: chrome ring, glossy red dome, no text (~0.55 m tall)."""
    parts = []
    base = P._cyl('BtnBase', 0.20, 0.04, (0, 0, 0.02), mat('BtnBaseM', (0.12, 0.12, 0.13), rough=0.4, metal=0.5), verts=40, bevel=0.01)
    col = P._cyl('BtnPost', 0.11, 0.42, (0, 0, 0.25), mat('BtnPostM', (0.85, 0.85, 0.83), rough=0.35, metal=0.2), verts=40, bevel=0.01)
    top = P._cyl('BtnHousing', 0.17, 0.06, (0, 0, 0.49), mat('BtnHouseM', (0.10, 0.10, 0.11), rough=0.3, metal=0.4), verts=48, bevel=0.012)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.135, minor_radius=0.014, location=(0, 0, 0.523))
    ring = bpy.context.object
    ring.name = 'BtnRing'
    ring.data.materials.append(mat('Chrome', (0.9, 0.9, 0.92), rough=0.08, metal=1.0))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, segments=40, ring_count=20, location=(0, 0, 0.52))
    dome = bpy.context.object
    dome.name = 'BtnDome'
    dome.scale = (1, 1, 0.55)
    for v in dome.data.vertices:
        if v.co.z < 0:
            v.co.z = 0
    for p in dome.data.polygons:
        p.use_smooth = True
    dome.data.materials.append(mat('BtnRed', (0.85, 0.03, 0.03), rough=0.12, emit=((1.0, 0.1, 0.05), 0.35)))
    for o in (base, col, top, ring, dome):
        for p in o.data.polygons:
            p.use_smooth = True
        parts.append(o)
    root = bpy.data.objects.new('Button', None)
    bpy.context.scene.collection.objects.link(root)
    for o in parts:
        o.parent = root
    root.location = loc
    return root, parts


def cone_hat(name='ConeHat'):
    """Traffic cone (orange, white reflective band) worn as a hat, ~45 cm."""
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.13, radius2=0.025, depth=0.42, location=(0, 0, 0.21))
    c = bpy.context.object
    c.name = name
    c.data.materials.append(mat('ConeOrange', (0.95, 0.35, 0.03), rough=0.5))
    b = c.modifiers.new('b', 'BEVEL')
    b.width = 0.006
    b.segments = 2
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.088, depth=0.06, location=(0, 0, 0.23))
    band = bpy.context.object
    band.name = name + '_band'
    band.scale = (1.0, 1.0, 1.0)
    band.data.materials.append(mat('ConeWhite', (0.95, 0.95, 0.95), rough=0.3))
    band.parent = c
    for o in (c, band):
        for p in o.data.polygons:
            p.use_smooth = True
    return c


def build():
    sc = reset()
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, END
    daylight(1.1, sun_rot=(math.radians(50), 0, math.radians(-30)), sky_str=0.8)
    S.street(length=110.0)
    # "You"
    ya, ym = load_char('walk', 'You', loc=(0, 0, 0), height=1.78)
    n = END
    ry, Ty = B.compose(ya, 1, n, (0.0, 0.0), 0, [('idle_still', 1.0, 1.0 + 6.0, 0.3, 1.0), ('shrug', 0.3, 3.0, 0.4, 1.0),
                                                 ('idle_still', 4.0, 6.0, 0.4, 1.0)],
                       overrides=[('Right', [('idle_still', 1.0, 2.6, 0.3, 1.0), ('point', 0.6, 0.6 + 3.2, 0.4, 1.0), ('idle_still', 3.0, 8.0, 0.4, 1.0)])],
                       name='you')
    B.write(ry, Ty, 1, 'you')
    steady_head(ry, 0.75)
    # button in front of him (he points at the lens, then the camera finds the button)
    broot, bparts = button((BX, BY, 0.0))
    # cone-hat man strolling behind (shot 1)
    ca, cm = C.make(C.CAST[5], loc=(-4.0, 3.0, 0))
    run(ca, 1, [('walk', 0.4, 0.4 + 2.2, 0.3, 1.0)], (-4.0, 3.0), 90, name='coneman', pad_to=SH[0][1] + 5)
    sc.frame_set(1)
    hb = ca.pose.bones['mixamorig:Head']
    hat = cone_hat()
    top = ca.matrix_world @ hb.tail
    hat.location = (top.x, top.y, top.z - 0.03)
    bpy.context.view_layer.update()
    B.attach(hat, ca, hb.name, 1)
    key_hidden(children_all(ca) + [cm] + children_all(hat), (1, SH[0][1]))
    # the 30 IQ people missing the button (shot 4)
    crowd = []
    # 1: walks straight past, staring up
    a, m = C.make(C.CAST[2], loc=(-2.6, -2.6, 0))
    run(a, SH[3][0], [('walk', 0.4, 0.4 + 3.7, 0.3, 0.9)], (-2.6, -2.6), 90, name='iq1', pad_to=END - SH[3][0] + 1)
    crowd += children_all(a) + [m]
    # 2: down on one knee searching the ground the wrong side
    a, m = C.make(C.CAST[0], loc=(-1.6, -1.2, 0))
    r2, T2 = B.compose(a, SH[3][0], END - SH[3][0] + 1, (-1.6, -1.2), 120, [('kneel', 0.6, 4.4, 0.3, 1.0)], name='iq2')
    B.write(r2, T2, SH[3][0], 'iq2')
    steady_head(r2, 0.75)
    crowd += children_all(a) + [m]
    # 3: looks around, baffled
    a, m = C.make(C.CAST[4], loc=(2.4, -0.6, 0))
    r3, T3 = B.compose(a, SH[3][0], END - SH[3][0] + 1, (2.4, -0.6), -110, [('look_around', 0.5, 4.3, 0.3, 1.0)], name='iq3')
    B.write(r3, T3, SH[3][0], 'iq3')
    steady_head(r3, 0.75)
    crowd += children_all(a) + [m]
    # 4: shrugs right beside the button
    a, m = C.make(C.CAST[3], loc=(BX + 0.75, BY - 0.55, 0))
    r4, T4 = B.compose(a, SH[3][0], END - SH[3][0] + 1, (BX + 0.75, BY - 0.55), 30,
                       [('idle_still', 2.0, 3.6, 0.3, 1.0), ('shrug', 0.3, 3.0, 0.4, 1.0)], name='iq4')
    B.write(r4, T4, SH[3][0], 'iq4')
    steady_head(r4, 0.75)
    crowd += children_all(a) + [m]
    key_hidden(crowd, (SH[3][0], END))

    # cameras
    sc.frame_set(20)
    hd = ya.matrix_world @ ya.pose.bones['Head'].head
    c1 = camera((0, 0, 0), (0, 0, 0), lens=40, name='Cam1')
    cam_path(c1, [(1, (0.15, -2.9, 1.66), (0.0, 0.0, hd.z - 0.05), 40),
                  (SH[0][1], (0.10, -2.1, 1.66), (0.0, 0.0, hd.z - 0.04), 45)])
    marker(sc, 1, c1)
    c2 = camera((0, 0, 0), (0, 0, 0), lens=35, name='Cam2')
    cam_path(c2, [(SH[1][0], (-0.9, -2.3, 1.55), (0.0, 0.0, 1.35), 35),
                  (SH[1][1], (0.35, -2.5, 1.50), (0.0, 0.0, 1.35), 35)])
    marker(sc, SH[1][0], c2)
    c3 = camera((0, 0, 0), (0, 0, 0), lens=35, name='Cam3')
    cam_path(c3, [(SH[2][0], (0.55, -2.7, 1.55), (0.2, -0.45, 1.35), 35),
                  (sec(5.0), (BX - 0.35, BY - 1.25, 1.05), (BX, BY, 0.55), 38),
                  (SH[2][1], (BX - 0.25, BY - 1.05, 0.90), (BX, BY, 0.52), 40)])
    marker(sc, SH[2][0], c3)
    c4 = camera((0, 0, 0), (0, 0, 0), lens=28, name='Cam4')
    cam_path(c4, [(SH[3][0], (BX + 0.2, BY - 4.0, 1.9), (BX - 0.2, BY + 0.6, 0.8), 28),
                  (END, (BX + 0.3, BY - 6.2, 3.0), (BX - 0.2, BY + 0.6, 0.8), 26)])
    marker(sc, SH[3][0], c4)
    sc.camera = c1
    return sc


if __name__ == '__main__':
    build()
    bpy.ops.wm.save_as_mainfile(filepath=REPO + '/iq30_video/scripts68/_src/scene9.blend')
    print('SAVED')

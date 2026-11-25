"""STYLE.md style test: 3 stills with existing repo assets."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import look, toon, chars, props
OUT = '/home/user/My-videos/bag_short/stills/style_test'; os.makedirs(OUT, exist_ok=True)
A = '/home/user/My-videos/assets/buildings/'


def import_usd(path, target_h=None, target_w=None):
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=path)
    objs = [o for o in bpy.data.objects if o not in before]
    tops = [o for o in objs if o.parent is None]
    root = bpy.data.objects.new('set', None); bpy.context.scene.collection.objects.link(root)
    for o in tops:
        o.parent = root
    bpy.context.view_layer.update()
    ms = [o for o in objs if o.type == 'MESH']
    pts = [o.matrix_world @ Vector(c) for o in ms for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    s = 1.0
    if target_h:
        s = target_h / (hi.z - lo.z)
    elif target_w:
        s = target_w / max(hi.x - lo.x, hi.y - lo.y)
    root.scale = (s, s, s)
    root.location = (-(lo.x + hi.x) / 2 * s, -(lo.y + hi.y) / 2 * s, -lo.z * s)
    bpy.context.view_layer.update()
    print(path, 'dims', (hi - lo), 'scale', s)
    return root, ms


def man(at=(0, 0, 0), heading=0):
    ch = chars.cool_man('man', 1.8, at)
    chars.pose_idle(ch, 'idle_standing', 0.2, 3.0, at=at[:2], heading=heading)
    return ch


def finish(sunset=True):
    toon.toonify_objects([o for o in bpy.data.objects if o.type == 'MESH'])
    toon.lineart('ink', thickness=3)
    look.compositor_grain()


s = None
# 1. close-up, warm sunset
bpy.ops.wm.read_factory_settings(use_empty=True)
look.setup((720, 1280), 12); look.world_sunset()
ch = man(); bpy.context.scene.frame_set(20)
look.light('SUN', (0, 0, 10), (-3, -0.6, 8.2), 1.1, (1.0, 0.62, 0.35), name='sunset')
look.light('SUN', (0, 0, 10), (2, 2, 9.3), 0.6, (0.45, 0.55, 1.0), name='skyfill')
finish()
cam = look.camera()
hz = (ch['arm'].matrix_world @ chars.bone(ch, 'Head_').head).z
look.aim(cam, (0.25, -0.75, hz + 0.06), (0, 0, hz + 0.04), lens=55)
bpy.context.scene.render.filepath = OUT + '/1_closeup_sunset.png'; bpy.ops.render.render(write_still=True)

# 2. full body on a street at sunset (old_apartment_building)
bpy.ops.wm.read_factory_settings(use_empty=True)
look.setup((720, 1280), 12); look.world_sunset()
root, ms = import_usd(A + 'old_apartment_building/Old_Apartment_Building.usdz', target_h=16)
root.location.y += 9
bpy.ops.mesh.primitive_plane_add(size=80); fl = bpy.context.object
fl.data.materials.append(props.mat('street', (0.32, 0.30, 0.30), 0.7))
ch = man((0, 0, 0)); bpy.context.scene.frame_set(20)
look.light('SUN', (0, 0, 10), (-3, -1.5, 8.0), 1.1, (1.0, 0.62, 0.35), name='sunset')
look.light('SUN', (0, 0, 10), (2, 2, 9.3), 0.5, (0.45, 0.55, 1.0), name='skyfill')
finish()
cam = look.camera()
look.aim(cam, (1.2, -5.5, 1.3), (0, 0, 1.6), lens=28)
bpy.context.scene.render.filepath = OUT + '/2_street_sunset.png'; bpy.ops.render.render(write_still=True)

# 3. night interior, warm lamp + blue shadows (living_room)
bpy.ops.wm.read_factory_settings(use_empty=True)
look.setup((720, 1280), 12); look.world_night(strength=0.4)
root, ms = import_usd(A + 'living_room/Living_Room.usdz', target_w=8.21)
ch = man((0, 0, 0)); bpy.context.scene.frame_set(20)
look.light('POINT', (1.2, -0.8, 1.7), (0, 0, 1), 120, (1.0, 0.62, 0.32), size=0.1, name='lamp')
look.light('SUN', (0, 0, 10), (1, 0.3, -0.3), 0.25, (0.4, 0.5, 1.0), name='moonwindow')
finish()
cam = look.camera()
look.aim(cam, (0.5, -2.2, 1.5), (0, 0.5, 1.1), lens=22)
bpy.context.scene.render.filepath = OUT + '/3_night_interior.png'; bpy.ops.render.render(write_still=True)

"""Builds the whole Invisible Statue scene (both sets, props, characters).
Used by the stills and (later) the animation scripts."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, '/home/user/My-videos/mocap')
import bpy, numpy as np
from mathutils import Vector, Matrix
import sets, props, chars, mocap

# ---- hall layout (metres; the stage end is +Y, the crowd faces +Y)
PED = Vector((0.0, 3.2, 0.0))          # white pedestal (the invisible statue)
LECT = Vector((-2.7, 3.9, 0.0))         # auctioneer's rostrum
CONSOLE = Vector((0.95, 2.42, 0.0))     # table where the buyer counts the money
ROW0 = 0.6                              # first chair row y


def apply(arm, seq, at, heading, start_frame=1):
    """mocap.apply, but `at` is the true world (x, y) of the hips: mocap.apply
    also rotates `at` by `heading` about the origin, so pre-rotate it back."""
    # move the rig itself to `at` first, then let mocap start where it stands
    top = arm
    while top.parent is not None:
        top = top.parent
    if arm.animation_data:
        arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0)
    bpy.context.view_layer.update()
    hb = next(b for b in arm.pose.bones if b.name.split(':')[-1].split('_')[0] == 'Hips')
    hw = arm.matrix_world @ hb.head
    top.location.x += at[0] - hw.x; top.location.y += at[1] - hw.y
    bpy.context.view_layer.update()
    return mocap.apply(arm, seq, start_frame=start_frame, at=None, heading=heading)


def world_and_render(res=(720, 1280), samples=32):
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'
    scn.cycles.samples = samples; scn.cycles.use_denoising = True
    scn.cycles.max_bounces = 6; scn.cycles.diffuse_bounces = 3; scn.cycles.glossy_bounces = 3
    scn.cycles.transparent_max_bounces = 8
    scn.render.resolution_x, scn.render.resolution_y = res
    scn.render.fps = 30
    scn.render.use_motion_blur = False
    scn.view_settings.view_transform = 'AgX'; scn.view_settings.look = 'AgX - Medium High Contrast'; scn.view_settings.exposure = -0.4
    w = bpy.data.worlds.new('sky'); scn.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes['Background']
    sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'
    sky.sun_elevation = math.radians(38); sky.sun_rotation = math.radians(120); sky.sun_intensity = 0.6
    nt.links.new(sky.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 0.35


def hall_lights(c):
    # daylight through the tall side windows (sun) + soft overhead skylight panels
    bpy.ops.object.light_add(type='SUN', rotation=(math.radians(52), 0, math.radians(-60)))
    s = bpy.context.object; s.name = 'sun'; s.data.energy = 4.5; s.data.angle = math.radians(3)
    s.data.color = (1.0, 0.95, 0.88); sets.move_to([s], c)
    for i, (x, y) in enumerate([(0, 3.0), (0, -1.5), (0, -6), (-4.5, 1), (4.5, 1)]):
        bpy.ops.object.light_add(type='AREA', location=(x, y, 9.5))
        a = bpy.context.object; a.name = f'sky_fill{i}'; a.data.shape = 'RECTANGLE'
        a.data.size = 6; a.data.size_y = 4; a.data.energy = 1100; a.data.color = (0.95, 0.97, 1.0)
        sets.move_to([a], c)


def rim_light(c, name, target, from_dir, energy=350, size=1.2, color=(1.0, 0.92, 0.82)):
    """Rim light behind a character (from_dir = unit vector from the subject to the light)."""
    p = Vector(target) + Vector(from_dir).normalized() * 2.6
    bpy.ops.object.light_add(type='AREA', location=p)
    L = bpy.context.object; L.name = name; L.data.size = size; L.data.energy = energy; L.data.color = color
    L.rotation_euler = (Vector(target) - p).to_track_quat('-Z', 'Y').to_euler()
    sets.move_to([L], c)
    return L


def dress_hall(h):
    c = h['coll']
    hall_lights(c)
    ped, ped_h = props.pedestal(c, PED)
    spot = props.spotlight(c, target=PED + Vector((0, 0, ped_h)), src=PED + Vector((0, -0.6, 7.5)), energy=6000, cone_deg=9)
    bpy.data.objects.remove(spot[2], do_unlink=True)   # no visible beam mesh (it hid the people)
    lect, lect_h = props.lectern(c, LECT, rot_z=math.radians(20))
    console, con_h = props.table_cloth_console(c, CONSOLE, rot_z=0.0)
    chairs, cs = sets.seat_rows(c, ROW0, rows=4, per_side=4, aisle=1.4, dx=0.62, dy=1.0)
    chand = sets.chandeliers(c, [(0, 1.0), (0, -4.5), (-4.0, 1.0), (4.0, 1.0)], 6.2)
    # paintings in gilt frames on the back wall flanking the arch, plants by the stage
    fr1, o1 = sets.import_ph('fancy_picture_frame_01', c, (-5.2, 9.9, 2.4), 0, 1.0, 'frame_L')
    fr2, o2 = sets.import_ph('fancy_picture_frame_02', c, (5.2, 9.9, 2.4), 0, 1.0, 'frame_R')
    for fr, oo in ((fr1, o1), (fr2, o2)):
        lo, hi = sets.bounds(oo); s = 1.6 / max(hi[2] - lo[2], 1e-3); fr.scale = (s,) * 3
    bust, ob = sets.import_ph('marble_bust_01', c, (-4.6, 5.0, 0.0), math.radians(30), 1.0, 'bust')
    for x in (-3.6, 3.6):
        sets.import_ph('potted_plant_01', c, (x, 4.6, 0.0), 0, 1.0, f'plant_{x}')
    gav, gav_head, block = props.gavel(c)
    return dict(ped=ped, ped_h=ped_h, spot=spot, lect=lect, lect_h=lect_h, console=console, con_h=con_h,
                chairs=chairs, chair_info=cs, chand=chand, gavel=gav, gavel_head=gav_head, block=block)


def dress_apartment(a):
    c = a['coll']
    sq = a['square_c']
    # daylight through the window wall (-Y side)
    bpy.ops.object.light_add(type='AREA', location=sets.APT_OFF + Vector((-0.5, -2.25, 1.4)), rotation=(math.radians(-90), 0, 0))
    w = bpy.context.object; w.name = 'apt_window'; w.data.shape = 'RECTANGLE'; w.data.size = 4.5; w.data.size_y = 2.2
    w.rotation_euler = (math.radians(90), 0, 0); w.data.energy = 700; w.data.color = (0.95, 0.97, 1.0)
    sets.move_to([w], c)
    for i, (x, y) in enumerate([(-0.5, 0.0), (2.2, -0.5), (-0.4, -1.2)]):
        bpy.ops.object.light_add(type='AREA', location=sets.APT_OFF + Vector((x, y, 2.2)))
        L = bpy.context.object; L.name = f'apt_ceiling{i}'; L.data.size = 1.8; L.data.energy = 180; L.data.color = (1.0, 0.93, 0.84)
        sets.move_to([L], c)
    # velvet rope square: 5 ft x 5 ft (1.52 m), 4 brass stanchions at the corners
    half = 0.76
    posts = []
    for i, (dx, dy) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1)]):
        st, hook = props.stanchion(c, sq + Vector((dx * half, dy * half, 0)), name=f'stanchion{i}')
        posts.append((st, hook))
    ropes = []
    for i in range(4):
        a_, b_ = posts[i][1], posts[(i + 1) % 4][1]
        ropes.append(props.velvet_rope(c, a_, b_, sag=0.13, name=f'rope{i}'))
    return dict(posts=posts, ropes=ropes, square=sq)


def place_seated(p, chair_src_root, at, heading=180.0):
    """Seat a character: mocap sit (held), then move a real chair under them."""
    seq = mocap.Sequence(30)
    seq.add('sit_down_get_up', start=0.3, end=2.3)
    seq.add('sit_down_get_up', start=4.1, end=4.8, blend=0.4)
    seq.add('sit_down_get_up', start=1.75, end=2.3, blend=0.4, hold=1.5)
    res = apply(p['arm'], seq, at, heading)
    parts = mocap.fit_chair(p['arm'], res, None, back=True)
    seat = parts[0]
    seat_top = seat.location.z + seat.dimensions.z / 2
    yaw = seat.rotation_euler.z
    ctr = seat.location.copy()
    for o in parts:
        bpy.data.objects.remove(o, do_unlink=True)
    return res, ctr, seat_top, yaw


def make_people(h):
    ppl = {}
    for v in ('buyer', 'artist', 'auctioneer', 'crowd1', 'crowd2'):
        ppl[v] = chars.cool_man(v)
    ppl['lady'] = chars.dancer('lady')
    return ppl


def build(include_apartment=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    props.make_textures()
    world_and_render()
    h = sets.build_hall()
    hd = dress_hall(h)
    a = ad = None
    if include_apartment:
        a = sets.build_apartment()
        ad = dress_apartment(a)
    return dict(hall=h, hd=hd, apt=a, ad=ad)


def seat_person(p, chair, info, heading=180.0):
    """Seat character p on grid chair `chair` (facing +Y): mocap sit (held),
    fitted seat measured with mocap.fit_chair, then the real chair is moved +
    scaled so its seat is exactly under the body."""
    hid = [e for e in p.get('extras', {}).values() if e and not e.hide_viewport]
    for e in hid: e.hide_viewport = True          # beards etc. have subdivision: keep them out of the body checks
    rz = chair.rotation_euler.z
    off = Matrix.Rotation(rz, 3, 'Z') @ info['seat_off']
    seat_c = chair.location + off
    res, ctr, seat_top, yaw = place_seated(p, info['src'], at=(seat_c.x, seat_c.y - 0.05), heading=heading)
    s = seat_top / info['seat_z']
    chair.scale = Vector(info['src'].scale) * s
    off = Matrix.Rotation(rz, 3, 'Z') @ (info['seat_off'] * s)
    chair.location = Vector((ctr.x - off.x, ctr.y - off.y, 0.0))
    for e in hid: e.hide_viewport = False
    bpy.context.view_layer.update()
    return res

"""Stills checkpoint renders (characters in the sets, sets, props)."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy
from mathutils import Vector
import build, chars, mocap, props, sets

OUT = sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
B = build.build(include_apartment=True)
hd = B['hd']; scn = bpy.context.scene
P = build.make_people(B['hall'])

def head(p):
    arm = p['arm']; pb = next(b for b in arm.pose.bones if b.name.split(':')[-1].startswith('Head'))
    return arm.matrix_world @ pb.head

# standing people
def stand(p, at, heading, clip='idle_standing', t0=0.5, t1=4.0):
    seq = mocap.Sequence(30); seq.add(clip, start=t0, end=t1)
    return mocap.apply(p['arm'], seq, start_frame=1, at=at, heading=heading)
R = {}
R['buyer'] = stand(P['buyer'], (1.6, 2.2), 35)
R['artist'] = stand(P['artist'], (-0.95, 3.55), -15, 'point', 2.0, 5.5)
f = Vector((math.sin(math.radians(20)), -math.cos(math.radians(20)), 0))
pa = build.LECT - f * 0.5
R['auctioneer'] = stand(P['auctioneer'], (pa.x, pa.y), 20)
# seated crowd
ch = {c.name: c for c in hd['chairs']}
R['crowd1'] = build.seat_person(P['crowd1'], ch['chair_0_-1_1'], hd['chair_info'])
R['lady'] = build.seat_person(P['lady'], ch['chair_0_1_2'], hd['chair_info'])
R['crowd2'] = build.seat_person(P['crowd2'], ch['chair_1_-1_0'], hd['chair_info'])
c = B['hall']['coll']
for k in ('buyer', 'artist', 'auctioneer'):
    hp = head(P[k]); build.rim_light(c, 'rim_' + k, hp + Vector((0, 0, -0.3)), (0.3, 1.0, 0.6), 220)
# money on the console
top = hd['con_h']
for i in range(3):
    props.money_stack(c, 70, build.CONSOLE + Vector((-0.08 + i * 0.03, -0.12 + i * 0.12, top)), math.radians(80 + i * 7), name=f'stack{i}')

cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); scn.collection.objects.link(cam); scn.camera = cam
cam.data.clip_end = 400; cam.data.clip_start = 0.02
def shot(n, loc, tgt, lens, frame=75, res=(720, 1280), samples=40):
    scn.frame_set(frame)
    scn.render.resolution_x, scn.render.resolution_y = res; scn.cycles.samples = samples
    cam.location = loc; cam.data.lens = lens
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    scn.render.filepath = os.path.join(OUT, n + '.png'); bpy.ops.render.render(write_still=True)

bh = head(P['buyer'])
shot('01_buyer_face', bh + Vector((-0.25, -1.1, 0.02)), bh + Vector((0, 0, -0.05)), 70)
shot('02_hall_wide', (0.9, -5.8, 2.6), (0, 2.5, 1.0), 22)
shot('03_pedestal_artist', (-0.2, 0.3, 1.55), (-0.45, 3.4, 1.2), 30)
ah = head(P['auctioneer'])
shot('04_auctioneer', ah + f * 2.4 + Vector((0.5, 0, 0.1)), ah + Vector((0, 0, -0.35)), 40)
shot('05_money_console', build.CONSOLE + Vector((-0.6, -0.7, top + 0.55)), build.CONSOLE + Vector((0, 0, top)), 45)
# apartment: move the buyer there, admiring the square
sq = B['ad']['square']
R['buyer'] = stand(P['buyer'], (sq.x + 1.25, sq.y - 0.6), 120)
bh = head(P['buyer'])
build.rim_light(B['apt']['coll'], 'rim_apt', bh + Vector((0, 0, -0.3)), (-0.5, 1.0, 0.5), 200)
shot('06_apartment_square', sq + Vector((1.9, -1.55, 1.55)), sq + Vector((0.3, 0, 0.45)), 18)
# props studio (far away), on a plain table
PS = Vector((-200, 0, 0)); pc = sets.coll('PROPS')
tbl = props.rounded_box('studio_table', (1.6, 0.9, 0.04), 0.004, pc, PS + Vector((0, 0, 0.74)), props.wood_mat('walnut'))
bpy.ops.object.light_add(type='AREA', location=PS + Vector((0.4, -1.0, 2.0))); L = bpy.context.object; L.data.size = 2; L.data.energy = 300
L.rotation_euler = (PS + Vector((0, 0, 0.76)) - L.location).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.object.light_add(type='AREA', location=PS + Vector((-0.6, 1.0, 1.6))); L = bpy.context.object; L.data.size = 1.5; L.data.energy = 150
L.rotation_euler = (PS + Vector((0, 0, 0.76)) - L.location).to_track_quat('-Z', 'Y').to_euler()
T0 = PS + Vector((0, 0, 0.76))
for i in range(3):
    props.money_stack(pc, 70, T0 + Vector((-0.55 + i * 0.03, -0.18 + i * 0.09, 0)), math.radians(10 + i * 6), name=f'pstack{i}')
nt = props.single_note(pc); nt.location = T0 + Vector((-0.30, -0.25, 0.001)); nt.rotation_euler = (0, 0, math.radians(-15))
g, gh, blk = props.gavel(pc, T0 + Vector((-0.15, 0.15, 0.033)), math.radians(30)); blk.location = T0 + Vector((-0.05, 0.12, 0))
pd = props.paddle(pc); pd.location = T0 + Vector((0.12, 0.05, 0.012)); pd.rotation_euler = (math.radians(90), 0, math.radians(20))
ce = props.certificate(pc); ce.location = T0 + Vector((0.42, 0.25, 0.2)); ce.rotation_euler = (math.radians(-12), 0, math.radians(-10))
tm, bm_ = props.tape_measure(pc); tm.location = T0 + Vector((0.2, -0.3, 0)); tm.rotation_euler = (0, 0, math.radians(200))
bl = props.tape_blade(pc, 0.45, bm_); bl.location = T0 + Vector((0.17, -0.30, 0.001)); bl.rotation_euler = (0, 0, math.radians(200))
shot('07_props', T0 + Vector((0.0, -1.35, 0.75)), T0 + Vector((0, 0.02, 0.08)), 32, res=(1280, 720))
st = props.pedestal(pc, PS + Vector((2.5, 0, 0)))
props.stanchion(pc, PS + Vector((3.5, 0, 0)), 'st_a'); props.stanchion(pc, PS + Vector((4.4, 0, 0)), 'st_b')
props.velvet_rope(pc, PS + Vector((3.5, 0, 0.9)), PS + Vector((4.4, 0, 0.9)), 0.13, name='rope_demo')
bpy.ops.object.light_add(type='AREA', location=PS + Vector((3.4, -2.5, 2.5))); L = bpy.context.object; L.data.size = 3; L.data.energy = 600
L.rotation_euler = (PS + Vector((3.4, 0, 0.6)) - L.location).to_track_quat('-Z', 'Y').to_euler()
shot('08_pedestal_stanchions', PS + Vector((3.4, -4.2, 1.2)), PS + Vector((3.4, 0, 0.6)), 30, res=(1280, 720))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'stills_scene.blend'))

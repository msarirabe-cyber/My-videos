"""Checkpoint 1 stills. Usage: python3 -I stills.py -- outdir [W H samples]"""
import sys, os, math, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import chars, poses, world, sets, actors
from actors import Frame, yaw_facing

args = sys.argv[sys.argv.index('--') + 1:]
OUT = args[0]
W, H, SMP = (int(args[1]), int(args[2]), int(args[3])) if len(args) > 3 else (540, 960, 24)
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
world.render_setup(W, H, SMP)
S = bpy.context.scene
handles = world.build_sets()
P, pm, pacts = chars.load_parker()
cast = {}
for k in ('dad', 'mom', 'son', 'cop1', 'cop2'):
    cast[k] = chars.load_mrman(k, k)
sack = chars.make_sack('sack')
FAR = (200, 200, -50)

STILLS = ['parker_burglar', 'parker_computer', 'family', 'police', 'house_night', 'living_room']
FR = {n: i + 1 for i, n in enumerate(STILLS)}
cams = {}


def hide_all(f, except_=()):
    for k, (r, m, a) in cast.items():
        if k not in except_:
            r.store(f, poses.stand(r.rest_pose()), FAR, 0, hide=True)
    if 'parker' not in except_:
        P.store(f, poses.stand(P.rest_pose()), FAR, 0, hide=True)


# ---------------------------------------------------------------- 1 burglar outfit (night, front yard)
f = FR['parker_burglar']
loc = Vector((-2.6, -3.6, 0))
yaw = yaw_facing(0.35, -1)
p = poses.stand(P.rest_pose())
poses.look(p, yaw=0.15, pitch=0.05)
F = Frame(P, p, loc, yaw)
M = actors.carry_sack_pose(F, 'Right')
poses.relax_arm(p, 'Left', out=0.12, bend=0.35)
P.store(f, p, loc, yaw)
actors.key_obj(sack, f, M, hide=False)
hide_all(f, ('parker',))
c = world.cam('cam_burglar', 35)
c.location = loc + Vector((0.5, -3.3, 1.15))
world.look_at(c, loc + Vector((0, 0, 0.95)))
cams[f] = c
world.set_state('night', f)
world.set_screen(6, 0, f)

# ---------------------------------------------------------------- 2 at the computer (night)
f = FR['parker_computer']
d = sets.DESK
yaw = yaw_facing(-1, 0)
p = P.sample(pacts['sit'], 100)
# where the sit action puts the pelvis relative to the root
F0 = Frame(P, p, (0, 0, 0), yaw)
hip = F0.head_w('Hips')
loc = Vector((d['x'] + 1.17, d['y'], 0)) - Vector((hip.x, hip.y, 0)) + Vector((-0.0, 0, 0))
F = Frame(P, p, loc, yaw)
actors.type_pose(F)
poses.look(p, yaw=0.0, pitch=0.12)
P.store(f, p, loc, yaw)
hipw = F.head_w('Hips')
actors.key_obj(sack, f, actors.sack_on_floor(hipw + F.left * 0.55 + F.fwd * 0.05 - Vector((0, 0, hipw.z)), tilt=0.15), hide=False)
hide_all(f, ('parker',))
c = world.cam('cam_computer', 26)
c.location = Vector((d['x'] + 1.05, d['y'] - 1.7, 1.45))
world.look_at(c, Vector((d['x'] + 0.65, d['y'] + 0.1, d['top'] + 0.3)))
cams[f] = c
world.set_state('night', f)
world.set_screen(6, 0, f)
SEAT = dict(hip=hipw.copy())

# ---------------------------------------------------------------- 3 the family (day, living room)
f = FR['family']
spots = {'dad': ((-2.6, 3.0), 0.0), 'mom': ((-2.0, 3.25), 0.0), 'son': ((-3.2, 3.25), 0.0)}
for k, ((x, y), _) in spots.items():
    r = cast[k][0]
    yaw = yaw_facing(-(x + 2.6) * 0.3, -1)
    p = poses.stand(r.rest_pose())
    r.store(f, p, (x, y, 0), yaw)
hide_all(f, ('dad', 'mom', 'son'))
P.store(f, poses.stand(P.rest_pose()), FAR, 0, hide=True)
c = world.cam('cam_family', 28)
c.location = Vector((-2.6, 0.45, 1.35))
world.look_at(c, Vector((-2.6, 3.1, 0.95)))
cams[f] = c
world.set_state('day', f)
world.set_screen(6, 0, f)
actors.key_obj(sack, f, Matrix.Translation(FAR), hide=True)

# ---------------------------------------------------------------- 4 the police (day, Parker's door)
f = FR['police']
ox, oy = sets.APT['ox'], sets.APT['oy']
for k, x in (('cop1', ox + 0.85), ('cop2', ox + 1.4)):
    r = cast[k][0]
    p = poses.stand(r.rest_pose())
    r.store(f, p, (x, oy - 3.15, 0), yaw_facing(0, 1))
hide_all(f, ('cop1', 'cop2'))
P.store(f, poses.stand(P.rest_pose()), FAR, 0, hide=True)
c = world.cam('cam_police', 30)
c.location = Vector((ox + 1.0, oy - 0.3, 1.6))
world.look_at(c, Vector((ox + 1.12, oy - 3.1, 1.3)))
cams[f] = c
world.set_state('day', f)
actors.key_obj(sack, f, Matrix.Translation(FAR), hide=True)

# ---------------------------------------------------------------- 5 house at night
f = FR['house_night']
hide_all(f)
c = world.cam('cam_house', 24)
c.location = Vector((-6.5, -10.5, 1.4))
world.look_at(c, Vector((-1.5, 0, 3.4)))
cams[f] = c
world.set_state('night', f)
handles['sash'].location = (0, 0, 0)

# ---------------------------------------------------------------- 6 living room (night)
f = FR['living_room']
hide_all(f)
c = world.cam('cam_living', 20)
c.location = Vector((-0.5, 0.6, 1.7))
world.look_at(c, Vector((-4.2, 4.0, 0.9)))
cams[f] = c
world.set_state('night', f)
world.set_screen(6, 0, f)

# bake everything
P.bake([])
for k, (r, m, a) in cast.items():
    r.bake()
world.constant_interp_all()

# chair under Parker (seat height from the sit pose)
S.frame_set(FR['parker_computer'])
dg = bpy.context.evaluated_depsgraph_get()
pants = [m for m in pm if 'bottom' in m.name.lower()][0]
ev = pants.evaluated_get(dg)
me = ev.to_mesh()
hw = SEAT['hip']
pts = [ev.matrix_world @ v.co for v in me.vertices]
near = [q for q in pts if (Vector((q.x, q.y)) - Vector((hw.x, hw.y))).length < 0.16]
seat_z = min(q.z for q in near)
ev.to_mesh_clear()
print('SEAT', seat_z, hw)
sets.office_chair(seat_z - 0.005, hw.x + 0.03, hw.y)

times = {}
for name in STILLS:
    f = FR[name]
    S.frame_set(f)
    S.camera = cams[f]
    S.render.filepath = os.path.join(OUT, '%d_%s.png' % (f, name))
    t = time.time()
    bpy.ops.render.render(write_still=True)
    times[name] = round(time.time() - t, 1)
    print('RENDERED', name, times[name], flush=True)
json.dump(times, open(os.path.join(OUT, 'times.json'), 'w'))

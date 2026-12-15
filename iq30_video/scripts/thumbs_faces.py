"""iq30 thumbnails: big expressive PS1 face close-ups of 'You' and the roommate on bright backdrops (no text).
usage: ... -- OUT CHAR(you|roommate|duo) [TAG ...]   (renders 640x360 internal -> 1920x1080 nearest + dither)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from build import *
import mocap
args = sys.argv[sys.argv.index('--') + 1:]; OUT, WHO = args[0], args[1]; ONLY = set(args[2:])
COL = {'yellow': (1.0, 0.78, 0.05), 'red': (0.9, 0.08, 0.06), 'cyan': (0.0, 0.62, 0.95), 'orange': (1.0, 0.38, 0.02), 'blue': (0.06, 0.2, 0.75), 'green': (0.1, 0.75, 0.25), 'pink': (0.95, 0.15, 0.55), 'purple': (0.45, 0.1, 0.8)}
# (tag, expression, yaw deg (+ = camera to character's right), pitch deg, distance m, backdrop)
YOU = [('you_scared_front', 'scared', 0, 4, 0.62, 'red'), ('you_scared_34', 'scared', 14, 6, 0.55, 'yellow'), ('you_grin_front', 'big grin', 0, 3, 0.6, 'yellow'),
       ('you_grin_34', 'big grin', -15, 4, 0.55, 'cyan'), ('you_scream_front', 'scream', 0, 2, 0.55, 'red'), ('you_scream_low', 'scream', 12, -14, 0.6, 'orange'),
       ('you_shocked_front', 'shocked', 0, 3, 0.6, 'cyan'), ('you_shocked_34', 'shocked', -13, 5, 0.58, 'purple'), ('you_sad_front', 'sad', 0, 5, 0.6, 'blue'),
       ('you_angry_front', 'angry', 0, 2, 0.58, 'red'), ('you_angry_34', 'angry', 15, -6, 0.55, 'orange'), ('you_smile_34', 'smile', -12, 4, 0.58, 'green')]
ROOM = [('room_scared_front', 'scared', 0, 4, 0.62, 'yellow'), ('room_scared_34', 'scared', -14, 6, 0.55, 'red'), ('room_grin_front', 'big grin', 0, 3, 0.6, 'pink'),
        ('room_grin_34', 'big grin', 15, 4, 0.55, 'yellow'), ('room_scream_front', 'scream', 0, 2, 0.55, 'cyan'), ('room_scream_low', 'scream', -12, -14, 0.6, 'red'),
        ('room_shocked_front', 'shocked', 0, 3, 0.6, 'orange'), ('room_shocked_34', 'shocked', 13, 5, 0.58, 'blue'), ('room_sad_front', 'sad', 0, 5, 0.6, 'blue'),
        ('room_angry_front', 'angry', 0, 2, 0.58, 'yellow'), ('room_smile_34', 'smile', 12, 4, 0.58, 'cyan')]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
def backdrop(rgb, loc, rot_z):
    m = bpy.data.materials.new('bd'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (*rgb, 1); em.inputs[1].default_value = 1.1
    nt.links.new(em.outputs[0], out.inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=8, location=loc, rotation=(math.radians(90), 0, rot_z)); p = bpy.context.object; p.data.materials.append(m); return p
def head_pt(arm):
    pb = [b for b in arm.pose.bones if mocap.canonical(b.name) == 'Head'][0]
    return arm.matrix_world @ (pb.head + (pb.tail - pb.head) * 0.45)
def shoot(arm, meshes, tag, expr, yaw, pitch, dist, col, lens=70, extra=None):
    for o in meshes: o['face'] = faces.FACES.index(expr)
    side, fwd, _ = body_axes(arm, 20)
    hp = head_pt(arm); a, e = math.radians(yaw), math.radians(pitch)
    dirv = (fwd * math.cos(a) + side * math.sin(a)) * math.cos(e) + Vector((0, 0, math.sin(e)))
    dist = dist * 1.8
    loc = hp + dirv * dist
    camera(loc, hp + Vector((0, 0, -0.03)), lens)
    bd = backdrop(COL[col], hp - dirv * 0.9 + Vector((0, 0, 0)), math.atan2(dirv.y, dirv.x) + math.pi / 2)
    bd.rotation_euler = (0, 0, 0); bd.rotation_mode = 'XYZ'
    bd.matrix_world = Matrix.Translation(hp - dirv * 0.9) @ Matrix((dirv.cross(Vector((0, 0, 1))).normalized(), Vector((0, 0, 1)), dirv.normalized())).transposed().to_4x4()
    for L in [o for o in bpy.data.objects if o.type == 'LIGHT']: bpy.data.objects.remove(L)
    sun((50, 0, math.degrees(math.atan2(-dirv.x, dirv.y)) + 25), 4.0)
    area(hp + dirv * 1.0 + Vector((0, 0, 0.5)), (60, 0, math.degrees(math.atan2(-dirv.x, dirv.y))), 1.5, 160)
    for k in range(2): area(hp - dirv * 0.5 + (side * (0.5 if k else -0.5)) + Vector((0, 0, 0.4)), (-70, 0, math.degrees(math.atan2(-dirv.x, dirv.y))), 0.8, 40, (1, 1, 1))   # rims
    world((0.7, 0.72, 0.78), 0.5)
    if extra: extra()
    render(f'{OUT}/lo_{tag}.png', 640, 360, 24); ps1.post(f'{OUT}/lo_{tag}.png', f'{OUT}/{tag}.png', (1920, 1080))
    bpy.data.objects.remove(bd)
if WHO in ('you', 'roommate'):
    arm, meshes, objs = load_char(WHO)
    seq = mocap.Sequence(fps=24); seq.add('idle_still', start=0.5, end=1.5)
    mocap.apply(arm, seq, start_frame=1, at=(0, 0), heading=0.0); upright(arm, [20]); sc.frame_set(20)
    for t, ex, y, p, d, c in (YOU if WHO == 'you' else ROOM):
        if ONLY and t not in ONLY: continue
        shoot(arm, meshes, t, ex, y, p, d, c)
        print('DONE', t)
else:   # duo: scared You vs grinning roommate
    a1, m1, _ = load_char('you'); a2, m2, _ = load_char('roommate')
    for a, at in ((a1, (-0.32, 0)), (a2, (0.32, 0))):
        seq = mocap.Sequence(fps=24); seq.add('idle_still', start=0.5, end=1.5)
        mocap.apply(a, seq, start_frame=1, at=at, heading=0.0); upright(a, [20])
    sc.frame_set(20)
    for o in m1: o['face'] = faces.FACES.index('scared')
    for o in m2: o['face'] = faces.FACES.index('big grin')
    hp = (head_pt(a1) + head_pt(a2)) / 2; side, fwd, _ = body_axes(a1, 20)
    camera(hp + fwd * 1.35 + Vector((0, 0, 0.02)), hp + Vector((0, 0, -0.03)), 50)
    bd = backdrop(COL['yellow'], hp - fwd * 1.0, 0)
    bd.matrix_world = Matrix.Translation(hp - fwd * 1.0) @ Matrix((side, Vector((0, 0, 1)), fwd)).transposed().to_4x4()
    sun((50, 0, 20), 2.2); area(hp + fwd * 1.0 + Vector((0, 0, 0.6)), (60, 0, 0), 1.5, 70); world((0.7, 0.72, 0.78), 0.5)
    render(f'{OUT}/lo_duo_scared_vs_grin.png', 640, 360, 24); ps1.post(f'{OUT}/lo_duo_scared_vs_grin.png', f'{OUT}/duo_scared_vs_grin.png', (1920, 1080))
    print('DONE duo')
os._exit(0)

"""Scene F (21.6 - 26.0 s):
F1 "And by the last square": the empty corner square 64, heaps growing across the board toward it;
F2 "it was more rice than": rice floods out of the palace (aerial, fast pull-back);
F3 "the entire world grows": the Earth, covered in rice;
F4 "in hundreds of years": the king, buried to his chest in rice in the throne room, shocked.
python shot_F.py -- <quality> [frames] F1|F2|F3|F4"""
from lib_c_scene import *
import lib_anim as LA

quality, only = args()
F, wn = SH.F, SH.wn
part = [a for a in sys.argv if a in ('F1', 'F2', 'F3', 'F4')]
part = part[0] if part else 'F1'
Z = Vector((0, 0, 1))
f0, f1 = SH.SHOTS[part]
sc, coll = new_scene(quality, f0 - 5, f1)

if part == 'F1':
    R, cs = room(sc, coll, treasure=False, pieces=False)
    sq = cs['square']
    for i in range(0, 7):
        PR.grains(coll, f'G{i}', PR.grains_on_square(sq(i), 2 ** i, rnd=random.Random(100 + i)), random.Random(i))
    for i in range(7, 40):
        r = min(0.029, 0.010 + 0.0025 * (i - 7)); h = min(0.035, 0.004 * (1.32 ** (i - 7)))
        heap = PR.heap_mesh(f'H{i}', coll, sq(i), r, h, seg=40, rings=12, seed=i)
        if i < 24: PR.scatter_grains_on(heap, 300, seed=i)
    s64 = sq(63)
    cam = LA.Cam(sc); cam.cam.data.dof.use_dof = True; cam.cam.data.dof.aperture_fstop = 3.5
    dof = bpy.data.objects.new('Dof', None); coll.objects.link(dof); dof.location = s64; cam.cam.data.dof.focus_object = dof
    cam.key(f0, s64 + Vector((0.20, 0.22, 0.10)), s64 + Vector((-0.02, -0.02, 0)), 35)      # over the far corner, looking back
    cam.key(f1 - 1, s64 + Vector((0.14, 0.15, 0.07)), s64 + Vector((-0.01, -0.01, 0)), 40)
    cam.finish()

elif part == 'F2':
    S.world(sc, 0.9, sun_dir=(0.95, 0.0, 2.3), sun_energy=4.5); Cs = S.castle(coll)
    flood = PR.heap_mesh('Flood', coll, Vector((0, 0, 0)), 1.0, 1.0, seg=96, rings=40, seed=11, noise_amp=0.08)
    PR.scatter_grains_on(flood, 20000, seed=11)
    for f in range(f0 - 5, f1 + 1):
        k = (f - (f0 - 5)) / (f1 - f0 + 5); k = k * k * (3 - 2 * k)
        flood.scale = (14 + 46 * k, 14 + 46 * k, 13 + 17 * k); flood.keyframe_insert('scale', frame=f)
    cam = LA.Cam(sc)
    cam.key(f0, Vector((0, -18, 16)), Vector((0, 0, 10)), 24)
    cam.key(f0 + 9, Vector((4, -30, 46)), Vector((0, 0, 8)), 24)          # up and over the towers
    cam.key(f1 - 1, Vector((40, -120, 95)), Vector((0, 0, 8)), 24)
    cam.finish()

elif part == 'F3':
    sc.world = bpy.data.worlds.new('Space'); sc.world.use_nodes = True
    sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.0
    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); coll.objects.link(sun)
    sun.data.energy = 5.0; sun.rotation_euler = (math.radians(70), 0, math.radians(-35))
    e, amt = PR.earth(coll, 'Earth', 1.0, 0.0); e.rotation_euler = (0.35, 0, 2.6)
    T_W = F(wn('entire', 23.64))
    for f in range(f0 - 5, f1 + 1):
        k = max(0.0, min(1.0, (f - (T_W - 4)) / 22.0)); k = k * k * (3 - 2 * k)
        amt.outputs[0].default_value = 0.12 + 0.48 * k; amt.outputs[0].keyframe_insert('default_value', frame=f)
        e.rotation_euler = (0.35, 0, 2.6 + 0.012 * (f - f0)); e.keyframe_insert('rotation_euler', frame=f)
    # stars
    import bmesh
    bm = bmesh.new(); rnd = random.Random(3)
    for i in range(1500):
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized() * 60
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.04 + 0.05 * rnd.random(), matrix=Matrix.Translation(d))
    st = P.new_obj('Stars', bm, None, coll); sm = bpy.data.materials.new('Star'); sm.use_nodes = True
    nt = sm.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF']); em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 4
    nt.links.new(em.outputs[0], nt.nodes['Material Output'].inputs['Surface']); st.data.materials.append(sm)
    cam = LA.Cam(sc)
    cam.key(f0, Vector((0, -2.6, 0.35)), Vector((0, 0, 0.05)), 50)
    cam.key(f1 - 1, Vector((0, -4.2, 0.6)), Vector((0, 0, 0)), 50)
    cam.finish()

elif part == 'F4':
    R, cs = room(sc, coll, treasure=False, pieces=False)
    LEVEL = 0.687 + 1.22                                  # rice surface: the king's chest
    king = CP.make_king(coll); karm = king['arm']
    seq = mocap.Sequence(30); seq.add('idle_still', start=1.0, end=4.0)
    AN.apply_at(king, seq, at=(0.0, 11.8), heading=0, floor_z=0.687, start_frame=f0 - 5)
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=120, y_segments=150, size=1.0)
    for v in bm.verts:
        v.co.x *= 17.0; v.co.y = v.co.y * 22.0
        x, y = v.co.x, v.co.y
        v.co.z = LEVEL + 0.05 * math.sin(x * 2.1) * math.cos(y * 1.7) + 0.6 * max(0.0, (abs(x) - 13.0)) ** 1.2 + 0.03 * math.sin(x * 9 + y * 7)
    surf = P.new_obj('RiceFill', bm, PR.rice_heap_mat(), coll)
    # a little mound pushed up around the king's chest (rice displaced), and loose grains on top
    ring = PR.heap_mesh('ChestMound', coll, Vector((0.0, 11.75, LEVEL - 0.05)), 0.55, 0.09, seg=48, rings=12, seed=2)
    PR.scatter_grains_on(ring, 1500, seed=2)
    pz = bmesh.new(); bmesh.ops.create_grid(pz, x_segments=1, y_segments=1, size=1.4)
    patch = P.new_obj('GrainPatch', pz, PR.rice_heap_mat(), coll); patch.location = (0, 11.6, LEVEL + 0.004)
    PR.scatter_grains_on(patch, 6000, seed=4)

    def arms_on_rice(f):
        L, Fw = P.body_frame(karm)
        for side, s in (('Left', 1), ('Right', -1)):
            sh = P.wpos(karm, C.pb(karm, f'{side}Arm'))
            tgt = Vector((sh.x, sh.y, LEVEL + 0.02)) + L * (0.20 * s) + Fw * 0.36
            P.flat_hand_on(karm, side, tgt, (Fw * 0.8 + L * 0.4 * s), sh + L * (0.5 * s) - Fw * 0.1, SGN[side],
                           palm_dir=-Z, lift=0.016, iters=5, fixed_roll=AR.get(side), out=AR.setdefault('o' + side, {}))
            AR.setdefault(side, AR['o' + side].get('roll'))
    AR = {}
    AN.overlay(karm, list(range(f0 - 5, f1 + 1)), lambda f: 1.0, arms_on_rice, AN.ARM_BONES + AN.FINGERS)
    CP.blink_track(king, f0 - 5, f1, seed=9, every=(900, 1000), wide=[(f0, f1)])     # shocked: eyes stay wide, no blink in 1.5 s
    sc.frame_set(f0 + 10); kh = head(king)
    cam = LA.Cam(sc)
    cam.key(f0, kh + Vector((0.6, -1.9, 0.25)), kh + Vector((0, 0, -0.2)), 30)       # quick push toward the shocked face
    cam.key(f1 - 1, kh + Vector((0.3, -1.1, 0.1)), kh + Vector((0, 0, -0.12)), 38)
    cam.finish()

render_shots(sc, [part], quality, only, skip_feet=(part == 'F4'))

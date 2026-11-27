"""Common scene for every shot: lot, shop, sky, the old lady's car (A) with gear stick,
pedals; a second parked car (B); the four characters. World layout (metres):
  car A centre (0,0), front toward -X (heading -90): driver side faces -Y (camera side)
  car B across the aisle at (-1.5,-8.2), front toward +X
  shop behind car A at +Y."""
import bpy, sys, os, math, numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import setbuild as sb, props, chars, anim

CAR_A = dict(at=(0.0, 0.0), heading=-90.0)
CAR_B = dict(at=(-3.9, -8.6), heading=90.0)


def car_to_world(car_root, p):
    return np.array(car_root.matrix_world @ Vector(p))


def clean():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def render_settings(res=(720, 1280), samples=48, fps=30):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces = 6; sc.cycles.glossy_bounces = 3; sc.cycles.transmission_bounces = 6
    sc.cycles.diffuse_bounces = 3; sc.cycles.volume_bounces = 0
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.03
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.fps = fps
    sc.render.use_motion_blur = False
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.film_transparent = False
    sc.cycles.use_auto_tile = True


def build(chars_wanted=('fool', 'cool', 'teen', 'granny'), car_b=True, shop=True, doors=True):
    S = {}
    S['sun'] = sb.build_world()
    S['lot'] = sb.build_lot()
    if shop:
        S['shop'] = sb.build_shop(at=(2.0, 22.0), heading=0)
    A = sb.build_car('CarA', color=(0.56, 0.70, 0.62), at=CAR_A['at'], heading=CAR_A['heading'], doors=doors)
    S['A'] = A
    # manual gear stick on the tunnel, pedals under the dash (car-local placement)
    base, piv, knob = props.gear_stick('Gear')
    base.parent = A['root']; base.location = (0.07 * sb.K, -0.64 * sb.K, sb.TUNNEL_Z + 0.002)
    base.rotation_euler = (math.radians(-6), 0, 0)
    S['gear'] = dict(base=base, pivot=piv, knob=knob)
    proot, ped = props.pedals('Pedals', parent=A['root'])
    proot.location = (0.40 * sb.K, -0.88 * sb.K, sb.FLOOR_Z + 0.36)
    S['pedals'] = ped
    S['wheel'] = sb.wheel_info(A)
    S['keys'] = props.keys('Keys')
    if car_b:
        S['B'] = sb.build_car('CarB', color=(0.05, 0.08, 0.20), at=CAR_B['at'], heading=CAR_B['heading'], doors=False)
    C = {}
    if 'fool' in chars_wanted:
        r, a, m = chars.load_fool(at=(5, 5), height=1.76)
        chars.humanize_fool(m[0], a)
        C['fool_fingers'] = {s: chars.add_fingers(m[0], a, h, s) for h, s in (('hand.L', 'Left'), ('hand.R', 'Right'))}
        C['fool'] = (r, a, m)
    if 'cool' in chars_wanted:
        r, a, m = chars.load_coolman(at=(6, 5), height=1.80, hoodie=(0.50, 0.07, 0.05))
        cap(a, m, 'Cap', (0.08, 0.10, 0.14))
        C['cool'] = (r, a, m)
    if 'teen' in chars_wanted:
        C['teen'] = chars.load_teen(at=(7, 5), height=1.72, shirt=(0.62, 0.48, 0.12))
    if 'granny' in chars_wanted:
        C['granny'] = chars.load_granny(at=(8, 5), height=1.58)
    S['C'] = C
    bpy.context.view_layer.update()
    return S


def cap(arm, meshes, name, color):
    """baseball cap sitting ON the hair of a Mixamo rig (Cool Man), parented to Head.
    Call in the rest pose (before mocap)."""
    import bmesh
    hb = [b for b in arm.data.bones if b.name.split(':')[-1].split('_')[0] == 'Head'][0]
    hair = [o for o in meshes if any(s.material and 'Hair' in s.material.name for s in o.material_slots)]
    mn, mx = chars.mesh_bounds(hair)
    c = (mn + mx) / 2; w = (mx - mn)
    R = max(w[0], w[1]) / 2 * 1.04
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, radius=1)
    dome = bpy.context.object; dome.name = name
    bm = bmesh.new(); bm.from_mesh(dome.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.02], context='VERTS')
    rim = sorted([v for v in bm.verts if abs(v.co.z) < 0.03 and v.co.y < 0], key=lambda v: math.atan2(v.co.y, v.co.x))
    tips = [bm.verts.new((v.co.x * 1.0, v.co.y * 1.75 - 0.05, v.co.z - 0.10)) for v in rim]
    for i in range(len(rim) - 1):
        try: bm.faces.new((rim[i], rim[i + 1], tips[i + 1], tips[i]))
        except ValueError: pass
    bm.to_mesh(dome.data); bm.free()
    dome.scale = (R, R * 1.1, R * 0.85)
    dome.location = (c[0], c[1] + 0.005, mx[2] - R * 0.80)
    m = chars.fabric(name + 'Mat', color, rough=0.8, bump=0.25)
    dome.data.materials.append(m)
    sol = dome.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.012 / R; sol.offset = 1
    sub = dome.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    for p in dome.data.polygons: p.use_smooth = True
    bpy.context.view_layer.update()
    mw = dome.matrix_world.copy()
    dome.parent = arm; dome.parent_type = 'BONE'; dome.parent_bone = hb.name
    dome.matrix_world = mw
    for col in list(dome.users_collection): col.objects.unlink(dome)
    arm.users_collection[0].objects.link(dome)
    return dome

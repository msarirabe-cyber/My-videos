"""Build museum_short/build/museum.blend: gallery + guard (uniform, cap, badge, pocket+pen, belt, radio)
+ manager + 2 visitors + painting + clock + lights. No animation (anim.py adds it).
~/bvenv/bin/python build.py"""
import bpy, bmesh, os, sys, math, numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
OUT = os.path.join(HERE, '..', 'build'); os.makedirs(OUT, exist_ok=True)
import gallery, chars, props
REPO = chars.REPO

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
# ---------------------------------------------------------------- guard first (look.apply_look walks all objects)
guard = chars.load_guard()
tee = bpy.data.objects['Fool.body']          # the Fool is one mesh: shirt/trousers are materials on it
body = tee
bpy.context.view_layer.update()


def world_co(o):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh()
    a = np.array([e.matrix_world @ v.co for v in me.vertices]); e.to_mesh_clear(); return a


# ---- cap: fit to the skull (skin) at the band height, just above the brows
B = world_co(body)
mats = body.data.materials
skin_i = {i for i, m in enumerate(mats) if m and m.name.startswith('Fool_skin')}
hair_i = {i for i, m in enumerate(mats) if m and m.name.startswith('Fool_hair')}
skin_v = sorted({v for p in body.data.polygons if p.material_index in skin_i for v in p.vertices})
hair_v = sorted({v for p in body.data.polygons if p.material_index in hair_i for v in p.vertices})
S = B[skin_v]; Hh = B[hair_v]
brow_top = world_co(bpy.data.objects['Fool.brow.L'])[:, 2].max()
band_z = brow_top + 0.016
head = np.concatenate([S[(S[:, 2] > band_z) & (S[:, 2] < band_z + 0.05)], Hh[(Hh[:, 2] > band_z) & (Hh[:, 2] < band_z + 0.02)]])
cx, cy = (head[:, 0].max() + head[:, 0].min()) / 2, (head[:, 1].max() + head[:, 1].min()) / 2
rx, ry = (head[:, 0].max() - head[:, 0].min()) / 2, (head[:, 1].max() - head[:, 1].min()) / 2
print('CAP fit', round(cx, 3), round(cy, 3), round(rx, 3), round(ry, 3), 'band', round(band_z, 3))
cap = props.build_cap((cx, cy), (rx + 0.010, ry + 0.010), band_z, (0, -1, 0))
top_needed = S[:, 2].max() + 0.008
if band_z + 0.105 < top_needed:
    cap.scale.z = (top_needed - band_z) / 0.105
# hair above the band is under the cap: remove those faces (they would poke through the crown)
bm = bmesh.new(); bm.from_mesh(body.data); bm.verts.ensure_lookup_table()
mw = body.matrix_world
kill = [f for f in bm.faces if f.material_index in hair_i and max((mw @ v.co).z for v in f.verts) > band_z - 0.016]
bmesh.ops.delete(bm, geom=kill, context='FACES_ONLY')
loose = [v for v in bm.verts if not v.link_faces]
bmesh.ops.delete(bm, geom=loose, context='VERTS'); bm.to_mesh(body.data); bm.free()
print('CAP removed hair faces', len(kill))
# parent cap to the Head bone keeping its world transform
def bone_parent(o, arm, bone):
    bpy.context.view_layer.update()
    mw = o.matrix_world.copy()
    pb = arm.pose.bones[bone]
    P = arm.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length, 0))
    o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = bone
    o.matrix_parent_inverse = P.inverted()
    o.matrix_basis = mw
bone_parent(cap, guard, 'Head')

# ---- chest props, attached to the tee surface (they follow breathing / torso bends)
T = world_co(tee)
def tee_point(x, z, side_y=-1):
    """front surface point of the tee near (x, z)"""
    m = (np.abs(T[:, 0] - x) < 0.025) & (np.abs(T[:, 2] - z) < 0.025) & (T[:, 1] < 0)
    idx = np.nonzero(m)[0]; i = idx[np.argmin(T[idx, 1])]
    return i, T[i]

def vert_parent(o, obj, idxs):
    """rigidly follow the bone that drives these shirt vertices most"""
    gi = {g.index: g.name for g in obj.vertex_groups}
    acc = {}
    for i in idxs:
        for g in obj.data.vertices[int(i)].groups:
            n = gi[g.group]
            if n in guard.data.bones: acc[n] = acc.get(n, 0) + g.weight
    bone = max(acc, key=acc.get)
    bone_parent(o, guard, bone)
    o['follow_bone'] = bone


def skin_like(o, src=None):
    """o follows the guard like the body under it: copy the nearest body vertex's weights, armature-deform"""
    src = src or tee
    from scipy.spatial import cKDTree
    S = np.array([src.matrix_world @ v.co for v in src.data.vertices])
    tree = cKDTree(S)
    gi = {g.index: g.name for g in src.vertex_groups}
    bpy.context.view_layer.update()
    mw = o.matrix_world.copy()
    for v in o.data.vertices:
        d, j = tree.query(np.array(mw @ v.co), k=3)
        acc = {}
        for jj, dd in zip(j, d):
            w = 1.0 / (dd + 1e-4)
            for g in src.data.vertices[int(jj)].groups:
                acc[gi[g.group]] = acc.get(gi[g.group], 0) + g.weight * w
        tot = sum(acc.values()) or 1
        for n, w in acc.items():
            if w / tot < 0.01: continue
            (o.vertex_groups.get(n) or o.vertex_groups.new(name=n)).add([v.index], w / tot, 'REPLACE')
    o.data.transform(mw); o.matrix_world = Matrix()
    o.parent = guard; o.matrix_parent_inverse = guard.matrix_world.inverted()
    md = o.modifiers.new('arm', 'ARMATURE'); md.object = guard
    while o.modifiers[0].name != 'arm': o.modifiers.move(len(o.modifiers) - 1, 0)

def near3(p):
    d = np.linalg.norm(T - p, axis=1); return np.argsort(d)[:3]

shoulder_z = bpy.data.objects['Guard'].matrix_world @ guard.data.bones['shoulder.L'].head_local
chest_z = shoulder_z.z - 0.12
# badge on his right chest (-X), pocket on his left chest (+X)
i, p = tee_point(0.095, chest_z + 0.045)
badge = props.build_badge(); badge.location = Vector(p) + Vector((0, -0.005, 0))
vert_parent(badge, tee, near3(p))
pocket, flap = props.build_pocket(h=0.05)
i, pp = tee_point(-0.10, chest_z - 0.05)
bpy.data.objects.remove(flap)            # open pocket: the pen sticks out of it
# pocket shape: conform to the tee surface (project every pocket vertex onto the shirt + 9 mm stand-off at the pen)
from mathutils.bvhtree import BVHTree
dg = bpy.context.evaluated_depsgraph_get()
te = tee.evaluated_get(dg); tme = te.to_mesh()
bvh = BVHTree.FromPolygons([tuple(te.matrix_world @ v.co) for v in tme.vertices], [tuple(f.vertices) for f in tme.polygons])
te.to_mesh_clear()
pocket.location = Vector(pp)
bpy.context.view_layer.update()
PEN_X = -0.022                            # pen sits 2.2 cm off the pocket centre
R_PEN = 0.0065                            # pen + rubber grip radius (grip added in anim.py)
pen, pen_btn = props.build_pen()
base_loc = Vector(pp) + Vector((PEN_X, 0, -0.047))
def body_sd(p):
    loc, nrm, _, d = bvh.find_nearest(p)
    return d if (p - loc).dot(nrm) >= 0 else -d
best = None
for tilt in range(-30, 12, 2):
    R = Matrix.Rotation(math.radians(tilt), 3, 'X')
    zax = R @ Vector((0, 0, 1)); xax = R @ Vector((1, 0, 0)); yax = R @ Vector((0, 1, 0))
    for off in np.arange(0.004, 0.030, 0.001):
        loc, nrm, _, _ = bvh.find_nearest(base_loc + Vector((0, -0.05, 0)))
        c0 = loc + nrm * (off + R_PEN)
        ok = True; mind = 9
        for zz in np.linspace(0.0, 0.133, 14):
            for ang in np.linspace(0, 2 * math.pi, 10, endpoint=False):
                p = c0 + zax * zz + (xax * math.cos(ang) + yax * math.sin(ang)) * R_PEN
                sd = body_sd(p); mind = min(mind, sd)
                if sd < 0.002: ok = False; break
            if not ok: break
        if ok:
            score = off + abs(tilt) * 0.0002
            if best is None or score < best[0]: best = (score, tilt, off, c0)
            break
print('PEN in pocket: tilt', best[1], 'offset mm', round(best[2] * 1000, 1))
pen.location = best[3]; pen.rotation_euler = (math.radians(best[1]), 0, 0)
bpy.context.view_layer.update()
pc_ = pen.matrix_world.translation.copy(); pd_ = (pen.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
# pocket bulge: every pocket vertex sits on the shirt, standing off so the pen (+1.5 mm) is inside it
for v in pocket.data.vertices:
    w = pocket.matrix_world @ v.co
    loc, nrm, _, _ = bvh.find_nearest(w + Vector((0, -0.05, 0)))
    vv = loc - pc_; t = vv.dot(pd_); foot = pc_ + pd_ * t; e = loc - foot
    along = e.dot(nrm); perp = (e - nrm * along).length
    need = 0.0015
    Rb = R_PEN + 0.0035
    if perp < Rb:
        need = max(need, -along + math.sqrt(Rb * Rb - perp * perp) + 0.0015)
    elif perp < Rb + 0.012:
        need = max(need, (-along + 0.0015) * (1 - (perp - Rb) / 0.012))
    side = min(1.0, (0.0575 - abs(v.co.x)) / 0.01)
    v.co = pocket.matrix_world.inverted() @ (loc + nrm * (0.0015 + (need - 0.0015) * max(side, 0.0)))
skin_like(pocket)
sw = pocket.modifiers.new('outside', 'SHRINKWRAP'); sw.target = tee; sw.wrap_method = 'NEAREST_SURFACEPOINT'; sw.wrap_mode = 'OUTSIDE_SURFACE'; sw.offset = 0.0040
pocket.modifiers.move(len(pocket.modifiers) - 1, 1)
bpy.context.view_layer.update()
pen_rest_world = pen.matrix_world.copy()
# pen holder empties: PenPocket (vertex-parented to the tee) and PenHand (bone-parented later in anim.py)
pk = bpy.data.objects.new('PenPocket', None); sc.collection.objects.link(pk); pk.matrix_world = pen_rest_world
vert_parent(pk, tee, near3(np.array(pen.location)))
pen.parent = None
c = pen.constraints.new('CHILD_OF'); c.name = 'pocket'; c.target = pk
c.inverse_matrix = pk.matrix_world.inverted()

# ---- belt + radio
H = np.array(guard.matrix_world @ guard.data.bones['Hips'].head_local)
belt_z = None
J = T[(T[:, 2] > H[2] - 0.05) & (T[:, 2] < H[2] + 0.15)]
# the trousers' waistband = top of the jeans part; use the hips height + 9 cm
belt_z = H[2] + 0.075
gi_ = {g.index: g.name for g in tee.vertex_groups}
def _dom(v):
    return gi_[max(v.groups, key=lambda g: g.weight).group] if len(v.groups) else ''
torso = np.array([_dom(v).startswith(('Hips', 'Spine', 'pelvis', 'thigh')) for v in tee.data.vertices])
ring = T[(np.abs(T[:, 2] - belt_z) < 0.012) & torso]
ang = np.arctan2(ring[:, 1] - ring[:, 1].mean(), ring[:, 0] - ring[:, 0].mean())
bm = bmesh.new(); nseg = 48
cx_, cy_ = ring[:, 0].mean(), ring[:, 1].mean()
rows = []
for k in range(nseg):
    a = -math.pi + 2 * math.pi * k / nseg
    d = np.abs(((ang - a + np.pi) % (2 * np.pi)) - np.pi); j = np.argmin(d)
    r = math.hypot(ring[j, 0] - cx_, ring[j, 1] - cy_) + 0.0035
    rows.append([bm.verts.new((cx_ + r * math.cos(a), cy_ + r * math.sin(a), belt_z + dz)) for dz in (-0.019, 0.019)])
for k in range(nseg):
    a0, a1 = rows[k], rows[(k + 1) % nseg]
    bm.faces.new((a0[0], a1[0], a1[1], a0[1]))
bm.free()
# belt painted into the uniform (rest-position band on the mesh -> follows every deformation, never intersects)
me = tee.data
rest = me.attributes.get('rest') or me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT')
rest.data.foreach_set('vector', np.array([tee.matrix_world @ v.co for v in me.vertices]).ravel())
front_x = cx_
for mname in ('Guard_shirt', 'Guard_trousers'):
    m = bpy.data.materials[mname]; nt = m.node_tree; N, L = nt.nodes, nt.links
    bsdf = [n for n in N if n.type == 'BSDF_PRINCIPLED'][0]
    src = bsdf.inputs['Base Color'].links[0].from_socket
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'rest'
    sp = N.new('ShaderNodeSeparateXYZ'); L.new(at.outputs['Vector'], sp.inputs[0])
    def band(sock, lo, hi):
        g1 = N.new('ShaderNodeMath'); g1.operation = 'GREATER_THAN'; L.new(sock, g1.inputs[0]); g1.inputs[1].default_value = lo
        l1 = N.new('ShaderNodeMath'); l1.operation = 'LESS_THAN'; L.new(sock, l1.inputs[0]); l1.inputs[1].default_value = hi
        m_ = N.new('ShaderNodeMath'); m_.operation = 'MULTIPLY'; L.new(g1.outputs[0], m_.inputs[0]); L.new(l1.outputs[0], m_.inputs[1]); return m_.outputs[0]
    zb = band(sp.outputs['Z'], belt_z - 0.019, belt_z + 0.019)
    xb = band(sp.outputs['X'], front_x - 0.024, front_x + 0.024)
    yb = band(sp.outputs['Y'], -1.0, cy_)                    # front half only
    zb2 = band(sp.outputs['Z'], belt_z - 0.017, belt_z + 0.017)
    bk = N.new('ShaderNodeMath'); bk.operation = 'MULTIPLY'; L.new(xb, bk.inputs[0]); L.new(yb, bk.inputs[1])
    bk2 = N.new('ShaderNodeMath'); bk2.operation = 'MULTIPLY'; L.new(bk.outputs[0], bk2.inputs[0]); L.new(zb2, bk2.inputs[1])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(zb, mx.inputs[0]); L.new(src, mx.inputs[6]); mx.inputs[7].default_value = (0.012, 0.011, 0.010, 1)
    mx2 = N.new('ShaderNodeMix'); mx2.data_type = 'RGBA'; L.new(bk2.outputs[0], mx2.inputs[0]); L.new(mx.outputs[2], mx2.inputs[6]); mx2.inputs[7].default_value = (0.45, 0.45, 0.47, 1)
    L.new(mx2.outputs[2], bsdf.inputs['Base Color'])
    met = N.new('ShaderNodeMath'); met.operation = 'MULTIPLY'; L.new(bk2.outputs[0], met.inputs[0]); met.inputs[1].default_value = 1.0
    L.new(met.outputs[0], bsdf.inputs['Metallic'])
    ro = N.new('ShaderNodeMix'); ro.data_type = 'FLOAT'; L.new(zb, ro.inputs[0]); ro.inputs[2].default_value = bsdf.inputs['Roughness'].default_value; ro.inputs[3].default_value = 0.42
    L.new(ro.outputs[0], bsdf.inputs['Roughness'])
radio = props.build_radio()
# radio clipped on the belt at his left-back hip (clear of hands on hips and arm swing)
dirv = np.array([1.0, 0.0])                          # his left side
sd_pt = ring[np.argmax((ring[:, 0] - cx_) * dirv[0] + (ring[:, 1] - cy_) * dirv[1])]
nrm2 = np.array([sd_pt[0] - cx_, sd_pt[1] - cy_]); nrm2 /= np.linalg.norm(nrm2)
radio.location = Vector((sd_pt[0] + nrm2[0] * 0.026, sd_pt[1] + nrm2[1] * 0.026, belt_z - 0.005))
radio.rotation_euler = (0, 0, math.atan2(nrm2[1], nrm2[0]) - math.pi / 2)
# push the radio out until it clears the body (+4 mm), then follow the pelvis
import pen_test
bpy.context.view_layer.update()
for it in range(12):
    co_b, pl_b = pen_test.eval_obj(tee); rc, _ = pen_test.eval_obj(radio)
    w = pen_test.winding(rc, co_b, pen_test.tris(pl_b))
    from scipy.spatial import cKDTree
    dmin = cKDTree(co_b).query(rc)[0].min()
    if (w < 0.5).all() and dmin > 0.006: break
    radio.location += Vector((nrm2[0], nrm2[1], 0)) * 0.003
    bpy.context.view_layer.update()
print('RADIO clear after', it, 'steps, min gap mm', round(dmin * 1000, 1))
bone_parent(radio, guard, 'Hips')

# ---------------------------------------------------------------- gallery
gal = gallery.load('baked')
for o in gal:
    if o.name.startswith('Line004_door'): o.name = 'Door'

# painting on the north wall of rotunda A
PC = Vector((12.37, 4.002, 1.20))
cv, frame, cvf = props.build_painting(PC)
# hanging batten (French cleat) behind the centre: the wall curves away 5 cm there
dg = bpy.context.evaluated_depsgraph_get()
hit, wl, wn_, _, wob, _ = sc.ray_cast(dg, PC + Vector((0, 0.08, 0.45)), Vector((0, 1, 0)))
back = PC.y + 0.033
bat = props.rounded_box('Batten', (0.50, max(0.004, wl.y - back - 0.0008), 0.05), 0.002, props.mat('Batten', (0.25, 0.17, 0.10), 0.7))
bat.location = Vector((PC.x, (back + wl.y - 0.0008) / 2, PC.z + 0.45))
print('PAINTING wall gap at centre', round(wl.y - back, 4))
dots = props.eye_dots(cvf, which=(1, 2))
rings, glow_mix = props.glow_rings(cvf)
# clock on the curved wall south-east, 2.35 m high, facing the room centre
ang_c = math.radians(-55)
dirc = Vector((math.cos(ang_c), math.sin(ang_c), 0))
dg = bpy.context.evaluated_depsgraph_get()
for ang_d in (-55, -45, -65, -35, -75, -25, -85, -95, -105, -115):
    ang_c = math.radians(ang_d); dirc = Vector((math.cos(ang_c), math.sin(ang_c), 0)); side_ = Vector((-dirc.y, dirc.x, 0))
    hits = []
    for dz in (-0.22, 0.0, 0.22):
        for dl in (-0.25, 0.0, 0.25):
            h_, p_, n_, _, o_, _ = sc.ray_cast(dg, gallery.CENTER + Vector((0, 0, 1.78 + dz)) + side_ * dl, dirc)
            hits.append(o_.name if o_ else None)
    if all(h and h.startswith('Building A_Walls') for h in hits): break
hit, wall_p, wn, _, wob, _ = sc.ray_cast(dg, gallery.CENTER + Vector((0, 0, 1.78)), dirc)
print('CLOCK wall', ang_d, wall_p, wob.name if wob else None)
inward = -dirc
clock, hands = props.build_clock(wall_p + inward * 0.003, math.atan2(-inward.x, inward.y) + math.pi)
bpy.data.objects['ClockGlass'].hide_render = True       # the glass sheen read as a grey band across the face

# ---------------------------------------------------------------- manager + visitors (Cool Man)
mgr_root, mgr = chars.load_coolman('Manager', (0.018, 0.02, 0.03), (0.018, 0.02, 0.03), at=(15.2, 1.4, 0))
v1_root, v1 = chars.load_coolman('Visitor1', (0.55, 0.40, 0.22), (0.10, 0.12, 0.16), hair=(0.06, 0.04, 0.025), at=(4.0, 0.4, 0), glasses=False)
v2_root, v2 = chars.load_coolman('Visitor2', (0.10, 0.30, 0.32), (0.22, 0.20, 0.17), hair=(0.30, 0.25, 0.18), at=(1.2, -0.3, 0))

# ---------------------------------------------------------------- world + lights (soft skylight daylight)
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.92, 0.95, 1.0, 1); bg.inputs[1].default_value = 0.6


def area(name, loc, target, energy, size, col=(1, 0.97, 0.93), shape='DISK'):
    L = bpy.data.lights.new(name, 'AREA'); L.energy = energy; L.size = size; L.color = col; L.shape = shape
    o = bpy.data.objects.new(name, L); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
C = gallery.CENTER
area('Skylight', C + Vector((0, 0, 4.4)), C, 1800, 4.0)
area('SkyFill', C + Vector((-6, 0, 3.5)), C + Vector((0, 0, 1)), 400, 3.0, (0.9, 0.95, 1.0))
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.use_motion_blur = False
sc.render.fps = 30
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'museum.blend'))
print('BUILD OK')

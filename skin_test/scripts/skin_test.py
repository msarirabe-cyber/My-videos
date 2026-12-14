"""Skin side-by-side test: Jake (Canino3d CC rig) vs an MPFB 2 man, same pose / framing / light.
usage: python -I skin_test.py <variant> <outdir> [samples]
variant: jake_orig | jake_up | mpfb_default | mpfb_up | (append _mask to render the zone mask)"""
import sys, os, math
sys.path.insert(0, '/home/user/work/scripts')
sys.path.insert(0, '/home/user/My-videos/assets/characters/cc_cast')
sys.path.insert(0, '/home/user/My-videos/mocap')
import bpy, numpy as np
from mathutils import Vector

variant = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else sys.argv[1]
args = sys.argv[sys.argv.index(variant) + 1:]
OUT = args[0]; SAMPLES = int(args[1]) if len(args) > 1 else 128
MASK = variant.endswith('_mask'); variant = variant.replace('_mask', '')
os.makedirs(OUT, exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
HEIGHT = 1.78

# ---------------------------------------------------------------- characters
def build_jake():
    import load_cc
    arm, _, meshes = load_cc.load('/home/user/My-videos/assets/characters/cc_cast/jake/source/Jake.fbx', height=HEIGHT, at=(0, 0, 0))
    body = next(o for o in meshes if o.name.startswith('CC_Base_Body'))
    head_mats = [i for i, s in enumerate(body.material_slots) if s.material and s.material.name.startswith('Std_Skin_Head')]
    skin_mats = [s.material for s in body.material_slots if s.material and s.material.name.startswith('Std_Skin_')]
    return arm, meshes, body, head_mats, skin_mats, 'CC_Base_Head'

def eye_material():
    m = bpy.data.materials.new('mpfb_test_eye'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new
    b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.05; b.inputs['Coat Weight'].default_value = 1.0
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Location'].default_value = (-1, -1, -1)
    mp.inputs['Scale'].default_value = (2, 2, 2); L(tc.outputs['Generated'], mp.inputs['Vector'])
    sx = N('ShaderNodeSeparateXYZ'); L(mp.outputs[0], sx.inputs[0])
    r = N('ShaderNodeMath'); r.operation = 'POWER'; L(sx.outputs['X'], r.inputs[0]); r.inputs[1].default_value = 2
    r2 = N('ShaderNodeMath'); r2.operation = 'POWER'; L(sx.outputs['Z'], r2.inputs[0]); r2.inputs[1].default_value = 2
    a = N('ShaderNodeMath'); a.operation = 'ADD'; L(r.outputs[0], a.inputs[0]); L(r2.outputs[0], a.inputs[1])
    d = N('ShaderNodeMath'); d.operation = 'SQRT'; L(a.outputs[0], d.inputs[0])
    fr = N('ShaderNodeMath'); fr.operation = 'LESS_THAN'; L(sx.outputs['Y'], fr.inputs[0]); fr.inputs[1].default_value = 0.0
    dd = N('ShaderNodeMath'); dd.operation = 'ADD'; L(d.outputs[0], dd.inputs[0]); dd.inputs[1].default_value = 0.0
    sel = N('ShaderNodeMix'); sel.data_type = 'FLOAT'; L(fr.outputs[0], sel.inputs['Factor'])
    sel.inputs[2].default_value = 9.0; L(d.outputs[0], sel.inputs[3])          # back half -> sclera
    cr = N('ShaderNodeValToRGB'); e = cr.color_ramp.elements; cr.color_ramp.interpolation = 'EASE'
    e[0].position, e[0].color = 0.16, (0.01, 0.01, 0.01, 1)
    e[1].position, e[1].color = 0.20, (0.07, 0.035, 0.015, 1)
    e3 = e.new(0.40); e3.color = (0.14, 0.075, 0.03, 1)
    e4 = e.new(0.47); e4.color = (0.06, 0.04, 0.03, 1)
    e5 = e.new(0.52); e5.color = (0.85, 0.82, 0.78, 1)
    L(sel.outputs[0], cr.inputs['Fac']); L(cr.outputs['Color'], b.inputs['Base Color'])
    return m

def build_mpfb():
    from mpfb_util import imp
    HS = imp('mpfb.services.humanservice', 'HumanService')
    TS = imp('mpfb.services.targetservice', 'TargetService')
    HOP = imp('mpfb.entities.objectproperties', 'HumanObjectProperties')
    macro = TS.get_default_macro_info_dict(); macro['gender'] = 1.0; macro['muscle'] = 0.65   # male, a bit fitter; rest MPFB default
    H = HS.create_human(macro_detail_dict=macro)
    HS.set_character_skin(None, H, skin_type='LAYERED')     # MPFB's own default skin (no skin pack)
    rig = HS.add_builtin_rig(H, 'mixamo')
    # eyes: the base mesh's own helper eyeballs, split off, with MPFB's procedural eye material
    import bmesh
    eye_objs = []
    for gname in ('helper-l-eye', 'helper-r-eye'):
        eyes = H.copy(); eyes.data = H.data.copy(); eyes.name = 'Human.eye.' + gname[7]
        bpy.context.scene.collection.objects.link(eyes)
        gi = eyes.vertex_groups[gname].index
        bm = bmesh.new(); bm.from_mesh(eyes.data); dl = bm.verts.layers.deform.active
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if gi not in v[dl].keys()], context='VERTS')
        bm.to_mesh(eyes.data); bm.free()
        for m in list(eyes.modifiers):
            if m.type == 'MASK': eyes.modifiers.remove(m)
        eye_objs.append(eyes)
    # MPFB's procedural eye material needs the eye-pack's UVs (blank white on the helper eyeballs),
    # so a simple eye shader on each eyeball's rest-pose (Generated) coordinates
    eyes_m = eye_material()
    for o in eye_objs: o.data.materials.clear(); o.data.materials.append(eyes_m)
    sd = H.modifiers.new('Subdivision', 'SUBSURF'); sd.levels = 1; sd.render_levels = 2
    for o in eye_objs:
        sd = o.modifiers.new('Subdivision', 'SUBSURF'); sd.levels = 1; sd.render_levels = 1
    bpy.context.view_layer.update()
    s = HEIGHT / H.dimensions.z
    rig.scale = [v * s for v in rig.scale]
    bpy.context.view_layer.update()
    m = H.active_material
    skin_mats = [m]
    return rig, [H] + eye_objs, H, None, skin_mats, 'mixamorig:Head'

# ---------------------------------------------------------------- face zone mask (T-zone shine, cheek colour)
def zone_attribute(body, head_mats, head_bone_z):
    """vertex colour 'skin_zones': R = T-zone (nose + forehead), G = cheeks. Rest pose, character facing -Y."""
    me = body.data; mw = body.matrix_world; nmat = mw.to_3x3().inverted().transposed()
    co = np.array([tuple(mw @ v.co) for v in me.vertices]); nrm = np.array([tuple((nmat @ v.normal).normalized()) for v in me.vertices])
    if head_mats is not None:
        hv = np.zeros(len(me.vertices), bool)
        for p in me.polygons:
            if p.material_index in head_mats: hv[list(p.vertices)] = True
    else:
        hv = co[:, 2] > head_bone_z - 0.12
        gi = body.vertex_groups['body'].index                  # skip MPFB's hidden helper geometry
        inbody = np.array([any(g.group == gi for g in v.groups) for v in me.vertices])
        hv &= inbody
    hv &= np.abs(co[:, 0]) < 0.2
    hc = co[hv]; top = hc[:, 2].max(); W = np.ptp(hc[:, 0]); cx = np.median(hc[:, 0])
    cand = hv & (np.abs(co[:, 0] - cx) < 0.1 * W) & (co[:, 2] < top - 0.25 * (top - hc[:, 2].min()))
    nose = co[np.where(cand)[0][np.argmin(co[cand, 1])]]
    F = top - nose[2]
    front = np.clip((-nrm[:, 1] - 0.15) / 0.5, 0, 1) * hv
    def g(px, pz, sx, sz):
        return np.exp(-(((co[:, 0] - px) / sx) ** 2 + ((co[:, 2] - pz) / sz) ** 2) / 2)
    nose_m = np.maximum(g(cx, nose[2] + 0.03 * F, 0.07 * W, 0.08 * F), g(cx, nose[2] + 0.20 * F, 0.045 * W, 0.10 * F))
    fore_m = g(cx, nose[2] + 0.58 * F, 0.20 * W, 0.11 * F)
    tz = np.clip(np.maximum(nose_m, fore_m) * 1.2, 0, 1) * front
    ck = np.clip((g(cx - 0.25 * W, nose[2] + 0.04 * F, 0.085 * W, 0.08 * F) + g(cx + 0.25 * W, nose[2] + 0.04 * F, 0.085 * W, 0.08 * F)) * 1.1, 0, 1) * front
    ca = me.color_attributes.new('skin_zones', 'FLOAT_COLOR', 'POINT')
    for i, d in enumerate(ca.data): d.color = (float(tz[i]), float(ck[i]), 0.0, 1.0)
    print('ZONES nose', nose, 'F', F, 'W', W, 'tz>0.5', int((tz > 0.5).sum()), 'ck>0.5', int((ck > 0.5).sum()))

# ---------------------------------------------------------------- the skin upgrade
def principled_nodes(nt, groups=('bodygroup', 'facegroup', 'earsgroup'), seen=None):
    out = []
    for n in nt.nodes:
        if n.type == 'BSDF_PRINCIPLED': out.append((nt, n))
        elif n.type == 'GROUP' and n.node_tree and n.name in groups:
            out += principled_nodes(n.node_tree, groups)
    return out

def src(nt, sock):
    return sock.links[0].from_socket if sock.is_linked else None

def upgrade_skin(nt, b, s, face=True):
    """s = world metres per object unit. Adds: colour variation + cheek/nose redness, pores + micro bump,
    T-zone shine (lower roughness, higher specular on nose/forehead), and light subsurface scattering."""
    N = nt.nodes.new; L = nt.links.new
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (s, s, s)
    L(tc.outputs['Object'], mp.inputs['Vector']); P = mp.outputs['Vector']           # coordinates in metres
    at = N('ShaderNodeAttribute'); at.attribute_type = 'GEOMETRY'; at.attribute_name = 'skin_zones'
    sp = N('ShaderNodeSeparateColor'); L(at.outputs['Color'], sp.inputs['Color'])
    TZ, CK = sp.outputs['Red'], sp.outputs['Green']
    def noise(scale, detail=3.0, rough=0.55):
        n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rough; L(P, n.inputs['Vector']); return n
    def ramp(inp, c0, c1, p0=0.35, p1=0.65):
        r = N('ShaderNodeValToRGB'); e = r.color_ramp.elements
        e[0].position, e[0].color = p0, (*c0, 1); e[1].position, e[1].color = p1, (*c1, 1)
        L(inp, r.inputs['Fac']); return r.outputs['Color']
    def mix(a, bcol, fac, blend='MULTIPLY'):
        m = N('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = blend
        if isinstance(fac, float): m.inputs['Factor'].default_value = fac
        else: L(fac, m.inputs['Factor'])
        if isinstance(a, tuple): m.inputs[6].default_value = a
        else: L(a, m.inputs[6])
        if isinstance(bcol, tuple): m.inputs[7].default_value = bcol
        else: L(bcol, m.inputs[7])
        return m.outputs[2]
    def math(op, a, bval=0.0, c=None):
        m = N('ShaderNodeMath'); m.operation = op
        for i, v in enumerate((a, bval, c)):
            if v is None: continue
            if isinstance(v, (int, float)): m.inputs[i].default_value = v
            else: L(v, m.inputs[i])
        return m.outputs[0]
    # --- colour: blotchy variation (~5-10 cm), fine mottling (~5 mm), red cheeks + nose
    bc = src(nt, b.inputs['Base Color']) or tuple(b.inputs['Base Color'].default_value)
    col = mix(bc, ramp(noise(9.0, 4).outputs['Fac'], (0.90, 0.86, 0.86), (1.04, 1.0, 0.97)), 1.0)
    col = mix(col, ramp(noise(180.0, 2).outputs['Fac'], (0.93, 0.90, 0.90), (1.0, 1.0, 1.0)), 0.8)
    red = math('ADD', math('MULTIPLY', CK, 0.45), math('MULTIPLY', TZ, 0.12)) if face else 0.0
    if face: col = mix(col, (1.0, 0.72, 0.70, 1.0), red)
    L(col, b.inputs['Base Color'])
    # --- pores (Voronoi pits ~0.6 mm apart) + micro noise; stacked on any existing normal map
    vor = N('ShaderNodeTexVoronoi'); vor.feature = 'F1'; vor.inputs['Scale'].default_value = 1600.0; L(P, vor.inputs['Vector'])
    pits = N('ShaderNodeMapRange'); pits.inputs['From Min'].default_value = 0.0; pits.inputs['From Max'].default_value = 0.32
    L(vor.outputs['Distance'], pits.inputs['Value'])
    micro = noise(4500.0, 2, 0.6)
    h = math('ADD', math('MULTIPLY', pits.outputs['Result'], 0.7), math('MULTIPLY', micro.outputs['Fac'], 0.3))
    bump = N('ShaderNodeBump'); bump.inputs['Strength'].default_value = 1.0
    bump.inputs['Distance'].default_value = 0.00004 / s           # 0.04 mm deep, in object units
    L(h, bump.inputs['Height'])
    nsrc = src(nt, b.inputs['Normal'])
    if nsrc: L(nsrc, bump.inputs['Normal'])
    L(bump.outputs['Normal'], b.inputs['Normal'])
    # --- shine: T-zone (nose, forehead) glossier than the cheeks; pores a touch rougher
    rmap = N('ShaderNodeMapRange'); L(TZ, rmap.inputs['Value'])
    rmap.inputs['To Min'].default_value = 0.52; rmap.inputs['To Max'].default_value = 0.30
    rough = math('ADD', rmap.outputs['Result'], math('MULTIPLY', math('SUBTRACT', 1.0, pits.outputs['Result']), 0.08))
    for l in list(b.inputs['Roughness'].links): nt.links.remove(l)
    L(rough, b.inputs['Roughness'])
    for l in list(b.inputs['Specular IOR Level'].links): nt.links.remove(l)
    L(math('MULTIPLY_ADD', TZ, 0.25, 0.5), b.inputs['Specular IOR Level'])
    # --- light through the skin: random-walk subsurface, red scatters furthest
    for k in ('Subsurface Weight', 'Subsurface Radius', 'Subsurface Scale'):
        for l in list(b.inputs[k].links): nt.links.remove(l)
    b.subsurface_method = 'RANDOM_WALK_SKIN'
    b.inputs['Subsurface Weight'].default_value = 0.35
    b.inputs['Subsurface Radius'].default_value = (1.0, 0.32, 0.16)
    b.inputs['Subsurface Scale'].default_value = 0.006          # metres

def mask_material(body):
    m = bpy.data.materials.new('zone_mask'); m.use_nodes = True; nt = m.node_tree
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'GEOMETRY'; at.attribute_name = 'skin_zones'
    em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(at.outputs['Color'], em.inputs['Color'])
    nt.links.new(em.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    body.data.materials.clear(); body.data.materials.append(m)

# ---------------------------------------------------------------- build
if variant.startswith('jake'): arm, meshes, body, head_mats, skin_mats, HEAD = build_jake()
else: arm, meshes, body, head_mats, skin_mats, HEAD = build_mpfb()
bpy.context.view_layer.update()
head_z = (arm.matrix_world @ arm.data.bones[HEAD].head_local).z
zone_attribute(body, head_mats, head_z)
up = variant.endswith('_up')
if up:
    s = max(body.matrix_world.to_scale())
    for m in skin_mats:
        is_face = m.name.startswith('Std_Skin_Head') or not variant.startswith('jake')
        for nt, b in principled_nodes(m.node_tree):
            upgrade_skin(nt, b, s, face=is_face)
if MASK: mask_material(body)

# pose: one frame of CMU 113_21 "standing still" (calm idle), the same frame for both rigs
import mocap
seq = mocap.Sequence(fps=30); seq.add('idle_still', start=0.0, end=3.0)
res = mocap.apply(arm, seq, start_frame=1, at=(0, 0), heading=0)
POSE_F = 45
bpy.context.scene.frame_set(POSE_F)
bpy.context.view_layer.update()
pb = arm.pose.bones[HEAD]
head = arm.matrix_world @ pb.head; headtip = arm.matrix_world @ pb.tail
print('HEIGHT', HEIGHT, 'head', head)

# ---------------------------------------------------------------- stage: light + camera (all relative to the head)
sc = bpy.context.scene
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
env = w.node_tree.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load('/home/user/work/studio_small_09_2k.hdr')
bg = w.node_tree.nodes['Background']; bg.inputs['Strength'].default_value = 0.25
w.node_tree.links.new(env.outputs['Color'], bg.inputs['Color'])
# camera never sees the HDRI: a dark backdrop behind the character
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 2.5, 1.5), rotation=(math.radians(90), 0, 0))
bd = bpy.context.object; bm = bpy.data.materials.new('backdrop'); bm.use_nodes = True
bm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.045, 0.05, 0.06, 1)
bm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.9; bd.data.materials.append(bm)

def area(name, loc, energy, size, color, target):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = energy; l.size = size; l.color = color
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
    d = (Vector(target) - Vector(loc)); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return o
face_c = head + Vector((0, -0.02, 0.09))
area('key', face_c + Vector((-1.1, -1.3, 0.75)), 260, 0.9, (1.0, 0.96, 0.90), face_c)
area('fill', face_c + Vector((1.4, -1.0, 0.0)), 50, 1.5, (0.92, 0.95, 1.0), face_c)
area('rim', face_c + Vector((0.7, 1.4, 0.35)), 240, 0.5, (1.0, 0.93, 0.85), face_c)
area('rim2', face_c + Vector((-0.8, 1.3, 0.2)), 120, 0.5, (0.9, 0.93, 1.0), face_c)

def cam(name, dist, lens, aim, yaw=-22, pitch=2):
    c = bpy.data.cameras.new(name); c.lens = lens; c.sensor_fit = 'VERTICAL'; c.sensor_height = 24
    o = bpy.data.objects.new(name, c); sc.collection.objects.link(o)
    y, p = math.radians(yaw), math.radians(pitch)
    o.location = aim + Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p))) * dist
    o.rotation_euler = (aim - o.location).to_track_quat('-Z', 'Y').to_euler()
    return o
cams = {'portrait': cam('portrait', 1.55, 70, head + Vector((0, 0, -0.04))),
        'closeup': cam('closeup', 0.95, 85, face_c + Vector((0, 0, 0.0)), pitch=6)}

sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.02
sc.render.use_motion_blur = False
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'None'
sc.render.resolution_x, sc.render.resolution_y = 720, 960
sc.render.image_settings.file_format = 'PNG'
which = ['closeup'] if MASK else list(cams)
for k in which:
    sc.camera = cams[k]
    sc.render.filepath = os.path.join(OUT, f'{variant}{"_mask" if MASK else ""}_{k}.png')
    if MASK: sc.cycles.samples = 8
    bpy.ops.render.render(write_still=True)
    print('WROTE', sc.render.filepath)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f'{variant}.blend'))

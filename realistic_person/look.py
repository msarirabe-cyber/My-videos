# Executed inside build.py (shares its globals): materials, hair, clothing.
J = lambda k: np.array(JNT[k])
NECK = J('neck01____head'); HEADJ = J('head____head')
SH_L = J('upperarm01.L____head'); ELB_L = J('lowerarm01.L____head')
EYE_Z = (EYE_L[2] + EYE_R[2]) / 2; EYE_Y = (EYE_L[1] + EYE_R[1]) / 2
print('LANDMARKS eyeL', EYE_L, 'teeth', TEETH, 'neck', NECK, 'head', HEADJ, 'shoulder', SH_L, 'elbow', ELB_L)

P = BV                                                     # body verts in world space (after floor shift)
x, y, z = P[:, 0], P[:, 1], P[:, 2]
ax = np.abs(x)
nrm = np.array([v.normal[:] for v in body.data.vertices])


def g2(dx, dy, dz, sx, sy, sz):
    return np.exp(-((dx / sx) ** 2 + (dy / sy) ** 2 + (dz / sz) ** 2))


def vgroup(ob, name, w):
    vg = ob.vertex_groups.new(name=name)
    for i, wi in enumerate(w):
        if wi > 0.002:
            vg.add([i], float(min(1, wi)), 'REPLACE')
    return vg


def vcolor(ob, name, vals):
    a = ob.data.color_attributes.new(name, 'FLOAT_COLOR', 'POINT')
    for i, c in enumerate(vals):
        a.data[i].color = (float(c[0]), float(c[1]), float(c[2]), 1.0)


head = z > NECK[2] - 0.02
front = y < EYE_Y + 0.02
# --- facial masks (soft) ---
lips = g2(x, 0, z - (TEETH[2] - 0.003), 0.026, 1, 0.0125) * (y < TEETH[1] - 0.02) * head
lips = np.clip(lips * 1.6 - 0.25, 0, 1)
cheeks = (g2(x - EYE_L[0] - 0.008, y - EYE_Y, z - EYE_Z + 0.04, 0.022, 0.05, 0.02) +
          g2(x - EYE_R[0] + 0.008, y - EYE_Y, z - EYE_Z + 0.04, 0.022, 0.05, 0.02)) * front * head
nose_tip_i = np.argmin(np.where(head & (ax < 0.01) & (z < EYE_Z) & (z > TEETH[2]), y, 9))
NT = P[nose_tip_i]
nose = g2(x, y - NT[1], z - NT[2], 0.014, 0.03, 0.016) * head
ears = np.clip((ax - EYE_L[0] - 0.035) / 0.02, 0, 1) * head * (z < EYE_Z + 0.04) * (z > TEETH[2] - 0.02) * (y > EYE_Y)
under_eye = (g2(x - EYE_L[0], y - EYE_Y, z - EYE_Z + 0.018, 0.016, 0.03, 0.007) +
             g2(x - EYE_R[0], y - EYE_Y, z - EYE_Z + 0.018, 0.016, 0.03, 0.007)) * front * head
# stubble / beard shadow region: jaw, chin, upper lip, below ears
jaw = head * (z < TEETH[2] + 0.02) * (z > NECK[2] - 0.01) * np.clip((EYE_Y + 0.03 - y) / 0.03, 0, 1)
upper_lip = g2(x, 0, z - TEETH[2] - 0.016, 0.024, 1, 0.008) * (y < TEETH[1] - 0.015)
stubble = np.clip(np.maximum(jaw, upper_lip) - lips * 1.5 - nose, 0, 1)
stubble *= np.clip((ax - 0.0) / 0.001, 0, 1)
stubble *= 1 - np.clip((z - (TEETH[2] - 0.0)) / 0.02, 0, 1) * (ax > 0.03)        # no stubble on upper cheeks
print('nose tip', NT, 'lips verts', (lips > 0.5).sum())
vcolor(body, 'mask1', np.stack([lips, np.clip(cheeks + 0.6 * nose + 0.7 * ears, 0, 1), np.clip(under_eye, 0, 1)], 1))
vcolor(body, 'mask2', np.stack([np.clip(stubble, 0, 1), np.clip(nose * 1.2 + g2(x, y, z - EYE_Z - 0.06, 0.03, 0.2, 0.025) * front, 0, 1), np.zeros(len(P))], 1))


def node(nt, typ, loc=(0, 0), **kw):
    n = nt.nodes.new(typ); n.location = loc
    for k, v in kw.items():
        setattr(n, k, v)
    return n


# ---------------- skin ----------------
skin = bpy.data.materials.new('Skin'); skin.use_nodes = True; nt = skin.node_tree; L = nt.links
bsdf = nt.nodes['Principled BSDF']
a1 = node(nt, 'ShaderNodeVertexColor', (-1400, 300), layer_name='mask1')
a2 = node(nt, 'ShaderNodeVertexColor', (-1400, 0), layer_name='mask2')
s1 = node(nt, 'ShaderNodeSeparateColor', (-1200, 300)); L.new(a1.outputs[0], s1.inputs[0])
s2 = node(nt, 'ShaderNodeSeparateColor', (-1200, 0)); L.new(a2.outputs[0], s2.inputs[0])
tc = node(nt, 'ShaderNodeTexCoord', (-1600, -300))


def noise(scale, detail, loc, rough=0.5):
    n = node(nt, 'ShaderNodeTexNoise', loc); n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough
    L.new(tc.outputs['Object'], n.inputs['Vector']); return n


def mix(a, b, fac, loc, blend='MIX'):
    m = node(nt, 'ShaderNodeMix', loc); m.data_type = 'RGBA'; m.blend_type = blend
    for inp, v in ((m.inputs[6], a), (m.inputs[7], b), (m.inputs[0], fac)):
        if isinstance(v, (tuple, list)): inp.default_value = v if len(v) == 4 else (*v, 1)
        elif isinstance(v, (int, float)): inp.default_value = v
        else: L.new(v, inp)
    return m.outputs[2]


def mathn(op, a, b, loc):
    m = node(nt, 'ShaderNodeMath', loc, operation=op)
    for inp, v in ((m.inputs[0], a), (m.inputs[1], b)):
        if isinstance(v, (int, float)): inp.default_value = v
        else: L.new(v, inp)
    return m.outputs[0]


BASE = (0.46, 0.245, 0.16)                                   # linear light-medium skin
blotch = noise(35, 7, (-1200, -300), 0.6)
fine = noise(400, 4, (-1200, -500))
c = mix(BASE, (0.48, 0.25, 0.19), blotch.outputs['Fac'], (-900, 300))
c = mix(c, (0.62, 0.36, 0.27), mathn('MULTIPLY', fine.outputs['Fac'], 0.5, (-950, -500)), (-750, 300))
c = mix(c, (0.52, 0.18, 0.14), mathn('MULTIPLY', s1.outputs[1], 0.7, (-950, 150)), (-600, 300))     # flushed cheeks/nose/ears
c = mix(c, (0.40, 0.21, 0.19), mathn('MULTIPLY', s1.outputs[2], 0.35, (-950, 100)), (-450, 300))     # under-eye
c = mix(c, (0.36, 0.11, 0.10), s1.outputs[0], (-300, 300))                                             # lips
spots = noise(900, 2, (-1200, -700))
st_dots = mathn('GREATER_THAN', spots.outputs['Fac'], 0.5, (-950, -700))
st = mathn('MULTIPLY', mathn('MULTIPLY', s2.outputs[0], st_dots, (-800, -100)), 0.45, (-650, -100))
c = mix(c, (0.20, 0.13, 0.10), st, (-150, 300))                                                        # stubble shadow
c = mix(c, (0.30, 0.20, 0.15), mathn('MULTIPLY', s2.outputs[0], 0.12, (-500, -150)), (0, 300))
L.new(c, bsdf.inputs['Base Color'])
bsdf.subsurface_method = 'RANDOM_WALK_SKIN'
bsdf.inputs['Subsurface Weight'].default_value = 1.0
bsdf.inputs['Subsurface Radius'].default_value = (1.0, 0.38, 0.22)
bsdf.inputs['Subsurface Scale'].default_value = 0.007
bsdf.inputs['IOR'].default_value = 1.4
bsdf.inputs['Specular IOR Level'].default_value = 0.55
rough = mathn('SUBTRACT', 0.52, mathn('MULTIPLY', s2.outputs[1], 0.14, (-500, -350)), (-300, -350))
rough = mathn('SUBTRACT', rough, mathn('MULTIPLY', s1.outputs[0], 0.15, (-500, -420)), (-150, -350))
rough = mathn('ADD', rough, mathn('MULTIPLY', blotch.outputs['Fac'], 0.12, (-500, -480)), (0, -350))
L.new(rough, bsdf.inputs['Roughness'])
# micro-detail: pores (voronoi) + fine wrinkles (noise)
vor = node(nt, 'ShaderNodeTexVoronoi', (-900, -900)); vor.feature = 'DISTANCE_TO_EDGE'
vor.inputs['Scale'].default_value = 2200; L.new(tc.outputs['Object'], vor.inputs['Vector'])
wr = noise(700, 8, (-900, -1100), 0.6)
h = mathn('ADD', mathn('MULTIPLY', vor.outputs['Distance'], 1.0, (-700, -900)), mathn('MULTIPLY', wr.outputs['Fac'], 0.6, (-700, -1100)), (-550, -1000))
bump = node(nt, 'ShaderNodeBump', (-350, -1000)); bump.inputs['Strength'].default_value = 0.3
bump.inputs['Distance'].default_value = 0.0004; L.new(h, bump.inputs['Height'])
L.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
body.data.materials.clear(); body.data.materials.append(skin)

# ---------------- eyes ----------------
em = bpy.data.materials.new('Eye'); em.use_nodes = True; ent = em.node_tree; EL = ent.links
eb = ent.nodes['Principled BSDF']
tex = ent.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(os.path.abspath(f'{DATA}/brown_eye.png'))
EL.new(tex.outputs['Color'], eb.inputs['Base Color'])
eb.inputs['Roughness'].default_value = 0.4
eb.inputs['Subsurface Weight'].default_value = 0.1; eb.inputs['Subsurface Scale'].default_value = 0.002
tr = ent.nodes.new('ShaderNodeBsdfTransparent')
gl = ent.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.01
fr = ent.nodes.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value = 1.38
cm_ = ent.nodes.new('ShaderNodeMixShader'); EL.new(fr.outputs[0], cm_.inputs[0]); EL.new(tr.outputs[0], cm_.inputs[1]); EL.new(gl.outputs[0], cm_.inputs[2])
mm = ent.nodes.new('ShaderNodeMixShader'); EL.new(tex.outputs['Alpha'], mm.inputs[0]); EL.new(cm_.outputs[0], mm.inputs[1]); EL.new(eb.outputs[0], mm.inputs[2])
EL.new(mm.outputs[0], ent.nodes['Material Output'].inputs['Surface'])
eyes.data.materials.append(em)

# ---------------- hair (explicit strands as a Curves object) ----------------
def hair_mat(name, melanin, rough=0.3, redness=0.35):
    m = bpy.data.materials.new(name); m.use_nodes = True; mt = m.node_tree
    for n in list(mt.nodes):
        if n.type == 'BSDF_PRINCIPLED': mt.nodes.remove(n)
    hb = mt.nodes.new('ShaderNodeBsdfHairPrincipled')
    hb.parametrization = 'MELANIN'
    hb.inputs['Melanin'].default_value = melanin; hb.inputs['Melanin Redness'].default_value = redness
    hb.inputs['Roughness'].default_value = rough; hb.inputs['Radial Roughness'].default_value = 0.4
    hb.inputs['Random Roughness'].default_value = 0.2; hb.inputs['Random Color'].default_value = 0.15
    mt.links.new(hb.outputs[0], mt.nodes['Material Output'].inputs['Surface'])
    return m


hm = hair_mat('Hair', 0.9, 0.28, 0.2)
rng = np.random.default_rng(7)

# evaluated (subdivided) surface for roots so strands sit exactly on the rendered skin
sub.levels = 2
dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); em_ = ev.to_mesh()
em_.calc_loop_triangles()
EP_ = np.empty(len(em_.vertices) * 3); em_.vertices.foreach_get('co', EP_); EP_ = EP_.reshape(-1, 3) + np.array(body.location)
TRI = np.empty(len(em_.loop_triangles) * 3, int); em_.loop_triangles.foreach_get('vertices', TRI); TRI = TRI.reshape(-1, 3)
ev.to_mesh_clear(); sub.levels = 1
A_, B_, C_ = EP_[TRI[:, 0]], EP_[TRI[:, 1]], EP_[TRI[:, 2]]
TN = np.cross(B_ - A_, C_ - A_); TAREA = np.linalg.norm(TN, axis=1) / 2; TN /= (2 * TAREA[:, None] + 1e-12)
TC = (A_ + B_ + C_) / 3


def sample(weight_fn, n):
    w = weight_fn(TC) * TAREA
    pr = w / w.sum(); ti = rng.choice(len(TRI), n, p=pr)
    u, v = rng.random(n), rng.random(n); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]
    P0 = A_[ti] + (B_[ti] - A_[ti]) * u[:, None] + (C_[ti] - A_[ti]) * v[:, None]
    N0 = TN[ti]
    out = (N0 * (P0 - np.array([0, EYE_Y + 0.07, EYE_Z]))).sum(1) < 0      # make normals point outward from head
    N0[out] *= -1
    return P0, N0


def tangent(N, d):
    t = d - N * (N * d).sum(1, keepdims=True); return t / (np.linalg.norm(t, axis=1, keepdims=True) + 1e-9)


def jitter(t, N, amt):
    r = rng.normal(0, amt, t.shape); return tangent(N, t + r)


CURVES = []


def add_strands(name, P0, N0, T0, length, lift, npts, r_root, r_tip, curl=0.0, mat=None):
    n = len(P0); t = np.linspace(0, 1, npts)
    L = np.broadcast_to(length, (n,))[:, None, None]; Lf = np.broadcast_to(lift, (n,))[:, None, None]
    tt = t[None, :, None]
    # tangent run + lift that rises then lies back toward the surface (curl adds droop along the normal)
    pts = P0[:, None] + T0[:, None] * L * tt + N0[:, None] * (Lf * np.sin(np.pi * tt * 0.6) + curl * L * tt ** 2)
    rad = np.broadcast_to(r_root + (r_tip - r_root) * t, (n, npts))
    cd = bpy.data.hair_curves.new(name); cd.add_curves([npts] * n)
    cd.attributes['position'].data.foreach_set('vector', pts.reshape(-1).astype(np.float32))
    ra = cd.attributes.get('radius') or cd.attributes.new('radius', 'FLOAT', 'POINT')
    ra.data.foreach_set('value', rad.reshape(-1).astype(np.float32))
    cd.materials.append(mat or hm)
    ob = bpy.data.objects.new(name, cd); sc.collection.objects.link(ob)
    CURVES.append(ob)
    return ob


def scalp_w_fn(Q):
    qx, qy, qz = Q[:, 0], Q[:, 1], Q[:, 2]; qax = np.abs(qx)
    yy = qy - (EYE_Y + 0.07)                                     # <0 front, >0 back
    side = np.clip((qax - 0.035) / 0.035, 0, 1); side = side * side * (3 - 2 * side)
    temple = np.exp(-((qax - 0.05) / 0.012) ** 2) * (yy < -0.04) * 0.012   # slight temple recession
    hl = (EYE_Z + 0.056) + temple - side * 0.05 - np.clip(yy + 0.03, 0, None) * 1.3
    hl = np.maximum(hl, NECK[2] + 0.035)
    wob = 0.0035 * np.sin(qx * 260 + 1.3) + 0.0025 * np.sin(qx * 610 + 0.4) + 0.002 * np.sin(qy * 420 + qx * 90)
    w = np.clip((qz - hl + wob) / 0.011, 0, 1) ** 1.5                 # irregular, soft hairline
    ear_c = np.array([EYE_L[0] + 0.05, EYE_Y + 0.075, EYE_Z - 0.012])
    ear = ((qax - ear_c[0]) / 0.034) ** 2 + ((qy - ear_c[1]) / 0.034) ** 2 + ((qz - ear_c[2]) / 0.044) ** 2 < 1
    w[ear] = 0
    burn = (qax > 0.055) & (qy < ear_c[1] - 0.022) & (qy > ear_c[1] - 0.04) & (qz > EYE_Z - 0.03)  # sideburns
    w[burn] = np.maximum(w[burn], 0.8)
    face = (qy < EYE_Y + 0.015) & (qz < EYE_Z + 0.045) & (qax < 0.06)
    w[face] = 0
    return w * (qz > NECK[2])


P0, N0 = sample(scalp_w_fn, 140000)
origin = np.array([0.0, EYE_Y - 0.05, EYE_Z + 0.02])            # strands radiate back from the front hairline
comb = P0 - origin; comb[:, 2] -= 0.02
comb /= np.linalg.norm(comb, axis=1, keepdims=True)
field = np.zeros_like(P0)
for kk in range(6):                                                # smooth random field -> strands form locks
    fq = rng.normal(0, 1, 3); fq = fq / np.linalg.norm(fq) * rng.uniform(60, 160); ph = rng.uniform(0, 6.3)
    amp = rng.normal(0, 0.22, 3)
    field += np.sin(P0 @ fq + ph)[:, None] * amp
T0 = jitter(tangent(N0, comb + field), N0, 0.07)
zt = np.clip((P0[:, 2] - (EYE_Z + 0.03)) / 0.08, 0, 1)            # 0 at sides/back, 1 at crown
frontness = np.clip(-(P0[:, 1] - (EYE_Y + 0.07)) / 0.09, 0, 1)
Lh = (0.012 + 0.040 * zt ** 1.1 + 0.015 * frontness * zt) * rng.uniform(0.7, 1.15, len(P0))
lift = (0.002 + 0.009 * zt * (0.6 + 0.7 * frontness)) * rng.uniform(0.5, 1.3, len(P0))
add_strands('ScalpHair', P0, N0, T0, Lh, lift, 8, 0.00005, 0.000018, curl=-0.03)
print('scalp strands', len(P0))

# eyebrows
for sx, E, nm in ((1, EYE_L, 'L'), (-1, EYE_R, 'R')):
    def brow_fn(Q, sx=sx, E=E):
        d = (Q[:, 0] - E[0]) * sx
        arch = EYE_Z + 0.017 + 0.0055 * np.exp(-((d - 0.003) / 0.012) ** 2) - 0.004 * np.clip(d / 0.02, 0, 1) ** 2
        th = 0.0045 - 0.0018 * np.clip((d + 0.005) / 0.025, 0, 1)
        w = np.exp(-(np.clip(np.abs(d + 0.003) - 0.017, 0, None) / 0.003) ** 2) * np.exp(-((Q[:, 2] - arch) / th) ** 2)
        return w * (Q[:, 1] < EYE_Y - 0.005) * (np.abs(Q[:, 0]) > 0.006) * (Q[:, 2] > arch - 0.0045)
    P0, N0 = sample(brow_fn, 1400)
    d = (P0[:, 0] - E[0]) * sx
    up = np.clip(0.9 - (d + 0.015) / 0.012, 0.15, 0.9)               # medial hairs point up, lateral ones sweep out
    dirv = np.stack([sx * (1 - up), np.zeros_like(up), up + 0.15], 1)
    T0 = jitter(tangent(N0, dirv), N0, 0.12)
    add_strands('Brow' + nm, P0, N0, T0, rng.uniform(0.006, 0.010, len(P0)), 0.0008, 5, 0.000045, 0.000012, curl=-0.08)

# eyelashes: roots on the lid-margin skin closest to each eyeball
lashmat = hair_mat('Lash', 1.0, 0.45, 0.0)
for E_, nm in ((EYEV[EYEV[:, 0] > 0], 'L'), (EYEV[EYEV[:, 0] < 0], 'R')):
    Ec = E_.mean(0); r = np.linalg.norm(E_ - Ec, axis=1).max()
    dist = np.linalg.norm(P - Ec, axis=1)
    for upper, cnt, ln, zsign in ((True, 150, 0.0065, 1), (False, 30, 0.003, -1)):
        dE = np.linalg.norm(EP_ - Ec, axis=1)
        cand = np.where((dE < r + 0.004) & (EP_[:, 1] < Ec[1] - r * 0.3) & ((EP_[:, 2] - Ec[2]) * zsign > 0))[0]
        bins = {}
        for i in cand:                                              # per x-slice, the vertex nearest the eye opening
            kb = int(round((EP_[i, 0] - Ec[0]) / 0.0008))
            if kb not in bins or (EP_[i, 2] - EP_[bins[kb], 2]) * zsign < 0: bins[kb] = i
        edge = np.array([EP_[bins[k]] for k in sorted(bins)])
        if len(edge) < 3: print('no lash edge', nm, upper); continue
        nE = len(edge); edge = edge[int(nE * 0.18): nE - int(nE * 0.16)]       # skip the corners
        seg_i = rng.integers(0, len(edge) - 1, cnt); k = rng.random(cnt)[:, None]
        R0 = edge[seg_i] * (1 - k) + edge[seg_i + 1] * k
        R0[:, 2] -= zsign * 0.0006; R0[:, 1] -= 0.0004
        idx = cand
        radial = R0 - Ec; radial /= np.linalg.norm(radial, axis=1, keepdims=True)
        dirv = radial * 0.25 + np.array([0, -1.0, 0.3 * zsign]); dirv /= np.linalg.norm(dirv, axis=1, keepdims=True)
        upv = np.tile(np.array([0, 0, zsign], float), (cnt, 1))
        add_strands(f'Lash{nm}{int(upper)}', R0, upv, dirv, rng.uniform(0.75, 1.0, cnt) * ln, 0.0, 6, 0.00009, 0.00002,
                    curl=0.45, mat=lashmat)
        print('lashes', nm, upper, len(idx))
lash.hide_render = True; scalp.hide_render = True

# ---------------- t-shirt (body copy cut with planes, then inflated) ----------------
bm_ = bmesh.new(); bm_.from_mesh(body.data)
bmesh.ops.subdivide_edges(bm_, edges=bm_.edges[:], cuts=1, use_grid_fill=True)
off = Vector((0, 0, body.location.z))
def cut(co, no):
    co = Vector(co) - off; no = Vector(no).normalized()
    geom = bm_.verts[:] + bm_.edges[:] + bm_.faces[:]
    bmesh.ops.bisect_plane(bm_, geom=geom, plane_co=co, plane_no=no, clear_outer=True)
cut((0, NECK[1], NECK[2] + 0.02), (0, -0.2, 1))                    # remove head/neck
# crew-neck hole: ellipse around the neck base, dipping lower at the front
NC = NECK - np.array([0, 0, body.location.z])
dead = []
for f in bm_.faces:
    c_ = f.calc_center_median()
    ex = (c_.x / 0.078) ** 2 + ((c_.y - NC[1] + 0.006) / 0.07) ** 2
    zc = NC[2] - 0.028 - 0.03 * max(0, -(c_.y - NC[1]) / 0.08) ** 1.5
    if ex < 1 and c_.z > zc: dead.append(f)
bmesh.ops.delete(bm_, geom=dead, context='FACES')
for it in range(12):                                                # smooth the neckline loop
    bnd = [v for v in bm_.verts if v.is_boundary and v.co.z > NC[2] - 0.12]
    newp = {}
    for v in bnd:
        nb = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
        if len(nb) == 2: newp[v] = (v.co * 2 + nb[0].co + nb[1].co) / 4
    for v, co in newp.items(): v.co = co
cut((0, 0, J('pelvis.L____head')[2] - 0.06), (0, 0, -1))           # hem
for sgn in (1, -1):
    shj = J('upperarm01.L____head') * np.array([sgn, 1, 1]); elb = J('lowerarm01.L____head') * np.array([sgn, 1, 1])
    d = elb - shj; d /= np.linalg.norm(d)
    cut(shj + d * 0.13, d)                                         # short sleeves
# keep only the largest connected piece
bm_.verts.ensure_lookup_table(); seen = set(); islands = []
for v0 in bm_.verts:
    if v0.index in seen: continue
    stack = [v0]; isl = []; seen.add(v0.index)
    while stack:
        v = stack.pop(); isl.append(v)
        for e in v.link_edges:
            o = e.other_vert(v)
            if o.index not in seen: seen.add(o.index); stack.append(o)
    islands.append(isl)
islands.sort(key=len)
for isl in islands[:-1]:
    bmesh.ops.delete(bm_, geom=isl, context='VERTS')
shirt_me = bpy.data.meshes.new('Shirt'); bm_.to_mesh(shirt_me); bm_.free()
shirt_me.materials.clear()
shirt = bpy.data.objects.new('Shirt', shirt_me); sc.collection.objects.link(shirt)
shirt.location = body.location
shirt.vertex_groups.clear() if hasattr(shirt, 'vertex_groups') else None
for prop in list(shirt_me.color_attributes):
    shirt_me.color_attributes.remove(prop)
dis = shirt.modifiers.new('Inflate', 'DISPLACE'); dis.strength = 0.007; dis.mid_level = 0
s2_ = shirt.modifiers.new('Subd', 'SUBSURF'); s2_.levels = 1; s2_.render_levels = 2
folds = bpy.data.textures.new('Folds', 'CLOUDS'); folds.noise_scale = 0.09; folds.noise_depth = 2
d2 = shirt.modifiers.new('Folds', 'DISPLACE'); d2.texture = folds; d2.texture_coords = 'GLOBAL'; d2.strength = 0.0035
sol = shirt.modifiers.new('Thick', 'SOLIDIFY'); sol.thickness = 0.0025; sol.offset = 1
sm = bpy.data.materials.new('Cotton'); sm.use_nodes = True; snt = sm.node_tree; sb = snt.nodes['Principled BSDF']
sb.inputs['Base Color'].default_value = (0.012, 0.016, 0.026, 1)
sb.inputs['Roughness'].default_value = 0.85
sb.inputs['Sheen Weight'].default_value = 0.25; sb.inputs['Sheen Roughness'].default_value = 0.4
wv = snt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 900; wv.inputs['Distortion'].default_value = 2
bp = snt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.15; bp.inputs['Distance'].default_value = 0.0003
tcs = snt.nodes.new('ShaderNodeTexCoord'); snt.links.new(tcs.outputs['Object'], wv.inputs['Vector'])
snt.links.new(wv.outputs['Fac'], bp.inputs['Height']); snt.links.new(bp.outputs['Normal'], sb.inputs['Normal'])
shirt_me.materials.append(sm)
for ms in list(shirt.modifiers): pass
# remove particle systems copied? (mesh copy carries none); keep hair off the shirt
sc.cycles.max_bounces = 8; sc.cycles.diffuse_bounces = 3; sc.cycles.transparent_max_bounces = 16

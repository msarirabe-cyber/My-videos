"""Test B: add Rigify face bones (from Rigify's Human meta-rig) to Cool Man and bind them to his head.
Output: assets/characters/cool_man/cool_man_face_rig.blend (scene.gltf is left untouched).
Steps: import glTF -> weld the head mesh's UV-seam splits -> fit the Rigify face bones to his
eye holes / mouth / face surface -> add them under mixamorig:Head -> automatic (heat) weights on
a copy -> transfer the face weights onto the head, keeping his own neck/head weights elsewhere ->
eyes on eye bones, lower teeth on the jaw."""
import bpy, bmesh, addon_utils, numpy as np, os, math, collections
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'cool_man_face_rig.blend')
REMOVE_GLASSES = os.environ.get('REMOVE_GLASSES', '1') == '1'   # glasses cut through the raised brows -> removed

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable('rigify', default_set=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, 'scene.gltf'))
for o in list(bpy.data.objects):
    if o.type == 'MESH' and not o.data.materials:          # glTF bone-shape sphere
        bpy.data.objects.remove(o)
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
arm.name = 'CoolMan.rig'
if arm.animation_data: arm.animation_data.action = None
byname = {o.data.materials[0].name.split('.')[0]: o for o in bpy.data.objects if o.type == 'MESH'}
head = byname['Wolf3D_Skin']; teeth = byname['Wolf3D_Teeth']; glasses = byname.pop('Wolf3D_Glasses')
eyes = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.materials[0].name.startswith('Wolf3D_Eye')]
for k, o in byname.items(): o.name = 'CoolMan.' + k.replace('Wolf3D_', '')
for o in eyes:
    o.name = 'CoolMan.Eye.' + ('L' if (o.matrix_world @ Vector(o.bound_box[0])).x + (o.matrix_world @ Vector(o.bound_box[6])).x > 0 else 'R')
if REMOVE_GLASSES:
    bpy.data.objects.remove(glasses)
HEADB = [b.name for b in arm.data.bones if 'Head_' in b.name and 'Top' not in b.name][0]
NECKB = [b.name for b in arm.data.bones if 'Neck_' in b.name][0]

def world_verts(o):
    return np.array([o.matrix_world @ v.co for v in o.data.vertices])
HV = world_verts(head)
# (landmarks are read from the UV-seam loops BEFORE welding)
# ---- 1. landmarks on Cool Man -------------------------------------------------------------------
def sphere_fit(P):
    A = np.c_[2 * P, np.ones(len(P))]; b = (P ** 2).sum(1)
    c = np.linalg.lstsq(A, b, rcond=None)[0]; r = math.sqrt(c[3] + (c[:3] ** 2).sum())
    return c[:3], r
eyeC = {}
for o in eyes:
    c, r = sphere_fit(world_verts(o)); eyeC[o.name[-1]] = (c, r)
print('EYES', {k: (v[0].round(4), round(v[1], 4)) for k, v in eyeC.items()})
# boundary loops of the welded head: eye holes + mouth slit
bm = bmesh.new(); bm.from_mesh(head.data); bm.verts.ensure_lookup_table()
adj = collections.defaultdict(list)
for e in bm.edges:
    if e.is_boundary:
        a, b = e.verts; adj[a.index].append(b.index); adj[b.index].append(a.index)
seen = set(); loops = []
for s in adj:
    if s in seen: continue
    L = [s]; seen.add(s); cur = s
    while True:
        nx = [n for n in adj[cur] if n not in seen]
        if not nx: break
        cur = nx[0]; seen.add(cur); L.append(cur)
    loops.append(np.array([HV[i] for i in L]))
bm.free()
def loop_near(p, maxd=0.03):
    best = min(loops, key=lambda L: np.linalg.norm(L.mean(0) - p))
    return best if np.linalg.norm(best.mean(0) - p) < maxd else None
eyeLoop = {s: loop_near(eyeC[s][0] + np.array([0, -eyeC[s][1], 0])) for s in 'LR'}
# mouth slit = the widest small loop in front below the eyes
cand = [L for L in loops if L[:, 2].mean() < min(eyeC['L'][0][2], eyeC['R'][0][2]) - 0.03 and L[:, 1].min() < -0.09 and len(L) > 8 and np.ptp(L[:, 1]) < 0.03]
for L in loops: print("LOOPW", len(L), L.min(0).round(3), L.max(0).round(3))
mouth = max(cand, key=lambda L: np.ptp(L[:, 0]) - 2 * np.ptp(L[:, 1]))
mL = mouth[mouth[:, 0].argmax()]; mR = mouth[mouth[:, 0].argmin()]
print('MOUTH corners', mL.round(4), mR.round(4), 'eye loops', {s: (None if l is None else len(l)) for s, l in eyeLoop.items()})

# ---- 2. weld UV-seam splits on the head so it can't tear --------------------------------------
bm = bmesh.new(); bm.from_mesh(head.data)
n0 = len(bm.verts); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); n1 = len(bm.verts)
bm.to_mesh(head.data); bm.free()
print('WELD head verts', n0, '->', n1)

HV = world_verts(head)

# ---- 3. Rigify human meta-rig: take its face bones -----------------------------------------------
bpy.ops.object.armature_human_metarig_add()
meta = bpy.context.active_object
def desc(b):
    out = [b]
    for c in b.children: out += desc(c)
    return out
FACE = [b for b in desc(meta.data.bones['face'])]
MB = {b.name: (np.array(b.head_local), np.array(b.tail_local), b.parent.name if b.parent else None, b.use_connect) for b in FACE}
bpy.data.objects.remove(meta)
me_eye = {'L': (MB['eye.L'][0], 0.0), 'R': (MB['eye.R'][0], 0.0)}
m_mouthL = MB['lip.T.L.001'][1]; m_mouthR = MB['lip.T.R.001'][1]
# per-axis affine: x from eye spacing, z from eye->mouth height, y from eye->lip depth
cmE = (eyeC['L'][0] + eyeC['R'][0]) / 2; mE = (MB['eye.L'][0] + MB['eye.R'][0]) / 2
cmM = (mL + mR) / 2; mM = (m_mouthL + m_mouthR) / 2
sx = (eyeC['L'][0][0] - eyeC['R'][0][0]) / (MB['eye.L'][0][0] - MB['eye.R'][0][0])
sz = (cmE[2] - cmM[2]) / (mE[2] - mM[2])
sy = (sx + sz) / 2
S = np.array([sx, sy, sz])
def aff(p):
    return cmE + (p - mE) * S
print('AFFINE scale', S.round(3))

# BVH of the head surface for snapping
bvh = BVHTree.FromPolygons([tuple(v) for v in HV], [tuple(p.vertices) for p in head.data.polygons])
def snap(p):
    q = bvh.find_nearest(Vector(p))[0]
    return np.array(q)
def on_loop(L, ctr, p_meta, c_meta):
    """lid point: same angle around the eye (in the XZ plane) on the eye-hole loop"""
    a = math.atan2(p_meta[2] - c_meta[2], p_meta[0] - c_meta[0])
    ang = np.arctan2(L[:, 2] - ctr[2], L[:, 0] - ctr[0])
    d = np.abs((ang - a + np.pi) % (2 * np.pi) - np.pi)
    return L[d.argmin()]

pts = {}
def fit_point(name, which):
    h, t, par, con = MB[name]
    p = h if which == 0 else t
    side = 'L' if name.endswith('.L') or '.L.' in name else ('R' if name.endswith('.R') or '.R.' in name else None)
    q = aff(p)
    if name.startswith('lid.') and eyeLoop.get(side) is not None:
        Lp = eyeLoop[side]; c_cm = Lp.mean(0)
        c_m = np.array([(MB[f'lid.T.{side}'][0][0] + MB[f'lid.B.{side}'][0][0]) / 2, 0, (MB[f'lid.T.{side}'][0][2] + MB[f'lid.B.{side}'][0][2]) / 2])
        return on_loop(Lp, c_cm, p, c_m)
    if name.startswith('eye.'):
        c, r = eyeC[side]
        return c if which == 0 else c + np.array([0, -r * 1.3, 0])
    if np.allclose(p, m_mouthL): return mL.copy()
    if np.allclose(p, m_mouthR): return mR.copy()
    if name.startswith(('teeth', 'tongue', 'jaw')) and not name.startswith(('jaw.L', 'jaw.R')):
        return q
    if name == 'face':
        return q
    return snap(q)

for n in MB:
    pts[(n, 0)] = fit_point(n, 0); pts[(n, 1)] = fit_point(n, 1)
# lips: pull the lip-centre points to the lip surface just above / below the slit
mz = (mL[2] + mR[2]) / 2
for n, w in (('lip.T.L', 0), ('lip.T.R', 0)):
    pts[(n, w)] = snap(np.array([0, cmM[1] - 0.02, mz + 0.006]))
for n, w in (('lip.B.L', 0), ('lip.B.R', 0)):
    pts[(n, w)] = snap(np.array([0, cmM[1] - 0.02, mz - 0.007]))
for s in 'LR':
    sg = 1 if s == 'L' else -1
    corner = mL if s == 'L' else mR
    pts[(f'lip.T.{s}', 1)] = snap(np.array([sg * abs(corner[0]) * 0.55, cmM[1] - 0.02, mz + 0.005]))
    pts[(f'lip.B.{s}', 1)] = snap(np.array([sg * abs(corner[0]) * 0.55, cmM[1] - 0.02, mz - 0.006]))
    pts[(f'lip.T.{s}.001', 0)] = pts[(f'lip.T.{s}', 1)]; pts[(f'lip.B.{s}.001', 0)] = pts[(f'lip.B.{s}', 1)]
# the meta-rig's 'jaw' bone lies under the chin; a real jaw hinges at the ear (TMJ):
# put the jaw head on the centre line at the height/depth of the jaw.L/R bone heads, tail at the chin
tmj = (pts[('jaw.L', 0)] + pts[('jaw.R', 0)]) / 2
pts[('jaw', 0)] = np.array([0.0, tmj[1], mz + 0.022]); print('JAW pivot', pts[('jaw', 0)].round(4), 'tmj', tmj.round(4))
# keep connected chains connected (child head = parent tail)
for n, (h, t, par, con) in MB.items():
    if con and par in MB:
        pts[(n, 0)] = pts[(par, 1)]

# ---- 4. add the bones to Cool Man's armature under his Head bone ---------------------------------
Ainv = np.array(arm.matrix_world.inverted())
def to_arm(p): return (Ainv @ np.r_[p, 1])[:3]
LOWER = {'chin', 'lip.B.L', 'lip.B.R', 'teeth.B', 'tongue', 'jaw.L.001', 'jaw.R.001', 'chin.L', 'chin.R'}
with bpy.context.temp_override(active_object=arm, object=arm, selected_objects=[arm]):
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.data.edit_bones
    for n in MB:
        b = eb.new(n); b.head = to_arm(pts[(n, 0)]); b.tail = to_arm(pts[(n, 1)])
        if (b.tail - b.head).length < 1e-4: b.tail = b.head + Vector((0, 0, 0.003))
        b.roll = 0
    for n, (h, t, par, con) in MB.items():
        b = eb[n]
        if n == 'face': b.parent = eb[HEADB]
        elif n in LOWER: b.use_connect = False; b.parent = eb['jaw']
        else: b.parent = eb[par]; b.use_connect = con
    for n in MB: eb[n].use_deform = n not in ('face',) and not n.startswith('ear')
    bpy.ops.object.mode_set(mode='OBJECT')

# ---- 5. automatic weights on a copy, with only Head/Neck + face bones ---------------------------
tmp = arm.copy(); tmp.data = arm.data.copy(); bpy.context.collection.objects.link(tmp)
keep = set(MB) | {HEADB, NECKB}
with bpy.context.temp_override(active_object=tmp, object=tmp, selected_objects=[tmp]):
    bpy.context.view_layer.objects.active = tmp
    bpy.ops.object.mode_set(mode='EDIT')
    for b in list(tmp.data.edit_bones):
        if b.name not in keep: tmp.data.edit_bones.remove(b)
    for b in tmp.data.edit_bones:
        b.use_deform = b.name in (HEADB, NECKB) or (b.name in MB and not b.name.startswith(('ear', 'eye', 'teeth', 'tongue', 'face')))
    bpy.ops.object.mode_set(mode='OBJECT')
hc = head.copy(); hc.data = head.data.copy(); bpy.context.collection.objects.link(hc)
hc.vertex_groups.clear(); hc.modifiers.clear(); hc.parent = None; hc.matrix_world = head.matrix_world
for o in bpy.context.view_layer.objects: o.select_set(False)
hc.select_set(True); tmp.select_set(True); bpy.context.view_layer.objects.active = tmp
with bpy.context.temp_override(active_object=tmp, object=tmp, selected_objects=[hc, tmp], selected_editable_objects=[hc, tmp]):
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
nV = len(head.data.vertices)
def wtable(o, names):
    T = {n: np.zeros(nV) for n in names}
    gi = {g.index: g.name for g in o.vertex_groups}
    for v in o.data.vertices:
        for g in v.groups:
            nm = gi[g.group]
            if nm in T: T[nm][v.index] = g.weight
    return T
facebones = [n for n in MB if tmp.data.bones.get(n) and tmp.data.bones[n].use_deform]
H = wtable(hc, facebones + [HEADB, NECKB])
tot = sum(H.values()); tot[tot == 0] = 1
for k in H: H[k] = H[k] / tot
fsum = sum(H[n] for n in facebones)
# region mask: full inside the face, fades out below the jaw / behind the cheeks
jawz = min(pts[('jaw', 1)][2], pts[('chin', 0)][2]) - 0.004
mask = np.clip((HV[:, 2] - (jawz - 0.012)) / 0.012, 0, 1) * np.clip((-HV[:, 1] - 0.0) / 0.03 + 0.4, 0, 1)
fw = {n: H[n] * mask for n in facebones}
# clean-up: heat weights on this low-poly head are blotchy -> Laplacian-smooth every face weight
SMOOTH = int(os.environ.get('SMOOTH', '6'))
nbr = [[] for _ in range(nV)]
for e in head.data.edges:
    a, b = e.vertices; nbr[a].append(b); nbr[b].append(a)
NB = [np.array(x) for x in nbr]
headw = H[HEADB] * mask + (1 - mask)            # what is not face stays on his own bones
for it in range(SMOOTH):
    for n in facebones:
        w = fw[n]; avg = np.array([w[x].mean() if len(x) else w[i] for i, x in enumerate(NB)])
        fw[n] = 0.5 * w + 0.5 * avg * mask
tot2 = sum(fw.values()) + headw; tot2[tot2 == 0] = 1
for n in facebones: fw[n] = fw[n] / np.maximum(tot2, 1.0)
scale_old = 1 - sum(fw.values())
orig = {g.name: np.zeros(nV) for g in head.vertex_groups}
gi = {g.index: g.name for g in head.vertex_groups}
for v in head.data.vertices:
    for g in v.groups: orig[gi[g.group]][v.index] = g.weight
os_ = sum(orig.values()); os_[os_ == 0] = 1
for g in head.vertex_groups:
    w = orig[g.name] / os_ * scale_old
    for i in np.nonzero(orig[g.name])[0]: g.add([int(i)], float(w[i]), 'REPLACE')
for n in facebones:
    g = head.vertex_groups.get(n) or head.vertex_groups.new(name=n)
    for i in np.nonzero(fw[n] > 1e-4)[0]: g.add([int(i)], float(fw[n][i]), 'REPLACE')
print('FACE WEIGHTS: verts with face influence', int((sum(fw.values()) > 0.01).sum()), 'of', nV)
bpy.data.objects.remove(hc); bpy.data.objects.remove(tmp)

# ---- 5b. eyelid clean-up: heat weights put his eyelid edges on the brow bones (the lids are only a few
# verts high), so lids couldn't close. Add lid pivot bones at each eye centre (they rotate the lid over
# the eyeball, like a game face rig) and weight the lid skin to them with a soft falloff.
nbrs = NB
lid_info = {}
with bpy.context.temp_override(active_object=arm, object=arm, selected_objects=[arm]):
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    for s_ in 'LR':
        c, r = eyeC[s_]
        for tb in ('T', 'B'):
            b = arm.data.edit_bones.new(f'lid_pivot.{tb}.{s_}')
            b.head = to_arm(c); b.tail = to_arm(c + np.array([0, -r * 1.2, 0])); b.roll = 0
            b.parent = arm.data.edit_bones[HEADB]; b.use_deform = True
    bpy.ops.object.mode_set(mode='OBJECT')
for s_ in 'LR':
    c, r = eyeC[s_]
    rel = HV - c; dist = np.linalg.norm(rel, axis=1)
    front = rel[:, 1] < -0.45 * r
    rim = np.where(front & (np.abs(dist - r) < 0.0015) & (np.abs(rel[:, 0]) < 1.3 * r))[0]
    if len(rim) == 0:
        print('NO RIM', s_); continue
    # distance of every vertex to the nearest rim vertex
    from scipy.spatial import cKDTree
    dr, _ = cKDTree(HV[rim]).query(HV)
    region = front & (dist < r + 0.009) & (np.abs(rel[:, 0]) < 1.35 * r)
    wl = np.clip(1 - dr / 0.0065, 0, 1) ** 1.5 * region
    up = rel[:, 2] > 0
    angT = math.degrees(math.atan2(rel[rim][up[rim]][:, 2].min() if up[rim].any() else 0.004, r))
    angB = math.degrees(math.atan2(rel[rim][~up[rim]][:, 2].max() if (~up[rim]).any() else -0.004, r))
    lid_info[s_] = (angT, angB)
    gT = head.vertex_groups.get(f'lid_pivot.T.{s_}') or head.vertex_groups.new(name=f'lid_pivot.T.{s_}')
    gB = head.vertex_groups.get(f'lid_pivot.B.{s_}') or head.vertex_groups.new(name=f'lid_pivot.B.{s_}')
    for i in np.nonzero(wl > 1e-3)[0]:
        i = int(i)
        for g in head.data.vertices[i].groups:          # scale everything else down
            g.weight = g.weight * (1 - wl[i])
        (gT if up[i] else gB).add([i], float(wl[i]), 'REPLACE')
    print('LID', s_, 'rim verts', len(rim), 'lid verts', int((wl > 0.01).sum()), 'rim angles T/B', round(angT, 1), round(angB, 1))
arm['lid_open_deg'] = float(np.mean([v[0] - v[1] for v in lid_info.values()])) if lid_info else 25.0

# ---- 6. eyes on eye bones, lower teeth on the jaw ---------------------------------------------------
for o in eyes:
    s = o.name[-1]; o.vertex_groups.clear()
    g = o.vertex_groups.new(name='eye.' + s); g.add(list(range(len(o.data.vertices))), 1.0, 'REPLACE')
TV = world_verts(teeth); teeth.vertex_groups.clear()
gT = teeth.vertex_groups.new(name=HEADB); gB = teeth.vertex_groups.new(name='teeth.B')
for i, p in enumerate(TV):
    (gB if p[2] < mz - 0.001 else gT).add([i], 1.0, 'REPLACE')

# ---- 7. save --------------------------------------------------------------------------------------
for pb in arm.pose.bones: pb.rotation_mode = 'XYZ' if pb.name in MB else pb.rotation_mode
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('SAVED', OUT, 'face bones', len(MB))

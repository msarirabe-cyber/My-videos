"""Second build step: materials, outfits (jeans-only copy, hoodie skin mask), rigid glasses, face drivers,
Limit Rotation constraints. ~/bpyenv/bin/python finish_lead.py <built.blend> <lead_man.blend>"""
import os, sys, math
import bpy, bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
src, out = args[0], args[1]
bpy.ops.wm.open_mainfile(filepath=src)
import face, lead, look_cast, mhlook
from look_cast import smooth_skin, suit_material, hair_material, plastic
from mhlook import eye_material, simple_material, _fresh, _tex, _new, img

R = lead.rig(); B = lead.body()
R.data.pose_position = 'REST'
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()

# ---------------------------------------------------------------- face units for this rig
face.bake_units(R)
lead.FACE_BONES = lead._face_bones(lead.load_units())

# ---------------------------------------------------------------- glasses: rigid on the Head bone
gl = lead.part(R, "spamrakuen_tbm_glasses_frames_01")
if gl.data.shape_keys:
    gl.shape_key_clear()
for vg in list(gl.vertex_groups):
    gl.vertex_groups.remove(vg)
vg = gl.vertex_groups.new(name="Head")
vg.add(list(range(len(gl.data.vertices))), 1.0, 'REPLACE')
gl.name = lead.NAME + ".glasses"

# ---------------------------------------------------------------- jeans-only copy of the tee suit
tee = lead.part(R, "male_casualsuit04")
jeans = tee.copy(); jeans.data = tee.data.copy(); jeans.name = lead.NAME + ".jeans"
for c in tee.users_collection:
    c.objects.link(jeans)
me = jeans.data
uv = me.uv_layers.active.data
bm = bmesh.new(); bm.from_mesh(me)
ul = bm.loops.layers.uv.active
kill = [f for f in bm.faces if sum(l[ul].uv.y for l in f.loops) / len(f.loops) > 0.57]
bmesh.ops.delete(bm, geom=kill, context='FACES')
bm.to_mesh(me); bm.free()
print("jeans faces", len(me.polygons), "removed", len(kill))

# ---------------------------------------------------------------- hoodie: hide the skin it covers (eroded)
hood = lead.part(R, "elvs_hooded_sweat_jacket1")
masks = [m for m in B.modifiers if m.type == 'MASK']
st = [(m, m.show_viewport) for m in masks]
for m in masks:
    m.show_viewport = False
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()


def world_mesh(o):
    e = o.evaluated_get(dg); m = e.to_mesh()
    n = len(m.vertices)
    co = np.empty(n * 3); m.vertices.foreach_get("co", co); co = co.reshape(n, 3)
    nr = np.empty(n * 3); m.vertices.foreach_get("normal", nr); nr = nr.reshape(n, 3)
    W = np.array(e.matrix_world)
    co = co @ W[:3, :3].T + W[:3, 3]; nr = nr @ W[:3, :3].T
    polys = [tuple(p.vertices) for p in m.polygons]
    edges = [tuple(ed.vertices) for ed in m.edges]
    e.to_mesh_clear()
    return co, nr, polys, edges


hc, _, hp, _ = world_mesh(hood)
ht = BVHTree.FromPolygons([tuple(v) for v in hc], hp, all_triangles=False)
bc, bn, _, be = world_mesh(B)
assert len(bc) == len(B.data.vertices)
cov = np.zeros(len(bc), bool)
for i in range(len(bc)):
    p = Vector(bc[i]); n = Vector(bn[i]).normalized()
    h = ht.ray_cast(p + n * 0.001, n, 0.06)
    if h[0] is not None:
        cov[i] = True
# erode 2 rings: only delete skin well inside the covered area
adj = [[] for _ in range(len(bc))]
for a, b in be:
    adj[a].append(b); adj[b].append(a)
for _ in range(2):
    cov = np.array([cov[i] and all(cov[j] for j in adj[i]) for i in range(len(bc))])
vg = B.vertex_groups.get("Delete.hoodie") or B.vertex_groups.new(name="Delete.hoodie")
vg.add([int(i) for i in np.nonzero(cov)[0]], 1.0, 'REPLACE')
md = B.modifiers.new("Delete.hoodie", 'MASK'); md.vertex_group = "Delete.hoodie"; md.invert_vertex_group = True
for m, s in st:
    m.show_viewport = s
# keep the mask before the armature-independent order: move right after the other masks
print("hoodie covers", int(cov.sum()), "body verts")

# ---------------------------------------------------------------- materials
TEX = look_cast.mhlook.TEX


def cloth(m, diffuse, normal, rough=0.85, sheen=0.1, alpha=False):
    nt, bs = _fresh(m)
    d = _tex(nt, img(diffuse), (-400, 200))
    nt.links.new(d.outputs[0], bs.inputs['Base Color'])
    if alpha:
        nt.links.new(d.outputs['Alpha'], bs.inputs['Alpha']); m.blend_method = 'HASHED'
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Sheen Weight'].default_value = sheen
    bs.inputs['Sheen Roughness'].default_value = 0.5
    if normal:
        n = _tex(nt, img(normal, False), (-400, -200))
        nm = _new(nt, 'ShaderNodeNormalMap', (0, -200)); nm.inputs['Strength'].default_value = 0.7
        nt.links.new(n.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bs.inputs['Normal'])


for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == R]:
    n = o.name
    for s in o.material_slots:
        m = s.material
        if m is None:
            continue
        if o.name == "LeadMan.jeans":           # own material copy (shares the tee texture, top removed)
            m = m.copy(); s.material = m
        m.use_nodes = True
        if o == B:
            part = m.name.split(".")[-1]
            smooth_skin(m, "young_lightskinned_male_diffuse3.png", "lips" if part == "lips" else "body")
        elif "high-poly" in n:
            eye_material(m, "brown_eye.png")
        elif "male_casualsuit05" in n:
            cloth(m, "lead_jacket_diffuse.png", "male_casualsuit05_normal.png")
        elif "male_casualsuit04" in n or n.endswith("jeans"):
            cloth(m, "lead_tee_diffuse.png", "male_casualsuit04_normal.png")
        elif "hooded" in n:
            cloth(m, "lead_hoodie_diffuse.png", "normalshoodie.png", rough=0.9, sheen=0.15, alpha=True)
        elif "short02" in n:
            hair_material(m, "short02_diffuse.png", (0.028, 0.022, 0.02), "short02_normal.png")
        elif "shoes" in n:
            simple_material(m, "shoes03_diffuse.png", 0.45, tint=(0.55, 0.42, 0.33))
        elif "eyebrow" in n:
            simple_material(m, "eyebrow002.png", 0.7, tint=(0.09, 0.075, 0.065)); m.blend_method = 'HASHED'
        elif "eyelashes" in n:
            simple_material(m, "eyelashes01.png", 0.6, tint=(0.1, 0.1, 0.1)); m.blend_method = 'HASHED'
        elif "teeth" in n:
            simple_material(m, "teeth.png", 0.25)
        elif "tongue" in n:
            simple_material(m, "tongue01_diffuse.png", 0.35)
        elif "glasses" in n:
            s.material = plastic("glasses_frame", (0.035, 0.035, 0.038), 0.3)
# smooth skin, subdivision on every part (render 2)
for o in bpy.data.objects:
    if o.type != 'MESH' or o.parent != R:
        continue
    for md in o.modifiers:
        if md.type == 'SUBSURF':
            md.levels = 1; md.render_levels = 2
    if o == B and not any(md.type == 'SUBSURF' for md in o.modifiers):
        md = o.modifiers.new("Subdiv", 'SUBSURF'); md.levels = 1; md.render_levels = 2
    for p in o.data.polygons:
        p.use_smooth = True

# ---------------------------------------------------------------- face + limits
R.data.pose_position = 'POSE'
for pb in R.pose.bones:            # mocap.py writes quaternion keys
    pb.rotation_mode = 'QUATERNION'
lead.setup_face(R)
n = lead.add_limits(R)
print("limit constraints", n)
lead.set_outfit(R, "hoodie")
lead.relax_hands(R)
bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print("FINISHED", out)

"""still: a man walks along the sidewalk wearing a traffic cone as a hat (scene 2B street gag, SCENE2B_PLAN shot).
usage: python still_conehat.py -- OUT [FRAME] [SCALE]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shot34 import *
from build import mat
import bmesh
args = sys.argv[sys.argv.index('--') + 1:]
OUT = args[0]; FR = int(args[1]) if len(args) > 1 else 30; SC = int(args[2]) if len(args) > 2 else 2
os.makedirs(OUT, exist_ok=True)
sc = new_scene(1, 60)
st = build_street(); setm = st['ground'] + st['buildings'] + st['apt']; props = dress_street(st)
light_day()
FX = st['front_x']; y0 = 30.0

def make_cone(name='CONE'):
    """real 45 cm traffic cone: hollow tapered shell with a rolled top, square bevelled base flange with a round
    hole, orange PVC with two white reflective bands."""
    bm = bmesh.new()
    zs = [0.03 + i * 0.02 for i in range(21)]                                   # fine rows so the bands are crisp
    outer = [(0.118 - (z - 0.03) * (0.076 / 0.42), z) for z in zs]
    inner = [(0.108 - (z - 0.03) * (0.074 / 0.41), z) for z in reversed(zs[:-1])]
    prof = outer + [(0.036, 0.457), (0.029, 0.452)] + inner
    vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    es = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=math.radians(360), steps=28, use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    shell = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(shell)
    org = mat('cone_orange', (0.95, 0.28, 0.03), rough=0.45, spec=0.4); wht = mat('cone_white', (0.92, 0.92, 0.9), rough=0.3, spec=0.5)
    me.materials.append(org); me.materials.append(wht)
    for p in me.polygons:
        z = p.center.z; p.material_index = 1 if (0.30 < z < 0.36 or 0.20 < z < 0.24) else 0
        p.use_smooth = True
    # flange: 34 cm square, 3 cm thick, bevelled, with a hole for the head
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * 0.34, v.co.y * 0.34, (v.co.z + 0.5) * 0.03))
    me2 = bpy.data.meshes.new(name + '_base'); bm.to_mesh(me2); bm.free()
    base = bpy.data.objects.new(name + '_base', me2); bpy.context.scene.collection.objects.link(base); me2.materials.append(org)
    bv = base.modifiers.new('bev', 'BEVEL'); bv.width = 0.008; bv.segments = 2
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.112, depth=0.2, location=(0, 0, 0)); cut = bpy.context.object
    bo = base.modifiers.new('hole', 'BOOLEAN'); bo.object = cut; bo.operation = 'DIFFERENCE'
    bpy.context.view_layer.objects.active = base
    for m in list(base.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(cut)
    base.parent = shell
    return shell, [shell, base]

# the man: plain green jacket, walking toward the camera along the sidewalk (-Y), normal pace
a, ms, ex, res = person('walker_green', [dict(clip='walk', start=1.0, end=1.0 + 60 / FPS)], 1, (FX - 1.3, y0), 180, CURB_H)
faces.key(ms, 1, 'neutral')
sc.frame_set(FR); bpy.context.view_layer.update()
hb = [b for b in a.pose.bones if mocap.canonical(b.name) == 'Head'][0]
Mh = a.matrix_world @ hb.matrix
up = (Mh.to_3x3() @ Vector((0, 1, 0))).normalized()
# head top along the head axis: highest mesh vertex near the head bone
dg = bpy.context.evaluated_depsgraph_get(); top = None
for o in ms:
    e = o.evaluated_get(dg); m = e.to_mesh()
    for v in m.vertices:
        w = e.matrix_world @ v.co
        if (w - Mh.translation).length < 0.35:
            d = (w - Mh.translation).dot(up)
            if top is None or d > top: top = d
    e.to_mesh_clear()
cone, cparts = make_cone()
# the head sits inside the cone's open bottom: the shell's inner wall (r ~ 0.10 at 4 cm, ~0.09 at 10 cm) rests on
# the crown, so the flange sits at brow level
seat = Mh.translation + up * (top - 0.045)
R = up.to_track_quat('Z', 'Y').to_matrix().to_4x4()
cone.parent = a; cone.parent_type = 'BONE'; cone.parent_bone = hb.name
bpy.context.view_layer.update()
cone.matrix_world = Matrix.Translation(seat) @ R
bpy.context.view_layer.update()
print('HEADTOP', round(top, 3), 'cone base z', round(seat.z, 3))

cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_start = 0.02; cam.data.clip_end = 900
hp = a.matrix_world @ a.pose.bones[[b.name for b in a.pose.bones if mocap.canonical(b.name) == 'Hips'][0]].head
key_cam(cam, FR, (hp.x - 1.4, hp.y + 4.4, 1.2), (hp.x, hp.y, hp.z + 0.3), 30)
smooth_heads()
ps1_apply([o for o in setm + props if o.type == 'MESH'], 128, 0.5)
oo = [o for o in props + cparts if o.type == 'MESH']; ps1.textures(oo, 64); ps1.wobble(oo + ms)
sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.eevee.taa_render_samples = 1; sc.render.use_motion_blur = False
sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.file_format = 'PNG'
sc.render.resolution_x, sc.render.resolution_y = 480 * SC, 270 * SC
sc.frame_set(FR)
p = os.path.join(OUT, 'conehat_lo.png'); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
ps1.post(p, os.path.join(OUT, 'conehat.png'), (1920, 1080))
os._exit(0)

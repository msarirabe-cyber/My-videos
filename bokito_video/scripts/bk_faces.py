"""Bokito video - one clean front-facing neutral face photo per cast member (for Solo's Gemini expression sheets).
usage: python bk_faces.py -- <who> <out.png>   who = yvonne | husband | keeper | reporter | bokito | baby"""
import bpy, sys, os, math
from mathutils import Vector
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'walmart_short/scripts', REPO + 'one_in_a_million_short/scripts', REPO + 'blue_eyes_short/scripts',
                REPO + 'mocap', REPO + 'rare_traits_long/scripts', REPO + 'gorilla_short/scripts', REPO + 'assets/characters/cc_cast']
who, out = sys.argv[sys.argv.index('--') + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
RB = REPO + 'assets/characters/rocketbox_women_more/'

def bounds(objs):
    dg = bpy.context.evaluated_depsgraph_get(); lo = Vector((1e9,) * 3); hi = -lo
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        for v in me.vertices:
            w = o.matrix_world @ v.co; lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
        oe.to_mesh_clear()
    return lo, hi

head = None
if who in ('yvonne', 'reporter'):
    import be_cast
    n = {'yvonne': '07', 'reporter': '11'}[who]
    rig, ms = be_cast.load_rb(RB + f'female_adult_{n}/source/Female_Adult_{n}_facial.fbx', RB + f'female_adult_{n}/source/textures/', height=1.68)
    head = rig.matrix_world @ rig.data.bones['Head'].head_local; top = bounds(ms)[1].z
elif who == 'husband':
    import be_cast
    arm, ms = be_cast.load_jake('Husband', height=1.80)
    hb = next(b for b in arm.data.bones if b.name.endswith('Head'))
    head = arm.matrix_world @ hb.head_local; top = bounds(ms)[1].z
elif who == 'keeper':
    import rt_cast, chars
    rt_cast.TEEN['keeper'] = dict(top=(0.10, 0.13, 0.05), bottom=(0.10, 0.13, 0.05), hair=(0.05, 0.03, 0.018), skin=chars.SKINS[0], h=1.80)
    root, arm, ms = rt_cast.teen('keeper')[:3]
    ms = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render]
    hb = next(b for b in arm.data.bones if b.name.lower().endswith('head'))
    head = arm.matrix_world @ hb.head_local; top = bounds(ms)[1].z
else:
    import g_gorilla
    arm, me = g_gorilla.load(); ms = [me]
    for im in bpy.data.images:
        if im.name.startswith('Image_0'): im.colorspace_settings.name = 'sRGB'
    for sl in me.material_slots:      # real silverback fur is near black: darken the light blue-grey texture
        nt = sl.material.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        src = b.inputs['Base Color'].links[0].from_socket
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
        mx.inputs[7].default_value = (0.42, 0.40, 0.38, 1); nt.links.new(src, mx.inputs[6]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = 0.85
    if who == 'baby':
        arm.scale = [v * 0.35 for v in arm.scale]
    bpy.context.view_layer.update()
    lo, hi = bounds(ms)
    head = None; top = hi.z

# keep only the face: front of the head is -Y for every loader (faces -Y)
lo, hi = bounds(ms)
if head is None:     # gorilla: head = the front-most high point
    dg = bpy.context.evaluated_depsgraph_get(); oe = ms[0].evaluated_get(dg); mm = oe.to_mesh()
    pts = [ms[0].matrix_world @ v.co for v in mm.vertices]; oe.to_mesh_clear()
    zc = max(p.z for p in pts); band = [p for p in pts if p.z > zc - (hi.z - lo.z) * 0.18]
    fy = min(p.y for p in band); front = [p for p in band if p.y < fy + 0.08]
    head = Vector((sum(p.x for p in front) / len(front), fy + 0.12 * (hi.z - lo.z) / 1.6, sum(p.z for p in front) / len(front)))
    print('GORILLA head', head, 'front-most', fy, 'top', hi.z, 'size', hi - lo)
H = top - head.z
# head centre a bit above the neck joint; face height ~ 0.25 m for adults
fc = Vector((head.x, head.y, head.z + 0.09 if who not in ('bokito', 'baby') else head.z))
dist = float(os.environ.get('DIST', 1.25))
if who == 'bokito': dist = 2.2
if who == 'baby': dist = 0.8
cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 85
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam.location = fc + Vector((0, -dist, 0)); cam.rotation_euler = (math.radians(90), 0, 0)
# studio light: big soft key front-left, fill right, rim from behind
def area(name, loc, energy, size, tgt=fc):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.size = size
    o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); o.location = loc
    v = (tgt - o.location); o.rotation_euler = v.to_track_quat('-Z', 'Y').to_euler()
k = 1.0 if who not in ('bokito', 'baby') else 0.9
area('key', fc + Vector((-1.2, -1.6, 0.6)), 220 * k, 1.6)
area('fill', fc + Vector((1.4, -1.4, 0.1)), 90 * k, 1.8)
area('rim', fc + Vector((0.6, 1.6, 0.9)), 160 * k, 1.0)
w = bpy.data.worlds.new('w'); w.use_nodes = True; sc.world = w
w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.57, 0.6, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.35
sc.render.engine = 'CYCLES'; sc.cycles.samples = 64; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.resolution_x = 1024; sc.render.resolution_y = 1024
sc.render.film_transparent = False
if who in ('bokito', 'baby'): sc.view_settings.exposure = -1.3
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print('WROTE', out); sys.stdout.flush(); os._exit(0)

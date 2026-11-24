"""renders the photos used on screens: selfie (smiling, nice light), ugly mugshot, other mugshots"""
import bpy, sys, math
sys.path.insert(0, '/home/user/My-videos/selfie_short/build')
import chars, anim, mocap, props as P, scene_utils as su
from mathutils import Vector
from PIL import Image, ImageDraw

OUT = '/home/user/My-videos/selfie_short/build/screens/'

def setup():
    su.clear()
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = 48; scn.cycles.use_denoising = True
    scn.render.fps = 30
    scn.view_settings.view_transform = 'AgX'; scn.view_settings.look = 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.5, 0.5, 0.5, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 0.3
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); scn.collection.objects.link(cam); scn.camera = cam
    return scn, cam

def pose_char(ch, clip='idle', t=1.0, frame=10):
    seq = mocap.Sequence(); seq.add(clip, start=t, end=t + 1.0)
    res = mocap.apply(ch['arm'], seq, start_frame=1, at=(0, 0), heading=0)
    ch['res'] = res
    bpy.context.scene.frame_set(frame)
    # level the head for a straight-on photo (small head turn layer)
    pb = ch['arm'].pose.bones['mixamorig:Head_1']
    return pb

def head_pos(ch):
    bpy.context.view_layer.update()
    a = ch['arm']; return a.matrix_world @ a.pose.bones['mixamorig:Head_1'].head

def light(kind, loc, energy, size=0.5, color=(1, 1, 1), target=None):
    L = bpy.data.lights.new('L', kind); L.energy = energy; L.color = color
    if kind == 'AREA': L.size = size
    else: L.shadow_soft_size = size
    o = bpy.data.objects.new('L', L); bpy.context.scene.collection.objects.link(o); o.location = loc
    if target is not None:
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o

def height_chart_tex(path):
    W, H = 1024, 2048
    im = Image.new('RGB', (W, H), (205, 212, 220)); d = ImageDraw.Draw(im)
    for i in range(0, 41):                       # a line every 5 cm over 2 m
        y = H - int(i * H / 40)
        th = 7 if i % 10 == 0 else (4 if i % 2 == 0 else 2)
        d.rectangle([0, y - th // 2, W, y + th // 2], fill=(40, 45, 55))
    im.save(path)

def mugshot(role='donald', ugly=True, out='mug_donald.png', hair_col=None, seed=0, top_col=None):
    scn, cam = setup()
    ch = chars.load_char(role)
    if hair_col is not None:
        for m in ch['parts']['hair'].data.materials:
            b = m.node_tree.nodes['Principled BSDF']
            for l in list(m.node_tree.links):
                if l.to_socket == b.inputs['Base Color']: m.node_tree.links.remove(l)
            b.inputs['Base Color'].default_value = (*hair_col, 1)
    if top_col is not None:
        for m in ch['parts']['top'].data.materials:
            nt = m.node_tree; b = nt.nodes['Principled BSDF']
            mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
            mix.inputs[0].default_value = 1.0; mix.inputs[7].default_value = (*top_col, 1)
            src = [l for l in nt.links if l.to_socket == b.inputs['Base Color']][0].from_socket
            nt.links.new(src, mix.inputs[6]); nt.links.new(mix.outputs[2], b.inputs['Base Color'])
    pose_char(ch, 'idle', 1.0 + seed * 0.7)
    if ugly:
        chars.face(ch, mouth_open=0.85, squint=1.0, brows_frown=0.6, messy=1.0)
    hp = head_pos(ch)
    anim.head_look(ch['res'], [(1, (0, -3.0, hp.z + 0.05))]); bpy.context.scene.frame_set(10)
    hp = head_pos(ch)
    height_chart_tex(OUT + 'height_chart.png')
    wall = P.rbox('wall', (3, 0.02, 2.4), 0, material=P.mat('chart', (1, 1, 1), 0.7, img=OUT + 'height_chart.png'), loc=(0, 0.45, 1.2))
    # flat UV for the wall front: simple generated coords
    me = wall.data; me.uv_layers.new()
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            me.uv_layers[0].data[li].uv = (v.x / 3 + 0.5, (v.z + 1.2) / 2.0)
    floor = P.rbox('floor', (4, 4, 0.02), 0, material=P.mat('fl', (0.3, 0.3, 0.3), 0.8), loc=(0, 0, -0.01))
    # harsh on-camera flash: frontal, a bit high
    light('AREA', (0, -2.2, hp.z + 0.25), 260, 0.25, target=hp)
    light('AREA', (0.0, -1.0, hp.z + 1.2), 40, 1.5, target=(0, 0.4, 1.2))
    cam.data.lens = 120
    cam.location = (hp.x, -2.4, hp.z - 0.02); cam.rotation_euler = (math.radians(90), 0, 0)
    scn.render.resolution_x, scn.render.resolution_y = 600, 750
    scn.render.filepath = OUT + out; bpy.ops.render.render(write_still=True)

def selfie(out='selfie.png'):
    scn, cam = setup()
    ch = chars.load_char('donald')
    pose_char(ch, 'idle', 2.0)
    chars.face(ch, smile=1.0, brows_up=0.25)
    hp = head_pos(ch)
    anim.head_look(ch['res'], [(1, tuple(hp + Vector((0.12, -0.62, 0.18))))]); bpy.context.scene.frame_set(10)
    hp = head_pos(ch)
    # a warm room backdrop, softly out of focus
    back = P.rbox('back', (4, 0.05, 3), 0, material=P.mat('warmwall', (0.75, 0.6, 0.45), 0.8), loc=(0, 1.8, 1.5))
    shelf = P.rbox('shelf', (1.2, 0.3, 0.04), 0.01, material=P.mat('wood', (0.4, 0.22, 0.1), 0.5), loc=(-0.6, 1.6, 1.9))
    lampl = light('POINT', (0.8, 1.2, 2.2), 60, 0.2, color=(1.0, 0.75, 0.45))
    # beauty light: big soft key from the window side + fill + rim
    light('AREA', (-0.9, -1.0, hp.z + 0.5), 180, 1.4, color=(1.0, 0.95, 0.9), target=hp)
    light('AREA', (1.0, -0.9, hp.z), 40, 1.5, target=hp)
    light('AREA', (0.5, 0.8, hp.z + 0.6), 90, 0.6, color=(1.0, 0.85, 0.7), target=hp)
    cam.data.lens = 28
    tgt = hp + Vector((0, 0, 0.02))
    cam.location = hp + Vector((0.12, -0.62, 0.18))
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.rotation_euler.y += math.radians(-6)
    cam.data.dof.use_dof = True; cam.data.dof.focus_distance = (tgt - cam.location).length; cam.data.dof.aperture_fstop = 2.0
    scn.render.resolution_x, scn.render.resolution_y = 600, 750
    scn.render.filepath = OUT + out; bpy.ops.render.render(write_still=True)

if __name__ == '__main__':
    what = sys.argv[sys.argv.index('--') + 1]
    if what == 'selfie': selfie()
    elif what == 'mug': mugshot()
    elif what == 'others':
        tops = [(1.6, 1.1, 0.3), (0.6, 1.4, 0.5), (2.2, 0.5, 0.4), (1.3, 1.3, 1.3), (1.0, 0.6, 1.6)]
        for i, (role, col) in enumerate([('cop', (0.05, 0.03, 0.02)), ('cop', (0.5, 0.35, 0.15)), ('cop', (0.02, 0.02, 0.02)),
                                          ('cop', (0.25, 0.12, 0.05)), ('cop', (0.6, 0.5, 0.3))]):
            mugshot(role, ugly=False, out=f'mug_other{i}.png', hair_col=col, seed=i + 1, top_col=tops[i])

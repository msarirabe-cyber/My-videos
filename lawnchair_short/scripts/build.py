"""Builds the video scene. usage: python build.py sheet [step]   |   python build.py render <first> <last> <w> <h> <samples> <outdir>
Timing below is APPROXIMATE (from PROMPT.md) until lawnchair_voice.mp3 is in the repo and word-timed with Whisper."""
import sys, json; sys.path.insert(0, '.')
from lib import *; import chars, sets, props, mocap, anim
from bpy_extras.object_utils import world_to_camera_view
FPS = 30; Z = 4800.0
def F(t): return int(round(t * FPS)) + 1

def land():
    """far land seen from high up: generic city-block pattern (texture only), ocean to -Y"""
    m = new_mat('land', (.3, .32, .26), rough=1); nt = m.node_tree; tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.012, .012, .012); nt.links.new(tc.outputs['Object'], mp.inputs[0])
    br = nt.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 1; br.inputs['Mortar Size'].default_value = .045; br.offset = .5
    br.inputs['Color1'].default_value = (.13, .21, .08, 1); br.inputs['Color2'].default_value = (.24, .25, .19, 1); br.inputs['Mortar'].default_value = (.17, .17, .17, 1)
    br.inputs['Brick Width'].default_value = .9; br.inputs['Row Height'].default_value = .45
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = .0006; nz.inputs['Detail'].default_value = 6; nt.links.new(tc.outputs['Object'], nz.inputs[0])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = .7
    nt.links.new(mp.outputs[0], br.inputs[0]); nt.links.new(br.outputs[0], mx.inputs[6]); nt.links.new(nz.outputs['Color'], mx.inputs[7]); nt.links.new(mx.outputs[2], bsdf(m).inputs['Base Color'])
    sets.plane('land', (160000, 80000), (0, 40000 - 395, -.6), m)
    sea = new_mat('ocean_far', (.02, .13, .25), rough=.12, spec=1); sets.plane('ocean_far', (160000, 80000), (0, -40000 - 395, -.06), sea)

def build():
    clear(); S = bpy.context.scene; S.frame_start = 1; S.frame_end = 180
    sets.hdri(strength=1.1, rot=1.0)
    before = set(bpy.data.objects); N = sets.neighborhood(); land()
    # the same blocks repeated as instances so the suburb fills the view from the air
    hood = bpy.data.collections.new('hood'); skip = ('ground', 'ocean', 'beach', 'pole', 'wire', 'land')
    for o in [o for o in bpy.data.objects if o not in before and not o.name.startswith(skip)]:
        S.collection.objects.unlink(o); hood.objects.link(o)
    S.collection.children.link(hood)
    for dx in (-920, -460, 0, 460, 920):
        for dy in (0, 372, 744, 1116):
            if dx == 0 and dy == 0: continue
            inst = bpy.data.objects.new('hood_inst', None); inst.instance_type = 'COLLECTION'; inst.instance_collection = hood; inst.location = (dx, dy, 0); S.collection.objects.link(inst)
    for o in bpy.data.objects:
        if o.name.startswith('ocean') and o.name != 'ocean_far': o.hide_render = True
        if o.name == 'ground': o.scale = (1.6, 1.1, 1); o.location = (0, 520, -.03)
    cd = sets.cloud_layer(z=2300); cd.visible_shadow = False
    # coast road + truck (shot 3)
    road = sets.asphalt(); sets.plane('coast_road', (4000, 9), (0, -330, .01), road)
    tr = sets.truck(); tr.rotation_euler = (0, 0, math.pi / 2); tr.location = (-60, -332, .01)
    tr.keyframe_insert('location', frame=150); tr.location = (-60 + 22 * 2.0, -332, .01); tr.keyframe_insert('location', frame=210)
    for fc in tr.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    # Larry in the sky
    at = (0, 0, Z); r, arm, ms = chars.make_larry(at); ch = sets.lawn_chair()
    seq = mocap.Sequence(fps=30); seq.add('scared', start=3.0, end=9.0)
    res = anim.seated_mix(arm, seq, 120, start_frame=1, at=at); s = anim.fit_chair(arm, ch, 1, at)
    cl, bl, rp = props.balloon_cluster(45, anchors=[(-.36 * s, -.06 * s, .70 * s), (.36 * s, -.06 * s, .70 * s), (-.25 * s, .3 * s, .9 * s), (.25 * s, .3 * s, .9 * s)])
    cl.location = (ch.location.x, ch.location.y, Z)
    c, l = props.cooler(); c.scale = (.8, .8, .8); c.rotation_euler = (0, 0, math.pi / 2); c.location = (ch.location.x + .345, ch.location.y - .19, Z + .72 * s - .41)
    # gentle sway of the whole rig (chair + balloons + Larry hang together)
    rig = bpy.data.objects.new('rig', None); S.collection.objects.link(rig); rig.location = (0, 0, Z + 2.0)
    top = arm
    while top.parent: top = top.parent
    bpy.context.view_layer.update()
    for o in (top, ch, cl, c):
        mw = o.matrix_world.copy(); o.parent = rig; o.matrix_world = mw
    for f in range(1, 125, 6):
        t = (f - 1) / FPS; rig.rotation_euler = (math.radians(2.2) * math.sin(t * 1.9), math.radians(1.8) * math.sin(t * 1.5 + 1), math.radians(4) * math.sin(t * .7))
        rig.keyframe_insert('rotation_euler', frame=f)
    # camera: one flying camera
    cam = camera((0, -1, Z), (0, 0, Z), 30); tgt = bpy.data.objects.new('cam_target', None); S.collection.objects.link(tgt); cam.rotation_euler = (0, 0, 0)
    def face(f):
        S.frame_set(f); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); pts = []
        for o in chars.by_mat(ms, 'Eye'):
            e = o.evaluated_get(dg); me = e.to_mesh(); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); mw = np.array(e.matrix_world)
            pts.append((co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]).mean(0)); e.to_mesh_clear()
        eyes = Vector((pts[0] + pts[1]) / 2); side = Vector(pts[0] - pts[1]).normalized()
        hb = arm.pose.bones[[pb.name for pb in arm.pose.bones if mocap.canonical(pb.name) == 'Head'][0]]
        up = ((arm.matrix_world @ hb.tail) - (arm.matrix_world @ hb.head)).normalized(); fwd = side.cross(up).normalized()
        if fwd.dot(eyes - arm.matrix_world @ hb.head) < 0: fwd = -fwd
        return eyes, fwd
    e1, f1 = face(1); e2, f2 = face(24); fm = (f1 + f2).normalized(); S.frame_set(1)
    keys = [
        (1,   tuple(e1 + f1 * .55 + Vector((0, 0, .02))), tuple(e1 - Vector((0, 0, .03)))),      # 1 FOCUS Larry's terrified face ("This IDIOT")
        (24,  tuple(e2 + fm * 1.10 + Vector((0, 0, .08))), tuple(e2 - Vector((0, 0, .06)))),
        (46,  (1.6, -7.5, Z + 2.6), (0, 0, Z + 3.6)),             #   FOCUS the balloons ("got himself STUCK")
        (66,  (3.2, -13.5, Z + 5.2), (0, 0, Z + 4.4)),
        (88,  (9, -30, Z + 16), (0, 0, Z - 1.0)),                 #   FOCUS the open sky, clouds far below ("in the SKY")
        (98,  (12, -30, Z + 4), (0, 60, Z - 900)),                # 2 dive begins: look down past him
        (120, (60, 420, 1400), (0, 60, 0)),                       #   through the cloud layer
        (142, (45, 330, 300), (0, -60, 0)),                       #   FOCUS aerial of the suburbs by the ocean ("in 1982")
        (166, (30, 250, 215), (0, -120, 0)),
        (180, (-45, -290, 14), (-18, -332, 2.2)),                 # 3 travel to the truck on the coast road
        (210, (-10, -318, 3.0), (26, -332, 2.2)),
    ]
    anim.key_cam(cam, tgt, keys, lens_keys=[(1, 30), (30, 30), (60, 24), (148, 28), (180, 35)])
    S.frame_start = 1; S.frame_end = 180; S.render.fps = FPS      # importers (FBX/glTF) overwrite the frame range - set it last
    S['head_bone'] = [pb.name for pb in arm.pose.bones if mocap.canonical(pb.name) == 'Head'][0]; S['larry'] = arm.name
    return S

def head_screen(S, f):
    arm = bpy.data.objects[S['larry']]; pb = arm.pose.bones[S['head_bone']]; p = arm.matrix_world @ pb.tail
    v = world_to_camera_view(S, S.camera, p); return [round(v.x, 4), round(1 - v.y, 4), round(v.z, 3)]


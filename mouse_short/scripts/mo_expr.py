"""Expression sheet (UPDATES 2026-11-29 rule 3): face close-ups of Jake and MJ in every expression used in mouse_short.
usage: python mo_expr.py -- OUTDIR"""
import bpy, sys, os, math
sys.path[:0] = ['/home/user/My-videos/assets/characters/cc_cast', '/home/user/My-videos/mouse_short/scripts']
import load_cc
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
EXPR0 = {
    'neutral': {},
    'asleep_mouth_open': {'Eye_Blink': 0.6, 'Eye_Blink_L': 0.6, 'Eye_Blink_R': 0.6, 'Mouth_Open': 0.5, 'Mouth_Lips_Part': 0.3},
    'worried': {'Brow_Raise_Inner_L': 0.35, 'Brow_Raise_Inner_R': 0.35, 'Mouth_Frown_L': 0.15, 'Mouth_Frown_R': 0.15},
    'tube_mouth_open': {'Mouth_Open': 0.7, 'Mouth_Lips_Part': 0.4, 'Brow_Raise_Inner_L': 0.3, 'Brow_Raise_Inner_R': 0.3},
    'smile': {'Mouth_Smile_L': 0.8, 'Mouth_Smile_R': 0.8, 'Mouth_Smile': 0.3, 'Cheek_Raise_L': 0.5, 'Cheek_Raise_R': 0.5, 'Eye_Squint_L': 0.2, 'Eye_Squint_R': 0.2},
    'shock': {'Brow_Raise_L': 0.5, 'Brow_Raise_R': 0.5, 'Eye_Wide_L': 0.4, 'Eye_Wide_R': 0.4, 'Mouth_Open': 0.3},
    'doc_small_smile': {'Mouth_Smile_L': 0.5, 'Mouth_Smile_R': 0.5, 'Cheek_Raise_L': 0.3, 'Cheek_Raise_R': 0.3},
    'sad': {'Brow_Raise_Inner_L': 0.5, 'Brow_Raise_Inner_R': 0.5, 'Mouth_Frown_L': 0.5, 'Mouth_Frown_R': 0.5},
    'angry': {'Brow_Drop_L': 0.6, 'Brow_Drop_R': 0.6, 'Mouth_Frown_L': 0.4, 'Mouth_Frown_R': 0.4, 'Nose_Scrunch': 0.3},
    'blink': {'Eye_Blink': 0.6, 'Eye_Blink_L': 0.6, 'Eye_Blink_R': 0.6},
    'focused': {'Brow_Drop_L': 0.25, 'Brow_Drop_R': 0.25, 'Eye_Squint_L': 0.2, 'Eye_Squint_R': 0.2, 'Mouth_Lips_Tight': 0.2},
}
EXPR = EXPR0
if os.environ.get('TEST'):
    EXPR = {'b1': {'Eye_Blink': 1.0}, 'b2': {'Eye_Blink_L': 1.0, 'Eye_Blink_R': 1.0}, 'b3': {'Eye_Blink': 0.6, 'Eye_Blink_L': 0.6, 'Eye_Blink_R': 0.6},
            's1': {'Mouth_Smile': 0.7, 'Cheek_Raise_L': 0.4, 'Cheek_Raise_R': 0.4}, 's2': {'Mouth_Smile_L': 0.8, 'Mouth_Smile_R': 0.8, 'Mouth_Smile': 0.3, 'Cheek_Raise_L': 0.5, 'Cheek_Raise_R': 0.5, 'Eye_Squint_L': 0.2, 'Eye_Squint_R': 0.2},
            'o1': {'Mouth_Open': 0.75, 'Mouth_Lips_Part': 0.4, 'Eye_Blink': 1.0}}
for who, path, h in (('jake', 'jake/source/Jake.fbx', 1.78), ('mj', 'mj/source/MJ.fbx', 1.68)):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.render.resolution_x = sc.render.resolution_y = 540
    sc.eevee.taa_render_samples = 24; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.05, 0.06, 0.09, 1)
    root, arm, ms = load_cc.load(f'/home/user/My-videos/assets/characters/cc_cast/{path}', h, (0, 0, 0))
    hd = arm.matrix_world @ arm.pose.bones['CC_Base_Head'].head
    fc = hd + Vector((0, 0, 0.07))
    def lt(name, kind, e, loc, col=(1, 1, 1), size=0.6):
        L = bpy.data.lights.new(name, kind); L.energy = e; L.color = col
        if kind == 'AREA': L.size = size
        o = bpy.data.objects.new(name, L); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (fc - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    lt('key', 'AREA', 60, fc + Vector((-0.5, -0.8, 0.3)))
    lt('fill', 'AREA', 20, fc + Vector((0.7, -0.6, 0.0)), (0.8, 0.88, 1.0))
    lt('rim', 'AREA', 80, fc + Vector((0.3, 0.8, 0.4)), (0.8, 0.9, 1.0))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = fc + Vector((0.12, -0.75, 0.02)); cam.data.lens = 85
    cam.rotation_euler = (fc - cam.location).to_track_quat('-Z', 'Y').to_euler()
    keys = sorted({k.name for o in ms if o.data.shape_keys for k in o.data.shape_keys.key_blocks[1:]})
    for name, vals in EXPR.items():
        load_cc.face(ms, {k: vals.get(k, 0.0) for k in keys})
        bpy.context.view_layer.update()
        sc.render.filepath = f'{OUT}/{who}_{name}.png'; bpy.ops.render.render(write_still=True)
os._exit(0)

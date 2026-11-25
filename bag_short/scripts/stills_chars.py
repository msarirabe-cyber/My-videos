"""Checkpoint 1: character stills in the illustrated look."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import chars, look, toon
from chars import su

OUT = '/home/user/My-videos/bag_short/stills'
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
look.setup((1280, 720), 12)
look.world_night()

X = [-2.4, -1.2, 0.0, 1.2, 2.4]
jamie = chars.cool_man('jamie', 1.78, (X[2], 0, 0))
friend = chars.cool_man('friend', 1.82, (X[1], 0, 0))
det = chars.cool_man('detective', 1.84, (X[3], 0, 0))
cop = chars.cool_man('officer', 1.80, (X[4], 0, 0))
cash = chars.import_cashier('cashier', 1.66, (X[0], 0, 0))

# --- clothes / looks
for ch, top, bot, hair in (
        (jamie, (0.62, 0.63, 0.66), (0.55, 0.56, 0.60), None),        # grey tracksuit
        (friend, (0.13, 0.13, 0.16), (0.20, 0.22, 0.30), (0.25, 0.16, 0.10)),  # dark hoodie
        (det, (0.62, 0.48, 0.30), (0.25, 0.25, 0.28), (0.35, 0.33, 0.32)),  # tan coat
        (cop, (0.08, 0.10, 0.20), (0.08, 0.10, 0.20), None)):          # navy uniform
    for key, col in (('Outfit_Top', top), ('Outfit_Bottom', bot), ('Hair', hair)):
        if col is None:
            continue
        o, m = chars.mat_of(ch['meshes'], key)
        if m:
            chars.tint_material(m, col, sat=0.0, value=1.25 if key != 'Outfit_Bottom' else 3.0)
for ch in (jamie, friend, cop):
    chars.hide_part(ch, 'Glasses')

# --- pose: real idle mocap, everybody facing camera (-Y)
for ch, x in zip((cash, friend, jamie, det, cop), X):
    chars.pose_idle(ch, 'idle_standing', 0.2, 3.0, at=(x, 0), heading=0)
bpy.context.scene.frame_set(30)

for ch in (jamie, friend, det, cop):
    chars.clean_face(ch)
chars.clear_bag(jamie)
chars.scarf(friend)

# floor
bpy.ops.mesh.primitive_plane_add(size=30); fl = bpy.context.object
fl.data.materials.append(su.mat('floor', (0.18, 0.2, 0.26)))

# toon everything
toon.toonify_objects([o for o in bpy.data.objects if o.type == 'MESH' and 'bag' not in o.name])
toon.lineart('ink', thickness=3)

# light: blue moon + warm key + rim
look.light('SUN', (0, 0, 10), (0.5, 1, 0), 0.35, (0.55, 0.65, 1.0), name='moon')
look.light('AREA', (2.5, -4, 3.0), (0, 0, 1.2), 300, (1.0, 0.72, 0.45), size=0.6, name='warm')
look.light('AREA', (-1.5, 3.5, 2.6), (0, 0, 1.4), 500, (0.6, 0.75, 1.0), size=0.5, name='rim')
cam = look.camera()
look.compositor_grain()

s = bpy.context.scene
look.aim(cam, (0, -7.2, 1.15), (0, 0, 0.95), lens=30)
s.render.filepath = OUT + '/01_lineup.png'; bpy.ops.render.render(write_still=True)

s.render.resolution_x, s.render.resolution_y = 720, 1280
hz = (jamie['arm'].matrix_world @ chars.bone(jamie, 'Head_').head).z
look.aim(cam, (X[2] + 0.12, -0.75, hz + 0.08), (X[2], 0, hz + 0.06), lens=55)
s.render.filepath = OUT + '/02_jamie_face_bag.png'; bpy.ops.render.render(write_still=True)

hz = (friend['arm'].matrix_world @ chars.bone(friend, 'Head_').head).z
look.aim(cam, (X[1] - 0.1, -0.8, hz + 0.05), (X[1], 0, hz + 0.03), lens=55)
s.render.filepath = OUT + '/03_friend_scarf.png'; bpy.ops.render.render(write_still=True)

look.aim(cam, (X[0] + 0.3, -1.6, 1.35), (X[0], 0, 1.2), lens=45)
s.render.filepath = OUT + '/04_cashier.png'; bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath='/root/work_chars.blend')

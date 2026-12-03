"""stills: sets + looks for scenes 12-15 (raw Cycles + PS1 pass).
usage: python still_sets.py -- OUTDIR view   (view: living, power, water, tower, nyc, street_night, earth)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
import sets1215 as S
from build import camera, mat
import ps1
OUT = sys.argv[sys.argv.index('--') + 1]; view = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def window_glow(objs, color=(1.0, 0.75, 0.4), strength=4.0, pick=lambda m: 'glass' in m.name.lower() or 'window' in m.name.lower()):
    for o in objs:
        for s in o.material_slots:
            m = s.material
            if m and m.use_nodes and pick(m):
                b = m.node_tree.nodes.get('Principled BSDF')
                if b: b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = strength

def ground(size=600, col=(0.25, 0.27, 0.22)):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, -0.01)); bpy.context.object.data.materials.append(mat('gnd', col, rough=0.9))

if view == 'living':
    h, ms = S.load_living_room(); S.look_golden()
    camera((3.6, -4.6, 1.6), (-0.5, -1.6, 0.8), 18)
elif view == 'power':
    ground(); h, ms = S.load_power_plant((0, 0, 0)); bg, sun = S.look_dusk(0.5)
    window_glow(ms, strength=6)
    # control-room plan: operator + console are placed INSIDE the hall behind a lit window; camera looks in from outside
    camera((-60, -70, 16), (12, 8, 12), 35)
elif view == 'water':
    ground(); h, ms = S.load_water_plant(); S.look_golden()
    camera((40, 30, 16), (0, -30, 2), 28)
elif view == 'tower':
    ground(800, (0.3, 0.32, 0.3)); h, ms = S.load_tower((0, 0, 0), 0, 42); bg, sun = S.look_dusk(0.6)
    window_glow(ms, (0.6, 0.85, 1.0), 2.5, pick=lambda m: True if 'glass' in m.name.lower() else False)
    yk, yms = S.load_yak((-40, 60, 70), 120, 36)
    camera((48, -55, 20), (0, 20, 38), 30)
elif view == 'nyc':
    h, ms = S.load_nyc((0, 0, 0), 0, 300); bg, sun = S.look_dusk(0.35); S.water_plane(z=132)
    sc.view_settings.exposure = -1.6
    S.city_windows(ms, strength=2.5, density=0.12)
    c = camera((5200, -900, 190), (0, 0, 330), 45); c.data.clip_end = 30000
elif view == 'street_night':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../scripts1011'); import sets1011
    objs, blds = sets1011.build_street11(); bg, moon, rim = S.look_night()
    camera((1.5, -18, 1.7), (0, 10, 3), 24)
elif view == 'earth':
    w = bpy.data.worlds.new('space'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0
    e = S.make_earth('EARTH', 6.0); e.rotation_euler = (math.radians(20), 0, math.radians(-100))
    S.starfield()
    # dark Earth: only a faint blue rim of sun from behind + dim moonlight -> lights of the world are OUT
    S.sun_light((-78, 0, 35), 3.0, (0.7, 0.82, 1.0), 'BACKSUN'); S.sun_light((60, 0, 200), 0.05, (0.5, 0.6, 1.0), 'FILL'); bpy.data.objects['FILL'].data.energy = 0.2
    camera((0, -24, 4), (0, 0, 0), 50)

sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.view_settings.view_transform = 'Standard'

sc.cycles.use_denoising = True; sc.render.film_transparent = False
sc.render.resolution_x, sc.render.resolution_y = 960, 540
sc.render.filepath = f'{OUT}/set_{view}_raw.png'; bpy.ops.render.render(write_still=True)
ms_all = [o for o in sc.objects if o.type == 'MESH']
ps1.textures(ms_all, 64); ps1.wobble(ms_all, 0.02 if view in ('tower', 'nyc', 'power', 'water') else 0.006)
sc.render.resolution_x, sc.render.resolution_y = 480, 270; sc.cycles.use_denoising = False; sc.cycles.samples = 16
sc.render.filepath = f'{OUT}/set_{view}_lo.png'; bpy.ops.render.render(write_still=True)
ps1.post(f'{OUT}/set_{view}_lo.png', f'{OUT}/set_{view}_ps1.png', (960, 540))
os._exit(0)

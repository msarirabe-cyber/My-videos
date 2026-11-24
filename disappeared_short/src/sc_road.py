"""Scene 4: rain at night, he walks home alone under a single streetlight (24.0-28.3 s)"""
import bpy, math, sys, os
from common import *
import sets, props, char, mocap, dutil

def build(engine='CYCLES', res=(540, 960), samples=24, nframes=140):
    clear(); render_setup(res, engine, samples)
    world((0.012, 0.018, 0.045), 1.0)
    asph = sets.wet_asphalt()
    props.bevel_box('Road', (120, 13.78, 0.2), (0, -0.055, -0.25), asph, 0.01)
    props.bevel_box('Sidewalk', (120, 2.85, 0.16), (0, 8.475, -0.08), sets.wet_asphalt('wet_concrete', (0.07, 0.07, 0.075), 0.45), 0.02)
    props.bevel_box('Backlot', (120, 30, 0.2), (0, 24.92, -0.1), sets.wet_asphalt('wet_concrete2', (0.06, 0.06, 0.065), 0.4), 0.02)
    props.bevel_box('Curb', (120, 0.2, 0.2), (0, 6.95, -0.1), mat('curb', (0.1, 0.1, 0.1), 0.5), 0.02)
    # lane markings (paint) - plain dashes
    pm = mat('paint', (0.55, 0.52, 0.4), 0.45)
    for i in range(-12, 13):
        props.bevel_box(f'Dash{i}', (2.0, 0.12, 0.004), (i * 5.0, 1.0, -0.148), pm, 0.001)
    sets.apartment_row([-36, 0, 36], 26.0, 0.0)
    sets.apartment_row([-54, -18, 18, 54], -22.0, math.pi)
    props.bevel_box('NearLot', (160, 14, 0.2), (0, -14.0, -0.26), sets.wet_asphalt('wet_lot', (0.05, 0.05, 0.055), 0.4), 0.02)
    sets.street_lamp((1.5, 9.6, 0.0), math.radians(0))
    light('SUN', (0, 0, 10), 0.35, (0.45, 0.58, 1.0), 0.02, rot=(math.radians(65), 0, math.radians(160)), name='Moonlight')
    light('AREA', (0, -6, 6), 150, (0.4, 0.55, 1.0), 6, rot=(math.radians(-60), 0, 0), name='CoolFill')
    sets.rain((0, 6), (24, 18), 10, 16000, (1, nframes + 30))
    hr, ha, parts = char.import_hero('tee', 'Hero'); char.add_sad_face(parts).value = 1.0
    seq = mocap.Sequence(); seq.add('walk_depressed', start=1.0, end=1.0 + nframes / 30 + 1)
    hres = mocap.apply(ha, seq, start_frame=1, at=(-1.6, 8.4), heading=90)
    dutil.head_layer(ha, hres, pitch=[(1, 6)])
    cam = camera(lens=30)
    return dict(cam=cam, hero=ha, hero_res=hres)

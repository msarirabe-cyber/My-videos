"""turkey_short adapter: the fire session's fx_fire.py placed at the FINAL set positions.

    import turkey_fire; turkey_fire.add('A'|'B', chars, SET)       # in scene.py
    python turkey_fire.py bake garageA|garageB|fireball            # bake one cache (Mantaflow -> VDB)

Caches live in turkey_short/fx/fire/cache_final/<name>/ (pushed by the bake sessions, split per file < 95 MB).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import fx_fire as FX

CACHE = os.path.join(HERE, 'cache_final')
DOOR = dict(center=(0.0, 0.0, 0.0), width=3.0, height=2.11, depth=3.85)
POT = (0.65, 2.3)               # overwritten from the scene when available
F_FIREBALL = 304                # 10.10 s


def garage(name, f0, f1, intensity=1.0):
    return FX.garage_fire(DOOR['center'], DOOR['width'], DOOR['height'], DOOR['depth'], f0, f1,
                          outward=(0, -1, 0), cache_dir=os.path.join(CACHE, name), intensity=intensity, name=name,
                          res=int(os.environ.get('FIRE_RES', 96)), noise=int(os.environ.get('FIRE_NOISE', 0)))


def fireball(pos):
    return FX.fireball(pos, F_FIREBALL, cache_dir=os.path.join(CACHE, 'fireball'), name='fireball',
                      res=int(os.environ.get('FIRE_RES', 96)), noise=int(os.environ.get('FIRE_NOISE', 0)))


def build(part, pot_xy=None, burner_top=0.305):
    out = []
    if part == 'A':
        out.append(garage('garageA', 1, 80))
    else:
        px, py = pot_xy or POT
        which = os.environ.get('FIRE_WHICH', 'fireball,garageB').split(',')
        if 'fireball' in which:
            out.append(fireball((px, py, burner_top)))
        if 'garageB' in which:
            out.append(garage('garageB', 340, 609))
    return out


def add(part, chars, SET=None):
    pot_xy = None
    pr = chars.get('idiot', {}).get('props') if isinstance(chars.get('idiot'), dict) else None
    if pr:
        p = pr['pot'].matrix_world.translation; pot_xy = (p.x, p.y)
    fxs = build(part, pot_xy)
    for fx in fxs:
        if fx.get('domain') is None:
            continue
        dom = fx['domain']
        last = FX._vdb_path(dom, dom['fx_scene_f1'] + dom['fx_shift'])
        if os.path.exists(last) or os.environ.get('TURKEY_BAKE'):
            FX.bake(fx)                 # hooks the committed VDBs (bakes only if missing and TURKEY_BAKE=1)
        else:
            print('FIRE CACHE MISSING for', dom.name, '- fire not rendered')
            for o in fx.get('objects', []):
                o.hide_render = True
    return fxs


if __name__ == '__main__' and 'bake' in sys.argv:
    name = sys.argv[-1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sys.path.insert(0, os.path.join(HERE, '..', '..', 'scripts'))
    import set as SET
    SET.build()                         # house walls as colliders where fx_fire uses them
    if name == 'garageA':
        fx = garage('garageA', 1, 80)
    elif name == 'garageB':
        fx = garage('garageB', 340, 609)
    else:
        pot = tuple(float(v) for v in os.environ.get('POT_XY', '0.65,2.3').split(','))
        fx = fireball((pot[0], pot[1], 0.305))
    print('BAKE', name, FX.bake(fx, force=True), 's')

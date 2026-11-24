"""Render frames / stills for the Be-mean short."""
import sys, os, importlib, math
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'scenes'))
from gfx import *

TITLE = 'Be mean for no reason'
SCENES = [('s01', 0.0), ('s02', 4.1), ('s03', 8.1), ('s04', 11.4), ('s05', 15.0), ('s06', 18.0), ('s07', 22.0),
          ('s08', 26.0), ('s09', 28.4), ('s10', 31.5), ('s11', 34.4), ('s12', 38.4), ('s13', 42.6)]
END = 47.3
_mods = {}


def mod(name):
    if name not in _mods:
        _mods[name] = importlib.import_module(name)
    return _mods[name]


def scene_at(T):
    for i, (n, s) in enumerate(SCENES):
        e = SCENES[i + 1][1] if i + 1 < len(SCENES) else END
        if s <= T < e or (i == len(SCENES) - 1 and T >= s):
            return n, T - s
    return SCENES[-1][0], T - SCENES[-1][1]


def render(T, scene=None, local=None, title=True):
    if scene is None:
        scene, local = scene_at(T)
    f = Frame()
    c = f.c
    c.clear(col((0, 0, 0)))
    m = mod(scene)
    m.draw(c, local)
    if title:
        globals()['title'](c, TITLE, cy=430, size=96)
    if scene == 's01':
        import subscribe
        subscribe.draw(c, local)
    return finish(f.array())


if __name__ == '__main__':
    from PIL import Image
    sc = sys.argv[1]
    out = sys.argv[2]
    for t in sys.argv[3:]:
        a = render(0, sc, float(t))
        Image.fromarray(a).save(f'{out}/{sc}_{t}.png')

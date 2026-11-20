import sys; sys.path.insert(0, __import__('os').path.dirname(__file__))
from sets import *
reset(); setup_render(540, 960, 24)
root, ms = build_bar_ext()
lo, hi = bounds([o for o in ms if not o.hide_render]); print("BAR bounds", lo.round(2), hi.round(2))
rz = roof_z_at(CH["x"], CH["y"], ms); print("roof z", rz)
for x in (-5, 0, 5):
    for y in (1, 6, 11): print("roofz", x, y, roof_z_at(x, y, ms))
build_street(); world_night()
for x in (-9, 9): street_lamp(x, -2.4, face=1)
top = rz + CH["above"]
ch, crown, P = build_chimney(top)
build_cap(P, opened=False)
cam = camera(lens=24)
aim(cam, (9, -14, 4.5), (1, 3, 6)); render(os.path.join(ROOT, "build/look/set_a.png"))
aim(cam, (CH["x"] - 3.5, CH["y"] - 4.5, top + 2.0), (CH["x"], CH["y"], top - 0.5)); cam.data.lens = 30; render(os.path.join(ROOT, "build/look/set_b.png"))

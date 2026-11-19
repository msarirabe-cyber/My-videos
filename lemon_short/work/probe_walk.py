import bpy, sys
sys.path.insert(0, "/home/user/My-videos/lemon_short/work")
from lib import *
reset(); ch = import_char(ASSET+"cool_man/scene.gltf", "w", 1.84)
for an in ("walking", "salute"):
    a = [v for k, v in ch["acts"].items() if k.startswith(an)][0]
    s = Sampler(ch, a); print(an, s.range)
    hb = ch["bmap"]["Hips"]
    for f in range(int(s.range[0]), int(s.range[1]) + 1, 6):
        apply_pose(ch, s(f)); print(f, [round(x, 3) for x in bone_world(ch, "Hips")], [round(x, 3) for x in bone_world(ch, "LeftFoot")], [round(x,3) for x in bone_world(ch, "RightFoot")])

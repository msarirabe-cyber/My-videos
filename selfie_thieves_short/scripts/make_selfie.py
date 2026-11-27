"""render the selfie photo from shot 3 (flash frame) and build the screen images"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, lib, shots
S = shots.selfie_scene(3)
scn = bpy.context.scene
cam = shots.selfie_camera(S)
scn.camera = cam
S['ipad'].hide_render = True
for ch in S['ipad'].children:
    ch.hide_render = True
lib.render_setup((1600, 1200), 96)
scn.frame_set(shots.FLASH_F)
scn.render.filepath = shots.SELFIE
bpy.ops.render.render(write_still=True)
from PIL import Image
ph = Image.open(shots.SELFIE).convert('RGB')
# iPad screen area 0.225 (long) x 0.155 (short); photo fills the height
W, H = 2250, 1550
c = Image.new('RGB', (W, H), (0, 0, 0))
pw = int(round(H * 4 / 3))
c.paste(ph.resize((pw, H), Image.LANCZOS), ((W - pw) // 2, 0))
c.save(shots.IPAD_SCREEN)
# phone screen 0.065 x 0.143 (portrait); photo fills the width
W, H = 650 * 2, 1430 * 2
c = Image.new('RGB', (W, H), (0, 0, 0))
ph2 = ph.resize((W, int(round(W * 3 / 4))), Image.LANCZOS)
c.paste(ph2, (0, (H - ph2.height) // 2))
c.save(shots.PHONE_SCREEN)
print('selfie done')

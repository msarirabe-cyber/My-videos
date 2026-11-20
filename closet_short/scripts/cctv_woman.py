"""grainy b/w camera picture of the woman in his kitchen (used on the phone screen in H)"""
import sys; sys.path.insert(0, '/home/user/My-videos/closet_short/scripts')
from common import *
from PIL import Image, ImageFilter
sc, cam = setup((320, 240), 24)
H = house_day(); hc = bpy.data.collections['house']
cam2, _ = props.security_cam(hc, (4.18, -1.55, 2.382), 0); cam2.rotation_euler = (math.pi, 0, math.radians(308))
w = chars.woman_option(coll('w'), (2.6, -0.2, 0), 'woman_k')
seq = mocap.Sequence(30); seq.add('walk_sneak', start=1.0, end=2.0)
mocap.apply(w[1], seq, start_frame=1, at=(2.7, 0.0), heading=-120)
sc.frame_set(20)
cam.location = (4.05, -1.45, 2.2); cam.rotation_euler = (Vector((2.75, -0.05, 0.85)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 17
sc.render.filepath = '/home/user/work/_cw_raw.png'; bpy.ops.render.render(write_still=True)
im = Image.open('/home/user/work/_cw_raw.png').convert('L').filter(ImageFilter.GaussianBlur(1.0))
a = np.asarray(im).astype(float); a = np.clip((a - 128) * 1.3 + 140, 0, 255) + np.random.default_rng(3).normal(0, 11, a.shape)
Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGB').save('/home/user/work/cctv_woman.png')

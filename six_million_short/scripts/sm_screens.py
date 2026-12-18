"""one_in_six_million_short - the phone screens: Solo's own Slimey Films channel page screenshot (Solo's exception to
'no text'), and the same page after the tap with the white Subscribe pill turned into YouTube's grey 'Subscribed' pill."""
from PIL import Image, ImageDraw, ImageFont
import os
D = os.path.join(os.path.dirname(__file__), '..', 'textures')
im = Image.open(f'{D}/channel_screen.jpg').convert('RGB')
im.save(f'{D}/sm_phone_before.png')
PILL = (44, 887, 529, 1000)                     # the white Subscribe pill on the 1080x2340 screenshot
g = im.copy(); d = ImageDraw.Draw(g)
bg = im.getpixel((20, 940))
d.rectangle((PILL[0] - 4, PILL[1] - 4, PILL[2] + 4, PILL[3] + 4), fill=bg)
d.rounded_rectangle(PILL, radius=(PILL[3] - PILL[1]) // 2, fill=(39, 39, 39))
f = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-SemiBold.otf', 40)
txt = 'Subscribed'; w = d.textlength(txt, font=f)
cx, cy = (PILL[0] + PILL[2]) / 2 + 22, (PILL[1] + PILL[3]) / 2
d.text((cx - w / 2, cy), txt, font=f, fill=(241, 241, 241), anchor='lm')
# a small bell to the left of the word (YouTube shows one), drawn as plain shapes
bx, by = cx - w / 2 - 44, cy
d.pieslice((bx - 15, by - 20, bx + 15, by + 16), 180, 360, fill=(241, 241, 241))
d.rectangle((bx - 15, by - 2, bx + 15, by + 10), fill=(241, 241, 241))
d.polygon([(bx - 20, by + 12), (bx + 20, by + 12), (bx + 15, by + 6), (bx - 15, by + 6)], fill=(241, 241, 241))
d.ellipse((bx - 5, by + 13, bx + 5, by + 21), fill=(241, 241, 241))
g.save(f'{D}/sm_phone_after.png')
print('button uv', ((PILL[0] + PILL[2]) / 2 / im.width, 1 - (PILL[1] + PILL[3]) / 2 / im.height))

"""Solo's comment card, thicker (Solo, Dec 16: "the comment should be thicker"): the same comment as their YouTube Studio
screenshot (orange M avatar, grey "2h ago", the words in white) redrawn bigger and bolder on a dark rounded card,
1040 px wide for the 1080x1920 frame.  usage: python3 make_card.py  -> overlay/comment_card_thick.png"""
import os
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
B = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; R = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
from PIL import ImageFont
W, H, PAD = 1040, 300, 26
im = Image.new('RGBA', (W + 2 * PAD, H + 2 * PAD), (0, 0, 0, 0))
sh = Image.new('L', im.size, 0); ImageDraw.Draw(sh).rounded_rectangle((PAD, PAD + 6, PAD + W, PAD + H + 6), radius=48, fill=150)
im.putalpha(sh.filter(ImageFilter.GaussianBlur(12)))
im = Image.composite(Image.new('RGBA', im.size, (0, 0, 0, 255)), Image.new('RGBA', im.size, (0, 0, 0, 0)), im.getchannel('A'))
d = ImageDraw.Draw(im)
d.rounded_rectangle((PAD, PAD, PAD + W, PAD + H), radius=48, fill=(33, 33, 33, 255), outline=(70, 70, 70, 255), width=3)
cx, cy, r = PAD + 40 + 72, PAD + H // 2, 72
d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(244, 81, 30, 255))
fm = ImageFont.truetype(R, 96); d.text((cx, cy + 2), 'M', font=fm, fill=(255, 255, 255, 255), anchor='mm')
x0 = cx + r + 40
d.text((x0, PAD + 36), '2h ago', font=ImageFont.truetype(R, 40), fill=(170, 170, 170, 255), anchor='la')
fb = ImageFont.truetype(B, 64)
d.text((x0, PAD + 98), 'What is blonde with', font=fb, fill=(255, 255, 255, 255), anchor='la')
d.text((x0, PAD + 180), 'blue eyes and pale', font=fb, fill=(255, 255, 255, 255), anchor='la')
im.save(os.path.join(HERE, '..', 'overlay', 'comment_card_thick.png'))
print(im.size, 'text right edge', x0 + d.textlength('What is blonde with', font=fb))

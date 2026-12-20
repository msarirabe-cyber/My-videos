import numpy as np
from PIL import Image, ImageFilter
R = '/home/user/My-videos/bokito_video/textures/'
src = np.asarray(Image.open('/home/user/My-videos/assets/characters/teen_boy/textures/AvatarHeadMale_Color_1K.jpg').convert('RGB')).astype(float)
lum = src @ np.array([0.299, 0.587, 0.114])
H, W = lum.shape
yy, xx = np.mgrid[0:H, 0:W]
region = (yy > 245) & (yy < 315) & (xx > 355) & (xx < 675)
skin = np.median(lum[region])
m = np.clip((skin - lum) / 70.0, 0, 1) * region
m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0)))
Image.fromarray(m).save(R + 'teen_brow_mask.png')
print('skin', skin, 'mask mean in region', m[region].mean())
Image.fromarray(m).crop((300, 220, 730, 420)).resize((860, 400)).save('/tmp/bk/browprev.jpg')

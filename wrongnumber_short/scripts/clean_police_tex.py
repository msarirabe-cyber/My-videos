"""remove the 'POLICE' / number text from the police car body texture (keeps the black/white panels)"""
import sys
import numpy as np
from PIL import Image, ImageFilter
src, dst = sys.argv[1], sys.argv[2]
im = Image.open(src).convert('RGB')
a = np.asarray(im).astype(np.int16)
L = a.mean(-1)
sat = a.max(-1) - a.min(-1)
W = Image.fromarray(((L > 128) * 255).astype(np.uint8))
closed = W.filter(ImageFilter.MaxFilter(45)).filter(ImageFilter.MinFilter(45))      # fill black letters in white panels
opened = closed.filter(ImageFilter.MinFilter(17)).filter(ImageFilter.MaxFilter(17))  # drop thin white text on black
m = np.asarray(opened) > 127
neutral = sat < 40
out = a.copy()
near_txt = np.asarray(W.filter(ImageFilter.MaxFilter(7))) > 127
to_white = m & neutral
to_black = ~m & near_txt & neutral & (L > 30)
out[to_white] = 235
out[to_black] = 12
Image.fromarray(out.clip(0, 255).astype(np.uint8)).save(dst, quality=92)
print('cleaned', to_white.sum(), to_black.sum())

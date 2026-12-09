import sys
from PIL import Image
d=sys.argv[1]; fs=sys.argv[2].split(','); out=sys.argv[3]
ims=[Image.open(f'{d}/frames/{int(f):04d}.png').convert('RGB').resize((270,480)) for f in fs]
o=Image.new('RGB',(270*len(ims),480)); [o.paste(im,(i*270,0)) for i,im in enumerate(ims)]; o.save(out)

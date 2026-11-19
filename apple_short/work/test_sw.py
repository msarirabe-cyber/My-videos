import sys, os, bpy, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from city import *
import numpy as np
from PIL import Image
s = reset()
city, g = load_city((float(sys.argv[2]), float(sys.argv[3])))
fp = footprint_raster(city)
Image.fromarray((fp*255).astype(np.uint8)[::-1]).save(sys.argv[1])
print('fp frac', fp.mean())

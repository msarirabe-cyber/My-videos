"""PS1 Earth texture (equirectangular 256x128) from Natural Earth lowres land polygons (public domain).
Night version: dark land/ocean, NO city lights (scene 14: the planet sits in the dark)."""
import shapefile, numpy as np, sys
from PIL import Image, ImageDraw, ImageFilter
shp = sys.argv[1]; out = sys.argv[2]
W, H = 1024, 512
m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
for s in shapefile.Reader(shp).shapes():
    pts = s.points; parts = list(s.parts) + [len(pts)]
    for a, b in zip(parts[:-1], parts[1:]):
        d.polygon([((x + 180) / 360 * W, (90 - y) / 180 * H) for x, y in pts[a:b]], fill=255)
land = np.array(m.resize((256, 128), Image.BILINEAR)) / 255.0
rng = np.random.default_rng(3); n = rng.random((128, 256))
lat = np.abs(np.linspace(90, -90, 128))[:, None]
def mk(day):
    ocean = np.array([0.05, 0.16, 0.36]) if day else np.array([0.015, 0.03, 0.07])
    green = np.array([0.20, 0.42, 0.16]); desert = np.array([0.62, 0.52, 0.32])
    dry = np.clip((25 - np.abs(lat - 24)) / 25, 0, 1) * 0.7
    l = green[None, None] * (1 - dry[..., None]) + desert[None, None] * dry[..., None]
    l = l * (0.85 + 0.3 * n[..., None])
    ice = (lat > 72)[..., None] * 1.0
    l = l * (1 - ice) + np.array([0.9, 0.92, 0.95]) * ice
    if not day: l = l * 0.12
    c = ocean[None, None] * (1 - land[..., None]) + l * land[..., None]
    if not day: c = c * (1 - (lat > 72)[..., None]) + np.array([0.08, 0.09, 0.12]) * (lat > 72)[..., None]
    return Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8))
mk(True).save(out + '_day.png'); mk(False).save(out + '_night.png')
# clouds
c = Image.fromarray((rng.random((32, 64)) * 255).astype(np.uint8)).resize((256, 128), Image.BICUBIC)
c = np.clip((np.array(c) / 255.0 - 0.55) * 3, 0, 1)
Image.fromarray((c * 255).astype(np.uint8)).save(out + '_clouds.png')

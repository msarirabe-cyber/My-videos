import sys, numpy as np
from PIL import Image

def median_filter(a, k, mode=None):
    h=k//2; ap=np.pad(a,h,mode='edge'); return np.array([np.median(ap[i:i+k]) for i in range(len(a))])
def uniform_filter1d(a, k, axis=0):
    h=k//2
    if a.ndim==1:
        ap=np.pad(a,h,mode='edge'); return np.convolve(ap,np.ones(k)/k,'valid')
    ap=np.pad(a,((h,h),(0,0)),mode='edge'); return np.stack([np.convolve(ap[:,c],np.ones(k)/k,'valid') for c in range(a.shape[1])],1)
def gaussian_filter(m, s):
    k=np.array([0.25,0.5,0.25]); m=np.apply_along_axis(lambda r: np.convolve(r,k,'same'),0,m); return np.apply_along_axis(lambda r: np.convolve(r,k,'same'),1,m)
def fix(path, out):
    im = np.asarray(Image.open(path).convert('RGB')).astype(float); H, W, _ = im.shape
    R, G, B = im[..., 0], im[..., 1], im[..., 2]
    red = (R > 110) & (R > G + 45) & (R > B + 45)
    denim = (B > 120) & (B > R + 30) & (G > 85)
    yj = np.full(W, np.nan); yb = np.full(W, np.nan)
    for x in range(W):
        col = red[:, x]
        ys = np.where(col[int(H*0.35):int(H*0.8)])[0]
        if len(ys) < 60: continue
        y = ys.max() + int(H*0.35)
        if col[y-40:y].mean() < 0.6: continue
        d = np.where(denim[y+1:y+int(H*0.16), x])[0]
        if len(d) == 0: continue
        yj[x] = y; yb[x] = y + 1 + d[0]
    ok = ~np.isnan(yj)
    if ok.sum() < 40: return 0
    xs = np.where(ok)[0]
    # largest contiguous span allowing gaps of 25 px
    spans = []; s = xs[0]; p = xs[0]
    for x in xs[1:]:
        if x - p > 25: spans.append((s, p)); s = x
        p = x
    spans.append((s, p)); x0, x1 = max(spans, key=lambda t: t[1] - t[0])
    if x1 - x0 < 60: return 0
    X = np.arange(x0, x1 + 1); m = ok[X]
    j = np.interp(X, X[m], yj[X][m]); b = np.interp(X, X[m], yb[X][m])
    j = median_filter(j, 15, mode='nearest'); b = median_filter(b, 15, mode='nearest')
    j = uniform_filter1d(j, 9); b = uniform_filter1d(b, 9)
    # colour from the jacket/shirt just above the hem, smoothed sideways
    cols = np.array([im[int(jj) - 10:int(jj) - 3, x].mean(0) for x, jj in zip(X, j)])
    cols = uniform_filter1d(cols, 21, axis=0)
    o = im.copy(); mask = np.zeros((H, W))
    for i, x in enumerate(X):
        a, e = int(j[i]) - 1, int(b[i]) + 2
        for y in range(a, e):
            k = (y - a) / max(e - a, 1)
            o[y, x] = cols[i] * (1 - 0.3 * k); mask[y, x] = 1
    # soften the mask edge 1 px
    mk = gaussian_filter(mask, 0.8)[..., None]
    res = im * (1 - mk) + o * mk
    Image.fromarray(np.clip(res, 0, 255).astype(np.uint8)).save(out)
    return int(x1 - x0)
for p in sys.argv[1:]:
    print(p, fix(p, p.replace('.png', '_fx.png')))

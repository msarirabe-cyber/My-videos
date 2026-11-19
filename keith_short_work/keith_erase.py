"""Paint out protruding feet from rendered frames using label maps (1=foot to erase, 2=rest of body).
usage: keith_erase.py SRC_DIR MASK_DIR OUT_DIR FIRST LAST"""
import sys, os, numpy as np, cv2
SRC, MD, OUT, A, B = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
os.makedirs(OUT, exist_ok=True)
for g in range(A, B + 1):
    im = cv2.imread(os.path.join(SRC, f'g{g:04d}.jpg')); lab = np.load(os.path.join(MD, f'm{g:04d}.npy'))
    H, W = lab.shape
    if im.shape[:2] != (H, W): lab = cv2.resize(lab, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_NEAREST)
    foot = (lab == 1).astype(np.uint8); body = (lab == 2).astype(np.uint8)
    if foot.sum() == 0: cv2.imwrite(os.path.join(OUT, f'g{g:04d}.jpg'), im, [cv2.IMWRITE_JPEG_QUALITY, 95]); continue
    k = max(3, int(round(im.shape[0] / 960 * 4))) | 1
    footd = cv2.dilate(foot, np.ones((k, k), np.uint8))                       # cover anti-aliased edges
    near = cv2.dilate(foot, np.ones((k * 9, k * 9), np.uint8))
    bodyd = cv2.dilate(body, np.ones((3, 3), np.uint8))
    # fill from snow only: hide the foot and the nearby body so skin doesn't bleed into the fill
    hole = ((footd | (near & bodyd)) > 0).astype(np.uint8) * 255
    fill = cv2.inpaint(im, hole, 7, cv2.INPAINT_TELEA)
    fill = cv2.GaussianBlur(fill, (0, 0), 1.2)
    noise = np.random.default_rng(g).normal(0, 1.6, im.shape)                   # match the render's fine grain
    take = ((footd > 0) & ~(body > 0)).astype(np.float32)                        # keep visible leg/body pixels untouched
    take = cv2.GaussianBlur(take, (0, 0), 0.8)[..., None] * (cv2.dilate(foot, np.ones((k + 2, k + 2), np.uint8))[..., None] > 0)
    out = im * (1 - take) + np.clip(fill + noise, 0, 255) * take
    cv2.imwrite(os.path.join(OUT, f'g{g:04d}.jpg'), out.astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 95])
print('ERASED', A, B)

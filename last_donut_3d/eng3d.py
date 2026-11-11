import numpy as np, math
from PIL import Image, ImageDraw
# ---------- matrices ----------
def T(x, y, z): m = np.eye(4); m[:3, 3] = (x, y, z); return m
def Sc(x, y, z): return np.diag([x, y, z, 1.0])
def Rx(a): c, s = math.cos(a), math.sin(a); m = np.eye(4); m[1, 1], m[1, 2], m[2, 1], m[2, 2] = c, -s, s, c; return m
def Ry(a): c, s = math.cos(a), math.sin(a); m = np.eye(4); m[0, 0], m[0, 2], m[2, 0], m[2, 2] = c, s, -s, c; return m
def Rz(a): c, s = math.cos(a), math.sin(a); m = np.eye(4); m[0, 0], m[0, 1], m[1, 0], m[1, 1] = c, -s, s, c; return m
# ---------- primitives (verts, faces) ----------
def box(w, h, d):
    x, y, z = w / 2, h / 2, d / 2
    v = np.array([[-x, -y, -z], [x, -y, -z], [x, y, -z], [-x, y, -z], [-x, -y, z], [x, -y, z], [x, y, z], [-x, y, z]], float)
    f = [[0, 1, 2], [0, 2, 3], [5, 4, 7], [5, 7, 6], [4, 0, 3], [4, 3, 7], [1, 5, 6], [1, 6, 2], [3, 2, 6], [3, 6, 7], [4, 5, 1], [4, 1, 0]]
    return v, np.array(f)
def sphere(r, seg=10, rings=7, top_only=False):
    v = [[0, r, 0]]; f = []
    rmax = rings if not top_only else rings // 2 + 1
    for i in range(1, rmax):
        ph = math.pi * i / rings
        for j in range(seg): th = 2 * math.pi * j / seg; v.append([r * math.sin(ph) * math.cos(th), r * math.cos(ph), r * math.sin(ph) * math.sin(th)])
    if not top_only: v.append([0, -r, 0])
    for j in range(seg): f.append([0, 1 + (j + 1) % seg, 1 + j])
    for i in range(rmax - 2):
        for j in range(seg):
            a, b = 1 + i * seg + j, 1 + i * seg + (j + 1) % seg; c, d = a + seg, b + seg; f += [[a, b, d], [a, d, c]]
    if not top_only:
        last = len(v) - 1; base = 1 + (rings - 2) * seg
        for j in range(seg): f.append([last, base + j, base + (j + 1) % seg])
    return np.array(v, float), np.array(f)
def cyl(r, h, seg=8, r2=None):
    r2 = r if r2 is None else r2; v = []; f = []
    for j in range(seg):
        th = 2 * math.pi * j / seg; v += [[r * math.cos(th), 0, r * math.sin(th)], [r2 * math.cos(th), -h, r2 * math.sin(th)]]
    for j in range(seg):
        a, b, c, d = 2 * j, 2 * j + 1, 2 * ((j + 1) % seg), 2 * ((j + 1) % seg) + 1; f += [[a, c, d], [a, d, b]]
    v.append([0, 0, 0]); v.append([0, -h, 0]); ct, cb = len(v) - 2, len(v) - 1
    for j in range(seg): f += [[ct, 2 * ((j + 1) % seg), 2 * j], [cb, 2 * j + 1, 2 * ((j + 1) % seg) + 1]]
    return np.array(v, float), np.array(f)
def cone(r, h, seg=8):
    v = [[r * math.cos(2 * math.pi * j / seg), 0, r * math.sin(2 * math.pi * j / seg)] for j in range(seg)] + [[0, h, 0], [0, 0, 0]]
    f = [[j, (j + 1) % seg, seg] for j in range(seg)] + [[j, seg + 1, (j + 1) % seg] for j in range(seg)]
    return np.array(v, float), np.array(f)
def torus(R, r, seg=14, sides=6):
    v = []; f = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for j in range(sides):
            b = 2 * math.pi * j / sides; v.append([(R + r * math.cos(b)) * math.cos(a), r * math.sin(b), (R + r * math.cos(b)) * math.sin(a)])
    for i in range(seg):
        for j in range(sides):
            a, b_ = i * sides + j, i * sides + (j + 1) % sides; c, d = ((i + 1) % seg) * sides + j, ((i + 1) % seg) * sides + (j + 1) % sides
            f += [[a, c, d], [a, d, b_]]
    return np.array(v, float), np.array(f)
# ---------- scene collector ----------
class Scene:
    def __init__(self): self.V = []; self.F = []; self.C = []; self.SP = []; self.n = 0
    def add(self, prim, M, col, spec=0.55):
        v, f = prim; vh = np.c_[v, np.ones(len(v))] @ M.T
        self.V.append(vh[:, :3]); self.F.append(f + self.n); self.n += len(v)
        self.C.append(np.repeat(np.array([col], float), len(f), 0)); self.SP.append(np.full(len(f), spec))
    def arrays(self): return np.vstack(self.V), np.vstack(self.F), np.vstack(self.C), np.concatenate(self.SP)
# ---------- camera + painter's renderer ----------
def look(pos, target, roll=0.0):
    fwd = np.array(target, float) - np.array(pos, float); fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 1, 0]); right /= np.linalg.norm(right); up = np.cross(right, fwd)
    c, s = math.cos(roll), math.sin(roll); r2 = right * c + up * s; u2 = -right * s + up * c
    return np.array(pos, float), r2, u2, fwd
def render(scene, cam, size, fov_deg, sky, light=(-0.4, 0.8, -0.45), amb=0.42, near=0.15, ss=2, shin=40, rim=0.25):
    W, H = size[0] * ss, size[1] * ss
    img = sky.resize((W, H)) if sky.size != (W, H) else sky.copy(); d = ImageDraw.Draw(img)
    V, F, C, SP = scene.arrays(); pos, R, U, Fw = cam
    rel = V - pos; vx, vy, vz = rel @ R, rel @ U, rel @ Fw
    f = (H / 2) / math.tan(math.radians(fov_deg) / 2)
    tri_z = vz[F]; keep = (tri_z > near).any(1)
    F, C, SP = F[keep], C[keep], SP[keep]
    p0, p1, p2 = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    n = np.cross(p1 - p0, p2 - p0); n /= (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
    cen = (p0 + p1 + p2) / 3; tocam = pos - cen; n = np.where(((n * tocam).sum(1) < 0)[:, None], -n, n)
    L = np.array(light, float); L /= np.linalg.norm(L)
    sh = amb + (1 - amb) * np.clip(n @ L, 0, 1) + 0.12 * np.clip(n[:, 1], 0, 1)
    vdir = tocam / (np.linalg.norm(tocam, axis=1, keepdims=True) + 1e-9)
    hv = L + vdir; hv /= (np.linalg.norm(hv, axis=1, keepdims=True) + 1e-9)
    spec = SP * np.clip((n * hv).sum(1), 0, 1) ** shin                  # glossy vinyl highlight
    fres = rim * (SP > 0.2) * (1 - np.clip((n * vdir).sum(1), 0, 1)) ** 3   # soft plastic rim light
    cols = np.clip(C * sh[:, None] + 255 * (spec + fres)[:, None], 0, 255).astype(int)
    depth = ((cen - pos) @ Fw); order = np.argsort(-depth)
    zs = vz[F]; xs = W / 2 + f * vx[F] / np.maximum(zs, near); ys = H / 2 - f * vy[F] / np.maximum(zs, near)
    for i in order:
        z3 = zs[i]
        if (z3 > near).all():
            pts = list(zip(xs[i], ys[i]))
        else:                                                   # clip against the near plane
            P3 = [(vx[F[i][k]], vy[F[i][k]], z3[k]) for k in range(3)]; out = []
            for k in range(3):
                a, b = P3[k], P3[(k + 1) % 3]
                if a[2] > near: out.append(a)
                if (a[2] > near) != (b[2] > near):
                    tt = (near - a[2]) / (b[2] - a[2]); out.append(tuple(a[j] + (b[j] - a[j]) * tt for j in range(3)))
            if len(out) < 3: continue
            pts = [(W / 2 + f * p[0] / p[2], H / 2 - f * p[1] / p[2]) for p in out]
        c = tuple(cols[i]); d.polygon(pts, fill=c, outline=c)
    from PIL import ImageFilter
    return img.filter(ImageFilter.GaussianBlur(1.1))   # smooth, molded-plastic look

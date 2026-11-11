"""Load the MakeHuman hm08 base mesh, apply targets, and fit proxies (mhclo). Pure numpy, no bpy."""
import numpy as np, os, math


def load_obj(path):
    V, VT, faces = [], [], []          # faces: (group, [vi...], [ti...])
    grp = None
    with open(path) as f:
        for ln in f:
            if ln.startswith('v '):
                V.append([float(x) for x in ln.split()[1:4]])
            elif ln.startswith('vt '):
                VT.append([float(x) for x in ln.split()[1:3]])
            elif ln.startswith('g '):
                grp = ln.split()[1]
            elif ln.startswith('f '):
                vi, ti = [], []
                for tok in ln.split()[1:]:
                    p = tok.split('/')
                    vi.append(int(p[0]) - 1)
                    ti.append(int(p[1]) - 1 if len(p) > 1 and p[1] else -1)
                faces.append((grp, vi, ti))
    return np.array(V, float), np.array(VT, float) if VT else None, faces


def apply_target(V, path, w):
    with open(path) as f:
        for ln in f:
            if not ln.strip() or ln[0] == '#':
                continue
            p = ln.split()
            V[int(p[0])] += w * np.array([float(p[1]), float(p[2]), float(p[3])])


def fit_mhclo(path, V):
    """Return fitted proxy vertices (MH space) and the proxy obj path."""
    refs, ws, offs, scl = [], [], [], {}
    obj = None
    in_verts = False
    with open(path) as f:
        for ln in f:
            p = ln.split()
            if not p or p[0].startswith('#'):
                continue
            if in_verts:
                if len(p) == 9 and p[0].lstrip('-').isdigit():
                    refs.append([int(x) for x in p[:3]]); ws.append([float(x) for x in p[3:6]]); offs.append([float(x) for x in p[6:9]])
                    continue
                if len(p) == 1 and p[0].isdigit():         # exact single-vertex mapping
                    refs.append([int(p[0])] * 3); ws.append([1, 0, 0]); offs.append([0, 0, 0]); continue
                in_verts = False
            if p[0] == 'obj_file':
                obj = os.path.join(os.path.dirname(path), p[1])
            elif p[0] in ('x_scale', 'y_scale', 'z_scale'):
                scl[p[0][0]] = (int(p[1]), int(p[2]), float(p[3]))
            elif p[0] == 'verts':
                in_verts = True
    refs, ws, offs = np.array(refs), np.array(ws), np.array(offs)
    s = np.ones(3)
    for k, ax in (('x', 0), ('y', 1), ('z', 2)):
        if k in scl:
            a, b, d = scl[k]
            s[ax] = abs(V[a][ax] - V[b][ax]) / d
    P = (V[refs] * ws[:, :, None]).sum(1) + offs * s
    return P, obj


def rotmat(axis, ang):
    a = np.asarray(axis, float); a = a / np.linalg.norm(a)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K


def pose(V, skel_path, weights_path, rots):
    """Linear-blend-skin V. rots: bone -> callable(heads, tails) returning 3x3 world-space rotation about the bone head."""
    import json
    sk = json.load(open(skel_path)); W = json.load(open(weights_path))['weights']
    J = {k: V[v].mean(0) for k, v in sk['joints'].items()}
    bones = sk['bones']
    heads = {b: J[d['head']] for b, d in bones.items()}; tails = {b: J[d['tail']] for b, d in bones.items()}
    M = {}

    def world(b):
        if b in M: return M[b]
        p = bones[b]['parent']
        P = world(p) if p else np.eye(4)
        L = np.eye(4)
        if b in rots:
            R = rots[b](heads, tails); h = heads[b]
            L[:3, :3] = R; L[:3, 3] = h - R @ h
        M[b] = P @ L
        return M[b]
    for b in bones: world(b)
    acc = np.zeros((len(V), 3)); wsum = np.zeros(len(V))
    Vh = np.c_[V, np.ones(len(V))]
    for b, lst in W.items():
        if b not in M: continue
        a = np.array(lst); idx = a[:, 0].astype(int); w = a[:, 1]
        acc[idx] += w[:, None] * (Vh[idx] @ M[b].T)[:, :3]; wsum[idx] += w
    out = V.copy(); m = wsum > 0
    out[m] = acc[m] / wsum[m][:, None] + V[m] * (1 - np.minimum(wsum[m], 1))[:, None] * 0
    return out

"""Face rig for the Cool Man model (it ships with no face shape keys).
Builds shape keys on the skin + teeth meshes from the head's own geometry, measured in the model's rest pose:
  jaw_open    lower jaw + lower teeth rotate down around the jaw hinge
  lips_part   lips pull apart (upper lip up, lower lip down) so the teeth show
  mouth_wide  mouth corners pull out and back (gritted teeth / effort)
  smile       mouth corners up and out
  frown       mouth corners down
  brow_down   brows lower and pinch together (determination)
  brow_up     brows rise (surprise / 'so yeah' shrug)
  squint      lower lids + cheeks rise a little
Use: keys = rig_face(meshes); keys['brow_down'].value = 1 (keyframe .value like any shape key).
Rest-pose numbers (model scaled to 1.78 m, feet at z=0, facing -Y): lip line z~1.59, chin ~1.545, brows ~1.685, eyes ~1.655."""
import math
from mathutils import Vector, Matrix

def _ss(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)

def _g(d, s): return math.exp(-(d / s) ** 2)

def rig_face(meshes):
    skin = [o for o in meshes if o.material_slots and o.material_slots[0].material and 'Skin' in o.material_slots[0].material.name][0]
    teeth = [o for o in meshes if o.material_slots and o.material_slots[0].material and 'Teeth' in o.material_slots[0].material.name][0]
    # measure the face in world space at rest (the importer leaves the character in rest pose)
    W = skin.matrix_world; ps = [W @ v.co for v in skin.data.vertices]
    cx = sum(p.x for p in ps) / len(ps)
    tz = [teeth.matrix_world @ v.co for v in teeth.data.vertices]
    LIP = (min(p.z for p in tz) + max(p.z for p in tz)) / 2           # lip line ~ middle of the teeth
    S = (max(p.z for p in ps) - min(p.z for p in ps)) / 0.30          # head-size scale (1.0 for this model)
    front = min(p.y for p in ps if abs(p.x - cx) < 0.006 * S and abs(p.z - LIP) < 0.008 * S)
    HINGE = Vector((cx, front + 0.10 * S, LIP + 0.025 * S))
    BROW = LIP + 0.095 * S; EYE = LIP + 0.065 * S
    keys = {}
    for o in (skin, teeth):
        if not o.data.shape_keys: o.shape_key_add(name='Basis', from_mix=False)
    def add(o, name, fn):
        Wo = o.matrix_world; inv = Wo.inverted_safe().to_3x3()
        k = o.shape_key_add(name=name, from_mix=False)
        for i, v in enumerate(o.data.vertices):
            p = Wo @ v.co; d = fn(p, o is teeth)
            if d is not None: k.data[i].co = v.co + inv @ d
        k.slider_min = 0.0; k.slider_max = 1.0; keys.setdefault(name, []).append(k)
    def frontness(p): return _ss(front + 0.075 * S, front + 0.02 * S, p.y)
    # --- jaw_open: below the lip line, rotate about the hinge (12 deg at 1.0)
    def jaw(p, is_teeth):
        if is_teeth: w = 1.0 if p.z < LIP else 0.0
        else:
            w = _ss(LIP + 0.004 * S, LIP - 0.006 * S, p.z) * _ss(LIP - 0.09 * S, LIP - 0.055 * S, p.z)
            w *= _ss(0.085 * S, 0.05 * S, abs(p.x - cx)) * _ss(front + 0.13 * S, front + 0.07 * S, p.y)
        if w <= 0: return None
        r = p - HINGE; a = math.radians(17) * w; c, s = math.cos(a), math.sin(a)
        return Vector((0, r.y * c - r.z * s, r.y * s + r.z * c)) - Vector((0, r.y, r.z))
    add(skin, 'jaw_open', jaw); add(teeth, 'jaw_open', jaw)
    # --- lips_part: lips only (near the lip line, inside the mouth width)
    # the lip seam sits 1.6 mm under the teeth middle; vertices on the seam are split pairs, so which lip a
    # seam vertex belongs to is read from its neighbours (upper-lip vertices have their neighbours above them)
    SEAM = LIP - 0.0016 * S
    nb = {}
    for e in skin.data.edges:
        a_, b_ = e.vertices; nb.setdefault(a_, []).append(b_); nb.setdefault(b_, []).append(a_)
    # split the lips by connectivity: inside a box that stops short of the mouth corners the upper and lower lip
    # are separate pieces of mesh, so a flood fill from the top of the box finds the upper lip exactly
    CORN = 0.027 * S
    box = {i for i, p in enumerate(ps) if abs(p.x - cx) < CORN - 0.002 * S and abs(p.z - SEAM) < 0.02 * S and p.y < front + 0.06 * S}
    seed = max((i for i in box if abs(ps[i].x - cx) < 0.004 * S and ps[i].y < front + 0.01 * S), key=lambda i: ps[i].z)
    up = {seed}; st = [seed]
    while st:
        i = st.pop()
        for j in nb.get(i, []):
            if j in box and j not in up: up.add(j); st.append(j)
    side = [(1.0 if i in up else -1.0) if i in box else (1.0 if p.z > SEAM else -1.0) for i, p in enumerate(ps)]
    def lips_fn(p, is_teeth, i):
        if is_teeth: return None
        dz = p.z - SEAM; w = max(0.0, 1 - (abs(p.x - cx) / CORN) ** 2) ** 1.5 * _g(dz, 0.013 * S) * _ss(front + 0.09 * S, front + 0.03 * S, p.y)
        if w < 0.01: return None
        return Vector((0, 0.001 * S * w, side[i] * (0.0085 if side[i] > 0 else 0.0075) * S * w))
    k = skin.shape_key_add(name='lips_part', from_mix=False); inv = W.inverted_safe().to_3x3()
    for i, v in enumerate(skin.data.vertices):
        d = lips_fn(ps[i], False, i)
        if d is not None: k.data[i].co = v.co + inv @ d
    k.slider_min = 0.0; keys['lips_part'] = [k]
    def corners(up, out):
        def fn(p, is_teeth):
            if is_teeth: return None
            dx = abs(p.x - cx); w = _g(dx - 0.024 * S, 0.016 * S) * _g(p.z - LIP, 0.016 * S) * frontness(p)
            if w < 0.01: return None
            return Vector((math.copysign(out * S, p.x - cx) * w, 0.003 * S * w * (out > 0), up * S * w))
        return fn
    add(skin, 'mouth_wide', corners(-0.001, 0.007)); add(skin, 'smile', corners(0.005, 0.004)); add(skin, 'frown', corners(-0.005, 0.0))
    # --- brows
    def brow(dz, pinch):
        def fn(p, is_teeth):
            if is_teeth: return None
            w = _g(p.z - BROW, 0.014 * S) * _ss(0.075 * S, 0.035 * S, abs(p.x - cx)) * frontness(p)
            if w < 0.01: return None
            inner = _ss(0.045 * S, 0.01 * S, abs(p.x - cx)) * _ss(0.0, 0.014 * S, abs(p.x - cx))
            return Vector((-math.copysign(pinch * S, p.x - cx) * inner * w, 0, dz * S * w * (0.6 + 0.4 * inner)))
        return fn
    add(skin, 'brow_down', brow(-0.0055, 0.003)); add(skin, 'brow_up', brow(0.0065, 0.0))
    def squint(p, is_teeth):
        if is_teeth: return None
        w = _g(p.z - (EYE - 0.016 * S), 0.010 * S) * _g(abs(p.x - cx) - 0.032 * S, 0.02 * S) * frontness(p)
        if w < 0.01: return None
        return Vector((0, 0, 0.003 * S * w))
    add(skin, 'squint', squint)
    return {n: _Multi(ks) for n, ks in keys.items()}

class _Multi:
    """drive the same-named key on skin + teeth together"""
    def __init__(self, ks): self.ks = ks
    @property
    def value(self): return self.ks[0].value
    @value.setter
    def value(self, v):
        for k in self.ks: k.value = v
    def key(self, frame, v):
        for k in self.ks: k.value = v; k.keyframe_insert('value', frame=frame)

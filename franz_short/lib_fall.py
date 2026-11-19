"""Franz's jump and fall, shared by shot_GH.py (H) and shot_I.py (I1-I3), plus the procedural parachute silk
(streaming above him while he falls, then twisting and wrapping round his body)."""
import math, bpy, bmesh
from mathutils import Vector, Matrix, Quaternion
import lib_shot as S

TAKEOFF = S.F(S.tw("jumped", 1)) - 2     # the 2nd "jumped" ("Then he jumped"); the 1st is in the opening line        # feet leave the rail just as he says 'jumped'
END = S.SHOTS["I3"][1]                    # white-flash cut, still above the ground
FPS = 30.0
Z_END = 5.0                               # hips height at the cut (he never touches the ground on screen)


def fall_t(f):
    return max(0.0, (f - TAKEOFF) / FPS)


def fall_offset(f, z0):
    """Offset of his hips from the takeoff position. Dramatic slow-motion fall that is still in the air at END."""
    T = (END - TAKEOFF) / FPS
    v0 = 1.9
    g = 2 * (z0 + v0 * T - Z_END) / (T * T)
    t = fall_t(f)
    dz = v0 * t - 0.5 * g * t * t
    dy = -3.2 * t / (1 + 0.32 * t)
    return Vector((0.0, dy, dz))


def fall_velocity(f, z0):
    a = fall_offset(f - 0.5, z0); b = fall_offset(f + 0.5, z0)
    return (b - a) * FPS


def pitch_of(f):
    """Forward rotation (radians): leaning out at takeoff -> head down by the time the silk has wrapped him."""
    t = fall_t(f); T_head = (S.SHOTS["I2"][0] - TAKEOFF) / FPS
    u = min(1.0, t / T_head); u = u * u * (3 - 2 * u)
    return math.radians(24 + 156 * u)


def yaw_of(f):
    """Slow spin while the fabric twists round him (I1), then steady."""
    a, b = S.SHOTS["I1"]
    if f < a: return 0.0
    u = min(1.0, (f - a) / (b - a)); u = u * u * (3 - 2 * u)
    return math.radians(400 * u)


def wrap_of(f):
    a, b = S.SHOTS["I1"]
    if f < a + 4: return 0.0
    return min(1.0, (f - a - 4) / (b - a - 14))


# ------------------------------------------------------------------ silk
NU, NV = 22, 60


def make_silk_obj(coll, name="SilkCanopy"):
    from lib_people import silk_mat
    bm = bmesh.new(); g = []
    for j in range(NV + 1):
        g.append([bm.verts.new((i, j, 0)) for i in range(NU + 1)])
    for j in range(NV):
        for i in range(NU): bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.data.materials.append(silk_mat())
    for p in o.data.polygons: p.use_smooth = True
    sol = o.modifiers.new("t", 'SOLIDIFY'); sol.thickness = 0.004
    return o


def body_slices(meshes, axis_a, axis_b, n=12):
    """Body radius around the line a->b at n levels (from evaluated body meshes)."""
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world
        pts += [mw @ v.co for v in me.vertices]; e.to_mesh_clear()
    ax = axis_b - axis_a; L = ax.length; d = ax / L
    rad = [0.12] * (n + 1)
    for p in pts:
        t = (p - axis_a).dot(d) / L
        if -0.05 <= t <= 1.05:
            k = min(n, max(0, int(round(t * n))))
            r = ((p - axis_a) - d * (p - axis_a).dot(d)).length
            rad[k] = max(rad[k], r)
    for _ in range(2):
        rad = [max(rad[max(0, k - 1)], rad[k], rad[min(n, k + 1)]) for k in range(n + 1)]   # dilate over neighbouring slices
    return rad


def update_silk(o, f, sh_l, sh_r, chest, ankle, vel, body_meshes):
    """Write the silk geometry for frame f. wrap=0: a sheet streaming up from his shoulders opposite to his motion,
    fluttering. wrap=1: a band spiralling round his body from shoulders to shins (clear of the body)."""
    w = wrap_of(f); t = f / FPS
    trail = (-vel).normalized() if vel.length > 0.2 else Vector((0, 0, 1))
    across = (sh_l - sh_r); across = across - trail * across.dot(trail); across.normalize()
    normal = trail.cross(across).normalized()
    unfurl = min(1.0, max(0.0, (f - TAKEOFF + 3) / 14.0))
    L = 0.35 + 1.55 * unfurl; W0 = 0.45 + 0.9 * unfurl
    axis_a = chest + (chest - ankle).normalized() * 0.05; axis_b = ankle
    if w > 0:
        rad = body_slices(body_meshes, axis_a, axis_b)
        ax = axis_b - axis_a; Lb = ax.length; dax = ax / Lb
        ref = across - dax * across.dot(dax); ref.normalize(); ref2 = dax.cross(ref)
    co = []
    mid = (sh_l + sh_r) / 2
    for j in range(NV + 1):
        v = j / NV
        for i in range(NU + 1):
            u = i / NU - 0.5
            # streaming sheet
            flutter = 0.18 * v * math.sin(9.0 * v - 14.0 * t + 1.7 * u) + 0.05 * math.sin(23 * v - 31 * t)
            width = 0.26 + (W0 - 0.26) * v * v          # narrow at the shoulder straps, fanning out behind (clear of his arms)
            p_s = mid + across * (u * width) + trail * (v * L) + normal * (flutter * v + 0.10)
            if w <= 0:
                co.append(p_s); continue
            # winding: the part of the sheet up to `w` lies on a spiral round him (outside his arms and body);
            # the rest streams outward from where the winding has reached
            def helix(vv):
                h = vv * 0.92 + u * 0.06
                k = min(len(rad) - 1, max(0, int(round(h * (len(rad) - 1)))))
                r = rad[k] + 0.06 + 0.012 * abs(math.sin(7 * vv + t))
                ang = 2 * math.pi * 2.4 * vv + 0.6 * u
                d = ref * math.cos(ang) + ref2 * math.sin(ang)
                return axis_a + dax * (h * Lb + u * 0.22) + d * r, d
            if v <= w:
                c, _ = helix(v)
            else:
                end, d_r = helix(w)
                sd = (trail * 0.6 + d_r * 0.8).normalized()
                c = end + sd * ((v - w) * L) + normal * (flutter * (v - w))
            co.append(c)
    ax0 = chest + (chest - ankle).normalized() * 0.05; axd = (ankle - ax0).normalized()
    co = keep_outside(keep_outside(co, body_meshes, 0.04, ax0, axd), body_meshes, 0.04, ax0, axd)
    flat = [c for p in co for c in p]
    o.data.vertices.foreach_set("co", flat); o.data.update()


def keep_outside(points, meshes, margin, axis_a, dax):
    """Push every silk point that is within `margin` of the body, or inside it, outward AWAY FROM THE BODY'S CENTRE LINE
    (the coat is an open shell with inconsistent normals, so the mesh normal cannot be trusted for 'outside')."""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); V = []; Fc = []
    for m in meshes:
        if m.hide_render or not m.visible_get(): continue
        e = m.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world; off = len(V)
        V += [mw @ v.co for v in me.vertices]; Fc += [tuple(i + off for i in p.vertices) for p in me.polygons]
        e.to_mesh_clear()
    if not V: return points
    bvh = BVHTree.FromPolygons(V, Fc)
    def radial(q):
        rel = q - axis_a; al = rel.dot(dax); return al, rel - dax * al
    out = []
    for p in points:
        loc, nrm, idx, dist = bvh.find_nearest(p)
        if loc is not None and dist < margin:
            al_p, r_p = radial(p); al_l, r_l = radial(loc)
            if r_p.length < r_l.length + margin:
                d = r_l.normalized() if r_l.length > 1e-5 else (r_p.normalized() if r_p.length > 1e-5 else Vector((1, 0, 0)))
                p = axis_a + dax * al_p + d * (r_l.length + margin)
        out.append(p)
    return out

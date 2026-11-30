"""Built props for the tipi build (real sizes): poles, rawhide rope, cover of sewn buffalo hides, smoke flaps +
their poles, liner, hides being sewn (awl, sinew, stitches), stone fire ring + wood + fire, smoke, air streaks."""
import bpy, math, os
import numpy as np
from mathutils import Vector, Quaternion, Matrix
from common import *
import tipi
from tipi import P, R, H, L, C0, C1, ANG, TRI


def fade_keys(mats, pairs):
    for m in mats:
        n = m.node_tree.nodes.get('fade')
        if n:
            for t, v in pairs:
                n.outputs[0].default_value = v; n.outputs[0].keyframe_insert("default_value", frame=F(t))


def cut_keys(mats, pairs):
    for m in mats:
        n = m.node_tree.nodes.get('cut_y')
        if n:
            for t, v in pairs:
                n.outputs[0].default_value = v; n.outputs[0].keyframe_insert("default_value", frame=F(t))
            for fc in m.node_tree.animation_data.action.fcurves:
                if 'cut_y' in fc.data_path:
                    for k in fc.keyframe_points:
                        k.interpolation = 'LINEAR'


CUT_ON = 0.02           # cut plane (world y): everything on the camera side (y < CUT_ON) is cut away
CUTS = [(19.5, 24.6), (28.9, 37.5)]
WIPE = 0.5
Y_FAR = -2.75


def cut_pairs():
    out = [(0, -50.0)]
    for a, b in CUTS:
        out += [(a - WIPE - 0.01, -50.0), (a - WIPE, Y_FAR), (a, CUT_ON), (b, CUT_ON), (b + WIPE, Y_FAR), (b + WIPE + 0.01, -50.0)]
    return out


def cut_hide_ranges(ymin):
    """visible ranges of a part whose nearest point to the camera is at world y = ymin (wipe passes it)"""
    rng, t = [], 0.0
    for a, b in CUTS:
        w = min(max((ymin - Y_FAR) / (CUT_ON - Y_FAR), 0), 1)
        rng.append((t, a - WIPE + WIPE * w)); t = b + WIPE * (1 - w)
    rng.append((t, DUR + 1))
    return rng


# ------------------------------------------------------------------ poles
def build_poles(bundle):
    pm = tipi.add_fade(tipi.pole_mat())
    poles = []
    for k in range(20):
        o = tipi.pole_mesh(f"pole_{k:02d}", pm)
        slot = tipi.bundle_slot(k)
        st = tipi.pole_state_fn(k, slot=slot, bundle=bundle,
                                C_of_t=None, hip_of_t=None)
        tipi.key_pole(o, st, range(1, NF + 1))
        o["state"] = k
        poles.append((o, st))
    fade_keys([pm], [(1.1, 1.0), (1.4, 0.0), (1.45, 1.0)])     # dissolve of the finished lodge (bundle offscreen)
    return poles, pm


def front_pole_hiding(poles):
    """in the cut-open views the poles on the camera side are hidden (they would block the view inside)"""
    for o, st in poles:
        foot, d = st(20.0)
        if foot[1] < -0.3:
            vis(o, cut_hide_ranges(foot[1]))


# ------------------------------------------------------------------ rope
def rope_mat():
    m, nt, out = new_mat("rawhide_rope")
    bs = node(nt, 'ShaderNodeBsdfPrincipled'); nt.links.new(bs.outputs[0], out.inputs[0])
    bs.inputs['Base Color'].default_value = (0.16, 0.09, 0.05, 1); bs.inputs['Roughness'].default_value = 0.7
    return m


def build_rope(poles):
    """rawhide coil around the three tied poles + the long tail hanging inside to the ground"""
    cu = bpy.data.curves.new("rope", 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.013; cu.bevel_resolution = 3
    sp = cu.splines.new('POLY'); turns, n = 5, 120
    sp.points.add(n - 1)
    for i in range(n):
        a = 2 * math.pi * turns * i / (n - 1)
        sp.points[i].co = (0.115 * math.cos(a), 0.115 * math.sin(a), -0.12 + 0.24 * i / (n - 1), 1)
    o = bpy.data.objects.new("rope", cu); link(o); cu.materials.append(rope_mat())
    m = cu.materials[0]
    tri = [p for p in poles if p[0]["state"] in TRI]
    o.rotation_mode = 'QUATERNION'
    for f in range(1, NF + 1):
        t = T(f)
        pts, dirs = [], []
        for ob, st in tri:
            foot, d = st(t)
            # the tie point on each pole = point closest to the other two poles' lines
            pts.append((foot, d))
        # least-squares closest point to the three lines
        A = np.zeros((3, 3)); b = np.zeros(3)
        for foot, d in pts:
            Pm = np.eye(3) - np.outer(d, d); A += Pm; b += Pm @ foot
        c = np.linalg.lstsq(A, b, rcond=None)[0]
        dm = sum(d for _, d in pts); dm /= np.linalg.norm(dm)
        o.location = Vector(c); o.rotation_quaternion = quat_from_z(dm)
        o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f)
    linearize(o)
    # winds itself on: bevel factor end 0 -> 1 at 'tie'
    cu.bevel_factor_end = 0.0; cu.keyframe_insert("bevel_factor_end", frame=F(P.rope[0]))
    cu.bevel_factor_end = 1.0; cu.keyframe_insert("bevel_factor_end", frame=F(P.rope[1]))
    vis(o, [(0, 1.4), (P.rope[0], P.cover_off[1] + 0.3)])
    return o


# ------------------------------------------------------------------ cover, flaps, liner
def build_cover():
    vs, fs, uvs = tipi.envelope_geometry(C0)
    o = mesh_obj("cover", vs, fs, tipi.hide_mat())
    tipi.set_uv(o, uvs)
    # tilt shape key
    o.shape_key_add(name="Basis")
    vs1, _, _ = tipi.envelope_geometry(C1)
    k = o.shape_key_add(name="tilt")
    for i, v in enumerate(vs1):
        k.data[i].co = Vector(v)
    k.value = 0; k.keyframe_insert("value", frame=F(P.tilt[0]))
    k.value = 1; k.keyframe_insert("value", frame=F(P.tilt[1]))
    md = o.modifiers.new("solid", 'SOLIDIFY'); md.thickness = 0.006; md.offset = 1
    m = o.data.materials[0]; nt = m.node_tree
    wv = nt.nodes['wrap'].outputs[0]
    for t, v in [(0, 1.01), (1.1, 1.01), (P.wrap[0], 0.0), (P.wrap[1], 1.01), (P.cover_off[0], 1.01), (P.cover_off[1], 0.0)]:
        wv.default_value = v; wv.keyframe_insert("default_value", frame=F(t))
    fv = nt.nodes['fade'].outputs[0]
    for t, v in [(1.1, 1.0), (1.4, 0.0), (P.wrap[0] - 0.05, 0.0), (P.wrap[0], 1.0)]:
        fv.default_value = v; fv.keyframe_insert("default_value", frame=F(t))
    cut_keys([m], cut_pairs())
    return o, m


def build_liner():
    """inner lining: hides hung from the poles, floor to ~1.5 m, a hand's width inside the poles"""
    vs, fs, uvs = tipi.envelope_geometry(C0, off=-0.18, z_lo=0.0, z_hi=1.5, nu=72, nv=6, door=True, inner=True)
    o = mesh_obj("liner", vs, fs, tipi.hide_mat("liner_hide", wrap=False))
    tipi.set_uv(o, [(u, v * 0.35) for u, v in uvs])
    m = o.data.materials[0]
    md = o.modifiers.new("solid", 'SOLIDIFY'); md.thickness = 0.005
    # rises from the ground: vertex z scaled by a keyed object scale (origin on the floor)
    o.scale = (1, 1, 0.001); o.keyframe_insert("scale", frame=F(P.liner[0]))
    o.scale = (1, 1, 1.0); o.keyframe_insert("scale", frame=F(P.liner[1]))
    vis(o, [(P.liner[0], P.cover_off[0])])
    cut_keys([m], cut_pairs())
    return o


def build_flaps():
    """two smoke flaps (ears) either side of the door seam at the top, each steered by its own pole"""
    mats, flaps, fpoles = [], [], []
    hm = tipi.hide_mat("flap_hide", cut=False, wrap=True)          # smoke-blackened flap hides, stand out from the cover
    hm.node_tree.nodes['wrap'].outputs[0].default_value = 1.01
    for n in hm.node_tree.nodes:
        if n.bl_idname == 'ShaderNodeHueSaturation':
            n.inputs['Value'].default_value = 0.42
    cm_wrap = bpy.data.materials["buffalo_hide"].node_tree.animation_data.action
    hm.node_tree.animation_data_create(); hm.node_tree.animation_data.action = cm_wrap
    pm = bpy.data.materials["peeled_pine"]
    for side in (1, -1):
        hinge_a = math.radians(16) * side
        # hinged ON the cover surface (outside every pole), below the pole tops; opens outward
        p_lo, n_lo = tipi.cover_point(hinge_a, 2.95)
        p_hi, n_hi = tipi.cover_point(hinge_a, 3.95)
        tang = np.array([-math.sin(hinge_a), math.cos(hinge_a), 0]) * side
        piv = Vector(p_lo)
        emp = bpy.data.objects.new(f"flap_hinge_{side}", None); link(emp); emp.location = piv
        axis = Vector(p_hi - p_lo).normalized()
        w = 0.55
        # flap lies along the cover, curving round it: outer corners follow the cover a little further round
        a2 = hinge_a + side * w / max(np.hypot(*p_lo[:2]), 0.3)
        q_lo, _ = tipi.cover_point(a2, 2.95); q_hi, _ = tipi.cover_point(hinge_a + side * 0.75 * w / max(np.hypot(*p_hi[:2]), 0.3), 3.95)
        corners = [p_lo, p_hi, q_hi, q_lo]
        vs = [Vector(c) - piv for c in corners]
        # which rotation sign opens the flap away from the cover
        test = Matrix.Rotation(0.3, 4, axis) @ vs[2]
        osign = 1 if (Vector(piv) + test).xy.length > (Vector(piv) + vs[2]).xy.length else -1
        o = mesh_obj(f"flap_{side}", vs, [(0, 1, 2, 3)], hm); o.parent = emp
        tipi.set_uv(o, [(0.98, 0.7), (0.98, 0.98), (0.92, 0.98), (0.92, 0.7)])
        md = o.modifiers.new("solid", 'SOLIDIFY'); md.thickness = 0.006
        emp.rotation_mode = 'AXIS_ANGLE'
        open0, open1 = 0.3, 0.85
        keys = [(0, open0), (P.flaps[0], open0), (P.flaps[0] + 0.25, open0 + 0.12), (P.flaps[1], open0)]
        if side == 1:
            keys += [(P.steer[0], open0), (P.steer[1], open1)]
        def ang_at(t, keys=keys):
            if t <= keys[0][0]:
                return keys[0][1]
            for (ta, a), (tb, b) in zip(keys, keys[1:]):
                if ta <= t <= tb:
                    return a + (b - a) * ss((t - ta) / max(tb - ta, 1e-6))
            return keys[-1][1]
        flaps.append((o, emp, corners, None, piv))
        pmf = tipi.add_fade(tipi.pole_mat()); pmf.name = f"peeled_pine_flap{side}"
        po = tipi.pole_mesh(f"flap_pole_{side}", pmf, length=7.6, rf=0.04, rt=0.02)
        po.rotation_mode = 'QUATERNION'
        fin = tipi.final_poles(C0)
        def clear_for(a0):
            for ang in (open0, open1 if side == 1 else open0):
                tc = np.array(Vector(piv) + Matrix.Rotation(ang * osign, 4, axis) @ vs[2])
                fa = a0 + (ang - open0) * 0.9 * side
                ft = np.array([5.2 * math.cos(fa), 5.2 * math.sin(fa), 0.0])
                for f2, d2 in fin.values():
                    dist, s1, s2 = tipi.seg_dist(ft, tc, f2, f2 + d2 * L)
                    if dist < 0.045 + tipi.rad_at(s2) + 0.015:
                        return False
            return True
        foot_a0 = None
        for deg in list(range(90, 181, 5)) + list(range(85, 39, -5)):
            if clear_for(math.radians(deg * side)):
                foot_a0 = math.radians(deg * side); break
        assert foot_a0 is not None, "no clear flap-pole foot"
        print("FLAP_FOOT", side, round(math.degrees(foot_a0)))
        for f in range(1, NF + 1):
            t = T(f); ang = ang_at(t)
            emp.rotation_axis_angle = (ang * osign, axis.x, axis.y, axis.z); emp.keyframe_insert("rotation_axis_angle", frame=f)
            Rm = Matrix.Rotation(ang * osign, 4, axis)
            tipc = Vector(piv) + Rm @ vs[2]
            fa = foot_a0 + (ang - open0) * 0.9 * side
            foot = Vector((5.2 * math.cos(fa), 5.2 * math.sin(fa), 0))
            d = (tipc - foot).normalized()
            # pole tip sits in the pocket: pole length so that its tip ends at the corner
            po.location = foot; po.rotation_quaternion = quat_from_z(d)
            po.scale = (1, 1, (tipc - foot).length / 7.6)
            po.keyframe_insert("location", frame=f); po.keyframe_insert("rotation_quaternion", frame=f)
            po.keyframe_insert("scale", frame=f)
        linearize(emp)
        fv = pmf.node_tree.nodes['fade'].outputs[0]
        for t, v in [(0, 1.0), (1.1, 1.0), (1.4, 0.0), (P.flap_poles[0], 0.0), (P.flap_poles[1], 1.0)]:
            fv.default_value = v; fv.keyframe_insert("default_value", frame=F(t))
        linearize(po)
        vis(o, [(0, DUR + 1)])
        vis(po, [(0, 1.45), (P.flap_poles[0], P.cover_off[0] + 0.3)])
        fpoles.append(po)
    return flaps, fpoles


# ------------------------------------------------------------------ sewing two hides (macro beat 7)
SEW_AT = np.array([0.9, -3.35, 0.0])          # on the ground in front of the lodge, camera side


def hide_outline(seed, w=2.1, h=1.5):
    rng = np.random.default_rng(seed)
    pts = []
    for i in range(48):
        a = 2 * math.pi * i / 48
        r = 1 + 0.06 * math.sin(3 * a + seed) + 0.04 * rng.normal()
        # leg tabs at the four diagonals (the hide's shape)
        r += 0.16 * max(0, math.cos(2 * (a - math.pi / 4))) ** 8
        pts.append((0.5 * w * r * math.cos(a), 0.5 * h * r * math.sin(a)))
    return pts


def flat_hide(name, seed, mat, cx):
    out = hide_outline(seed)
    vs = [(x + cx, y, 0.004) for x, y in out] + [(cx, 0, 0.004)]
    c = len(out)
    fs = [(i, (i + 1) % c, c) for i in range(c)]
    o = mesh_obj(name, vs, fs, mat)
    tipi.set_uv(o, [(0.07 + 0.018 * (x - cx), 0.17 + 0.03 * y) for x, y, z in vs])   # inside one hide panel: no fake seams
    md = o.modifiers.new("solid", 'SOLIDIFY'); md.thickness = 0.004; md.offset = 1
    md = o.modifiers.new("sub", 'SUBSURF'); md.levels = 1; md.render_levels = 2
    return o


def build_sewing():
    hm = tipi.hide_mat("loose_hide", cut=False, wrap=False)
    grp = bpy.data.objects.new("sewing", None); link(grp); grp.location = Vector(SEW_AT)
    hA = flat_hide("hide_A", 3, hm, -1.02); hB = flat_hide("hide_B", 8, hm, 1.02)
    hA.parent = grp; hB.parent = grp
    # edges pull together as the stitches tighten
    for o, sx in ((hA, -1), (hB, 1)):
        o.location = (sx * 0.06, 0, 0); o.keyframe_insert("location", frame=F(P.sew[0]))
        o.location = (0, 0, 0); o.keyframe_insert("location", frame=F(P.sew[1]))
    # bone awl: tapered point, moves on its own along the seam, dipping through at each stitch
    am, nt, out = new_mat("bone"); bs = node(nt, 'ShaderNodeBsdfPrincipled'); nt.links.new(bs.outputs[0], out.inputs[0])
    bs.inputs['Base Color'].default_value = (0.86, 0.80, 0.66, 1); bs.inputs['Roughness'].default_value = 0.45
    awl = tipi.pole_mesh("awl", am, length=0.2, rf=0.009, rt=0.0008, sides=10, segs=6); awl.parent = grp
    sm, nt, out = new_mat("sinew"); bs = node(nt, 'ShaderNodeBsdfPrincipled'); nt.links.new(bs.outputs[0], out.inputs[0])
    bs.inputs['Base Color'].default_value = (0.70, 0.60, 0.42, 1); bs.inputs['Roughness'].default_value = 0.6
    n_st = 9
    ys = np.linspace(-0.5, 0.5, n_st)
    t0, t1 = P.sew
    dt = (t1 - t0) / n_st
    stitches = []
    awl.rotation_mode = 'XYZ'
    for i, y in enumerate(ys):
        ta = t0 + i * dt
        # awl above, dips, comes up (eased); stitch appears when it comes up
        for tt, z in ((ta, 0.05), (ta + dt * 0.45, 0.005), (ta + dt * 0.8, 0.05)):
            awl.location = (0.0, y, z); awl.rotation_euler = (math.radians(200), math.radians(15), 0)
            awl.keyframe_insert("location", frame=F(tt)); awl.keyframe_insert("rotation_euler", frame=F(tt))
        st = tipi.pole_mesh(f"stitch_{i}", sm, length=0.09, rf=0.0035, rt=0.0035, sides=6, segs=1)
        st.parent = grp; st.location = (-0.045, y, 0.011); st.rotation_euler = (0, math.radians(90), 0)
        vis(st, [(ta + dt * 0.8, P.hide_lift[1])])
        stitches.append(st)
    vis(awl, [(t0 - 0.3, t1 + 0.2)])
    # sinew thread from the awl's eye to the last stitch (follows the awl)
    cu = bpy.data.curves.new("sinew", 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0012
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(1)
    for bp in sp.bezier_points:
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    th = bpy.data.objects.new("sinew", cu); link(th); cu.materials.append(sm); th.parent = grp
    hk = th.modifiers.new("hook", 'HOOK'); hk.object = awl
    vis(th, [(t0 - 0.3, t1 + 0.2)])
    # the sewn hides lift and travel to the lodge frame's back, then the cover wraps from there
    grp.rotation_mode = 'XYZ'
    a, b = P.hide_lift
    grp.keyframe_insert("location", frame=F(a)); grp.keyframe_insert("rotation_euler", frame=F(a))
    grp.location = (-1.6, 0.0, 2.2); grp.rotation_euler = (0, math.radians(-75), 0)
    grp.keyframe_insert("location", frame=F(b)); grp.keyframe_insert("rotation_euler", frame=F(b))
    for o in (hA, hB):
        vis(o, [(14.0, P.wrap[0])])
    return grp


# ------------------------------------------------------------------ fire ring, wood, fire, smoke
FIRE_AT = np.array([0.15, 0.0, 0.0])


def build_fire():
    objs = []
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(PH, "stone_01", "stone_01.gltf"))
    stone = [o for o in set(bpy.data.objects) - before if o.type == 'MESH'][0]
    rng = np.random.default_rng(5)
    for i in range(11):
        a = 2 * math.pi * i / 11
        s = stone if i == 0 else stone.copy()
        if i:
            s.data = stone.data; link(s)
        s.location = Vector(FIRE_AT) + Vector((0.42 * math.cos(a), 0.42 * math.sin(a), 0))
        s.rotation_euler = (0, 0, a + rng.normal(0, 0.4)); sc = 1.3 + rng.normal(0, 0.12)
        s.scale = (sc, sc * 1.1, sc); objs.append(s)
    # split firewood: short barked logs leaning into a small cone
    wm, nt, out = new_mat("firewood"); bs = node(nt, 'ShaderNodeBsdfPrincipled'); nt.links.new(bs.outputs[0], out.inputs[0])
    nz = node(nt, 'ShaderNodeTexNoise', (-400, 0)); nz.inputs['Scale'].default_value = 30
    cr = node(nt, 'ShaderNodeValToRGB', (-200, 0)); cr.color_ramp.elements[0].color = (0.05, 0.035, 0.025, 1)
    cr.color_ramp.elements[1].color = (0.32, 0.22, 0.13, 1)
    nt.links.new(nz.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.85
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.3
        lg = tipi.pole_mesh(f"log_{i}", wm, length=0.42, rf=0.035, rt=0.03, sides=10, segs=2)
        foot = Vector(FIRE_AT) + Vector((0.2 * math.cos(a), 0.2 * math.sin(a), 0.03))
        top = Vector(FIRE_AT) + Vector((0.04 * math.cos(a + 2), 0.04 * math.sin(a + 2), 0.30))
        lg.location = foot; lg.rotation_mode = 'QUATERNION'; lg.rotation_quaternion = quat_from_z(top - foot)
        objs.append(lg)
    # flames: emissive volume, grows when the fire catches by itself
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, location=Vector(FIRE_AT) + Vector((0, 0, 0.26)))
    fl = bpy.context.active_object; fl.name = "flames"; fl.scale = (1.0, 1.0, 1.9)
    fm, nt, out = new_mat("fire_volume")
    pv = node(nt, 'ShaderNodeVolumePrincipled', (200, 0)); nt.links.new(pv.outputs[0], out.inputs['Volume'])
    pv.inputs['Density'].default_value = 0.0
    tc = node(nt, 'ShaderNodeTexCoord', (-900, 0))
    mp = node(nt, 'ShaderNodeMapping', (-700, 0)); nt.links.new(tc.outputs['Object'], mp.inputs[0])
    nz = node(nt, 'ShaderNodeTexNoise', (-500, 0), noise_dimensions='4D'); nz.inputs['Scale'].default_value = 3.5
    nz.inputs['Detail'].default_value = 6; nt.links.new(mp.outputs[0], nz.inputs['Vector'])
    nz.inputs['W'].default_value = 0; nz.inputs['W'].keyframe_insert("default_value", frame=1)
    nz.inputs['W'].default_value = DUR * 2.2; nz.inputs['W'].keyframe_insert("default_value", frame=NF)
    mp.inputs['Location'].default_value = (0, 0, 0); mp.inputs['Location'].keyframe_insert("default_value", frame=1)
    mp.inputs['Location'].default_value = (0, 0, -DUR * 1.4); mp.inputs['Location'].keyframe_insert("default_value", frame=NF)
    sep = node(nt, 'ShaderNodeSeparateXYZ', (-700, -250)); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    hgt = node(nt, 'ShaderNodeMapRange', (-500, -250)); hgt.inputs['From Min'].default_value = -1; hgt.inputs['From Max'].default_value = 1
    hgt.inputs['To Min'].default_value = 1.0; hgt.inputs['To Max'].default_value = 0.0
    nt.links.new(sep.outputs[2], hgt.inputs[0])
    mul = node(nt, 'ShaderNodeMath', (-300, -100), operation='MULTIPLY'); nt.links.new(nz.outputs[0], mul.inputs[0]); nt.links.new(hgt.outputs[0], mul.inputs[1])
    th = node(nt, 'ShaderNodeMapRange', (-100, -100)); th.inputs['From Min'].default_value = 0.22; th.inputs['From Max'].default_value = 0.5
    nt.links.new(mul.outputs[0], th.inputs[0])
    bb = node(nt, 'ShaderNodeValToRGB', (0, 150)); bb.color_ramp.elements[0].color = (0.9, 0.18, 0.02, 1)
    bb.color_ramp.elements[1].color = (1.0, 0.75, 0.3, 1); nt.links.new(th.outputs[0], bb.inputs[0])
    nt.links.new(bb.outputs[0], pv.inputs['Emission Color'])
    gain = node(nt, 'ShaderNodeMath', (100, -150), operation='MULTIPLY'); gain.name = 'fire_gain'
    gain.inputs[1].default_value = 0.0; nt.links.new(th.outputs[0], gain.inputs[0])
    nt.links.new(gain.outputs[0], pv.inputs['Emission Strength'])
    for t, v in [(0, 9.0), (1.1, 9.0), (1.4, 0.0), (P.fire - 0.1, 0.0), (P.fire + 0.6, 45.0), (P.cover_off[0], 45.0), (P.cover_off[1], 0.0)]:
        gain.inputs[1].default_value = v; gain.inputs[1].keyframe_insert("default_value", frame=F(t))
    fl.data.materials.append(fm)
    light = bpy.data.objects.new("fire_light", bpy.data.lights.new("fire_light", 'POINT')); link(light)
    light.location = Vector(FIRE_AT) + Vector((0, 0, 0.45)); light.data.color = (1.0, 0.55, 0.22); light.data.shadow_soft_size = 0.25
    for t, v in [(0, 0.0), (P.fire - 0.1, 0.0), (P.fire + 0.6, 260.0), (P.cover_off[0], 260.0), (P.cover_off[1], 0.0)]:
        light.data.energy = v; light.data.keyframe_insert("energy", frame=F(t))
    for o in objs:
        vis(o, [(19.3, DUR + 1)])
    return objs, fl, light


def volume_mat(name, color=(0.55, 0.55, 0.56)):
    m, nt, out = new_mat(name)
    pv = node(nt, 'ShaderNodeVolumePrincipled', (300, 0)); nt.links.new(pv.outputs[0], out.inputs['Volume'])
    pv.inputs['Color'].default_value = color + (1,)
    tc = node(nt, 'ShaderNodeTexCoord', (-1000, 0))
    mp = node(nt, 'ShaderNodeMapping', (-800, 0)); nt.links.new(tc.outputs['Object'], mp.inputs[0]); mp.name = 'drift'
    nz = node(nt, 'ShaderNodeTexNoise', (-600, 0), noise_dimensions='4D'); nz.inputs['Scale'].default_value = 1.6
    nz.inputs['Detail'].default_value = 4; nt.links.new(mp.outputs[0], nz.inputs['Vector']); nz.name = 'nz'
    nz.inputs['W'].default_value = 0; nz.inputs['W'].keyframe_insert("default_value", frame=1)
    nz.inputs['W'].default_value = DUR * 0.6; nz.inputs['W'].keyframe_insert("default_value", frame=NF)
    th = node(nt, 'ShaderNodeMapRange', (-400, 0)); th.inputs['From Min'].default_value = 0.3; th.inputs['From Max'].default_value = 0.7
    th.inputs['To Min'].default_value = 0.35
    nt.links.new(nz.outputs[0], th.inputs[0])
    sep = node(nt, 'ShaderNodeSeparateXYZ', (-800, -300)); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    hz = node(nt, 'ShaderNodeMapRange', (-600, -300)); hz.name = 'height'
    nt.links.new(sep.outputs[2], hz.inputs[0])
    mul0 = node(nt, 'ShaderNodeMath', (-300, -100), operation='MULTIPLY'); nt.links.new(th.outputs[0], mul0.inputs[0]); nt.links.new(hz.outputs[0], mul0.inputs[1])
    # soft round edge: density fades out toward the volume's side wall (no visible slab edges)
    xy = node(nt, 'ShaderNodeVectorMath', (-700, -450), operation='MULTIPLY'); xy.inputs[1].default_value = (1, 1, 0)
    nt.links.new(tc.outputs['Object'], xy.inputs[0])
    ln = node(nt, 'ShaderNodeVectorMath', (-550, -450), operation='LENGTH'); nt.links.new(xy.outputs[0], ln.inputs[0])
    rf = node(nt, 'ShaderNodeMapRange', (-400, -450)); rf.name = 'radial'
    rf.inputs['From Min'].default_value = 0.1; rf.inputs['From Max'].default_value = 0.5
    rf.inputs['To Min'].default_value = 1.0; rf.inputs['To Max'].default_value = 0.0
    nt.links.new(ln.outputs['Value'], rf.inputs[0])
    mul = node(nt, 'ShaderNodeMath', (-200, -100), operation='MULTIPLY'); nt.links.new(mul0.outputs[0], mul.inputs[0]); nt.links.new(rf.outputs[0], mul.inputs[1])
    g = node(nt, 'ShaderNodeMath', (0, -100), operation='MULTIPLY'); g.name = 'density'; g.inputs[1].default_value = 0.0
    nt.links.new(mul.outputs[0], g.inputs[0])
    geo = node(nt, 'ShaderNodeNewGeometry', (-600, -550)); sp = node(nt, 'ShaderNodeSeparateXYZ', (-400, -550))
    nt.links.new(geo.outputs['Position'], sp.inputs[0])
    cv = node(nt, 'ShaderNodeValue', (-400, -700)); cv.name = 'cut_y'; cv.outputs[0].default_value = -50
    gt = node(nt, 'ShaderNodeMath', (-200, -550), operation='GREATER_THAN'); nt.links.new(sp.outputs[1], gt.inputs[0]); nt.links.new(cv.outputs[0], gt.inputs[1])
    g2 = node(nt, 'ShaderNodeMath', (150, -200), operation='MULTIPLY'); nt.links.new(g.outputs[0], g2.inputs[0]); nt.links.new(gt.outputs[0], g2.inputs[1])
    nt.links.new(g2.outputs[0], pv.inputs['Density'])
    return m


def build_smoke():
    """inside smoke (fills the cone), and the column leaving the smoke hole outside"""
    # inner cone volume just inside the liner/poles
    n = 48; ring = []
    vs = [(FIRE_AT[0] * 0, 0, 4.2)]
    for k in range(n):
        a = 2 * math.pi * k / n
        vs.append((2.05 * math.cos(a), 2.05 * math.sin(a), 0.25))
    fs = [(0, 1 + (k + 1) % n, 1 + k) for k in range(n)] + [tuple(range(1, n + 1))[::-1]]
    inner = mesh_obj("smoke_inside", vs, fs, volume_mat("smoke_in"), smooth=False)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(inner.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(inner.data); bm.free()
    m = inner.data.materials[0]; nt = m.node_tree
    hz = nt.nodes['height']; hz.inputs['From Min'].default_value = 0.4; hz.inputs['From Max'].default_value = 2.6
    hz.inputs['To Min'].default_value = 0.0; hz.inputs['To Max'].default_value = 1.0
    hz.name = 'height'
    nt.nodes['radial'].inputs['From Min'].default_value = 1.0; nt.nodes['radial'].inputs['From Max'].default_value = 2.1
    # 'fill line': density only below/above a keyed level -> smoke fills down from the top
    d = nt.nodes['density'].inputs[1]
    for t, v in [(0, 0.0), (P.smoke_fill[0], 0.0), (P.smoke_fill[1], 9.0), (P.steer[0], 9.0), (P.steer[1] + 0.8, 4.0),
                 (P.cold[1], 7.0), (P.flow_up[0], 6.5), (P.faster, 3.0), (P.faster + 1.0, 0.6), (P.cover_off[0], 0.5), (P.cover_off[0] + 0.4, 0.0)]:
        d.default_value = v; d.keyframe_insert("default_value", frame=F(t))
    # cold air swirling the smoke down at 'bottom': lower the height ramp start
    for t, v in [(0, 0.4), (P.cold[0], 0.4), (P.cold[1], -1.2), (P.liner[1], -1.2), (P.flow_up[0] + 1.0, 0.6)]:
        hz.inputs['From Min'].default_value = v; hz.inputs['From Min'].keyframe_insert("default_value", frame=F(t))
    cut_keys([m], cut_pairs())
    # column above the smoke hole
    bpy.ops.mesh.primitive_cylinder_add(radius=0.55, depth=4.0, location=(-0.1, 0, H + 1.9))
    col = bpy.context.active_object; col.name = "smoke_column"
    col.data.materials.append(volume_mat("smoke_out", (0.62, 0.62, 0.64)))
    m2 = col.data.materials[0]; nt2 = m2.node_tree
    hz2 = nt2.nodes['height']; hz2.inputs['From Min'].default_value = 1.9; hz2.inputs['From Max'].default_value = -2.0
    dr = nt2.nodes['drift']
    dr.inputs['Location'].default_value = (0, 0, 0); dr.inputs['Location'].keyframe_insert("default_value", frame=1)
    dr.inputs['Location'].default_value = (0, 0, -DUR * 0.9); dr.inputs['Location'].keyframe_insert("default_value", frame=NF)
    d2 = nt2.nodes['density'].inputs[1]
    for t, v in [(0, 2.0), (1.1, 2.0), (1.4, 0.0), (P.hole, 0.0), (P.hole + 0.4, 0.8), (P.steer[0], 0.8), (P.steer[1], 3.0),
                 (P.faster, 3.0), (P.faster + 0.6, 5.5), (P.cover_off[0], 5.5), (P.cover_off[0] + 0.4, 0.0)]:
        d2.default_value = v; d2.keyframe_insert("default_value", frame=F(t))
    # the column leans with the west wind
    col.rotation_euler = (0, 0, 0); col.keyframe_insert("rotation_euler", frame=F(P.wind_w[0]))
    col.rotation_euler = (0, math.radians(14), 0); col.keyframe_insert("rotation_euler", frame=F(P.wind_w[0] + 0.8))
    col.keyframe_insert("rotation_euler", frame=F(P.tilt[1]))
    col.rotation_euler = (0, math.radians(4), 0); col.keyframe_insert("rotation_euler", frame=F(P.tilt[1] + 1.0))
    return inner, col


# ------------------------------------------------------------------ air streaks
def streak_mat(name, rgb, strength=1.6):
    m, nt, out = new_mat(name)
    em = node(nt, 'ShaderNodeEmission'); em.inputs['Color'].default_value = rgb + (1,); em.inputs['Strength'].default_value = strength
    tr = node(nt, 'ShaderNodeBsdfTransparent'); ms = node(nt, 'ShaderNodeMixShader')
    ms.inputs[0].default_value = 0.55
    nt.links.new(tr.outputs[0], ms.inputs[1]); nt.links.new(em.outputs[0], ms.inputs[2]); nt.links.new(ms.outputs[0], out.inputs[0])
    m.blend_method = 'HASHED'
    return m


def streak(name, pts, t0, dur, mat, width=0.012, seg=0.28):
    """a thin glowing line that travels along the path `pts` (a short visible piece slides along it)"""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = width; cu.bevel_resolution = 2
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = Vector(p); bp.handle_left_type = bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new(name, cu); link(o); cu.materials.append(mat)
    cu.use_map_taper = False
    for f, (a, b) in ((F(t0), (0.0, 0.0)), (F(t0 + dur * 0.25), (0.0, seg)), (F(t0 + dur * 0.75), (1 - seg, 1.0)), (F(t0 + dur), (1.0, 1.0))):
        cu.bevel_factor_start, cu.bevel_factor_end = a, b
        cu.keyframe_insert("bevel_factor_start", frame=f); cu.keyframe_insert("bevel_factor_end", frame=f)
    vis(o, [(t0, t0 + dur)])
    return o


def build_streaks():
    wm = streak_mat("wind_white", (1.0, 0.97, 0.9), 0.9)
    cm = streak_mat("cold_blue", (0.08, 0.35, 1.0), 0.9)
    rng = np.random.default_rng(11)
    out = []
    # 'wind' 6.5 (the gust that toppled the poles) + beat 6 'howls through the gaps' + beat 13 west wind
    for tw, n, zr in ((5.45, 6, (0.4, 3.0)), (12.4, 14, (0.6, 4.2)), (37.6, 16, (0.4, 5.0))):
        for i in range(n):
            t0 = tw + i * (2.2 / n) + rng.uniform(0, 0.15)
            z = rng.uniform(*zr); y = rng.uniform(-1.2, 1.5)
            wob = rng.uniform(0.1, 0.3)
            pts = [(x, y + wob * math.sin(x * 0.9 + i), z + 0.25 * math.sin(x * 0.6 + i)) for x in np.linspace(-7, 7, 7)]
            if tw > 30:      # pushed over the lodge's back
                pts = [(x, y, z + (0.9 if abs(x) < 2.5 else 0) * (1 - abs(x) / 2.5) * (1 if z > 1 else 0)) for x, y, z in pts]
            out.append(streak(f"wind_{tw}_{i}", pts, t0, rng.uniform(0.9, 1.3), wm, width=0.0035, seg=0.16))
    # cold air: rushes in under the cover's bottom edge, then swirls the smoke down (beat 11)
    for i in range(8):
        a = math.radians(rng.uniform(150, 330)); t0 = P.cold[0] + i * 0.15
        r0, r1 = 3.4, 1.0
        pts = [(r0 * math.cos(a), r0 * math.sin(a), 0.07), (2.45 * math.cos(a), 2.45 * math.sin(a), 0.07),
               (1.7 * math.cos(a), 1.7 * math.sin(a), 0.2), (r1 * math.cos(a + 0.5), r1 * math.sin(a + 0.5), 0.6),
               (0.6 * math.cos(a + 1.4), 0.6 * math.sin(a + 1.4), 1.2), (0.9 * math.cos(a + 2.2), 0.9 * math.sin(a + 2.2), 0.6)]
        out.append(streak(f"cold_in_{i}", pts, t0, 1.4, cm, width=0.006, seg=0.25))
    # beat 12: cold air flows UP between the two walls (cover and liner) and out of the top, pulling smoke
    for k in range(16):
        a = math.radians(100 + 160 * k / 15); t0 = P.flow_up[0] + (k % 8) * 0.3 + (0.0 if k < 8 else 1.6)
        rr = lambda z: (R - 0.05) * (1 - z / H)
        pts = [(3.2 * math.cos(a), 3.2 * math.sin(a), 0.06), ((R + 0.05) * math.cos(a), (R + 0.05) * math.sin(a), 0.06)]
        for z in (0.35, 0.9, 1.5):
            pts.append((rr(z) * math.cos(a), rr(z) * math.sin(a), z))
        for z in (2.4, 3.4, 4.3, 5.2):
            r = max(rr(z) * 0.7, 0.15)
            pts.append((r * math.cos(a), r * math.sin(a), z))
        dur = 1.6 if t0 < P.faster else 1.0
        out.append(streak(f"cold_up_{k}", pts, t0, dur, cm, width=0.006, seg=0.22))
    return out

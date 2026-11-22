"""Characters: Jesse (Cool Man), firefighters + police (Mr Man Walking)."""
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector, Matrix, Euler
from lib import *
import scene_utils as su
import mocap

COOL = os.path.join(ASSETS, "characters/cool_man/scene.gltf")
MR = os.path.join(ASSETS, "characters/mr_man_walking/scene.gltf")

class Char: pass

def load(path, name, height):
    root, arm, meshes = su.import_character(path, height, (0, 0, 0), name=name)
    c = Char(); c.root, c.arm, c.meshes, c.name = root, arm, meshes, name
    for o in meshes:   # every copy gets its own materials
        for s in o.material_slots:
            if s.material: s.material = s.material.copy()
    c.by = {o.material_slots[0].material.name.split(".")[0]: o for o in meshes if o.material_slots}
    c.bones = {}
    for b in arm.pose.bones:
        n = b.name.split(":")[-1]; parts = n.rsplit("_", 1)
        if len(parts) == 2 and parts[1].isdigit(): n = parts[0]
        c.bones.setdefault(n, b)
    c.limits = add_joint_limits(c)
    return c

def bone_head(c, n): return c.arm.matrix_world @ c.bones[n].head
def bone_tail(c, n): return c.arm.matrix_world @ c.bones[n].tail

def _socket_src(m):
    nt = m.node_tree; p = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    s = p.inputs["Base Color"]; return nt, p, (s.links[0].from_socket if s.links else None), tuple(s.default_value)

def tint(o, mult, rough=None):
    for s in o.material_slots:
        nt, p, src, d = _socket_src(s.material)
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
        if src: nt.links.new(src, mx.inputs[6])
        else: mx.inputs[6].default_value = d
        mx.inputs[7].default_value = (*mult, 1); nt.links.new(mx.outputs[2], p.inputs["Base Color"])
        if rough is not None:
            if p.inputs["Roughness"].links: nt.links.remove(p.inputs["Roughness"].links[0])
            p.inputs["Roughness"].default_value = rough

def paint(o, fn, name="paint"):
    """fn(rest world co) -> (r,g,b,a); a = how much the flat colour replaces the texture."""
    me = o.data; mw = o.matrix_world
    at = me.color_attributes.new(name, 'FLOAT_COLOR', 'POINT')
    for v in me.vertices: at.data[v.index].color = fn(mw @ v.co)
    for s in o.material_slots:
        nt, p, src, d = _socket_src(s.material)
        ca = nt.nodes.new("ShaderNodeVertexColor"); ca.layer_name = name
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'
        nt.links.new(ca.outputs["Alpha"], mx.inputs[0])
        if src: nt.links.new(src, mx.inputs[6])
        else: mx.inputs[6].default_value = d
        nt.links.new(ca.outputs["Color"], mx.inputs[7]); nt.links.new(mx.outputs[2], p.inputs["Base Color"])

def stripes(o, base, band, mid, zs, sleeve_x=None, hw=0.034):
    """Turnout gear: flat tan cloth with crisp reflective bands (yellow-silver-yellow), from rest positions."""
    me = o.data; mw = o.matrix_world
    at = me.attributes.new("restp", 'FLOAT_VECTOR', 'POINT')
    for v in me.vertices: at.data[v.index].vector = mw @ v.co
    for sl in o.material_slots:
        nt, p, src, d = _socket_src(sl.material); N = nt.nodes.new; L = nt.links.new
        a = N("ShaderNodeAttribute"); a.attribute_name = "restp"; sep = N("ShaderNodeSeparateXYZ"); L(a.outputs["Vector"], sep.inputs[0])
        def m(op, x, y):
            n = N("ShaderNodeMath"); n.operation = op
            for i, val in enumerate((x, y)):
                if isinstance(val, (int, float)): n.inputs[i].default_value = val
                else: L(val, n.inputs[i])
            return n.outputs[0]
        def dist_band(coord, c0):
            return m('ABSOLUTE', m('SUBTRACT', coord, c0), 0)
        dmin = None
        for z in zs:
            dd = dist_band(sep.outputs[2], z); dmin = dd if dmin is None else m('MINIMUM', dmin, dd)
        if sleeve_x:
            ax = m('ABSOLUTE', sep.outputs[0], 0); dd = dist_band(ax, sleeve_x); dmin = m('MINIMUM', dmin, dd)
        outer = m('LESS_THAN', dmin, hw); inner = m('LESS_THAN', dmin, hw * 0.38)
        c1 = N("ShaderNodeMix"); c1.data_type = 'RGBA'; c1.inputs[6].default_value = (*base, 1); c1.inputs[7].default_value = (*band, 1); L(outer, c1.inputs[0])
        c2 = N("ShaderNodeMix"); c2.data_type = 'RGBA'; L(c1.outputs[2], c2.inputs[6]); c2.inputs[7].default_value = (*mid, 1); L(inner, c2.inputs[0])
        # keep the cloth folds from the original texture's shading
        tx = N("ShaderNodeMix"); tx.data_type = 'RGBA'; tx.blend_type = 'MULTIPLY'; tx.inputs[0].default_value = 0.35
        L(c2.outputs[2], tx.inputs[6])
        if src: L(src, tx.inputs[7])
        else: tx.inputs[7].default_value = d
        bw = N("ShaderNodeMix"); bw.data_type = 'RGBA'; L(c2.outputs[2], bw.inputs[6]); L(tx.outputs[2], bw.inputs[7]); bw.inputs[0].default_value = 0.5
        L(bw.outputs[2], p.inputs["Base Color"])
        # reflective bands: a little sheen/emission so they pop under the truck lights
        L(m('MULTIPLY', outer, 0.15), p.inputs["Emission Strength"]); p.inputs["Emission Color"].default_value = (*band, 1)

def soot_layer(c, amount_attr="sootamt"):
    """Soot: a dark grimy layer on face/clothes driven by an object property (keyframable 0..1)."""
    for o in c.meshes:
        o["soot"] = 0.0
        for s in o.material_slots:
            nt, p, src, d = _socket_src(s.material)
            if p.inputs["Base Color"].links: src = p.inputs["Base Color"].links[0].from_socket
            at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_type = 'OBJECT'; at.attribute_name = '["soot"]'
            nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 18; nz.inputs["Detail"].default_value = 8
            tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
            ramp = nt.nodes.new("ShaderNodeMapRange"); ramp.inputs["From Min"].default_value = 0.35; ramp.inputs["From Max"].default_value = 0.65
            nt.links.new(nz.outputs["Fac"], ramp.inputs["Value"])
            mul = nt.nodes.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'
            nt.links.new(at.outputs["Fac"], mul.inputs[0]); nt.links.new(ramp.outputs[0], mul.inputs[1])
            mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'
            nt.links.new(mul.outputs[0], mx.inputs[0])
            if src: nt.links.new(src, mx.inputs[6])
            else: mx.inputs[6].default_value = d
            mx.inputs[7].default_value = (0.02, 0.018, 0.016, 1)
            nt.links.new(mx.outputs[2], p.inputs["Base Color"])

def hide(c, keys):
    for k in keys:
        if k in c.by: c.by[k].hide_render = True; c.by[k].hide_viewport = True

def belly(c, amount=0.05):
    """Gently bigger belly: same smooth displacement on every layer (skin, shirt, coat, trousers) as a shape key."""
    hip = bone_head(c, "Hips"); sp = bone_head(c, "Spine1"); ch = bone_head(c, "Spine2")
    zc = hip.z + 0.55 * (ch.z - hip.z); zr = 0.62 * (ch.z - hip.z) + 0.05
    for o in c.meshes:
        me = o.data; mw = o.matrix_world; mi = mw.inverted()
        if not me.shape_keys: o.shape_key_add(name="Basis")
        k = o.shape_key_add(name="belly"); k.value = 1.0
        for v in me.vertices:
            p = mw @ v.co
            dz = (p.z - zc) / zr
            if abs(dz) >= 1: continue
            front = max(0.0, min(1.0, (hip.y - p.y) / 0.12 + 0.35))
            sx = max(0.0, 1 - (abs(p.x - hip.x) / 0.21) ** 2)
            w = (1 - dz * dz) ** 2 * front * sx
            if w <= 0: continue
            off = Vector((0, -amount * w, -0.012 * w * max(0, -dz)))
            off.x = (p.x - hip.x) * 0.10 * w
            k.data[v.index].co = mi @ (p + off)

def make_jesse():
    c = load(COOL, "Jesse", 1.78)
    hide(c, ["Wolf3D_Glasses"])
    tint(c.by["Wolf3D_Outfit_Top"], (0.23, 0.24, 0.28), rough=0.85)    # dark hoodie jacket
    paint(c.by["Wolf3D_Outfit_Bottom"], lambda p: (*lin((0.24, 0.36, 0.58)), 0.72))  # jeans
    # sneakers: light grey uppers, dark soles
    paint(c.by["Wolf3D_Outfit_Footwear"], lambda p: (*lin((0.78, 0.78, 0.80)), 0.85) if p.z > 0.035 else (0.02, 0.02, 0.02, 0.9))
    # stubble on the jaw + upper lip
    hd = bone_head(c, "Head")
    def stub(p):
        if p.z < hd.z + 0.065 and p.z > hd.z - 0.06 and p.y < hd.y - 0.02:
            return (*lin((0.16, 0.13, 0.11)), 0.6)
        return (0, 0, 0, 0)
    paint(c.by["Wolf3D_Skin"], stub, "stubble")
    belly(c, 0.085)
    soot_layer(c)
    return c

def make_mr(role, name):
    c = load(MR, name, 1.80 if role != "ff2" else 1.83)
    if role.startswith("ff"):
        tan = lin((0.55, 0.47, 0.30)); refl = lin((0.92, 0.85, 0.20)); silver = lin((0.85, 0.86, 0.88))
        hip = bone_head(c, "Hips"); ch = bone_head(c, "Spine2"); sh = bone_head(c, "LeftArm")
        stripes(c.by["Topmat"], tan, refl, silver, zs=[ch.z - 0.02, hip.z + 0.03], sleeve_x=abs(sh.x) + 0.36)
        stripes(c.by["Bottommat"], tan, refl, silver, zs=[0.30], sleeve_x=None)
        tint(c.by["Shoesmat"], (0.4, 0.4, 0.4))
        helmet(c, name, black=(role == "ff2"))
        if role == "ff2":
            hide(c, ["Eyewearmat", "Moustachemat", "Beardmat"])
            for k in ("Bodymat_1", "Bodymat", "Bodymat_0"):
                if k in c.by: tint(c.by[k], (0.55, 0.40, 0.30))
        else:
            hide(c, ["Eyewearmat"])
    else:
        navy = lin((0.06, 0.08, 0.17)); navy2 = lin((0.07, 0.08, 0.15))
        paint(c.by["Topmat"], lambda p: (*navy, 1)); paint(c.by["Bottommat"], lambda p: (*navy2, 1))
        tint(c.by["Shoesmat"], (0.3, 0.3, 0.3))
        ch = bone_head(c, "Spine2")
        badge = box(name + "_badge", (0.045, 0.006, 0.055), (0.09, 0, ch.z + 0.03), mat("Badge", (0.85, 0.68, 0.25), 0.25, 1.0), bevel=0.004)
        on_surface(c, badge, c.by["Topmat"]); attach(c, badge, "Spine2")
        police_cap(c, name)
        if role == "cop1": hide(c, ["Eyewearmat", "Beardmat"])
        else:
            hide(c, ["Eyewearmat", "Moustachemat", "Beardmat"])
            for k in ("Bodymat_1", "Bodymat", "Bodymat_0"):
                if k in c.by: tint(c.by[k], (0.62, 0.46, 0.36))
    for k in ("Topmat", "Bottommat"):
        for s in c.by[k].material_slots:
            nt, p, src, d = _socket_src(s.material)
            if p.inputs["Roughness"].links: nt.links.remove(p.inputs["Roughness"].links[0])
            p.inputs["Roughness"].default_value = 0.85
    return c

def attach(c, obj, bone):
    pb = c.bones[bone]; bpy.context.view_layer.update(); mw = obj.matrix_world.copy()
    obj.parent = c.arm; obj.parent_type = 'BONE'; obj.parent_bone = pb.name
    bpy.context.view_layer.update(); obj.matrix_world = mw

def on_surface(c, obj, mesh):
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    me = mesh.evaluated_get(dg); mi = me.matrix_world.inverted()
    o = Vector((obj.location.x, -1.0, obj.location.z))
    hit, loc, nor, idx = me.ray_cast(mi @ o, (mi.to_3x3() @ Vector((0, 1, 0))).normalized())
    if hit: obj.location.y = (me.matrix_world @ loc).y - obj.dimensions.y / 2 - 0.002

def head_top(c):
    dg = bpy.context.evaluated_depsgraph_get(); hd = bone_head(c, "Head")
    pts = []
    for o in c.meshes:
        if o.hide_render: continue
        e = o.evaluated_get(dg); me = e.to_mesh()
        for v in me.vertices:
            p = e.matrix_world @ v.co
            if abs(p.x - hd.x) < 0.12 and abs(p.y - hd.y) < 0.14 and p.z > hd.z: pts.append(p.z)
        e.to_mesh_clear()
    return max(pts)

def helmet(c, name, black=False):
    """Traditional firefighter helmet: domed shell, long rear brim, front shield."""
    hd = bone_head(c, "Head"); top = head_top(c)
    col = (0.04, 0.04, 0.045) if black else (0.95, 0.75, 0.10)
    shell_m = mat(name + "_Helmet", col, 0.25)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=1.0)
    for v in list(bm.verts):
        if v.co.z < -0.05: bm.verts.remove(v)
    for v in bm.verts: v.co = Vector((v.co.x * 0.122, v.co.y * 0.145, v.co.z * 0.16))
    shell = mesh_obj(name + "_helmet", bm, [shell_m]); smooth_shade(shell)
    sol = shell.modifiers.new("s", 'SOLIDIFY'); sol.thickness = 0.006
    shell.location = (hd.x, hd.y + 0.008, top - 0.125)
    # brim: flat ring, longer at the back, slightly drooped
    bm = bmesh.new(); n = 40; inner = []; outer = []
    for i in range(n):
        a = 2 * math.pi * i / n; ry = 0.15 if math.sin(a) < 0 else 0.15
        inner.append(bm.verts.new((math.cos(a) * 0.12, math.sin(a) * 0.143, 0)))
        back = max(0.0, math.sin(a))   # +y = back of head
        fr = max(0.0, -math.sin(a))
        outer.append(bm.verts.new((math.cos(a) * 0.15, math.sin(a) * (0.16 + 0.10 * back - 0.01 * fr), -0.015 - 0.035 * back)))
    for i in range(n): bm.faces.new((inner[i], inner[(i + 1) % n], outer[(i + 1) % n], outer[i]))
    brim = mesh_obj(name + "_brim", bm, [shell_m]); smooth_shade(brim)
    s2 = brim.modifiers.new("s", 'SOLIDIFY'); s2.thickness = 0.008
    brim.location = shell.location + Vector((0, 0, 0.004))
    front = box(name + "_shield", (0.07, 0.01, 0.08), shell.location + Vector((0, -0.152, 0.075)), mat(name + "_shieldm", (0.55, 0.08, 0.06) if not black else (0.85, 0.85, 0.82), 0.4), bevel=0.008)
    front.rotation_euler = (math.radians(-15), 0, 0)
    for o in (shell, brim, front): attach(c, o, "Head")
    c.hat = [shell, brim, front]

def police_cap(c, name):
    hd = bone_head(c, "Head"); top = head_top(c)
    navy = mat("CapNavy", (0.05, 0.06, 0.13), 0.6); black = mat("CapBrim", (0.01, 0.01, 0.01), 0.25)
    band = cyl(name + "_capband", 0.112, 0.06, (hd.x, hd.y - 0.005, top - 0.05), navy, 32)
    band.scale = (1.0, 1.15, 1.0)
    crown = cyl(name + "_capcrown", 0.135, 0.035, (hd.x, hd.y - 0.012, top - 0.005), navy, 32, r2=0.128)
    crown.scale = (1.0, 1.13, 1.0); crown.rotation_euler = (math.radians(-6), 0, 0)
    visor = cyl(name + "_visor", 0.09, 0.008, (hd.x, hd.y - 0.115, top - 0.078), black, 32)
    visor.scale = (1.0, 0.65, 1.0); visor.rotation_euler = (math.radians(-14), 0, 0)
    badge = box(name + "_capbadge", (0.028, 0.005, 0.032), (hd.x, hd.y - 0.142, top - 0.04), mat("CapBadge", (0.85, 0.68, 0.25), 0.25, 1.0), bevel=0.003)
    for o in (band, crown, visor, badge): smooth_shade(o); attach(c, o, "Head")
    c.hat = [band, crown, visor, badge]

def fit_hat(c, hat, tilt=(-8, 0, 200)):
    """Size + seat the Santa hat on the head: the fur band sits at the hairline around the hair, nothing pokes through."""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    hd = bone_head(c, "Head"); top = head_top(c)
    zb = top - 0.072
    pts = []
    for o in c.meshes:
        if o.hide_render: continue
        e = o.evaluated_get(dg); me = e.to_mesh()
        for v in me.vertices:
            p = e.matrix_world @ v.co
            if abs(p.z - zb) < 0.02 and abs(p.x - hd.x) < 0.16 and abs(p.y - hd.y) < 0.18: pts.append(p)
        e.to_mesh_clear()
    cx = sum(p.x for p in pts) / len(pts); cy = sum(p.y for p in pts) / len(pts)
    rx = max(abs(p.x - cx) for p in pts); ry = max(abs(p.y - cy) for p in pts)
    s = min(0.86, max(rx / 0.118, ry / (0.118 * 1.08)))
    hat.scale = (s, s, s)
    hat.location = (cx, cy, zb + 0.005)
    hat.rotation_euler = tuple(math.radians(a) for a in tilt)
    attach(c, hat, "Head")
    return hat

def add_joint_limits(c):
    """Limit Rotation on knees and elbows (CLAUDE.md 10.2): they bend one way only, at most 5 deg past straight.
    The hinge axis and its bend direction are found by test-bending each joint in the rest pose."""
    import math
    arm = c.arm; mw = arm.matrix_world
    for b in arm.pose.bones: b.rotation_mode = 'QUATERNION'
    def endpoint(name):
        bpy.context.view_layer.update(); pb = c.bones[name]
        return mw @ pb.tail
    out = {}
    for side in ("Left", "Right"):
        for joint, child_dir in (("Leg", Vector((0, 1, 0))), ("ForeArm", Vector((0, -1, 0)))):
            name = side + joint
            if name not in c.bones: continue
            pb = c.bones[name]
            base = endpoint(name); best = None
            for ax in range(3):
                if ax == 1: continue                     # Y = twist
                for sgn in (1, -1):
                    e = [0, 0, 0]; e[ax] = math.radians(30 * sgn)
                    pb.rotation_quaternion = Euler(e).to_quaternion()
                    d = (endpoint(name) - base).dot(child_dir)
                    pb.rotation_quaternion = (1, 0, 0, 0)
                    if best is None or d > best[0]: best = (d, ax, sgn)
            d, ax, sgn = best
            k = pb.constraints.new('LIMIT_ROTATION'); k.owner_space = 'LOCAL'; k.name = "joint_limit"
            lo, hi = (math.radians(-5), math.radians(145 if joint == "ForeArm" else 140))
            if sgn < 0: lo, hi = -hi, -lo
            if ax == 0: k.use_limit_x = True; k.min_x, k.max_x = lo, hi
            else: k.use_limit_z = True; k.min_z, k.max_z = lo, hi
            out[name] = ("XYZ"[ax], sgn)
    bpy.context.view_layer.update()
    return out

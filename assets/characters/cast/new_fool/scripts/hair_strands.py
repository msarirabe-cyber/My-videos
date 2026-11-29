"""Real strand hair over the MakeHuman 'short02' hair shell (independent review: the shell alone read as a solid
'leather helmet'). ~120k Cycles hair curves, combed along the shell: quiff up and a little back at the front, back over
the crown, down and back on the sides/nape. The shell stays underneath as the dark base (no scalp shows through).
Strands are parented to the Head bone (Cycles only; the shell still renders in EEVEE/solid).
    import hair_strands; hair_strands.build(rig)"""
import bpy, random
import numpy as np
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree


def _bvh_eval(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    V, F, off = [], [], 0
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles()
        V += [e.matrix_world @ v.co for v in me.vertices]
        F += [tuple(i + off for i in t.vertices) for t in me.loop_triangles]
        off += len(me.vertices); e.to_mesh_clear()
    return V, F


def build(rig, count=120000, seg=8, base_rgb=(0.035, 0.016, 0.007), melanin=0.78, redness=0.42, seed=5):
    old = bpy.data.objects.get("NewFool.hairstrands")
    if old:
        bpy.data.objects.remove(old)
    shell = [o for o in bpy.data.objects if o.parent == rig and o.name.endswith("short02")][0]
    body = bpy.data.objects["NewFool"]
    pp = rig.data.pose_position; rig.data.pose_position = 'REST'
    bpy.context.view_layer.update()
    HV, HF = _bvh_eval([shell])
    BV, BF = _bvh_eval([body])
    hb = BVHTree.FromPolygons(HV, HF); bb = BVHTree.FromPolygons(BV, BF)
    eL = rig.matrix_world @ rig.data.bones["eye.L"].head_local; eR = rig.matrix_world @ rig.data.bones["eye.R"].head_local
    em = (eL + eR) / 2
    C = em + Vector((0, 0.07, 0.03))
    A, T = [], []
    for f in HF:
        a, b, c = HV[f[0]], HV[f[1]], HV[f[2]]
        A.append(((b - a).cross(c - a)).length / 2); T.append((a, b, c))
    cum = np.cumsum(A); cum /= cum[-1]
    rnd = random.Random(seed)
    lines = []
    for k in range(count):
        a, b, c = T[int(np.searchsorted(cum, rnd.random()))]
        r1, r2 = rnd.random(), rnd.random()
        if r1 + r2 > 1:
            r1, r2 = 1 - r1, 1 - r2
        p = a + (b - a) * r1 + (c - a) * r2
        loc, n, _, _ = hb.find_nearest(p)
        n = n if n.dot(p - C) > 0 else -n
        if n.dot(p - C) < 0.2 * (p - C).length:          # inner layer of the shell: skip
            continue
        rel = p - C
        front = max(0.0, min(1.0, (-rel.y - 0.02) / 0.06))
        side = max(0.0, min(1.0, (abs(rel.x) - 0.045) / 0.03)) * (1 - front)
        low = max(0.0, min(1.0, (em.z + 0.05 - p.z) / 0.05)) * (1 - front)     # the front hairline always goes UP
        top = Vector((0, 0.9, 0.35))                        # over the crown toward the back
        quiff = Vector((0, 0.25, 1.0))                      # front: up and a little back
        down = Vector((0, 0.45, -1.0))
        flow = top * (1 - front) * (1 - max(side, low)) + quiff * front * (1 - low) + down * max(side, low)
        flow = flow + noise.noise_vector(p * 35) * 0.3
        L = 0.02 + 0.025 * rnd.random() + 0.015 * front
        sp = loc.copy(); pts = []
        for s in range(seg + 1):
            t = s / seg
            pts.append(sp + n * (0.0004 + 0.004 * t + 0.006 * front * t * t))
            tan = flow - n * flow.dot(n)
            if tan.length < 1e-5:
                tan = Vector((0, 1, 0))
            sp = sp + tan.normalized() * (L / seg)
            h = hb.find_nearest(sp)
            if h[0] is None or h[3] > 0.012:
                break
            sp = h[0]; n = h[1] if h[1].dot(sp - C) > 0 else -h[1]
        if len(pts) < seg + 1:
            continue
        ok = True
        for q in pts[1:]:                                   # never inside the face / skin
            h = bb.find_nearest(q)
            if h[0] is not None:
                nn = h[1] if h[1].dot(h[0] - C) > 0 else -h[1]
                if (q - h[0]).dot(nn) < 0.0005 and h[3] < 0.003:
                    ok = False; break
        if ok:
            lines.append(pts)
    rig.data.pose_position = pp
    cv = bpy.data.hair_curves.new("NewFool.hairstrands")
    cv.add_curves([seg + 1] * len(lines))
    P = np.array([[tuple(q) for q in l_] for l_ in lines], dtype=np.float32).reshape(-1, 3)
    cv.attributes["position"].data.foreach_set("vector", P.ravel())
    if "radius" not in cv.attributes:
        cv.attributes.new("radius", "FLOAT", "POINT")
    cv.attributes["radius"].data.foreach_set("value", np.tile(np.linspace(0.00017, 0.00005, seg + 1), len(lines)).astype(np.float32))
    ob = bpy.data.objects.new("NewFool.hairstrands", cv); bpy.context.scene.collection.objects.link(ob)
    m = bpy.data.materials.new("NewFool.hairstrands"); m.use_nodes = True; nt = m.node_tree
    for x in list(nt.nodes):
        if x.type != 'OUTPUT_MATERIAL':
            nt.nodes.remove(x)
    h_ = nt.nodes.new("ShaderNodeBsdfHairPrincipled"); h_.parametrization = 'MELANIN'
    h_.inputs["Melanin"].default_value = melanin; h_.inputs["Melanin Redness"].default_value = redness
    h_.inputs["Roughness"].default_value = 0.35; h_.inputs["Radial Roughness"].default_value = 0.5; h_.inputs["Coat"].default_value = 0.1
    info = nt.nodes.new("ShaderNodeHairInfo"); mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = -0.06; mr.inputs["To Max"].default_value = 0.06
    nt.links.new(info.outputs["Random"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], h_.inputs["Random Color"])
    nt.links.new(h_.outputs[0], [x for x in nt.nodes if x.type == 'OUTPUT_MATERIAL'][0].inputs["Surface"])
    cv.materials.append(m)
    mw = ob.matrix_world.copy(); ob.parent = rig; ob.parent_type = 'BONE'; ob.parent_bone = "Head"
    bpy.context.view_layer.update()
    # bone parenting is relative to the bone in REST: place with the rest matrix
    pb = rig.data.bones["Head"]
    ob.matrix_parent_inverse = (rig.matrix_world @ pb.matrix_local @ __import__("mathutils").Matrix.Translation((0, pb.length, 0))).inverted()
    # darker shell underneath = shadowed hair roots
    for s in shell.material_slots:
        nt2 = s.material.node_tree
        for nd in nt2.nodes:
            if nd.bl_idname == 'ShaderNodeMix' and nd.blend_type == 'MULTIPLY':
                nd.inputs[6].default_value = (*base_rgb, 1)
    print("HAIR strands", len(lines))
    return ob

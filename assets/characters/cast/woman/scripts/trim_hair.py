"""Cut MakeHuman long01 hair to a shoulder-length lob (CC0 asset, modified): every hair card is cut at a smooth
line ~2-3 cm above the neck base / top of the shoulders (a little longer in front), so the hair never reaches the
shoulders or the collar in any pose. Cards crossing the line are clipped exactly at it (straight blunt cut)."""
import bpy, bmesh
from mathutils import Vector


def cut_z(p, neck_z, drop_front=0.03, lift_back=0.0):
    # front (-Y) a bit longer than the back: linear in y around the neck
    t = max(-1.0, min(1.0, -p.y / 0.08))          # +1 in front of the neck, -1 behind
    return neck_z + 0.03 - drop_front * max(0.0, t) + lift_back * max(0.0, -t)


def trim(hair, rig, extra=0.0):
    neck_z = (rig.matrix_world @ rig.data.bones["Neck"].head_local).z + extra
    mw = hair.matrix_world
    me = hair.data
    bm = bmesh.new(); bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    W = {v: mw @ v.co for v in bm.verts}
    below = {v for v in bm.verts if W[v].z < cut_z(W[v], neck_z)}
    # clip: a below-vertex joined to an above-vertex moves up onto the line (along that edge)
    moved = set()
    for v in list(below):
        ups = [e.other_vert(v) for e in v.link_edges if e.other_vert(v) not in below]
        if not ups:
            continue
        u = ups[0]
        a, b = W[u], W[v]
        za, zb = a.z - cut_z(a, neck_z), b.z - cut_z(b, neck_z)
        t = za / (za - zb)
        newv = u.co.lerp(v.co, t)
        v.co = newv
        moved.add(v)
    dele = [v for v in below if v not in moved]
    bmesh.ops.delete(bm, geom=dele, context='VERTS')
    # drop faces that collapsed to a line
    bad = [f for f in bm.faces if f.calc_area() < 1e-9]
    bmesh.ops.delete(bm, geom=bad, context='FACES')
    bm.to_mesh(me); bm.free()
    me.update()
    return len(dele)


def trim_above(obj, z_cut):
    """remove everything of a mesh above a world height (MakeHuman shoes come with long socks that poke through
    slim trousers at the shin); edges crossing the cut are clipped onto it"""
    mw = obj.matrix_world
    bm = bmesh.new(); bm.from_mesh(obj.data)
    above = {v for v in bm.verts if (mw @ v.co).z > z_cut}
    moved = set()
    for v in list(above):
        downs = [e.other_vert(v) for e in v.link_edges if e.other_vert(v) not in above]
        if not downs:
            continue
        u = downs[0]
        za, zb = (mw @ u.co).z - z_cut, (mw @ v.co).z - z_cut
        v.co = u.co.lerp(v.co, za / (za - zb))
        moved.add(v)
    bmesh.ops.delete(bm, geom=[v for v in above if v not in moved], context='VERTS')
    bm.to_mesh(obj.data); bm.free(); obj.data.update()
    return len(above) - len(moved)

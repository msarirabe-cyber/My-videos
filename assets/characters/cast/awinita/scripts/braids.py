"""Turn braid01 (one braid down the back, CC0) into TWO braids, one behind each shoulder (Awinita reference):
the braid islands (everything but the scalp cap) are duplicated, moved +-6.5 cm sideways and slightly outwards,
keeping their skin weights.  Run on the REST pose, right after the hair is fitted."""
import bpy, bmesh, numpy as np
from mathutils import Matrix, Vector


def islands(bm):
    seen, out = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        st, comp = [v], []
        seen.add(v.index)
        while st:
            x = st.pop(); comp.append(x.index)
            for e in x.link_edges:
                o = e.other_vert(x)
                if o.index not in seen:
                    seen.add(o.index); st.append(o)
        out.append(comp)
    return out


def two_braids(hair, dx=0.085, spread_deg=9.0, top_z=1.465):
    me = hair.data
    W = hair.matrix_world; Wi = W.inverted()
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    isl = islands(bm)
    zmax = lambda comp: max((W @ bm.verts[i].co).z for i in comp)
    cap = max(isl, key=len)
    braid = [i for comp in isl if comp is not cap and zmax(comp) < top_z for i in comp]
    bset = set(braid)
    # anchor = top of the braid (nape)
    pts = np.array([(W @ bm.verts[i].co)[:] for i in braid])
    top = Vector((0.0, float(pts[:, 1].mean()), float(pts[:, 2].max())))
    geom = [bm.verts[i] for i in braid]
    faces = list({f for v in geom for f in v.link_faces if all(w.index in bset for w in f.verts)})
    edges = list({e for v in geom for e in v.link_edges if all(w.index in bset for w in e.verts)})
    deform = bm.verts.layers.deform.active
    for side in (1, -1):
        d = bmesh.ops.duplicate(bm, geom=geom + edges + faces)
        nv = [g for g in d["geom"] if isinstance(g, bmesh.types.BMVert)]
        # rotate about the nape so the braid hangs a little outward, then move sideways
        R = Matrix.Rotation(np.radians(side * spread_deg), 4, 'Y')
        M = Matrix.Translation(top + Vector((side * dx, 0.045, -0.01))) @ R @ Matrix.Translation(-top)
        for v in nv:
            v.co = Wi @ (M @ (W @ v.co))
    bmesh.ops.delete(bm, geom=geom, context='VERTS')
    bm.to_mesh(me); bm.free(); me.update()
    return len(braid)

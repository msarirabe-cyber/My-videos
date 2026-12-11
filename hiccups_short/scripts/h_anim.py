"""hiccups_short: build the animated scene (one .blend-free script; render loop imports this).
build() -> dict of handles. Timeline 24 fps, video 14.5 s (348 frames) at voice speed (final plays at 1.1x)."""
import bpy, bmesh, sys, os, math, json
sys.path[:0] = ['/home/user/My-videos/hiccups_short/scripts', '/home/user/My-videos/mocap', '/home/user/My-videos/assets/characters/cc_cast']
import h_set as S, hmocap as H, mocap, load_cc
from mathutils import Vector, Matrix
FPS = 24
NF = 348
CC = '/home/user/My-videos/assets/characters/cc_cast'
SEAT_A = Vector((-4.16, -6.88, 0.465))     # MJ (left as built, faces the table)
SEAT_B = Vector((-3.49, -7.78, 0.465))     # Jake (cut out + turned so he can stand beside the table)
SEAT_C = Vector((-3.30, -6.98, 0.465))     # third chair: cut out and removed (only two people at the date)
JAKE_H = -107.0                            # degrees; 0 faces -Y, +90 faces +X
MJ_H = 40.6
W = json.load(open('/home/user/My-videos/hiccups_short/hiccups_words.json'))


def word(w, n=0):
    hits = [x for x in W if x['word'].strip(',.').lower() == w]
    return hits[n]['start']


def heading_vec(h):
    r = math.radians(h); return Vector((math.sin(r), -math.cos(r), 0))


def cut_chair(center, half=0.30, name='chair'):
    """split a chair out of the restaurant mesh (faces whose centre is in a box around the seat) into its own object"""
    src = next(o for o in bpy.data.objects if o.name.startswith('Object_3'))
    mw = src.matrix_world; inv = mw.inverted()
    bm = bmesh.new(); bm.from_mesh(src.data)
    sel = [f for f in bm.faces if (lambda c: abs(c.x - center.x) < half and abs(c.y - center.y) < half and c.z < 1.05)(mw @ f.calc_center_median())]
    keep = bmesh.new()
    me_new = bpy.data.meshes.new(name)
    # copy selected faces into a new mesh (world space)
    vmap = {}
    for f in sel:
        vs = []
        for v in f.verts:
            if v not in vmap: vmap[v] = keep.verts.new(mw @ v.co)
            vs.append(vmap[v])
        try:
            nf = keep.faces.new(vs); nf.material_index = f.material_index; nf.smooth = f.smooth
        except ValueError:
            pass
    uv_src = bm.loops.layers.uv.active
    if uv_src:
        uv_dst = keep.loops.layers.uv.new()
        for f, nf in zip(sel, [ff for ff in keep.faces]):
            for la, lb in zip(f.loops, nf.loops): lb[uv_dst].uv = la[uv_src].uv
    keep.to_mesh(me_new); keep.free()
    bmesh.ops.delete(bm, geom=sel, context='FACES'); bm.to_mesh(src.data); bm.free()
    for m in src.data.materials: me_new.materials.append(m)
    o = bpy.data.objects.new(name, me_new); S.link(o)
    # pivot at the seat centre on the floor
    off = Vector((center.x, center.y, 0)); me_new.transform(Matrix.Translation(-off)); o.location = off
    return o


def jake_seq(g):
    """Jake: seated (CMU 111_09) -> rises -> bends over (CMU 14_20) -> holds -> rises -> idle (CMU 111_28).
    Right arm: CMU 79_41 sipping coffee (reach, hold, to the mouth, lower). Hiccups: CMU startle (surprised) on the torso, additive."""
    s = H.OSeq(FPS)
    s.add('get_up_from_chair', start=0.35, end=3.8)                       # out 0 .. 3.45 (rises 2.15..3.4)
    s.add('bend_over', start=1.3, end=1.8, speed=0.62, blend=0.35)        # deep bend reached at ~upside(4.38)
    s.add('bend_over', start=1.8, end=1.95, speed=0.026, blend=0.25)      # held bent while drinking (tiny live motion)
    s.add('bend_over', start=1.95, end=2.5, speed=0.7, blend=0.2)         # straightens up
    s.add('idle_standing', start=0.0, end=4.0, blend=0.45)
    grab = word('glass') + 0.05
    s.replace(H.ARM['Right'], 'drink_coffee',
              timemap=[(0, 1.0), (grab - 0.45, 1.0), (grab, 1.5), (3.4, 1.6), (word('upside'), 2.15), (10.45, 7.3), (11.3, 8.3), (20, 8.3)],
              weights=[(0, 0), (grab - 0.5, 0), (grab - 0.25, 1), (20, 1)])
    h1, h2 = 0.22, word('hiccups') - 0.02
    s.additive(H.TORSO, 'surprised', 3.9,
               timemap=[(0, 3.9), (h1 - 0.05, 3.9), (h1 + 0.45, 4.4), (h2 - 0.05, 3.9), (h2 + 0.45, 4.4), (20, 4.4)],
               weights=[(0, 0), (h1 - 0.04, 0), (h1 + 0.06, 0.8), (h1 + 0.35, 0.8), (h1 + 0.6, 0), (h2 - 0.04, 0), (h2 + 0.06, 0.8), (h2 + 0.35, 0.8), (h2 + 0.6, 0), (20, 0)])
    return s


def mj_seq():
    """MJ: seated the whole time (CMU 111_09 seated section, slowed = calm seated idle)."""
    s = H.OSeq(FPS)
    s.add('get_up_from_chair', start=0.0, end=1.2, speed=0.085)
    return s


def build(glass_on_hand=True):
    sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NF
    S.world(0.06); S.restaurant(); S.lights()
    chB = cut_chair(SEAT_B, name='chair_jake'); chC = cut_chair(SEAT_C, name='chair_spare')
    bpy.data.objects.remove(chC)
    # turn Jake's chair to his heading (the chair faced the table centre)
    tc = S.TABLE
    face0 = math.degrees(math.atan2((tc - SEAT_B).x, -(tc - SEAT_B).y))
    chB.rotation_euler.z = math.radians(JAKE_H - face0)
    tz = S.table_top_z(tc.x, tc.y) or 0.726
    for p in (Vector((tc.x - 0.15, tc.y + 0.22, tz)), Vector((tc.x + 0.12, tc.y - 0.24, tz))):
        S.plate(p)
    out = dict(tz=tz, chair=chB)
    # characters
    jf = heading_vec(JAKE_H); mf = heading_vec(MJ_H)
    jat = SEAT_B + jf * 0.04; mat = SEAT_A + mf * 0.04
    _, jake, jms = load_cc.load(f'{CC}/jake/source/Jake.fbx', 1.78, (jat.x, jat.y, 0), name='Jake')
    _, mj, mms = load_cc.load(f'{CC}/mj/source/MJ.fbx', 1.66, (mat.x, mat.y, 0), name='MJ')
    jres = mocap.apply(jake, jake_seq(None), start_frame=1, at=(jat.x, jat.y), heading=JAKE_H)
    mres = mocap.apply(mj, mj_seq(), start_frame=1, at=(mat.x, mat.y), heading=MJ_H, fix_arm_collisions=False)
    out.update(jake=jake, jms=jms, mj=mj, mms=mms, jres=jres, mres=mres)
    # glass: placed on the table exactly where Jake's right hand closes on it, then held (Child Of the hand)
    gf = int(round((word('glass') + 0.05) * FPS)) + 1
    sc.frame_set(gf)
    hb = jake.pose.bones['CC_Base_R_Hand']
    hand = jake.matrix_world @ hb.head; palm = jake.matrix_world @ (hb.head + (hb.tail - hb.head) * 0.55)
    g = S.glass(Vector((palm.x, palm.y, tz)))
    out.update(glass=g, grab_frame=gf, hand_at_grab=palm)
    return out


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    o = build()
    sc = bpy.context.scene
    j, m = o['jake'], o['mj']
    for f in (1, o['grab_frame'], 82, 106, 160, 260, 280, 340):
        sc.frame_set(f)
        hp = j.matrix_world @ j.pose.bones['CC_Base_Hip'].head; hd = j.matrix_world @ j.pose.bones['CC_Base_Head'].head
        rh = j.matrix_world @ j.pose.bones['CC_Base_R_Hand'].head
        print('F', f, 'hip', [round(x, 2) for x in hp], 'head', [round(x, 2) for x in hd], 'Rhand', [round(x, 2) for x in rh])
    print('GLASS', [round(x, 3) for x in o['glass'].location], 'dist to table centre', round((o['glass'].location.xy - S.TABLE.xy).length, 3))
    os._exit(0)

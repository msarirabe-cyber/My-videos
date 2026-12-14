"""One in a million - build the whole scene (set, crowd, Jake, row of 5 / group of 10, the woman with the phone, Earth).
Used by om_render.py. Times are voice time (om_scene.T)."""
import bpy, sys, math, time
sys.path[:0] = ['/home/user/My-videos/one_in_a_million_short/scripts']
import om_common as C, om_scene as S, om_set, om_crowd as CR, om_earth as E

CROWD_BOX = (-19.0, 19.0, 1.2, 20.0)


def build(W=720, H=1280, SAMP=16, light=False, crowd=True, earth=True):
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cam = C.render_setup(W, H, SAMP); sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, S.LAST
    cam.data.clip_end = 40000
    st = om_set.build()
    J = S.jake()
    near = S.near(S.LAST, J['arm'])
    Wm = S.woman(); ph = S.woman_phone(Wm)
    if crowd:
        protos = CR.animated_prototypes(S.LAST)
        pts = CR.spots(1100, *CROWD_BOX, spacing=0.75, keep_out=[(S.WOMAN[0], S.WOMAN[1], 1.2)] +
                        [(4.4 + 1.1 * k / 8, -0.8 + 5.4 * k / 8, 1.0) for k in range(9)])   # the camera's way in to her
        root, obs = CR.lively_crowd(protos, pts, fixed=[CR.res_tracks(Wm['res'], S.LAST)])
    else:
        obs = []
    out = dict(sc=sc, cam=cam, jake=J, near=near, woman=Wm, phone=ph, crowd=obs, set=st)
    if earth:
        out['earth'] = E.earth(); out['clouds'] = E.clouds(); out['atmos'] = E.atmosphere()
        out['space'] = E.space_world(sc, 0, 0); out['dot'] = d = E.light_dot()
        for f, v in ((1, True), (S.T(13.9), False), (S.T(15.9), True)):      # only in the space shot
            d.hide_render = v; d.keyframe_insert('hide_render', frame=f)
    print(f'BUILD {time.time() - t0:.1f}s  crowd {len(obs)}')
    return out

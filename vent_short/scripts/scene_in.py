"""Stuck in the Vent - interior scenes: X-ray duct (8.0-15.0 s, night) and the store in the morning (17.5-26.1 s).
python scene_in.py -- <f0|list> <f1> <outdir> [w h spp] [--force]"""
import sys, os, math, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import world as W, roles, props as P, mocap, anim
from camera_path import bake
from shotlib import *
t0 = time.time()
clear(); setup_render((RW, RH), SPP)
scn = bpy.context.scene
W.store(); W.interior()
RZ = W.STORE['roof_z']; FZ = W.STORE['floor_z']; CZ = W.STORE['ceil_z']
DY = 1.5; ZB = CZ + 0.03; DW, DH = 0.92, 0.84; NW, NH = 0.56, 0.66
D0 = 238; D1 = 453                         # duct section frames (incl. dissolve overlap)
STUCK = fr(11.08)

# ---------------------------------------------------------------- the idiot in the duct (no backpack: he left it on the roof)
E_root, E_arm, E_M = roles.idiot('idiotE')
for o in char_objs(E_root):
    if '_pack' in o.name or '_strap' in o.name: o.hide_render = True; o.hide_viewport = True
seqE = mocap.Sequence(FPS)
seqE.add('crawl', 5.2, 9.6, speed=1.35)
seqE.add('crawl', 5.4, 9.6, blend=0.4)
YAW_E = None
def pin_x(fs, ramp=8):
    def edit(T, M, hips):
        h = hips.copy(); x0 = h[fs, 0]
        for f in range(fs, len(h)):
            w = min(1.0, (f - fs) / ramp); w = w * w * (3 - 2 * w)
            # slight forward-back strain around the jam point instead of travelling
            h[f, 0] = h[f, 0] * (1 - w) + (x0 + 0.03 * math.sin((f - fs) / 9.0)) * w
        h[:, 1] = h[:, 1] * 0.0 + DY           # stay on the duct's centre line
        return anim.keep_heading(T, M, h, 90), h
    return edit
def run_E(x0):
    return anim.apply_edit(E_arm, seqE, (x0, DY), 90, ZB, start_frame=D0, edit=pin_x(STUCK - D0))
resE = run_E(-0.6)
hx = bone_pos(E_arm, 'Hips', STUCK).x
JX = -3.95
resE = run_E(-0.6 - hx + JX)                # jam with the hips at x = JX (above the west side aisle)
lift = mocap.fix_floor(E_arm, resE); print('floor lift', round(lift * 100, 1), 'cm')
anim.add_joint_limits(E_arm, resE)
# reducer position: the closest one that the jammed body does not go through (head/shoulders in the narrow part)
def prof_v(x, xr):
    L = 0.4; t = np.clip((x - xr) / L, 0, 1); t = t * t * (3 - 2 * t)
    return DW + (NW - DW) * t, DH + (NH - DH) * t
frames_chk = list(range(STUCK, D1, 6)) + list(range(D0, STUCK, 8))
beanie = [o for o in char_objs(E_root) if o.name.endswith('_dome')][0]
allp = []
for f in frames_chk:
    p = body_points(E_arm, f, 3)
    dg = bpy.context.evaluated_depsgraph_get(); e = beanie.evaluated_get(dg); me = e.to_mesh()
    bb = np.array([e.matrix_world @ v.co for v in me.vertices]); e.to_mesh_clear()
    allp.append(np.vstack([p, bb]))
ALLP = np.concatenate(allp)
def pen(xr):
    w, h = prof_v(ALLP[:, 0], xr)
    d = np.maximum.reduce([np.abs(ALLP[:, 1] - DY) - w / 2, ALLP[:, 2] - (ZB + h), ZB - ALLP[:, 2], np.zeros(len(ALLP))])
    return float(d.max())
XR = None
W_ = ALLP; print('extent y', round(float(np.ptp(W_[:,1])),2), 'zmax', round(float(W_[:,2].max()-ZB),2), 'zmin', round(float(W_[:,2].min()-ZB),3), 'xmax', round(float(W_[:,0].max()),2))
for xr in np.arange(JX + 0.2, JX + 1.2, 0.04):
    pv = pen(xr)
    if pv < 0.012: XR = float(xr); break
print('reducer at', XR, 'pen', round(pen(XR), 3), 'pen_no_reducer', round(pen(99), 3))
duct = W.duct('duct', -4.6, 4.2, DY, ZB, DW, DH, NW, NH, narrow_at=XR)
W.xray(duct['near'])
for f_ in duct.get('flanges', []):
    pass
rep = mocap.check(E_arm, resE, obstacles=[duct['bottom'], duct['top'], duct['far']], every=10, verbose=False)
print('checkE', {k: str(v)[:160] for k, v in rep.items()})

MORNING = F0 >= 500
if not MORNING:
    # light: cool X-ray light inside the duct + dim moonlight in the dark store
    night = W.night(0.08)
    din = light('AREA', (JX + 0.5, DY, ZB + DH - 0.05), 60, (0.75, 0.85, 1.0), size=1.0, name='duct_in'); din.data.shape = 'RECTANGLE'
    din.data.size = 6.0; din.data.size_y = 0.5; din.rotation_euler = (0, 0, 0)
    dfill = light('AREA', (JX + 0.5, DY - 2.0, ZB + 0.6), 25, (0.7, 0.8, 1.0), size=3.0, name='duct_fill'); aim_light(dfill, (JX + 0.5, DY, ZB + 0.3))
    warm = light('POINT', (JX + 0.6, DY - 0.15, ZB + 0.55), 6, (1.0, 0.75, 0.5), size=0.2, name='face_warm')
    vis([din, dfill, warm], [(D0, D1)])

    # ---------------------------------------------------------------- camera (shots 5, 6, 7)
    cam = camera('Cam', 30); scn.camera = cam
    PH = mocap.target_fk(resE.T, resE.M, resE.hips)[:, resE.T.map['Hips']]
    def hx_s(t, w=0.5):
        i = (fr(t) - D0); i0 = max(0, i - int(w * FPS)); i1 = min(len(PH) - 1, i + int(w * FPS))
        return Vector(PH[i0:i1 + 1].mean(0))
    head_j = bone_pos(E_arm, 'Head', STUCK + 20)
    keys = []
    # 5  8.0-10.4  FOCUS: him crawling. Slow slide along the duct at his pace (X-ray side view)
    for t in (7.85, 8.6, 9.4, 10.2):
        h = hx_s(t)
        keys.append((t, Vector((h.x + 0.25, DY - 2.5, ZB + 0.5)), Vector((h.x + 0.3, DY, ZB + 0.38)), 30, 0, 'lin'))
    # 6  10.4-12.0 FOCUS: his face jammed where the duct narrows. Glide forward, slow push-in
    keys += [(11.0, Vector((head_j.x - 0.35, DY - 1.35, head_j.z + 0.08)), head_j + Vector((0.05, 0, -0.02)), 35, 0, 'soft'),
             (12.0, Vector((head_j.x - 0.3, DY - 1.05, head_j.z + 0.06)), head_j + Vector((0.05, 0, -0.02)), 35, 0, 'lin')]
    # 7  12.0-15.0 FOCUS: his whole jammed body - pushing forward, then feet kicking back. Slow pull-back
    hj = hx_s(13.0)
    keys += [(13.0, Vector((hj.x + 0.05, DY - 2.2, ZB + 0.48)), Vector((hj.x + 0.1, DY, ZB + 0.34)), 30, 0, 'soft'),
             (15.2, Vector((hj.x - 0.15, DY - 2.65, ZB + 0.5)), Vector((hj.x - 0.1, DY, ZB + 0.32)), 28, 0, 'lin')]
    bake(cam, keys, D0, D1, FPS)
    vis(char_objs(E_root), [(D0, D1)])
    json.dump({'duct': {'reducer': XR, 'stuck': STUCK, 'jam_x': JX,
           'contactsE': {s: [int(x) + D0 for x in np.nonzero(np.diff(np.r_[0, resE.info['contacts'][s].astype(int)]) == 1)[0]] for s in ('Left', 'Right')}}},
          open(REPO + '/vent_short/build/duct_events.json', 'w'))
else:
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scene_in_morning.py')).read())
print('build', round(time.time() - t0), 's')
ALT = '--alt' in args
def _alt(f):
    if not ALT or not MORNING: return
    before = f < SWF          # show the other side of the dissolve
    for o in BEFORE:
        if o.animation_data and o.animation_data.action: o.hide_render = not (not before)
    for o in FF_OBJS:
        if o.animation_data and o.animation_data.action: o.hide_render = not before
render_loop(scn, t0, before_frame=_alt)

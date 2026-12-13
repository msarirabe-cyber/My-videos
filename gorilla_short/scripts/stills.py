"""Checkpoint stills: set, Jake, the gorilla (front/side/back, roar, display, burp, sit, wave) and two-shots.  python stills.py -- OUTDIR"""
import bpy, sys, os, time
sys.path.insert(0, '/home/user/My-videos/gorilla_short/scripts')
import g_scene as GS, sg_set as SG
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
ONLY = os.environ.get('ONLY', '')
t0 = time.time(); S = GS.build(540, 960, int(os.environ.get('SAMP', 24))); print('BUILD s', round(time.time() - t0))
sc, cam, arm, ms = S['sc'], S['cam'], S['arm'], S['ms']
pb = arm.pose.bones
def P(f, b): sc.frame_set(f); return arm.matrix_world @ pb[b].head
PROPS = {o: o.location.copy() for o in bpy.data.objects if o.type == 'EMPTY' and '_inst' in o.name and o.parent is None}
def clear_near(loc, tgt, r=1.6):
    """no plant or rock right in front of the lens or between the lens and the subject (they came out as big smears)"""
    a, b = Vector(loc), Vector(tgt); ab = b - a
    gone = []
    for o, p in PROPS.items():
        t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
        q = a + ab * t; d = Vector((p.x - q.x, p.y - q.y)).length
        hide = d < r and t < 0.85
        o.location = p + Vector((0, 0, -500)) if hide else p      # moved away (render data is kept between shots)
        if hide: gone.append(o.name)
    if gone: print('CLEARED near the lens:', gone)
def shot(name, f, loc, tgt, lens):
    if ONLY and name not in ONLY.split(','): return
    sc.frame_set(f); SG.aim(cam, loc, tgt, lens); clear_near(loc, tgt); sc.render.filepath = f'{OUT}/{name}.png'
    t = time.time(); bpy.ops.render.render(write_still=True); print('RENDER', name, round(time.time() - t, 1))
GOR = [o for o in bpy.data.objects if o.name.startswith('Gorilla')]
def gor(show):
    for o in GOR: o.hide_render = not show
gor(False)   # Jake's own stills show Jake alone
lo, hi = SG.bounds([o for o in ms if not o.hide_render]); print('HEIGHT jake', round(hi.z - lo.z, 3))
f = GS.fr(14.6); h = P(f, 'CC_Base_Hip')   # standing idle after the wave (owner: the old ones caught him mid-wave, stiff and off balance)
shot('01_jake_front', f, h + Vector((0.3, -3.4, 0.2)), h + Vector((0, 0, -0.05)), 32)
shot('02_jake_side', f, h + Vector((-3.4, -0.3, 0.2)), h + Vector((0, 0, -0.05)), 32)
shot('03_jake_back', f, h + Vector((-0.4, 3.4, 0.25)), h + Vector((0, 0, -0.05)), 32)
f = GS.fr(0.6); hd = P(f, 'CC_Base_Head'); shot('04_face_scared', f, hd + Vector((-0.1, -0.85, 0.02)), hd + Vector((0, 0, 0.02)), 50)
f = GS.fr(7.9); hd = P(f, 'CC_Base_Head'); shot('05_face_burp_mouth_open', f, hd + Vector((0.3, -0.8, -0.38)), hd + Vector((0, 0, -0.04)), 45)   # low: he is looking at the ground
f = GS.fr(11.9); hd = P(f, 'CC_Base_Head'); shot('06_face_brows_up', f, hd + Vector((-0.1, -0.85, 0.02)), hd + Vector((0, 0, 0.02)), 50)
f = GS.fr(5.5); h = P(f, 'CC_Base_Hip'); shot('07_crouch_look_down', f, h + Vector((1.4, -2.2, 0.5)), h + Vector((0, 0, 0.05)), 32)
f = GS.fr(7.9); h = P(f, 'CC_Base_Hip'); shot('07b_burp_crouch', f, h + Vector((1.6, -2.2, 0.5)), h + Vector((0, 0, 0.15)), 32)
f = GS.fr(12.8); h = P(f, 'CC_Base_Hip'); shot('08_wave', f, h + Vector((0.6, -3.0, 0.4)), h + Vector((0, 0, 0.3)), 30)
shot('09_set_wide_low', 1, (0.8, 3.2, 0.6), (0, -6, 0.9), 22)
shot('10_set_high', 1, (0.5, 3.6, 3.3), (0, -3.5, 0.3), 22)
gor(True)
# ---- gorilla ----
import g_gorilla as GG
ga = S['gorilla']; gpb = ga.pose.bones; GW = ga.matrix_world
SP = gpb[GG.FACE_BONE]; FACE_REST = Vector((-0.017, -0.42, 2.33)) * (GG.HEIGHT / 2.587)
def GH(f): sc.frame_set(f); return GW @ gpb['mixamorig:Hips'].head
def GF(f):   # the gorilla's muzzle, where the face actually is (the head is skinned to Spine2 on this model)
    sc.frame_set(f); D = (GW @ SP.matrix) @ (GW @ SP.bone.matrix_local).inverted(); return D @ FACE_REST
def jake(show):
    for o in ms: o.hide_render = not show
jake(False)
f = GS.fr(2.8); h = GH(f)
shot('11_gorilla_front', f, h + Vector((0.3, 3.4, 0.45)), h + Vector((0, 0, 0.3)), 30)
shot('12_gorilla_side', f, h + Vector((3.4, 0.3, 0.45)), h + Vector((0, 0, 0.3)), 30)
shot('13_gorilla_back', f, h + Vector((-0.4, -3.4, 0.45)), h + Vector((0, 0, 0.3)), 30)
f = GS.fr(0.58); fc = GF(f); shot('14_gorilla_charge_roar', f, fc + Vector((0.3, 1.15, -0.3)), fc + Vector((0, 0, -0.1)), 24)
f = GS.fr(6.0); h = GH(f); shot('15_gorilla_display', f, h + Vector((0.9, 3.2, -0.3)), h + Vector((0, 0, 0.55)), 24)
f = GS.fr(11.9); fc = GF(f); shot('16_gorilla_burp_mouth_open', f, fc + Vector((0.2, 0.95, 0.05)), fc, 45)
f = GS.fr(10.0); h = GH(f); shot('17_gorilla_sit', f, h + Vector((1.6, 2.6, 0.5)), h + Vector((0, 0, 0.25)), 30)
f = GS.fr(13.2); h = GH(f); shot('18_gorilla_wave', f, h + Vector((0.6, 3.0, 0.4)), h + Vector((0, 0, 0.35)), 30)
jake(True)
shot('19_two_shot_display', GS.fr(6.0), (-2.6, 1.4, 0.7), (0, -1.3, 1.0), 24)
shot('20_two_shot_wave', GS.fr(13.2), (4.8, -1.55, 1.4), (0.25, -1.65, 0.95), 24)   # side on, both in frame
sys.stdout.flush(); os._exit(0)

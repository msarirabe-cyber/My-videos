"""How to Build a Tepee - full scene.  ~/bpyenv/bin/python scene.py -- [--save X.blend] [--still t1,t2,..] [--render s e outdir]"""
import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from mathutils import Vector, Euler
from common import *
import tipi, parts, prairie, actor
from tipi import P

# ------------------------------------------------------------ camera path (FOCUS of every framing in SHOTS.md)
# (t, camera position, look-at target, lens mm, roll deg)
CAM = [
    (0.0, (1.1, -9.8, 2.5), (0.0, 0.0, 2.9), 30, 0),      # finished tipi, slow push
    (1.0, (0.7, -8.9, 2.3), (-0.2, 0.0, 2.7), 30, 0),
    (2.2, (-3.6, -8.6, 1.7), (-4.4, -2.4, 0.8), 26, 0),    # follow her walking in, bundle sliding behind
    (3.4, (-1.8, -7.6, 1.3), (-1.0, -0.4, 0.4), 26, 0),    # ease down to the three poles
    (4.8, (-0.7, -8.2, 2.0), (-0.6, 0.0, 1.9), 26, 0),     # they lean together
    (5.9, (0.1, -8.8, 2.4), (0.0, 0.0, 2.0), 26, 0),       # gust, they fall
    (6.9, (-0.8, -7.2, 1.2), (-1.0, 0.0, 0.3), 27, 0),     # lying, she watches
    (7.6, (1.75, -1.35, 0.95), (1.2, 0.0, 0.12), 34, 0),   # macro: rope winds round the three tops
    (8.8, (0.6, -6.6, 1.5), (0.0, 0.0, 2.6), 24, 0),       # tripod rises (low angle)
    (9.8, (0.0, -8.6, 1.8), (0.0, 0.0, 2.4), 24, 0),       # feet spread
    (11.0, (-2.4, -9.8, 3.0), (-0.6, 0.0, 2.3), 24, 0),    # she waves the poles in
    (12.2, (-1.0, -9.0, 2.3), (0.0, 0.0, 2.5), 24, 0),
    (13.4, (1.5, -6.8, 3.2), (0.0, 0.0, 3.0), 26, 0),      # wind through the gaps
    (14.5, (1.3, -5.4, 1.5), (0.9, -3.3, 0.2), 30, 0),     # down to the hides
    (15.4, (1.0, -4.2, 0.85), (0.9, -3.35, 0.0), 36, 0),   # macro: awl + sinew sew the hides
    (16.5, (0.8, -4.1, 0.8), (0.9, -3.35, 0.0), 36, 0),
    (17.4, (0.4, -8.2, 2.4), (-0.4, 0.0, 2.3), 26, 0),     # hides lift to the frame
    (18.7, (0.3, -6.3, 2.2), (0.0, 0.0, 2.2), 30, 0),      # wraps like a coat (push)
    (20.2, (0.7, -5.4, 1.35), (0.6, 0.3, 1.0), 28, 0),     # cut open: she watches the fire
    (21.6, (0.4, -6.3, 2.0), (0.3, 0.0, 2.2), 26, 0),      # smoke fills
    (23.8, (1.6, -9.6, 2.0), (1.0, 0.0, 2.2), 26, 0),      # she walks out, clean wide (subscribe)
    (25.0, (0.8, -6.6, 5.6), (0.0, 0.0, 4.9), 30, 0),      # rise to the smoke hole
    (26.0, (1.6, -5.9, 5.4), (0.3, 0.0, 4.6), 30, 0),      # two flaps
    (27.6, (2.8, -8.6, 3.0), (1.5, 0.0, 3.0), 26, 0),      # she points, flap pole swings, smoke out
    (28.6, (2.2, -8.1, 2.4), (1.2, 0.0, 2.4), 26, 0),
    (29.7, (0.4, -6.1, 1.2), (0.2, 0.0, 0.6), 26, 0),      # cut open: cold air at the bottom
    (30.9, (0.3, -6.4, 1.0), (0.0, 0.0, 0.8), 26, 0),
    (32.0, (0.2, -6.7, 1.6), (0.0, 0.0, 1.3), 26, 0),      # second wall rises
    (34.0, (0.0, -7.7, 2.6), (0.0, 0.0, 2.8), 26, 0),      # cold air flows up between the walls
    (36.6, (-0.2, -6.9, 3.6), (0.0, 0.0, 3.6), 26, 0),     # faster out of the top (slow push)
    (38.4, (-1.2, -12.2, 3.1), (0.0, 0.0, 2.6), 26, 6),    # outside, wider: wind from the west
    (40.0, (-1.3, -11.0, 3.1), (-0.2, 0.0, 2.8), 26, 5),
    (41.3, (-1.3, -8.2, 3.4), (-0.4, 0.0, 3.0), 28, 0),    # the cone tilts, back steeper
    (42.6, (-0.6, -8.6, 3.0), (-0.2, 0.0, 2.8), 28, 0),
    (43.9, (5.9, -5.2, 1.7), (2.3, 0.0, 1.45), 28, 0),      # arc to the door (east)
    (45.2, (5.6, -4.3, 1.65), (2.9, -0.3, 1.5), 36, 0),    # sunrise on the door / her face
    (46.6, (4.0, -9.2, 3.0), (0.6, 0.0, 2.2), 26, 0),      # pack up time-lapse
    (48.2, (2.6, -11.2, 4.5), (1.5, 0.0, 1.2), 26, 0),
    (50.0, (4.6, -12.0, 4.6), (4.6, 0.0, 0.9), 26, 0),     # she walks away, high wide pull-back
    (51.7, (5.8, -13.6, 5.6), (5.6, 0.0, 0.8), 26, 0),
]


def catmull(keys, t, idx):
    ts = [k[0] for k in keys]
    i = max(0, min(len(ts) - 2, int(np.searchsorted(ts, t, side='right')) - 1))
    p0 = np.array(keys[max(i - 1, 0)][idx], float); p1 = np.array(keys[i][idx], float)
    p2 = np.array(keys[i + 1][idx], float); p3 = np.array(keys[min(i + 2, len(keys) - 1)][idx], float)
    t0, t1 = ts[i], ts[i + 1]
    u = min(max((t - t0) / (t1 - t0), 0), 1)
    # time-aware tangents (non-uniform Catmull-Rom) so the speed is continuous across keys
    tm = ts[max(i - 1, 0)]; tp = ts[min(i + 2, len(ts) - 1)]
    m1 = (p2 - p0) / max(t1 - tm, 1e-6) * (t1 - t0)
    m2 = (p3 - p1) / max(tp - t0, 1e-6) * (t1 - t0)
    h00 = 2 * u**3 - 3 * u**2 + 1; h10 = u**3 - 2 * u**2 + u; h01 = -2 * u**3 + 3 * u**2; h11 = u**3 - u**2
    return h00 * p1 + h10 * m1 + h01 * p2 + h11 * m2


def build_camera():
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); link(cam); bpy.context.scene.camera = cam
    cam.data.sensor_fit = 'AUTO'; cam.data.sensor_width = 36; cam.data.clip_start = 0.05; cam.data.clip_end = 400
    cam.rotation_mode = 'XYZ'
    prev = None
    from scipy.ndimage import gaussian_filter1d
    raw = np.array([np.concatenate([catmull(CAM, T(f), 1), catmull(CAM, T(f), 2), [catmull(CAM, T(f), 3), catmull(CAM, T(f), 4)]])
                    for f in range(1, NF + 1)])
    raw = gaussian_filter1d(raw, 4.0, axis=0, mode='nearest')          # no jerks at the glide joins
    for f in range(1, NF + 1):
        t = T(f)
        pos = raw[f - 1, 0:3]; tgt = raw[f - 1, 3:6]; lens = float(raw[f - 1, 6]); roll = float(raw[f - 1, 7])
        cam.location = Vector(pos)
        q = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y')
        e = q.to_euler('XYZ', prev) if prev else q.to_euler('XYZ')
        rq = q @ Euler((0, 0, math.radians(roll))).to_quaternion()
        e = rq.to_euler('XYZ', prev) if prev else rq.to_euler('XYZ')
        prev = e
        cam.rotation_euler = e; cam.data.lens = lens
        cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
        cam.data.keyframe_insert("lens", frame=f)
    linearize(cam); linearize(cam.data)
    return cam


def sun_dir(az_deg, el_deg):
    a, e = math.radians(az_deg), math.radians(el_deg)
    return Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))


HDRI_SUN_AZ = 142.5      # belfast_sunset_puresky: the sun sits at azimuth 142.5 deg (north-west), 2 deg up


def light_story(sun, bg, skymap):
    """golden hour from the west (behind the lodge = rim light); the wind beat dims toward dusk-blue;
    sunrise from the east (behind the camera) lights the door gold. The HDRI is turned with the sun."""
    keys = [(0, 3.6, (1.0, 0.72, 0.45), 140, 9, 0.35), (37.4, 3.6, (1.0, 0.72, 0.45), 140, 9, 0.35),
            (38.6, 2.8, (1.0, 0.72, 0.55), 150, 5, 0.45), (P.sunrise[0], 2.4, (1.0, 0.68, 0.5), -40, 2.0, 0.42),
            (P.sunrise[1], 4.4, (1.0, 0.66, 0.38), -35, 7, 0.4), (DUR + 0.2, 4.3, (1.0, 0.68, 0.40), -35, 9, 0.37)]
    for t, en, col, az, el, w in keys:
        f = F(t)
        sun.data.energy = en; sun.data.color = col; sun.data.keyframe_insert("energy", frame=f); sun.data.keyframe_insert("color", frame=f)
        sun.rotation_quaternion = (-sun_dir(az, el)).to_track_quat('-Z', 'Y'); sun.keyframe_insert("rotation_quaternion", frame=f)
        bg.inputs[1].default_value = w; bg.inputs[1].keyframe_insert("default_value", frame=f)
        skymap.sun_rotation = math.radians(90 - az); skymap.sun_elevation = math.radians(el)
        skymap.keyframe_insert("sun_rotation", frame=f); skymap.keyframe_insert("sun_elevation", frame=f)


def render_settings(sc):
    sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NF
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.cycles.samples = 16; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces = 4; sc.cycles.transparent_max_bounces = 12; sc.cycles.volume_bounces = 0
    sc.cycles.volume_step_rate = 4.0; sc.cycles.volume_max_steps = 128
    sc.render.use_motion_blur = False
    sc.render.resolution_x, sc.render.resolution_y = 720, 1280
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.image_settings.file_format = 'PNG'


def build():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc = bpy.context.scene
    render_settings(sc)
    g = prairie.ground()
    gcoll = prairie.grass_collection()
    pad, gmd = prairie.grass(g, gcoll)
    sun, bg, skymap = prairie.sky_and_sun()
    light_story(sun, bg, skymap)
    # wind strength on the grass: calm sway, gusts at the wind beats
    sock = gmd.node_group.interface.items_tree["Wind"].identifier
    for t, v in [(0, 0.12), (5.4, 0.12), (5.8, 0.45), (6.8, 0.15), (12.3, 0.15), (12.7, 0.5), (14.6, 0.18),
                 (37.5, 0.18), (38.0, 0.6), (40.3, 0.6), (41.0, 0.15)]:
        gmd[sock] = v; gmd.keyframe_insert(f'["{sock}"]', frame=F(t))
    rig, aobjs = actor.load()
    res = actor.animate(rig)
    # bundle front end trails 0.9 m behind her hips while she walks in (y = her line) and again at the end
    def front_x(t):
        if t < 3.0:
            return float(actor.hips_at(res, t)[0]) - 0.95
        if t < P.walk_away:
            return front_x(2.99) if t < 40 else float(actor.hips_at(res, P.walk_away)[0]) - 0.95
        return float(actor.hips_at(res, t)[0]) - 0.95
    by_ = -2.4
    class BundleSwitch(tipi.Bundle):
        def pose(self, slot, t):
            self.by = by_ if t < 40 else float(actor.hips_at(res, P.walk_away)[1])
            return tipi.Bundle.pose(self, slot, t)
    bundle = BundleSwitch(front_x, by_)
    poles, pm = parts.build_poles(bundle)
    rope = parts.build_rope(poles)
    cover, cm = parts.build_cover()
    liner = parts.build_liner()
    flaps, fpoles = parts.build_flaps()
    parts.front_pole_hiding(poles + [(fp, (lambda t, fp=fp: (np.array(fp.location), None))) for fp in fpoles])
    sew = parts.build_sewing()
    fire_objs, flames, flight = parts.build_fire()
    smoke_in, smoke_col = parts.build_smoke()
    streaks = parts.build_streaks()
    cam = build_camera()
    sc.frame_set(1)
    return dict(rig=rig, res=res, poles=poles, cover=cover, cam=cam)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    S = build()
    sc = bpy.context.scene
    if '--save' in argv:
        bpy.ops.wm.save_as_mainfile(filepath=argv[argv.index('--save') + 1], compress=True)
    if '--still' in argv:
        outd = os.environ.get("OUTD", "/tmp/claude-0/work/stills"); os.makedirs(outd, exist_ok=True)
        sc.render.resolution_percentage = int(os.environ.get("PCT", "50")); sc.cycles.samples = int(os.environ.get("SPP", "8"))
        for t in [float(x) for x in argv[argv.index('--still') + 1].split(',')]:
            sc.frame_set(F(t)); sc.render.filepath = os.path.join(outd, f'still_{t:05.2f}.png')
            bpy.ops.render.render(write_still=True)
    if '--render' in argv:
        i = argv.index('--render'); s, e, outd = int(argv[i + 1]), int(argv[i + 2]), argv[i + 3]
        os.makedirs(outd, exist_ok=True)
        sc.render.resolution_percentage = int(os.environ.get("PCT", "100")); sc.cycles.samples = int(os.environ.get("SPP", "8"))
        for f in range(s, e + 1):
            p = os.path.join(outd, f'{f:04d}.png')
            if os.path.exists(p):
                continue
            sc.frame_set(f); sc.render.filepath = p
            bpy.ops.render.render(write_still=True)

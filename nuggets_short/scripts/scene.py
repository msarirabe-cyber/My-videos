"""build the whole static scene (set, exterior, props, characters)"""
import os as _os; REPO = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import bpy, sys, math
sys.path.insert(0, REPO + '/nuggets_short/scripts'); sys.path.insert(0, REPO + '/mocap')
import set as S, props as P, chars as C
from mathutils import Vector

# key positions (metres, see PLAN: counter along Y, customers at -X, kitchen at +X)
WOMAN = (-0.14, 0.0)      # facing +X
CASHIER = (1.42, 0.05)    # facing -X
CASH_AT = (0.40, 0.02)    # on the counter between them
REG_AT = (0.62, 0.42)
WARMER_AT = (3.0, -1.05)  # on the back counter, behind the cashier
CUST1 = (-0.38, 2.7)      # waiting further along the counter, faces +X
CUST2 = (-2.7, -1.6)      # standing near the booths
DOOR_IN = (-2.73, 5.6)


def render_settings(res=(720, 1280), samples=10):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 1; sc.cycles.glossy_bounces = 1; sc.cycles.transmission_bounces = 4
    sc.render.use_persistent_data = True
    sc.cycles.transparent_max_bounces = 6
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.03
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.fps = 30
    sc.render.use_motion_blur = False
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.film_transparent = False


def build(with_chars=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    col, meshes = S.build()
    ext = bpy.data.collections.new('exterior'); sc.collection.children.link(ext)
    pc = bpy.data.collections.new('props'); sc.collection.children.link(pc)
    S.exterior(ext)
    car = S.police_car(ext, at=(-10.4, 1.0), heading=0)
    leaves = S.glass_door(col)
    lights = S.lights(col)
    Z = S.COUNTER_Z
    cash = P.cash(pc, (CASH_AT[0], CASH_AT[1], Z), rot=math.radians(80))
    reg, drawer, keys = P.register(pc, (REG_AT[0], REG_AT[1], Z), facing_x=1)
    warm, pan = P.warmer(pc, (WARMER_AT[0], WARMER_AT[1], S.BACK_Z))
    boxes = [P.nugget_box(pc, (WARMER_AT[0] - 0.22, WARMER_AT[1] - 0.5, S.BACK_Z + 0.046 * i), rot=math.radians(90), name=f'box_stack{i}') for i in range(3)]
    ph = P.phone(pc)
    tk = P.ticket(pc, (0.23, -0.03, Z + 0.0002), rot=math.radians(92))
    out = dict(col=col, set_meshes=meshes, car=car, leaves=leaves, lights=lights, cash=cash, reg=reg, drawer=drawer, keys=keys,
               warmer=warm, pan=pan, phone=ph, ticket=tk)
    if with_chars:
        out['woman'] = C.woman(at=WOMAN, heading=0)
        out['cashier'] = C.teen('cashier', at=CASHIER)
        out['officer'] = C.officer(at=DOOR_IN)
        out['cust1'] = C.teen('cust1', at=CUST1, shirt=(0.10, 0.30, 0.16), pants=(0.25, 0.22, 0.18), height=1.78)
        out['cust2'] = C.woman('cust2', at=CUST2, shirt=(0.55, 0.48, 0.38), jeans=(0.06, 0.06, 0.07), hair=(0.03, 0.02, 0.015), height=1.62)
    render_settings()
    return out

"""Limit Rotation constraints on every body bone (CLAUDE.md 10.2), LOCAL space, euler XYZ, so a joint physically
cannot bend the wrong way. MakeHuman bones: Y runs along the bone (= twist), X is the hinge/flexion axis.
Hinges (measured on this rig's rest pose, see README):
  elbow  (ForeArm)  rest is 45 deg flexed: flex 0..145 -> local X -50..+100 (5 deg hyper-extension tolerance),
                    carrying-angle Z +-10, twist Y +-85 (forearm pronation/supination)
  knee   (Leg)      rest 6.7 deg flexed: flex 0..140 -> local X -11.7..+133, Z +-6, twist Y +-15
  fingers           curl +X 0..100 (MCP) / 0..110 (PIP) / 0..90 (DIP), back-bend max 15, spread Z +-15 (MCP only)
  thumb             +-  wide (opposition is a mixed rotation): X -20..70, Z -40..40, Y -30..30
Ball joints (shoulder, hip, spine, neck, head, wrist, ankle, clavicle, twist bones): ranges = CLAUDE 10.2 totals
around this rig's rest pose, widened to the measured range of the 80-clip CMU library (limits_data.json) +5 deg so a
real captured pose is never altered; see README table."""
import os, json, math, bpy
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "limits_data.json")
R = math.radians

HINGE = {}
for s in ("Left", "Right"):
    HINGE[s + "ForeArm"] = ((-50, 100), (-85, 85), (-10, 10))
    HINGE[s + "Leg"] = ((-11.7, 133), (-15, 15), (-6, 6))
    for F in ("Index", "Middle", "Ring", "Pinky"):
        HINGE[f"{s}Hand{F}1"] = ((-15, 100), (-10, 10), (-15, 15))
        HINGE[f"{s}Hand{F}2"] = ((-10, 110), (-5, 5), (-5, 5))
        HINGE[f"{s}Hand{F}3"] = ((-10, 90), (-5, 5), (-5, 5))
    HINGE[f"{s}HandThumb1"] = ((-20, 70), (-30, 30), (-40, 40))
    HINGE[f"{s}HandThumb2"] = ((-15, 80), (-10, 10), (-15, 15))
    HINGE[f"{s}HandThumb3"] = ((-15, 90), (-5, 5), (-10, 10))
# CLAUDE 10.2 based defaults for ball joints (deg, local X / Y / Z), widened by the measured data below
BALL = {"Spine": ((-30, 35), (-20, 20), (-15, 15)), "Spine1": ((-30, 35), (-20, 20), (-15, 15)),
        "Spine2": ((-30, 35), (-20, 20), (-15, 15)), "spine04": ((-20, 20), (-15, 15), (-10, 10)),
        "spine02": ((-20, 20), (-15, 15), (-10, 10)),
        "Neck": ((-30, 25), (-40, 40), (-25, 25)), "neck02": ((-15, 15), (-20, 20), (-12, 12)),
        "neck03": ((-15, 15), (-20, 20), (-12, 12)), "Head": ((-30, 30), (-40, 40), (-20, 20))}
for s in ("Left", "Right"):
    BALL.update({s + "Shoulder": ((-30, 30), (-30, 30), (-30, 30)), "shoulder01." + s[0]: ((-30, 30), (-30, 30), (-30, 30)),
                 s + "Arm": ((-120, 120), (-90, 90), (-120, 120)), "upperarm02." + s[0]: ((-20, 20), (-90, 90), (-20, 20)),
                 "lowerarm02." + s[0]: ((-10, 10), (-85, 85), (-10, 10)),
                 s + "Hand": ((-80, 70), (-20, 20), (-30, 30)),
                 s + "UpLeg": ((-120, 25), (-40, 40), (-45, 45)), "upperleg02." + s[0]: ((-10, 10), (-40, 40), (-10, 10)),
                 "lowerleg02." + s[0]: ((-10, 10), (-15, 15), (-10, 10)),
                 s + "Foot": ((-50, 30), (-20, 20), (-30, 30)), "pelvis." + s[0]: ((-15, 15), (-15, 15), (-15, 15))})


def ranges():
    out = {k: [list(a) for a in v] for k, v in {**BALL, **HINGE}.items()}
    if os.path.exists(DATA):
        d = json.load(open(DATA))
        for b, ax in d.items():
            if b in out:
                # ball joints: all axes widened to the captured range; hinges: only twist/carrying (Y/Z, which
                # carry the A-pose rest offset of the retarget) - the flexion axis X stays anatomical
                for i in (range(3) if b in BALL else (1, 2)):
                    lo, hi = ax[i]
                    out[b][i][0] = min(out[b][i][0], lo - 5)
                    out[b][i][1] = max(out[b][i][1], hi + 5)
    return out


def install(rig):
    for b, ax in ranges().items():
        pb = rig.pose.bones.get(b)
        if pb is None:
            continue
        for c in [c for c in pb.constraints if c.type == 'LIMIT_ROTATION']:
            pb.constraints.remove(c)
        c = pb.constraints.new('LIMIT_ROTATION')
        c.name = "JointLimit"
        c.owner_space = 'LOCAL'
        c.euler_order = 'XYZ'
        c.use_limit_x = c.use_limit_y = c.use_limit_z = True
        c.min_x, c.max_x = R(ax[0][0]), R(ax[0][1])
        c.min_y, c.max_y = R(ax[1][0]), R(ax[1][1])
        c.min_z, c.max_z = R(ax[2][0]), R(ax[2][1])
        if hasattr(c, "use_legacy_behavior"):
            c.use_legacy_behavior = False
    print("LIMITS installed on", len(ranges()), "bones")
